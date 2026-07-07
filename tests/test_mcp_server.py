"""M5 MCP adapter tests. `@mcp.tool` returns the plain function, so the tool
callables are invoked directly here with the core monkeypatched."""

from grabber.core.errors import AllBackendsExhausted, ConversionError
from grabber.core.types import Engine, FetchResult
from grabber.mcp_server import grabber_convert, grabber_doctor, grabber_fetch


def test_grabber_fetch_success_mirrors_cli_json(monkeypatch):
    result = FetchResult(
        markdown="# Hi", engine_used=Engine.CRAWL4AI, fallback_triggered=True, url="u"
    )
    monkeypatch.setattr("grabber.mcp_server.core_fetch", lambda url, engine, proxy: result)

    out = grabber_fetch("https://x.com")

    assert out == {
        "ok": True,
        "markdown": "# Hi",
        "engine_used": "crawl4ai",
        "fallback_triggered": True,
        "url": "u",
    }


def test_grabber_fetch_forwards_engine_and_proxy(monkeypatch):
    seen = {}

    def spy(url, engine, proxy):
        seen.update(url=url, engine=engine, proxy=proxy)
        return FetchResult(markdown="x", engine_used=Engine.SCRAPLING, url=url)

    monkeypatch.setattr("grabber.mcp_server.core_fetch", spy)

    grabber_fetch("https://x.com", engine="scrapling", proxy="http://p:1")

    assert seen == {"url": "https://x.com", "engine": "scrapling", "proxy": "http://p:1"}


def test_grabber_fetch_exhausted_returns_error(monkeypatch):
    def boom(url, engine, proxy):
        raise AllBackendsExhausted({"scrapling": "blocked"})

    monkeypatch.setattr("grabber.mcp_server.core_fetch", boom)

    out = grabber_fetch("https://x.com")

    assert out["ok"] is False
    assert "exhausted" in out["error"]


def test_grabber_convert_success(monkeypatch):
    monkeypatch.setattr("grabber.mcp_server.core_convert", lambda src: "converted")
    assert grabber_convert("/tmp/x.pdf") == {"ok": True, "markdown": "converted"}


def test_grabber_convert_error(monkeypatch):
    def boom(src):
        raise ConversionError(src, "file not found")

    monkeypatch.setattr("grabber.mcp_server.core_convert", boom)

    out = grabber_convert("/tmp/missing.pdf")

    assert out["ok"] is False
    assert "file not found" in out["error"]


def test_grabber_doctor_shape(monkeypatch):
    from grabber.doctor import BackendReport

    monkeypatch.setattr(
        "grabber.mcp_server.run_doctor",
        lambda fix: ([BackendReport("scrapling", "ok", "importable")], []),
    )

    out = grabber_doctor()

    assert out["ok"] is True
    assert out["backends"] == [{"name": "scrapling", "status": "ok", "detail": "importable"}]
