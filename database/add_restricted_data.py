
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "company.db"

conn = sqlite3.connect(DB_PATH)

try:
    cursor = conn.cursor()

    # Add restricted salary column
    cursor.execute(
        "ALTER TABLE users ADD COLUMN salary REAL"
    )

    # Dummy demo data
    salaries = [
        (35000, 1),
        (42000, 2),
        (30000, 3),
        (45000, 4),
        (38000, 5)
    ]

    cursor.executemany(
        "UPDATE users SET salary = ? WHERE id = ?",
        salaries
    )

    conn.commit()

    print("Restricted salary column added successfully!")

    cursor.execute(
        "SELECT name, salary FROM users"
    )

    print("Demo restricted data:")
    for row in cursor.fetchall():
        print(row)

except sqlite3.OperationalError as e:
    print("Database Error:", e)

finally:
    conn.close()
