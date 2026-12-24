"""Step 6: the four new files, operating profit and checks 6 to 9, on tiny examples worked out by hand.

Prices include 5% VAT: 105.00 -> 100.00 net, 21.00 -> 20.00 net.
"""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from aurelia import calculate, checks, findings, load, sample, settings
from tests.test_findings import costs_table, sell
from tests.test_safety import ROOT

MONTH = 365 / 12  # days in an average month
WEEKLY = MONTH / 7  # how often one weekday comes in a month


def checked(kind, header, rows):
    text = "\n".join([header, *rows]).encode("utf-8")
    raw = load.read_csv(text)
    return checks.CHECKS[kind](raw, load.guess_mapping(raw.columns, kind))


def expenses_file(rows):
    return checked("expenses", "expense_date,category,amount_aed,covers", rows)


def inventory_file(rows):
    return checked("inventory", "count_date,stock_item,opening_qty,received_qty,used_qty,wasted_qty,"
                                "closing_qty,unit_cost_aed", rows)


def shifts_file(rows):
    return checked("staff_shifts", "shift_date,staff_id,role,start_time,end_time,hourly_cost_aed", rows)


def customers_file(rows):
    return checked("customers", "customer_id,joined_on", rows)


def reasons(result):
    return list(result.rejected["reason"])


# ---- The four files ----

def test_expenses_set_aside_wages_ingredients_and_bad_rows():
    result = expenses_file(["2026-04-01,Rent,3000,month", "2026-04-01,Cleaning,10,Day",
                            "2026-04-01,Cleaning,10,Day", "2026-04-01,Staff wages,500,day",
                            "2026-04-01,Ingredients,80,day", "2026-04-01,Repairs,abc,day",
                            "2026-04-01,Repairs,5,week", "2026-04-02,Urgent supply top-up,50,day"])
    assert result.clean["amount_aed"].sum() == 3060
    assert reasons(result) == ["repeated row", "wages or ingredients", "wages or ingredients",
                               "amount is not a number", "covers must be day or month"]
    warnings = " ".join(i.message for i in result.issues if i.level == "Warning")
    assert "counted in staff_shifts.csv and item_costs.csv" in warnings
    assert any("'Urgent supply top-up' is counted" in i.message for i in result.issues)
    # Only the two unreadable rows leave money out of the totals.
    assert len(result.lost) == 2


def test_stock_that_does_not_add_up_is_flagged_and_kept():
    result = inventory_file(["2026-04-01,Milk,10,5,8,2,5,4",  # 10 + 5 - 8 - 2 = 5
                             "2026-04-02,Milk,5,5,6,0,3,4",  # should be 4
                             "2026-04-03,Milk,3,0,1,-1,3,4"])
    assert list(calculate.stock_difference(result.clean)) == [0, 1]
    assert any("1 row where opening + received - used - wasted" in i.message for i in result.issues)
    assert reasons(result) == ["negative number"]


def test_shift_hours_including_past_midnight_and_impossible_times():
    result = shifts_file(["2026-04-01,S1,Barista,07:00,15:00,25", "2026-04-01,S2,Barista,22:00,02:00,30",
                          "2026-04-01,S3,Server,25:00,26:00,20", "2026-04-01,S4,Server,09:00,09:00,20",
                          "2026-04-01,S5,Server,07:00,06:00,20", "2026-04-01,S1,Barista,14:00,18:00,25",
                          "2026-04-01,S6,Server,09:00,17:75,20"])
    assert list(result.clean["hours"]) == [8, 4]
    assert result.clean["ended_at"].iloc[1] == pd.Timestamp("2026-04-02 02:00")
    assert reasons(result) == ["impossible time", "starts and ends at the same time", "longer than 16 hours",
                               "overlaps another shift", "impossible time"]
    assert any("1 shift ending after midnight" in i.message for i in result.issues)
    by_hour = calculate.staff_by_hour(result.clean)
    assert by_hour.loc[(pd.Timestamp("2026-04-02"), 1), "wages"] == 30


def test_customers_with_repeated_and_unlisted_ids():
    result = customers_file(["C1,2026-01-01", "C1,2026-02-01", "C2,soon"])
    assert list(result.clean["customer_id"]) == ["C1"]
    assert reasons(result) == ["repeated member", "unreadable date"]
    sales = pd.DataFrame({"customer_id": ["C1", "C9", ""]})
    issue, = checks.check_members(sales, result.clean)
    assert "1 customer id not listed" in issue.message


# ---- Operating profit ----

