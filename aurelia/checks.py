"""Missing-data checks. These run before any calculation.

Stop    = cannot continue
Warning = continues, and the warning follows the results
Note    = worth knowing

Bad rows are set aside and listed. They are never quietly fixed or filled in.
"""

import math
from dataclasses import dataclass, field
from datetime import date

import pandas as pd

from aurelia.calculate import stock_difference
from aurelia.load import COLUMNS

FILE_NAMES = {"sales": "sales.csv", "item_costs": "item_costs.csv", "expenses": "expenses.csv",
              "inventory": "inventory.csv", "customers": "customers.csv", "staff_shifts": "staff_shifts.csv"}

# Expense categories with these words are already counted in staff_shifts.csv or item_costs.csv
WAGES = r"wage|salar|payroll|staff cost"
INGREDIENTS = r"ingredient"
NOTHING = r"[^\s\S]"  # matches no text at all
# Stock bought for sale: item_costs.csv already counts it, one sale at a time. Tools and machines are not stock.
STOCK_BOUGHT = (r"^(?!.*(?:equip|machine|furnit|vehicle|software|comput|uniform|clean))"
                r".*(?:purchas|wholesale|cost of goods|cogs)")
# Counted as expenses, but they may partly be ingredients that item cost already has
MAY_OVERLAP = r"suppl|top.?up"
STOCK_TOLERANCE = 0.01  # a smaller difference is only rounding
LONGEST_SHIFT_HOURS = 16
NUMBER_COLUMNS = ("quantity", "unit_price_aed", "unit_cost_aed", "amount_aed", "opening_qty", "received_qty",
                  "used_qty", "wasted_qty", "closing_qty", "hourly_cost_aed")
THOUSANDS = r"^-?\d{1,3}(?:,\d{3})+(?:\.\d+)?$"  # 2,400.00
DECIMAL_COMMA = r"^-?\d+,\d{1,2}$"  # 10,50
CLOCK = r"^(?P<h>\d{1,2}):(?P<m>\d{2})(?::\d{2})?$"

ISO_DATE = r"^(?P<y>\d{4})-(?P<m>\d{1,2})-(?P<d>\d{1,2})(?:[ T](?P<t>\d{1,2}:\d{2}(?::\d{2})?))?$"
LOCAL_DATE = r"^(?P<a>\d{1,2})[/.-](?P<b>\d{1,2})[/.-](?P<y>\d{4})(?: (?P<t>\d{1,2}:\d{2}(?::\d{2})?))?$"


@dataclass
class Issue:
    level: str  # "Stop", "Warning" or "Note"
    message: str


@dataclass
class Result:
    clean: pd.DataFrame = field(default_factory=pd.DataFrame)
    rejected: pd.DataFrame = field(default_factory=pd.DataFrame)
    issues: list = field(default_factory=list)
    needs_date_order: bool = False
    # Dates of rows that were set aside and so are missing from the totals. NaT = date unreadable.
    lost: pd.Series = field(default_factory=lambda: pd.Series(dtype="datetime64[ns]"))

    @property
    def can_continue(self):
        return not any(i.level == "Stop" for i in self.issues)


def parse_dates(text, day_first=None):
    """Return (dates, needs_date_order). Unreadable dates become empty (NaT).

    day_first is only used when a date such as 03/04/2026 could be read two ways.
    """
    iso = text.str.extract(ISO_DATE)
    local = text.str.extract(LOCAL_DATE)
    a = pd.to_numeric(local["a"])
    b = pd.to_numeric(local["b"])

    two_way = ((a <= 12) & (b <= 12) & (a != b)).any()
    proves_day_first = (a > 12).any()
    proves_month_first = (b > 12).any()
    if two_way and proves_day_first == proves_month_first:
        if day_first is None:
            return None, True
    elif proves_day_first != proves_month_first:
        day_first = bool(proves_day_first)
    elif day_first is None:
        day_first = bool(proves_day_first)

    day, month = (a, b) if day_first else (b, a)
    parts = pd.DataFrame({
        "year": pd.to_numeric(iso["y"]).fillna(pd.to_numeric(local["y"])),
        "month": pd.to_numeric(iso["m"]).fillna(month),
        "day": pd.to_numeric(iso["d"]).fillna(day),
    })
    dates = pd.to_datetime(parts, errors="coerce")
    clock = iso["t"].fillna(local["t"]).fillna("00:00")
    clock = clock.where(clock.str.count(":") == 2, clock + ":00")
    return dates + pd.to_timedelta(clock, errors="coerce"), False


