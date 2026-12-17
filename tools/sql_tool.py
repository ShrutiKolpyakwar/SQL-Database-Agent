
import json
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine
from utils.config import RESTRICTED_COLUMNS_JSON


MAX_ROWS = 100
QUERY_TIMEOUT_SECONDS = 10


# -------------------- LOAD SECURITY POLICY --------------------

def load_restricted_columns():

    try:
        config = json.loads(RESTRICTED_COLUMNS_JSON)

        if not isinstance(config, dict):
            raise ValueError("Security configuration must be a JSON object.")

        normalized = {}

        for table, columns in config.items():

            if not isinstance(table, str) or not isinstance(columns, list):
                raise ValueError("Invalid restricted columns configuration.")

            if not all(isinstance(column, str) for column in columns):
                raise ValueError("Restricted columns must be strings.")

            normalized[table.lower()] = [
                column.lower() for column in columns
            ]

        return normalized

    except (json.JSONDecodeError, ValueError) as error:
        raise ValueError(
            f"Invalid RESTRICTED_COLUMNS_JSON configuration: {error}"
        )


RESTRICTED_COLUMNS = load_restricted_columns()


def get_sql_dialect():

    dialect = engine.dialect.name

    if dialect == "postgresql":
        return "postgres"

    return dialect


# -------------------- SQL VALIDATION --------------------

def validate_sql(query):

    if not isinstance(query, str) or not query.strip():
        return "Empty SQL query is not allowed."

    try:

        parsed_queries = sqlglot.parse(
            query.strip(),
            read=get_sql_dialect()
        )

        parsed_queries = [
            item for item in parsed_queries
            if item is not None
        ]

        if len(parsed_queries) != 1:
            return "Only one SQL statement is allowed."

        parsed = parsed_queries[0]

        allowed_types = (
            exp.Select,
            exp.Union,
            exp.Intersect,
            exp.Except
        )

        if not isinstance(parsed, allowed_types):
            return "Only SELECT queries are allowed."

        return None

    except ParseError:
        return "Invalid SQL syntax."

    except Exception:
        return "SQL validation failed."


# -------------------- RESTRICTED COLUMN CHECK --------------------

def check_restricted_columns(query):

    try:

        parsed = sqlglot.parse_one(
            query,
            read=get_sql_dialect()
        )

        inspector = inspect(engine)

        table_mapping = {}

        for table in parsed.find_all(exp.Table):

            table_name = table.name.lower()
            alias = table.alias.lower()

            table_mapping[table_name] = table_name

            if alias:
                table_mapping[alias] = table_name

        referenced_tables = set(table_mapping.values())

        for table_name, restricted_columns in RESTRICTED_COLUMNS.items():

            if table_name not in referenced_tables:
                continue

            if not inspector.has_table(table_name):
                continue

            existing_columns = {
                column["name"].lower()
                for column in inspector.get_columns(table_name)
            }

            restricted = {
                column.lower()
                for column in restricted_columns
                if column.lower() in existing_columns
            }

            if not restricted:
                continue

            # Block wildcard access, but allow COUNT(*).
            for star in parsed.find_all(exp.Star):

                if isinstance(star.parent, exp.Count):
                    continue

                return (
                    f"Access denied: wildcard access is prohibited "
                    f"because {table_name} contains restricted columns."
                )

            # Check explicit restricted column access.
            for column in parsed.find_all(exp.Column):

                column_name = column.name.lower()

                if column_name not in restricted:
                    continue

                qualifier = column.table.lower()

                if qualifier:

                    actual_table = table_mapping.get(qualifier)

                    if actual_table == table_name:
                        return (
                            f"Access denied: access to "
                            f"{table_name}.{column_name} is prohibited."
                        )

                else:

                    return (
                        f"Access denied: access to "
                        f"{table_name}.{column_name} is prohibited."
                    )

        return None

    except Exception:
        return "Security validation failed."



# -------------------- SQL EXECUTION --------------------

def execute_sql(query):

    query = query.strip() if isinstance(query, str) else ""

    validation_error = validate_sql(query)

    if validation_error:
        return {"error": validation_error}

    security_error = check_restricted_columns(query)

    if security_error:
        return {"error": security_error}

    try:

        with engine.connect() as connection:

            if engine.dialect.name == "sqlite":

                connection.exec_driver_sql(
                    "PRAGMA query_only = ON"
                )

                connection.exec_driver_sql(
                    f"PRAGMA busy_timeout = {QUERY_TIMEOUT_SECONDS * 1000}"
                )

            # PostgreSQL statement timeout
            elif engine.dialect.name == "postgresql":

                connection.execute(
                    text(
                        "SET LOCAL statement_timeout = :timeout"
                    ),
                    {"timeout": QUERY_TIMEOUT_SECONDS * 1000}
                )

            # MySQL execution time limit for SELECT
            elif engine.dialect.name == "mysql":

                connection.execute(
                    text(
                        "SET SESSION MAX_EXECUTION_TIME = :timeout"
                    ),
                    {"timeout": QUERY_TIMEOUT_SECONDS * 1000}
                )

            result = connection.execute(text(query))

            rows = result.fetchmany(MAX_ROWS + 1)

            if len(rows) > MAX_ROWS:
                return {
                    "error": (
                        f"Query returned more than {MAX_ROWS} rows. "
                        "Please apply filters to narrow the results."
                    )
                }

            return [
                dict(row._mapping)
                for row in rows
            ]

    except SQLAlchemyError:
        return {
            "error": (
                "Database query failed or exceeded its execution limit. "
                "Check the query and database configuration."
            )
        }

    except Exception:
        return {
            "error": "Unexpected database execution error."
        }
