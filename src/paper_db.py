from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.config import load_config
from src.knowledge_schema import PaperKnowledge, validate_paper_knowledge


@dataclass(frozen=True)
class PaperKnowledgeWriteResult:
    paper_id: str
    memory_ids: dict[str, int]


def init_db(db_path: str | Path | None = None) -> Path:
    """Create the Stage 6 SQLite schema if it does not already exist."""

    path = _resolve_db_path(db_path)
    with _connect(path) as connection:
        _create_schema(connection)
    return path


class PaperDatabase:
    """Small sqlite3-backed structured store for paper metadata and memories."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.path = init_db(db_path)

    def upsert_paper(self, paper: dict[str, Any]) -> str:
        paper_id = _required_text(paper, "paper_id")

        with _connect(self.path) as connection:
            _upsert_paper(connection, paper)
        return paper_id

    def write_paper_knowledge(
        self,
        knowledge: PaperKnowledge | dict[str, Any],
        *,
        read_status: str = "analyzed",
    ) -> PaperKnowledgeWriteResult:
        data = validate_paper_knowledge(knowledge)
        metadata = data["metadata"]
        classification = data["classification"]
        paper_id = metadata["paper_id"]

        with _connect(self.path) as connection:
            _upsert_paper(
                connection,
                {
                    "paper_id": paper_id,
                    "title": metadata["title"],
                    "authors": metadata.get("authors", []),
                    "publish_date": metadata.get("publish_date"),
                    "domain": classification["domain"],
                    "technical_route": classification.get("technical_route"),
                    "note_path": metadata["note_path"],
                    "links": metadata.get("links", {}),
                    "read_status": read_status,
                    "rating": data.get("evaluation", {}).get("overall"),
                    "created_at": metadata["created_at"],
                },
            )
            _replace_paper_children(connection, paper_id)
            _insert_values(connection, "paper_topics", paper_id, classification.get("topics", []))
            _insert_values(connection, "paper_tags", paper_id, _extract_tags(data))
            _insert_values(connection, "paper_methods", paper_id, _extract_entity_values(data, "methods"))
            _insert_values(connection, "paper_datasets", paper_id, _extract_entity_values(data, "datasets"))
            _insert_images(connection, paper_id, data.get("images", []))
            memory_ids = _insert_summary_memories(connection, paper_id, data["summary"])
            _insert_procedural_memories(connection, paper_id, data.get("procedural_candidates", []))

        return PaperKnowledgeWriteResult(paper_id=paper_id, memory_ids=memory_ids)

    def query_read_papers(self) -> list[dict[str, Any]]:
        return self.query_papers(read_status=["read", "analyzed"])

    def query_papers(
        self,
        *,
        read_status: str | list[str] | tuple[str, ...] | None = None,
        topic: str | None = None,
        method: str | None = None,
        dataset: str | None = None,
        domain: str | None = None,
    ) -> list[dict[str, Any]]:
        sql = ["SELECT DISTINCT p.* FROM papers p"]
        params: list[Any] = []
        joins: list[str] = []
        where: list[str] = []

        if topic is not None:
            joins.append("JOIN paper_topics pt ON pt.paper_id = p.paper_id")
            where.append("pt.value = ?")
            params.append(topic)
        if method is not None:
            joins.append("JOIN paper_methods pm ON pm.paper_id = p.paper_id")
            where.append("pm.value = ?")
            params.append(method)
        if dataset is not None:
            joins.append("JOIN paper_datasets pd ON pd.paper_id = p.paper_id")
            where.append("pd.value = ?")
            params.append(dataset)
        if domain is not None:
            where.append("p.domain = ?")
            params.append(domain)
        if read_status is not None:
            statuses = [read_status] if isinstance(read_status, str) else list(read_status)
            placeholders = ", ".join("?" for _ in statuses)
            where.append(f"p.read_status IN ({placeholders})")
            params.extend(statuses)

        sql.extend(joins)
        if where:
            sql.append("WHERE " + " AND ".join(where))
        sql.append("ORDER BY p.updated_at DESC, p.paper_id ASC")

        with _connect(self.path) as connection:
            rows = connection.execute(" ".join(sql), params).fetchall()
        return [_paper_row_to_dict(row) for row in rows]

    def query_memories(
        self,
        *,
        include_inactive: bool = False,
        paper_id: str | None = None,
        memory_type: str | None = None,
        task_type: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        sql = [
            """
            SELECT pm.*
            FROM paper_memories pm
            LEFT JOIN memory_conflicts mc ON mc.memory_id = pm.memory_id
            """
        ]
        where: list[str] = []
        params: list[Any] = []

        if not include_inactive:
            where.append("pm.status = 'active'")
            where.append("mc.memory_id IS NULL")
        if paper_id is not None:
            where.append("pm.paper_id = ?")
            params.append(paper_id)
        if memory_type is not None:
            where.append("pm.memory_type = ?")
            params.append(memory_type)
        if task_type is not None:
            where.append("pm.task_type = ?")
            params.append(task_type)

        if where:
            sql.append("WHERE " + " AND ".join(where))
        sql.append("ORDER BY pm.memory_id ASC")
        if limit is not None:
            sql.append("LIMIT ?")
            params.append(limit)

        with _connect(self.path) as connection:
            rows = connection.execute(" ".join(sql), params).fetchall()
        return [_memory_row_to_dict(row) for row in rows]

    def get_memory_evidence(self, memory_id: int) -> list[dict[str, Any]]:
        with _connect(self.path) as connection:
            rows = connection.execute(
                """
                SELECT evidence_type, section, page, chunk_id, path, caption
                FROM memory_evidence
                WHERE memory_id = ?
                ORDER BY evidence_id ASC
                """,
                (memory_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def query_procedural_memories(
        self,
        *,
        include_inactive: bool = False,
        task_type: str | None = None,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: list[Any] = []
        if not include_inactive:
            where.append("status = 'active'")
        if task_type is not None:
            where.append("task_type = ?")
            params.append(task_type)

        sql = "SELECT * FROM procedural_memories"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY procedural_id ASC"

        with _connect(self.path) as connection:
            rows = connection.execute(sql, params).fetchall()
        return [_procedural_row_to_dict(row) for row in rows]

    def list_values(self, table_name: str) -> list[dict[str, Any]]:
        allowed = {"paper_tags", "paper_topics", "paper_methods", "paper_datasets", "paper_images"}
        if table_name not in allowed:
            raise ValueError(f"unsupported table: {table_name}")
        with _connect(self.path) as connection:
            rows = connection.execute(f"SELECT * FROM {table_name} ORDER BY rowid ASC").fetchall()
        return [dict(row) for row in rows]


def _resolve_db_path(db_path: str | Path | None) -> Path:
    if db_path is None:
        return load_config().sqlite_path
    path = Path(db_path).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode=MEMORY")
    return connection


def _create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS papers (
            paper_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            authors_json TEXT NOT NULL DEFAULT '[]',
            publish_date TEXT,
            domain TEXT,
            technical_route TEXT,
            note_path TEXT,
            links_json TEXT NOT NULL DEFAULT '{}',
            read_status TEXT NOT NULL DEFAULT 'unread',
            rating REAL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS paper_tags (
            paper_id TEXT NOT NULL,
            value TEXT NOT NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, value)
        );

        CREATE TABLE IF NOT EXISTS paper_topics (
            paper_id TEXT NOT NULL,
            value TEXT NOT NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, value)
        );

        CREATE TABLE IF NOT EXISTS paper_methods (
            paper_id TEXT NOT NULL,
            value TEXT NOT NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, value)
        );

        CREATE TABLE IF NOT EXISTS paper_datasets (
            paper_id TEXT NOT NULL,
            value TEXT NOT NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, value)
        );

        CREATE TABLE IF NOT EXISTS paper_memories (
            memory_id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id TEXT NOT NULL,
            memory_type TEXT NOT NULL,
            section TEXT,
            content TEXT NOT NULL,
            confidence REAL,
            source_type TEXT,
            status TEXT NOT NULL DEFAULT 'draft',
            task_type TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, memory_type, section, content)
        );

        CREATE TABLE IF NOT EXISTS memory_evidence (
            evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            paper_id TEXT NOT NULL,
            evidence_type TEXT NOT NULL,
            section TEXT,
            page INTEGER,
            chunk_id TEXT,
            path TEXT,
            caption TEXT,
            FOREIGN KEY (memory_id) REFERENCES paper_memories(memory_id) ON DELETE CASCADE,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS procedural_memories (
            procedural_id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id TEXT,
            task_type TEXT NOT NULL,
            trigger_examples_json TEXT NOT NULL DEFAULT '[]',
            workflow_json TEXT NOT NULL DEFAULT '[]',
            required_filters_json TEXT NOT NULL DEFAULT '[]',
            default_limit INTEGER,
            confidence REAL,
            status TEXT NOT NULL DEFAULT 'draft',
            last_used_at TEXT,
            usefulness_score REAL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, task_type, workflow_json)
        );

        CREATE TABLE IF NOT EXISTS memory_conflicts (
            conflict_id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            conflicting_memory_id INTEGER,
            paper_id TEXT NOT NULL,
            reason TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (memory_id) REFERENCES paper_memories(memory_id) ON DELETE CASCADE,
            FOREIGN KEY (conflicting_memory_id) REFERENCES paper_memories(memory_id) ON DELETE SET NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS paper_images (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id TEXT NOT NULL,
            path TEXT NOT NULL,
            source TEXT NOT NULL,
            image_type TEXT NOT NULL,
            caption TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(paper_id) ON DELETE CASCADE,
            UNIQUE (paper_id, path)
        );
        """
    )


