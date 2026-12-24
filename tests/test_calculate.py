"""Tests for the financial figures. Expected values are worked out by hand in the comments."""

from pathlib import Path

import pandas as pd
import pytest

from aurelia import calculate, checks, load, settings

ROOT = Path(__file__).resolve().parent.parent

# Prices include 5% VAT, so net = price / 1.05: 21.00 -> 20.00, 10.50 -> 10.00, 31.50 -> 30.00
#
# Row  What it tests              Net sales   VAT    Item cost    Gross profit
# R1   last day of the old cost    2x20= 40   2.00   2x6 = 12     28
# R2   first day of the new cost   1x20= 20   1.00   1x7 =  7     13
# R3   another product             4x10= 40   2.00   4x2 =  8     32
# R4   cost only starts in April   1x30= 30   1.50   none         none
# R5   refund: its cost still counts -1x20=-20 -1.00  0          -20
#      TOTAL                           110   5.50        27       53
SALES = """receipt_id,sold_at,product_id,quantity,unit_price_aed
R1,2026-03-09 23:30,P01,2,21.00
R2,2026-03-10 00:00,P01,1,21.00
R3,2026-03-10 09:00,P02,4,10.50
R4,2026-03-31 10:00,P03,1,31.50
R5,2026-04-02 11:00,P01,-1,21.00
"""

COSTS = """product_id,product_name,category,unit_cost_aed,effective_from
P01,Latte,Coffee,7.00,2026-03-10
P01,Latte,Coffee,6.00,2026-01-01
P02,Karak,Tea,2.00,2026-01-01
P03,Cake,Food,5.00,2026-04-01
"""


def clean(text, kind):
    raw = load.read_csv(text.encode())
    check = {"sales": checks.check_sales, "item_costs": checks.check_item_costs}[kind]
    return check(raw, load.guess_mapping(raw.columns, kind)).clean


def lines_for(sales=SALES, costs=COSTS, **options):
    return calculate.line_figures(clean(sales, "sales"), clean(costs, "item_costs"), **options)


def assert_figures(row, **expected):
    for name, value in expected.items():
        assert row[name] == pytest.approx(value, nan_ok=True), name


NONE = float("nan")  # "cannot be calculated", which is not the same as zero


# Each sale

def test_each_sale_uses_the_cost_in_force_on_its_date():
    lines = lines_for()
    assert list(lines["receipt_id"]) == ["R1", "R2", "R3", "R4", "R5"]
    assert list(lines["net_sales"]) == pytest.approx([40, 20, 40, 30, -20])
    assert list(lines["vat"]) == pytest.approx([2, 1, 2, 1.5, -1])
    assert list(lines["item_cost"]) == pytest.approx([12, 7, 8, NONE, 0], nan_ok=True)
    assert list(lines["gross_profit"]) == pytest.approx([28, 13, 32, NONE, -20], nan_ok=True)


def test_refund_of_a_product_with_no_cost_stays_out_of_profit():
    lines = lines_for(SALES.splitlines()[0] + "\nR1,2026-03-01 08:00,P03,-1,31.50\n")
    assert_figures(lines.iloc[0], net_sales=-30, item_cost=NONE, gross_profit=NONE)


# Totals

def test_total():
    # Margin uses only sales with a cost: 110 - 30 = 80, and 53 / 80 = 66.25%.
    # Coverage ignores the minus sign on refunds: (40 + 20 + 40 + 20) / 150 = 80%.
    assert_figures(calculate.total(lines_for()), net_sales=110, vat=5.5, costed_net_sales=80,
                   item_cost=27, gross_profit=53, margin_pct=66.25, profit_covers_pct=80)


def test_by_product():
    table = calculate.by_product(lines_for())
    assert list(table.index) == ["P01", "P02", "P03"]
    # Latte: net 40 + 20 - 20 = 40, cost 12 + 7 + 0 = 19, profit 21, margin 21 / 40 = 52.5%
    assert_figures(table.loc["P01"], net_sales=40, item_cost=19, gross_profit=21, margin_pct=52.5,
                   profit_covers_pct=100)
    assert_figures(table.loc["P02"], net_sales=40, item_cost=8, gross_profit=32, margin_pct=80)


def test_product_with_no_cost_has_no_profit_figure_instead_of_zero_cost():
    cake = calculate.by_product(lines_for()).loc["P03"]
    assert_figures(cake, net_sales=30, vat=1.5, item_cost=NONE, gross_profit=NONE,
                   margin_pct=NONE, profit_covers_pct=0)


def test_by_day():
    table = calculate.by_day(lines_for())
    assert [str(d.date()) for d in table.index] == ["2026-03-09", "2026-03-10", "2026-03-31",
                                                    "2026-04-02"]
    # 10 March: net 20 + 40 = 60, cost 7 + 8 = 15, profit 45, margin 45 / 60 = 75%
    assert_figures(table.loc["2026-03-10"], net_sales=60, item_cost=15, gross_profit=45,
                   margin_pct=75)


