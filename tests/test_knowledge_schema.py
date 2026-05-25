import json
from pathlib import Path
from uuid import uuid4

import pytest

from src.image_extractor import ExtractedImageRecord
from src.knowledge_schema import (
    EvidenceRef,
    KnowledgeClassification,
    KnowledgeMetadata,
    PaperKnowledge,
    SemanticSummaryEntry,
    ValidationError,
    image_record_to_json,
    read_paper_knowledge,
    validate_paper_knowledge,
    write_paper_knowledge,
)


def project_workspace() -> Path:
    path = Path("test_workspaces") / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def valid_knowledge() -> PaperKnowledge:
    return PaperKnowledge(
        metadata=KnowledgeMetadata(
            paper_id="arXiv:2401.00001",
            title="A Test Paper",
            authors=["Ada Lovelace"],
            publish_date="2024-01-01",
            note_path="papers/test/a-test-paper.md",
            created_at="2026-05-25T12:00:00+00:00",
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
                    )
                ],
            ),
            "limitations": SemanticSummaryEntry(
                content="Limitations are inferred from the analysis.",
                confidence=0.55,
                source_type="llm_inferred",
                memory_status="active",
                task_type="paper_summary",
                evidence_refs=[],
            ),
        },
        entities={"methods": ["prompt planning"]},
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
        relations=[],
        procedural_candidates=[
            {
                "task_type": "paper_compare",
                "workflow": ["retrieve_related_papers", "compare_methods"],
                "confidence": 0.7,
                "memory_status": "draft",
            }
        ],
    )


def test_valid_knowledge_serializes_to_json_and_reads_back():
    workspace = project_workspace()
    knowledge = valid_knowledge()

    data = knowledge.to_dict()
    encoded = json.dumps(data, ensure_ascii=False)
    decoded = PaperKnowledge.from_dict(json.loads(encoded))
    output_path = write_paper_knowledge(knowledge, workspace)
    read_back = read_paper_knowledge(output_path)

    assert decoded.to_dict() == data
    assert read_back.to_dict() == data
    assert output_path.name == "paper_knowledge.json"


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda data: data["metadata"].pop("paper_id"), "metadata.paper_id is required"),
        (lambda data: data["metadata"].pop("title"), "metadata.title is required"),
        (lambda data: data["classification"].pop("domain"), "classification.domain is required"),
        (lambda data: data["classification"].pop("topics"), "classification.topics is required"),
        (lambda data: data.pop("summary"), "summary is required"),
        (lambda data: data["metadata"].pop("note_path"), "metadata.note_path is required"),
        (lambda data: data["metadata"].pop("created_at"), "metadata.created_at is required"),
        (
            lambda data: data["summary"]["background"].pop("memory_status"),
            "summary.background.memory_status is required",
        ),
    ],
)
def test_missing_required_fields_raise_clear_validation_errors(mutate, message):
    data = valid_knowledge().to_dict()
    mutate(data)

    with pytest.raises(ValidationError, match=message):
        validate_paper_knowledge(data)


def test_llm_inferred_summary_without_evidence_is_coerced_to_draft():
    knowledge = valid_knowledge()
    data = validate_paper_knowledge(knowledge.to_dict())

    assert data["summary"]["limitations"]["source_type"] == "llm_inferred"
    assert data["summary"]["limitations"]["evidence_refs"] == []
    assert data["summary"]["limitations"]["memory_status"] == "draft"


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (
            lambda data: data["procedural_candidates"][0].pop("memory_status"),
            r"procedural_candidates\[0\]\.memory_status is required",
        ),
        (
            lambda data: data["procedural_candidates"][0].__setitem__("memory_status", " "),
            r"procedural_candidates\[0\]\.memory_status is required",
        ),
        (
            lambda data: data["procedural_candidates"].__setitem__(0, "paper_compare"),
            r"procedural_candidates\[0\] must be an object",
        ),
        (
            lambda data: data["procedural_candidates"][0].__setitem__("workflow", []),
            r"procedural_candidates\[0\]\.workflow is required",
        ),
        (
            lambda data: data["procedural_candidates"][0].__setitem__("confidence", "high"),
            r"procedural_candidates\[0\]\.confidence must be a number",
        ),
    ],
)
def test_procedural_candidates_validate_required_fields(mutate, message):
    data = valid_knowledge().to_dict()
    mutate(data)

    with pytest.raises(ValidationError, match=message):
        validate_paper_knowledge(data)


def test_evidence_ref_rejects_unknown_stage_five_type():
    data = valid_knowledge().to_dict()
    data["summary"]["background"]["evidence_refs"][0]["type"] = "unknown"

    with pytest.raises(
        ValidationError,
        match=r"summary\.background\.evidence_refs\[0\]\.type must be one of: text_chunk, image",
    ):
        validate_paper_knowledge(data)


def test_image_record_conversion_includes_stage_four_fields():
    record = ExtractedImageRecord(
        path=Path("papers/test/images/framework.png"),
        source="pdf-figure",
        image_type="architecture",
        caption="overall framework",
        created_at="2026-05-25T12:00:00+00:00",
    )

    assert image_record_to_json(record) == {
        "path": "papers/test/images/framework.png",
        "source": "pdf-figure",
        "image_type": "architecture",
        "caption": "overall framework",
        "created_at": "2026-05-25T12:00:00+00:00",
    }


def test_write_helper_creates_paper_knowledge_json():
    workspace = project_workspace()

    output_path = write_paper_knowledge(valid_knowledge(), workspace)

    assert output_path == workspace / "paper_knowledge.json"
    assert output_path.exists()
