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

from aurelia.load import COLUMNS

FILE_NAMES = {"sales": "sales.csv", "item_costs": "item_costs.csv"}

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

    ignored = [c for c in raw.columns if c not in used]
    if ignored:
        issues.append(Issue("Note", f"{name}: columns not used: {', '.join(map(str, ignored))}."))
    return table, issues


class _SetAside:
    """Collects bad rows. Each row keeps the first reason found."""

    def __init__(self, table, name):
        self.table = table
        self.name = name
        self.reason = pd.Series("", index=table.index)
        self.issues = []

    def add(self, bad, reason, summary, level="Warning"):
        new = bad & (self.reason == "")
        if new.any():
            self.reason[new] = reason
            count = int(new.sum())
            self.issues.append(Issue(level, f"{self.name}: {_plural(count, 'row')} set aside, {summary}."))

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
    aside.add((quantity == 0) | (quantity % 1 != 0), "quantity is zero or not whole",
              "because the quantity is zero or not a whole number")
    aside.add(price.isna(), "price is not a number", "because the price is not a number")
    aside.add(price < 0, "negative price", "because the price is negative")
    aside.add(table.duplicated(), "repeated row", "as repeated rows (the first copy is kept)")

    good, rejected = aside.split()
    issues += aside.issues
    clean = table[good].copy()
    if clean.empty:
        issues.append(Issue("Stop", "sales.csv: no usable rows are left."))
        return Result(rejected=rejected, issues=issues)
    clean["sold_at"] = sold_at[good]
    clean["quantity"] = quantity[good].astype(int)
    clean["unit_price_aed"] = price[good].astype(float)

    sold_days = clean["sold_at"].dt.normalize()
    quiet = pd.date_range(sold_days.min(), sold_days.max()).difference(sold_days)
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
        issues.append(Issue("Stop", "item_costs.csv: no usable rows are left."))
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
    products = ", ".join(sorted(sales.loc[~covered, "product_id"].unique()))
    message = (f"No cost in force for some sales of: {products}. Profit will cover only "
               f"{share:.1f}% of sales. A missing cost is never treated as zero.")
    return [Issue("Warning", message)], share
