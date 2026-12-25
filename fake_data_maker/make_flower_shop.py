"""Makes the second, messier fake business: Marigold Lane, a flower shop that does not exist (step 9).

Run from the project folder:  .venv\\Scripts\\python fake_data_maker/make_flower_shop.py
The same seed always gives the same files. The answers are in ANSWERS_FLOWER_SHOP.md.

It was written and saved in Git BEFORE AURELIA was run on it, and was not changed to suit AURELIA's checks.
"""

import csv
import random
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

SEED = 909
START, END = date(2025, 9, 1), date(2026, 11, 30)
OUT = Path(__file__).resolve().parent.parent / "second_business"

# code: (name, group, unit cost history). No cost at all for the vase: the owner never wrote it down.
PRODUCTS = {
    "FL01": ("Single Red Rose", "Cut flowers", [("2025-09-01", 10.20)]),
    "FL02": ("Rose Bouquet", "Bouquets", [("2025-09-01", 46.00), ("2026-03-01", 55.00), ("2026-08-01", 66.00)]),
    "FL03": ("Mixed Bouquet", "Bouquets", [("2025-09-01", 36.00)]),
    "FL04": ("Lily Bouquet", "Bouquets", [("2025-09-01", 41.00)]),
    "FL05": ("Tulip Bunch", "Cut flowers", [("2025-09-01", 24.00)]),
    "FL06": ("Potted Orchid", "Plants", [("2025-09-01", 62.00)]),
    "FL07": ("Potted Succulent", "Plants", [("2025-09-01", 13.00)]),
    "FL08": ("Ros\u00e9 Gift Box", "Gifts", [("2025-09-01", 78.00)]),
    "FL09": ("Greeting Card", "Gifts", [("2025-09-01", 3.50)]),
    "FL10": ("Chocolate Box", "Gifts", [("2025-09-01", 24.00)]),
    "FL11": ("Glass Vase", "Gifts", []),
    "FL12": ("Event Arrangement", "Events", [("2025-09-01", 1150.00)]),
    "FL13": ("Mini Posy", "Cut flowers", [("2026-09-01", 4.60)]),
}
PRICES = {"FL01": 15, "FL02": 120, "FL03": 95, "FL04": 110, "FL05": 60, "FL06": 140, "FL07": 35, "FL08": 180,
          "FL09": 12, "FL10": 45, "FL11": 55, "FL13": 15}
MAIN = {"FL01": 30, "FL02": 14, "FL03": 17, "FL04": 11, "FL05": 10, "FL06": 7, "FL07": 6, "FL08": 5}
EXTRAS = {"FL09": 12, "FL10": 2, "FL11": 4}

# Friday (4) is closed all year
DAY_FACTOR = {0: 0.90, 1: 0.90, 2: 1.00, 3: 1.25, 5: 1.15, 6: 0.95}
HOURS = {10: 4, 11: 5, 12: 6, 13: 6, 14: 6, 15: 7, 16: 10, 17: 12, 18: 13, 19: 12, 20: 10, 21: 6}
GIFT_DAYS = {date(2026, 2, 10): 1.5, date(2026, 2, 11): 1.8, date(2026, 2, 12): 2.4, date(2026, 2, 14): 4.5,
             date(2026, 3, 18): 1.6, date(2026, 3, 19): 2.5, date(2026, 3, 21): 4.0}
TILL_BROKEN = {date(2026, 7, 12), date(2026, 7, 13), date(2026, 7, 14)}

STEMS = {"Rose stems": (1.90, {"FL01": 1, "FL02": 12, "FL03": 3, "FL08": 9}),
         "Lily stems": (4.40, {"FL04": 6, "FL03": 1}),
         "Tulip stems": (2.20, {"FL05": 10}),
         "Eucalyptus (bunch)": (6.00, {"FL02": 0.5, "FL03": 0.5, "FL04": 0.5}),
         "Orchid pots": (55.00, {"FL06": 1})}
COUNTS_SKIPPED = {date(2026, 8, 2), date(2026, 8, 9), date(2026, 8, 16)}

rng = random.Random(SEED)


def days():
    day = START
    while day <= END:
        yield day
        day += timedelta(days=1)


def pick(weights):
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def d(day):
    return day.strftime("%d/%m/%Y")


def member_share(day):
    """The share of receipts with a member card. It shrinks from the middle of August 2026."""
    late = max(0, (day - date(2026, 8, 15)).days) / (END - date(2026, 8, 15)).days
    return 0.36 - 0.24 * late


