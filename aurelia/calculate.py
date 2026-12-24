"""Every financial figure in AURELIA is calculated here, and nowhere else.

Net sales    = quantity x price / 1.05    (removes 5% VAT)
Item cost    = quantity x the cost in force on the sale date
Gross profit = net sales - item cost      (before rent, wages and other expenses)
Margin       = gross profit / net sales x 100

A refund takes back the sale but not the item cost: a refunded coffee was still made.
A sale with no cost is left out of item cost, gross profit and margin. It never counts as
zero cost. An empty figure (NaN) means "cannot be calculated", which is not the same as zero.
Nothing is rounded here. Rounding happens only when a figure is shown.
"""

import pandas as pd

DEFAULT_VAT_PERCENT = 5


def line_figures(sales, costs, vat_percent=DEFAULT_VAT_PERCENT):
    """Add the figures to every sale. Takes the clean tables from checks.py.

    costs may be None when there is no cost file. Then every cost and profit is empty.
    """
    is_number = isinstance(vat_percent, (int, float)) and not isinstance(vat_percent, bool)
    if not is_number or not 0 <= vat_percent < 100:
        raise ValueError(f"The VAT rate must be a number from 0 to 99, not {vat_percent!r}.")

    lines = sales.copy()
    paid = lines["quantity"] * lines["unit_price_aed"]
    lines["net_sales"] = paid / (1 + vat_percent / 100)
    lines["vat"] = paid - lines["net_sales"]
    lines["unit_cost_aed"] = float("nan") if costs is None else _cost_in_force(sales, costs)
    made = lines["quantity"].clip(lower=0)  # a refund (negative quantity) makes nothing new
    lines["item_cost"] = made * lines["unit_cost_aed"]
    lines["gross_profit"] = lines["net_sales"] - lines["item_cost"]
    return lines


def total(lines):
    """One set of figures for all the rows given."""
    return _figures(_amounts(lines).sum(min_count=1).to_frame().T).iloc[0]


def by_product(lines):
    return _figures(_amounts(lines).groupby(lines["product_id"]).sum(min_count=1))


def by_day(lines):
    """Days with no sales have no row."""
    day = lines["sold_at"].dt.normalize().rename("day")
    return _figures(_amounts(lines).groupby(day).sum(min_count=1))


def by_month(lines):
    """Each month is labelled with its first day."""
    month = lines["sold_at"].dt.to_period("M").dt.to_timestamp().rename("month")
    return _figures(_amounts(lines).groupby(month).sum(min_count=1))


# ---- Figures for the findings (step 5) ----

DAYS_IN_MONTH = 365 / 12  # an average month, about 30.4 days


def full_day_table(lines):
    """by_day, plus the number of receipts and items. Days with no sales have no row."""
    bought = lines[lines["quantity"] > 0]  # a refund is not a visit
    day = bought["sold_at"].dt.normalize().rename("day")
    table = by_day(lines)
    table["receipts"] = bought.groupby(day)["receipt_id"].nunique()
    table["items"] = bought.groupby(day)["quantity"].sum()
    return table.fillna({"receipts": 0, "items": 0})


def by_weekday(lines):
    """The average day for each weekday (0 = Monday). Days with no sales are not counted as 0."""
    table = full_day_table(lines)[["net_sales", "gross_profit", "receipts", "items"]]
    return table.groupby(table.index.day_of_week.rename("weekday")).mean()


def average_day(lines):
    """One average day in which every weekday counts the same.

    Without this, a month with five Saturdays would look better than a month with four.
    """
    day = by_weekday(lines).mean()
    some = day["receipts"] > 0
    day["spend_per_receipt"] = day["net_sales"] / day["receipts"] if some else float("nan")
    day["items_per_receipt"] = day["items"] / day["receipts"] if some else float("nan")
    return day


def by_hour(lines):
    """Net sales for each day (row) and hour (column). 0 when a day with sales had none that hour."""
    day = lines["sold_at"].dt.normalize().rename("day")
    hour = lines["sold_at"].dt.hour.rename("hour")
    return lines.groupby([day, hour])["net_sales"].sum().unstack(fill_value=0.0)


