"""Approve and Reject may only add a line to the log. Nothing else may change."""

import hashlib
import os
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from aurelia import calculate, decisions, findings, sample, settings
from tests.test_findings import example

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", ".venv", ".pytest_cache", "__pycache__", "fake_data_maker", ".claude"}


def project_files():
    """Every project file. Skipped folders are never entered: .venv alone holds over 14,000 files."""
    for folder, folders, files in os.walk(ROOT):
        folders[:] = [name for name in folders if name not in SKIP]
        yield from (Path(folder) / name for name in files if name not in SKIP)


def fingerprints():
    """A hash of every project file, so any change shows up."""
    return {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in project_files()}


# ---- The log file ----

def test_log_only_grows_and_keeps_every_letter(tmp_path):
    path = tmp_path / "decisions.csv"
    assert decisions.load(path) == []
    when = datetime(2026, 12, 25, 14, 30)
    first = decisions.entry(example(), "Approved", " Ask Omar, then \"decide\"\nقهوة ", "Fake café", when)
    decisions.save(first, path)
    before = path.read_bytes()
    second = decisions.entry(example(), "Rejected", now=when)
    decisions.save(second, path)
    assert path.read_bytes().startswith(before)
    assert decisions.load(path) == [first, second]
    assert first["decided_at"] == "2026-12-25 14:30" and first["note"].endswith("قهوة")


def test_latest_decision_belongs_to_the_same_data():
    log = [decisions.entry(example(), "Approved", data="Fake café"),
           decisions.entry(example(), "Rejected", data="My own files")]
    assert decisions.latest(log, "k", "Fake café")["decision"] == "Approved"
    assert decisions.latest(log, "k", "My own files")["decision"] == "Rejected"
    assert decisions.latest(log, "other", "Fake café") is None


def test_only_approve_or_reject():
    with pytest.raises(ValueError):
        decisions.entry(example(), "Do it now")


def test_git_ignores_the_log():
    assert "decisions*.csv" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert decisions.LOG_FILE.name == "decisions.csv"


# ---- The screens ----

@pytest.fixture
def log_file(tmp_path, monkeypatch):
    path = tmp_path / "decisions.csv"
    monkeypatch.setattr(decisions, "LOG_FILE", path)
    return path


def open_screen(monkeypatch, name, laptop, state=None):
    monkeypatch.setattr(settings, "uploads_allowed", lambda *args: laptop)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    for key, value in (state or {}).items():
        app.session_state[key] = value
    app.run()
    app.switch_page(f"screens/{name}.py").run()
    assert not app.exception
    return app


def text(app):
    return " ".join(e.value for kind in (app.markdown, app.caption, app.success, app.info, app.warning, app.error)
                    for e in kind)


@lru_cache  # the same answer every time, so work it out once
def fake_cafe_findings():
    sales, costs = sample.load_sample()
    others = sample.load_others()
    tables = [others[kind].clean for kind in ("expenses", "inventory", "staff_shifts", "customers")]
    lines = calculate.line_figures(sales.clean, costs.clean)
    return findings.ranked(findings.run_checks(lines, costs.clean, *tables))


def test_findings_screen_shows_all_parts_of_every_finding(monkeypatch, log_file):
    app = open_screen(monkeypatch, "findings", laptop=False)
    page = text(app)
    ranked = fake_cafe_findings()
    assert ranked
    assert "FAKE DATA" in page and "days with no sales" in page  # labels and missing data come along
    for finding in ranked:
        for part in (finding.title, finding.saw, finding.money.formula, finding.sure_why, finding.action,
                     *finding.reasons, *finding.others, *finding.check_first):
            assert part in page
        assert f"AED {finding.money.aed_per_month:,.0f} a month" in page
        assert finding.evidence.sources[0][0] in page
    assert page.count("Possible reasons, not proven") == len(ranked)
    assert len(app.get("plotly_chart")) == len(ranked)
    assert list(app.table[-1].value["Check"]) == list(findings.NAMES.values())


def test_findings_never_claim_a_cause():
    for finding in fake_cafe_findings():
        words = " ".join([finding.title, finding.saw, *finding.reasons, *finding.others]).lower()
        for claim in ("caused by", "because of", "due to", "led to", "as a result"):
            assert claim not in words


def test_approve_on_the_laptop_changes_only_the_log(monkeypatch, log_file):
    app = open_screen(monkeypatch, "findings", laptop=True)
    before = fingerprints()
    app.text_input[0].set_value("Talk to the supplier").run()
    assert not log_file.exists()
    app.button[0].click().run()
    assert not app.exception
    line, = decisions.load(log_file)
    assert (line["decision"], line["note"]) == ("Approved", "Talk to the supplier")
    assert line["title"] == fake_cafe_findings()[0].title
    assert "**Approved** on" in text(app)

    app.button[1].click().run()  # changing my mind adds a line, it does not replace one
    assert [d["decision"] for d in decisions.load(log_file)] == ["Approved", "Rejected"]
    assert fingerprints() == before
    assert list(log_file.parent.iterdir()) == [log_file]

    shown = open_screen(monkeypatch, "decisions", laptop=True).dataframe[0].value
    assert list(shown["Decision"]) == ["Rejected", "Approved"]


def test_public_copy_writes_no_file_and_forgets(monkeypatch, log_file):
    app = open_screen(monkeypatch, "findings", laptop=False)
    before = fingerprints()
    app.button[0].click().run()
    app.switch_page("screens/decisions.py").run()
    assert list(app.dataframe[0].value["Decision"]) == ["Approved"]
    assert not log_file.exists() and fingerprints() == before

    visitor = open_screen(monkeypatch, "decisions", laptop=False)
    assert not visitor.dataframe and "No decisions yet" in text(visitor)


def test_a_locked_log_says_not_saved(monkeypatch, log_file):
    def locked(line, path=None):
        raise PermissionError
    app = open_screen(monkeypatch, "findings", laptop=True)
    monkeypatch.setattr(decisions, "save", locked)
    app.button[0].click().run()
    assert "**not saved**" in text(app) and "**Approved** on" not in text(app)


def test_own_sales_without_costs_still_run_the_sales_checks(monkeypatch, log_file):
    from aurelia import checks
    raw = pd.DataFrame({"receipt_id": ["A", "B"], "sold_at": ["2026-01-01", "2026-01-31"],
                        "product_id": ["X", "X"], "quantity": ["1", "1"], "unit_price_aed": ["21", "21"]})
    own = {"sales": checks.check_sales(raw, {c: c for c in raw.columns})}
    app = open_screen(monkeypatch, "findings", laptop=True, state={"use_own": True, "own": own})
    results = list(app.table[-1].value["Result"])
    assert results[0] == results[2] == "Not checked: needs item_costs.csv"
    assert "6 whole months" in results[1]  # without costs, check 2 follows sales instead of profit
    assert all(r.startswith("Not checked: needs") for r in results)
    assert "FAKE DATA" not in text(app)
