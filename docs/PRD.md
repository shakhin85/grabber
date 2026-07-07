# PRD: grabber

## 1. Overview

**Проблема**: Firecrawl MCP и Exa не справляются с частью источников — антибот-защита, JS-heavy страницы, локальные документы (PDF/Office) — либо справляются, но жгут кредиты / возвращают 402. Нужен self-hosted fallback без внешних API и лимитов.

**Цель**: универсальный скраппер поверх трёх opensource-движков (Scrapling, crawl4ai, markitdown), объединённых ordered-fallback роутингом, отдающий чистый Markdown для LLM.

**Не-цели**:
- НЕ замена Firecrawl MCP / Exa — это дополнение к существующему стеку, используется когда они не тянут или упираются в лимиты.
- НЕ general-purpose web search (это роль Exa).
- НЕ blended-роутинг (несколько движков не смешиваются в одном запросе) — только ordered fallback с doctor-пробингом.

**Целевые пользователи/сценарии**:
- LLM-агент, которому нужен чистый Markdown с защищённой/антибот страницы.
- Скрап JS-рендерящихся SPA-страниц, требующих полноценный браузер.
- Конвертация локальных файлов (PDF, Office) и произвольного HTML в Markdown без похода в сеть.

## 2. Функциональные требования

### Fetch-слой (ordered fallback)
- FR-1 (must): Primary backend — `StealthyFetcher.fetch(url, headless=True, network_idle=True)` из Scrapling (`scrapling.fetchers`) — дешёвый антибот-фетч, выход = сырой HTML.
- FR-2 (must): Fallback backend — `AsyncWebCrawler.arun(url=...)` из crawl4ai (`async with AsyncWebCrawler() as c`), когда нужен JS-рендер/краулинг или Scrapling не справился; выход = уже готовый Markdown (`r.markdown`).
- FR-3 (must): Doctor-пробинг перед fetch определяет, какой backend ставить первым по типу страницы/предыдущим неудачам конкретного домена (аналогично ordered backend list в agent-reach).
- FR-4 (should): Ordered fallback — при неудаче/таймауте primary автоматически падать на следующий backend по списку, без смешивания результатов (no blended path).
- FR-14 (must): Fetch-слой принимает единичный прокси (`--proxy URL`), пробрасывается в `StealthyFetcher.fetch` и `AsyncWebCrawler.arun`. Базовый MVP-скоуп.
- FR-15 (should): Ротация прокси по списку (`--proxy-file`, round-robin/random) на уровне fetch-слоя; при неудаче backend'а на текущем прокси — следующий прокси учитывается вместе с ordered fallback движков. НЕ в базовом MVP — после стабильного единичного proxy + fallback (комбинаторика proxy × движки не должна раздувать M2).
- FR-16 (must): grabber НЕ реализует свою rate-limit/backoff-политику для массового краулинга — это ответственность вызывающего агента; grabber честно пробрасывает ошибки/таймауты.

### Normalize-слой
- FR-5 (must): Если fetch-слой уже вернул Markdown (crawl4ai) — normalize-шаг пропускается, дублирования нет.
- FR-6 (must): Если fetch-слой вернул сырой HTML (Scrapling) — прогонять через `MarkItDown(enable_plugins=False).convert(...)`, брать `.text_content`.
- FR-7 (must): markitdown — отдельная точка входа для локальных файлов/URI (PDF, Office, произвольный HTML) в обход fetch-слоя, когда сеть не нужна.

### CLI (Typer+Rich)
- FR-8 (must): `grabber fetch <url> [--engine auto|scrapling|crawl4ai] [--out FILE]` — ordered fallback fetch + normalize, вывод Markdown в stdout/файл.
- FR-9 (must): `grabber convert <path_or_uri> [--out FILE]` — прямой вызов markitdown, без сети.
- FR-10 (must): `grabber doctor` — прогон `scrapling install` / `crawl4ai-setup` / `crawl4ai-doctor` статусов, `pip check` на Playwright-конфликт, отчёт по каждому backend (ok/broken/not-installed).

