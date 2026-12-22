"""Tests for reading files and the missing-data checks."""

from datetime import date
from pathlib import Path

import pytest

from aurelia import checks, load

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 23)

SALES = """receipt_id,sold_at,product_id,quantity,unit_price_aed,customer_id
R1,2026-03-01 08:00,P01,1,21.00,C0001
R2,2026-03-02 09:00,P01,2,21.00,
R3,2026-03-03 10:00,P02,1,10.50,
"""

COSTS = """product_id,product_name,category,unit_cost_aed,effective_from
P01,Latte,Coffee,6.00,2026-01-01
P02,Karak,Tea,2.00,2026-01-01
"""


def run_sales(text, day_first=None):
    raw = load.read_csv(text.encode())
    mapping = load.guess_mapping(raw.columns, "sales")
    return checks.check_sales(raw, mapping, day_first=day_first, today=TODAY)


def run_costs(text):
    raw = load.read_csv(text.encode())
    return checks.check_item_costs(raw, load.guess_mapping(raw.columns, "item_costs"), today=TODAY)


def messages(result, level):
    return " | ".join(i.message for i in result.issues if i.level == level)


def with_line(text, line):
    return text + line + "\n"


# The real sample files

def test_sample_files_load_with_no_stops_or_warnings_but_closed_days():
    sales = run_sales((ROOT / "sample_data" / "sales.csv").read_text(encoding="utf-8"))
    costs = run_costs((ROOT / "sample_data" / "item_costs.csv").read_text(encoding="utf-8"))
    assert sales.can_continue and costs.can_continue
    assert len(sales.rejected) == 0 and len(costs.rejected) == 0
    assert messages(costs, "Warning") == ""
    warnings = [i.message for i in sales.issues if i.level == "Warning"]
    assert len(warnings) == 1 and "no sales" in warnings[0]
    issues, covered = checks.check_together(sales.clean, costs.clean)
    assert covered == 100.0 and issues == []


# Deliberately broken copies

@pytest.fixture
def broken_sales():
    lines = (ROOT / "sample_data" / "sales.csv").read_text(encoding="utf-8").splitlines()[:201]
    rows = [line.split(",") for line in lines]
    rows[1][1] = "not a date"
    rows[2][3] = "two"
    rows[3][4] = ""
    rows[4][2] = "P99"
    rows.append(rows[5])
    return "\n".join(",".join(r) for r in rows)


def test_broken_copy_is_flagged(broken_sales):
    result = run_sales(broken_sales)
    assert result.can_continue
    assert list(result.rejected["line"]) == [2, 3, 4, 202]
    warnings = messages(result, "Warning")
    for word in ("date", "number", "blank", "repeated"):
        assert word in warnings
    issues, covered = checks.check_together(result.clean, run_costs(COSTS.replace("P01", "P03")).clean)
    assert covered < 100 and "P99" in " ".join(i.message for i in issues)


def test_missing_column_stops():
    result = run_sales(SALES.replace("unit_price_aed", "something_else"))
    assert not result.can_continue and "unit_price_aed" in messages(result, "Stop")


@pytest.mark.parametrize("data", [b"", b"   \n", b"a,b\n1,2,3,4\n", b"a,b\n1,2\n1,2,3\n", b"\x00\x01\x02"])
def test_unreadable_file(data):
    with pytest.raises(load.LoadError):
        load.read_csv(data)


def test_header_only_stops():
    assert not run_sales(SALES.splitlines()[0]).can_continue


def test_every_row_bad_stops():
    assert not run_sales(SALES.replace("2026-", "xx-")).can_continue


def test_columns_are_matched_ignoring_case_and_spaces():
    mapping = load.guess_mapping(["Receipt ID", "Sold At", "productid", "QUANTITY", "Unit Price AED"], "sales")
    assert mapping["receipt_id"] == "Receipt ID" and mapping["unit_price_aed"] == "Unit Price AED"
    assert mapping["customer_id"] is None


def test_same_column_matched_twice_stops():
    raw = load.read_csv(SALES.encode())
    mapping = load.guess_mapping(raw.columns, "sales") | {"quantity": "unit_price_aed"}
    assert not checks.check_sales(raw, mapping, today=TODAY).can_continue


def test_two_way_date_is_asked_not_guessed():
    text = SALES.replace("2026-03-01", "03/04/2026").replace("2026-03-02", "05/04/2026").replace("2026-03-03", "06/04/2026")
    asked = run_sales(text)
    assert not asked.can_continue and asked.needs_date_order
    day_first = run_sales(text, day_first=True)
    assert day_first.clean["sold_at"].iloc[0].month == 4
    month_first = run_sales(text, day_first=False)
    assert month_first.clean["sold_at"].iloc[0].month == 3


def test_clear_date_order_is_not_asked():
    result = run_sales(SALES.replace("2026-03-01", "25/03/2026").replace("2026-03-02", "26/03/2026").replace("2026-03-03", "27/03/2026"))
    assert result.can_continue and not result.needs_date_order


@pytest.mark.parametrize("line", [
    "R4,2026-03-03 11:00,P01,0,21.00,",
    "R4,2026-03-03 11:00,P01,1.5,21.00,",
    "R4,2026-03-03 11:00,P01,1,-21.00,",
    "R4,2026-03-03 11:00,P01,1,AED 21,",
    "R4,2026-02-30 11:00,P01,1,21.00,",
    "R4,2062-03-03 11:00,P01,1,21.00,",
    "R4,2026-03-03 11:00,,1,21.00,",
])
def test_bad_row_is_set_aside(line):
    result = run_sales(with_line(SALES, line))
    assert list(result.rejected["line"]) == [5] and len(result.clean) == 3


def test_refund_and_blank_customer_are_notes():
    result = run_sales(with_line(SALES, "R4,2026-03-03 11:00,P01,-1,21.00,"))
    assert len(result.clean) == 4
    notes = messages(result, "Note")
    assert "refund" in notes and "customer" in notes


def test_days_without_sales_are_listed():
    result = run_sales(with_line(SALES, "R4,2026-03-06 11:00,P01,1,21.00,"))
    assert "2026-03-04" in messages(result, "Warning") and "2026-03-05" in messages(result, "Warning")


@pytest.mark.parametrize("cost", ["", "0", "-1", "free"])
def test_missing_cost_is_never_zero(cost):
    costs = run_costs(COSTS.replace("P02,Karak,Tea,2.00", f"P02,Karak,Tea,{cost}"))
    assert list(costs.clean["product_id"]) == ["P01"]
    issues, covered = checks.check_together(run_sales(SALES).clean, costs.clean)
    assert covered == pytest.approx(100 * 63 / 73.5, abs=0.1)


def test_two_different_costs_for_one_date_are_both_set_aside():
    costs = run_costs(with_line(COSTS, "P01,Latte,Coffee,9.00,2026-01-01"))
    assert list(costs.clean["product_id"]) == ["P02"]
    assert "different costs" in messages(costs, "Warning")


def test_sale_before_first_cost_date_is_not_covered():
    costs = run_costs(COSTS.replace("P01,Latte,Coffee,6.00,2026-01-01", "P01,Latte,Coffee,6.00,2026-03-02"))
    issues, covered = checks.check_together(run_sales(SALES).clean, costs.clean)
    assert covered < 100 and "P01" in issues[0].message
