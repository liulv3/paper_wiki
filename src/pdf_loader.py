from __future__ import annotations

from dataclasses import dataclass
from os import PathLike
from pathlib import Path
from typing import Any

import fitz


class PdfLoaderError(RuntimeError):
    """Base error for PDF loading failures."""


class PdfInputError(PdfLoaderError):
    """Raised when the PDF input path is invalid."""


class EmptyPdfTextError(PdfLoaderError):
    """Raised when a PDF page has no extractable text."""


@dataclass(frozen=True)
class PdfTextSegment:
    text: str
    page_number: int
    metadata: dict[str, Any]


@dataclass(frozen=True)
class LoadedPdf:
    source_path: Path
    full_text: str
    segments: list[PdfTextSegment]


def _validate_pdf_path(pdf_path: Path) -> Path:
    path = pdf_path.expanduser().resolve()
    if not path.exists():
        raise PdfInputError(f"PDF file does not exist: {path}")
    if not path.is_file():
        raise PdfInputError(f"PDF path is not a file: {path}")
    if path.suffix.lower() != ".pdf":
        raise PdfInputError(f"Expected a .pdf file, got: {path}")
    return path


def load_pdf(pdf_path: str | Path) -> LoadedPdf:
    if isinstance(pdf_path, str) and not pdf_path.strip():
        raise PdfInputError("PDF path must not be empty")
    if not isinstance(pdf_path, (str, PathLike)):
        raise PdfInputError("PDF path must be a string or Path")

    path = _validate_pdf_path(Path(pdf_path))

    try:
        document = fitz.open(path)
    except Exception as exc:
        raise PdfInputError(f"Could not open PDF file: {path}") from exc

    segments: list[PdfTextSegment] = []
    try:
        if document.page_count == 0:
            raise EmptyPdfTextError(f"PDF has no pages: {path}")

        for page_index, page in enumerate(document, start=1):
            text = page.get_text("text").strip()
            if not text:
                raise EmptyPdfTextError(
                    f"PDF page {page_index} has no extractable text; it may be blank or scanned: {path}"
                )

            segments.append(
                PdfTextSegment(
                    text=text,
                    page_number=page_index,
                    metadata={
                        "source_file": str(path),
                        "page": page_index,
                        "page_number": page_index,
                        "segment_index": len(segments),
                    },
                )
            )
    finally:
        document.close()

    full_text = "\n\n".join(segment.text for segment in segments).strip()
    if not full_text:
        raise EmptyPdfTextError(f"PDF has no extractable text; it may be scanned: {path}")

    return LoadedPdf(source_path=path, full_text=full_text, segments=segments)
