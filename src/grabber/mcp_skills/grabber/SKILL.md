---
name: grabber
description: "Our self-hosted scraper MCP server grabber (tools mcp__grabber__grabber_fetch / grabber_convert / grabber_doctor): one known URL to Markdown through a real browser on this host, or a local PDF/Office/HTML file to Markdown. Load this skill before the first call of any of these tools. Use when: a private or intranet URL (10.x, 127.x, an internal domain), a public URL that firecrawl-local failed on or returned almost empty, «сконвертируй PDF/DOCX/XLSX в markdown», «прочитай локальный документ», grabber returned ok: false. NOT for: a public URL on the first try → mcp__firecrawl-local__firecrawl_scrape; many pages of one site → firecrawl_crawl; finding a URL → exa; a page behind a login, clicks, screenshots → playwright-cli or agent-browser."
---

# grabber

## Which tool

| You have | Call |
|---|---|
| a private URL, or a host that only this machine resolves | `grabber_fetch(url)` |
| a public URL | `mcp__firecrawl-local__firecrawl_scrape` first, `grabber_fetch` only after it failed |
| a local file or a `file://` URI | `grabber_convert(path_or_uri)` |
| `ok: false` from `grabber_fetch` and the reason names an engine | `grabber_doctor()` |

The hook `scrape-route.py` enforces the second row. It denies `grabber_fetch` on a public URL. An error from `firecrawl_scrape`, or markdown shorter than 200 characters, opens `grabber_fetch` for that URL for 15 minutes. After a deny, call `firecrawl_scrape` with the same URL; do not rewrite the URL.

## Read the result

Every tool returns a normal result, also on failure. Check `ok` before you use `markdown`: the failure is `{ok: false, error}`, not a tool error.

`ok: true` from `grabber_fetch` means that an engine returned a page, not that the page is the one you wanted. A login form, a captcha or an HTTP error page also comes back as `ok: true`. Read the markdown before you quote it.

## Engines

```
engine="auto":  first engine ──error──> second engine ──error──> ok: false with both reasons
```

- `scrapling` drives a stealth browser; `crawl4ai` runs in a separate venv as a subprocess with a 60 s limit.
- `auto` starts with scrapling and reorders the two by the fetch history of the domain. `engine_used` names the engine that answered, `fallback_triggered` says that the first one failed.
- `auto` goes to the second engine only on an error. The page is empty or is a captcha → repeat once with the other engine: `engine="crawl4ai"` or `engine="scrapling"`.
- A forced engine has no fallback. An unknown engine name gives `ok: false` with the list of valid names.
- `proxy` takes one proxy URL for this call.

## Convert

- Pass an absolute path. The server resolves a relative path from its own working directory, not from yours.
- Do not pass an http(s) URL: `grabber_convert` is for local documents, a page goes to `grabber_fetch`.

## Limits

- One URL per call, no crawl, no cookies, no login, no clicks.
- The markdown is not truncated. For a large page or document, call the tool from a script and return only the part you need.
- `grabber_doctor` only reports. `scrapling: ok` means that the package is importable, the browser is not started. The repair is the shell command `grabber doctor --fix` in the grabber repository: it installs browsers, so ask the chef first.
