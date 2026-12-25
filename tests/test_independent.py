"""Step 9: AURELIA's figures against independent_check.py, which works them out without aurelia or pandas."""

import re
from pathlib import Path

import pytest

import independent_check
from aurelia import calculate, findings, sample


@pytest.fixture(scope="module")
def both():
    sales, costs = sample.load_sample()
    others = sample.load_others()
    lines = calculate.line_figures(sales.clean, costs.clean)
    running = calculate.RunningCosts(lines, others["expenses"], others["inventory"], others["staff_shifts"])
    results = findings.run_checks(lines, costs.clean, *(others[kind].clean for kind in (
        "expenses", "inventory", "staff_shifts", "customers")))
    return (lines, running, findings.ranked(results)), independent_check.everything()


def test_the_second_opinion_does_not_use_our_code():
    code = Path(independent_check.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s+(aurelia|pandas|numpy)", code, re.MULTILINE)


def test_main_figures_match(both):
    (lines, running, _), (second, _, _) = both
    total = calculate.total(lines)
    op = calculate.operating(lines, running, running.days[0], running.days[-1])
    ours = {"Net sales": total["net_sales"], "VAT": total["vat"],
            "Refunds (net sales taken back)": -lines.loc[lines["quantity"] < 0, "net_sales"].sum(),
            "Item cost": total["item_cost"], "Gross profit": total["gross_profit"], "Margin (%)": total["margin_pct"],
            "Expenses": op["expenses"], "Wages": op["wages"], "Wasted stock": op["waste"],
            "Operating profit": op["operating_profit"]}
    assert ours == pytest.approx(second, abs=0.005)


def test_the_money_in_every_finding_matches(both):
    (_, _, ranked), (_, second, _) = both
    ours = sorted(f.money.aed_per_month for f in ranked)
    assert ours == pytest.approx(sorted(second.values()), abs=0.005)
