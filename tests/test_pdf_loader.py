from pathlib import Path
from uuid import uuid4

import fitz
import pytest

from src.pdf_loader import (
    EmptyPdfTextError,
    PdfInputError,
    load_pdf,
)


def project_workspace() -> Path:
    path = Path("test_workspaces") / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def make_pdf(path: Path, pages: list[str]) -> Path:
    document = fitz.open()
    for text in pages:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    document.save(path)
    document.close()
    return path


def test_load_pdf_returns_full_text_and_page_segments_with_metadata():
    workspace = project_workspace()
    pdf_path = make_pdf(workspace / "paper.pdf", ["First page text", "Second page text"])

    result = load_pdf(pdf_path)

    assert result.source_path == pdf_path
    assert "First page text" in result.full_text
    assert "Second page text" in result.full_text
    assert [segment.text.strip() for segment in result.segments] == [
        "First page text",
        "Second page text",
    ]
    assert [segment.page_number for segment in result.segments] == [1, 2]
    assert [segment.metadata["page"] for segment in result.segments] == [1, 2]
    assert [segment.metadata["source_file"] for segment in result.segments] == [
        str(pdf_path),
        str(pdf_path),
    ]


def test_load_pdf_rejects_missing_file_with_clear_error():
    missing_path = project_workspace() / "missing.pdf"

    with pytest.raises(PdfInputError, match="PDF file does not exist"):
        load_pdf(missing_path)


@pytest.mark.parametrize("pdf_path", [None, 123])
def test_load_pdf_rejects_invalid_path_type_with_clear_error(pdf_path):
    with pytest.raises(PdfInputError, match="PDF path must be a string or Path"):
        load_pdf(pdf_path)


def test_load_pdf_rejects_empty_path_with_clear_error():
    with pytest.raises(PdfInputError, match="PDF path must not be empty"):
        load_pdf("")


def test_load_pdf_rejects_non_pdf_input_with_clear_error():
    text_path = project_workspace() / "paper.txt"
    text_path.write_text("not a pdf", encoding="utf-8")

    with pytest.raises(PdfInputError, match="Expected a .pdf file"):
        load_pdf(text_path)


def test_load_pdf_rejects_pdf_with_no_extractable_text():
    workspace = project_workspace()
    pdf_path = make_pdf(workspace / "scanned.pdf", [""])

    with pytest.raises(EmptyPdfTextError, match="no extractable text"):
        load_pdf(pdf_path)
