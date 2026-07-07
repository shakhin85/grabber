"""Acceptance tests for M3: grabber.core.convert over ≥3 formats (PDF, DOCX, HTML)."""

import zipfile
from pathlib import Path

import pytest

from grabber.core.convert import convert
from grabber.core.errors import ConversionError

_DOCX_MAIN_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
_OFFICE_DOC_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"

DOCX_CONTENT_TYPES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="{_DOCX_MAIN_TYPE}"/>
</Types>""".encode()

DOCX_RELS = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="{_OFFICE_DOC_REL}" Target="word/document.xml"/>
</Relationships>""".encode()

DOCX_DOCUMENT_TEMPLATE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body>
</w:document>"""


def _build_minimal_docx(path: Path, text: str) -> None:
    """Write a minimal valid OOXML .docx (hand-built, no python-docx dependency)."""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", DOCX_CONTENT_TYPES)
        zf.writestr("_rels/.rels", DOCX_RELS)
        zf.writestr("word/document.xml", DOCX_DOCUMENT_TEMPLATE.format(text=text))


def _build_minimal_pdf(text: str) -> bytes:
    """Hand-build a minimal single-page PDF with one text string (no reportlab/fpdf)."""
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >>"
        b" /MediaBox [0 0 200 200] /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]

    body = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"

    xref_offset = len(body)
    count = len(objects) + 1
    xref = f"xref\n0 {count}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        xref += f"{offset:010d} 00000 n \n".encode()
    trailer = f"trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode()
    return body + xref + trailer


def test_convert_html_file(tmp_path):
    html_path = tmp_path / "sample.html"
    html_path.write_text("<h1>Title</h1><p>hello world</p>", encoding="utf-8")

    result = convert(html_path)

    assert "Title" in result
    assert "hello world" in result


def test_convert_docx_file(tmp_path):
    docx_path = tmp_path / "sample.docx"
    _build_minimal_docx(docx_path, "docx sample text")

    result = convert(docx_path)

    assert "docx sample text" in result


def test_convert_pdf_file(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(_build_minimal_pdf("pdf sample text"))

    result = convert(pdf_path)

    assert "pdf sample text" in result


def test_convert_nonexistent_file_raises_conversion_error():
    with pytest.raises(ConversionError):
        convert("/nonexistent/file.pdf")