def _numbers(text):
    values = pd.to_numeric(text, errors="coerce")
    return values.where(values.abs() != math.inf)


def _plural(count, word):
    return f"{count:,} {word}" + ("" if count == 1 else "s")


def _prepare(raw, mapping, kind):
    """Rename the matched columns. Returns (table, issues)."""
    name = FILE_NAMES[kind]
    issues = []
    missing = [c for c in COLUMNS[kind]["required"] if not mapping.get(c)]
    if missing:
        issues.append(Issue("Stop", f"{name}: required column missing: {', '.join(missing)}."))
    used = [source for source in mapping.values() if source]
    if len(used) != len(set(used)):
        issues.append(Issue("Stop", f"{name}: one column is matched to two different things."))
    if issues:
        return None, issues

    table = pd.DataFrame({new: raw[old].str.strip() for new, old in mapping.items() if old})
    table = table[(raw.apply(lambda col: col.str.strip()) != "").any(axis=1)]  # skip empty lines
    if table.empty:
        return None, [Issue("Stop", f"{name}: the file has column names but no rows.")]

    issues += _tidy(table, name)
    ignored = [c for c in raw.columns if c not in used]
    if ignored:
        issues.append(Issue("Note", f"{name}: columns not used: {', '.join(map(str, ignored))}."))
    return table, issues


def _tidy(table, name):
    """Two ways of writing that have only one meaning. Changes the table, and says so in a Note."""
    notes = []
    for column in table.columns.intersection(NUMBER_COLUMNS):
        text = table[column]
        commas = text.str.match(THOUSANDS)
        if commas.any() and not text.str.match(DECIMAL_COMMA).any():  # with 10,50 in it, 2,400 could mean 2.4
            table[column] = text.mask(commas, text.str.replace(",", ""))
            one = commas.idxmax()
            are = "is" if commas.sum() == 1 else "are"
            notes.append(Issue("Note", f"{name}: {_plural(int(commas.sum()), 'number')} written with a comma, such as "
                                       f"{text[one]}, {are} read as {table[column][one]} ({column})."))
    if "product_id" in table:
        codes = table["product_id"]
        capitals = codes.str.upper()
        small = codes != capitals
        if small.any():
            table["product_id"] = capitals
            one = small.idxmax()
            notes.append(Issue("Note", f"{name}: product codes in small letters, such as {codes[one]}, are read as "
                                       f"{capitals[one]} ({_plural(int(small.sum()), 'row')})."))
    return notes


class _SetAside:
    """Collects bad rows. Each row keeps the first reason found."""

    def __init__(self, table, name):
        self.table = table
        self.name = name
        self.reason = pd.Series("", index=table.index)
        self.issues = []
        self.why = {}  # what to say about each reason
        self.harmless = set()  # reasons that leave nothing out of the totals

    def add(self, bad, reason, summary, level="Warning", harmless=False):
        new = bad & (self.reason == "")
        if harmless:
            self.harmless.add(reason)
        if new.any():
            self.reason[new] = reason
            self.why[reason] = summary
            count = int(new.sum())
            self.issues.append(Issue(level, f"{self.name}: {_plural(count, 'row')} set aside, {summary}."))

    def nothing_left(self):
        """What to say when every row was set aside: that it happened, and the most common reason."""
        counts = self.reason[self.reason != ""].value_counts()
        why = f" {_plural(int(counts.iloc[0]), 'row')} set aside, {self.why[counts.index[0]]}." if len(counts) else ""
        return Issue("Stop", f"{self.name}: no usable rows are left.{why}")

    def lost(self, dates):
        """The dates of the rows whose figures are now missing from the totals."""
        return dates[(self.reason != "") & ~self.reason.isin(self.harmless)].dt.normalize()

    def split(self):
        bad = self.reason != ""
        rejected = self.table[bad].copy()
        rejected.insert(0, "reason", self.reason[bad])
        rejected.insert(0, "line", rejected.index + 2)  # line number as Excel shows it
        return ~bad, rejected.reset_index(drop=True)


