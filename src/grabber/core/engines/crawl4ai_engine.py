"""crawl4ai-backed fetch engine, run via subprocess in `.venv-crawl4ai`.

crawl4ai is never imported in this (main) venv/process — it lives in a
separate interpreter because it pins an lxml range incompatible with
Scrapling's (see PRD §6). This module only shells out to
`grabber.subproc.crawl4ai_runner` and speaks JSON over stdin/stdout.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from grabber.core.errors import BackendError
from grabber.core.types import Engine

_DEFAULT_TIMEOUT = 60
_RUNNER_PATH = Path(__file__).resolve().parents[2] / "subproc" / "crawl4ai_runner.py"


def resolve_crawl4ai_python() -> Path:
    """Locate the Python interpreter of the isolated crawl4ai venv."""
    env_override = os.environ.get("GRABBER_CRAWL4AI_PYTHON")
    if env_override:
        return Path(env_override)
    project_root = Path(__file__).resolve().parents[4]
    venv = project_root / ".venv-crawl4ai"
    if sys.platform == "win32":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


class Crawl4aiEngine:
    """Fetches a URL via crawl4ai's AsyncWebCrawler, in a subprocess."""

    name = Engine.CRAWL4AI
    produces = "markdown"

    def fetch(
        self,
        url: str,
        *,
        proxy: str | None = None,
        timeout: int | None = None,
        **opts: object,
    ) -> str:
        python_path = resolve_crawl4ai_python()
        if not python_path.exists():
            raise BackendError(
                self.name.value,
                f"crawl4ai venv not found at {python_path}; run scripts/setup_crawl4ai_venv.sh",
            )

        request = json.dumps({"url": url, "proxy": proxy, "timeout": timeout})
        try:
            proc = subprocess.run(
                [str(python_path), str(_RUNNER_PATH)],
                input=request,
                capture_output=True,
                text=True,
                timeout=timeout or _DEFAULT_TIMEOUT,
            )
        except subprocess.TimeoutExpired as exc:
            raise BackendError(self.name.value, f"subprocess timed out: {exc}") from exc

        if proc.returncode != 0:
            reason = f"runner exited {proc.returncode}: {proc.stderr.strip()}"
            raise BackendError(self.name.value, reason)

        try:
            response = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            reason = f"unparsable runner output: {proc.stdout!r}"
            raise BackendError(self.name.value, reason) from exc

        if not response.get("ok"):
            raise BackendError(self.name.value, response.get("reason", "unknown crawl4ai failure"))

        return response["markdown"]
