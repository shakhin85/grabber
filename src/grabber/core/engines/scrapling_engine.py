"""Scrapling-backed fetch engine (lazy import, no hard dependency in M1)."""

from grabber.core.errors import BackendError
from grabber.core.types import Engine


class ScraplingEngine:
    """Fetches a URL via Scrapling's StealthyFetcher (antibot-resistant)."""

    name = Engine.SCRAPLING
    produces = "html"

    def fetch(self, url: str, *, proxy: str | None = None, **opts: object) -> str:
        try:
            from scrapling.fetchers import StealthyFetcher
        except ImportError as exc:
            raise BackendError(self.name.value, f"scrapling not installed: {exc}") from exc

        if proxy is not None:
            opts["proxy"] = proxy

        try:
            response = StealthyFetcher.fetch(url, headless=True, network_idle=True, **opts)
            return response.html_content
        except Exception as exc:
            raise BackendError(self.name.value, str(exc)) from exc
