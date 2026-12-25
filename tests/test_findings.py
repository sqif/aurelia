"""Tests for checks 1 to 5. Every café here is invented and tiny, so the answers can be worked out by hand.

Prices include 5% VAT: 21.00 -> 20.00 net, 10.50 -> 10.00 net.
"""

import dataclasses

import pandas as pd
import pytest

from aurelia import calculate, findings
from aurelia.findings import Bars, Evidence, Finding, Money

NAMES = {"T": "Tea", "C": "Cake"}


def costs_table(rows):
    """rows: (product, cost, start date)"""
    return pd.DataFrame({"product_id": [r[0] for r in rows], "product_name": [NAMES[r[0]] for r in rows],
                         "category": "Any", "unit_cost_aed": [float(r[1]) for r in rows],
                         "effective_from": pd.to_datetime([r[2] for r in rows])})


def sell(start, end, make):
    """make(day) gives that day's sales: (receipt number, hour, product, quantity, price)."""
    rows = [(f"{day:%Y%m%d}-{n}", day + pd.Timedelta(hours=hour), product, quantity, price)
            for day in pd.date_range(start, end) for n, hour, product, quantity, price in make(day)]
    return pd.DataFrame(rows, columns=["receipt_id", "sold_at", "product_id", "quantity", "unit_price_aed"])


def run(number, sales, costs):
    lines = calculate.line_figures(sales, costs)
    return findings.run_checks(lines, costs)[number - 1]


def no_problem(result):
    return not result.findings and result.status.startswith("Checked, nothing found")


# ---- Check 1: popular products that earn little ----

def low_margin_result(tea_cost, tea_sold=20, costs=None):
    """30 days: tea sells for 10 net, and 10 cakes a day sell for 20 net and cost 5 (75% margin)."""
    sales = sell("2026-04-01", "2026-04-30", lambda day: [(1, 9, "T", tea_sold, 10.5), (2, 9, "C", 10, 21.0)])
    costs = costs if costs is not None else costs_table([("T", tea_cost, "2026-01-01"), ("C", 5, "2026-01-01")])
    return run(1, sales, costs)


def test_low_margin_is_found():
    # Tea keeps 10 - 6 = 4 of 10, so 40%. To keep 50% it needs 1 more on each of 600 teas in 30 days.
    result = low_margin_result(6)
    finding, = result.findings
    assert finding.key == "low_margin:T"
    assert finding.money.aed_per_month == pytest.approx(600 / 30 * 365 / 12)
    assert finding.money.estimate
    assert finding.sure == "low"  # one month only
    assert finding.evidence.sources == (("sales.csv", 30), ("item_costs.csv", 1))


def test_exactly_at_the_limit_is_not_low():
    assert no_problem(low_margin_result(5))


def test_low_margin_on_a_product_that_hardly_sells_is_not_reported():
    assert no_problem(low_margin_result(9, tea_sold=1))


def test_small_problem_is_named_but_gets_no_card():
    # 0.5 missing on each of 20 teas a day is about AED 304 a month, under the 500 limit.
    result = low_margin_result(5.5)
    assert not result.findings and len(result.smaller) == 1
    assert "nothing found above AED 500 a month" in result.status


def test_low_margin_with_missing_costs():
    assert run(1, sell("2026-04-01", "2026-04-30", lambda day: [(1, 9, "T", 9, 10.5)]), None).status \
        == "Not checked: needs item_costs.csv"
    partly = low_margin_result(0, costs=costs_table([("C", 5, "2026-01-01")]))
    assert any("Not checked for T" in note for note in partly.notes)


# ---- Check 2: profit falling over time ----

def profit_result(per_day, start="2026-01-01", costs=None, end="2026-06-30", skip=()):
    """per_day(day) teas a day, 20 net each, costing 5: 15 profit each."""
    sales = sell(start, end, lambda day: [] if day in skip else [(1, 9, "T", per_day(day), 21.0)])
    return run(2, sales, costs if costs is not None else costs_table([("T", 5, "2020-01-01")]))


def test_falling_profit_is_found():
    # 20 teas a day, then 16: profit 300 a day, then 240. The gap is 60 a day.
    result = profit_result(lambda day: 20 if day.month <= 3 else 16)
    finding, = result.findings
    assert finding.money.aed_per_month == pytest.approx(60 * 365 / 12)
    assert finding.sure == "medium"  # last year is not in the data, so it could be the season
    assert "at the same time as" in finding.saw


def test_slow_fall_is_found_against_the_first_months():
    # 12 fewer teas each month: under 5% in 3 months (916 -> 880), but over 10% since the start (988).
    result = profit_result(lambda day: 1000 - 12 * (day.month - 1), end="2026-12-31")
    finding, = result.findings
    assert "Jan 2026 to Mar 2026" in finding.evidence.period


