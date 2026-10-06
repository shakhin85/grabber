# grabber verification map

Источник проверки поведения grabber с точки зрения пользователя. Читай индекс перед drive, затем файл фичи — это рецепт.

## Baseline preconditions

- Прогон запущен `scripts/launch.sh`: изолированная `GRABBER_ROUTING_DB`, фикстуры в `/tmp/vg-<run-id>/`, http.server на `127.0.0.1:<port>`.
- `scripts/doctor.sh` вернул exit 0.
- Backend-ы (scrapling, crawl4ai) могут отсутствовать в worktree: тогда `fetch` — SKIP с причиной, не PASS.
- Не драйви экземпляр, запущенный не этим прогоном.

## Driving conventions

- Каждая фича — своя tmux-сессия `vg-<feature>` через `scripts/drive.sh <feature>`.
- Команды дословные: `uv run grabber …` из корня репо.
- Markdown идёт в stdout, логи и таблица doctor — в stderr; проверяй оба потока.

## Proof and skip reporting

- Доказательство: команда, stdout, stderr, exit code (`<feature>.transcript`, `.rc`).
- Недостижимый путь — SKIP с командой и невыполненным предусловием; не выдавай его за PASS через другой путь.

## Features

| Файл | Фича | Backend |
|---|---|---|
| `convert.md` | `grabber convert <path>` | markitdown, без сети |
| `fetch.md` | `grabber fetch <url>` | scrapling / crawl4ai |
| `doctor.md` | `grabber doctor` | — |
| `mcp.md` | `grabber-mcp` | fastmcp |
