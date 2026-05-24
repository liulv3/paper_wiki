from pathlib import Path
import tarfile
from uuid import uuid4

import fitz
import pytest

from src.image_extractor import (
    ArxivDownloadError,
    ImageExtractionInputError,
    _safe_tar_members,
    extract_images,
    extract_images_from_pdf,
)


def project_workspace() -> Path:
    path = Path("test_workspaces") / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def make_renderable_pdf(path: Path) -> Path:
    document = fitz.open()
    page = document.new_page(width=320, height=240)
    page.draw_rect(fitz.Rect(60, 45, 260, 145), color=(0, 0, 0), fill=(0.8, 0.9, 1.0))
    page.insert_text((72, 170), "Figure 1: Deterministic architecture diagram")
    document.save(path)
    document.close()
    return path


def tar_member(name: str) -> tarfile.TarInfo:
    member = tarfile.TarInfo(name)
    member.size = 0
    return member


def test_extract_images_from_local_pdf_creates_png_records_and_index():
    workspace = project_workspace()
    pdf_path = make_renderable_pdf(workspace / "paper.pdf")
    output_dir = workspace / "images"
    index_path = output_dir / "index.md"

    result = extract_images_from_pdf(pdf_path, output_dir=output_dir, index_path=index_path)

    assert result.image_dir == output_dir
    assert result.index_path == index_path
    assert result.records
    assert result.records[0].source in {"pdf-extraction", "pdf-figure", "page-render"}
    assert result.records[0].path.exists()
    assert result.records[0].path.suffix == ".png"
    assert result.records[0].image_type == "other"
    assert result.records[0].created_at
    assert index_path.exists()


def test_extract_images_rejects_missing_pdf_with_clear_error():
    missing_path = project_workspace() / "missing.pdf"

    with pytest.raises(ImageExtractionInputError, match="PDF file does not exist"):
        extract_images_from_pdf(missing_path)


def test_extract_images_rejects_non_pdf_input_with_clear_error():
    workspace = project_workspace()
    text_path = workspace / "paper.txt"
    text_path.write_text("not a pdf", encoding="utf-8")

    with pytest.raises(ImageExtractionInputError, match="Expected a .pdf file"):
        extract_images_from_pdf(text_path)


def test_index_markdown_records_required_image_metadata():
    workspace = project_workspace()
    pdf_path = make_renderable_pdf(workspace / "paper.pdf")
    index_path = workspace / "paper_images.md"

    result = extract_images_from_pdf(pdf_path, output_dir=workspace / "images", index_path=index_path)

    index_text = index_path.read_text(encoding="utf-8")
    record = result.records[0]
    assert "# Image Index" in index_text
    assert str(record.path) in index_text
    assert f"source: {record.source}" in index_text
    assert f"image_type: {record.image_type}" in index_text
    assert f"caption: {record.caption}" in index_text
    assert f"created_at: {record.created_at}" in index_text


def test_arxiv_id_prefers_fake_source_images_without_network():
    workspace = project_workspace()
    source_image = workspace / "source.png"
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 240, 180), 0)
    pix.clear_with(180)
    pix.save(source_image)

    def fake_source_downloader(arxiv_id: str, destination: Path) -> Path:
        assert arxiv_id == "2401.00001"
        figures_dir = destination / "figures"
        figures_dir.mkdir(parents=True)
        (figures_dir / "architecture.png").write_bytes(source_image.read_bytes())
        return destination

    def fake_pdf_downloader(arxiv_id: str, destination: Path) -> Path:
        raise AssertionError("PDF downloader should not be used when source images exist")

    result = extract_images(
        "arXiv:2401.00001",
        output_dir=workspace / "images",
        source_downloader=fake_source_downloader,
        pdf_downloader=fake_pdf_downloader,
    )

    assert [record.source for record in result.records] == ["arxiv-source"]
    assert result.records[0].path.name == "architecture.png"
    assert result.records[0].path.exists()


def test_arxiv_id_reports_clear_error_when_downloads_are_unavailable():
    workspace = project_workspace()

    def failing_source_downloader(arxiv_id: str, destination: Path) -> Path:
        raise RuntimeError("network unavailable")

    def failing_pdf_downloader(arxiv_id: str, destination: Path) -> Path:
        raise RuntimeError("network unavailable")

    with pytest.raises(ArxivDownloadError, match="Could not download arXiv source or PDF"):
        extract_images(
            "2401.00002",
            output_dir=workspace / "images",
            source_downloader=failing_source_downloader,
            pdf_downloader=failing_pdf_downloader,
        )


@pytest.mark.parametrize("unsafe_name", ["../escape.png", "/absolute.png", "C:/escape.png"])
def test_safe_tar_members_rejects_paths_outside_destination(unsafe_name: str):
    destination = project_workspace() / "source"
    archive = type("Archive", (), {"getmembers": lambda self: [tar_member(unsafe_name)]})()

    assert _safe_tar_members(archive, destination) == []


def test_safe_tar_members_accepts_normal_nested_paths_under_destination():
    destination = project_workspace() / "source"
    member = tar_member("figures/a.png")
    archive = type("Archive", (), {"getmembers": lambda self: [member]})()

    assert _safe_tar_members(archive, destination) == [member]
