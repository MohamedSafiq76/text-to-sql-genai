# 📊 Text to SQL GenAI App

A Streamlit-powered application that converts natural language questions into SQL queries using AI (HuggingFace LLM).

## Features

- **Single Table Mode** – Upload a CSV/Excel file and ask questions about it
- **Multi-Table Mode (JOINs)** – Upload multiple files, define relationships, and query across tables
- **Auto-Retry** – If a generated SQL query fails, the AI automatically fixes it
- **Query History** – Track all your queries in the sidebar
- **CSV Download** – Download query results as CSV
- **AI Explanations** – Get plain English explanations of query results

## Setup

### Local Development

1. Clone the repo:
   ```bash
   git clone https://github.com/yourusername/text-to-sql-genai.git
   cd text-to-sql-genai
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file:
   ```
   HUGGINGFACEHUB_API_TOKEN=your_token_here
   ```

4. Run the app:
   ```bash
   streamlit run app.py
   ```

### Streamlit Cloud Deployment

1. Push code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo and deploy
4. Add your HuggingFace token in **Settings → Secrets**:
   ```toml
   HUGGINGFACEHUB_API_TOKEN = "your_token_here"
   ```

## Tech Stack

- **Streamlit** – Web UI
- **LangChain + HuggingFace** – LLM for SQL generation
- **SQLite + SQLAlchemy** – Query execution
- **Pandas** – Data handling
