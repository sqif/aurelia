"""The optional things an owner can add: other numbers by day, closed days, special days, a goal and a note.

Rule 2 matters most here: two things that move together are never called cause and effect.
"""

import pandas as pd

from aurelia import calculate, checks, match, overview

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
LEAST_DAYS = 40  # fewer shared days than this prove nothing
A_CODE = r"^[A-Za-z]{1,3}[-_]?\d+$"  # such as A0001: a name for something, not an amount
CLEAR_LINK = 0.35  # from 0 (no link) to 1 (always together)
FIELDS = (match.Field("day", "Date", "date", ()), match.Field("value", "The number to compare with sales", "number", ()),
          match.Field("value2", "A second number", "number", ()), match.Field("value3", "A third number", "number", ()))
DAILY = {"label": "Something else you track", "why": "Visitors, adverts, bookings, deliveries: any number with a date.",
         "needs": (("day",), ("value",)), "fields": FIELDS}


def guess_columns(table):
    """The first date column and up to three number columns. Empty when there is no date or no number."""
    filled = {c: v[v.str.strip() != ""].head(200) for c, v in table.items()}
    day = next((c for c, v in filled.items() if len(v) and match.tidy_dates(v).str.contains(match.A_DATE).mean() >= 0.8), None)
    numbers = [c for c, v in filled.items() if c != day and len(v) and match._number(match.tidy_numbers(v)).notna().mean() >= 0.9]
    numbers = [c for c in numbers if filled[c].str.strip().str.match(A_CODE).mean() < 0.5]
    numbers = [c for c in numbers if match._number(match.tidy_numbers(filled[c])).nunique() > 1][:3]
    found = {f.name: None for f in FIELDS}
    if day and numbers:
        found.update({"day": day, **dict(zip(("value", "value2", "value3"), numbers))})
    return found


def links(lines, daily, day_first=None):
    """daily: a list of (file name, table, mapping). Compares each number with the net sales of the same day."""
    sold = calculate.by_day(lines)["net_sales"]
    made = []
    for file, table, mapping in daily:
        if not mapping.get("day"):
            continue
        dates, unclear = checks.parse_dates(match.tidy_dates(table[mapping["day"]]), day_first)
        if unclear:
            raise match.DateOrder([file])
        for name in ("value", "value2", "value3"):
            if mapping.get(name):
                numbers = match._number(match.tidy_numbers(table[mapping[name]]))
                by_day = numbers.groupby(dates.dt.normalize()).sum(min_count=1).dropna()
                made.append({"file": file, "name": mapping[name], **_compare(sold, by_day, mapping[name])})
    return made


def _usual_removed(values):
    """How far each day was from what is usual for its weekday and its month, so a busy Friday or season is not a 'link'."""
    left = values - values.groupby(values.index.day_of_week).transform("mean")
    return left - left.groupby(left.index.to_period("M")).transform("mean")


def _compare(sold, other, name):
    both = pd.DataFrame({"sold": sold, "other": other}).dropna()
    result = {"days": len(both), "link": None, "bars": []}
    if len(both) < LEAST_DAYS:
        return {**result, "words": f"Not compared: only {len(both)} days are in both files, and {LEAST_DAYS} are needed."}
    if both["other"].nunique() < 3:
        return {**result, "words": "Not compared: this number hardly changes."}
    left = both.apply(_usual_removed)
    link = left["sold"].rank().corr(left["other"].rank())
    if pd.isna(link) or abs(link) < CLEAR_LINK:
        return {**result, "link": "none", "words": f"No clear link with sales in {len(both)} days."}
    rank = left["other"].rank(method="first")
    third = len(both) // 3
    low, high = both["sold"][rank <= third].mean(), both["sold"][rank > len(both) - third].mean()
    way = "higher" if link > 0 else "lower"
    return {**result, "link": way, "bars": [["Fewest or lowest", round(low, 2)], ["Most or highest", round(high, 2)]],
            "words": f"On days with more \"{name}\" than usual, sales were mostly {way}: {overview.unit()} {high:,.0f} against "
                     f"{low:,.0f} a day. They moved together in {len(both)} days. This does not prove that one causes the other."}


# ---- Typed instead of a file ----

def bills_table(bills, sales):
    """The monthly amounts an owner typed, as one row for each month of the sales."""
    first, last = sales["sold_at"].min().to_period("M"), sales["sold_at"].max().to_period("M")
    return pd.DataFrame([{"expense_date": f"{month}-01", "category": name, "amount_aed": repr(float(amount)), "covers": "month"}
                         for month in pd.period_range(first, last, freq="M") for name, amount in bills.items()])


def closed_days(issues, sales, closed):
    """The owner said which weekdays are closed, so quiet ones are expected. Sales on such a day are odd."""
    kept = []
    for issue in issues:
        day = next((d for d in closed if f"no sales on any {DAYS[d]}" in issue.message), None)
        if day is None:
            kept.append(issue)
    kept.append(checks.Issue("Note", f"You said you are closed on {' and '.join(DAYS[d] + 's' for d in closed)}."))
    busy = sales["sold_at"].dt.day_of_week
    for d in closed:
        if (busy == d).any():
            kept.append(checks.Issue("Warning", f"You said you are closed on {DAYS[d]}s, but the sales file has "
                                                f"{int((busy == d).sum()):,} rows on {DAYS[d]}s. They are counted."))
    return kept


def goal(lines, target):
    """The owner's goal for net sales in a month, next to the latest whole months."""
    if not target:
        return None
    months = calculate.by_month(lines)["net_sales"]
    first, last = lines["sold_at"].min(), lines["sold_at"].max()
    whole = [m for m in months.index if pd.Period(m, "M").start_time.date() >= first.date()
             and pd.Period(m, "M").end_time.date() <= last.date()][-3:]
    if not whole:
        return {"target": target, "now": None, "months": 0}
    return {"target": target, "now": round(float(months[whole].mean()), 2), "months": len(whole)}


def near(events, start, end):
    """The owner's special days that fall inside these dates, as sentences for 'Other explanations'."""
    return [f"You told AURELIA about \"{e['what']}\" ({_dates(e)}). It falls in the months compared here and may play a part."
            for e in events if pd.Timestamp(e["from"]) <= end and pd.Timestamp(e["to"]) >= start]


def _dates(event):
    a, b = pd.Timestamp(event["from"]), pd.Timestamp(event["to"])
    return f"{a.day} {a:%b %Y}" if a == b else f"{a.day} {a:%b %Y} to {b.day} {b:%b %Y}"
