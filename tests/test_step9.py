"""Changes made in step 9, after marking the results against the hidden answers (see docs/RESULTS.md)."""

import pandas as pd
import pytest

from aurelia import calculate, checks, findings, load, sample
from tests.test_checks import COSTS, SALES, messages, run_costs, run_sales
from tests.test_findings import costs_table, low_margin_result, no_problem, spend_result, two_then_one
from tests.test_step6 import expenses_file


# ---- Check 4: smaller receipts count when visits are steady OR rising (the owner's choice) ----

def test_smaller_receipts_are_reported_when_visits_rise():
    # 40 -> 20 per receipt while receipts go from 20 to 30 a day: 20 less x 30 receipts.
    finding, = spend_result(two_then_one, lambda day: 20 if day.month <= 3 else 30).findings
    assert finding.money.aed_per_month == pytest.approx(600 * 365 / 12)
    assert "the number of receipts rose (20 a day, then 30)" in finding.saw and "steady" not in finding.saw
    assert any("not always a loss" in other for other in finding.others)
    assert "Net sales went from AED 800 to AED 600 a day." in finding.saw  # so the owner can judge it


def test_steady_visits_are_still_called_steady():
    finding, = spend_result(two_then_one).findings
    assert "stayed steady (20 a day, then 20)" in finding.saw
    assert not any("not always a loss" in other for other in finding.others)


def test_clearly_falling_visits_are_still_another_story():
    result = spend_result(two_then_one, lambda day: 20 if day.month <= 3 else 15)
    assert no_problem(result) and any("fell by 10% or more" in note for note in result.notes)


# ---- Problems under AED 500 a month are named, not only counted ----

def test_a_small_problem_is_named_with_its_amount():
    status = low_margin_result(5.5).status
    assert status.startswith("Checked, nothing found above AED 500 a month. Smaller: Tea sells well ")
    assert status.endswith("(about AED 304).")


def test_only_the_three_biggest_small_problems_are_named():
    result = findings.CheckResult(5, smaller=[("A", 10.0), ("B", 40.0), ("C", 30.0), ("D", 20.0), ("E", 5.0)])
    assert result.status == ("Checked, nothing found above AED 500 a month. Smaller: B (about AED 40); "
                             "C (about AED 30); D (about AED 20); and 2 more.")
    assert findings.CheckResult(5).status == "Checked, nothing found"


# ---- Numbers written with a thousands comma ----

def test_a_thousands_comma_is_read_and_said():
    result = run_sales(SALES + 'R4,2026-03-04 10:00,P01,1,"2,400.00",\n')
    assert result.clean["unit_price_aed"].tolist() == [21, 21, 10.5, 2400] and result.rejected.empty
    assert "1 number written with a comma, such as 2,400.00, is read as 2400.00" in messages(result, "Note")


@pytest.mark.parametrize("odd", ["2,4", "2,40", "24,00.00", "2.400,00", "1,2345", ",400"])
def test_a_comma_that_is_not_a_thousands_comma_is_never_guessed(odd):
    result = run_sales(SALES + f'R4,2026-03-04 10:00,P01,1,"{odd}",\n')
    assert len(result.rejected) == 1 and "price is not a number" in messages(result, "Warning")


def test_commas_are_not_read_as_thousands_when_the_column_also_uses_them_for_decimals():
    result = run_sales(SALES + 'R4,2026-03-04 10:00,P01,1,"2,400",\nR5,2026-03-04 11:00,P01,1,"10,50",\n')
    assert len(result.rejected) == 2


# ---- Product codes in small letters ----

def test_product_codes_in_small_letters_are_the_same_product():
    sales, costs = run_sales(SALES.replace("R2,2026-03-02 09:00,P01", "R2,2026-03-02 09:00,p01")), run_costs(COSTS)
    assert set(sales.clean["product_id"]) == {"P01", "P02"}
    assert "product codes in small letters, such as p01, are read as P01 (1 row)" in messages(sales, "Note")
    assert checks.check_together(sales.clean, costs.clean) == ([], 100.0)
    assert messages(run_sales(SALES), "Note").count("small letters") == 0


# ---- Stock bought for sale is already in item cost ----

def test_stock_purchases_are_not_counted_twice():
    result = expenses_file(["2026-03-01,Rent,300,month", "2026-03-03,Flower purchases,900,day",
                            "2026-03-04,Equipment purchase,50,day"])
    assert set(result.clean["category"]) == {"Rent", "Equipment purchase"}
    warning = messages(result, "Warning")
    assert "'Flower purchases'" in warning and "item_costs.csv" in warning and "rename" in warning


# ---- Days without sales ----

def test_unusual_closed_days_are_not_buried_under_a_weekly_closing_day():
    days = [d for d in pd.date_range("2026-01-01", "2026-04-30") if d.day_of_week != 4 and str(d.date()) != "2026-02-10"]
    text = "receipt_id,sold_at,product_id,quantity,unit_price_aed\n" + "".join(
        f"R{n},{d.date()} 08:00,P01,1,21\n" for n, d in enumerate(days))
    warning = messages(run_sales(text), "Warning")
    assert "1 day with no sales: 2026-02-10." in warning
    assert "no sales on any Friday (17 days), so it looks like a weekly closing day" in warning


# ---- Fake data is always labelled as fake ----

def test_both_fake_businesses_are_recognised_and_real_files_are_not():
    cafe = sample.load_sample()[0].clean
    raw = load.read_csv((sample.SECOND / "FAKE_till_export.csv").read_bytes())
    columns = {"receipt_id": "Bill No", "sold_at": "Date & Time", "product_id": "SKU", "quantity": "Qty",
               "unit_price_aed": "Price (incl VAT)", "customer_id": "Member Card"}
    shop = checks.check_sales(raw, columns, day_first=True).clean
    assert sample.fake_label(cafe) == sample.FAKE_LABEL and "Creekside Coffee" in sample.FAKE_LABEL
    assert "FAKE DATA" in sample.fake_label(shop) and "Marigold Lane" in sample.fake_label(shop)
    assert sample.fake_label(run_sales(SALES).clean) is None