def items_made(lines):
    """Items sold for each product. Refunds are not subtracted: the item was still made."""
    return lines["quantity"].clip(lower=0).groupby(lines["product_id"]).sum()


def price_per_item(lines):
    """The average price paid for one item, without VAT. Refunds are left out."""
    bought = lines[lines["quantity"] > 0]
    return bought["net_sales"].sum() / bought["quantity"].sum()


def per_month(amount, days):
    """Turn an amount over some calendar days into an amount for an average month."""
    return amount / days * DAYS_IN_MONTH


def open_days_per_month(weekdays):
    """Days open in an average month, for a business open on this many weekdays."""
    return weekdays / 7 * DAYS_IN_MONTH


def change_pct(before, now):
    """The change from before to now, in percent. Empty when there is nothing to compare with."""
    return 100 * (now - before) / before if before > 0 else float("nan")


# The five "AED per month" formulas. Each one belongs to one check in findings.py.

def missing_margin_per_month(figures, target_pct, days):
    """Check 1: the profit missing to reach the target margin on the same sales."""
    return per_month(figures["costed_net_sales"] * target_pct / 100 - figures["gross_profit"], days)


def profit_fall_per_month(day_before, day_now, weekdays):
    """Check 2: the fall in gross profit on an average day, times the days open in a month."""
    return (day_before["gross_profit"] - day_now["gross_profit"]) * open_days_per_month(weekdays)


def cost_rise_per_month(cost_rise, price_rise, items, days):
    """Check 3: the part of the cost rise not covered by a price rise, times items made in a month.

    A price cut is not blamed on the cost, so it counts as a price rise of 0.
    """
    return (cost_rise - max(price_rise, 0)) * per_month(items, days)


def spend_fall_per_month(day_before, day_now, weekdays):
    """Check 4, in net sales: the fall in spending per receipt, times the receipts in a month."""
    fall = day_before["spend_per_receipt"] - day_now["spend_per_receipt"]
    return fall * day_now["receipts"] * open_days_per_month(weekdays)


def weak_day_per_month(usual, weak):
    """Check 5, in net sales: the gap on one weekday, times how often it comes in a month."""
    return (usual - weak) * open_days_per_month(1)


def profit_share(net_sales, margin_pct):
    """About how much gross profit some net sales bring, at the given margin."""
    return net_sales * margin_pct / 100


def _cost_in_force(sales, costs):
    """For each sale, the newest cost that started on or before the sale date, or empty."""
    left = pd.DataFrame({"product_id": sales["product_id"], "day": sales["sold_at"].dt.normalize(),
                         "row": sales.index}).sort_values("day")
    right = costs.sort_values("effective_from")
    right = pd.DataFrame({"product_id": right["product_id"],
                          "day": right["effective_from"].dt.normalize(),
                          "unit_cost_aed": right["unit_cost_aed"]})
    matched = pd.merge_asof(left, right, on="day", by="product_id")
    return matched.set_index("row")["unit_cost_aed"]


def _amounts(lines):
    """The columns that can be added up."""
    has_cost = lines["item_cost"].notna()
    size = lines["net_sales"].abs()  # refunds count as size too, so coverage stays within 0 to 100
    return pd.DataFrame({
        "net_sales": lines["net_sales"],
        "vat": lines["vat"],
        "costed_net_sales": lines["net_sales"].where(has_cost, 0.0),
        "item_cost": lines["item_cost"],
        "gross_profit": lines["gross_profit"],
        "size": size,
        "costed_size": size.where(has_cost, 0.0),
    })


def _figures(sums):
    """Add the percentages to a table of sums.

    min_count=1 in the sums above keeps cost and profit empty, not zero, when no sale has a cost.
    """
    figures = sums.drop(columns=["size", "costed_size"])
    sales_columns = ["net_sales", "vat", "costed_net_sales"]
    figures[sales_columns] = figures[sales_columns].fillna(0.0)  # no rows means no sales
    # Below half a fils there is nothing to divide by, only leftovers from computer rounding.
    sold = figures["costed_net_sales"].where(figures["costed_net_sales"] >= 0.005)
    figures["margin_pct"] = 100 * figures["gross_profit"] / sold
    figures["profit_covers_pct"] = 100 * sums["costed_size"] / sums["size"].where(sums["size"] >= 0.005)
    return figures
