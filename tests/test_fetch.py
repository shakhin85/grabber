import pytest

from grabber.core.engines.crawl4ai_engine import Crawl4aiEngine
from grabber.core.engines.scrapling_engine import ScraplingEngine
from grabber.core.errors import AllBackendsExhausted, BackendError
from grabber.core.fetch import fetch
from grabber.core.routing_store import RoutingStore
from grabber.core.types import Engine


def test_fetch_happy_path(monkeypatch):
    html = "<html><body><h1>Hi</h1><p>text</p></body></html>"
    monkeypatch.setattr(ScraplingEngine, "fetch", lambda self, url, **opts: html)

    result = fetch("https://example.com")

    assert "Hi" in result.markdown
    assert result.engine_used == Engine.SCRAPLING
    assert result.fallback_triggered is False


def test_fetch_all_backends_exhausted(monkeypatch, tmp_path):
    # Every backend must fail (not just scrapling), else the crawl4ai fallback
    # runs for real when its venv is installed — hitting the network in tests.
    def raise_backend_error(self, url, **opts):
        raise BackendError(self.name.value, "boom")

    monkeypatch.setattr(ScraplingEngine, "fetch", raise_backend_error)
    monkeypatch.setattr(Crawl4aiEngine, "fetch", raise_backend_error)
    store = RoutingStore(db_path=tmp_path / "routing.db")

    with pytest.raises(AllBackendsExhausted):
        fetch("https://example.com", store=store)
