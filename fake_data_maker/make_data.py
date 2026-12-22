"""Makes the fake data for Creekside Coffee, a cafe that does not exist.

Run from the project folder:  python fake_data_maker/make_data.py
The same seed always gives the same files.

STOP: build steps 3 to 8 must not open this folder (see docs/PLAN.md, section 13).
"""

import csv
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

SEED = 2026
START = date(2026, 1, 1)
END = date(2026, 11, 30)
OUT = Path(__file__).resolve().parent.parent / "sample_data"

# product_id: (name, category, price incl. VAT, [(effective_from, unit cost)])
PRODUCTS = {
    "P01": ("Espresso", "Coffee", 12, [("2026-01-01", 2.40)]),
    "P02": ("Flat White", "Coffee", 19, [("2026-01-01", 4.60)]),
    "P03": ("Latte", "Coffee", 20, [("2026-01-01", 5.00)]),
    "P04": ("Spanish Latte", "Coffee", 22, [("2026-01-01", 13.40)]),
    "P05": ("Iced Americano", "Coffee", 17, [("2026-01-01", 3.10)]),
    "P06": ("Karak Chai", "Other drinks", 7, [("2026-01-01", 1.50)]),
    "P07": ("Fresh Orange Juice", "Other drinks", 20, [("2026-01-01", 10.80)]),
    "P08": ("Butter Croissant", "Food", 14, [("2026-01-01", 4.10), ("2026-05-01", 5.60),
                                            ("2026-09-01", 7.30)]),
    "P09": ("Za'atar Manakish", "Food", 15, [("2026-01-01", 3.90)]),
    "P10": ("Avocado Toast", "Food", 32, [("2026-01-01", 11.20)]),
    "P11": ("Chicken Halloumi Sandwich", "Food", 29, [("2026-01-01", 10.40)]),
    "P12": ("Date Cake", "Food", 24, [("2026-01-01", 6.20)]),
}

DRINK_WEIGHTS = {"P01": 8, "P02": 12, "P03": 17, "P04": 27, "P05": 16, "P06": 17, "P07": 3}
FOOD_WEIGHTS = {"P08": 34, "P09": 24, "P10": 13, "P11": 18, "P12": 11}

# hour of day: share of receipts
NORMAL_HOURS = {7: 8, 8: 13, 9: 11, 10: 8, 11: 6, 12: 9, 13: 10, 14: 5, 15: 5,
                16: 6, 17: 6, 18: 5, 19: 4, 20: 3, 21: 2}
RAMADAN_HOURS = {7: 2, 8: 3, 9: 3, 10: 3, 11: 3, 12: 3, 13: 3, 14: 3, 15: 3,
                 16: 5, 17: 8, 18: 9, 19: 20, 20: 19, 21: 13}

# Monday = 0
DAY_FACTOR = [1.00, 0.68, 1.00, 1.05, 1.15, 1.32, 1.18]

RAMADAN = (date(2026, 2, 18), date(2026, 3, 19))
SUMMER = (date(2026, 7, 1), date(2026, 8, 31))
CLOSED_DAYS = {date(2026, 3, 20), date(2026, 5, 12)}
CATERING_DAY = date(2026, 4, 16)

rng = random.Random(SEED)


def days():
    day = START
    while day <= END:
        yield day
        day += timedelta(days=1)