def check_sales(raw, mapping, day_first=None, today=None):
    today = today or date.today()
    table, issues = _prepare(raw, mapping, "sales")
    if table is None:
        return Result(issues=issues)

    sold_at, needs_order = parse_dates(table["sold_at"], day_first)
    if needs_order:
        issues.append(Issue("Stop", "sales.csv: dates such as 03/04/2026 can be read two ways. "
                                    "Say which comes first."))
        return Result(issues=issues, needs_date_order=True)
    quantity = _numbers(table["quantity"])
    price = _numbers(table["unit_price_aed"])

    aside = _SetAside(table, "sales.csv")
    required = COLUMNS["sales"]["required"]
    aside.add((table[required] == "").any(axis=1), "blank cell", "because of a blank cell")
    aside.add(sold_at.isna(), "unreadable date", "because the date could not be read")
    aside.add(sold_at.dt.normalize() > pd.Timestamp(today), "date in the future",
              "because the date is in the future")
    aside.add(quantity.isna(), "quantity is not a number", "because the quantity is not a number")
    aside.add(quantity == 0, "quantity is zero", "because the quantity is zero")
    aside.add(price.isna(), "price is not a number", "because the price is not a number")
    aside.add(price < 0, "negative price", "because the price is negative")
    aside.add(table.duplicated(), "repeated row", "as repeated rows (the first copy is kept)")

    good, rejected = aside.split()
    issues += aside.issues
    clean = table[good].copy()
    if clean.empty:
        issues.append(aside.nothing_left())
        return Result(rejected=rejected, issues=issues)
    clean["sold_at"] = sold_at[good]
    whole = (quantity[good] % 1 == 0).all()  # some shops sell 1.5 kg or 2.5 metres
    clean["quantity"] = quantity[good].astype(int if whole else float)
    clean["unit_price_aed"] = price[good].astype(float)

    sold_days = clean["sold_at"].dt.normalize()
    quiet = pd.date_range(sold_days.min(), sold_days.max()).difference(sold_days)
    weekly = [d for d in range(7) if not (sold_days.dt.day_of_week == d).any() and (quiet.day_of_week == d).sum() >= 4]
    for d in weekly:
        closed = quiet[quiet.day_of_week == d]
        issues.append(Issue("Warning", f"sales.csv: no sales on any {closed[0]:%A} ({_plural(len(closed), 'day')}), so "
                                       "it looks like a weekly closing day. If you were open, those sales are missing."))
    quiet = quiet[~quiet.day_of_week.isin(weekly)]
    if len(quiet):
        listed = ", ".join(d.strftime("%Y-%m-%d") for d in quiet[:10])
        if len(quiet) > 10:
            listed += f" and {len(quiet) - 10:,} more"
        issues.append(Issue("Warning", f"sales.csv: {_plural(len(quiet), 'day')} with no sales: {listed}."))
    refunds = int((clean["quantity"] < 0).sum())
    if refunds:
        issues.append(Issue("Note", f"sales.csv: {_plural(refunds, 'row')} with a negative quantity, "
                                    "treated as a refund."))
    if "customer_id" not in clean:
        issues.append(Issue("Note", "sales.csv: no customer_id column, so loyalty members cannot be followed."))
    else:
        blank = int((clean["customer_id"] == "").sum())
        if blank:
            issues.append(Issue("Note", f"sales.csv: {_plural(blank, 'row')} with no customer id "
                                        "(people without a loyalty card)."))
    return Result(clean.reset_index(drop=True), rejected, issues)


