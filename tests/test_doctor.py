from grabber import doctor
from grabber.doctor import BROKEN, NOT_INSTALLED, OK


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
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "python").write_text("")
    (bindir / "crawl4ai-doctor").write_text("")
    monkeypatch.setattr(doctor, "resolve_crawl4ai_python", lambda: bindir / "python")
    monkeypatch.setattr(doctor, "_run", lambda cmd, timeout=120: _proc(returncode=0))
    report = doctor.probe_crawl4ai()
    assert report.status == OK


def test_probe_crawl4ai_broken_on_doctor_failure(monkeypatch, tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "python").write_text("")
    (bindir / "crawl4ai-doctor").write_text("")
    monkeypatch.setattr(doctor, "resolve_crawl4ai_python", lambda: bindir / "python")
    monkeypatch.setattr(doctor, "_run", lambda cmd, timeout=120: _proc(returncode=1))
    report = doctor.probe_crawl4ai()
    assert report.status == BROKEN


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