def pick(weights):
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def write(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(header)
        out.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def make_members():
    members = []  # (customer_id, joined_on, kind)
    for n in range(1, 621):
        if n <= 140:
            kind, joined = "regular", START + timedelta(days=rng.randint(0, 80))
        elif n <= 520:
            kind, joined = "casual", START + timedelta(days=rng.randint(0, 320))
        else:  # a November sign-up offer: many join once and rarely return
            kind, joined = "promo", date(2026, 11, 1) + timedelta(days=rng.randint(0, 13))
        members.append((f"C{n:04d}", joined, kind))
    return members


def member_weight(kind, number, day):
    if kind == "regular":
        # part of the regular group slowly stops coming from September
        if number <= 75 and day >= date(2026, 9, 1):
            months = (day - date(2026, 9, 1)).days / 30
            return max(0.8, 8 - 3.2 * months)
        return 8
    if kind == "promo":
        return 0.4
    return 1


def food_chance(day):
    """How often a receipt includes food."""
    if day < date(2026, 9, 1):
        return 0.52
    weeks = (day - date(2026, 9, 1)).days / 7
    return max(0.26, 0.52 - 0.022 * weeks)


def make_sales(members):
    rows = []
    daily = {}  # day -> {"receipts": n, "units": {product_id: n}, "hours": {hour: n}}
    number = 10000
    for day in days():
        stats = {"receipts": 0, "units": {p: 0 for p in PRODUCTS}, "hours": {}}
        daily[day] = stats
        if day in CLOSED_DAYS:
            continue
        base = 165 * DAY_FACTOR[day.weekday()]
        in_ramadan = RAMADAN[0] <= day <= RAMADAN[1]
        if in_ramadan:
            base *= 0.70
        if SUMMER[0] <= day <= SUMMER[1]:
            base *= 0.76
        count = round(base * rng.uniform(0.92, 1.08))

        joined = [(c, k) for c, j, k in members if j <= day]
        weights = [member_weight(k, int(c[1:]), day) for c, k in joined]
        hours = RAMADAN_HOURS if in_ramadan else NORMAL_HOURS

        moments = []
        for _ in range(count):
            hour = pick(hours)
            moments.append(datetime.combine(day, time(hour, rng.randint(0, 59))))
        for moment in sorted(moments):
            number += 1
            receipt = f"R{number}"
            customer = ""
            if joined and rng.random() < 0.34:
                customer = rng.choices(joined, weights=weights)[0][0]

            basket = {}
            drinks = 2 if rng.random() < 0.22 else 1
            for _ in range(drinks):
                product = pick(DRINK_WEIGHTS)
                basket[product] = basket.get(product, 0) + 1
            if rng.random() < food_chance(day):
                items = 2 if rng.random() < 0.18 else 1
                for _ in range(items):
                    product = pick(FOOD_WEIGHTS)
                    basket[product] = basket.get(product, 0) + 1

            # unrecorded discounts late in the evening from July
            discounted = (day >= date(2026, 7, 1) and moment.hour >= 20
                          and not in_ramadan and rng.random() < 0.45)
            for product, quantity in basket.items():
                price = PRODUCTS[product][2]
                if discounted:
                    price = round(price * 0.75)
                rows.append([receipt, moment.strftime("%Y-%m-%d %H:%M"), product,
                             quantity, f"{price:.2f}", customer])
                stats["units"][product] += quantity
            stats["receipts"] += 1
            stats["hours"][moment.hour] = stats["hours"].get(moment.hour, 0) + 1

            # a few ordinary refunds
            if rng.random() < 0.0008:
                number += 1
                product = next(iter(basket))
                later = min(moment + timedelta(minutes=10), datetime.combine(day, time(21, 59)))
                rows.append([f"R{number}", later.strftime("%Y-%m-%d %H:%M"), product, -1,
                             f"{PRODUCTS[product][2]:.2f}", customer])

        if day == CATERING_DAY:  # one large office order
            number += 1
            for product, quantity in (("P03", 60), ("P08", 60), ("P12", 40)):
                rows.append([f"R{number}", f"{day} 09:30", product, quantity,
                             f"{PRODUCTS[product][2]:.2f}", ""])
                stats["units"][product] += quantity
            stats["receipts"] += 1
    return rows, daily


def make_item_costs():
    return [[pid, name, category, f"{cost:.2f}", start]
            for pid, (name, category, _, history) in PRODUCTS.items()
            for start, cost in history]


def make_expenses():
    rows = []
    month = START
    while month <= END:
        summer = month.month in (6, 7, 8, 9)
        rows.append([month.isoformat(), "Rent", "19000.00", "month"])
        rows.append([month.isoformat(), "Utilities",
                     f"{rng.uniform(5200, 5700) if summer else rng.uniform(3300, 3800):.2f}",
                     "month"])
        rows.append([month.isoformat(), "Software and internet", "950.00", "month"])
        month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    for day in days():
        if day in CLOSED_DAYS:
            continue
        rows.append([day.isoformat(), "Cleaning", f"{rng.uniform(110, 140):.2f}", "day"])
        rows.append([day.isoformat(), "Delivery fees", f"{rng.uniform(90, 130):.2f}", "day"])
        if day.weekday() == 3:  # Thursdays: a regular extra cost
            rows.append([day.isoformat(), "Urgent supply top-up",
                         f"{rng.uniform(520, 760):.2f}", "day"])
    rows.append(["2026-02-09", "Trade licence renewal", "14500.00", "day"])
    rows.append(["2026-06-23", "Equipment repair", "3800.00", "day"])
    return sorted(rows)


def make_inventory(daily):
    # stock item: (unit cost, usage per product sold)
    items = {
        "Coffee beans (kg)": (85.0, {"P01": 0.018, "P02": 0.018, "P03": 0.018,
                                     "P04": 0.018, "P05": 0.018}),
        "Milk (litre)": (5.5, {"P02": 0.16, "P03": 0.24, "P04": 0.22, "P06": 0.08}),
        "Croissant (each)": (3.2, {"P08": 1}),
        "Avocado (each)": (3.0, {"P10": 1}),
        "Halloumi (kg)": (48.0, {"P11": 0.08}),
        "Oranges (kg)": (7.0, {"P07": 0.6}),
    }
    rows = []
    stock = {name: 0.0 for name in items}
    for day in days():
        if day in CLOSED_DAYS:
            continue
        for name, (cost, recipe) in items.items():
            used = sum(daily[day]["units"][p] * q for p, q in recipe.items())
            wasted = used * rng.uniform(0.01, 0.04)
            if name == "Croissant (each)":  # fresh food: a steady, normal waste
                wasted = used * rng.uniform(0.05, 0.09)
            if name == "Milk (litre)" and day >= date(2026, 8, 1):
                wasted = used * rng.uniform(0.14, 0.22)
            whole = "(each)" in name
            used = round(used) if whole else round(used, 2)
            wasted = round(wasted) if whole else round(wasted, 2)
            opening = stock[name]
            target = used * 1.6 + (6 if whole else 2)
            received = max(0.0, target + wasted - opening)
            received = round(received + 0.5) if whole else round(received, 2)
            received = max(received, round(used + wasted - opening, 2), 0)
            closing = round(opening + received - used - wasted, 2)
            # some coffee beans go missing on some days
            if name == "Coffee beans (kg)" and day >= date(2026, 6, 1) and rng.random() < 0.4:
                closing = round(max(0.0, closing - rng.uniform(0.25, 0.6)), 2)
            stock[name] = closing
            rows.append([day.isoformat(), name, f"{opening:.2f}", f"{received:.2f}",
                         f"{used:.2f}", f"{wasted:.2f}", f"{closing:.2f}", f"{cost:.2f}"])
    return rows


def make_shifts(daily):
    rows = []
    pools = {
        "Barista": (["S01", "S02", "S03", "S04", "S05"], 28.0),
        "Kitchen": (["S06", "S07", "S08"], 26.0),
        "Server": (["S09", "S10", "S11", "S12", "S13"], 22.0),
        "Manager": (["S14"], 45.0),
    }
    for day in days():
        if day in CLOSED_DAYS:
            continue
        weekend = day.weekday() in (4, 5, 6)
        plan = [("Barista", "07:00", "15:00"), ("Kitchen", "07:00", "15:00"),
                ("Server", "07:00", "15:00"), ("Barista", "14:00", "22:00"),
                ("Server", "14:00", "22:00"), ("Manager", "09:00", "17:00")]
        if weekend:  # busier days really do need more people
            plan += [("Barista", "08:00", "16:00"), ("Server", "11:00", "19:00")]
        # too many people in the quiet weekday afternoons
        if not weekend and day >= date(2026, 3, 23):
            plan += [("Barista", "14:00", "19:00"), ("Server", "14:00", "19:00"),
                     ("Kitchen", "14:00", "19:00")]
        taken = set()
        for role, start, end in plan:
            ids, cost = pools[role]
            staff = rng.choice([s for s in ids if s not in taken] or ids)
            taken.add(staff)
            rows.append([day.isoformat(), staff, role, start, end, f"{cost:.2f}"])
    return rows


def main():
    members = make_members()
    sales, daily = make_sales(members)
    write("sales.csv", ["receipt_id", "sold_at", "product_id", "quantity",
                        "unit_price_aed", "customer_id"], sales)
    write("item_costs.csv", ["product_id", "product_name", "category",
                             "unit_cost_aed", "effective_from"], make_item_costs())
    write("expenses.csv", ["expense_date", "category", "amount_aed", "covers"],
          make_expenses())
    write("inventory.csv", ["count_date", "stock_item", "opening_qty", "received_qty",
                            "used_qty", "wasted_qty", "closing_qty", "unit_cost_aed"],
          make_inventory(daily))
    write("customers.csv", ["customer_id", "joined_on"],
          [[c, j.isoformat()] for c, j, _ in members])
    write("staff_shifts.csv", ["shift_date", "staff_id", "role", "start_time",
                               "end_time", "hourly_cost_aed"], make_shifts(daily))


if __name__ == "__main__":
    main()
