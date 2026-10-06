# fetch

Пользователь отдаёт URL и получает Markdown страницы; движок выбирается по порядку `scrapling → crawl4ai` или флагом.

## Sub-features

- `fetch.auto` — `--engine auto`, Markdown в stdout.
- `fetch.json` — `--json` даёт `markdown`, `engine_used`, `fallback_triggered`, `url`.
- `fetch.engine` — `--engine scrapling|crawl4ai` форсирует backend; неверное значение → exit 2.
- `fetch.out` — `--out FILE`.

## How to get to it (user POV)

- CLI: `uv run grabber fetch <url> [--engine …] [--out FILE] [--json] [--proxy URL] [-v]`.
- MCP: тул `grabber_fetch(url, engine, proxy)`.

## Driving it with tmux

Preconditions: `launch.sh` поднял http.server, `$VG_URL` = `http://127.0.0.1:<port>/page.html`; `grabber doctor` показывает `scrapling ok` (иначе SKIP).

- `fetch.auto`: `scripts/drive.sh fetch` → stdout содержит `# Verify Heading`, exit 0.
- `fetch.json`: `uv run grabber fetch "$VG_URL" --json` → JSON с `engine_used` и `url == $VG_URL`.
- `fetch.engine`: `uv run grabber fetch "$VG_URL" --engine bogus` → exit 2 (Typer).

## Gotchas

- В worktree без `pip install .[scrapling]` + `scrapling install` и без `.venv-crawl4ai` fetch падает с exit 1 (`AllBackendsExhausted`): это SKIP по предусловию, не баг фичи.
- Внешние URL запрещены; только фикстура на 127.0.0.1. Прокси не нужен.
- `routing.db` копит решения маршрутизации — без изоляции `GRABBER_ROUTING_DB` прогон загрязняет пользовательское состояние.