def three_days():
    """One AED 100 (net) sale a day costing 40: gross profit 60 a day."""
    sales = sell("2026-04-01", "2026-04-03", lambda day: [(1, 9, "T", 1, 105)])
    lines = calculate.line_figures(sales, costs_table([("T", 40, "2026-01-01")]))
    days = ["2026-04-01", "2026-04-02", "2026-04-03"]
    expenses = expenses_file(["2026-04-01,Rent,3000,month", *[f"{d},Cleaning,10,day" for d in days]])
    inventory = inventory_file([f"{d},Milk,10,0,8,2,0,1.5" for d in days])
    shifts = shifts_file([f"{d},S1,Barista,09:00,11:00,5" for d in days])
    return lines, expenses, inventory, shifts


def operating(lines, *files):
    costs = calculate.RunningCosts(lines, *files)
    return costs, calculate.operating(lines, costs, costs.days[0], costs.days[-1])


def test_operating_profit_by_hand():
    lines, expenses, inventory, shifts = three_days()
    costs, figures = operating(lines, expenses, inventory, shifts)
    # Rent 3000 / 30 days = 100 a day. Expenses 3 x (100 + 10), wages 3 x 10, waste 3 x 3.
    assert (figures["expenses"], figures["wages"], figures["waste"]) == (330, 30, 9)
    assert figures["operating_profit"] == pytest.approx(180 - 330 - 30 - 9)
    assert costs.missing(costs.days[0], costs.days[-1]) == []


@pytest.mark.parametrize("position, name", [(0, "expenses.csv"), (1, "inventory.csv"), (2, "staff_shifts.csv")])
def test_a_missing_file_leaves_operating_profit_empty_not_zero(position, name):
    lines, *files = three_days()
    files[position] = None
    costs, figures = operating(lines, *files)
    assert pd.isna(figures["operating_profit"])
    assert figures["gross_profit"] == pytest.approx(180)
    (reason, days), = costs.missing(costs.days[0], costs.days[-1])
    assert reason == f"{name} is missing" and len(days) == 3


def test_gaps_in_the_files_are_named():
    lines, expenses, inventory, shifts = three_days()
    two_shifts = shifts_file(["2026-04-01,S1,Barista,09:00,11:00,5", "2026-04-02,S1,Barista,09:00,11:00,5"])
    costs, figures = operating(lines, expenses, inventory, two_shifts)
    assert pd.isna(figures["operating_profit"]) and figures["expenses"] == 330
    (reason, days), = costs.missing(costs.days[0], costs.days[-1])
    assert "no shifts" in reason and list(days) == [pd.Timestamp("2026-04-03")]
    # The first two days alone are complete.
    assert calculate.operating(lines[lines["sold_at"].dt.day < 3], costs, "2026-04-01", "2026-04-02")[
        "operating_profit"] == pytest.approx(120 - 220 - 20 - 6)

    bad = shifts_file(["2026-04-01,S1,Barista,09:00,11:00,5", "2026-04-02,S1,Barista,09:00,11:00,5",
                       "2026-04-03,S1,Barista,09:00,11:00,5", "2026-04-02,S2,Server,25:00,26:00,5"])
    costs, figures = operating(lines, expenses, inventory, bad)
    assert pd.isna(figures["wages"])
    assert "a bad row was set aside" in costs.missing("2026-04-01", "2026-04-03")[0][0]


def test_a_month_without_its_rent_is_a_gap():
    sales = sell("2026-04-01", "2026-05-31", lambda day: [(1, 9, "T", 1, 105)])
    lines = calculate.line_figures(sales, costs_table([("T", 40, "2026-01-01")]))
    expenses = expenses_file(["2026-04-01,Rent,3000,month", "2026-05-01,Internet,310,month"])
    costs = calculate.RunningCosts(lines, expenses)
    assert costs.table.loc["2026-04-10", "expenses"] != costs.table.loc["2026-04-10", "expenses"]  # empty
    found = dict(costs.missing("2026-04-01", "2026-05-31"))
    assert "expenses.csv: no Rent bill" in found and "expenses.csv: no Internet bill" in found


def test_a_week_without_stock_counts_is_fine_and_longer_is_a_gap():
    sales = sell("2026-04-01", "2026-04-30", lambda day: [(1, 9, "T", 1, 105)])
    lines = calculate.line_figures(sales, costs_table([("T", 40, "2026-01-01")]))
    for counted, gap in (([1, 9, 17, 25, 30], False), ([1, 10, 17, 25, 30], True)):
        inventory = inventory_file([f"2026-04-{d:02d},Milk,10,0,8,2,0,1" for d in counted])
        costs = calculate.RunningCosts(lines, inventory=inventory)
        assert any("stock count" in r for r, _ in costs.missing("2026-04-01", "2026-04-30")) is gap


def test_sales_without_a_cost_leave_operating_profit_empty():
    lines, expenses, inventory, shifts = three_days()
    lines = calculate.line_figures(lines[["receipt_id", "sold_at", "product_id", "quantity", "unit_price_aed"]],
                                   None)
    _, figures = operating(lines, expenses, inventory, shifts)
    assert pd.isna(figures["operating_profit"]) and pd.isna(figures["gross_profit"])


