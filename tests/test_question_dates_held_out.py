"""Ways of asking about dates, written before the fix and first run only after it."""

import pytest

from tests.test_analyst import StandIn, ask, choose


def status(question, start="", end=""):
    ai = StandIn([choose("total", "net_sales", start=start, end=end)], "Net sales were AED 3,040.00.")
    return ask(ai, question=question).status


@pytest.mark.parametrize("question", [
    "Compare 2024 and 2026", "Our profit for the year 2023?", "2025's sales please", "sales 2025/26", "FY2025 results?",
    "third quarter profit?", "Q4 profit", "11.2025 net sales", "Profit on 2025/12/24?", "Sales in '25?",
    "How was the previous year?", "How much did we sell at Eid?", "Sales over the winter holidays?",
    "How did we do two months ago?", "Sales this week?"])
def test_unseen_dates_outside_the_data_or_unclear_are_refused(question):
    assert status(question) == "refused"


@pytest.mark.parametrize("question", [
    "Net sales for March and April 2026?", "Total sales in 2026 please",
    "What are our net sales?", "Net sales from 1/3/2026 to 30/4/2026?", "May I see the net sales?",
    "Are net sales above 2000 dirhams?"])
def test_unseen_ordinary_questions_are_answered(question):
    assert status(question) == "answered"


def test_a_question_about_one_month_needs_the_dates_of_that_month():
    # Until step 9 this was answered even when the AI had picked all the dates.
    assert status("How much did we sell in March?") == "refused"
    ai = StandIn([choose("total", "net_sales", start="2026-03-01", end="2026-03-31")], "Net sales were AED 1,240.00.")
    assert ask(ai, question="How much did we sell in March?").status == "answered"
