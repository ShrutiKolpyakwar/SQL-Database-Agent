
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "database" / "company.db"

def get_database_schema():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
    """)

    tables = cursor.fetchall()
    schema = {}

    for (table_name,) in tables:
        cursor.execute(f"PRAGMA table_info('{table_name}')")
        columns = cursor.fetchall()

        schema[table_name] = [
            {
                "column": col[1],
                "type": col[2]
            }
            for col in columns
        ]

    conn.close()
    return schema


if __name__ == "__main__":
    print(get_database_schema())