# ---- Checks 6 to 9 ----

def run(number, sales, costs=None, **files):
    lines = calculate.line_figures(sales, costs)
    tables = {name: result.clean for name, result in files.items()}
    return findings.run_checks(lines, costs, **tables)[number - 1]


def quiet_sales(end="2026-06-30", start="2026-04-01"):
    return sell(start, end, lambda day: [(1, 9, "T", 1, 105)])


def daily_expenses(monday):
    days = pd.date_range("2026-04-01", "2026-06-30")
    return expenses_file([f"{d:%Y-%m-%d},Cleaning,{monday if d.day_of_week == 0 else 1000},day" for d in days])


def test_dear_day_is_found_at_the_limit_and_not_below():
    finding, = run(6, quiet_sales(), expenses=daily_expenses(1250)).findings  # exactly 25% more
    assert finding.key == "dear_day:0" and finding.sure == "high"
    assert finding.money.aed_per_month == pytest.approx(250 * WEEKLY)
    assert "Cleaning" in finding.saw
    assert not run(6, quiet_sales(), expenses=daily_expenses(1240)).findings


def test_dear_day_without_the_file():
    assert run(6, quiet_sales()).status == "Not checked: needs expenses.csv"


def rota(extra_end):
    """2 people 09:00 to 13:00 daily, plus 3 more on Tuesdays from 11:00."""
    rows = []
    for day in pd.date_range("2026-04-01", "2026-06-30"):
        rows += [f"{day:%Y-%m-%d},S{n},Any,09:00,13:00,30" for n in (1, 2)]
        if day.day_of_week == 1:
            rows += [f"{day:%Y-%m-%d},S{n},Any,11:00,{extra_end},30" for n in (3, 4, 5)]
    return shifts_file(rows)


def hourly_sales():
    """Net sales of 100 in each hour from 09:00 to 13:00, every day."""
    return sell("2026-04-01", "2026-06-30", lambda day: [(h, h, "T", 5, 21.0) for h in range(9, 13)])


def test_too_many_staff_is_found():
    # 36,400 sales / 806 staff hours = 45 an hour, so 100 of sales needs 3 people. Tuesdays have 5.
    finding, = run(7, hourly_sales(), shifts=rota("13:00")).findings
    assert list(finding.evidence.table.index) == ["Tuesday 11:00 to 13:00"]
    assert finding.money.aed_per_month == pytest.approx(2 * 2 * 30 * WEEKLY)  # 2 hours x 2 extra x 30
    assert finding.sure == "high"
    text = " ".join([finding.title, finding.saw, finding.action, finding.money.formula, *finding.reasons,
                     *finding.others, *finding.check_first])
    assert not any(f"S{n}" in text for n in range(1, 6))  # no staff member is singled out


def test_one_busy_hour_of_staff_is_not_reported():
    result = run(7, hourly_sales(), shifts=rota("12:00"))  # needs 2 hours in a row
    assert not result.findings and result.status == "Checked, nothing found"


def test_staff_check_without_the_file():
    assert run(7, hourly_sales()).status == "Not checked: needs staff_shifts.csv"


def daily_stock(used, wasted, closing):
    days = pd.date_range("2026-04-01", "2026-06-30")
    return inventory_file([f"{d:%Y-%m-%d},Milk,100,0,{used},{wasted},{closing},10" for d in days])


def test_high_waste_is_found_and_the_limit_itself_is_fine():
    finding, = run(8, quiet_sales(), inventory=daily_stock(90, 10, 0)).findings  # 10% thrown away
    assert finding.key == "waste:Milk" and finding.sure == "high"
    assert finding.money.aed_per_month == pytest.approx((10 - 8) * 10 * MONTH)
    assert not run(8, quiet_sales(), inventory=daily_stock(92, 8, 0)).findings


def test_stock_that_does_not_add_up_is_found():
    finding, = run(8, quiet_sales(), inventory=daily_stock(90, 5, 3)).findings  # 2 missing a day
    assert finding.key == "missing_stock:Milk" and finding.sure == "high"
    assert finding.money.aed_per_month == pytest.approx(2 * 10 * MONTH)


def test_stock_check_without_the_file():
    assert run(8, quiet_sales()).status == "Not checked: needs inventory.csv"


def loyalty_sales(members_later, end="2026-06-30"):
    """40 members visit 4 times a month until March, then only the first members_later of them."""
    def make(day):
        rows = [(0, 9, "T", 1, 105)]
        if day.day in (1, 8, 15, 22):
            rows += [(n, 10, "T", 1, 105) for n in range(1, (40 if day.month <= 3 else members_later) + 1)]
        return rows
    sales = sell("2026-01-01", end, make)
    sales["customer_id"] = [("" if r.endswith("-0") else "C" + r.split("-")[1]) for r in sales["receipt_id"]]
    return sales


