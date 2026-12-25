"""Filtering and formatting for the screens. All maths stays in calculate.py."""

import math
from contextvars import ContextVar
from dataclasses import dataclass

import pandas as pd

from aurelia import calculate

DASH = "—"  # shown when a figure cannot be calculated
CURRENCY = ContextVar("currency", default="AED")  # each analysis can set its own


def unit():
    """The currency to write beside an amount. Names in the code such as aed_per_month mean "money"."""
    return CURRENCY.get()


@dataclass
class View:
    """Every figure on the screen, for one set of filters."""

    rows: int
    total: pd.Series
    months: pd.DataFrame
    products: pd.DataFrame
    days: pd.DataFrame
    # Operating profit. All None when there are no running costs or only some products are picked.
    operating: pd.Series | None = None
    operating_months: pd.DataFrame | None = None
    missing: list | None = None  # why operating profit is incomplete


def figures(lines, start, end, products, running=None):
    """Filter the sales lines (no products picked means all), then ask calculate.py."""
    day = lines["sold_at"].dt.normalize()
    keep = day.between(pd.Timestamp(start), pd.Timestamp(end))
    if products:
        keep &= lines["product_id"].isin(products)
    rows = lines[keep]
    view = View(len(rows), calculate.total(rows), calculate.by_month(rows),
                calculate.by_product(rows), calculate.by_day(rows))
    if running is not None and not products:  # running costs cannot be split between products
        view.operating = calculate.operating(rows, running, start, end)
        view.operating_months = calculate.operating_by_month(rows, running, start, end)
        view.missing = running.missing(start, end)
    return view


def gap(reason, days):
    """One reason operating profit is incomplete, with the dates it applies to."""
    listed = ", ".join(f"{d.day} {d:%b %Y}" for d in days[:3])
    if len(days) > 3:
        listed += f" and {len(days) - 3:,} more days"
    return f"{reason} ({listed})."


def product_names(lines, costs):
    """Product id to its newest name. A product with no cost has only its id."""
    newest = costs[costs["product_name"] != ""].sort_values("effective_from")
    newest = newest.groupby("product_id")["product_name"].last().to_dict()
    names = {i: newest.get(i, i) for i in sorted(lines["product_id"].unique())}
    shared = pd.Series(names).duplicated(keep=False)
    return {i: f"{name} ({i})" if shared[i] else name for i, name in names.items()}


def money(value):
    return DASH if pd.isna(value) else f"{unit()} {value:,.2f}"


def percent(value):
    return DASH if pd.isna(value) else f"{value:.1f}%"


def number(value, name=""):
    """A figure in an evidence table or chart. Its name says what kind of figure it is."""
    if pd.isna(value):
        return DASH
    if name.endswith("(%)"):
        return percent(value)
    whole = float(value).is_integer() and f"({unit()}" not in name
    return f"{value:,.0f}" if whole else f"{value:,.2f}"


def coverage_note(covers_pct):
    """A sentence when some sales have no cost, otherwise None."""
    if pd.isna(covers_pct) or covers_pct >= 100 - 1e-9:
        return None
    shown = math.floor(covers_pct * 10) / 10  # never round 99.99 up to 100
    return (f"Gross profit and margin cover only {shown:.1f}% of sales. The rest has no item cost, "
            "and a missing cost is never treated as zero.")
