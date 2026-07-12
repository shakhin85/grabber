from grabber import doctor
from grabber.doctor import BROKEN, NOT_INSTALLED, OK


def _fake_venv(tmp_path):
    """Build a fake crawl4ai venv layout; return its python path."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "python").write_text("")
    return bindir / "python"


def _proc(returncode=0, stdout="", stderr=""):
    class P:
        pass

    p = P()
    p.returncode = returncode
    p.stdout = stdout
    p.stderr = stderr
    return p


def test_probe_scrapling_not_installed(monkeypatch):
    monkeypatch.setattr(doctor.importlib.util, "find_spec", lambda name: None)
    report = doctor.probe_scrapling()
    assert report.status == NOT_INSTALLED


def test_probe_scrapling_ok(monkeypatch):
    monkeypatch.setattr(doctor.importlib.util, "find_spec", lambda name: object())
    report = doctor.probe_scrapling()
    assert report.status == OK


def test_probe_crawl4ai_venv_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(doctor, "resolve_crawl4ai_python", lambda: tmp_path / "nope" / "python")
    report = doctor.probe_crawl4ai()
    assert report.status == NOT_INSTALLED


def test_probe_crawl4ai_ok(monkeypatch, tmp_path):
    python_path = _fake_venv(tmp_path)
    monkeypatch.setattr(doctor, "resolve_crawl4ai_python", lambda: python_path)
    monkeypatch.setattr(doctor, "_run", lambda cmd, timeout=120: _proc(returncode=0))
    report = doctor.probe_crawl4ai()
    assert report.status == OK


def test_probe_crawl4ai_imports_inside_the_venv(monkeypatch, tmp_path):
    """The probe must import crawl4ai with the venv's own interpreter — not run
    `crawl4ai-doctor`, which launches a browser and times out (see probe docstring)."""
    python_path = _fake_venv(tmp_path)
    monkeypatch.setattr(doctor, "resolve_crawl4ai_python", lambda: python_path)
    seen: list[list[str]] = []

    def fake_run(cmd, timeout=120):
        seen.append(cmd)
        return _proc(returncode=0)

    monkeypatch.setattr(doctor, "_run", fake_run)
    doctor.probe_crawl4ai()

    assert seen == [[str(python_path), "-c", "import crawl4ai"]]


def test_probe_crawl4ai_broken_on_import_failure(monkeypatch, tmp_path):
    python_path = _fake_venv(tmp_path)
    monkeypatch.setattr(doctor, "resolve_crawl4ai_python", lambda: python_path)
    monkeypatch.setattr(
        doctor,
        "_run",
        lambda cmd, timeout=120: _proc(returncode=1, stderr="ModuleNotFoundError: crawl4ai"),
    )
    report = doctor.probe_crawl4ai()
    assert report.status == BROKEN
    assert "ModuleNotFoundError" in report.detail


def test_probe_playwright_conflict(monkeypatch):
    clash = _proc(returncode=1, stdout="playwright incompatible")
    monkeypatch.setattr(doctor, "_run", lambda cmd, timeout=120: clash)
    report = doctor.probe_playwright()
    assert report.status == BROKEN
    assert "playwright" in report.detail


def test_run_doctor_without_fix_skips_install(monkeypatch):
    report = doctor.BackendReport("x", OK, "")
    monkeypatch.setattr(doctor, "probe_scrapling", lambda: report)
    monkeypatch.setattr(doctor, "probe_crawl4ai", lambda: report)
    monkeypatch.setattr(doctor, "probe_playwright", lambda: report)
    reports, fix_log = doctor.run_doctor(fix=False)
    assert fix_log == []
    assert len(reports) == 3
