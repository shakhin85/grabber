from grabber.core.engines.scrapling_engine import ScraplingEngine
from grabber.core.fetch import fetch
from grabber.core.routing_store import RoutingStore


def test_proxy_is_forwarded_to_backend(monkeypatch, tmp_path):
    calls = []

    def spy_fetch(self, url, **opts):
        calls.append(opts)
        return "<html><body>hi</body></html>"

    monkeypatch.setattr(ScraplingEngine, "fetch", spy_fetch)
    store = RoutingStore(db_path=tmp_path / "routing.db")

    fetch("https://example.com", proxy="http://p:8080", store=store)

    assert calls[0]["proxy"] == "http://p:8080"
