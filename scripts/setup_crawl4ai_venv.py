#!/usr/bin/env python3
"""Creates the isolated venv that hosts crawl4ai (kept separate from the main
venv because crawl4ai==0.9.0 pins lxml<6, incompatible with Scrapling's
lxml>=6.1.1 requirement — see docs/PRD.md §6).

Not run automatically by M2: `grabber.core.engines.crawl4ai_engine` shells out
to the venv's interpreter at fetch time, so this only needs to run once per
machine before crawl4ai fallback is usable.

Python rather than shell so it runs from PowerShell/cmd as well as a POSIX
shell — `grabber doctor --fix` invokes it with the current interpreter. The
venv layout differs per OS: `Scripts/*.exe` on Windows, `bin/*` elsewhere.
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VENV = PROJECT_ROOT / ".venv-crawl4ai"
CRAWL4AI_VERSION = "crawl4ai==0.9.0"


def venv_bin(name: str) -> Path:
    """Resolve an executable inside the crawl4ai venv, per-OS."""
    if sys.platform == "win32":
        return VENV / "Scripts" / f"{name}.exe"
    return VENV / "bin" / name


def run(cmd: list[str]) -> None:
    """Run `cmd`, echoing it; abort the script on a non-zero exit."""
    print(f"$ {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, cwd=PROJECT_ROOT, check=False)
    if proc.returncode != 0:
        sys.exit(f"failed ({proc.returncode}): {' '.join(cmd)}")


def main() -> None:
    """Create the venv, install crawl4ai into it, then run crawl4ai-setup."""
    run(["uv", "venv", str(VENV), "--python", "3.12"])
    # `uv venv` ships no pip inside the venv; install into it via uv's --python.
    run(["uv", "pip", "install", "-q", "--python", str(venv_bin("python")), CRAWL4AI_VERSION])
    run([str(venv_bin("crawl4ai-setup"))])


if __name__ == "__main__":
    main()
