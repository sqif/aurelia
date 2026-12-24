"""Tests for the safe defaults."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from aurelia import settings

ROOT = Path(__file__).resolve().parent.parent


def test_uploads_are_off_unless_the_private_file_says_on(tmp_path):
    path = tmp_path / "local_settings.toml"
    assert settings.uploads_allowed(path) is False
    for text in ("allow_uploads = false", 'allow_uploads = "true"', "not valid toml [", ""):
        path.write_text(text)
        assert settings.uploads_allowed(path) is False
    path.write_text("allow_uploads = true")
    assert settings.uploads_allowed(path) is True


def test_app_never_reads_the_answer_folder():
    code = [ROOT / "app.py", *ROOT.glob("aurelia/*.py"), *ROOT.glob("screens/*.py")]
    for path in code:
        assert "fake_data_maker" not in path.read_text(encoding="utf-8"), path


def open_app(monkeypatch, allowed):
    monkeypatch.setattr(settings, "uploads_allowed", lambda *args: allowed)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    return app


def test_public_copy_shows_the_fake_cafe_with_no_upload(monkeypatch):
    app = open_app(monkeypatch, False)
    assert any("FAKE DATA" in w.value for w in app.warning)
    assert len(app.get("file_uploader")) == 0 and len(app.radio) == 0


def test_private_copy_offers_upload(monkeypatch):
    app = open_app(monkeypatch, True)
    app.radio[0].set_value("My own files").run()
    assert not app.exception
    assert len(app.get("file_uploader")) == 6  # one for each file
    assert not any("FAKE DATA" in w.value for w in app.warning)
