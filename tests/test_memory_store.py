from __future__ import annotations

from pathlib import Path

import pytest

from src.memory_store import MemoryRecord, MemoryStore


def _store(tmp_path: Path) -> MemoryStore:
    return MemoryStore(
        persist_dir=tmp_path / "chroma",
        collection_name="test_memories",
        embedding_function_name="deterministic",
    )


def test_add_memory_and_query_returns_relevant_active_memory(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_memory(
        MemoryRecord(
            memory_id="m-video-1",
            content="Video generation with LLM planning improves text to video alignment.",
            paper_id="paper-1",
            title="LLM Video Planner",
            domain="video generation",
            topics=["LLM", "text-to-video"],
            memory_type="semantic",
            section="method",
            confidence=0.91,
            status="active",
            source_type="llm_extracted_with_evidence",
            task_type="paper_summary",
            evidence_refs=[{"type": "text_chunk", "page": 3, "chunk_id": "c3"}],
            note_path="notes/paper-1.md",
        )
    )

    results = store.query("LLM video generation alignment", top_k=3)

    assert [result.memory_id for result in results] == ["m-video-1"]
    assert results[0].record.paper_id == "paper-1"
    assert results[0].record.topics == ["LLM", "text-to-video"]
    assert results[0].record.evidence_refs == [{"type": "text_chunk", "page": 3, "chunk_id": "c3"}]
    assert results[0].distance is None or results[0].distance >= 0


def test_default_query_excludes_inactive_and_low_confidence_memories(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_memories(
        [
            MemoryRecord(
                memory_id="active",
                content="Active diffusion paper memory about image editing.",
                paper_id="paper-active",
                title="Active Paper",
                domain="image editing",
                topics=["diffusion"],
                memory_type="semantic",
                section="summary",
                confidence=0.7,
                status="active",
                source_type="paper_text",
                task_type="paper_summary",
            ),
            MemoryRecord(
                memory_id="draft",
                content="Draft diffusion paper memory should stay out of normal QA.",
                paper_id="paper-draft",
                title="Draft Paper",
                domain="image editing",
                topics=["diffusion"],
                memory_type="semantic",
                section="summary",
                confidence=0.95,
                status="draft",
                source_type="llm_extracted_with_evidence",
                task_type="paper_summary",
            ),
            MemoryRecord(
                memory_id="low-confidence",
                content="Low confidence diffusion paper memory should be hidden.",
                paper_id="paper-low",
                title="Low Paper",
                domain="image editing",
                topics=["diffusion"],
                memory_type="semantic",
                section="summary",
                confidence=0.69,
                status="active",
                source_type="paper_text",
                task_type="paper_summary",
            ),
            MemoryRecord(
                memory_id="conflict",
                content="Conflict diffusion paper memory should be hidden.",
                paper_id="paper-conflict",
                title="Conflict Paper",
                domain="image editing",
                topics=["diffusion"],
                memory_type="semantic",
                section="summary",
                confidence=0.99,
                status="conflict",
                source_type="paper_text",
                task_type="paper_summary",
            ),
        ]
    )

    default_results = store.query("diffusion paper memory", top_k=10)
    permissive_results = store.query(
        "diffusion paper memory",
        top_k=10,
        include_inactive=True,
        min_confidence=0.0,
    )

    assert [result.memory_id for result in default_results] == ["active"]
    assert {result.memory_id for result in permissive_results} == {
        "active",
        "draft",
        "low-confidence",
        "conflict",
    }


def test_include_inactive_still_applies_min_confidence(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_memories(
        [
            MemoryRecord(
                memory_id="high-draft",
                content="Draft memory with strong evidence about video retrieval.",
                paper_id="paper-high",
                title="High Draft",
                domain="retrieval",
                topics=["video retrieval"],
                memory_type="semantic",
                section="summary",
                confidence=0.9,
                status="draft",
                source_type="llm_extracted_with_evidence",
                task_type="paper_summary",
            ),
            MemoryRecord(
                memory_id="low-draft",
                content="Draft memory with weak evidence about video retrieval.",
                paper_id="paper-low",
                title="Low Draft",
                domain="retrieval",
                topics=["video retrieval"],
                memory_type="semantic",
                section="summary",
                confidence=0.4,
                status="draft",
                source_type="llm_extracted_with_evidence",
                task_type="paper_summary",
            ),
        ]
    )

    results = store.query(
        "video retrieval evidence",
        top_k=10,
        include_inactive=True,
        min_confidence=0.8,
    )

    assert [result.memory_id for result in results] == ["high-draft"]


def test_query_supports_metadata_filters(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_memories(
        [
            MemoryRecord(
                memory_id="semantic-summary",
                content="Transformer survey summary for retrieval augmented generation.",
                paper_id="paper-rag",
                title="RAG Survey",
                domain="retrieval",
                topics=["RAG"],
                memory_type="semantic",
                section="summary",
                confidence=0.88,
                status="active",
                source_type="paper_text",
                task_type="paper_summary",
            ),
            MemoryRecord(
                memory_id="procedural-search",
                content="Use SQLite filters before Chroma reranking for paper search.",
                paper_id="workflow",
                title="Paper Search Workflow",
                domain="workflow",
                topics=["search"],
                memory_type="procedural",
                section="workflow",
                confidence=0.9,
                status="active",
                source_type="user_note",
                task_type="paper_search",
            ),
        ]
    )

    results = store.query(
        "paper search reranking",
        top_k=10,
        filters={
            "memory_type": "procedural",
            "task_type": "paper_search",
            "source_type": "user_note",
            "paper_id": "workflow",
            "status": "active",
            "min_confidence": 0.8,
        },
    )

    assert [result.memory_id for result in results] == ["procedural-search"]


def test_get_delete_and_reset_memory(tmp_path: Path) -> None:
    store = _store(tmp_path)
    record = MemoryRecord(
        memory_id="m-delete",
        content="Memory that can be fetched and removed.",
        paper_id="paper-delete",
        title="Delete Paper",
        domain="maintenance",
        topics=["cleanup"],
        memory_type="episodic",
        section="chunk",
        confidence=0.8,
        status="active",
        source_type="paper_text",
        task_type="paper_summary",
    )
    store.add_memory(record)

    assert store.get("m-delete") == record
    store.delete("m-delete")
    assert store.get("m-delete") is None

    store.add_memory(record)
    store.reset()
    assert store.query("Memory that can be fetched", include_inactive=True, min_confidence=0.0) == []


def test_invalid_memory_record_rejects_missing_required_fields(tmp_path: Path) -> None:
    store = _store(tmp_path)

    with pytest.raises(ValueError, match="paper_id is required"):
        store.add_memory(
            MemoryRecord(
                memory_id="bad",
                content="Missing paper id.",
                paper_id="",
                title="Bad",
                domain="test",
                topics=["test"],
                memory_type="semantic",
                section="summary",
                confidence=0.8,
                status="active",
                source_type="paper_text",
                task_type="paper_summary",
            )
        )
