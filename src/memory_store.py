from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import chromadb

from src.config import load_config


DEFAULT_COLLECTION_NAME = "paper_memories"
DEFAULT_MIN_CONFIDENCE = 0.7
INACTIVE_STATUSES = {"draft", "rejected", "conflict"}


@dataclass(frozen=True)
class MemoryRecord:
    memory_id: str
    content: str
    paper_id: str
    title: str
    domain: str
    topics: list[str]
    memory_type: str
    section: str
    confidence: float
    status: str
    source_type: str
    task_type: str
    evidence_refs: list[dict[str, Any]] = field(default_factory=list)
    note_path: str = ""
    last_used_at: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


@dataclass(frozen=True)
class MemorySearchResult:
    memory_id: str
    content: str
    record: MemoryRecord
    distance: float | None = None


class DeterministicEmbeddingFunction:
    """Local embedding function for stable offline tests and demos."""

    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    @staticmethod
    def name() -> str:
        return "deterministic"

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "DeterministicEmbeddingFunction":
        return DeterministicEmbeddingFunction(dimensions=int(config.get("dimensions", 64)))

    def is_legacy(self) -> bool:
        return False

    def default_space(self) -> str:
        return "l2"

    def supported_spaces(self) -> list[str]:
        return ["l2"]

    def get_config(self) -> dict[str, int]:
        return {"dimensions": self.dimensions}

    def embed_query(self, input: list[str]) -> list[list[float]]:  # noqa: A002 - Chroma protocol name.
        return self(input)

    def embed_documents(self, input: list[str]) -> list[list[float]]:  # noqa: A002 - Chroma protocol name.
        return self(input)

    def __call__(self, input: list[str]) -> list[list[float]]:  # noqa: A002 - Chroma protocol name.
        return [_embed_text(text, self.dimensions) for text in input]


class MemoryStore:
    """Chroma-backed long-term semantic memory store."""

    def __init__(
        self,
        persist_dir: str | Path | None = None,
        *,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        embedding_function: Any | None = None,
        embedding_function_name: str = "deterministic",
        client: Any | None = None,
    ) -> None:
        self.persist_dir = _resolve_persist_dir(persist_dir)
        self.collection_name = collection_name
        self.embedding_function = embedding_function or _build_embedding_function(embedding_function_name)
        self.client_mode = "injected"
        self._client = client or self._build_client()
        self._collection = self._get_collection()

    def add_memory(self, record: MemoryRecord) -> str:
        self.add_memories([record])
        return record.memory_id

    def add_memories(self, records: list[MemoryRecord]) -> list[str]:
        if not records:
            return []

        for record in records:
            _validate_record(record)

        self._collection.upsert(
            ids=[record.memory_id for record in records],
            documents=[record.content for record in records],
            metadatas=[_record_to_metadata(record) for record in records],
        )
        return [record.memory_id for record in records]

    def query(
        self,
        question: str,
        *,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
        include_inactive: bool = False,
        min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    ) -> list[MemorySearchResult]:
        if top_k < 1:
            return []

        filter_values = dict(filters or {})
        if "min_confidence" in filter_values:
            min_confidence = float(filter_values.pop("min_confidence"))
        where = _build_chroma_where(filter_values)
        n_results = max(top_k * 5, top_k, 20)
        result = self._collection.query(
            query_texts=[question],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        return _search_results_from_chroma(
            result,
            top_k=top_k,
            include_inactive=include_inactive,
            min_confidence=min_confidence,
        )

    def get(self, memory_id: str) -> MemoryRecord | None:
        result = self._collection.get(
            ids=[memory_id],
            include=["documents", "metadatas"],
        )
        ids = result.get("ids", [])
        if not ids:
            return None
        metadatas = result.get("metadatas") or []
        documents = result.get("documents") or []
        if not metadatas or not documents:
            return None
        return _record_from_metadata(str(ids[0]), str(documents[0]), metadatas[0])

    def delete(self, memory_id: str) -> None:
        self._collection.delete(ids=[memory_id])

    def reset(self) -> None:
        try:
            self._client.delete_collection(self.collection_name)
        except Exception:
            pass
        self._collection = self._get_collection()

    def _build_client(self) -> Any:
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        try:
            client = chromadb.PersistentClient(path=str(self.persist_dir))
            self.client_mode = "persistent"
            return client
        except Exception:
            self.client_mode = "ephemeral"
            return chromadb.EphemeralClient()

    def _get_collection(self) -> Any:
        return self._client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_function,
        )


