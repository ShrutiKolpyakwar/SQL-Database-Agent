
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url, URL

from utils.config import DATABASE_URL


SUPPORTED_DIALECTS = {
    "sqlite",
    "postgresql",
    "mysql"
}


def create_database_engine(database_url: str) -> Engine:

    if not database_url or not database_url.strip():
        raise ValueError("DATABASE_URL is missing or empty.")

    database_url = database_url.strip()

    parsed_url = make_url(database_url)

    dialect = parsed_url.get_backend_name()

    if dialect not in SUPPORTED_DIALECTS:
        raise ValueError(
            f"Unsupported database: {dialect}. "
            "Supported databases: SQLite, PostgreSQL, MySQL."
        )

    connect_args = {}

    # SQLite read-only connection
    if dialect == "sqlite":

        database_path = parsed_url.database

        if not database_path:
            raise ValueError(
                "SQLite database path is required."
            )

        if database_path == ":memory:":
            raise ValueError(
                "In-memory SQLite is not supported in read-only mode."
            )

        if not database_path.startswith("file:"):

            readonly_url = URL.create(
                drivername=parsed_url.drivername,
                database=f"file:{database_path}",
                query={
                    "mode": "ro",
                    "uri": "true"
                }
            )

        else:

            readonly_url = parsed_url.update_query_dict({
                "mode": "ro",
                "uri": "true"
            })

        database_url = readonly_url

        connect_args["check_same_thread"] = False

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args=connect_args,
        hide_parameters=True
    )

    # SQLite read-only protection
    if dialect == "sqlite":

        @event.listens_for(engine, "connect")
        def enable_read_only(dbapi_connection, connection_record):

            cursor = dbapi_connection.cursor()

            try:
                cursor.execute("PRAGMA query_only = ON")
            finally:
                cursor.close()

    return engine


# One database engine per deployed application instance
engine = create_database_engine(DATABASE_URL)
