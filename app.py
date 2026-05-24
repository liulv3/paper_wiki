from src.config import load_config

try:
    import streamlit as st
except ImportError as exc:  # pragma: no cover - Streamlit runtime dependency.
    raise SystemExit(
        "streamlit is not installed. Install dependencies with: pip install -r requirements.txt"
    ) from exc


config = load_config()

st.set_page_config(page_title="Paper Memory Agent", page_icon="page")
st.title("Paper Memory Agent")
st.write("Stage 1 initialized. DeepSeek API key is not required for this page.")
st.caption(f"Data directory: {config.data_dir}")
st.caption(f"Chroma directory: {config.chroma_dir}")
st.caption(f"SQLite database: {config.sqlite_path}")
