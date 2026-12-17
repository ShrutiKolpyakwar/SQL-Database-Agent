import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

RESTRICTED_COLUMNS_JSON = os.getenv(
    "RESTRICTED_COLUMNS_JSON",
    "{}"
)

if not DATABASE_URL:
    raise ValueError("DATABASE_URL missing in .env file")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY missing in .env file")
