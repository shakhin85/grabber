"""Base protocol for fetch engines."""

from typing import Literal, Protocol

from grabber.core.types import Engine


class FetchEngine(Protocol):
    """A single fetch backend (Scrapling, crawl4ai, ...)."""

    name: Engine
    produces: Literal["html", "markdown"]

    def fetch(self, url: str, *, proxy: str | None = None, **opts: object) -> str:
        """Fetch `url` and return raw HTML or Markdown, per `produces`."""
        ...
