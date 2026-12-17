
import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def get_setting(key, default=None):
    try:
        return st.secrets.get(key, os.getenv(key, default))
    except Exception:
        return os.getenv(key, default)


DATABASE_URL = get_setting("DATABASE_URL")

GROQ_API_KEY = get_setting("GROQ_API_KEY")

RESTRICTED_COLUMNS_JSON = get_setting(
    "RESTRICTED_COLUMNS_JSON",
    "{}"
)

if not DATABASE_URL:
    raise ValueError("DATABASE_URL missing")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY missing")
