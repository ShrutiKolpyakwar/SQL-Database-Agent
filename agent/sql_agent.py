
import os
from dotenv import load_dotenv
from groq import Groq

from tools.schema_tool import get_database_schema
from tools.sql_tool import execute_sql
from agent.prompts import SYSTEM_PROMPT

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY missing in .env file")

client = Groq(api_key=api_key)


def generate_sql(question):
    schema = get_database_schema()

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT.format(schema=schema)
            },
            {
                "role": "user",
                "content": question
            }
        ],
        temperature=0
    )

    sql = response.choices[0].message.content.strip()

    sql = sql.replace("```sql", "").replace("```", "").strip()

    return sql


def ask_database(question):
    sql = generate_sql(question)

    print("\nGenerated SQL:")
    print(sql)

    result = execute_sql(sql)

    if isinstance(result, dict) and "error" in result:
        return {
            "sql": sql,
            "result": result,
            "answer": "SQL execution failed: " + result["error"]
        }

    explanation = explain_result(question, result)

    return {
        "sql": sql,
        "result": result,
        "answer": explanation
    }


def explain_result(question, result):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "Explain database query results clearly in simple English. Never invent data."
            },
            {
                "role": "user",
                "content": f"Question: {question}\nDatabase result: {result}"
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


if __name__ == "__main__":
    question = input("Ask your database: ")

    output = ask_database(question)

    print("\nAI Answer:")
    print(output["answer"])