_PAPER_OPTIONAL_FIELDS = (
    ("authors", "authors_json"),
    ("publish_date", "publish_date"),
    ("domain", "domain"),
    ("technical_route", "technical_route"),
    ("note_path", "note_path"),
    ("links", "links_json"),
    ("read_status", "read_status"),
    ("rating", "rating"),
)


def _upsert_paper(connection: sqlite3.Connection, paper: dict[str, Any]) -> None:
    paper_id = _required_text(paper, "paper_id")
    title = _required_text(paper, "title")
    update_columns = ["title = excluded.title"]
    update_columns.extend(
        f"{column_name} = excluded.{column_name}"
        for key, column_name in _PAPER_OPTIONAL_FIELDS
        if key in paper
    )
    update_columns.append("updated_at = CURRENT_TIMESTAMP")

    connection.execute(
        f"""
        INSERT INTO papers (
            paper_id, title, authors_json, publish_date, domain,
            technical_route, note_path, links_json, read_status,
            rating, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), CURRENT_TIMESTAMP)
        ON CONFLICT(paper_id) DO UPDATE SET
            {", ".join(update_columns)}
        """,
        (
            paper_id,
            title,
            _json_dumps(paper["authors"] if "authors" in paper else []),
            paper.get("publish_date"),
            paper.get("domain"),
            paper.get("technical_route"),
            paper.get("note_path"),
            _json_dumps(paper["links"] if "links" in paper else {}),
            paper.get("read_status", "unread"),
            paper.get("rating"),
            paper.get("created_at"),
        ),
    )


