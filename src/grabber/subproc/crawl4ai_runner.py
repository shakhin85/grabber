"""Standalone runner executed inside the `.venv-crawl4ai` interpreter.

Protocol: reads one JSON object from stdin `{"url": str, "proxy": str|null,
"timeout": int|null}`, runs `AsyncWebCrawler.arun(url=...)`, and writes one
JSON object to stdout: `{"ok": true, "markdown": str}` on success or
`{"ok": false, "reason": str}` on any failure. Never lets a traceback reach
stdout; exits 0 for handled failures, non-zero only for catastrophic errors.

Self-contained (stdlib only at import time): `crawl4ai` is imported inside
`main()`/`_run()` so a plain `import` of this module from the main grabber
venv (without crawl4ai installed) never fails.
"""

import asyncio
import json
import sys


async def _run(url: str, proxy: str | None, timeout: int | None) -> dict:
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

    browser_config = BrowserConfig(proxy=proxy) if proxy else BrowserConfig()
    run_config = CrawlerRunConfig(page_timeout=timeout * 1000) if timeout else CrawlerRunConfig()

    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(url=url, config=run_config)
        if not result.success:
            return {"ok": False, "reason": result.error_message or "crawl4ai fetch failed"}
        return {"ok": True, "markdown": str(result.markdown)}


def main() -> None:
    try:
        request = json.loads(sys.stdin.read())
        url = request["url"]
        proxy = request.get("proxy")
        timeout = request.get("timeout")
        response = asyncio.run(_run(url, proxy, timeout))
    except Exception as exc:  # noqa: BLE001 - never let a traceback hit stdout
        response = {"ok": False, "reason": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(response))


if __name__ == "__main__":
    main()
