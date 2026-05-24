from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - exercised only when dependency is absent.
    load_dotenv = None


@dataclass(frozen=True)
class AppConfig:
    project_root: Path
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    deepseek_reasoning_effort: str
    data_dir: Path
    chroma_dir: Path
    papers_dir: Path
    sqlite_path: Path


def _resolve_path(value: str, project_root: Path) -> Path:
    path = Path(value).expanduser()
    if path.is_absolute():
        return path
    return project_root / path


def load_config(project_root: Path | None = None) -> AppConfig:
    root = Path(project_root) if project_root is not None else Path(__file__).resolve().parents[1]
    root = root.resolve()

    if load_dotenv is not None:
        load_dotenv(root / ".env")

    data_dir = _resolve_path(os.getenv("DATA_DIR", "data"), root)
    chroma_dir = _resolve_path(os.getenv("CHROMA_DIR", str(data_dir / "chroma")), root)
    papers_dir = _resolve_path(os.getenv("PAPERS_DIR", str(data_dir / "papers")), root)
    sqlite_path = _resolve_path(os.getenv("SQLITE_PATH", "paper_memory.sqlite3"), root)

    data_dir.mkdir(parents=True, exist_ok=True)
    chroma_dir.mkdir(parents=True, exist_ok=True)
    papers_dir.mkdir(parents=True, exist_ok=True)
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    return AppConfig(
        project_root=root,
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro"),
        deepseek_reasoning_effort=os.getenv("DEEPSEEK_REASONING_EFFORT", "high"),
        data_dir=data_dir,
        chroma_dir=chroma_dir,
        papers_dir=papers_dir,
        sqlite_path=sqlite_path,
    )
