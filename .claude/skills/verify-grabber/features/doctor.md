# doctor

Пользователь проверяет здоровье backend-ов и конфликт зависимостей; отчёт — Rich-таблица в stderr.

## Sub-features

- `doctor.report` — строки `scrapling`, `crawl4ai`, `pip-check` со статусами `ok|broken|not-installed`.
- `doctor.fix` — `--fix` выполняет install-шаги перед пробой (меняет окружение!).

## How to get to it (user POV)

- CLI: `uv run grabber doctor [--fix]`.
- MCP: тул `grabber_doctor()`.

## Driving it with tmux

Preconditions: `launch.sh` пройден.

- `doctor.report`: `scripts/drive.sh doctor` → в stderr таблица `grabber doctor` со строкой `pip-check`, exit 0.

## Gotchas

- Exit code всегда 0, даже при `broken`: вердикт читай по таблице, не по rc.
- `--fix` ставит пакеты и ходит в сеть — в verify-прогоне не запускай.
- Таблица уходит в stderr: `> out.txt` её не поймает, берись за `.stderr`/`.transcript`.