### MCP-сервер (тонкий адаптер)
- FR-11 (must): MCP-tool `grabber_fetch(url, engine?)` — то же, что CLI `fetch`, JSON-ответ с Markdown + метаданными (какой backend сработал).
- FR-12 (must): MCP-tool `grabber_convert(path_or_uri)` — обёртка над markitdown.
- FR-13 (nice to have): MCP-tool `grabber_doctor()` — статус backend'ов для агента перед батчем фетчей.

### Non-functional
- NFR-1 Performance: fallback-переключение не должно повторно ждать полный timeout primary при явном antibot-detection (early exit по сигнатуре блокировки).
- NFR-2 Reliability: каждый вызов fetch логирует, какой backend сработал (для последующей doctor-калибровки ordered list).
- NFR-3 Maintainability: `src/grabber/` — src-layout, `uv` + `pyproject.toml` + `ruff`; файлы ≤300 строк, функции ≤50; запуск `uv run <entrypoint>` или `.venv/bin/python`, никогда `uv run python -c`.
- NFR-4 CLI: Typer + Rich (см. `/typer-cli`), не argparse/click/sys.argv.
- NFR-5 Logging: Moscow TZ, ротация, step-трейсинг (см. `/logger`).
- NFR-6 Repo hygiene: git branch `main`; `.gitignore` содержит `.env*`, `.mcp.json`, `logs/`; `.mcp.json` не коммитится.

## 3. User Stories
- Как LLM-агент, я хочу получить Markdown с защищённой антиботом страницы, чтобы не платить за Firecrawl credits/402.
- Как LLM-агент, я хочу пройти doctor-пробинг перед батчем фетчей, чтобы знать, какой backend рабочий прямо сейчас.
- Как разработчик, я хочу конвертировать локальный PDF/Office файл в Markdown без сети через `grabber convert`.
- Как оператор, я хочу единый статус-отчёт (`grabber doctor`), чтобы быстро диагностировать сломанный browser-install.

## 4. Роутинг-модель (тип источника → primary → fallback)

| Тип источника | Primary движок | Fallback движок | Normalize |
|---|---|---|---|
| Статичная страница с антиботом (Cloudflare и т.п.) | Scrapling `StealthyFetcher.fetch` | crawl4ai `AsyncWebCrawler.arun` | markitdown (HTML→MD) |
| JS-heavy SPA / требует рендер | crawl4ai `AsyncWebCrawler.arun` | Scrapling `StealthyFetcher.fetch` (best-effort, часто не даст исполненный JS) | пропуск (crawl4ai уже MD) |
| Массовый краулинг сайта (несколько страниц) | crawl4ai (встроенный crawling) | Scrapling per-page fallback | пропуск / markitdown по ветке fallback |
| Локальный файл (PDF/Office/HTML) | markitdown `MarkItDown.convert` | — (нет fallback, не сетевой источник) | нет отдельного шага, MD уже финальный |
| Простой HTML без защиты | Scrapling `Fetcher.get` (лёгкий режим) | crawl4ai | markitdown (HTML→MD) |

Doctor-пробинг уточняет порядок для конкретного домена на основе истории неудач (persist в локальном кэше решений роутинга).

## 5. CLI Interface

```
grabber fetch <url> [--engine auto|scrapling|crawl4ai] [--out FILE] [--json] [--proxy URL] [--proxy-file FILE]   # --proxy-file = should (пост-MVP)
grabber convert <path_or_uri> [--out FILE]
grabber doctor [--fix]
```

- Коды выхода: 0 success, 1 все backend'ы failed, 2 некорректный аргумент.
- Ошибки: `[grabber] fetch failed: all backends exhausted (scrapling: <reason>, crawl4ai: <reason>)`.
- `--json` — машиночитаемый вывод для MCP/скриптов (`{"markdown": ..., "engine_used": ..., "fallback_triggered": bool}`).

## 6. Constraints & Risks

