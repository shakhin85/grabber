import pytest

from grabber.core.engines.scrapling_engine import ScraplingEngine
from grabber.core.errors import AllBackendsExhausted, BackendError
from grabber.core.fetch import fetch
from grabber.core.types import Engine


def test_fetch_happy_path(monkeypatch):
    html = "<html><body><h1>Hi</h1><p>text</p></body></html>"
    monkeypatch.setattr(ScraplingEngine, "fetch", lambda self, url, **opts: html)

    result = fetch("https://example.com")

    assert "Hi" in result.markdown
    assert result.engine_used == Engine.SCRAPLING
    assert result.fallback_triggered is False


def test_fetch_all_backends_exhausted(monkeypatch):
    def raise_backend_error(self, url, **opts):
        raise BackendError("scrapling", "boom")

    monkeypatch.setattr(ScraplingEngine, "fetch", raise_backend_error)

    with pytest.raises(AllBackendsExhausted):
        fetch("https://example.com")