def test_steady_profit_with_busy_saturdays_and_a_partial_month_is_not_reported():
    # Months have different numbers of Saturdays, two days are missing, and July has only 3 days.
    gaps = (pd.Timestamp("2026-05-04"), pd.Timestamp("2026-05-05"))
    result = profit_result(lambda day: 60 if day.day_of_week == 5 else 20, end="2026-07-03", skip=gaps)
    assert no_problem(result)


def test_fall_that_also_happened_last_year_is_marked_low():
    result = profit_result(lambda day: 16 if 4 <= day.month <= 6 else 20, start="2025-01-01")
    finding, = result.findings
    assert finding.sure == "low" and "season" in finding.sure_why


def test_fall_that_is_new_compared_with_last_year_is_high():
    result = profit_result(lambda day: 16 if day >= pd.Timestamp("2026-04-01") else 20, start="2025-01-01")
    assert result.findings[0].sure == "high"


def test_profit_check_says_when_it_cannot_run():
    assert "needs 6 whole months of sales, and this file has 2 whole months" in profit_result(
        lambda day: 20, end="2026-02-28").status
    # Costs that start in April would make profit look as if it jumped.
    late = profit_result(lambda day: 20, costs=costs_table([("T", 5, "2026-04-01")]))
    assert late.status.startswith("Not checked: only 0% of sales have an item cost")


# ---- Check 3: cost rising, price the same ----

def cost_result(costs, price=lambda day: 21.0, end="2026-06-30"):
    sales = sell("2026-01-01", end, lambda day: [(1, 9, "T", 10, price(day))])
    return run(3, sales, costs)


def test_rising_cost_is_found():
    # Cost 5 -> 8 on 1 April, price unchanged: 3 less on each of 10 teas a day, for all of the latest 3 months.
    result = cost_result(costs_table([("T", 5, "2025-01-01"), ("T", 8, "2026-04-01")]))
    finding, = result.findings
    assert finding.money.aed_per_month == pytest.approx(30 * 365 / 12)
    assert finding.sure == "high" and not finding.money.estimate
    assert "since 1 Apr 2026" in finding.saw and "stayed the same" in finding.title


def test_rising_cost_covered_by_the_price_is_not_reported():
    # Net price goes 20 -> 23 on the same day, which covers the 3.
    result = cost_result(costs_table([("T", 5, "2025-01-01"), ("T", 8, "2026-03-01")]),
                         lambda day: 24.15 if day.month >= 3 else 21.0)
    assert no_problem(result)


def test_price_that_only_covers_part_leaves_the_rest():
    # Net price goes 20 -> 21, so 2 of the 3 are left. The title must not say the price stayed the same.
    result = cost_result(costs_table([("T", 5, "2025-01-01"), ("T", 8, "2026-03-01")]),
                         lambda day: 22.05 if day.month >= 3 else 21.0)
    finding, = result.findings
    assert finding.money.aed_per_month == pytest.approx(20 * 365 / 12)
    assert "did not keep up" in finding.title


def test_cost_that_rose_and_came_back_is_not_reported():
    assert no_problem(cost_result(costs_table(
        [("T", 5, "2025-01-01"), ("T", 8, "2026-03-01"), ("T", 5, "2026-04-01")])))


def test_recent_cost_rise_is_less_certain_and_an_estimate():
    finding, = cost_result(costs_table([("T", 5, "2025-01-01"), ("T", 8, "2026-06-20")])).findings
    assert finding.sure == "low" and finding.money.estimate


def test_rising_cost_with_missing_data():
    assert cost_result(None).status == "Not checked: needs item_costs.csv"
    short = cost_result(costs_table([("T", 5, "2025-01-01")]), end="2026-01-20")
    assert short.status == "Not checked: needs 1 whole month of sales, and this file has none"


# ---- Check 4: spending per receipt falling, receipts steady ----

def spend_result(items, receipts=lambda day: 20, end="2026-06-30", costs=None):
    """Each receipt buys items(day) teas at 20 net."""
    sales = sell("2026-01-01", end, lambda day: [(n, 9, "T", items(day), 21.0) for n in range(receipts(day))])
    return run(4, sales, costs)


def two_then_one(day):
    return 2 if day.month <= 3 else 1


def test_falling_spend_is_found():
    # 40 -> 20 per receipt, 20 receipts a day: 400 a day less sales. With no costs it stays in net sales.
    finding, = spend_result(two_then_one).findings
    assert finding.money.aed_per_month == pytest.approx(400 * 365 / 12)
    assert finding.money.kind == "net sales" and "not profit" in finding.money.formula
    # Tea costs 5 of 20, a 75% margin, so the profit involved is three quarters of that.
    finding, = spend_result(two_then_one, costs=costs_table([("T", 5, "2020-01-01")])).findings
    assert finding.money.aed_per_month == pytest.approx(300 * 365 / 12)
    assert finding.money.kind == "gross profit"


def test_falling_spend_with_falling_receipts_is_another_story():
    assert no_problem(spend_result(two_then_one, lambda day: 20 if day.month <= 3 else 15))


def test_steady_spend_is_not_reported():
    assert no_problem(spend_result(lambda day: 2))


