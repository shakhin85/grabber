"""Backend health probing for `grabber doctor` (FR-10).

Reports, per backend, whether it is `ok` / `broken` / `not-installed`, plus a
Playwright version-clash check via `pip check`. `run_doctor(fix=True)` runs the
documented install steps (`scrapling install`, `scripts/setup_crawl4ai_venv.sh`)
before re-probing. All shelling-out goes through `_run`, which tests monkeypatch.
"""

import importlib.util
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from grabber.core.engines.crawl4ai_engine import resolve_crawl4ai_python

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_SETUP_SCRIPT = _PROJECT_ROOT / "scripts" / "setup_crawl4ai_venv.sh"

OK = "ok"
BROKEN = "broken"
NOT_INSTALLED = "not-installed"


@dataclass
class BackendReport:
    """One backend's health line in the doctor report."""

    name: str
    status: str
    detail: str


def _run(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    """Run a command, capturing output; never raises on non-zero exit."""
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)


def probe_scrapling() -> BackendReport:
    """Report Scrapling install status (import-level; browser via --fix)."""
    if importlib.util.find_spec("scrapling") is None:
        hint = "not importable; install .[scrapling], run `scrapling install`"
        return BackendReport("scrapling", NOT_INSTALLED, hint)
    return BackendReport("scrapling", OK, "importable in main venv")


def probe_crawl4ai() -> BackendReport:
    """Report crawl4ai isolated-venv status via `crawl4ai-doctor`."""
    python_path = resolve_crawl4ai_python()
    if not python_path.exists():
        return BackendReport(
            "crawl4ai", NOT_INSTALLED, f"venv missing at {python_path}; run {_SETUP_SCRIPT.name}"
        )
    doctor_bin = python_path.parent / "crawl4ai-doctor"
    if not doctor_bin.exists():
        return BackendReport("crawl4ai", BROKEN, "venv exists but crawl4ai-doctor missing")
    try:
        proc = _run([str(doctor_bin)])
    except (OSError, subprocess.SubprocessError) as exc:
        return BackendReport("crawl4ai", BROKEN, f"crawl4ai-doctor failed to run: {exc}")
    if proc.returncode == 0:
        return BackendReport("crawl4ai", OK, "crawl4ai-doctor passed")
    return BackendReport("crawl4ai", BROKEN, f"crawl4ai-doctor exited {proc.returncode}")


def probe_playwright() -> BackendReport:
    """Detect a Playwright/dependency version-clash for the main venv.

    Uses `uv pip check` (not `python -m pip check`): a `uv venv` ships no pip,
    so `python -m pip check` fails with "No module named pip" and would falsely
    report a conflict.
    """
    try:
        proc = _run(["uv", "pip", "check", "--python", sys.executable])
    except FileNotFoundError:
        return BackendReport("pip-check", NOT_INSTALLED, "uv not found; cannot verify conflicts")
    except (OSError, subprocess.SubprocessError) as exc:
        return BackendReport("pip-check", BROKEN, f"pip check failed to run: {exc}")
    if proc.returncode == 0:
        return BackendReport("pip-check", OK, "no dependency conflicts")
    detail = (proc.stdout or proc.stderr).strip().replace("\n", "; ")
    return BackendReport("pip-check", BROKEN, detail or "conflicts reported")


def _apply_fix() -> list[str]:
    """Run the documented install steps; return human-readable outcome lines."""
    outcomes: list[str] = []

    if importlib.util.find_spec("scrapling") is not None:
        proc = _run(["scrapling", "install"], timeout=600)
        outcomes.append(f"scrapling install -> exit {proc.returncode}")
    else:
        outcomes.append("scrapling install -> skipped (scrapling not installed)")

    if _SETUP_SCRIPT.exists():
        proc = _run(["bash", str(_SETUP_SCRIPT)], timeout=600)
        outcomes.append(f"{_SETUP_SCRIPT.name} -> exit {proc.returncode}")
    else:
        outcomes.append(f"{_SETUP_SCRIPT.name} -> missing")

    return outcomes


def run_doctor(fix: bool = False) -> tuple[list[BackendReport], list[str]]:
    """Probe all backends; when `fix`, run install steps first. Returns (reports, fix_log)."""
    fix_log = _apply_fix() if fix else []
    reports = [probe_scrapling(), probe_crawl4ai(), probe_playwright()]
    return reports, fix_log
