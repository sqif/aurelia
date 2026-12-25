"""Questions written before question_rules.py, and first run only after it was finished.

First run on 2026-12-25: see docs/PROGRESS.md, "Rules set in step 9".
"""

import pytest

from tests.test_question_rules import WHOLE, ok

RIGHT = [
    ("Did we make money in February?", ("2026-02-01", "2026-02-28")),
    ("Net sales for July 2026, please", ("2026-07-01", "2026-07-31")),
    ("What did we earn between April and June?", ("2026-04-01", "2026-06-30")),
    ("Gross profit, Jan - Mar 2026", ("2026-01-01", "2026-03-31")),
    ("How much was wasted in the third quarter of 2026?", ("2026-07-01", "2026-09-30")),
    ("Wages from 1 August to 14 August 2026", ("2026-08-01", "2026-08-14")),
    ("Sales on 14 February", ("2026-02-14", "2026-02-14")),
    ("Expenses in the first week of May 2026", ("2026-05-01", "2026-05-07")),
    ("Sales until the end of March", ("2026-01-01", "2026-03-31")),
    ("Sales after June 2026", ("2026-07-01", "2026-11-30")),
    ("Our 2026 results so far", WHOLE),
    ("How many receipts did we have in October and November?", ("2026-10-01", "2026-11-30")),
]


@pytest.mark.parametrize("question, period", RIGHT)
def test_right_dates_are_accepted(question, period):
    assert ok(question, period)


@pytest.mark.parametrize("question, period", RIGHT)
def test_wrong_dates_are_refused(question, period):
    assert not ok(question, ("2026-05-10", "2026-09-20"))
    if period != WHOLE:
        assert not ok(question, WHOLE)
