from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from os import PathLike
from pathlib import Path
from typing import Any, Literal

from src.image_extractor import ExtractedImageRecord
from src.pdf_loader import PdfTextSegment

EvidenceType = Literal["text_chunk", "image"]
STAGE_FIVE_EVIDENCE_TYPES = ("text_chunk", "image")


class ValidationError(ValueError):
    """Raised when paper knowledge data is missing required schema fields."""


@dataclass(frozen=True)
class EvidenceRef:
    type: EvidenceType
    section: str | None = None
    page: int | None = None
    chunk_id: str | None = None
    path: str | None = None
    caption: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"type": self.type}
        if self.section is not None:
            data["section"] = self.section
        if self.page is not None:
            data["page"] = self.page
        if self.chunk_id is not None:
            data["chunk_id"] = self.chunk_id
        if self.path is not None:
            data["path"] = self.path
        if self.caption is not None:
            data["caption"] = self.caption
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceRef":
        return cls(
            type=data["type"],
            section=data.get("section"),
            page=data.get("page"),
            chunk_id=data.get("chunk_id"),
            path=data.get("path"),
            caption=data.get("caption"),
        )


@dataclass(frozen=True)
class SemanticSummaryEntry:
    content: str
    confidence: float
    source_type: str
    memory_status: str
    task_type: str
    evidence_refs: list[EvidenceRef] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = {
            "content": self.content,
            "confidence": self.confidence,
            "source_type": self.source_type,
            "memory_status": self.memory_status,
            "task_type": self.task_type,
            "evidence_refs": [ref.to_dict() for ref in self.evidence_refs],
        }
        return _validate_summary_entry(data, "summary.entry")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SemanticSummaryEntry":
        validated = _validate_summary_entry(data, "summary.entry")
        return cls(
            content=validated["content"],
            confidence=validated["confidence"],
            source_type=validated["source_type"],
            memory_status=validated["memory_status"],
            task_type=validated["task_type"],
            evidence_refs=[EvidenceRef.from_dict(ref) for ref in validated["evidence_refs"]],
        )


@dataclass(frozen=True)
class KnowledgeMetadata:
    paper_id: str
    title: str
    note_path: str
    created_at: str
    authors: list[str] = field(default_factory=list)
    publish_date: str | None = None
    links: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "paper_id": self.paper_id,
            "title": self.title,
            "authors": list(self.authors),
            "note_path": self.note_path,
            "created_at": self.created_at,
            "links": dict(self.links),
        }
        if self.publish_date is not None:
            data["publish_date"] = self.publish_date
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KnowledgeMetadata":
        _require_text(data, "paper_id", "metadata")
        _require_text(data, "title", "metadata")
        _require_text(data, "note_path", "metadata")
        _require_text(data, "created_at", "metadata")
        return cls(
            paper_id=data["paper_id"],
            title=data["title"],
            note_path=data["note_path"],
            created_at=data["created_at"],
            authors=list(data.get("authors", [])),
            publish_date=data.get("publish_date"),
            links=dict(data.get("links", {})),
        )


@dataclass(frozen=True)
class KnowledgeClassification:
    domain: str
    topics: list[str]
    task_types: list[str] = field(default_factory=list)
    technical_route: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "domain": self.domain,
            "topics": list(self.topics),
            "task_types": list(self.task_types),
        }
        if self.technical_route is not None:
            data["technical_route"] = self.technical_route
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KnowledgeClassification":
        _require_text(data, "domain", "classification")
        _require_non_empty_list(data, "topics", "classification")
        return cls(
            domain=data["domain"],
            topics=list(data["topics"]),
            task_types=list(data.get("task_types", [])),
            technical_route=data.get("technical_route"),
        )


