from __future__ import annotations

import re
import shutil
import tarfile
import tempfile
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from os import PathLike
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Literal

import fitz

ImageSource = Literal["arxiv-source", "pdf-figure", "pdf-extraction", "page-render"]


class ImageExtractionError(RuntimeError):
    """Base error for paper image extraction failures."""


class ImageExtractionInputError(ImageExtractionError):
    """Raised when the input path or paper identifier is invalid."""


class ArxivDownloadError(ImageExtractionError):
    """Raised when an arXiv paper cannot be downloaded for extraction."""


@dataclass(frozen=True)
class ExtractedImageRecord:
    path: Path
    source: ImageSource
    image_type: str
    caption: str
    created_at: str


@dataclass(frozen=True)
class ImageExtractionResult:
    image_dir: Path
    index_path: Path
    records: list[ExtractedImageRecord]


Downloader = Callable[[str, Path], Path]

_ARXIV_ID_RE = re.compile(r"^(?:arxiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)$", re.IGNORECASE)
_CAPTION_RE = re.compile(r"\b(?:fig\.|figure)\s*\d+", re.IGNORECASE)
_RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg"}
_SOURCE_IMAGE_EXTENSIONS = _RASTER_EXTENSIONS | {".pdf"}


def extract_images(
    paper_input: str | Path,
    *,
    output_dir: str | Path | None = None,
    index_path: str | Path | None = None,
    domain: str = "unknown",
    paper_title: str | None = None,
    papers_root: str | Path = "papers",
    source_downloader: Downloader | None = None,
    pdf_downloader: Downloader | None = None,
) -> ImageExtractionResult:
    """Extract images from a local PDF path or arXiv ID.

    Local PDF extraction is fully offline. arXiv extraction attempts source images
    first and then falls back to the downloaded PDF.
    """

    if isinstance(paper_input, (str, PathLike)) and _looks_like_pdf_path(paper_input):
        return extract_images_from_pdf(
            paper_input,
            output_dir=output_dir,
            index_path=index_path,
            domain=domain,
            paper_title=paper_title,
            papers_root=papers_root,
        )

    arxiv_id = _normalize_arxiv_id(paper_input)
    image_dir = _resolve_image_dir(output_dir, domain, paper_title or arxiv_id, papers_root)
    resolved_index_path = _resolve_index_path(index_path, image_dir)
    image_dir.mkdir(parents=True, exist_ok=True)
    resolved_index_path.parent.mkdir(parents=True, exist_ok=True)

    source_downloader = source_downloader or download_arxiv_source
    pdf_downloader = pdf_downloader or download_arxiv_pdf
    created_at = _utc_now()
    failures: list[str] = []

    with tempfile.TemporaryDirectory() as temp_name:
        temp_dir = Path(temp_name)
        try:
            source_dir = source_downloader(arxiv_id, temp_dir / "source")
            records = _copy_source_images(Path(source_dir), image_dir, created_at)
            if records:
                _write_index(resolved_index_path, records)
                return ImageExtractionResult(image_dir=image_dir, index_path=resolved_index_path, records=records)
        except Exception as exc:
            failures.append(f"source: {exc}")

        try:
            pdf_path = pdf_downloader(arxiv_id, temp_dir / f"{arxiv_id}.pdf")
            result = extract_images_from_pdf(
                pdf_path,
                output_dir=image_dir,
                index_path=resolved_index_path,
                domain=domain,
                paper_title=paper_title or arxiv_id,
                papers_root=papers_root,
            )
            if result.records:
                return result
            failures.append("pdf: no images could be extracted")
        except Exception as exc:
            failures.append(f"pdf: {exc}")

    detail = "; ".join(failures) if failures else "no download attempt completed"
    raise ArxivDownloadError(f"Could not download arXiv source or PDF for {arxiv_id}: {detail}")


def extract_images_from_pdf(
    pdf_path: str | Path,
    *,
    output_dir: str | Path | None = None,
    index_path: str | Path | None = None,
    domain: str = "unknown",
    paper_title: str | None = None,
    papers_root: str | Path = "papers",
) -> ImageExtractionResult:
    path = _validate_pdf_path(pdf_path)
    image_dir = _resolve_image_dir(output_dir, domain, paper_title or path.stem, papers_root)
    resolved_index_path = _resolve_index_path(index_path, image_dir)
    image_dir.mkdir(parents=True, exist_ok=True)
    resolved_index_path.parent.mkdir(parents=True, exist_ok=True)

    created_at = _utc_now()
    records: list[ExtractedImageRecord] = []
    document = _open_pdf(path)
    try:
        records.extend(_extract_embedded_images(document, image_dir, created_at))
        if not records:
            records.extend(_render_caption_figures(document, image_dir, created_at))
        if not records:
            records.extend(_render_pages(document, image_dir, created_at))
    finally:
        document.close()

    _write_index(resolved_index_path, records)
    return ImageExtractionResult(image_dir=image_dir, index_path=resolved_index_path, records=records)


