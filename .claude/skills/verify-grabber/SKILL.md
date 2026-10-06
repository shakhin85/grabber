---
name: verify-grabber
description: "Проверка CLI grabber (Typer: fetch / convert / doctor) и MCP-сервера grabber-mcp как пользователь: tmux-сессия на каждый drive, локальный http.server с фикстурой, изолированная routing.db, evidence-файлы. Use when: после правок src/grabber, перед релизом, нужно доказать, что convert/fetch/doctor работают вживую, а не в моках. NOT for: unit-тесты (tests/ + pytest), правка карты фич (→ maintain-verification-skill), реальные внешние сайты."
---

# verify-grabber

Гоняет настоящий `uv run grabber …` в tmux. Тесты `tests/` — моки; этот скилл — живой CLI. Баг остаётся багом: FAIL с evidence, скилл ничего не чинит. Карта фич: `features/README.md`.

**Драйвер: tmux** (отдельный сервер `tmux -L vg-<run-id>`, сессия `vg-<feature>`) — настоящий PTY, Rich-таблица `doctor` выглядит как у пользователя, а `kill-server` по своему сокету не задевает чужие сессии.

## Launch

Из корня репо. Каждый прогон получает run-id; evidence — в `.claude/skills/verify-grabber/evidence/<run-id>/`.

```bash
S=.claude/skills/verify-grabber/scripts
$S/launch.sh      # run-id, изолированная routing.db, фикстуры, свой http.server на 127.0.0.1:<свободный порт>
```

Готовность: строка `READY run-id=<id> port=<port>` (дублируется в `launch.txt`). `launch.sh` запоминает run-id в `evidence/.current`; остальные скрипты берут его оттуда или из `VG_RUN_ID`. После запуска — всегда `cleanup.sh`, и после упавшего прогона тоже.

Изоляция: `GRABBER_ROUTING_DB` указывает во временный каталог `/tmp/vg-<run-id>/` (scratch, удаляется в cleanup). Не изолируется: лог `<repo>/logs/grabber.log` (gitignored, общий для всех запусков) и каталог `.venv`. Два прогона рядом не конфликтуют по порту, db и tmux-сокету.

Всё одной командой: `$S/run-all.sh [convert|doctor|fetch|mcp …]` (по умолчанию `convert`): launch → doctor → drive → cleanup.

## Doctor

```bash
$S/doctor.sh      # read-only, exit 0 = прогон годен; пишет evidence/<run-id>/doctor.txt
```

Проверяет: `tmux`/`uv` в PATH, `grabber --help` даёт exit 0, `GRABBER_ROUTING_DB` лежит под `/tmp/vg-<run-id>/`, http.server жив и PID наш, фикстура отдаётся по HTTP; затем печатает таблицу `grabber doctor`. `not-installed` у scrapling/crawl4ai в worktree — не блокер для `convert`, но блокер для `fetch` (см. `features/fetch.md`). Запускать первым и при любой странности.

## Drive

```bash
$S/drive.sh convert   # фича convert
$S/drive.sh doctor    # фича doctor
$S/drive.sh fetch     # фича fetch (нужен установленный scrapling)
$S/drive.sh mcp       # импорт grabber.mcp_server, имя сервера
```

`drive.sh` пишет рецепт в `/tmp/vg-<run-id>/run-<feature>.sh`, запускает его в tmux-сессии `vg-<feature>`, ждёт файл `.rc`, снимает pane и ставит вердикт в `results.tsv` (PASS только если exit code и ожидаемая строка в stdout/stderr совпали). Команды и ожидаемый вывод по фичам — в `features/*.md`.

## Evidence

В `evidence/<run-id>/`: `launch.txt`, `doctor.txt`, `<feature>.transcript` (pane: команда, stdout, stderr, exit), `<feature>.stdout`, `<feature>.stderr`, `<feature>.rc`, `results.tsv` (фича, PASS/FAIL, rc, команда), `cleanup.log`.

Стандарты: реальный путь пользователя (`uv run grabber …`, не импорт функций — исключение `mcp`, там проверяется только регистрация сервера); сверять и stdout, и побочные эффекты (файл `--out`, строки в `routing.db`); вердикт ставит наблюдённый факт. Запись в журнал: `taskrec step done --evidence '<drive.sh convert> → PASS, evidence/<run-id>'`. Каталог `evidence/` в `.gitignore`, коммитится только `.gitkeep`.

## Cleanup

```bash
$S/cleanup.sh     # без аргументов берёт run-id из evidence/.current
```

Останавливает свой tmux-сервер (`tmux -L vg-<run-id> kill-server`), убивает http.server по сохранённому PID (после проверки, что это `http.server`), удаляет `/tmp/vg-<run-id>/`. Не делает `kill` по имени процесса. Evidence не трогает. Проверка: `tmux -L vg-<run-id> ls` → no server; `ps aux | grep '[h]ttp.server'` пусто по нашему порту.

## Helpers

| Скрипт | Вызов |
|---|---|
| `scripts/lib.sh` | `source` из остальных: `VG_RUN_ID`, `VG_EV`, `VG_TMP`, `VG_SOCK`, `vg_need_run` |
| `scripts/launch.sh` | `$S/launch.sh` |
| `scripts/doctor.sh` | `$S/doctor.sh` |
| `scripts/drive.sh` | `$S/drive.sh convert` |
| `scripts/cleanup.sh` | `$S/cleanup.sh` |
| `scripts/run-all.sh` | `$S/run-all.sh convert doctor` |
