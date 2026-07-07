"""Top-level fetch entrypoint: ordered-fallback backend list + normalization."""

import logging
from urllib.parse import urlparse

from grabber.core.engines.crawl4ai_engine import Crawl4aiEngine
from grabber.core.engines.scrapling_engine import ScraplingEngine
from grabber.core.errors import AllBackendsExhausted, BackendError
from grabber.core.normalize import html_to_markdown
from grabber.core.routing_store import RoutingStore, get_default_store
from grabber.core.types import FetchResult

logger = logging.getLogger("grabber")

# Default ordered fallback list: Scrapling primary, crawl4ai fallback. Actual
# attempt order for a given domain may be reordered by fetch-history scores
# (see `_ordered_backends`) before each fetch.
_BACKENDS = [ScraplingEngine(), Crawl4aiEngine()]


def _ordered_backends(domain: str, store: RoutingStore) -> list:
    """Reorder `_BACKENDS` best-first for the domain from fetch history."""
    order = store.rank_engines(domain, [backend.name for backend in _BACKENDS])
    rank = {name: index for index, name in enumerate(order)}
    return sorted(_BACKENDS, key=lambda backend: rank[backend.name])


def fetch(
    url: str,
    engine: str = "auto",
    *,
    proxy: str | None = None,
    store: RoutingStore | None = None,
) -> FetchResult:
    """Fetch `url` through the ordered backend list and return Markdown."""
    store = store if store is not None else get_default_store()
    domain = urlparse(url).netloc
    ordered = _ordered_backends(domain, store)

    if engine != "auto":
        ordered = [backend for backend in ordered if backend.name.value == engine]
        if not ordered:
            valid = ", ".join(backend.name.value for backend in _BACKENDS)
            raise ValueError(f"unknown engine {engine!r} (expected auto, {valid})")

    failures: dict[str, str] = {}

    for index, backend in enumerate(ordered):
        try:
            raw = backend.fetch(url, proxy=proxy)
        except BackendError as exc:
            failures[exc.backend] = exc.reason
            store.record_result(domain, backend.name, ok=False, reason=exc.reason)
            continue

        store.record_result(domain, backend.name, ok=True)
        store.set_preferred_engine(domain, backend.name)

        markdown = raw if backend.produces == "markdown" else html_to_markdown(raw)
        logger.info("fetch succeeded via %s", backend.name.value)
        return FetchResult(
            markdown=markdown,
            engine_used=backend.name,
            fallback_triggered=index > 0,
            url=url,
        )

    raise AllBackendsExhausted(failures)
