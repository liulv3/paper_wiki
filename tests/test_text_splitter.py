from pathlib import Path

from src.pdf_loader import LoadedPdf, PdfTextSegment
from src.text_splitter import TextChunk, split_loaded_pdf, split_text


def test_split_text_returns_overlapping_chunks_with_indexes():
    chunks = split_text("abcdefghij", max_chars=4, overlap=1)

    assert chunks == [
        TextChunk(text="abcd", index=0, metadata={}),
        TextChunk(text="defg", index=1, metadata={}),
        TextChunk(text="ghij", index=2, metadata={}),
    ]


def test_split_loaded_pdf_preserves_source_and_page_metadata():
    loaded_pdf = LoadedPdf(
        source_path=Path("paper.pdf"),
        full_text="",
        segments=[
            PdfTextSegment(
                text="page-one-text",
                page_number=1,
                metadata={"page": 1, "source_file": "paper.pdf"},
            ),
            PdfTextSegment(
                text="page-two-text",
                page_number=2,
                metadata={"page": 2, "source_file": "paper.pdf"},
            ),
        ],
    )

    chunks = split_loaded_pdf(loaded_pdf, max_chars=20, overlap=0)

    assert [chunk.text for chunk in chunks] == ["page-one-text", "page-two-text"]
    assert [chunk.metadata["page"] for chunk in chunks] == [1, 2]
    assert [chunk.metadata["source_file"] for chunk in chunks] == ["paper.pdf", "paper.pdf"]
    assert [chunk.metadata["chunk_index"] for chunk in chunks] == [0, 1]
