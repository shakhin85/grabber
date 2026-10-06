# convert

Пользователь отдаёт локальный файл (HTML/PDF/Office) и получает Markdown в stdout или в файл. Сеть не нужна.

## Sub-features

- `convert.stdout` — Markdown в stdout, exit 0.
- `convert.out` — `--out FILE` пишет файл, в stderr `wrote <path>`.
- `convert.missing` — несуществующий путь: exit 1, `convert failed` в stderr.

## How to get to it (user POV)

- CLI: `uv run grabber convert <path>` [`--out FILE`] [`-v`].
- MCP: тул `grabber_convert(path_or_uri)`.

## Driving it with tmux

Preconditions: `launch.sh` и `doctor.sh` пройдены; фикстура `$VG_DOC` (HTML с `<h1>Verify Heading</h1>`, ссылкой и списком).

- `convert.stdout`: `scripts/drive.sh convert` → в stdout `# Verify Heading`, `**grabber**`, `[the link](http://127.0.0.1/x)`, `* alpha`; `convert.rc` = 0.
- `convert.out`: `uv run grabber convert "$VG_DOC" --out /tmp/vg-<run-id>/out.md` → файл содержит тот же Markdown, в stderr `wrote`.
- `convert.missing`: `uv run grabber convert /nonexistent.pdf` → exit 1, stderr `[grabber] convert failed`.

## Gotchas

- markitdown ругается на отсутствие `ffmpeg` (RuntimeWarning в stderr) — шум, не FAIL.
- Лог пишется в общий `<repo>/logs/grabber.log`, не в evidence.
- stdout пишется байтами UTF-8; в транскрипте pane кириллица может обрезаться по ширине 160.
