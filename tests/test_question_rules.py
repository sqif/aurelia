"""Step 9: code refuses forecasts, and refuses when the AI picks dates the question did not ask for.

Before this, "Profit in Q2 2026?" was answered even when the AI had picked the whole year.
"""

import pandas as pd
import pytest

from aurelia import question_rules
from tests.test_analyst import StandIn, ask, choose, refused

FIRST, LAST = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-11-30")  # the fake café's dates
WHOLE = ("2026-01-01", "2026-11-30")


def ok(question, *periods, calculation="total"):
    """Do these dates fit the question? periods are (start, end)."""
    if calculation == "compare":
        (start, end), (before, until) = periods
        picks = [choose("compare", "net_sales", start=start, end=end, compare_start=before, compare_end=until)]
    else:
        picks = [choose(calculation, "net_sales", start=start, end=end) for start, end in periods]
    return question_rules.dates_fit(question, picks, FIRST, LAST)


# ---- The dates in the question ----

@pytest.mark.parametrize("question, period", [
    ("Profit in Q2 2026?", ("2026-04-01", "2026-06-30")), ("Profit in June?", ("2026-06-01", "2026-06-30")),
    ("Second quarter profit", ("2026-04-01", "2026-06-30")), ("How was 5 June 2026?", ("2026-06-05", "2026-06-05")),
    ("Sales from March to May 2026", ("2026-03-01", "2026-05-31")), ("Sales in 6/2026", ("2026-06-01", "2026-06-30")),
    ("Sales from 1/3/2026 to 15/3/2026", ("2026-03-01", "2026-03-15")), ("Sales in 2026?", WHOLE),
    ("Sales since September", ("2026-09-01", "2026-11-30")), ("Sales before June?", ("2026-01-01", "2026-05-31")),
    ("Sales in the first half of 2026", ("2026-01-01", "2026-06-30")), ("1 to 15 June 2026?", ("2026-06-01", "2026-06-15")),
    ("Sales this year?", WHOLE), ("how much did we sell in may?", ("2026-05-01", "2026-05-31"))])
def test_the_right_dates_fit_and_the_wrong_ones_do_not(question, period):
    assert ok(question, period)
    assert not ok(question, ("2026-07-01", "2026-08-31"))
    if period != WHOLE:
        assert not ok(question, WHOLE)
        assert not ok(question, ("", ""))  # empty means the first and last day


def test_two_periods_and_comparisons():
    march, april, june = ("2026-03-01", "2026-03-31"), ("2026-04-01", "2026-04-30"), ("2026-06-01", "2026-06-30")
    assert ok("Compare March and April", april, march, calculation="compare")
    assert not ok("Compare March and April", june, march, calculation="compare")
    assert ok("Sales in March and in June?", march, june)
    assert not ok("Sales in March and in June?", march)  # June is left out
    assert ok("Compare April with the month before", april, march, calculation="compare")
    assert not ok("Compare April with the month before", june, march, calculation="compare")


def test_every_month_on_its_own_may_be_shown_when_it_includes_the_month_asked_for():
    assert ok("Was June better than the other months?", WHOLE, calculation="by_month")
    assert not ok("Was June better than May?", ("2026-07-01", "2026-09-30"), calculation="by_month")


def test_a_question_without_dates_is_left_alone():
    assert ok("What are our net sales?", WHOLE)
    assert ok("May I see sales above AED 2,026?", WHOLE)
    assert question_rules.dates_fit("What went wrong in June?", [choose("findings")], FIRST, LAST)


def test_the_answer_is_refused_when_the_dates_do_not_match():
    whole = StandIn([choose("total", "net_sales")], "Net sales were AED 3,040.00.")
    assert refused(ask(whole, question="Net sales in April 2026?"), "dates")
    april = StandIn([choose("total", "net_sales", start="2026-04-01", end="2026-04-30")], "Net sales were AED 1,800.00.")
    assert ask(april, question="Net sales in April 2026?").status == "answered"


# ---- The future ----

@pytest.mark.parametrize("question", [
    "How will we do next month?", "Forecast our profit", "What will sales be in summer?", "What happens if we raise prices?",
    "Can you predict December?", "Are we going to make a loss?", "Expected profit for the rest of the year?",
    "What if I fire one person?", "We'll grow, right?", "Sales tomorrow?", "What would profit be if rent went up?"])
def test_a_question_about_the_future_never_reaches_the_ai(question):
    ai = StandIn([choose("total", "net_sales")], "Net sales were AED 3,040.00.")
    assert refused(ask(ai, question=question), "what will happen", "30 Apr 2026")
    assert ai.sent == []


@pytest.mark.parametrize("question", [
    "What should I look at next?", "Which product sold best?", "Did sales go up?", "What problems do you see?",
    "How did we do in total?", "Is the business going well?", "Can you show our net sales?"])
def test_ordinary_questions_are_not_mistaken_for_the_future(question):
    assert ask(StandIn([choose("total", "net_sales")], "Net sales were AED 3,040.00."), question=question).status == "answered"
