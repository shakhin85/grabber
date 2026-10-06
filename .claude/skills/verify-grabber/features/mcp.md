# mcp

Агент подключает `grabber-mcp` и вызывает тулы `grabber_fetch`, `grabber_convert`, `grabber_doctor` вместо CLI.

## Sub-features

- `mcp.register` — модуль `grabber.mcp_server` импортируется, сервер называется `grabber`.
- `mcp.convert` — вызов `grabber_convert` возвращает dict с Markdown (только через MCP-клиент).

## How to get to it (user POV)

- Запуск сервера: `uv run grabber-mcp` (stdio).
- Подключение: `.mcp.json` проекта (gitignored).

## Driving it with tmux

Preconditions: `launch.sh` пройден.

- `mcp.register`: `scripts/drive.sh mcp` → stdout `grabber`, exit 0.
- `mcp.convert`: не драйвится в этом скилле (нужен MCP-клиент); проверяется тестами `tests/test_mcp_server.py`.

## Gotchas

- В worktree без extra с `fastmcp` (`uv run python -c 'import fastmcp'` → ModuleNotFoundError) `mcp.register` даёт FAIL по предусловию: фиксируй SKIP, не чини окружение.
- `grabber-mcp` по stdio блокирует pane: не запускай его напрямую в drive без таймаута.
- `.mcp.json` не коммитится; не правь его ради проверки.