@dataclass(frozen=True)
class PaperKnowledge:
    metadata: KnowledgeMetadata
    classification: KnowledgeClassification
    summary: dict[str, SemanticSummaryEntry]
    entities: dict[str, Any] = field(default_factory=dict)
    evaluation: dict[str, Any] = field(default_factory=dict)
    images: list[dict[str, Any]] = field(default_factory=list)
    relations: list[dict[str, Any]] = field(default_factory=list)
    procedural_candidates: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = {
            "metadata": self.metadata.to_dict(),
            "classification": self.classification.to_dict(),
            "summary": {key: entry.to_dict() for key, entry in self.summary.items()},
            "entities": copy.deepcopy(self.entities),
            "evaluation": copy.deepcopy(self.evaluation),
            "images": copy.deepcopy(self.images),
            "relations": copy.deepcopy(self.relations),
            "procedural_candidates": copy.deepcopy(self.procedural_candidates),
        }
        return validate_paper_knowledge(data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PaperKnowledge":
        validated = validate_paper_knowledge(data)
        return cls(
            metadata=KnowledgeMetadata.from_dict(validated["metadata"]),
            classification=KnowledgeClassification.from_dict(validated["classification"]),
            summary={
                key: SemanticSummaryEntry.from_dict(value)
                for key, value in validated["summary"].items()
            },
            entities=copy.deepcopy(validated.get("entities", {})),
            evaluation=copy.deepcopy(validated.get("evaluation", {})),
            images=copy.deepcopy(validated.get("images", [])),
            relations=copy.deepcopy(validated.get("relations", [])),
            procedural_candidates=copy.deepcopy(validated.get("procedural_candidates", [])),
        )


def validate_paper_knowledge(knowledge: PaperKnowledge | dict[str, Any]) -> dict[str, Any]:
    data = knowledge.to_dict() if isinstance(knowledge, PaperKnowledge) else copy.deepcopy(knowledge)
    if not isinstance(data, dict):
        raise ValidationError("paper knowledge must be a JSON object")

    metadata = _require_mapping(data, "metadata")
    _require_text(metadata, "paper_id", "metadata")
    _require_text(metadata, "title", "metadata")
    _require_text(metadata, "note_path", "metadata")
    _require_text(metadata, "created_at", "metadata")

    classification = _require_mapping(data, "classification")
    _require_text(classification, "domain", "classification")
    _require_non_empty_list(classification, "topics", "classification")

    summary = _require_mapping(data, "summary")
    if not summary:
        raise ValidationError("summary must not be empty")
    for key, entry in list(summary.items()):
        summary[key] = _validate_summary_entry(entry, f"summary.{key}")

    for image_index, image in enumerate(data.get("images", [])):
        _validate_image_record(image, f"images[{image_index}]")
    procedural_candidates = data.get("procedural_candidates", [])
    if not isinstance(procedural_candidates, list):
        raise ValidationError("procedural_candidates must be a list")
    for candidate_index, candidate in enumerate(procedural_candidates):
        _validate_procedural_candidate(candidate, f"procedural_candidates[{candidate_index}]")

    data.setdefault("entities", {})
    data.setdefault("evaluation", {})
    data.setdefault("images", [])
    data.setdefault("relations", [])
    data.setdefault("procedural_candidates", [])
    return data


def write_paper_knowledge(knowledge: PaperKnowledge | dict[str, Any], output_dir: str | Path) -> Path:
    data = validate_paper_knowledge(knowledge)
    directory = Path(output_dir).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    output_path = directory / "paper_knowledge.json"
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return output_path


def read_paper_knowledge(path: str | Path) -> PaperKnowledge:
    input_path = Path(path).expanduser().resolve()
    data = json.loads(input_path.read_text(encoding="utf-8"))
    return PaperKnowledge.from_dict(data)


def image_record_to_json(record: ExtractedImageRecord) -> dict[str, Any]:
    return {
        "path": _json_path(record.path),
        "source": record.source,
        "image_type": record.image_type,
        "caption": record.caption,
        "created_at": record.created_at,
    }


def image_records_to_json(records: list[ExtractedImageRecord]) -> list[dict[str, Any]]:
    return [image_record_to_json(record) for record in records]


def text_segment_to_evidence_ref(segment: PdfTextSegment, *, section: str | None = None) -> EvidenceRef:
    segment_index = segment.metadata.get("segment_index")
    chunk_id = segment.metadata.get("chunk_id") or (
        f"chunk_{int(segment_index) + 1:03d}" if isinstance(segment_index, int) else None
    )
    return EvidenceRef(
        type="text_chunk",
        section=section or segment.metadata.get("section"),
        page=segment.page_number,
        chunk_id=chunk_id,
    )


def image_record_to_evidence_ref(record: ExtractedImageRecord) -> EvidenceRef:
    return EvidenceRef(type="image", path=_json_path(record.path), caption=record.caption)


def _validate_summary_entry(entry: dict[str, Any], path: str) -> dict[str, Any]:
    if not isinstance(entry, dict):
        raise ValidationError(f"{path} must be an object")
    _require_text(entry, "content", path)
    _require_present(entry, "confidence", path)
    if not isinstance(entry["confidence"], (int, float)):
        raise ValidationError(f"{path}.confidence must be a number")
    _require_text(entry, "source_type", path)
    _require_text(entry, "memory_status", path)
    _require_text(entry, "task_type", path)
    _require_present(entry, "evidence_refs", path)
    if not isinstance(entry["evidence_refs"], list):
        raise ValidationError(f"{path}.evidence_refs must be a list")

    validated = copy.deepcopy(entry)
    if validated["source_type"] == "llm_inferred" and not validated["evidence_refs"]:
        validated["memory_status"] = "draft"

    for index, evidence in enumerate(validated["evidence_refs"]):
        _validate_evidence_ref(evidence, f"{path}.evidence_refs[{index}]")
    return validated


def _validate_evidence_ref(evidence: dict[str, Any], path: str) -> None:
    if not isinstance(evidence, dict):
        raise ValidationError(f"{path} must be an object")
    evidence_type = _require_text(evidence, "type", path)
    if evidence_type not in STAGE_FIVE_EVIDENCE_TYPES:
        allowed = ", ".join(STAGE_FIVE_EVIDENCE_TYPES)
        raise ValidationError(f"{path}.type must be one of: {allowed}")
    if evidence_type == "text_chunk":
        _require_text(evidence, "section", path)
        _require_present(evidence, "page", path)
        _require_text(evidence, "chunk_id", path)
    elif evidence_type == "image":
        _require_text(evidence, "path", path)
        _require_text(evidence, "caption", path)


def _validate_procedural_candidate(candidate: dict[str, Any], path: str) -> None:
    if not isinstance(candidate, dict):
        raise ValidationError(f"{path} must be an object")
    _require_text(candidate, "task_type", path)
    _require_non_empty_list(candidate, "workflow", path)
    _require_present(candidate, "confidence", path)
    if not isinstance(candidate["confidence"], (int, float)) or isinstance(candidate["confidence"], bool):
        raise ValidationError(f"{path}.confidence must be a number")
    _require_text(candidate, "memory_status", path)


def _validate_image_record(image: dict[str, Any], path: str) -> None:
    if not isinstance(image, dict):
        raise ValidationError(f"{path} must be an object")
    for field_name in ("path", "source", "image_type", "caption", "created_at"):
        _require_text(image, field_name, path)


def _require_mapping(data: dict[str, Any], field_name: str) -> dict[str, Any]:
    value = _require_present(data, field_name, "")
    if not isinstance(value, dict):
        raise ValidationError(f"{field_name} must be an object")
    return value


def _require_present(data: dict[str, Any], field_name: str, path: str) -> Any:
    if field_name not in data:
        prefix = f"{path}." if path else ""
        raise ValidationError(f"{prefix}{field_name} is required")
    return data[field_name]


def _require_text(data: dict[str, Any], field_name: str, path: str) -> str:
    value = _require_present(data, field_name, path)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{path}.{field_name} is required")
    return value


def _require_non_empty_list(data: dict[str, Any], field_name: str, path: str) -> list[Any]:
    value = _require_present(data, field_name, path)
    if not isinstance(value, list) or not value:
        raise ValidationError(f"{path}.{field_name} is required")
    return value


def _json_path(path: str | PathLike[str]) -> str:
    return Path(path).as_posix()
