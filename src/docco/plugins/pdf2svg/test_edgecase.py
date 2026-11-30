# Edge-case tests only. The happy path is covered by test_regression.py.

import fitz
import pytest

from conftest import make_ctx
from docco.plugins.pdf2svg import Stage, _extract_svg


def _make_pdf(tmp_path, with_text=True):
    pdf_path = tmp_path / "test.pdf"
    doc = fitz.open()
    page = doc.new_page()
    if with_text:
        page.insert_text((72, 72), "Hello PDF")
    doc.save(pdf_path)
    doc.close()
    return pdf_path


def test_empty_page(tmp_path):
    pdf = _make_pdf(tmp_path, with_text=False)
    assert "<svg" in _extract_svg(pdf, 1)


def test_content_outside_mediabox(tmp_path):
    pdf = tmp_path / "test.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=200, height=200)
        page.draw_rect((50, -150, 100, 100))
        page.insert_text((60, -100), "Off-page")
        page.insert_text((20, -200), "Above")
        doc.save(pdf)
    with fitz.open(stream=_extract_svg(pdf, 1).encode(), filetype="svg") as svg:
        assert svg[0].rect.height > 300  # From "Above" to the bottom of the rect
        assert svg[0].rect.width > 80


def test_skip_if_exists(tmp_path):
    pdf = _make_pdf(tmp_path)
    svg = tmp_path / "assets" / "fig.svg"
    svg.parent.mkdir()
    svg.write_text("<svg>old</svg>", encoding="utf-8")
    ctx = make_ctx(
        tmp_path, f'<!-- pdf2svg src="{pdf.name}" page="1" out="fig.svg" -->'
    )
    Stage().process(ctx)
    assert svg.read_text(encoding="utf-8") == "<svg>old</svg>"


def test_invalid_page(tmp_path):
    pdf = _make_pdf(tmp_path)
    with pytest.raises(ValueError, match="out of range"):
        _extract_svg(pdf, 99)


def test_missing_src_raises(tmp_path):
    ctx = make_ctx(tmp_path, '<!-- pdf2svg page="1" -->')
    with pytest.raises(ValueError, match="Missing 'src'"):
        Stage().process(ctx)


def test_missing_page_raises(tmp_path):
    ctx = make_ctx(tmp_path, '<!-- pdf2svg src="f.pdf" -->')
    with pytest.raises(ValueError, match="Missing 'page'"):
        Stage().process(ctx)


def test_non_numeric_page_raises(tmp_path):
    ctx = make_ctx(tmp_path, '<!-- pdf2svg src="f.pdf" page="abc" -->')
    with pytest.raises(ValueError, match="Non-numeric 'page'"):
        Stage().process(ctx)


def test_missing_pdf(tmp_path):
    ctx = make_ctx(tmp_path, '<!-- pdf2svg src="missing.pdf" page="1" -->')
    with pytest.raises(FileNotFoundError):
        Stage().process(ctx)


def test_non_pdf_source(tmp_path):
    txt_file = tmp_path / "doc.txt"
    txt_file.write_text("hello", encoding="utf-8")
    ctx = make_ctx(tmp_path, '<!-- pdf2svg src="doc.txt" page="1" -->')
    with pytest.raises(ValueError, match="not a PDF"):
        Stage().process(ctx)
