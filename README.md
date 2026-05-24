# Paper Memory Agent

Stage 1 initializes the local project structure for a paper reading and memory agent.

## Stage 1 Scope

- Streamlit app entry point that can start without a DeepSeek API key.
- Environment-based DeepSeek and storage configuration.
- Local SQLite database path at `paper_memory.sqlite3` in the project root.
- Local Chroma persistence path at `data/chroma/`.
- Storage health check for SQLite and Chroma write/read/cleanup.

## Setup

```bash
pip install -r requirements.txt
copy .env.example .env
```

Fill `DEEPSEEK_API_KEY` in `.env` before running later LLM-backed stages. Stage 1 does not require the key.

## Verification

```bash
python scripts/health_check_storage.py
python -m pytest tests
streamlit run app.py
```
