import pytest

from grabber.core.engines.crawl4ai_engine import Crawl4aiEngine
from grabber.core.engines.scrapling_engine import ScraplingEngine
from grabber.core.errors import AllBackendsExhausted, BackendError
from grabber.core.fetch import fetch
from grabber.core.routing_store import RoutingStore
from grabber.core.types import Engine


def test_scrapling_fails_crawl4ai_succeeds(monkeypatch, tmp_path):
    monkeypatch.setattr(
        ScraplingEngine,
        "fetch",
        lambda self, url, **opts: (_ for _ in ()).throw(BackendError("scrapling", "blocked")),
    )
    monkeypatch.setattr(Crawl4aiEngine, "fetch", lambda self, url, **opts: "# Rendered")
    store = RoutingStore(db_path=tmp_path / "routing.db")

    result = fetch("https://example.com", store=store)

    assert result.engine_used == Engine.CRAWL4AI
    assert result.fallback_triggered is True
    assert result.markdown == "# Rendered"


def test_all_backends_fail(monkeypatch, tmp_path):
    monkeypatch.setattr(
        ScraplingEngine,
        "fetch",
        lambda self, url, **opts: (_ for _ in ()).throw(BackendError("scrapling", "blocked")),
    )
    monkeypatch.setattr(
        Crawl4aiEngine,
        "fetch",
        lambda self, url, **opts: (_ for _ in ()).throw(BackendError("crawl4ai", "boom")),
    )
    store = RoutingStore(db_path=tmp_path / "routing.db")

    with pytest.raises(AllBackendsExhausted):
        fetch("https://example.com", store=store)
