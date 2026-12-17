import streamlit as st
import pandas as pd
import plotly.express as px
import json
from pathlib import Path
from groq import Groq

from database.db_setup import create_database
from utils.config import GROQ_API_KEY

# Create sample database before loading read-only engine
create_database()

from agent.sql_agent import ask_database

# -------------------- PAGE CONFIG --------------------

st.set_page_config(
    page_title="SQL AI Analytics",
    page_icon="🤖",
    layout="wide"
)


# -------------------- CHAT PERSISTENCE --------------------

CHAT_FILE = Path(__file__).parent / "chat_history.json"


def load_chat():
    if CHAT_FILE.exists():
        try:
            data = json.loads(CHAT_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_chat():
    CHAT_FILE.write_text(
        json.dumps(st.session_state.messages, indent=2),
        encoding="utf-8"
    )


# -------------------- DASHBOARD METRICS --------------------

def get_dashboard_metrics():
    import sqlite3

    db_path = Path(__file__).parent / "database" / "company.db"

    connection = sqlite3.connect(
        f"file:{db_path.as_posix()}?mode=ro",
        uri=True
    )

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM orders")
        total_orders = cursor.fetchone()[0]

        cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM orders")
        total_revenue = cursor.fetchone()[0]

        average_order = (
            total_revenue / total_orders
            if total_orders > 0 else 0
        )

        return {
            "users": total_users,
            "orders": total_orders,
            "revenue": total_revenue,
            "average": average_order
        }

    finally:
        connection.close()


# -------------------- FOLLOW-UP GENERATOR --------------------

def generate_followups(question, answer):

    try:
        client = Groq(api_key=GROQ_API_KEY)

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": """
You are a database analytics assistant.

Generate exactly 3 useful follow-up questions
based on the user's question and database answer.

Rules:
- Questions must relate to available database insights.
- Keep questions short and clear.
- Return only 3 questions, one per line.
- Do not generate SQL.
- Do not invent database tables or columns.
"""
                },
                {
                    "role": "user",
                    "content": f"""
Question: {question}

Database Answer: {answer}

Generate 3 follow-up questions.
"""
                }
            ],
            temperature=0.3
        )

        content = response.choices[0].message.content or ""

        questions = [
            line.strip().lstrip("0123456789.-) ").strip()
            for line in content.splitlines()
            if line.strip()
        ]

        return questions[:3]

    except Exception as e:
        print("Follow-up Error:", e)
        return []


# -------------------- BUSINESS INSIGHTS --------------------

def generate_business_insights(metrics):

    try:
        client = Groq(api_key=GROQ_API_KEY)

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": """
You are a business data analyst.
Analyze the supplied database metrics.
Generate 3 short, useful business insights.
Use only the supplied data.
Do not invent trends or comparisons.
Return one insight per line.
"""
                },
                {
                    "role": "user",
                    "content": f"Database metrics: {json.dumps(metrics)}"
                }
            ],
            temperature=0.2
        )

        content = response.choices[0].message.content or ""

        return [
            line.strip("- •123456789. ")
            for line in content.splitlines()
            if line.strip()
        ][:3]

    except Exception as e:
        print("Insights Error:", e)
        return []


# -------------------- SESSION STATE --------------------

if "messages" not in st.session_state:
    st.session_state.messages = load_chat()

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# -------------------- CUSTOM CSS --------------------

st.markdown("""
<style>
.stApp {
    background: #f5f8fc;
}
.block-container {
    padding-top: 2rem;
    max-width: 1250px;
}
.main-title {
    font-size: 32px;
    font-weight: 750;
    color: #172554;
}
.subtitle {
    color: #64748b;
    font-size: 15px;
}
div[data-testid="stChatMessage"] {
    background: white;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
    padding: 15px;
}
</style>
""", unsafe_allow_html=True)


# -------------------- HEADER --------------------

st.markdown(
    '<div class="main-title">🤖 SQL AI Analytics</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Your intelligent database assistant | Ask questions in natural language</div>',
    unsafe_allow_html=True
)

st.write("")


# -------------------- SIDEBAR --------------------

with st.sidebar:

    st.title("⚙️ Control Panel")

    st.success("Database Connected")

    st.markdown("### 📂 Database Tables")
    st.write("🟢 users")
    st.write("🟢 orders")

    st.divider()

    st.markdown("### 💡 Try These Questions")

    examples = [
        "How many users are registered in each city?",
        "What is the total revenue?",
        "Which product generated the highest revenue?",
        "Show the top 3 customers by spending."
    ]

    for q in examples:

        if st.button(q, use_container_width=True):
            st.session_state.pending_question = q
            st.rerun()

    st.divider()

    if st.button("🗑️ Clear Chat", use_container_width=True):

        st.session_state.messages = []
        st.session_state.pending_question = None

        save_chat()
        st.rerun()


# -------------------- SMART KPI DASHBOARD --------------------

st.markdown("### 📊 Smart Analytics Dashboard")

metrics = get_dashboard_metrics()

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("👥 Total Users", f"{metrics['users']:,}")

with col2:
    st.metric("💰 Total Revenue", f"₹{metrics['revenue']:,.2f}")

with col3:
    st.metric("🛒 Total Orders", f"{metrics['orders']:,}")

with col4:
    st.metric("📈 Average Order Value", f"₹{metrics['average']:,.2f}")

st.divider()


# -------------------- PROCESS QUESTION --------------------

question = st.chat_input(
    "Ask something about your company database..."
)

if st.session_state.pending_question:

    question = st.session_state.pending_question
    st.session_state.pending_question = None


if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    save_chat()

    try:

        with st.spinner("🤖 AI is analyzing your database..."):

            output = ask_database(question)

        followups = generate_followups(
            question,
            output["answer"]
        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": output["answer"],
            "sql": output["sql"],
            "result": output["result"],
            "attempts": output.get("attempts", 1),
            "retry_history": output.get("retry_history", []),
            "followups": followups
        })

        save_chat()

    except Exception as e:

        st.session_state.messages.append({
            "role": "assistant",
            "content": f"Agent Error: {str(e)}"
        })

        save_chat()

    st.rerun()


# -------------------- CHAT HISTORY --------------------

st.markdown("### 💬 Ask Your Database")

for index, msg in enumerate(st.session_state.messages):

    with st.chat_message(msg["role"]):

        st.markdown(msg["content"])

        if msg["role"] == "assistant":

            # Execution status

            if msg.get("attempts"):
                attempts = msg.get("attempts", 1)
                retry_history = msg.get("retry_history", [])
                result = msg.get("result", [])

                if isinstance(result, dict) and "error" in result:
                    st.error(
                        f"Request blocked or query failed. "
                        f"Total attempts: {attempts}"
                    )

                elif retry_history:
                    st.warning(
                        f"AI corrected the SQL and successfully retried. "
                        f"Total execution attempts: {attempts}"
                    )

                else:
                    st.success(
                        f"SQL executed successfully in {attempts} attempt(s)."
                    )
            # Generated SQL

            if msg.get("sql"):

                with st.expander("🔍 View Generated SQL"):

                    st.code(
                        msg["sql"],
                        language="sql"
                    )

            # SQL Correction History

            retry_history = msg.get("retry_history", [])

            if retry_history:

                with st.expander("🤖 View AI Self-Correction History"):

                    for retry_index, retry in enumerate(retry_history):

                        st.markdown(
                            f"**Failed Attempt {retry.get('attempt', retry_index + 1)}**"
                        )

                        st.code(
                            retry.get("sql", ""),
                            language="sql"
                        )

                        st.error(
                            f"SQL Error: {retry.get('error', 'Unknown error')}"
                        )

                    st.info(
                        f"AI correction process completed in "
                        f"{msg.get('attempts', 1)} execution attempts."
                    )

            # Query Results

            result = msg.get("result")

            if isinstance(result, list):

                df = pd.DataFrame(result)

                if not df.empty:

                    with st.expander("📋 View Query Results"):

                        st.dataframe(
                            df,
                            use_container_width=True,
                            hide_index=True
                        )

                    # Data Visualization

                    numeric_cols = df.select_dtypes(
                        include="number"
                    ).columns.tolist()

                    text_cols = df.select_dtypes(
                        exclude="number"
                    ).columns.tolist()

                    if numeric_cols and text_cols and len(df) > 1:

                        st.markdown("#### 📈 Data Visualization")

                        x_col = st.selectbox(
                            "Select Category",
                            text_cols,
                            key=f"x_{index}"
                        )

                        y_col = st.selectbox(
                            "Select Values",
                            numeric_cols,
                            key=f"y_{index}"
                        )

                        fig = px.bar(
                            df,
                            x=x_col,
                            y=y_col,
                            color=x_col,
                            text=y_col,
                            template="plotly_white",
                            title=f"{y_col} by {x_col}"
                        )

                        fig.update_layout(
                            showlegend=False,
                            plot_bgcolor="white",
                            paper_bgcolor="white"
                        )

                        st.plotly_chart(
                            fig,
                            use_container_width=True,
                            key=f"chart_{index}"
                        )

                else:
                    st.info("No records found.")

            elif isinstance(result, dict) and result.get("error"):

                st.error(f"Query Error: {result['error']}")

            # Suggested Follow-up Questions

            followups = msg.get("followups", [])

            if followups:

                st.markdown("#### 💡 Suggested Follow-up Questions")

                for i, followup in enumerate(followups):

                    if st.button(
                        f"➜ {followup}",
                        key=f"followup_{index}_{i}",
                        use_container_width=True
                    ):

                        st.session_state.pending_question = followup
                        st.rerun()
