import sqlite3
from pathlib import Path
from uuid import uuid4

from src.knowledge_schema import (
    EvidenceRef,
    KnowledgeClassification,
    KnowledgeMetadata,
    PaperKnowledge,
    SemanticSummaryEntry,
)
from src.paper_db import PaperDatabase, init_db


def project_workspace() -> Path:
    path = Path("test_workspaces") / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def db_path() -> Path:
    return project_workspace() / "paper_memory.sqlite3"


def valid_knowledge() -> PaperKnowledge:
    return PaperKnowledge(
        metadata=KnowledgeMetadata(
            paper_id="arXiv:2401.00001",
            title="A Test Paper",
            authors=["Ada Lovelace", "Grace Hopper"],
            publish_date="2024-01-01",
            note_path="papers/test/a-test-paper.md",
            created_at="2026-05-25T12:00:00+00:00",
            links={"pdf": "https://example.test/paper.pdf"},
        ),
        classification=KnowledgeClassification(
            domain="video generation",
            topics=["LLM", "text-to-video"],
            task_types=["paper_summary"],
            technical_route="LLM-guided generation",
        ),
        summary={
            "background": SemanticSummaryEntry(
                content="The paper studies controllable video generation.",
                confidence=0.82,
                source_type="llm_extracted_with_evidence",
                memory_status="active",
                task_type="paper_summary",
                evidence_refs=[
                    EvidenceRef(
                        type="text_chunk",
                        section="introduction",
                        page=1,
                        chunk_id="chunk_001",
                    ),
                    EvidenceRef(
                        type="image",
                        path="images/framework.png",
                        caption="overall framework",
                    ),
                ],
            ),
            "limitations": SemanticSummaryEntry(
                content="The model still has temporal consistency limits.",
                confidence=0.55,
                source_type="llm_inferred",
                memory_status="active",
                task_type="paper_summary",
                evidence_refs=[],
            ),
            "rejected_note": SemanticSummaryEntry(
                content="This weak note should not appear by default.",
                confidence=0.2,
                source_type="llm_extracted_with_evidence",
                memory_status="rejected",
                task_type="paper_summary",
                evidence_refs=[
                    EvidenceRef(
                        type="text_chunk",
                        section="discussion",
                        page=8,
                        chunk_id="chunk_008",
                    )
                ],
            ),
            "conflict_note": SemanticSummaryEntry(
                content="This conflicting note should not appear by default.",
                confidence=0.9,
                source_type="llm_extracted_with_evidence",
                memory_status="conflict",
                task_type="paper_summary",
                evidence_refs=[
                    EvidenceRef(
                        type="text_chunk",
                        section="results",
                        page=6,
                        chunk_id="chunk_006",
                    )
                ],
            ),
        },
        entities={
            "methods": ["prompt planning", "diffusion guidance"],
            "datasets": ["MSR-VTT", "WebVid"],
            "models": ["VideoGPT"],
        },
        evaluation={"overall": 7.8},
        images=[
            {
                "path": "images/framework.png",
                "source": "pdf-figure",
                "image_type": "architecture",
                "caption": "overall framework",
                "created_at": "2026-05-25T12:00:00+00:00",
            }
        ],
        procedural_candidates=[
            {
                "task_type": "find_read_papers_by_topic",
                "trigger_examples": ["find read video generation papers"],
                "workflow": ["filter_read_status", "filter_topic", "return_notes"],
                "required_filters": ["read_status", "topic"],
                "default_limit": 3,
                "confidence": 0.7,
                "memory_status": "draft",
            }
        ],
    )


def test_schema_initialization_creates_expected_tables():
    path = db_path()

    init_db(path)

    with sqlite3.connect(path) as connection:
        table_names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert {
        "papers",
        "paper_tags",
        "paper_topics",
        "paper_methods",
        "paper_datasets",
        "paper_memories",
        "memory_evidence",
        "procedural_memories",
        "memory_conflicts",
        "paper_images",
    }.issubset(table_names)


def test_upsert_same_paper_updates_metadata_and_read_status_without_duplicate_rows():
    database = PaperDatabase(db_path())
    database.upsert_paper(
        {
            "paper_id": "arXiv:2401.00001",
            "title": "Original Title",
            "domain": "video generation",
            "read_status": "queued",
        }
    )
    database.upsert_paper(
        {
            "paper_id": "arXiv:2401.00001",
            "title": "Updated Title",
            "domain": "video generation",
            "read_status": "analyzed",
            "note_path": "papers/updated.md",
        }
    )

    papers = database.query_papers(read_status="analyzed")

    assert len(papers) == 1
    assert papers[0]["paper_id"] == "arXiv:2401.00001"
    assert papers[0]["title"] == "Updated Title"
    assert papers[0]["read_status"] == "analyzed"
    assert papers[0]["note_path"] == "papers/updated.md"


