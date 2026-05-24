from pathlib import Path
from uuid import uuid4

from src.config import AppConfig, load_config


def project_workspace() -> Path:
    path = Path("test_workspaces") / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def test_load_config_uses_defaults_and_creates_data_dirs(monkeypatch):
    workspace = project_workspace()
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    monkeypatch.delenv("DEEPSEEK_MODEL", raising=False)
    monkeypatch.delenv("DEEPSEEK_REASONING_EFFORT", raising=False)

    config = load_config(project_root=workspace)

    assert isinstance(config, AppConfig)
    assert config.deepseek_api_key == ""
    assert config.deepseek_base_url == "https://api.deepseek.com"
    assert config.deepseek_model == "deepseek-v4-pro"
    assert config.deepseek_reasoning_effort == "high"
    assert config.data_dir == workspace / "data"
    assert config.chroma_dir == workspace / "data" / "chroma"
    assert config.papers_dir == workspace / "data" / "papers"
    assert config.sqlite_path == workspace / "paper_memory.sqlite3"
    assert config.data_dir.is_dir()
    assert config.chroma_dir.is_dir()
    assert config.papers_dir.is_dir()


def test_load_config_allows_path_overrides(monkeypatch):
    workspace = project_workspace()
    custom_data = workspace / "custom-data"
    custom_chroma = workspace / "custom-chroma"
    custom_papers = workspace / "custom-papers"
    custom_sqlite = workspace / "custom.sqlite3"

    monkeypatch.setenv("DATA_DIR", str(custom_data))
    monkeypatch.setenv("CHROMA_DIR", str(custom_chroma))
    monkeypatch.setenv("PAPERS_DIR", str(custom_papers))
    monkeypatch.setenv("SQLITE_PATH", str(custom_sqlite))

    config = load_config(project_root=workspace / "unused")

    assert config.data_dir == custom_data
    assert config.chroma_dir == custom_chroma
    assert config.papers_dir == custom_papers
    assert config.sqlite_path == custom_sqlite
    assert custom_data.is_dir()
    assert custom_chroma.is_dir()
    assert custom_papers.is_dir()