def make_sales():
    """Clean rows first. The mess is added afterwards, so the answers can say exactly what was done."""
    members = {f"M{n:03d}": (6 if n <= 60 else 1) for n in range(1, 161)}
    rows, units = [], defaultdict(Counter)
    number, month = 0, None
    for day in days():
        if day.weekday() == 4 or day in TILL_BROKEN:
            continue
        if day.month != month:
            number, month = 0, day.month  # this till starts again at 1 every month
        base = 30 * DAY_FACTOR[day.weekday()] * GIFT_DAYS.get(day, 1)
        if date(2026, 6, 1) <= day <= date(2026, 8, 31):
            base *= 0.72  # summer
        visits = []
        for _ in range(round(base * rng.uniform(0.85, 1.15))):
            hour = pick(HOURS)
            if day.weekday() == 2 and 16 <= hour <= 19 and rng.random() < 0.55:
                continue  # weak Wednesday afternoons
            visits.append((time(hour, rng.randint(0, 59)), "usual"))
        if day >= date(2026, 9, 1):  # the new small posy brings extra visitors
            visits += [(time(rng.randint(14, 19), rng.randint(0, 59)), "posy")
                       for _ in range(round(base * rng.uniform(0.18, 0.32)))]
        for clock, kind in sorted(visits):
            number += 1
            bill, when = f"{number:04d}", datetime.combine(day, clock)
            card = rng.choices(list(members), weights=list(members.values()))[0] \
                if kind == "usual" and rng.random() < member_share(day) else ""
            basket = {"FL13": 1} if kind == "posy" else {}
            if kind == "usual":
                product = pick(MAIN)
                basket[product] = rng.choice([1, 1, 2, 3]) if product == "FL01" else 1
                if rng.random() < 0.30:
                    basket[pick(EXTRAS)] = 1
            for product, quantity in basket.items():
                price = PRICES[product]
                if product == "FL02" and day >= date(2026, 3, 1):
                    price = 126
                rows.append([bill, when, product, quantity, price, card])
                units[day][product] += quantity
                back = 0.14 if product == "FL06" and day >= date(2026, 8, 1) else 0.01
                if rng.random() < back:  # brought back a little later
                    later = min(when + timedelta(minutes=rng.randint(5, 50)), datetime.combine(day, time(21, 59)))
                    rows.append([bill, later, product, -quantity, price, card])
        if day.day in (8, 22) or (day.day == 23 and (day - timedelta(days=1)).weekday() == 4):
            number += 1  # weddings and office events
            rows.append([f"{number:04d}", datetime.combine(day, time(11, 30)), "FL12", 1,
                         rng.randrange(1800, 3700, 100), ""])
            units[day]["FL12"] += 1
    return rows, units, members


def messy_sales(rows):
    """What a real till export can look like. Returns (rows as text, how many of each mess)."""
    out, mess = [], Counter()
    names = {code: p[0] for code, p in PRODUCTS.items()}
    for bill, when, product, quantity, price, card in rows:
        shown = f"{price:,.2f}"  # large prices get a comma, as spreadsheets write them
        row = [bill, when.strftime("%d/%m/%Y %H:%M"), product, names[product], str(quantity), shown, card,
               rng.choice(["Till 1", "Till 2"])]
        mess["price with a comma"] += "," in shown
        chance = rng.random()
        if product != "FL12" and quantity > 0:
            if chance < 0.0015:
                row[5], mess["blank price"] = "", mess["blank price"] + 1
            elif chance < 0.0025:
                row[1], mess["impossible date"] = f"31/02/{when.year} {when:%H:%M}", mess["impossible date"] + 1
            elif chance < 0.0032:
                row[4], mess["quantity in words"] = "one", mess["quantity in words"] + 1
            elif chance < 0.0037:
                row[1], mess["year typed as 2062"] = f"{when:%d/%m}/2062 {when:%H:%M}", mess["year typed as 2062"] + 1
            elif chance < 0.0117:
                row[2], mess["code in small letters"] = product.lower(), mess["code in small letters"] + 1
        out.append(row)
        if chance > 0.997:
            out.append(list(row))
            mess["row exported twice"] += 1
    out.append(["TOTAL", "", "", "", str(sum(r[3] for r in rows)), "", "", ""])
    mess["total line at the bottom"] = 1
    return out, mess


def make_costs():
    rows = [[code, name, group, f"{cost:.2f}", d(date.fromisoformat(start))]
            for code, (name, group, history) in PRODUCTS.items() for start, cost in history]
    rows.append(["FL11", "Glass Vase", "Gifts", "", "01/09/2025"])  # the cost was left blank
    return rows


