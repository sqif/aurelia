"""Makes the third fake business: Halvora, a technology company that does not exist. It is the main demo.

Run from the project folder:  .venv\\Scripts\\python fake_data_maker/make_tech_company.py
The same seed always gives the same files. The problems hidden in it are listed in ANSWERS_TECH_COMPANY.md.

This is a demo, not a blind test: it was written by someone who knew what AURELIA checks.
"""

import csv
import random
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

SEED = 2026
START, END = date(2026, 1, 1), date(2026, 11, 30)
OUT = Path(__file__).resolve().parent.parent / "tech_company"

# code: (name, group, price, cost history, how often it is ordered)
PRODUCTS = {
    "HV01": ("Work Suite", "Software", 99, [("2026-01-01", 21)], 26),
    "HV02": ("Cloud Storage", "Cloud", 120, [("2026-01-01", 38), ("2026-07-01", 53)], 20),
    "HV03": ("AI Helper", "Software", 240, [("2026-01-01", 170)], 17),
    "HV04": ("Security Plan", "Software", 84, [("2026-01-01", 17)], 15),
    "HV05": ("Team Chat", "Software", 60, [("2026-01-01", 13)], 14),
    "HV06": ("Cloud Servers", "Cloud", 480, [("2026-01-01", 225)], 9),
    "HV07": ("Games Club", "Games", 72, [("2026-01-01", 38)], 8),
    "HV08": ("Priority Support", "Services", 300, [("2026-01-01", 118)], 7),
    "HV09": ("Halvora Book 14", "Devices", 1250, [("2026-01-01", 700)], 5),
    "HV10": ("Halvora Tab", "Devices", 650, [("2026-01-01", 368)], 5),
    "HV11": ("Wireless Headset", "Devices", 140, [("2026-01-01", 62)], 11),
    "HV12": ("Docking Station", "Devices", 190, [("2026-01-01", 88)], 6),
}
DEVICES = ("HV09", "HV10", "HV11", "HV12")
QUANTITIES = [1, 1, 2, 2, 3, 3, 4, 5]

DAY_FACTOR = {0: 1.02, 1: 1.04, 2: 1.02, 3: 0.70, 4: 0.98, 5: 0.46, 6: 0.42}  # Thursday (3) is the weak day
HOURS = {8: 5, 9: 9, 10: 11, 11: 11, 12: 9, 13: 10, 14: 11, 15: 11, 16: 10, 17: 7, 18: 4, 19: 2}
SYSTEM_DOWN = {date(2026, 5, 18), date(2026, 5, 19)}  # no orders were recorded

rng = random.Random(SEED)


def days():
    return [START + timedelta(days=n) for n in range((END - START).days + 1)]


def pick(weights):
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def account_share(day):
    """The share of orders from business accounts. It shrinks from September 2026: regulars are leaving."""
    late = max(0, (day - date(2026, 9, 1)).days) / (END - date(2026, 9, 1)).days
    return 0.44 - 0.20 * late


def make_orders(busy):
    accounts = {f"A{n:04d}": (7 if n <= 170 else 1) for n in range(1, 421)}
    rows, units, number = [], defaultdict(Counter), 100000
    ordered = {code: p[4] for code, p in PRODUCTS.items()}
    for day in days():
        if day in SYSTEM_DOWN:
            continue
        month_end = (day + timedelta(days=3)).month != day.month
        base = 98 * DAY_FACTOR[day.weekday()] * (1 + 0.012 * (day.month - 1)) * busy[day]
        for clock in sorted(time(pick(HOURS), rng.randint(0, 59)) for _ in range(round(base))):
            number += 1
            account = pick(accounts) if rng.random() < account_share(day) else ""
            for code in dict.fromkeys(pick(ordered) for _ in range(rng.choice([1, 1, 2]))):
                quantity, price = rng.choice(QUANTITIES), PRODUCTS[code][2]
                if month_end and rng.random() < 0.45:
                    price = round(price * 0.82, 2)  # discounts to reach the monthly target: AURELIA has no check for this
                rows.append([number, datetime.combine(day, clock).strftime("%Y-%m-%d %H:%M"), code, PRODUCTS[code][0],
                             quantity, f"{price:.2f}", account])
                units[day][code] += quantity
    for row in rng.sample(rows, 24):
        rows.append(list(row))  # exported twice
    return rows, units, accounts


