"""grabber CLI (Typer + Rich): fetch / convert / doctor.

Exit codes (PRD §5): 0 success, 1 all backends failed / conversion failed,
2 invalid argument. Markdown/JSON goes to stdout (or --out FILE); logs and
the doctor table go to stderr, so `grabber fetch <url> > page.md` stays clean.
"""

import json
import logging
import sys
from enum import StrEnum
from pathlib import Path

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from grabber.core.convert import convert as core_convert
from grabber.core.errors import AllBackendsExhausted, ConversionError
from grabber.core.fetch import fetch as core_fetch
from grabber.doctor import BROKEN, OK, run_doctor
from grabber.logconf import setup_logging

app = typer.Typer(
    name="grabber",
    help="Self-hosted web scraper: ordered-fallback fetch + Markdown normalization.",
    no_args_is_help=True,
    add_completion=False,
)
_err = Console(stderr=True)
logger = logging.getLogger("grabber")


class EngineChoice(StrEnum):
    """Backend selection for `fetch --engine` (invalid value -> Typer exit 2)."""

    auto = "auto"
    scrapling = "scrapling"
    crawl4ai = "crawl4ai"


def _emit(text: str, out: Path | None) -> None:
    """Write `text` to a file (with trailing newline) or to stdout."""
    payload = text if text.endswith("\n") else text + "\n"
    if out is not None:
        out.write_text(payload, encoding="utf-8")
        _err.print(f"[green]wrote[/green] {out}")
        return
    # Write UTF-8 bytes straight to the stdout buffer: a Windows console is
    # cp1251/cp866, and typer.echo() would raise UnicodeEncodeError on any
    # page or document that is not pure Latin-1 (e.g. a Japanese PDF).
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:  # pytest's capsys replaces stdout with a text-only stream
        sys.stdout.write(payload)
        return
    buffer.write(payload.encode("utf-8"))
    buffer.flush()


def _resolve_proxy(proxy: str | None, proxy_file: Path | None) -> str | None:
    """Resolve a single proxy (FR-14). --proxy-file rotation is post-MVP (FR-15)."""
    if proxy:
        return proxy
    if proxy_file is not None:
        lines = [ln.strip() for ln in proxy_file.read_text(encoding="utf-8").splitlines()]
        proxies = [ln for ln in lines if ln and not ln.startswith("#")]
        if not proxies:
            raise typer.BadParameter(f"no proxies found in {proxy_file}")
        if len(proxies) > 1:
            _err.print("[yellow]note:[/yellow] proxy rotation is post-MVP; using first proxy only")
        return proxies[0]
    return None


@app.command()
def fetch(
    url: str = typer.Argument(..., help="URL to fetch."),
    engine: EngineChoice = typer.Option(EngineChoice.auto, help="Force a backend, else auto."),
    out: Path | None = typer.Option(None, "--out", help="Write Markdown here instead of stdout."),
    json_out: bool = typer.Option(False, "--json", help="Emit machine-readable JSON."),
    proxy: str | None = typer.Option(None, "--proxy", help="Single proxy URL (FR-14)."),
    proxy_file: Path | None = typer.Option(None, "--proxy-file", help="Proxy list (post-MVP)."),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Debug logging to stderr."),
) -> None:
    """Fetch URL through the ordered backend list and print Markdown."""
    setup_logging(verbose)
    resolved_proxy = _resolve_proxy(proxy, proxy_file)

    try:
        result = core_fetch(url, engine=engine.value, proxy=resolved_proxy)
    except AllBackendsExhausted as exc:
        _err.print(f"[red][grabber] fetch failed:[/red] {exc}")
        raise typer.Exit(1) from exc

    if json_out:
        payload = {
            "markdown": result.markdown,
            "engine_used": result.engine_used.value,
            "fallback_triggered": result.fallback_triggered,
            "url": result.url,
        }
        _emit(json.dumps(payload, ensure_ascii=False, indent=2), out)
    else:
        _emit(result.markdown, out)


@app.command()
def convert(
    path_or_uri: str = typer.Argument(..., help="Local file/URI (PDF/Office/HTML)."),
    out: Path | None = typer.Option(None, "--out", help="Write Markdown here instead of stdout."),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Debug logging to stderr."),
) -> None:
    """Convert a local file/URI to Markdown via markitdown (no network)."""
    setup_logging(verbose)
    try:
        markdown = core_convert(path_or_uri)
    except ConversionError as exc:
        _err.print(f"[red][grabber] convert failed:[/red] {exc}")
        raise typer.Exit(1) from exc
    _emit(markdown, out)


@app.command()
def doctor(
    fix: bool = typer.Option(False, "--fix", help="Run install steps before probing."),
) -> None:
    """Report backend health (ok/broken/not-installed) and Playwright clash."""
    setup_logging(verbose=False)
    reports, fix_log = run_doctor(fix=fix)

    for line in fix_log:
        _err.print(f"[cyan]fix:[/cyan] {line}")

    table = Table(title="grabber doctor")
    table.add_column("backend", style="bold")
    table.add_column("status")
    table.add_column("detail", overflow="fold")
    colors = {OK: "green", BROKEN: "red"}
    for report in reports:
        color = colors.get(report.status, "yellow")
        table.add_row(report.name, f"[{color}]{report.status}[/{color}]", escape(report.detail))
    _err.print(table)


if __name__ == "__main__":
    app()