- **Headless-окружение**: Ubuntu VM без десктопного Chrome. Оба браузерных движка (Scrapling, crawl4ai) требуют отдельный browser-install шаг с apt-зависимостями Chromium (`scrapling install`, `crawl4ai-setup`). Заложить единую setup-команду проекта (`grabber doctor --fix` или `make setup`), запускающую оба install-шага + apt-зависимости.
- **Playwright version-clash**: Scrapling и crawl4ai оба тянут Playwright в один venv — риск конфликта major-версий. Митигация: обязательный `pip check` после установки (часть `grabber doctor`); при конфликте — рассмотреть разделение на отдельные extras-группы (`grabber[scrapling]` / `grabber[crawl4ai]`) или запуск конфликтующего движка в subprocess/отдельном venv.
- Python ≥3.10 (требование Scrapling v0.4.9).
- Ordered fallback — не blended: при переключении backend'а предыдущий частичный результат не используется, полный повторный fetch.

## 7. Acceptance Criteria
- [ ] `grabber fetch <url>` с антибот-страницей отдаёт Markdown через Scrapling без обращения к crawl4ai.
- [ ] `grabber fetch <url>` с SPA (JS-required) успешно fallback'ится на crawl4ai и возвращает корректный Markdown.
- [ ] `grabber convert <file.pdf>` работает офлайн, без сети.
- [ ] `grabber doctor` детектирует отсутствующий browser-install и Playwright version-clash, выводит понятный статус.
- [ ] MCP-сервер отдаёт те же результаты, что и CLI, для идентичного входа.
- [ ] Fallback-переключение логируется (какой backend сработал, почему был fallback).

## 8. Out of Scope
- Замена Firecrawl MCP / Exa как основного канала скрапа.
- General web search / query expansion.
- Blended-объединение результатов нескольких движков в одном ответе.
- UI/веб-интерфейс — только CLI и MCP.
- Дистрибуция как SaaS/hosted-сервис.

## 9. Resolved Decisions
- **Кэш doctor-решений по домену** → **SQLite persist**. Локальный файл (`~/.local/state/grabber/routing.db` или проектный), окупается на повторных доменах. Тот же SQLite хранит историю неудач (см. ниже).
- **Rate-limit / backoff при массовом краулинге** → **делегируется вызывающему агенту**. grabber НЕ реализует свою rate-limit-политику; при массовом краулинге backoff/паузы — ответственность клиента (агента/скрипта). grabber только пробрасывает ошибки/таймауты честно.
- **Proxy / прокси-ротация** → **В СКОУП MVP**. Fetch-слой принимает proxy-конфиг (единичный прокси и список для ротации); передаётся в `StealthyFetcher.fetch` и `AsyncWebCrawler.arun`. См. FR-14/FR-15 и milestone M2.
- **История неудач для калибровки ordered fallback** → **persist в тот же SQLite**, что и doctor-кэш (единая routing.db).

## 10. Milestones

- **M1 — Ядро + Scrapling**: `src/grabber/core` (интерфейсы fetch/normalize), интеграция `StealthyFetcher.fetch`, базовый markitdown HTML→MD пайплайн. Готово: `grabber.core.fetch(url)` возвращает Markdown для не защищённой страницы, тесты покрывают happy-path.
- **M2 — crawl4ai fallback + proxy + routing.db**: интеграция `AsyncWebCrawler.arun`, ordered fallback логика (primary fail → fallback), единичный proxy на fetch-слое (FR-14; ротация FR-15 — пост-MVP), SQLite `routing.db` (doctor-кэш + история неудач), doctor-пробинг MVP (эвристика по домену/предыдущим ошибкам). Готово: fallback триггерится и покрыт тестом на mocked-failure сценарии; proxy пробрасывается в оба движка; решения/неудачи persist в routing.db.
- **M3 — markitdown + doc-конвертация**: полноценный `grabber.convert` для PDF/Office/локальных файлов, разделение normalize-веток (skip vs convert). Готово: конвертация ≥3 форматов (PDF, DOCX, HTML) проходит acceptance-тест.
- **M4 — CLI**: команды `grabber fetch/convert/doctor` на Typer+Rich, JSON-режим, коды выхода, логирование (Moscow TZ). Готово: все 3 команды работают end-to-end, `grabber doctor` детектирует browser-install и Playwright-clash.
- **M5 — MCP-сервер**: тонкий MCP-адаптер (`grabber_fetch`, `grabber_convert`, `grabber_doctor`) поверх того же core, без дублирования логики роутинга. Готово: MCP-tools дают идентичный результат CLI для одинакового входа, зарегистрированы в `.mcp.json` (не коммитится).
