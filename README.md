# SQL Database Agent

🚀 Live Demo

Try the application here:

SQL Database Agent – https://sql-database-agent-tidsc72eprwfrc9cyrvrwn.streamlit.app/

An AI-powered SQL Database Agent that converts natural language questions into SQL queries and returns database insights.

## Features

- Natural language to SQL generation
- SQLite, PostgreSQL and MySQL support
- Automatic database schema detection
- SQL SELECT-only validation
- Restricted column protection
- Read-only database access
- Query result limit (100 rows)
- SQL error correction
- AI-generated result explanations
- Streamlit interface

## Tech Stack

- Python
- Streamlit
- SQLAlchemy
- Groq API
- SQLGlot
- Pandas
- Plotly

## Installation

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd SQL-Database-Agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env`.

Add your Groq API key and database URL.

### 4. Choose your database (Optional)

You can use any one of the supported databases.

**Option 1: SQLite (Default)**

No separate database server installation is required.

```env
DATABASE_URL=sqlite:///database/company.db
```

**Option 2: PostgreSQL (Optional)**

1. Install PostgreSQL.
2. Create a database for your project.
3. Create a dedicated database user with a strong password.
4. Grant that user only the required permissions.

Example SQL commands (run as a database administrator):

```sql
CREATE USER sql_agent_user WITH PASSWORD 'your_strong_password';

GRANT CONNECT ON DATABASE your_database TO sql_agent_user;

GRANT USAGE ON SCHEMA public TO sql_agent_user;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO sql_agent_user;
```

5. Configure the connection URL in `.env`:

```env
DATABASE_URL=postgresql+psycopg://sql_agent_user:your_password@localhost:5432/your_database
```

For future tables, configure default SELECT privileges for the role that creates those tables:

```sql
ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT ON TABLES TO sql_agent_user;
```

**Option 3: MySQL (Optional)**

1. Install MySQL.
2. Create a database.
3. Create a dedicated user with a strong password.
4. Grant SELECT-only permissions.

Example SQL commands:

```sql
CREATE USER 'sql_agent_user'@'localhost'
IDENTIFIED BY 'your_strong_password';

GRANT SELECT ON your_database.*
TO 'sql_agent_user'@'localhost';
```

5. Configure the connection URL in `.env`:

```env
DATABASE_URL=mysql+pymysql://sql_agent_user:your_password@localhost:3306/your_database
```

**Important:** Use database-level read-only permissions. Do not connect using an administrator or root account.

### 5. Configure restricted columns

You can restrict sensitive columns through environment variables.

Example:

```env
RESTRICTED_COLUMNS_JSON={"users":["salary"]}
```

Each developer can configure their own restricted columns.

### 6. Run the application

```bash
streamlit run app.py
```

## Security

- Only SELECT queries are permitted by SQL validation.
- Restricted columns are configured through environment variables.
- SQLite connections use read-only mode.
- PostgreSQL and MySQL should use dedicated database users with SELECT-only permissions.
- Query results are limited to 100 rows.

## Important

- Never upload your `.env` file or API keys.
- Use your own database and credentials.
- Review database permissions before deployment.
- PostgreSQL and MySQL setup is optional.
- Each developer configures their own database connection.

## License

Add your chosen license before public distribution.