def check_item_costs(raw, mapping, day_first=None, today=None):
    table, issues = _prepare(raw, mapping, "item_costs")
    if table is None:
        return Result(issues=issues)

    starts, needs_order = parse_dates(table["effective_from"], day_first)
    if needs_order:
        issues.append(Issue("Stop", "item_costs.csv: dates such as 03/04/2026 can be read two ways. "
                                    "Say which comes first."))
        return Result(issues=issues, needs_date_order=True)
    cost = _numbers(table["unit_cost_aed"])

    aside = _SetAside(table, "item_costs.csv")
    required = ["product_id", "unit_cost_aed", "effective_from"]
    aside.add((table[required] == "").any(axis=1), "blank cell", "because of a blank cell")
    aside.add(starts.isna(), "unreadable date", "because the date could not be read")
    aside.add(cost.isna(), "cost is not a number", "because the cost is not a number")
    aside.add(cost <= 0, "cost is zero or negative", "because the cost is zero or negative")
    aside.add(table.duplicated(), "repeated row", "as repeated rows (the first copy is kept)")
    usable = aside.reason == ""
    keys = pd.DataFrame({"product": table["product_id"], "start": starts})[usable]
    clash = keys.duplicated(keep=False).reindex(table.index, fill_value=False)
    aside.add(clash, "two different costs for the same date",
              "because one product has different costs for the same date")

    good, rejected = aside.split()
    issues += aside.issues
    clean = table[good].copy()
    if clean.empty:
        issues.append(aside.nothing_left())
        return Result(rejected=rejected, issues=issues)
    clean["effective_from"] = starts[good]
    clean["unit_cost_aed"] = cost[good].astype(float)
    unnamed = int(((clean["product_name"] == "") | (clean["category"] == "")).sum())
    if unnamed:
        issues.append(Issue("Warning", f"item_costs.csv: {_plural(unnamed, 'row')} with a blank "
                                       "product name or category."))
    return Result(clean.reset_index(drop=True), rejected, issues)


def check_together(sales, costs):
    """Which sales have no cost in force? Returns (issues, percent of sales with a cost)."""
    first_cost = costs.groupby("product_id")["effective_from"].min()
    covered = sales["sold_at"].dt.normalize() >= sales["product_id"].map(first_cost).dt.normalize()
    value = (sales["quantity"] * sales["unit_price_aed"]).abs()
    if covered.all():
        return [], 100.0
    share = 100 * value[covered].sum() / value.sum() if value.sum() else 0.0
    share = math.floor(share * 10) / 10  # never round 99.99 up to 100
    names = sorted(sales.loc[~covered, "product_id"].unique())
    products = ", ".join(names[:15]) + (f" and {len(names) - 15:,} more" if len(names) > 15 else "")
    message = (f"No cost in force for some sales of: {products}. Profit will cover only "
               f"{share:.1f}% of sales. A missing cost is never treated as zero.")
    return [Issue("Warning", message)], share


# ---- The four files added in step 6 ----

def _start(raw, mapping, kind, date_column, day_first):
    """The matched table and its dates. Returns (table, dates, result); result is set when it must stop."""
    table, issues = _prepare(raw, mapping, kind)
    if table is None:
        return None, None, Result(issues=issues)
    dates, needs_order = parse_dates(table[date_column], day_first)
    if needs_order:
        issues.append(Issue("Stop", f"{FILE_NAMES[kind]}: dates such as 03/04/2026 can be read two ways. "
                                    "Say which comes first."))
        return None, None, Result(issues=issues, needs_date_order=True)
    return table, dates, Result(issues=issues)


def _common(aside, table, required, dates, today):
    aside.add((table[required] == "").any(axis=1), "blank cell", "because of a blank cell")
    aside.add(dates.isna(), "unreadable date", "because the date could not be read")
    aside.add(dates.dt.normalize() > pd.Timestamp(today or date.today()), "date in the future",
              "because the date is in the future")


def _finish(result, table, aside, dates):
    """Set the bad rows aside. Returns a mask of good rows, or None when none are left."""
    result.lost = aside.lost(dates)
    good, result.rejected = aside.split()
    result.issues += aside.issues
    if not good.any():
        result.issues.append(aside.nothing_left())
        return None
    return good


