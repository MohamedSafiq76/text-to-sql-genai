import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

from sql_gen import (
    generate_sql, fix_sql,
    generate_sql_multitable, fix_sql_multitable,
    run_sql, explain_result
)

st.set_page_config(page_title="📊 Text to SQL GenAI", layout="wide")
st.title("📊 Text to SQL GenAI App")

# ---------- Mode Selection ----------
mode = st.radio(
    "Choose Query Mode",
    ["Single Table", "Multiple Tables (JOINs)"]
)

# ---------- Query History ----------
if "query_history" not in st.session_state:
    st.session_state.query_history = []

db_path = "temp.db"

# ===============================
# 🔹 SINGLE TABLE MODE
# ===============================
if mode == "Single Table":
    uploaded_file = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx"], key="single_upload")
    question = st.text_input("Ask your question")

    if st.button("Run Query"):
        if not uploaded_file or not question.strip():
            st.warning("Upload file and enter a question")
            st.stop()

        df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
        table_name = "uploaded_table"
        columns = df.columns.tolist()

        conn = sqlite3.connect(db_path)
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        conn.close()

        try:
            sql = generate_sql(question, table_name, columns)
            try:
                result = run_sql(sql, db_path)
            except Exception as e:
                sql = fix_sql(sql, str(e), table_name, columns)
                result = run_sql(sql, db_path)

            st.code(sql, "sql")
            st.dataframe(result.fillna("null"))
            st.download_button("📥 Download CSV", result.to_csv(index=False), "results.csv", "text/csv")
            st.write(explain_result(question, sql, len(result)))

            st.session_state.query_history.append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "question": question,
                "sql": sql,
                "rows": len(result)
            })

        except Exception as e:
            st.error(f"❌ Error: {e}")

# ===============================
# 🔹 MULTI TABLE MODE
# ===============================
else:
    uploaded_files = st.file_uploader(
        "Upload multiple CSV/Excel files",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
        key="multi_upload"
    )

    if uploaded_files:
        table_schemas = {}
        conn = sqlite3.connect(db_path)

        for f in uploaded_files:
            name = f.name.split(".")[0].lower()
            df = pd.read_csv(f) if f.name.endswith(".csv") else pd.read_excel(f)
            df.to_sql(name, conn, if_exists="replace", index=False)
            table_schemas[name] = df.columns.tolist()

        conn.close()

        st.subheader("Detected Tables")
        for t, c in table_schemas.items():
            st.write(f"{t}: {', '.join(c)}")

        # ---------- Relationship Builder ----------
        rel_count = st.number_input("Number of relationships", min_value=1, step=1)
        relationships = []

        for i in range(rel_count):
            st.markdown(f"### Relationship {i+1}")
            lt = st.selectbox("Left Table", table_schemas.keys(), key=f"lt{i}")
            lc = st.selectbox("Left Column", table_schemas[lt], key=f"lc{i}")
            rt = st.selectbox("Right Table", table_schemas.keys(), key=f"rt{i}")
            rc = st.selectbox("Right Column", table_schemas[rt], key=f"rc{i}")
            relationships.append(f"{lt}.{lc} = {rt}.{rc}")

        question = st.text_input("Ask your question across tables")

        if st.button("Run Multi-Table Query"):
            try:
                sql = generate_sql_multitable(question, table_schemas, relationships)
                try:
                    result = run_sql(sql, db_path)
                except Exception as e:
                    sql = fix_sql_multitable(sql, str(e), table_schemas, relationships)
                    result = run_sql(sql, db_path)

                st.code(sql, "sql")
                st.dataframe(result.fillna("null"))
                st.download_button("📥 Download CSV", result.to_csv(index=False), "results.csv", "text/csv")
                st.write(explain_result(question, sql, len(result)))

                st.session_state.query_history.append({
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "question": question,
                    "sql": sql,
                    "rows": len(result)
                })

            except Exception as e:
                st.error(f"❌ Error: {e}")

# ---------- Query History Sidebar ----------
if st.session_state.query_history:
    st.sidebar.title("📜 Query History")
    for i, entry in enumerate(reversed(st.session_state.query_history), 1):
        st.sidebar.markdown(f"**{i}. {entry['question']}**")
        st.sidebar.code(entry["sql"], language="sql")
        st.sidebar.caption(f"🕐 {entry['timestamp']} · {entry['rows']} rows")
        st.sidebar.divider()
