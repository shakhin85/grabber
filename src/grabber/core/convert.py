"""Local file/URI -> Markdown conversion via markitdown, bypassing the fetch layer.

This is the FR-7/FR-9 entry point: direct markitdown conversion for local
documents (PDF, Office, arbitrary HTML) and file://-URIs, with no network
fetch involved. Network scraping of http(s) sources is `grabber.core.fetch`,
not this module; markitdown happens to also accept http(s) sources, but that
is not this project's supported use of `convert()`.
"""

import os
from pathlib import Path

from markitdown import MarkItDown

from grabber.core.errors import ConversionError


def convert(path_or_uri: str | os.PathLike) -> str:
    """Convert a local file path or file://-URI to Markdown using markitdown.

    Args:
        path_or_uri: local filesystem path (str or Path) or a file://-URI.

    Returns:
        The converted Markdown text.

    Raises:
        ConversionError: if the source does not exist, is unsupported, or
            markitdown fails to convert it.
    """
    source = str(path_or_uri)

    if not source.startswith(("http:", "https:", "file:", "data:")):
        if not Path(source).exists():
            raise ConversionError(source, "file not found")

    converter = MarkItDown(enable_plugins=False)
    try:
        result = converter.convert(source)
    except Exception as exc:
        raise ConversionError(source, str(exc)) from exc

    return result.text_content