def _replace_paper_children(connection: sqlite3.Connection, paper_id: str) -> None:
    for table_name in (
        "paper_tags",
        "paper_topics",
        "paper_methods",
        "paper_datasets",
        "paper_images",
        "paper_memories",
        "procedural_memories",
    ):
        connection.execute(f"DELETE FROM {table_name} WHERE paper_id = ?", (paper_id,))


def _insert_values(
    connection: sqlite3.Connection,
    table_name: str,
    paper_id: str,
    values: list[Any],
) -> None:
    for value in _normalize_values(values):
        connection.execute(
            f"INSERT OR IGNORE INTO {table_name} (paper_id, value) VALUES (?, ?)",
            (paper_id, value),
        )


def _insert_images(connection: sqlite3.Connection, paper_id: str, images: list[dict[str, Any]]) -> None:
    for image in images:
        connection.execute(
            """
            INSERT OR REPLACE INTO paper_images (
                paper_id, path, source, image_type, caption, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                paper_id,
                image["path"],
                image["source"],
                image["image_type"],
                image["caption"],
                image["created_at"],
            ),
        )


def _insert_summary_memories(
    connection: sqlite3.Connection,
    paper_id: str,
    summary: dict[str, dict[str, Any]],
) -> dict[str, int]:
    memory_ids: dict[str, int] = {}
    for section, entry in summary.items():
        cursor = connection.execute(
            """
            INSERT INTO paper_memories (
                paper_id, memory_type, section, content, confidence,
                source_type, status, task_type
            )
            VALUES (?, 'semantic', ?, ?, ?, ?, ?, ?)
            """,
            (
                paper_id,
                section,
                entry["content"],
                entry["confidence"],
                entry["source_type"],
                entry["memory_status"],
                entry["task_type"],
            ),
        )
        memory_id = int(cursor.lastrowid)
        memory_ids[section] = memory_id
        _insert_memory_evidence(connection, memory_id, paper_id, entry.get("evidence_refs", []))
        if entry["memory_status"] == "conflict":
            connection.execute(
                """
                INSERT INTO memory_conflicts (memory_id, paper_id, reason)
                VALUES (?, ?, ?)
                """,
                (memory_id, paper_id, "summary memory marked as conflict"),
            )
    return memory_ids


def _insert_memory_evidence(
    connection: sqlite3.Connection,
    memory_id: int,
    paper_id: str,
    evidence_refs: list[dict[str, Any]],
) -> None:
    for evidence in evidence_refs:
        connection.execute(
            """
            INSERT INTO memory_evidence (
                memory_id, paper_id, evidence_type, section, page,
                chunk_id, path, caption
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                memory_id,
                paper_id,
                evidence["type"],
                evidence.get("section"),
                evidence.get("page"),
                evidence.get("chunk_id"),
                evidence.get("path"),
                evidence.get("caption"),
            ),
        )


