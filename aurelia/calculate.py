"""Every financial figure in AURELIA is calculated here, and nowhere else.

Net sales    = quantity x price / 1.05    (removes 5% VAT)
Item cost    = quantity x the cost in force on the sale date
Gross profit = net sales - item cost      (before rent, wages and other expenses)
Margin       = gross profit / net sales x 100
Operating profit = gross profit - expenses - wages - wasted stock

A refund takes back the sale but not the item cost: a refunded coffee was still made.
A sale with no cost is left out of item cost, gross profit and margin. It never counts as
zero cost. An empty figure (NaN) means "cannot be calculated", which is not the same as zero.
Nothing is rounded here. Rounding happens only when a figure is shown.
"""

import math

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


def change(before, now):
    """The change from before to now. Above 0 means it went up."""
    return now - before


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


def fall_per_month(before, now, weekdays):
    """Check 2: the fall on an average day, times the days open in a month."""
    return (before - now) * open_days_per_month(weekdays)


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


def stock_difference(table):
    """What should be left in stock minus what was counted. Above 0 means stock is missing."""
    expected = table["opening_qty"] + table["received_qty"] - table["used_qty"] - table["wasted_qty"]
    return (expected - table["closing_qty"]).round(6)


def expenses_by_day(expenses):
    return expenses.groupby("expense_date")["amount_aed"].sum()


def staff_by_hour(shifts):
    """People on duty (person-hours) and their wages in each clock hour of each calendar day."""
    rows = []
    for start, end, rate in zip(shifts["started_at"], shifts["ended_at"], shifts["hourly_cost_aed"]):
        slot = start.floor("h")
        while slot < end:
            share = (min(end, slot + pd.Timedelta(hours=1)) - max(start, slot)) / pd.Timedelta(hours=1)
            rows.append((slot.normalize(), slot.hour, share, share * rate))
            slot += pd.Timedelta(hours=1)
    table = pd.DataFrame(rows, columns=["day", "hour", "people", "wages"])
    return table.groupby(["day", "hour"])[["people", "wages"]].sum()


def people_needed(sales, usual_sales_per_staff_hour, minimum):
    """Whole people needed for these sales in one hour, never fewer than the minimum."""
    return max(minimum, math.ceil(sales / usual_sales_per_staff_hour - 1e-9))


def spend_per_visit(lines):
    """Net sales per receipt, for the receipts given."""
    visits = len(lines[["receipt_id"]].assign(day=lines["sold_at"].dt.normalize()).drop_duplicates())
    return lines["net_sales"].sum() / visits if visits else float("nan")


def extra_expense_per_month(usual, high):
    """Check 6: the extra spent on one weekday, times how often it comes in a month."""
    return (high - usual) * open_days_per_month(1)


def extra_staff_per_month(extra_hours, hourly_cost):
    """Check 7: extra staff hours on one weekday at one hour, times how often it comes in a month."""
    return extra_hours * hourly_cost * open_days_per_month(1)


def waste_above_limit_per_month(waste_cost, out_cost, limit_pct, days):
    """Check 8: the cost of the waste beyond the allowed share of what went out."""
    return per_month(waste_cost - out_cost * limit_pct / 100, days)


def lost_visits_per_month(visits_before, visits_now, spend):
    """Check 9, in net sales: the visits regulars no longer make, times what one visit brings."""
    return (visits_before - visits_now) * spend


def profit_share(net_sales, margin_pct):
    """About how much gross profit some net sales bring, at the given margin."""
    return net_sales * margin_pct / 100


# ---- Running costs and operating profit (step 6) ----

COSTS = ("expenses", "wages", "waste")
LONGEST_COUNT_GAP_DAYS = 7  # a longer stretch with no stock count means waste is unknown