def _resolve_persist_dir(persist_dir: str | Path | None) -> Path:
    if persist_dir is None:
        return load_config().chroma_dir
    return Path(persist_dir).expanduser().resolve()


def _build_embedding_function(name: str) -> Any:
    if name == "deterministic":
        return DeterministicEmbeddingFunction()
    raise ValueError(f"unsupported embedding function: {name}")


def _validate_record(record: MemoryRecord) -> None:
    for field_name in ("memory_id", "content", "paper_id", "title", "domain"):
        value = getattr(record, field_name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} is required")
    if not record.topics:
        raise ValueError("topics is required")
    if not 0 <= record.confidence <= 1:
        raise ValueError("confidence must be between 0 and 1")


def _record_to_metadata(record: MemoryRecord) -> dict[str, str | float]:
    return {
        "paper_id": record.paper_id,
        "title": record.title,
        "domain": record.domain,
        "topics": _json_dumps(record.topics),
        "memory_type": record.memory_type,
        "section": record.section,
        "confidence": float(record.confidence),
        "status": record.status,
        "source_type": record.source_type,
        "task_type": record.task_type,
        "evidence_refs": _json_dumps(record.evidence_refs),
        "note_path": record.note_path,
        "last_used_at": record.last_used_at or "",
        "created_at": record.created_at,
    }


def _record_from_metadata(memory_id: str, content: str, metadata: dict[str, Any]) -> MemoryRecord:
    last_used_at = metadata.get("last_used_at") or None
    return MemoryRecord(
        memory_id=memory_id,
        content=content,
        paper_id=str(metadata.get("paper_id", "")),
        title=str(metadata.get("title", "")),
        domain=str(metadata.get("domain", "")),
        topics=_json_loads(str(metadata.get("topics", "[]")), []),
        memory_type=str(metadata.get("memory_type", "")),
        section=str(metadata.get("section", "")),
        confidence=float(metadata.get("confidence", 0)),
        status=str(metadata.get("status", "")),
        source_type=str(metadata.get("source_type", "")),
        task_type=str(metadata.get("task_type", "")),
        evidence_refs=_json_loads(str(metadata.get("evidence_refs", "[]")), []),
        note_path=str(metadata.get("note_path", "")),
        last_used_at=str(last_used_at) if last_used_at is not None else None,
        created_at=str(metadata.get("created_at", "")),
    )


def _build_chroma_where(filters: dict[str, Any]) -> dict[str, Any] | None:
    equality_fields = ("status", "source_type", "task_type", "paper_id", "memory_type")
    clauses = [{field_name: filters[field_name]} for field_name in equality_fields if field_name in filters]
    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def _search_results_from_chroma(
    result: dict[str, Any],
    *,
    top_k: int,
    include_inactive: bool,
    min_confidence: float,
) -> list[MemorySearchResult]:
    ids = (result.get("ids") or [[]])[0]
    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]

    results: list[MemorySearchResult] = []
    for memory_id, content, metadata, distance in zip(ids, documents, metadatas, distances, strict=False):
        record = _record_from_metadata(str(memory_id), str(content), metadata)
        if not include_inactive and record.status in INACTIVE_STATUSES:
            continue
        if record.confidence < min_confidence:
            continue
        results.append(
            MemorySearchResult(
                memory_id=record.memory_id,
                content=record.content,
                record=record,
                distance=float(distance) if distance is not None else None,
            )
        )
        if len(results) >= top_k:
            break
    return results


def _embed_text(text: str, dimensions: int) -> list[float]:
    vector = [0.0] * dimensions
    for token in _tokenize(text):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        vector[index] += 1.0
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+", text.lower())


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _json_loads(value: str, default: Any) -> Any:
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default
