
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "database" / "company.db"

def execute_sql(query):
    query = query.strip()

    # Allow only SELECT queries
    if not query.upper().startswith("SELECT"):
        return {"error": "Only SELECT queries are allowed."}

    # Block multiple SQL statements
    if ";" in query.rstrip(";"):
        return {"error": "Multiple SQL statements are not allowed."}

    try:
        # Open database in read-only mode
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row

        cursor = conn.execute(query)
        rows = cursor.fetchmany(100)

        result = [dict(row) for row in rows]

        conn.close()
        return result

    except sqlite3.Error as e:
        return {"error": str(e)}


if __name__ == "__main__":
    query = "SELECT city, COUNT(*) AS total_users FROM users GROUP BY city"
    print(execute_sql(query))
