"""The "Ask AURELIA" screen. No real AI is used: a stand-in plays its part."""

from functools import lru_cache
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from aurelia import analyst, checks, claude_api, examples, sample, settings

ROOT = Path(__file__).resolve().parent.parent
KEY = "sk-test-not-a-real-key"
STATUSES = ["answered", "answered", "answered", "refused", "blocked"]
HEADLINES = {"answered": "Answered.", "refused": "Refused.", "blocked": "Blocked.", "failed": "Failed."}


@lru_cache
def business():
    sales, costs = sample.load_sample()
    return analyst.load_business(sales, costs, sample.load_others())


@lru_cache
def answer_to(n):
    example = examples.EXAMPLES[n]
    return analyst.ask(example["question"], business(), examples.stand_in(example))


def test_the_examples_get_the_results_we_say_they_do():
    assert [answer_to(n).status for n in range(len(examples.EXAMPLES))] == STATUSES
    assert not any(word in examples.LABEL.lower() for word in ("recorded",))
    assert "outside the data" in answer_to(3).text
    assert answer_to(2).suggestions and answer_to(2).reasons


# ---- The screen ----

def open_screen(monkeypatch, key=None, laptop=False, state=None):
    monkeypatch.setattr(settings, "uploads_allowed", lambda *args: laptop)
    monkeypatch.setattr(settings, "ai_key", lambda *args: key)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    for name, value in (state or {}).items():
        app.session_state[name] = value
    app.run()
    app.switch_page("screens/ask.py").run()
    assert not app.exception
    return app


def words(app):
    """Everything written on the screen, tables included."""
    parts = [e.value for kind in (app.title, app.subheader, app.markdown, app.caption, app.text, app.success,
                                  app.info, app.warning, app.error) for e in kind]
    parts += [str(v) for table in app.dataframe for v in table.value.to_numpy().ravel()]
    return "\n".join(parts)


@pytest.mark.parametrize("n", range(len(examples.EXAMPLES)))
def test_each_example_is_shown_with_its_result_and_label(monkeypatch, n):
    app = open_screen(monkeypatch)
    app.radio[0].set_value(n).run()
    answer, page = answer_to(n), words(app)
    assert not app.exception
    assert "FAKE DATA" in page and "switched off" in page and examples.LABEL in page
    assert "recorded" not in page.lower()
    assert HEADLINES[answer.status] in page
    dates, _, body = answer.text.partition("\n")
    if dates.startswith("Dates used:"):
        assert [i.value for i in app.info if i.value.startswith("Dates used:")] == [dates]
    if answer.status == "blocked":
        assert "99,000" not in "\n".join(t.value for t in app.text if "wrong figure" not in t.value)
    else:
        assert (body or answer.text) in page
    for fact in answer.facts:
        assert fact.text in page
    for used in answer.evidence:
        for file_name, rows in used.files:
            assert f"{file_name} ({rows:,} rows)" in page
    for note in (*answer.notes, *answer.reasons, *answer.suggestions):
        assert note in page
    assert bool(app.get("page_link")) == bool(answer.suggestions)
    assert (analyst.REASONS_TITLE in page) == bool(answer.reasons)
    for problem in answer.problems:
        assert problem not in page


def test_with_the_ai_off_there_is_no_question_box(monkeypatch):
    app = open_screen(monkeypatch)
    assert not app.text_input and not app.chat_input and not app.checkbox


def test_the_public_copy_stays_off_even_with_a_key(monkeypatch):
    app = open_screen(monkeypatch, key=KEY, laptop=False)
    assert not app.chat_input and "switched off" in words(app)


def test_examples_are_hidden_for_own_files(monkeypatch):
    app = open_screen(monkeypatch, laptop=True, state={"use_own": True, "own": own_files()})
    page = words(app)
    assert not app.radio and examples.LABEL not in page and "FAKE DATA" not in page
    assert "about the fake café, not your files" in page


# ---- The screen with the AI on, played by a stand-in ----

def own_files(product="**Bold** <b>Tea</b>"):
    sales = pd.DataFrame({"receipt_id": ["A1", "A2"], "sold_at": ["2026-01-01 09:00", "2026-01-02 10:00"],
                          "product_id": ["P1", "P1"], "quantity": ["1", "2"],
                          "unit_price_aed": ["10.50", "10.50"]})
    costs = pd.DataFrame({"product_id": ["P1"], "product_name": [product], "category": ["Tea"],
                          "unit_cost_aed": ["2"], "effective_from": ["2026-01-01"]})
    return {"sales": checks.CHECKS["sales"](sales, {c: c for c in sales}),
            "item_costs": checks.CHECKS["item_costs"](costs, {c: c for c in costs})}


