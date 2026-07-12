from grabber.core.routing_store import RoutingStore
from grabber.core.types import Engine


def test_record_result_and_preferred_roundtrip(tmp_path):
    store = RoutingStore(db_path=tmp_path / "routing.db")

    assert store.get_preferred_engine("example.com") is None

    store.record_result("example.com", Engine.SCRAPLING, ok=False, reason="blocked")
    store.record_result("example.com", Engine.CRAWL4AI, ok=True)
    store.set_preferred_engine("example.com", Engine.CRAWL4AI)

    assert store.get_preferred_engine("example.com") == Engine.CRAWL4AI


def test_set_preferred_engine_upserts(tmp_path):
    store = RoutingStore(db_path=tmp_path / "routing.db")

    store.set_preferred_engine("example.com", Engine.SCRAPLING)
    store.set_preferred_engine("example.com", Engine.CRAWL4AI)

    assert store.get_preferred_engine("example.com") == Engine.CRAWL4AI


def test_rank_engines_orders_by_history(tmp_path):
    store = RoutingStore(db_path=tmp_path / "routing.db")
    default = [Engine.SCRAPLING, Engine.CRAWL4AI]

    # No history -> default order preserved (stable).
    assert store.rank_engines("example.com", default) == default

    # crawl4ai wins on net score -> ranked first.
    store.record_result("example.com", Engine.SCRAPLING, ok=False, reason="blocked")
    store.record_result("example.com", Engine.CRAWL4AI, ok=True)
    assert store.rank_engines("example.com", default) == [Engine.CRAWL4AI, Engine.SCRAPLING]


def test_context_manager_closes_connection(tmp_path):
    import sqlite3

    with RoutingStore(db_path=tmp_path / "routing.db") as store:
        store.record_result("example.com", Engine.SCRAPLING, ok=True)
    try:
        store.get_preferred_engine("example.com")
        raise AssertionError("connection should be closed")
    except sqlite3.ProgrammingError:
        pass


def test_fetch_sets_preferred_engine_on_success(monkeypatch, tmp_path):
    from grabber.core.engines.scrapling_engine import ScraplingEngine
    from grabber.core.fetch import fetch

    monkeypatch.setattr(
        ScraplingEngine, "fetch", lambda self, url, **opts: "<html><body>hi</body></html>"
    )
    store = RoutingStore(db_path=tmp_path / "routing.db")

    fetch("https://example.com/page", store=store)

    assert store.get_preferred_engine("example.com") == Engine.SCRAPLING


def test_store_usable_from_another_thread(tmp_path):
    """The MCP server dispatches sync tools onto arbitrary worker threads, so a
    store created in one thread must stay usable from the next one."""
    import threading

    store = RoutingStore(db_path=tmp_path / "routing.db")
    store.record_result("example.com", Engine.SCRAPLING, ok=True)

    results: list[object] = []

    def worker() -> None:
        try:
            store.record_result("example.com", Engine.CRAWL4AI, ok=True)
            results.append(store.rank_engines("example.com", [Engine.SCRAPLING, Engine.CRAWL4AI]))
        except BaseException as exc:  # noqa: BLE001 - surface it in the assertion
            results.append(exc)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()

    assert results == [[Engine.SCRAPLING, Engine.CRAWL4AI]], results

