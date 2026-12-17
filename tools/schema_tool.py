
from sqlalchemy import inspect

from database.connection import engine
from utils.config import RESTRICTED_COLUMNS_JSON

import json


def get_database_schema():

    inspector = inspect(engine)

    schema = {}

    try:
        restricted_columns = json.loads(RESTRICTED_COLUMNS_JSON)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid restricted columns configuration: {error}"
        )

    restricted_columns = {
        table.lower(): {
            column.lower() for column in columns
        }
        for table, columns in restricted_columns.items()
    }

    try:
        table_names = inspector.get_table_names()
    except Exception as error:
        raise RuntimeError(
            f"Unable to inspect database tables: {error}"
        )

    for table_name in table_names:

        if table_name.startswith("sqlite_"):
            continue

        columns = inspector.get_columns(table_name)

        primary_keys = inspector.get_pk_constraint(table_name)
        primary_key_columns = set(
            primary_keys.get("constrained_columns") or []
        )

        foreign_keys = inspector.get_foreign_keys(table_name)

        relationships = []

        for foreign_key in foreign_keys:
            relationships.append({
                "columns": foreign_key.get("constrained_columns", []),
                "references_table": foreign_key.get("referred_table"),
                "references_columns": foreign_key.get("referred_columns", [])
            })

        hidden = restricted_columns.get(table_name.lower(), set())

        schema[table_name] = {
            "columns": [
                {
                    "column": column["name"],
                    "type": str(column["type"]),
                    "nullable": column.get("nullable", True),
                    "primary_key": column["name"] in primary_key_columns
                }
                for column in columns
                if column["name"].lower() not in hidden
            ],
            "relationships": relationships
        }

    return schema


if __name__ == "__main__":
    print(get_database_schema())
