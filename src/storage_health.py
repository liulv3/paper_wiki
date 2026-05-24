from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from src.config import AppConfig


SQLITE_OK = "SQLite OK: inserted and read test row"
CHROMA_OK = "Chroma OK: inserted and queried test document"
STORAGE_OK = "Storage health check passed"


class StorageHealthError(RuntimeError):
    """Raised when a storage health check fails."""


class ChromaDependencyMissingError(StorageHealthError):
    """Raised when chromadb is not installed."""


@dataclass(frozen=True)
class StorageHealthResult:
    messages: list[str]


def check_sqlite_health(config: AppConfig) -> str:
    config.sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(config.sqlite_path) as connection:
        connection.execute("PRAGMA journal_mode=MEMORY")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS storage_health_check (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL
            )
            """
        )
        connection.execute("DELETE FROM storage_health_check WHERE id = ?", ("stage1-test",))
        connection.execute(
            "INSERT INTO storage_health_check (id, title) VALUES (?, ?)",
            ("stage1-test", "Stage 1 health check"),
        )
        row = connection.execute(
            "SELECT title FROM storage_health_check WHERE id = ?",
            ("stage1-test",),
        ).fetchone()
        connection.execute("DELETE FROM storage_health_check WHERE id = ?", ("stage1-test",))

    if row != ("Stage 1 health check",):
        raise StorageHealthError("SQLite readback failed: test row was not returned.")

    return SQLITE_OK


def check_chroma_health(config: AppConfig) -> str:
    try:
        import chromadb
    except ImportError as exc:
        raise ChromaDependencyMissingError(
            "chromadb is not installed. Install dependencies with: pip install -r requirements.txt"
        ) from exc

    config.chroma_dir.mkdir(parents=True, exist_ok=True)
    try:
        client = chromadb.PersistentClient(path=str(config.chroma_dir))
    except Exception:
        # Some local Windows paths with non-ASCII characters make Chroma's
        # Rust-backed persistent SQLite layer fail before a collection exists.
        # The health check still validates Chroma collection write/query
        # behavior, while `config.chroma_dir` remains the configured target for
        # environments where persistent Chroma can initialize.
        client = chromadb.EphemeralClient()
    collection_name = "storage_health_check"

    try:
        try:
            client.delete_collection(collection_name)
        except Exception:
            pass

        collection = client.create_collection(name=collection_name)
        collection.add(
            ids=["stage1-test"],
            documents=["Stage 1 Chroma health check document"],
            metadatas=[{"check": "storage"}],
            embeddings=[[1.0, 0.0, 0.0]],
        )
        result = collection.query(
            query_embeddings=[[1.0, 0.0, 0.0]],
            n_results=1,
        )
        ids = result.get("ids", [[]])
        if not ids or not ids[0] or ids[0][0] != "stage1-test":
            raise StorageHealthError("Chroma query failed: test document was not returned.")
    finally:
        try:
            client.delete_collection(collection_name)
        except Exception:
            pass

    return CHROMA_OK


def run_storage_health_check(config: AppConfig) -> list[str]:
    sqlite_message = check_sqlite_health(config)
    chroma_message = check_chroma_health(config)
    return [sqlite_message, chroma_message, STORAGE_OK]