class RunningCosts:
    """Expenses, wages and wasted stock for every day from the first sale to the last.

    A day whose figure is unknown is empty, never 0. self.reasons says why, for each day.
    """

    def __init__(self, lines, expenses=None, inventory=None, shifts=None, none=()):
        """expenses, inventory and shifts are the results from checks.py, or None for no file.

        none names the costs the owner says the business does not have: those are a real 0.
        """
        sold = lines["sold_at"].dt.normalize()
        self.days = pd.date_range(sold.min(), sold.max(), name="day")
        self.sold_days = pd.DatetimeIndex(sold.unique()).sort_values()
        self.table = pd.DataFrame(0.0, index=self.days, columns=list(COSTS))
        self.reasons = []  # (cost column, reason, days it applies to)
        for column, result, name, fill in (("expenses", expenses, "expenses.csv", self._expenses),
                                           ("wages", shifts, "staff_shifts.csv", self._wages),
                                           ("waste", inventory, "inventory.csv", self._waste)):
            if column in none:
                continue
            if result is None or not result.can_continue:
                self._gap(column, f"{name} is missing", self.days)
                continue
            fill(result.clean)
            self._lost_rows(column, name, result.lost)
        uncosted = pd.DatetimeIndex(sold[lines["unit_cost_aed"].isna()].unique())
        if len(uncosted):
            self.reasons.append(("gross", "some sales have no item cost", uncosted))

    def _gap(self, column, reason, days):
        days = self.days.intersection(days)
        if len(days):
            self.table.loc[days, column] = float("nan")
            self.reasons.append((column, reason, days))

    def _months(self, months):
        return self.days[self.days.to_period("M").isin(months)]

    def _lost_rows(self, column, name, lost):
        if lost.isna().any():
            self._gap(column, f"{name}: a row with an unreadable date was set aside", self.days)
        lost = pd.DatetimeIndex(lost.dropna().unique())
        if column == "expenses":  # a lost bill can be a whole month's rent
            lost = self._months(lost.to_period("M"))
        self._gap(column, f"{name}: a bad row was set aside", lost)

    def _expenses(self, expenses):
        month = expenses["expense_date"].dt.to_period("M")
        daily = expenses[expenses["covers"] == "day"]
        self.table["expenses"] = (daily.groupby("expense_date")["amount_aed"].sum()
                                  .reindex(self.days, fill_value=0.0))
        bills = expenses[expenses["covers"] == "month"]
        monthly = bills.groupby(month[bills.index])["amount_aed"].sum()
        each_month = self.days.to_period("M")
        share = monthly.reindex(each_month, fill_value=0.0).to_numpy() / each_month.days_in_month
        self.table["expenses"] += share

        sold_months = self.sold_days.to_period("M").unique()
        for m in sold_months.difference(month.unique()):
            self._gap("expenses", "expenses.csv: no expenses at all", self._months([m]))
        for category, rows in bills.groupby("category"):
            missing = sold_months.intersection(month.unique()).difference(month[rows.index].unique())
            if len(missing):
                self._gap("expenses", f"expenses.csv: no {category} bill", self._months(missing))

    def _wages(self, shifts):
        pay = shifts["hours"] * shifts["hourly_cost_aed"]
        self.table["wages"] = pay.groupby(shifts["shift_date"]).sum().reindex(self.days, fill_value=0.0)
        self._gap("wages", "staff_shifts.csv: no shifts on a day with sales",
                  self.sold_days.difference(pd.DatetimeIndex(shifts["shift_date"].unique())))

    def _waste(self, inventory):
        value = inventory["wasted_qty"] * inventory["unit_cost_aed"]
        self.table["waste"] = value.groupby(inventory["count_date"]).sum().reindex(self.days, fill_value=0.0)
        missing = self.days.difference(pd.DatetimeIndex(inventory["count_date"].unique()))
        run = (missing.to_series().diff() != pd.Timedelta(days=1)).cumsum()
        long = [day for _, days in missing.to_series().groupby(run) if len(days) > LONGEST_COUNT_GAP_DAYS
                for day in days]
        self._gap("waste", "inventory.csv: no stock count for more than 7 days", pd.DatetimeIndex(long))

    def between(self, start, end):
        return self.table.loc[pd.Timestamp(start):pd.Timestamp(end)]

    def missing(self, start, end, only=None):
        """Why operating profit cannot be fully calculated in this date range. Empty when it can.

        only="wages" (or another cost) asks about that one cost instead.
        """
        found = {}
        for column, reason, days in self.reasons:
            if only and column != only:
                continue
            days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
            if len(days):
                found[reason] = found.get(reason, days[:0]).union(days)
        return list(found.items())


def operating(lines, costs, start, end):
    """The figures for all sales from start to end. lines must be every product's sales in that range.

    Any unknown part leaves that figure and operating profit empty, never 0.
    """
    days = costs.between(start, end)
    figures = days.sum(skipna=False)
    uncosted = lines["unit_cost_aed"].isna().any()
    figures["gross_profit"] = float("nan") if uncosted else lines["gross_profit"].sum()
    figures["net_sales"] = lines["net_sales"].sum()
    figures["item_cost"] = float("nan") if uncosted else lines["item_cost"].sum()
    figures["operating_profit"] = figures["gross_profit"] - figures[list(COSTS)].sum(skipna=False)
    return figures


def operating_by_month(lines, costs, start, end):
    """operating() for each month with a day in the range, labelled with its first day."""
    days = costs.between(start, end).index
    month_of_line = lines["sold_at"].dt.to_period("M")
    rows = {}
    for month, its_days in days.to_series().groupby(days.to_period("M")):
        rows[month.start_time] = operating(lines[month_of_line == month], costs, its_days.iloc[0],
                                           its_days.iloc[-1])
    return pd.DataFrame(rows).T.rename_axis("month")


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