MEMBERS = customers_file([f"C{n},2025-12-01" for n in range(1, 41)])
TEA = costs_table([("T", 40, "2025-01-01")])


def test_regulars_coming_back_less_is_found():
    finding, = run(9, loyalty_sales(30), TEA, customers=MEMBERS).findings
    before = sum(160 / days * MONTH for days in (31, 28, 31)) / 3
    now = sum(120 / days * MONTH for days in (30, 31, 30)) / 3
    assert finding.money.aed_per_month == pytest.approx((before - now) * 100 * 0.6)
    assert finding.sure == "medium"  # last year is not in the data
    assert "regulars" in finding.saw


def test_regulars_who_keep_coming_are_not_reported():
    assert not run(9, loyalty_sales(40), TEA, customers=MEMBERS).findings
    assert not run(9, loyalty_sales(38), TEA, customers=MEMBERS).findings  # about 7% fewer


def test_regulars_check_with_missing_data():
    assert run(9, loyalty_sales(30), TEA).status == "Not checked: needs customers.csv"
    no_ids = loyalty_sales(30).drop(columns="customer_id")
    assert "needs a customer_id column" in run(9, no_ids, TEA, customers=MEMBERS).status
    assert "needs 6 whole months" in run(9, loyalty_sales(30, "2026-05-31"), TEA, customers=MEMBERS).status


# ---- The fake café ----

@pytest.fixture(scope="module")
def cafe():
    sales, costs = sample.load_sample()
    lines = calculate.line_figures(sales.clean, costs.clean)
    others = sample.load_others()
    running = calculate.RunningCosts(lines, others["expenses"], others["inventory"], others["staff_shifts"])
    return lines, running, others


def test_sample_costs_add_up_to_the_files(cafe):
    lines, running, others = cafe
    total = calculate.operating(lines, running, running.days[0], running.days[-1])
    expenses, stock, shifts = (others[k].clean for k in ("expenses", "inventory", "staff_shifts"))
    assert total["expenses"] == pytest.approx(expenses["amount_aed"].sum())
    assert total["wages"] == pytest.approx((shifts["hours"] * shifts["hourly_cost_aed"]).sum())
    assert total["waste"] == pytest.approx((stock["wasted_qty"] * stock["unit_cost_aed"]).sum())
    assert total["operating_profit"] == pytest.approx(
        calculate.total(lines)["gross_profit"] - total["expenses"] - total["wages"] - total["waste"])
    months = calculate.operating_by_month(lines, running, running.days[0], running.days[-1])
    for column in ("gross_profit", "expenses", "wages", "waste", "operating_profit"):
        assert months[column].sum() == pytest.approx(total[column])


def open_screen(monkeypatch, name, laptop=False, state=None):
    monkeypatch.setattr(settings, "uploads_allowed", lambda *args: laptop)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    for key, value in (state or {}).items():
        app.session_state[key] = value
    app.run()
    if name != "your_data":
        app.switch_page(f"screens/{name}.py").run()
    assert not app.exception
    return app


def test_your_data_lists_all_six_files(monkeypatch):
    app = open_screen(monkeypatch, "your_data")
    table = app.table[0].value
    assert list(table.index) == list(checks.FILE_NAMES.values())
    assert list(table["Rows ready"])[2:] == ["747", "1,992", "620", "2,710"]
    assert any("can be calculated" in s.value for s in app.success)


def test_overview_shows_operating_profit_only_for_all_products(monkeypatch, cafe):
    lines, running, _ = cafe
    total = calculate.operating(lines, running, running.days[0], running.days[-1])
    app = open_screen(monkeypatch, "overview")
    shown = {m.label: m.value for m in app.metric}
    assert shown["Operating profit"] == f"AED {total['operating_profit']:,.2f}"
    assert shown["Wages"] == f"AED {total['wages']:,.2f}"

    app.multiselect[0].set_value([sorted(lines["product_id"].unique())[0]]).run()
    assert not app.exception
    assert "Operating profit" not in {m.label for m in app.metric}
    assert any("not to single products" in i.value for i in app.info)


def test_own_files_without_the_new_ones_say_what_is_missing(monkeypatch):
    sales, costs = sample.load_sample()
    app = open_screen(monkeypatch, "overview", laptop=True,
                      state={"use_own": True, "own": {"sales": sales, "item_costs": costs}})
    assert {m.label: m.value for m in app.metric}["Operating profit"] == "—"
    message = " ".join(e.value for e in app.error)
    for name in ("expenses.csv", "inventory.csv", "staff_shifts.csv"):
        assert f"{name} is missing" in message