def check_expenses(raw, mapping, day_first=None, today=None, wages_here=False, stock_here=False):
    """wages_here and stock_here: no other file has the wages, or the cost of what is sold, so count them here."""
    table, dates, result = _start(raw, mapping, "expenses", "expense_date", day_first)
    if table is None:
        return result
    amount = _numbers(table["amount_aed"])
    covers = table["covers"].str.lower()
    counted = [words for words, here in ((WAGES, wages_here), (INGREDIENTS, stock_here)) if not here]
    elsewhere = table["category"].str.lower().str.contains("|".join(counted) or NOTHING, regex=True)

    aside = _SetAside(table, "expenses.csv")
    _common(aside, table, COLUMNS["expenses"]["required"], dates, today)
    aside.add(table.duplicated(), "repeated row", "as repeated rows (the first copy is kept)", harmless=True)
    aside.add(elsewhere, "wages or ingredients",
              "because wages and the cost of what you sell are counted in staff_shifts.csv and item_costs.csv", harmless=True)
    bought = table["category"].str.lower().str.contains(NOTHING if stock_here else STOCK_BOUGHT, regex=True)
    names = ", ".join(f"'{name}'" for name in sorted(table.loc[bought & ~elsewhere, "category"].unique()))
    aside.add(bought, "stock bought for sale",
              f"because {names} looks like stock bought to sell, which item_costs.csv already counts. If it is something "
              "else, rename the category", harmless=True)
    aside.add(amount.isna(), "amount is not a number", "because the amount is not a number")
    aside.add(amount < 0, "negative amount", "because the amount is negative")
    aside.add(~covers.isin(["day", "month"]), "covers must be day or month",
              "because 'covers' is not day or month")

    good = _finish(result, table, aside, dates)
    if good is None:
        return result
    clean = table[good].copy()
    clean["expense_date"] = dates[good].dt.normalize()
    clean["amount_aed"] = amount[good].astype(float)
    clean["covers"] = covers[good]
    result.clean = clean.reset_index(drop=True)
    overlap = clean.loc[clean["category"].str.lower().str.contains(MAY_OVERLAP, regex=True), "category"]
    if len(overlap):
        names = ", ".join(f"'{name}'" for name in sorted(overlap.unique()))
        result.issues.append(Issue("Note", f"expenses.csv: {names} is counted as an expense. It may partly be "
                                           "ingredients already counted in item cost, so operating profit may "
                                           "be a little low."))
    return result


def check_inventory(raw, mapping, day_first=None, today=None):
    table, dates, result = _start(raw, mapping, "inventory", "count_date", day_first)
    if table is None:
        return result
    amounts = ["opening_qty", "received_qty", "used_qty", "wasted_qty", "closing_qty", "unit_cost_aed"]
    numbers = pd.DataFrame({c: _numbers(table[c]) for c in amounts})

    aside = _SetAside(table, "inventory.csv")
    _common(aside, table, COLUMNS["inventory"]["required"], dates, today)
    aside.add(table.duplicated(), "repeated row", "as repeated rows (the first copy is kept)", harmless=True)
    aside.add(numbers.isna().any(axis=1), "not a number", "because a quantity or cost is not a number")
    aside.add((numbers < 0).any(axis=1), "negative number", "because a quantity or cost is negative")
    aside.add(numbers["unit_cost_aed"] == 0, "cost is zero", "because the cost is zero")
    usable = aside.reason == ""
    keys = pd.DataFrame({"item": table["stock_item"], "day": dates.dt.normalize()})[usable]
    clash = keys.duplicated(keep=False).reindex(table.index, fill_value=False)
    aside.add(clash, "two different counts for the same day",
              "because one item has two different counts for the same day")

    good = _finish(result, table, aside, dates)
    if good is None:
        return result
    clean = table[good].copy()
    clean["count_date"] = dates[good].dt.normalize()
    clean[amounts] = numbers[good].astype(float)
    result.clean = clean.reset_index(drop=True)

    wrong = int((stock_difference(result.clean).abs() > STOCK_TOLERANCE).sum())
    if wrong:
        result.issues.append(Issue("Warning", f"inventory.csv: {_plural(wrong, 'row')} where opening + received "
                                              "- used - wasted does not equal closing. They are kept."))
    return result


def check_customers(raw, mapping, day_first=None, today=None):
    table, dates, result = _start(raw, mapping, "customers", "joined_on", day_first)
    if table is None:
        return result
    aside = _SetAside(table, "customers.csv")
    _common(aside, table, COLUMNS["customers"]["required"], dates, today)
    aside.add(table["customer_id"].duplicated(), "repeated member", "as repeated members (the first is kept)",
              harmless=True)

    good = _finish(result, table, aside, dates)
    if good is None:
        return result
    clean = table[good].copy()
    clean["joined_on"] = dates[good].dt.normalize()
    result.clean = clean.reset_index(drop=True)
    return result


