
import os
import json
import re

from dotenv import load_dotenv
from groq import Groq

from database.connection import engine
from tools.schema_tool import get_database_schema
from tools.sql_tool import execute_sql, RESTRICTED_COLUMNS
from agent.prompts import SYSTEM_PROMPT


load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY missing in .env file")

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-120b"
MAX_RETRIES = 3


# -------------------- SQL CLEANING --------------------

def clean_sql(sql):

    sql = sql.strip()

    if sql.startswith("```"):
        lines = sql.splitlines()

        if lines[-1].strip() == "```":
            lines = lines[:-1]

        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]

        sql = "\n".join(lines)

    return sql.strip()


# -------------------- RESTRICTED QUESTION CHECK --------------------

def check_restricted_question(question):

    normalized_question = question.lower()

    for table, columns in RESTRICTED_COLUMNS.items():

        for column in columns:

            variations = [column]

            # Handle common plural form, e.g. salary -> salaries
            if column.endswith("y"):
                variations.append(column[:-1] + "ies")
            else:
                variations.append(column + "s")

            for variation in variations:

                pattern = (
                    r"(?<![a-zA-Z0-9_])"
                    + re.escape(variation)
                    + r"(?![a-zA-Z0-9_])"
                )

                if re.search(pattern, normalized_question):

                    return (
                        "Access Denied: You are not authorized "
                        "to access restricted database information."
                    )

    return None


# -------------------- SCHEMA FORMATTING --------------------

def format_schema():

    schema = get_database_schema()

    return json.dumps(
        schema,
        indent=2,
        ensure_ascii=False
    )


# -------------------- SQL GENERATION --------------------

def generate_sql(question, schema):

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT.format(
                    dialect=engine.dialect.name,
                    schema=schema
                )
            },
            {
                "role": "user",
                "content": question
            }
        ],
        temperature=0
    )

    return clean_sql(
        response.choices[0].message.content
    )


# -------------------- SQL AUTO CORRECTION --------------------

def correct_sql(question, previous_sql, error, schema):

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": f"""
You are an expert SQL query correction agent.

Active database dialect:
{engine.dialect.name}

Database schema:
{schema}

Rules:
1. Generate only one valid SELECT query.
2. Follow the active database dialect.
3. Use only available tables and columns.
4. Use detected foreign key relationships for JOINs.
5. Never generate INSERT, UPDATE, DELETE, DROP,
   ALTER, CREATE, TRUNCATE, PRAGMA or ATTACH.
6. Never access restricted columns or information.
7. Fix the actual SQL error.
8. Do not repeat the same incorrect query.
9. Return only SQL without markdown.
"""
            },
            {
                "role": "user",
                "content": f"""
Original question:
{question}

Previous SQL:
{previous_sql}

Database error:
{error}

Generate the corrected SQL.
"""
            }
        ],
        temperature=0
    )

    return clean_sql(
        response.choices[0].message.content
    )


# -------------------- RESULT EXPLANATION --------------------

def explain_result(question, result):

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": """
Explain database query results clearly in simple English.

Rules:
1. Use only the provided database results.
2. Never invent data.
3. Do not assume or invent currency symbols.
4. If currency is not specified, show numeric amounts
   without a currency symbol.
5. Keep the explanation concise.
"""
            },
            {
                "role": "user",
                "content": f"""
Question: {question}

Database result: {result}
"""
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


# -------------------- MAIN AGENT LOOP --------------------

def ask_database(question):

    if not isinstance(question, str) or not question.strip():
        return {
            "sql": "",
            "result": {"error": "Question cannot be empty."},
            "answer": "Please enter a database question.",
            "attempts": 0,
            "retry_history": []
        }

    question = question.strip()

    # Check restricted information before calling AI
    restricted_error = check_restricted_question(question)

    if restricted_error:
        return {
            "sql": "",
            "result": {"error": restricted_error},
            "answer": restricted_error,
            "attempts": 0,
            "retry_history": []
        }

    try:
        schema = format_schema()

        sql = generate_sql(question, schema)

    except Exception as error:

        return {
            "sql": "",
            "result": {"error": str(error)},
            "answer": "Unable to generate SQL. Please try again.",
            "attempts": 0,
            "retry_history": []
        }

    retry_history = []

    print("\nGenerated SQL:")
    print(sql)

    for attempt in range(MAX_RETRIES + 1):

        print(f"\nExecution Attempt: {attempt + 1}")

        result = execute_sql(sql)

        if not (
            isinstance(result, dict)
            and "error" in result
        ):

            print("SQL executed successfully!")

            try:
                explanation = explain_result(
                    question,
                    result
                )
            except Exception:
                explanation = (
                    "Query executed successfully. "
                    "Unable to generate a text explanation."
                )

            return {
                "sql": sql,
                "result": result,
                "answer": explanation,
                "attempts": attempt + 1,
                "retry_history": retry_history
            }

        error = result["error"]

        print("\nSQL Error:", error)

        if any(
            message in error.lower()
            for message in [
                "prohibited",
                "not authorized",
                "access denied"
            ]
        ):

            return {
                "sql": sql,
                "result": result,
                "answer": (
                    "Access Denied: You are not authorized "
                    "to view this restricted information."
                ),
                "attempts": attempt + 1,
                "retry_history": retry_history
            }

        retry_history.append({
            "attempt": attempt + 1,
            "sql": sql,
            "error": error
        })

        if attempt == MAX_RETRIES:

            return {
                "sql": sql,
                "result": result,
                "answer": (
                    "Unable to execute the query after "
                    f"{MAX_RETRIES} correction attempts. "
                    f"Last error: {error}"
                ),
                "attempts": attempt + 1,
                "retry_history": retry_history
            }

        print("\nAI is correcting the SQL...")

        try:
            sql = correct_sql(
                question,
                sql,
                error,
                schema
            )
        except Exception as correction_error:

            return {
                "sql": sql,
                "result": {"error": str(correction_error)},
                "answer": "Unable to correct the SQL query.",
                "attempts": attempt + 1,
                "retry_history": retry_history
            }

        print("\nCorrected SQL:")
        print(sql)


# -------------------- CLI TEST --------------------

if __name__ == "__main__":

    question = input("Ask your database: ")

    output = ask_database(question)

    print("\nAI Answer:")
    print(output["answer"])

    print("\nTotal Attempts:")
    print(output["attempts"])
