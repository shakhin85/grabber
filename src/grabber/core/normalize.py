"""HTML -> Markdown normalization via markitdown."""

from io import BytesIO

from markitdown import MarkItDown


def html_to_markdown(html: str) -> str:
    """Convert raw HTML to Markdown using markitdown."""
    converter = MarkItDown(enable_plugins=False)
    stream = BytesIO(html.encode("utf-8"))
    result = converter.convert_stream(stream, file_extension=".html")
    return result.text_content
