import os
import pandas as pd
from dotenv import load_dotenv
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
from sqlalchemy import create_engine, text

# ---------- Load environment variables ----------
load_dotenv()

# Support Streamlit Cloud secrets
try:
    import streamlit as st
    if "HUGGINGFACEHUB_API_TOKEN" in st.secrets:
        os.environ["HUGGINGFACEHUB_API_TOKEN"] = st.secrets["HUGGINGFACEHUB_API_TOKEN"]
except Exception:
    pass

# ---------- Initialize the LLM ----------
endpoint = HuggingFaceEndpoint(
    repo_id="Qwen/Qwen2.5-Coder-32B-Instruct",
    task="conversational",
    temperature=0.1,
    max_new_tokens=256
)
llm = ChatHuggingFace(llm=endpoint)

# ---------- Forbidden SQL keywords ----------
FORBIDDEN_KEYWORDS = [
    "drop", "delete", "update", "insert",
    "alter", "truncate", "create", "grant", "revoke"
]

# ---------- SQL Safety ----------
def check_sql_safety(sql_query: str):
    query_lower = sql_query.lower()
    for word in FORBIDDEN_KEYWORDS:
        if word in query_lower:
            raise ValueError(f"Unsafe SQL detected: {word}")

# ---------- SINGLE TABLE ----------
def generate_sql(question: str, table_name: str, columns: list) -> str:
    schema = ", ".join(columns)

    prompt = f"""
You are a SQL expert.

Table Name: {table_name}
Columns: {schema}

Rules:
- Use ONLY the provided column names
- Do NOT invent columns
- Generate ONLY a valid SQLite SELECT query
- No explanation or markdown

User Question:
{question}

SQL Query:
"""

    sql = llm.invoke(prompt).content.strip()
    sql = clean_sql(sql)
    check_sql_safety(sql)
    return sql

def fix_sql(sql: str, error: str, table_name: str, columns: list) -> str:
    schema = ", ".join(columns)

    prompt = f"""
You are a SQL expert. Fix the query below.

Table Name: {table_name}
Columns: {schema}

Failed SQL:
{sql}

Error:
{error}

Rules:
- Use ONLY provided columns
- Return ONLY valid SQLite SELECT SQL
- No explanation or markdown

Fixed SQL:
"""

    fixed = llm.invoke(prompt).content.strip()
    fixed = clean_sql(fixed)
    check_sql_safety(fixed)
    return fixed

# ---------- MULTI TABLE ----------
def generate_sql_multitable(question, table_schemas, relationships):
    schema_text = "\n".join(
        [f"- {t}({', '.join(c)})" for t, c in table_schemas.items()]
    )
    rel_text = "\n".join([f"- {r}" for r in relationships])

    prompt = f"""
You are a SQL expert.

Available tables:
{schema_text}

Relationships (use EXACTLY):
{rel_text}

Rules:
- Use ONLY listed tables and columns
- Use relationships for JOINs
- Generate ONLY SQLite SELECT query
- No explanation or markdown

User Question:
{question}

SQL Query:
"""

    sql = llm.invoke(prompt).content.strip()
    sql = clean_sql(sql)
    check_sql_safety(sql)
    return sql

def fix_sql_multitable(sql, error, table_schemas, relationships):
    schema_text = "\n".join(
        [f"- {t}({', '.join(c)})" for t, c in table_schemas.items()]
    )
    rel_text = "\n".join([f"- {r}" for r in relationships])

    prompt = f"""
You are a SQL expert. Fix the query below.

Tables:
{schema_text}

Relationships:
{rel_text}

Failed SQL:
{sql}

Error:
{error}

Rules:
- Use ONLY given schema and relationships
- Return ONLY SQLite SELECT SQL
- No explanation or markdown

Fixed SQL:
"""

    fixed = llm.invoke(prompt).content.strip()
    fixed = clean_sql(fixed)
    check_sql_safety(fixed)
    return fixed

# ---------- Execute SQL ----------
def run_sql(sql_query: str, db_path="temp.db") -> pd.DataFrame:
    check_sql_safety(sql_query)
    engine = create_engine(f"sqlite:///{db_path}")
    with engine.connect() as conn:
        result = conn.execute(text(sql_query))
        return pd.DataFrame(result.fetchall(), columns=result.keys())

# ---------- Explanation ----------
def explain_result(question, sql_query, row_count):
    prompt = f"""
User question:
{question}

SQL returned {row_count} rows.

Explain in plain English what the result shows.
No SQL or code.
"""
    return llm.invoke(prompt).content.strip()

# ---------- Helper ----------
def clean_sql(sql):
    if "```" in sql:
        sql = sql.split("```")[1]
    if ";" in sql:
        sql = sql.split(";")[0]
    return sql.strip()