class StandIn:
    def __init__(self, written="Gross profit was AED 24.00.", error=None):
        self.written, self.error, self.sent = written, error, []

    def __call__(self, system, data, schema):
        self.sent.append(data)
        if self.error:
            raise analyst.AIError(self.error)
        if "facts" in data:
            return {"answers_question": True, "answer": self.written}
        return {"calculations": [{"calculation": "total", "measures": ["gross_profit"], "start": "", "end": "",
                                  "compare_start": "", "compare_end": "", "products": [], "check": 0}]}


def open_on(monkeypatch, ai, **kwargs):
    keys = []
    monkeypatch.setattr(claude_api, "connect", lambda key: keys.append(key) or ai)
    kwargs.setdefault("state", {"use_own": True, "own": own_files()})
    app = open_screen(monkeypatch, key=KEY, laptop=True, **kwargs)
    assert set(keys) <= {KEY}
    return app


def agree(app):
    app.checkbox[0].check().run()
    return app


def ask(app, question):
    app.chat_input[0].set_value(question).run()
    assert not app.exception
    return app


def test_nothing_can_be_asked_before_agreeing(monkeypatch):
    ai = StandIn()
    app = open_on(monkeypatch, ai)
    page = words(app)
    for said in ("sent to Anthropic", "question as you typed it", "dates", "product", "figures", "owner",
                 "names of people"):
        assert said in page
    assert not app.chat_input and not ai.sent
    assert agree(app).chat_input


def test_a_question_is_sent_once_however_often_the_screen_reruns(monkeypatch):
    ai = StandIn()
    app = ask(agree(open_on(monkeypatch, ai)), "What was our gross profit?")
    assert len(ai.sent) == 2  # choose, then write
    assert "Answered." in words(app) and "Gross profit was AED 24.00." in words(app)
    app.run()
    app.run()
    app.switch_page("screens/findings.py").run()
    app.switch_page("screens/ask.py").run()
    assert len(ai.sent) == 2 and "Gross profit was AED 24.00." in words(app)
    ask(app, "  what was our gross profit?  ")
    assert len(ai.sent) == 2 and "Nothing was sent again" in words(app)


def test_earlier_answers_can_be_seen_again_without_sending(monkeypatch):
    ai = StandIn()
    app = ask(ask(agree(open_on(monkeypatch, ai)), "First question?"), "Second question?")
    assert "Second question?" in words(app)
    app.selectbox[0].set_value(0).run()
    assert "First question?" in words(app) and len(ai.sent) == 4


def test_new_files_start_with_no_answers_and_a_new_agreement(monkeypatch):
    ai = StandIn()
    app = ask(agree(open_on(monkeypatch, ai)), "What was our gross profit?")
    app.session_state["own"] = own_files("Coffee")
    app.run()
    assert not app.chat_input and "Gross profit was AED 24.00." not in words(app)


def test_names_and_questions_are_plain_text(monkeypatch):
    ai = StandIn()
    state = {"use_own": True, "own": own_files()}
    app = ask(agree(open_on(monkeypatch, ai, state=state)), "**my** <i>question</i>?")
    assert "**my** <i>question</i>?" in [t.value for t in app.text]
    formatted = "\n".join(e.value for kind in (app.markdown, app.caption, app.success, app.info, app.warning,
                                               app.error, app.subheader) for e in kind)
    assert "<i>" not in formatted and "Bold" not in formatted


def test_a_failure_is_friendly_and_can_be_tried_again(monkeypatch):
    ai = StandIn(error="There is no connection. Check the internet.")
    app = ask(agree(open_on(monkeypatch, ai)), "What was our gross profit?")
    page = words(app)
    assert "Failed." in page and "There is no connection" in page
    ask(app, "What was our gross profit?")
    assert len(ai.sent) == 2


def test_a_missing_library_is_a_message_and_not_a_crash(monkeypatch):
    def connect(key):
        raise analyst.AIError("Anthropic's library is not installed.")
    monkeypatch.setattr(claude_api, "connect", connect)
    app = open_screen(monkeypatch, key=KEY, laptop=True)
    assert "not installed" in words(app) and not app.chat_input


def test_an_unexpected_error_never_shows_the_key(monkeypatch):
    def broken(system, data, schema):
        raise RuntimeError(f"secret {KEY}")
    app = ask(agree(open_on(monkeypatch, broken)), "What was our gross profit?")
    assert KEY not in words(app) and "Failed." in words(app)


def test_the_key_is_never_on_screen(monkeypatch):
    app = ask(agree(open_on(monkeypatch, StandIn())), "What was our gross profit?")
    assert KEY not in words(app) and KEY not in str(app.session_state)
