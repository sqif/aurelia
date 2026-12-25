"""A second opinion on the fake café's figures (step 9).

This works every main figure out again from the CSV files, in plain Python. It does not import aurelia or
pandas on purpose: if both ways of calculating agree, one mistake would have to be made twice, differently.

Run from the project folder:  .venv\\Scripts\\python independent_check.py
"""

import csv
from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta
from math import ceil
from pathlib import Path

DATA = Path(__file__).resolve().parent / "sample_data"
AVERAGE_MONTH = 365 / 12  # days
RECENT = (9, 10, 11)  # the latest 3 whole months
BEFORE = (6, 7, 8)  # the 3 months just before
FIRST = (1, 2, 3)


def read(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def mean(values):
    values = list(values)
    return sum(values) / len(values)


# ---- Reading. The café's files are clean, so nothing has to be set aside ----

def load_sales():
    costs = defaultdict(list)
    names = {}
    for row in read("item_costs.csv"):
        costs[row["product_id"]].append((date.fromisoformat(row["effective_from"]), float(row["unit_cost_aed"])))
        names[row["product_id"]] = row["product_name"]
    sales = []
    for row in read("sales.csv"):
        when = datetime.strptime(row["sold_at"], "%Y-%m-%d %H:%M")
        quantity, price = int(row["quantity"]), float(row["unit_price_aed"])
        unit_cost = max(c for c in costs[row["product_id"]] if c[0] <= when.date())[1]
        net = quantity * price / 1.05
        cost = quantity * unit_cost if quantity > 0 else 0.0  # a refund does not take the cost back
        sales.append({"receipt": row["receipt_id"], "when": when, "day": when.date(), "month": when.month,
                      "product": row["product_id"], "quantity": quantity, "price": price, "unit_cost": unit_cost,
                      "paid": quantity * price, "net": net, "cost": cost, "profit": net - cost,
                      "customer": row["customer_id"]})
    return sales, names


def load_shifts():
    shifts = []
    for row in read("staff_shifts.csv"):
        start = datetime.strptime(f"{row['shift_date']} {row['start_time']}", "%Y-%m-%d %H:%M")
        end = datetime.strptime(f"{row['shift_date']} {row['end_time']}", "%Y-%m-%d %H:%M")
        if end <= start:
            end += timedelta(days=1)
        shifts.append((start, end, float(row["hourly_cost_aed"])))
    return shifts


# ---- The main figures ----

def main_figures(sales, shifts):
    net = sum(s["net"] for s in sales)
    cost = sum(s["cost"] for s in sales)
    expenses = sum(float(r["amount_aed"]) for r in read("expenses.csv"))  # 11 whole months, so no sharing out
    wages = sum((end - start).total_seconds() / 3600 * rate for start, end, rate in shifts)
    waste = sum(float(r["wasted_qty"]) * float(r["unit_cost_aed"]) for r in read("inventory.csv"))
    return {
        "Net sales": net,
        "VAT": sum(s["paid"] for s in sales) - net,
        "Refunds (net sales taken back)": -sum(s["net"] for s in sales if s["quantity"] < 0),
        "Item cost": cost,
        "Gross profit": net - cost,
        "Margin (%)": 100 * (net - cost) / net,
        "Expenses": expenses,
        "Wages": wages,
        "Wasted stock": waste,
        "Operating profit": net - cost - expenses - wages - waste,
    }


# ---- The AED figure of each finding ----

def average_day(sales, months, value):
    """The average for each weekday, then the average of those seven."""
    by_day = defaultdict(float)
    for s in sales:
        if s["month"] in months:
            by_day[s["day"]] += s[value]
    by_weekday = defaultdict(list)
    for day, amount in by_day.items():
        by_weekday[day.weekday()].append(amount)
    return {weekday: mean(amounts) for weekday, amounts in by_weekday.items()}


def finding_amounts(sales, names, shifts):
    recent = [s for s in sales if s["month"] in RECENT]
    days = sum(monthrange(2026, m)[1] for m in RECENT)
    found = {}

    for product, name in names.items():  # check 1: what is missing to reach a 50% margin
        its = [s for s in recent if s["product"] == product]
        net, profit = sum(s["net"] for s in its), sum(s["profit"] for s in its)
        if profit / net < 0.5 and name != "Fresh Orange Juice":  # juice is not a popular product
            found[f"{name}: low margin"] = (0.5 * net - profit) / days * AVERAGE_MONTH

    old, new = (mean(average_day(sales, months, "profit").values()) for months in (FIRST, RECENT))
    found["Gross profit is falling"] = (old - new) * AVERAGE_MONTH  # check 2

    croissants = [s for s in sales if s["product"] == "P08"]  # check 3
    made = sum(s["quantity"] for s in croissants if s["month"] in RECENT and s["quantity"] > 0)
    found["Butter Croissant: cost rise"] = ((croissants[-1]["unit_cost"] - croissants[0]["unit_cost"])
                                            * made / days * AVERAGE_MONTH)

    found["Smaller receipts"] = smaller_receipts(sales)  # check 4, reported since the rule change in step 9

    weekday = average_day(sales, RECENT, "net")  # check 5
    margin = sum(s["profit"] for s in recent) / sum(s["net"] for s in recent)
    found["Tuesdays are weak"] = ((mean(weekday[d] for d in (0, 2, 3, 4)) - weekday[1])
                                  * AVERAGE_MONTH / 7 * margin)

    spent = defaultdict(float)  # check 6
    for row in read("expenses.csv"):
        day = date.fromisoformat(row["expense_date"])
        if row["covers"] == "day" and day.month in RECENT:
            spent[day] += float(row["amount_aed"])
    per_weekday = [mean(v for d, v in spent.items() if d.weekday() == w) for w in range(7)]
    found["Thursday expenses"] = (per_weekday[3] - mean(per_weekday[d] for d in (0, 1, 2, 4))) * AVERAGE_MONTH / 7

    found["Extra staff"] = extra_staff(recent, shifts)  # check 7
    return found


def smaller_receipts(sales):
    """Net sales per receipt now, against the 3 months before, x receipts a month x margin."""
    def day(months):
        net = mean(average_day(sales, months, "net").values())
        seen, first_lines = set(), []
        for s in sales:  # count each receipt once; a refund is not a visit
            if s["quantity"] > 0 and s["receipt"] not in seen:
                seen.add(s["receipt"])
                first_lines.append({**s, "one": 1})
        receipts = mean(average_day(first_lines, months, "one").values())
        return net / receipts, receipts

    (before, _), (now, receipts) = day(BEFORE), day(RECENT)
    recent = [s for s in sales if s["month"] in RECENT]
    margin = sum(s["profit"] for s in recent) / sum(s["net"] for s in recent)
    return (before - now) * receipts * AVERAGE_MONTH * margin


def extra_staff(recent, shifts):
    """Every shift in this café starts and ends on the hour, so whole hours can be counted."""
    sold, people, wages = defaultdict(float), defaultdict(int), defaultdict(float)
    for s in recent:
        sold[s["day"], s["when"].hour] += s["net"]
    for start, end, rate in shifts:
        if start.month in RECENT:
            for hour in range(start.hour, start.hour + int((end - start).total_seconds() // 3600)):
                people[start.date(), hour] += 1
                wages[start.date(), hour] += rate
    usual = sum(sold.values()) / sum(people.values())
    needed = lambda amount: max(2, ceil(amount / usual - 1e-9))
    dates = sorted({s["day"] for s in recent})

    total = 0.0
    for weekday in range(7):
        its = [d for d in dates if d.weekday() == weekday]
        extra = {}  # hour: (extra people, their hourly cost)
        for hour in range(24):
            on = mean(people[d, hour] for d in its)
            gap = on - needed(mean(sold[d, hour] for d in its))
            often = mean(people[d, hour] - needed(sold[d, hour]) >= 1 for d in its)
            if gap >= 1 - 1e-9 and often >= 0.65:
                extra[hour] = gap * mean(wages[d, hour] for d in its) / on
        total += sum(cost for hour, cost in extra.items() if hour - 1 in extra or hour + 1 in extra)
    return total * AVERAGE_MONTH / 7


def stock_amounts():
    """The two stock problems that are too small to be shown."""
    days = sum(monthrange(2026, m)[1] for m in RECENT)
    missing, wasted, used = 0.0, 0.0, 0.0
    for r in read("inventory.csv"):
        if date.fromisoformat(r["count_date"]).month not in RECENT:
            continue
        opening, received, use, waste, closing, cost = (float(r[c]) for c in (
            "opening_qty", "received_qty", "used_qty", "wasted_qty", "closing_qty", "unit_cost_aed"))
        if r["stock_item"].startswith("Coffee"):
            gap = opening + received - use - waste - closing
            missing += gap * cost if gap > 0.01 + 1e-9 else 0.0
        if r["stock_item"].startswith("Milk"):
            wasted, used = wasted + waste * cost, used + use * cost
    return {"Coffee beans: missing": missing / days * AVERAGE_MONTH,
            "Milk: waste above 8%": (wasted - 0.08 * (wasted + used)) / days * AVERAGE_MONTH}


def everything():
    sales, names = load_sales()
    shifts = load_shifts()
    return main_figures(sales, shifts), finding_amounts(sales, names, shifts), stock_amounts()


if __name__ == "__main__":
    titles = ("FAKE DATA. Main figures, 1 January to 30 November 2026", "The findings, AED a month",
              "Too small to be shown, AED a month")
    for title, figures in zip(titles, everything()):
        print(title)
        for name, value in figures.items():
            print(f"  {name:<32}{value:>16,.2f}")
        print()