def download_arxiv_source(arxiv_id: str, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination.parent / f"{arxiv_id}-source"
    _download_url(f"https://arxiv.org/e-print/{arxiv_id}", archive_path)

    try:
        with tarfile.open(archive_path, "r:*") as archive:
            archive.extractall(destination, members=_safe_tar_members(archive, destination))
    except tarfile.TarError as exc:
        raise ArxivDownloadError(f"arXiv source archive could not be unpacked: {arxiv_id}") from exc

    return destination


def download_arxiv_pdf(arxiv_id: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    return _download_url(f"https://arxiv.org/pdf/{arxiv_id}", destination)


def _validate_pdf_path(pdf_path: str | Path) -> Path:
    if isinstance(pdf_path, str) and not pdf_path.strip():
        raise ImageExtractionInputError("PDF path must not be empty")
    if not isinstance(pdf_path, (str, PathLike)):
        raise ImageExtractionInputError("PDF path must be a string or Path")

    path = Path(pdf_path).expanduser().resolve()
    if not path.exists():
        raise ImageExtractionInputError(f"PDF file does not exist: {path}")
    if not path.is_file():
        raise ImageExtractionInputError(f"PDF path is not a file: {path}")
    if path.suffix.lower() != ".pdf":
        raise ImageExtractionInputError(f"Expected a .pdf file, got: {path}")
    return path


def _open_pdf(path: Path) -> fitz.Document:
    try:
        return fitz.open(path)
    except Exception as exc:
        raise ImageExtractionInputError(f"Could not open PDF file: {path}") from exc


def _normalize_arxiv_id(value: str | Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ImageExtractionInputError("Input must be a local PDF path or arXiv ID")
    match = _ARXIV_ID_RE.match(value.strip())
    if not match:
        raise ImageExtractionInputError(f"Input is not a PDF path or supported arXiv ID: {value}")
    return match.group(1)


def _looks_like_pdf_path(value: str | PathLike[str]) -> bool:
    try:
        return Path(value).suffix.lower() == ".pdf"
    except TypeError:
        return False


def _resolve_image_dir(
    output_dir: str | Path | None,
    domain: str,
    paper_title: str,
    papers_root: str | Path,
) -> Path:
    if output_dir is not None:
        return Path(output_dir).expanduser().resolve()
    return (Path(papers_root) / _slug(domain) / _slug(paper_title) / "images").expanduser().resolve()


def _resolve_index_path(index_path: str | Path | None, image_dir: Path) -> Path:
    if index_path is not None:
        return Path(index_path).expanduser().resolve()
    return image_dir / "index.md"


def _copy_source_images(source_dir: Path, image_dir: Path, created_at: str) -> list[ExtractedImageRecord]:
    if not source_dir.exists():
        return []

    records: list[ExtractedImageRecord] = []
    for path in sorted(source_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in _SOURCE_IMAGE_EXTENSIONS:
            continue
        if _is_low_value_name(path.name):
            continue

        if path.suffix.lower() == ".pdf":
            records.extend(_render_pdf_file(path, image_dir, created_at))
            continue

        target = _unique_path(image_dir / path.name)
        shutil.copy2(path, target)
        records.append(
            ExtractedImageRecord(
                path=target,
                source="arxiv-source",
                image_type="other",
                caption=_caption_from_filename(path),
                created_at=created_at,
            )
        )
    return records


def _render_pdf_file(pdf_path: Path, image_dir: Path, created_at: str) -> list[ExtractedImageRecord]:
    document = _open_pdf(pdf_path)
    records: list[ExtractedImageRecord] = []
    try:
        for page_index, page in enumerate(document, start=1):
            filename = f"{pdf_path.stem}_page{page_index}.png"
            output_path = _unique_path(image_dir / filename)
            page.get_pixmap(dpi=180).save(output_path)
            records.append(
                ExtractedImageRecord(
                    path=output_path,
                    source="pdf-figure",
                    image_type="other",
                    caption=_caption_from_filename(pdf_path),
                    created_at=created_at,
                )
            )
    finally:
        document.close()
    return records


def _extract_embedded_images(
    document: fitz.Document,
    image_dir: Path,
    created_at: str,
    *,
    min_width: int = 200,
    min_height: int = 200,
    min_bytes: int = 5_000,
) -> list[ExtractedImageRecord]:
    records: list[ExtractedImageRecord] = []
    seen_xrefs: set[int] = set()

    for page_index, page in enumerate(document, start=1):
        for image_index, image in enumerate(page.get_images(full=True), start=1):
            xref = image[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)

            try:
                base_image = document.extract_image(xref)
            except Exception:
                continue

            image_bytes = base_image.get("image", b"")
            width = int(base_image.get("width", 0))
            height = int(base_image.get("height", 0))
            if width < min_width or height < min_height or len(image_bytes) < min_bytes:
                continue

            output_path = _unique_path(image_dir / f"page{page_index}_image{image_index}.png")
            pixmap = fitz.Pixmap(document, xref)
            try:
                if pixmap.alpha or pixmap.n >= 5:
                    pixmap = fitz.Pixmap(fitz.csRGB, pixmap)
                pixmap.save(output_path)
            finally:
                pixmap = None

            records.append(
                ExtractedImageRecord(
                    path=output_path,
                    source="pdf-extraction",
                    image_type="other",
                    caption=_find_nearest_caption(page) or f"Embedded image from page {page_index}",
                    created_at=created_at,
                )
            )
    return records


def _render_caption_figures(
    document: fitz.Document,
    image_dir: Path,
    created_at: str,
) -> list[ExtractedImageRecord]:
    records: list[ExtractedImageRecord] = []
    for page_index, page in enumerate(document, start=1):
        caption_blocks = _caption_blocks(page)
        for figure_index, block in enumerate(caption_blocks, start=1):
            x0, y0, x1, y1, caption = block
            clip = fitz.Rect(
                max(0, x0 - 40),
                max(0, y0 - 180),
                min(page.rect.width, max(x1 + 40, page.rect.width - 40)),
                min(page.rect.height, y1 + 20),
            )
            output_path = _unique_path(image_dir / f"page{page_index}_figure{figure_index}.png")
            page.get_pixmap(dpi=180, clip=clip).save(output_path)
            records.append(
                ExtractedImageRecord(
                    path=output_path,
                    source="pdf-figure",
                    image_type="other",
                    caption=caption,
                    created_at=created_at,
                )
            )
    return records


def _render_pages(document: fitz.Document, image_dir: Path, created_at: str) -> list[ExtractedImageRecord]:
    records: list[ExtractedImageRecord] = []
    for page_index, page in enumerate(document, start=1):
        output_path = _unique_path(image_dir / f"page{page_index}.png")
        page.get_pixmap(dpi=150).save(output_path)
        records.append(
            ExtractedImageRecord(
                path=output_path,
                source="page-render",
                image_type="other",
                caption=f"Rendered page {page_index}",
                created_at=created_at,
            )
        )
    return records


def _caption_blocks(page: fitz.Page) -> list[tuple[float, float, float, float, str]]:
    blocks = []
    for block in page.get_text("blocks"):
        text = str(block[4]).strip().replace("\n", " ")
        if _CAPTION_RE.search(text):
            blocks.append((float(block[0]), float(block[1]), float(block[2]), float(block[3]), text))
    return blocks


def _find_nearest_caption(page: fitz.Page) -> str:
    captions = _caption_blocks(page)
    if not captions:
        return ""
    return captions[0][4]


def _write_index(index_path: Path, records: list[ExtractedImageRecord]) -> None:
    lines = ["# Image Index", "", f"Total images: {len(records)}", ""]
    grouped: dict[str, list[ExtractedImageRecord]] = {}
    for record in records:
        grouped.setdefault(record.source, []).append(record)

    for source, source_records in grouped.items():
        lines.extend([f"## Source: {source}", ""])
        for record in source_records:
            lines.extend(
                [
                    f"- path: {record.path}",
                    f"  source: {record.source}",
                    f"  image_type: {record.image_type}",
                    f"  caption: {record.caption}",
                    f"  created_at: {record.created_at}",
                    "",
                ]
            )

    index_path.write_text("\n".join(lines), encoding="utf-8")


def _download_url(url: str, destination: Path) -> Path:
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            destination.write_bytes(response.read())
    except (OSError, urllib.error.URLError) as exc:
        raise ArxivDownloadError(f"Download failed for {url}") from exc
    return destination


def _safe_tar_members(archive: tarfile.TarFile, destination: Path) -> list[tarfile.TarInfo]:
    resolved_destination = destination.resolve()
    members = []
    for member in archive.getmembers():
        if member.issym() or member.islnk():
            continue
        member_path = PurePosixPath(member.name)
        windows_member_path = PureWindowsPath(member.name)
        if member_path.is_absolute() or windows_member_path.is_absolute() or windows_member_path.drive:
            continue
        if ".." in member_path.parts or ".." in windows_member_path.parts:
            continue
        target_path = (resolved_destination / member.name).resolve()
        if target_path != resolved_destination and resolved_destination not in target_path.parents:
            continue
        members.append(member)
    return members


def _caption_from_filename(path: Path) -> str:
    return path.stem.replace("_", " ").replace("-", " ").strip()


def _is_low_value_name(filename: str) -> bool:
    lowered = filename.lower()
    return any(token in lowered for token in ("logo", "icon", "favicon"))


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^\w.-]+", "_", value.strip(), flags=re.UNICODE).strip("_.")
    return cleaned or "unknown"


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(2, 10_000):
        candidate = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise ImageExtractionError(f"Could not create unique output path for {path}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