def test_partial_upsert_preserves_omitted_optional_metadata_until_explicitly_changed():
    database = PaperDatabase(db_path())
    database.upsert_paper(
        {
            "paper_id": "arXiv:2401.00002",
            "title": "Complete Metadata",
            "authors": ["Ada Lovelace", "Grace Hopper"],
            "publish_date": "2024-02-02",
            "domain": "robotics",
            "technical_route": "embodied planning",
            "note_path": "papers/complete.md",
            "links": {"pdf": "https://example.test/complete.pdf"},
            "read_status": "queued",
            "rating": 8.5,
        }
    )

    database.upsert_paper(
        {
            "paper_id": "arXiv:2401.00002",
            "title": "Partial Update",
            "read_status": "analyzed",
        }
    )

    paper = database.query_papers(read_status="analyzed")[0]
    assert paper["title"] == "Partial Update"
    assert paper["read_status"] == "analyzed"
    assert paper["authors"] == ["Ada Lovelace", "Grace Hopper"]
    assert paper["publish_date"] == "2024-02-02"
    assert paper["domain"] == "robotics"
    assert paper["technical_route"] == "embodied planning"
    assert paper["note_path"] == "papers/complete.md"
    assert paper["links"] == {"pdf": "https://example.test/complete.pdf"}
    assert paper["rating"] == 8.5

    database.upsert_paper(
        {
            "paper_id": "arXiv:2401.00002",
            "title": "Explicit Clear",
            "authors": [],
            "publish_date": None,
            "domain": "robotics",
            "technical_route": None,
            "note_path": None,
            "links": {},
            "rating": None,
        }
    )

    paper = database.query_papers(domain="robotics")[0]
    assert paper["title"] == "Explicit Clear"
    assert paper["read_status"] == "analyzed"
    assert paper["authors"] == []
    assert paper["publish_date"] is None
    assert paper["technical_route"] is None
    assert paper["note_path"] is None
    assert paper["links"] == {}
    assert paper["rating"] is None


def test_write_paper_knowledge_stores_structured_records_memories_and_evidence():
    database = PaperDatabase(db_path())

    result = database.write_paper_knowledge(valid_knowledge(), read_status="analyzed")

    paper = database.query_papers(read_status="analyzed")[0]
    memories = database.query_memories(include_inactive=True)
    evidence = database.get_memory_evidence(result.memory_ids["background"])
    procedures = database.query_procedural_memories(include_inactive=True)

    assert paper["authors"] == ["Ada Lovelace", "Grace Hopper"]
    assert paper["links"] == {"pdf": "https://example.test/paper.pdf"}
    assert [row["value"] for row in database.list_values("paper_topics")] == [
        "LLM",
        "text-to-video",
    ]
    assert {row["value"] for row in database.list_values("paper_methods")} == {
        "diffusion guidance",
        "prompt planning",
    }
    assert {row["value"] for row in database.list_values("paper_datasets")} == {
        "MSR-VTT",
        "WebVid",
    }
    assert database.list_values("paper_images")[0]["path"] == "images/framework.png"
    assert {memory["status"] for memory in memories} == {"active", "draft", "rejected", "conflict"}
    assert [item["evidence_type"] for item in evidence] == ["text_chunk", "image"]
    assert procedures[0]["task_type"] == "find_read_papers_by_topic"
    assert procedures[0]["workflow"] == ["filter_read_status", "filter_topic", "return_notes"]


def test_default_active_memory_query_excludes_draft_rejected_and_conflict():
    database = PaperDatabase(db_path())
    database.write_paper_knowledge(valid_knowledge(), read_status="analyzed")

    memories = database.query_memories()

    assert [memory["section"] for memory in memories] == ["background"]
    assert memories[0]["status"] == "active"


def test_filtering_by_topic_method_dataset_domain_and_read_status():
    database = PaperDatabase(db_path())
    database.write_paper_knowledge(valid_knowledge(), read_status="analyzed")

    assert len(database.query_papers(read_status="analyzed")) == 1
    assert len(database.query_papers(domain="video generation")) == 1
    assert len(database.query_papers(topic="LLM")) == 1
    assert len(database.query_papers(method="prompt planning")) == 1
    assert len(database.query_papers(dataset="MSR-VTT")) == 1
    assert database.query_papers(topic="robotics") == []
    assert database.query_papers(method="transformer pruning") == []
    assert database.query_papers(dataset="ImageNet") == []


def test_evidence_chain_query_returns_text_and_image_evidence_for_memory():
    database = PaperDatabase(db_path())
    result = database.write_paper_knowledge(valid_knowledge(), read_status="analyzed")

    evidence = database.get_memory_evidence(result.memory_ids["background"])

    assert evidence == [
        {
            "evidence_type": "text_chunk",
            "section": "introduction",
            "page": 1,
            "chunk_id": "chunk_001",
            "path": None,
            "caption": None,
        },
        {
            "evidence_type": "image",
            "section": None,
            "page": None,
            "chunk_id": None,
            "path": "images/framework.png",
            "caption": "overall framework",
        },
    ]