def test_falling_spend_needs_six_whole_months():
    # 30 June is missing, so June is not a whole month.
    assert "this file has 5 whole months" in spend_result(two_then_one, end="2026-06-29").status


# ---- Check 5: weak days or hours ----

def weak_result(quantity, end="2026-06-30", start="2026-04-01"):
    """One receipt an hour from 9:00 to 12:59, quantity(day, hour) teas at 20 net."""
    sales = sell(start, end, lambda day: [(h, h, "T", quantity(day, h), 21.0) for h in range(9, 13)
                                          if quantity(day, h)])
    return run(5, sales, None)


def test_weak_weekday_is_found():
    # Tuesdays sell 4 x 5 teas instead of 4 x 10: 400 less each Tuesday.
    finding, = weak_result(lambda day, hour: 5 if day.day_of_week == 1 else 10).findings
    assert finding.key == "weak_day:1"
    assert finding.money.aed_per_month == pytest.approx(400 * 365 / 12 / 7)
    assert finding.sure == "high" and "13 of 13 weeks" in finding.sure_why


def test_weak_hours_are_joined_into_one_finding():
    # Tuesdays from 11:00 to 13:00 sell 5 instead of 10 each hour, a gap of 200. The whole day is 25% lower,
    # so other hours are made busier to keep the day itself normal.
    def quantity(day, hour):
        if day.day_of_week != 1:
            return 10
        return 4 if hour >= 11 else 14
    finding, = weak_result(quantity).findings
    assert finding.key == "weak_hours:1:11-12"
    assert "11:00 to 13:00" in finding.title
    assert finding.money.aed_per_month == pytest.approx(240 * 365 / 12 / 7)


def test_quieter_weekends_and_days_with_no_sales_are_not_reported():
    # Weekends sell half. The café is also closed on two Mondays, which must not count as zero.
    closed = (pd.Timestamp("2026-04-06"), pd.Timestamp("2026-05-04"))
    assert no_problem(weak_result(lambda day, hour: 0 if day in closed else 5 if day.day_of_week >= 5 else 10))


def test_a_few_bad_weeks_are_not_a_pattern():
    # Four very bad Tuesdays pull the average down 25%, but the other nine are normal.
    assert no_problem(weak_result(lambda day, hour: 2 if day.day_of_week == 1 and day.month == 4 else 10))


def test_weak_times_with_missing_data():
    assert weak_result(lambda day, hour: 10, start="2026-04-05", end="2026-04-20").status \
        == "Not checked: needs 1 whole month of sales, and this file has none"
    assert "at least two similar weekdays" in weak_result(
        lambda day, hour: 10 if day.day_of_week == 1 else 0, start="2026-03-31").status


# ---- The seven parts ----

def example(**changes):
    parts = dict(
        key="k", title="t", saw="s",
        evidence=Evidence(pd.DataFrame({"a": [1.0]}), Bars(("a",), (1.0,), ("a",), "x"), (("sales.csv", 1),), "June"),
        money=Money(1000.0, "f"), sure="high", sure_why="w", reasons=("r",), others=("o",),
        check_first=("c",), action="a")
    return Finding(**{**parts, **changes})


def test_a_finding_without_evidence_is_refused():
    example()  # complete, so it is allowed
    for missing in (None, "", "trust me", pd.DataFrame()):
        with pytest.raises(ValueError):
            example(evidence=missing)
    with pytest.raises(TypeError):
        Finding(key="k", title="t")
    chart = Bars(("a",), (1.0,), ("a",), "x")
    empty = pd.DataFrame({"a": [float("nan")]})
    full = pd.DataFrame({"a": [1.0]})
    for table, bars, sources in ((pd.DataFrame(), chart, (("sales.csv", 1),)), (empty, chart, (("sales.csv", 1),)),
                                 (full, None, (("sales.csv", 1),)), (full, chart, ()),
                                 (full, chart, (("sales.csv", 0),))):
        with pytest.raises(ValueError):
            Evidence(table, bars, sources, "June")


def test_evidence_cannot_be_removed_later():
    with pytest.raises(dataclasses.FrozenInstanceError):
        example().evidence = None


@pytest.mark.parametrize("part", ["title", "saw", "sure_why", "reasons", "others", "check_first", "action", "money"])
def test_every_part_is_required(part):
    with pytest.raises(ValueError):
        example(**{part: ""})


@pytest.mark.parametrize("amount", [float("nan"), 0, -5, float("inf")])
def test_money_must_be_a_real_amount(amount):
    with pytest.raises(ValueError):
        Money(amount, "f")


def test_ranking_lowers_less_certain_findings():
    results = [findings.CheckResult(1, findings=[
        example(key="sure", money=Money(1000.0, "f"), sure="high"),
        example(key="unsure", money=Money(1900.0, "f"), sure="low"),  # counts as 950
        example(key="middle", money=Money(1400.0, "f"), sure="medium")])]  # counts as 1,050
    assert [f.key for f in findings.ranked(results)] == ["middle", "sure", "unsure"]