def make_expenses():
    rows = []
    for month in range(1, 12):
        first = date(2026, month, 1)
        rows += [[first, "Product development", rng.uniform(188000, 202000), "month"],
                 [first, "Marketing", rng.uniform(70000, 82000), "month"],
                 [first, "Offices", 58000, "month"], [first, "Insurance and legal", 21000, "month"]]
    for day in days():
        # The weekly backup of everything runs on Wednesdays
        rows.append([day, "Data centre power", rng.uniform(4100, 4700) * (1.75 if day.weekday() == 2 else 1), "day"])
    return [[d, what, f"{amount:.2f}", covers] for d, what, amount, covers in sorted(rows, key=lambda r: (r[0], r[1]))]


def make_shifts():
    rows = []
    for day in days():
        week = day.weekday() < 5
        plan = [("Support", "08:00", "16:00", 7 if week else 3, 31), ("Support", "12:00", "20:00", 6 if week else 3, 31),
                ("Sales", "09:00", "17:00", 6 if week else 2, 38)]
        if day.weekday() in (0, 1) and day >= date(2026, 4, 1):
            plan.append(("Support", "16:00", "20:00", 8, 31))  # far more than Monday and Tuesday evenings need
        number = 0
        for job, start, end, people, rate in plan:
            for _ in range(people):
                number += 1
                rows.append([day, f"E{number:02d}", job, start, end, f"{rate:.2f}"])
    return rows


def make_warehouse(units):
    """One count every Sunday, for the week since the last count."""
    rows, stock, week = [], dict.fromkeys(DEVICES, 0), Counter()
    for day in days():
        week.update(units.get(day, {}))
        if day.weekday() != 6:
            continue
        for code in DEVICES:
            sold = week[code]
            share = rng.uniform(0.15, 0.20) if code == "HV11" and day >= date(2026, 6, 1) else rng.uniform(0.004, 0.012)
            damaged = round(sold * share / (1 - share))
            opening = stock[code]
            received = max(0, round(sold * 1.15 + damaged + 12 - opening))
            stock[code] = opening + received - sold - damaged
            rows.append([day, PRODUCTS[code][0], opening, received, sold, damaged, stock[code], f"{PRODUCTS[code][3][0][1]:.2f}"])
        week.clear()
    return rows


def make_website(busy):
    """Visitors follow the busy days. The advert money does not."""
    return [[day, round(41000 * (0.6 if day.weekday() > 4 else 1) * busy[day] ** 2 * rng.uniform(0.95, 1.05)),
             f"{rng.uniform(3200, 7800):.2f}"] for day in days()]


def write(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])
    print(f"{name}: {len(rows)} rows")


def main():
    busy = {day: rng.uniform(0.86, 1.14) for day in days()}
    orders, units, accounts = make_orders(busy)
    write("FAKE_orders.csv", ["Order No", "Ordered at", "SKU", "Product", "Qty", "Unit price", "Account"], orders)
    write("FAKE_product_costs.csv", ["SKU", "Product", "Group", "Unit cost", "Valid from"],
          [[code, name, group, f"{cost:.2f}", start] for code, (name, group, _, history, _) in PRODUCTS.items()
           for start, cost in history])
    write("FAKE_expenses.csv", ["Date", "Category", "Amount", "Covers"], make_expenses())
    write("FAKE_shifts.csv", ["Date", "Employee", "Role", "Start", "End", "Hourly cost"], make_shifts())
    write("FAKE_warehouse.csv", ["Counted on", "Item", "Opening", "Received", "Used", "Damaged", "Closing", "Unit cost"],
          make_warehouse(units))
    write("FAKE_accounts.csv", ["Account", "Joined", "Area"],
          [[a, date(2023, 1, 1) + timedelta(days=rng.randint(0, 1000)), rng.choice(["North", "South", "East", "West"])]
           for a in accounts])
    write("FAKE_website.csv", ["Date", "Website visitors", "Advert spending"], make_website(busy))


if __name__ == "__main__":
    main()
