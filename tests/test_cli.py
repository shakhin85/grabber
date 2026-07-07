import json

from typer.testing import CliRunner

from grabber.cli import app
from grabber.core.errors import AllBackendsExhausted, ConversionError
from grabber.core.types import Engine, FetchResult

runner = CliRunner()


def _ok_result(markdown="# Hi", engine=Engine.SCRAPLING, fallback=False):
    return FetchResult(markdown=markdown, engine_used=engine, fallback_triggered=fallback, url="u")


def test_fetch_prints_markdown_to_stdout(monkeypatch):
    monkeypatch.setattr("grabber.cli.core_fetch", lambda url, engine, proxy: _ok_result())

    result = runner.invoke(app, ["fetch", "https://example.com"])

    assert result.exit_code == 0
    assert "# Hi" in result.stdout


def test_fetch_json_mode_emits_metadata(monkeypatch):
    monkeypatch.setattr(
        "grabber.cli.core_fetch",
        lambda url, engine, proxy: _ok_result(engine=Engine.CRAWL4AI, fallback=True),
    )

    result = runner.invoke(app, ["fetch", "https://x.com", "--json"])

    payload = json.loads(result.stdout)
    assert payload["engine_used"] == "crawl4ai"
    assert payload["fallback_triggered"] is True


def test_fetch_out_file_writes_markdown(monkeypatch, tmp_path):
    monkeypatch.setattr("grabber.cli.core_fetch", lambda url, engine, proxy: _ok_result())
    out = tmp_path / "page.md"

    result = runner.invoke(app, ["fetch", "https://x.com", "--out", str(out)])

    assert result.exit_code == 0
    assert out.read_text().startswith("# Hi")


def test_fetch_forwards_engine_choice(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        "grabber.cli.core_fetch",
        lambda url, engine, proxy: seen.update(engine=engine) or _ok_result(),
    )

    runner.invoke(app, ["fetch", "https://x.com", "--engine", "crawl4ai"])

    assert seen["engine"] == "crawl4ai"


def test_fetch_invalid_engine_exits_2():
    result = runner.invoke(app, ["fetch", "https://x.com", "--engine", "nope"])
    assert result.exit_code == 2


def test_fetch_all_backends_exhausted_exits_1(monkeypatch):
    def boom(url, engine, proxy):
        raise AllBackendsExhausted({"scrapling": "blocked"})

    monkeypatch.setattr("grabber.cli.core_fetch", boom)

    result = runner.invoke(app, ["fetch", "https://x.com"])

    assert result.exit_code == 1
    assert "fetch failed" in result.stderr


def test_fetch_proxy_file_uses_first_and_warns(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(
        "grabber.cli.core_fetch",
        lambda url, engine, proxy: seen.update(proxy=proxy) or _ok_result(),
    )
    pfile = tmp_path / "proxies.txt"
    pfile.write_text("# comment\nhttp://a:1\nhttp://b:2\n")

    result = runner.invoke(app, ["fetch", "https://x.com", "--proxy-file", str(pfile)])

    assert seen["proxy"] == "http://a:1"
    assert "post-MVP" in result.stderr


def test_convert_prints_markdown(monkeypatch):
    monkeypatch.setattr("grabber.cli.core_convert", lambda src: "converted text")

    result = runner.invoke(app, ["convert", "/tmp/x.pdf"])

    assert result.exit_code == 0
    assert "converted text" in result.stdout


def test_convert_error_exits_1(monkeypatch):
    def boom(src):
        raise ConversionError(src, "file not found")

    monkeypatch.setattr("grabber.cli.core_convert", boom)

    result = runner.invoke(app, ["convert", "/tmp/missing.pdf"])

    assert result.exit_code == 1
    assert "convert failed" in result.stderr


def test_doctor_renders_table(monkeypatch):
    from grabber.doctor import BackendReport

    monkeypatch.setattr(
        "grabber.cli.run_doctor",
        lambda fix: ([BackendReport("scrapling", "ok", "importable")], []),
    )

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "scrapling" in result.stderr
