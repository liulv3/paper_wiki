from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.pdf_loader import LoadedPdf


@dataclass(frozen=True)
class TextChunk:
    text: str
    index: int
    metadata: dict[str, Any] = field(default_factory=dict)


def split_text(text: str, max_chars: int = 6000, overlap: int = 500) -> list[TextChunk]:
    if max_chars <= 0:
        raise ValueError("max_chars must be greater than 0")
    if overlap < 0:
        raise ValueError("overlap must be greater than or equal to 0")
    if overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")

    normalized = (text or "").strip()
    if not normalized:
        return []

    chunks: list[TextChunk] = []
    start = 0
    step = max_chars - overlap
    while start < len(normalized):
        if start > 0 and len(normalized) - start <= overlap:
            break
        chunk_text = normalized[start : start + max_chars].strip()
        if chunk_text:
            chunks.append(TextChunk(text=chunk_text, index=len(chunks), metadata={}))
        start += step

    return chunks


def split_loaded_pdf(
    loaded_pdf: LoadedPdf,
    max_chars: int = 6000,
    overlap: int = 500,
) -> list[TextChunk]:
    chunks: list[TextChunk] = []

    if loaded_pdf.segments:
        for segment_index, segment in enumerate(loaded_pdf.segments):
            segment_chunks = split_text(segment.text, max_chars=max_chars, overlap=overlap)
            for segment_chunk in segment_chunks:
                metadata = dict(segment.metadata)
                metadata.update(
                    {
                        "source_file": metadata.get("source_file", str(loaded_pdf.source_path)),
                        "page": metadata.get("page", segment.page_number),
                        "page_number": segment.page_number,
                        "segment_index": metadata.get("segment_index", segment_index),
                        "chunk_index": len(chunks),
                        "segment_chunk_index": segment_chunk.index,
                    }
                )
                chunks.append(
                    TextChunk(
                        text=segment_chunk.text,
                        index=len(chunks),
                        metadata=metadata,
                    )
                )
        return chunks

    for chunk in split_text(loaded_pdf.full_text, max_chars=max_chars, overlap=overlap):
        metadata = {
            "source_file": str(loaded_pdf.source_path),
            "chunk_index": len(chunks),
        }
        chunks.append(TextChunk(text=chunk.text, index=len(chunks), metadata=metadata))

    return chunks
