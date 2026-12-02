"""MCP server (M5): thin FastMCP adapter over the grabber core.

No routing/fallback logic lives here — each tool just calls the same
`grabber.core` entry points the CLI uses, so MCP and CLI give identical
results for identical input (PRD §7 acceptance). Register in a project
`.mcp.json` (which is gitignored) as a stdio server:

    { "mcpServers": { "grabber": { "command": "grabber-mcp" } } }
"""

from pathlib import Path

from fastmcp import FastMCP
from fastmcp.skills.provider import SkillsDirectoryProvider

from grabber.core.convert import convert as core_convert
from grabber.core.errors import AllBackendsExhausted, ConversionError
from grabber.core.fetch import fetch as core_fetch
from grabber.doctor import run_doctor

mcp = FastMCP("grabber")
mcp.add_provider(SkillsDirectoryProvider(Path(__file__).parent / "mcp_skills"))


@mcp.tool
def grabber_fetch(url: str, engine: str = "auto", proxy: str | None = None) -> dict:
    """Fetch a URL through the ordered-fallback backend list, return Markdown.

    Args:
        url: the page to fetch.
        engine: "auto" (fallback), or force "scrapling" / "crawl4ai".
        proxy: optional single proxy URL (FR-14).

    Returns:
        On success: {ok, markdown, engine_used, fallback_triggered, url}.
        On failure: {ok: False, error}.
    """
    try:
        result = core_fetch(url, engine=engine, proxy=proxy)
    except (AllBackendsExhausted, ValueError) as exc:
        return {"ok": False, "error": str(exc)}
    return {
        "ok": True,
        "markdown": result.markdown,
        "engine_used": result.engine_used.value,
        "fallback_triggered": result.fallback_triggered,
        "url": result.url,
    }


@mcp.tool
def grabber_convert(path_or_uri: str) -> dict:
    """Convert a local file/URI (PDF/Office/HTML) to Markdown via markitdown.

    Returns {ok, markdown} on success, or {ok: False, error} on failure.
    """
    try:
        markdown = core_convert(path_or_uri)
    except ConversionError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "markdown": markdown}


@mcp.tool
def grabber_doctor() -> dict:
    """Report backend health (ok/broken/not-installed) + Playwright clash.

    Returns {ok, backends: [{name, status, detail}, ...]}.
    """
    reports, _ = run_doctor(fix=False)
    return {
        "ok": True,
        "backends": [{"name": r.name, "status": r.status, "detail": r.detail} for r in reports],
    }


def main() -> None:
    """Console-script entry point: run the stdio MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