def _insert_procedural_memories(
    connection: sqlite3.Connection,
    paper_id: str,
    candidates: list[dict[str, Any]],
) -> None:
    for candidate in candidates:
        connection.execute(
            """
            INSERT OR REPLACE INTO procedural_memories (
                paper_id, task_type, trigger_examples_json, workflow_json,
                required_filters_json, default_limit, confidence, status,
                last_used_at, usefulness_score
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                paper_id,
                candidate["task_type"],
                _json_dumps(candidate.get("trigger_examples", [])),
                _json_dumps(candidate["workflow"]),
                _json_dumps(candidate.get("required_filters", [])),
                candidate.get("default_limit"),
                candidate["confidence"],
                candidate["memory_status"],
                candidate.get("last_used_at"),
                candidate.get("usefulness_score", 0),
            ),
        )


def _extract_tags(data: dict[str, Any]) -> list[str]:
    classification = data.get("classification", {})
    entities = data.get("entities", {})
    tags: list[Any] = []
    tags.extend(classification.get("task_types", []))
    tags.extend(entities.get("tags", []))
    tags.extend(entities.get("keywords", []))
    return _normalize_values(tags)


def _extract_entity_values(data: dict[str, Any], key: str) -> list[str]:
    entities = data.get("entities", {})
    return _normalize_values(entities.get(key, []))


def _normalize_values(values: list[Any]) -> list[str]:
    normalized: list[str] = []
    for item in values:
        if isinstance(item, str):
            value = item.strip()
        elif isinstance(item, dict):
            value = str(item.get("name") or item.get("value") or "").strip()
        else:
            value = str(item).strip()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def _paper_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["authors"] = _json_loads(data.pop("authors_json"), [])
    data["links"] = _json_loads(data.pop("links_json"), {})
    return data


def _memory_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def _procedural_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["trigger_examples"] = _json_loads(data.pop("trigger_examples_json"), [])
    data["workflow"] = _json_loads(data.pop("workflow_json"), [])
    data["required_filters"] = _json_loads(data.pop("required_filters_json"), [])
    return data


def _required_text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} is required")
    return value


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _json_loads(value: str, default: Any) -> Any:
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default
