
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine


connection = engine.connect()
transaction = connection.begin()

tests = {
    "INSERT": """
        INSERT INTO users (name, email, city, signup_date)
        VALUES ('SecurityTest', 'security@test.com', 'TestCity', '2026-12-16')
    """,

    "UPDATE": """
        UPDATE users SET city = 'TestCity' WHERE id = 1
    """,

    "DELETE": """
        DELETE FROM users WHERE id = 1
    """
}

try:
    for operation, query in tests.items():

        try:
            connection.execute(text(query))
            print(f"FAILED: {operation} was allowed")

        except SQLAlchemyError:
            print(f"PASSED: {operation} blocked")

finally:
    transaction.rollback()
    connection.close()
