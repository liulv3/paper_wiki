from pathlib import Path
from uuid import uuid4

import pytest

from src.config import AppConfig
from src.storage_health import (
    ChromaDependencyMissingError,
    check_chroma_health,
    check_sqlite_health,
    run_storage_health_check,
)


def project_workspace() -> Path:
    path = Path("test_workspaces") / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def make_config(workspace):
    return AppConfig(
        project_root=workspace,
        deepseek_api_key="",
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-v4-pro",
        deepseek_reasoning_effort="high",
        data_dir=workspace / "data",
        chroma_dir=workspace / "data" / "chroma",
        papers_dir=workspace / "data" / "papers",
        sqlite_path=workspace / "paper_memory.sqlite3",
    )


def test_sqlite_health_writes_reads_and_cleans_up():
    config = make_config(project_workspace())

    message = check_sqlite_health(config)

    assert message == "SQLite OK: inserted and read test row"
    assert config.sqlite_path.exists()


def test_storage_health_returns_success_messages():
    config = make_config(project_workspace())

    try:
        messages = run_storage_health_check(config)
    except ChromaDependencyMissingError as exc:
        pytest.skip(str(exc))

    assert messages == [
        "SQLite OK: inserted and read test row",
        "Chroma OK: inserted and queried test document",
        "Storage health check passed",
    ]


def test_chroma_health_writes_queries_and_cleans_up():
    config = make_config(project_workspace())

    try:
        message = check_chroma_health(config)
    except ChromaDependencyMissingError as exc:
        pytest.skip(str(exc))

    assert message == "Chroma OK: inserted and queried test document"
    assert config.chroma_dir.exists()
