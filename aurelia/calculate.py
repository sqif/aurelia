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
    """Add the figures to every sale. Takes the clean tables from checks.py."""
    is_number = isinstance(vat_percent, (int, float)) and not isinstance(vat_percent, bool)
    if not is_number or not 0 <= vat_percent < 100:
        raise ValueError(f"The VAT rate must be a number from 0 to 99, not {vat_percent!r}.")

    lines = sales.copy()
    paid = lines["quantity"] * lines["unit_price_aed"]
    lines["net_sales"] = paid / (1 + vat_percent / 100)
    lines["vat"] = paid - lines["net_sales"]
    lines["unit_cost_aed"] = _cost_in_force(sales, costs)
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