def make_bills():
    rows, month = [], START
    while month <= END:
        if month != date(2026, 4, 1):  # this rent bill was never entered
            rows.append([month, "Rent", 8500, "Month"])
        rows.append([month, "Electricity and water", rng.uniform(900, 1500), "Month"])
        rows.append([month, "Phone and internet", 420, "Month"])
        rows.append([month, "Staff salaries", 21500, "Month"])
        month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    for day in days():
        if day.weekday() == 4:
            continue
        rows.append([day, "Delivery fuel", rng.uniform(25, 55), "Day"])
        if day.weekday() == 0:  # the week's flowers are bought every Monday
            rows.append([day, "Flower purchases", rng.uniform(5200, 7600) * (0.72 if 6 <= day.month <= 8 else 1),
                         "Day"])
    rows.append([date(2026, 1, 12), "Trade licence", 6200, "Day"])
    rows.sort(key=lambda r: (r[0], r[1]))
    text = [[d(day), what, f"{amount:.2f}", period] for day, what, amount, period in rows]
    text.append(["15/12/2025", "Shop sign repair", "to be confirmed", "Day"])
    return text


def make_stock(units):
    """One count every Sunday evening, for the week since the last count."""
    rows, stock = [], {item: 0.0 for item in STEMS}
    week = Counter()
    for day in days():
        week.update(units.get(day, {}))
        if day.weekday() != 6 or day in COUNTS_SKIPPED:
            continue
        for item, (cost, recipe) in STEMS.items():
            used = round(sum(week[p] * q for p, q in recipe.items()))
            share = rng.uniform(0.01, 0.03) if item == "Orchid pots" else rng.uniform(0.09, 0.14)
            if item == "Lily stems" and day >= date(2026, 6, 1):
                share = rng.uniform(0.28, 0.38)
            wasted = round(used * share / (1 - share))
            opening = stock[item]
            received = max(0, round(used * 1.15 + wasted + 10 - opening))
            closing = opening + received - used - wasted
            stock[item] = closing
            shown = closing
            if (item, day) in {("Rose stems", date(2026, 10, 11)), ("Tulip stems", date(2026, 1, 18))}:
                shown = closing // 10  # a typing mistake: the last digit is missing
            rows.append([d(day), item, f"{opening:g}", received, used, wasted, f"{shown:g}", f"{cost:.2f}"])
        week.clear()
    return rows


def make_rota():
    rows = []
    for day in days():
        if day.weekday() == 4 or date(2026, 2, 2) <= day <= date(2026, 2, 8):  # one week's rota was lost
            continue
        plan = [("Florist", "10:00", "18:00", ["E1", "E2"], 32), ("Cashier", "10:00", "18:00", ["E3", "E4"], 22),
                ("Florist", "14:00", "22:00", ["E5"], 32), ("Assistant", "16:00", "22:00", ["E6"], 18)]
        if day.weekday() in (3, 5):
            plan.append(("Assistant", "14:00", "20:00", ["E7"], 18))
        if day.weekday() in (6, 0, 1) and day >= date(2026, 4, 1):  # one more than the quiet mornings need
            plan.append(("Assistant", "10:00", "15:00", ["E8"], 18))
        for role, start, end, staff, rate in plan:
            rows.append([d(day), rng.choice(staff), role, start, end, f"{rate:.2f}"])
    rows.append(["14/02/2026", "E8", "Assistant", "22:00", "02:00", "18.00"])  # Valentine's night
    rows.append(["10/06/2026", "E7", "Assistant", "2 pm", "8 pm", "18.00"])  # written by hand
    rows.append(["17/06/2026", "E7", "Assistant", "2 pm", "8 pm", "18.00"])
    return rows


def make_members(members):
    rows = []
    for n, card in enumerate(members):
        if n >= 154:
            continue  # six cards were never added to the list
        joined = date(2025, 1, 1) + timedelta(days=rng.randint(0, 240) if n < 120 else rng.randint(250, 560))
        rows.append([card, d(joined), rng.choice(["Al Majaz", "Al Nahda", "Muwaileh", "Al Khan"])])
    rows.append(list(rows[10]))
    return rows


def write(name, header, rows, encoding="utf-8"):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="", encoding=encoding) as f:
        csv.writer(f).writerows([header, *rows])
    print(f"{name}: {len(rows)} rows")


def main():
    sales, units, members = make_sales()
    text, mess = messy_sales(sales)
    write("FAKE_till_export.csv", ["Bill No", "Date & Time", "SKU", "Product", "Qty", "Price (incl VAT)",
                                   "Member Card", "Till"], text, encoding="cp1252")  # an older Excel file
    write("FAKE_product_costs.csv", ["SKU", "Description", "Group", "Cost (AED)", "Valid from"], make_costs(),
          encoding="cp1252")
    write("FAKE_bills.csv", ["Paid on", "What for", "AED", "Day or month"], make_bills())
    write("FAKE_stock_book.csv", ["Counted on", "Item", "Start", "In", "Used", "Binned", "End", "Cost each"],
          make_stock(units))
    write("FAKE_rota.csv", ["Day", "Staff no", "Job", "In", "Out", "Cost per hour"], make_rota())
    write("FAKE_member_cards.csv", ["Card", "Joined", "Area"], make_members(members))
    print("Mess added to the till export:", dict(mess))


if __name__ == "__main__":
    main()