def test_by_month():
    table = calculate.by_month(lines_for())
    assert [str(d.date()) for d in table.index] == ["2026-03-01", "2026-04-01"]
    # March: net 40 + 20 + 40 + 30 = 130, with a cost 100, cost 12 + 7 + 8 = 27, profit 73
    assert_figures(table.loc["2026-03-01"], net_sales=130, vat=6.5, costed_net_sales=100,
                   item_cost=27, gross_profit=73, margin_pct=73, profit_covers_pct=100 / 1.3)


# Margin when net sales are zero or less

def test_no_margin_when_refunds_outweigh_sales():
    april = calculate.by_month(lines_for()).loc["2026-04-01"]
    assert_figures(april, net_sales=-20, item_cost=0, gross_profit=-20, margin_pct=NONE)


def test_free_item_has_a_cost_but_no_margin():
    # A free latte: net 0, cost 6, so profit is -6. Dividing by zero sales has no answer.
    lines = lines_for(SALES.splitlines()[0] + "\nR1,2026-03-01 08:00,P01,1,0.00\n")
    assert_figures(calculate.total(lines), net_sales=0, vat=0, item_cost=6, gross_profit=-6,
                   margin_pct=NONE, profit_covers_pct=NONE)


def test_tiny_leftover_from_rounding_is_not_treated_as_sales():
    # 0.10 + 0.20 - 0.30 is zero, but computers store it as 0.00000000000000003
    rows = ["R1,2026-03-01 08:00,P01,1,0.10", "R2,2026-03-01 08:00,P01,1,0.20",
            "R3,2026-03-01 08:00,P01,-1,0.30"]
    lines = lines_for("\n".join([SALES.splitlines()[0], *rows]) + "\n")
    assert_figures(calculate.total(lines), margin_pct=NONE)


def test_no_rows_at_all():
    empty = lines_for().iloc[0:0]
    assert_figures(calculate.total(empty), net_sales=0, vat=0, gross_profit=NONE, margin_pct=NONE)
    for table in (calculate.by_product(empty), calculate.by_day(empty), calculate.by_month(empty)):
        assert table.empty


# VAT rate

def test_vat_rate_can_be_changed():
    # Not registered for VAT: the whole 21.00 is net sales, so R1 is 42.00 - 12.00 = 30.00
    first = lines_for(vat_percent=0).iloc[0]
    assert_figures(first, net_sales=42, vat=0, gross_profit=30)


@pytest.mark.parametrize("wrong", [-5, 100, float("nan"), "5", None, True])
def test_impossible_vat_rate_is_refused(wrong):
    with pytest.raises(ValueError, match="VAT"):
        lines_for(vat_percent=wrong)


def test_vat_setting_is_5_unless_the_private_file_says_otherwise(tmp_path):
    path = tmp_path / "local_settings.toml"
    assert settings.vat_percent(path) == 5
    path.write_text("allow_uploads = true")
    assert settings.vat_percent(path) == 5
    path.write_text("vat_percent = 0")
    assert settings.vat_percent(path) == 0


# The sample data

@pytest.fixture(scope="module")
def sample():
    texts = {k: (ROOT / "sample_data" / f"{k}.csv").read_text(encoding="utf-8")
             for k in ("sales", "item_costs")}
    return clean(texts["sales"], "sales"), clean(texts["item_costs"], "item_costs")


@pytest.mark.parametrize("split", [calculate.by_product, calculate.by_day, calculate.by_month])
def test_sample_parts_add_up_to_the_total(sample, split):
    lines = calculate.line_figures(*sample)
    assert len(lines) == len(sample[0])
    whole, parts = calculate.total(lines), split(lines)
    for name in ("net_sales", "vat", "costed_net_sales", "item_cost", "gross_profit"):
        assert parts[name].sum() == pytest.approx(whole[name], abs=0.001), name


def test_sample_total_agrees_with_a_second_method(sample):
    # The slow, simple way: go through the sales one at a time.
    sales, costs = sample
    history = {}
    for row in costs.sort_values("effective_from").itertuples():
        history.setdefault(row.product_id, []).append((row.effective_from, row.unit_cost_aed))
    net = cost = 0.0
    for row in sales.itertuples():
        in_force = [c for start, c in history[row.product_id] if start <= row.sold_at]
        net += row.quantity * row.unit_price_aed / 1.05
        if row.quantity > 0:  # a refund does not give the cost back
            cost += row.quantity * in_force[-1]
    assert_figures(calculate.total(calculate.line_figures(sales, costs)),
                   net_sales=net, item_cost=cost, gross_profit=net - cost, profit_covers_pct=100)
