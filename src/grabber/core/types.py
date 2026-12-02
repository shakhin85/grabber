"""Shared types for the grabber core layer."""

from dataclasses import dataclass, field
from enum import StrEnum


class Engine(StrEnum):
    """Identifies which fetch backend produced a result."""

    SCRAPLING = "scrapling"
    CRAWL4AI = "crawl4ai"
    MARKITDOWN = "markitdown"


@dataclass
class FetchResult:
    """Result of a fetch() call, after any normalization."""

    markdown: str
    engine_used: Engine
    fallback_triggered: bool = False
    url: str = ""
    error_chain: list = field(default_factory=list)