def _clock(text, allow_24=False):
    """Minutes after midnight, or empty when the time is not a real time."""
    parts = text.str.extract(CLOCK)
    hours, minutes = pd.to_numeric(parts["h"]), pd.to_numeric(parts["m"])
    total = hours * 60 + minutes
    real = (hours <= 23) & (minutes <= 59)
    if allow_24:
        real |= total == 24 * 60
    return total.where(real)


def check_staff_shifts(raw, mapping, day_first=None, today=None):
    table, dates, result = _start(raw, mapping, "staff_shifts", "shift_date", day_first)
    if table is None:
        return result
    day = dates.dt.normalize()
    start, end = _clock(table["start_time"]), _clock(table["end_time"], allow_24=True)
    cost = _numbers(table["hourly_cost_aed"])
    overnight = end < start
    length = (end - start).where(~overnight, end - start + 24 * 60)
    began = day + pd.to_timedelta(start, unit="min")
    ended = began + pd.to_timedelta(length, unit="min")

    aside = _SetAside(table, "staff_shifts.csv")
    _common(aside, table, COLUMNS["staff_shifts"]["required"], dates, today)
    aside.add(table.duplicated(), "repeated row", "as repeated rows (the first copy is kept)", harmless=True)
    aside.add(start.isna() | end.isna(), "impossible time", "because a time is not a real time")
    aside.add(length == 0, "starts and ends at the same time", "because start and end are the same")
    aside.add(length > LONGEST_SHIFT_HOURS * 60, "longer than 16 hours",
              f"because the shift is longer than {LONGEST_SHIFT_HOURS} hours")
    aside.add(cost.isna() | (cost <= 0), "hourly cost is not above zero",
              "because the hourly cost is not a number above zero")
    # One person cannot be on two shifts at once. The earlier one is kept.
    usable = pd.DataFrame({"who": table["staff_id"], "began": began, "ended": ended})[aside.reason == ""]
    usable = usable.sort_values(["who", "began"], kind="stable")
    busy_until = usable.groupby("who")["ended"].transform(lambda s: s.cummax().shift())
    overlap = (usable["began"] < busy_until).reindex(table.index, fill_value=False)
    aside.add(overlap, "overlaps another shift", "because it overlaps another shift of the same person")

    good = _finish(result, table, aside, dates)
    if good is None:
        return result
    clean = table[good].copy()
    clean["shift_date"] = day[good]
    clean["started_at"], clean["ended_at"] = began[good], ended[good]
    clean["hours"] = length[good] / 60
    clean["hourly_cost_aed"] = cost[good].astype(float)
    result.clean = clean.reset_index(drop=True)
    nights = int((overnight & good).sum())
    if nights:
        result.issues.append(Issue("Note", f"staff_shifts.csv: {_plural(nights, 'shift')} ending after midnight, "
                                           "counted on the day they started."))
    return result


def check_members(sales, customers):
    """Customer ids on receipts that customers.csv does not list. Returns issues."""
    if "customer_id" not in sales:
        return []
    ids = set(sales["customer_id"].unique()) - {""}
    unknown = ids - set(customers["customer_id"].unique())
    if not unknown:
        return []
    return [Issue("Warning", f"sales.csv: {_plural(len(unknown), 'customer id')} not listed in customers.csv. "
                             "They are not counted as members.")]


def all_issues(sales, costs, others):
    """Every message about the files given. sales must be usable. Any other file may be None."""
    issues = list(sales.issues)
    if costs and costs.can_continue:
        issues += costs.issues + check_together(sales.clean, costs.clean)[0]
    for result in others.values():
        if result:
            issues += result.issues
    members = others.get("customers")
    if members and members.can_continue:
        issues += check_members(sales.clean, members.clean)
    return issues


CHECKS = {"sales": check_sales, "item_costs": check_item_costs, "expenses": check_expenses,
          "inventory": check_inventory, "customers": check_customers, "staff_shifts": check_staff_shifts}
