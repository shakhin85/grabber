# grabber

Self-hosted web scraper: ordered-fallback fetch (Scrapling / crawl4ai) + Markdown normalization (markitdown). No external API, no rate limits.

## Install

```bash
uv venv
uv pip install -e '.[dev]'
```

Browser-backed engines (Scrapling, crawl4ai) are optional extras, installed and set up in later milestones:

```bash
uv pip install -e '.[scrapling]'   # M2+
uv pip install -e '.[crawl4ai]'    # M2+ (main venv, not required — see crawl4ai below)
```

crawl4ai runs in an isolated venv (`.venv-crawl4ai`), never in the main venv, because it pins
an `lxml` range incompatible with Scrapling's (PRD §6). Set it up once with:

```bash
python scripts/setup_crawl4ai_venv.py
```

This creates `.venv-crawl4ai`, installs `crawl4ai==0.9.0`, and runs `crawl4ai-setup` (browser
install). `Crawl4aiEngine` shells out to the venv's interpreter at fetch time —
`.venv-crawl4ai/bin/python`, or `Scripts\python.exe` on Windows; override the interpreter path
with `GRABBER_CRAWL4AI_PYTHON` if needed.

## Status

- **M1 (done)**: core interfaces (`FetchEngine`, `FetchResult`, errors), Scrapling engine (lazy import), markitdown-based HTML→Markdown normalization, `grabber.core.fetch(url)` single-backend happy path.
- **M2 (done)**: crawl4ai fallback via subprocess isolation (`.venv-crawl4ai`), single-proxy support (FR-14), SQLite `routing.db` (doctor-cache + fetch history), doctor-probing MVP (per-domain preferred-engine reordering).
- **M3 (done)**: markitdown doc conversion (`grabber.core.convert`) for local PDF/Office/HTML, skip-vs-convert normalize branches.
- **M4 (done)**: Typer+Rich CLI — `grabber fetch/convert/doctor`, `--engine`/`--json`/`--out`/`--proxy`/`--proxy-file`, exit codes (0/1/2), Moscow-TZ rotating logs. `grabber doctor [--fix]` reports backend health + Playwright clash.
- **M5 (done)**: FastMCP server (`grabber-mcp`) exposing `grabber_fetch/convert/doctor` as thin adapters over the same core — identical results to the CLI. Register in a gitignored `.mcp.json`:

  ```json
  { "mcpServers": { "grabber": { "command": "grabber-mcp" } } }
  ```

## CLI

```bash
grabber fetch <url> [--engine auto|scrapling|crawl4ai] [--out FILE] [--json] [--proxy URL] [--proxy-file FILE]
grabber convert <path_or_uri> [--out FILE]
grabber doctor [--fix]
```

Markdown/JSON goes to stdout (or `--out`); logs and the doctor table go to stderr, so `grabber fetch <url> > page.md` stays clean. Also runnable as `python -m grabber`.

See `docs/PRD.md` for the full spec.
