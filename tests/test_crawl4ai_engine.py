import json
import subprocess

import pytest

from grabber.core.engines.crawl4ai_engine import Crawl4aiEngine
from grabber.core.errors import BackendError


def _fake_completed(stdout: str, returncode: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr="")


def test_fetch_success(monkeypatch, tmp_path):
    fake_python = tmp_path / "python"
    fake_python.touch()
    monkeypatch.setenv("GRABBER_CRAWL4AI_PYTHON", str(fake_python))
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: _fake_completed(json.dumps({"ok": True, "markdown": "# X"})),
    )

    result = Crawl4aiEngine().fetch("https://example.com")

    assert result == "# X"


def test_fetch_ok_false_raises_backend_error(monkeypatch, tmp_path):
    fake_python = tmp_path / "python"
    fake_python.touch()
    monkeypatch.setenv("GRABBER_CRAWL4AI_PYTHON", str(fake_python))
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: _fake_completed(json.dumps({"ok": False, "reason": "boom"})),
    )

    with pytest.raises(BackendError):
        Crawl4aiEngine().fetch("https://example.com")


def test_fetch_nonzero_rc_raises_backend_error(monkeypatch, tmp_path):
    fake_python = tmp_path / "python"
    fake_python.touch()
    monkeypatch.setenv("GRABBER_CRAWL4AI_PYTHON", str(fake_python))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: _fake_completed("", returncode=1))

    with pytest.raises(BackendError):
        Crawl4aiEngine().fetch("https://example.com")


def test_venv_not_found_raises_backend_error(monkeypatch, tmp_path):
    monkeypatch.setenv("GRABBER_CRAWL4AI_PYTHON", str(tmp_path / "missing" / "python"))

    with pytest.raises(BackendError):
        Crawl4aiEngine().fetch("https://example.com")
