"""Checks 1 to 9: they look for problems, show the evidence and rank them.

Every AED figure comes from calculate.py. This file only compares figures with fixed rules.
Checks compare like with like: whole months only, and days with no sales are never counted as 0.
AURELIA sees what happened together. It cannot prove why, so reasons are always "not proven".
"""

import math
from dataclasses import dataclass, field

import pandas as pd

from aurelia import calculate, checks, overview
from aurelia.overview import unit

# ---- The rules. The first two are the owner's choices, the rest are explained in PROGRESS.md ----
LOW_MARGIN_PCT = 50  # a product below this margin earns too little
SMALLEST_PROBLEM_AED = 500  # a month; smaller problems are only named in one line
SMALL_ONES_NAMED = 3  # the biggest of them
RECENT_MONTHS = 3  # "now" means the latest 3 whole months
REAL_CHANGE_PCT = 5  # smaller changes are treated as ordinary ups and downs
STEADY_RECEIPTS_PCT = 10  # receipts are "steady" when they moved less than this; check 4 also allows a rise
WEAK_DAY_PCT = 15  # a weekday this far below similar weekdays is weak
WEAK_HOURS_PCT = 30  # one hour jumps around more than a whole day, so the gap must be bigger
PATTERN_SHARE = 0.65  # a weak day must be weak in at least this share of weeks
STRONG_SHARE, STRONG_WEEKS = 0.80, 8  # needed for "high"
# A gap must be this many times its usual wobble, or it could be luck. Hours need more, because so many are compared.
CLEAR_DAY, CLEAR_HOUR = 2.5, 3.5
GOOD_COVERAGE_PCT = 95  # with fewer sales that have a cost, we are less sure
DEAR_DAY_PCT = 25  # a weekday whose expenses are this far above similar weekdays
MINIMUM_STAFF = 2  # people the café needs at any time
EXTRA_PEOPLE, EXTRA_HOURS_IN_A_ROW = 1, 2  # overstaffed: 1+ more than needed, for 2+ hours in a row
WASTE_LIMIT_PCT = 8  # of a stock item used or thrown away
REGULAR_VISITS = 2  # a regular is a member who came this often in a month
REGULARS_FALL_PCT = 10


@dataclass(frozen=True)
class Rules:
    """The limits an owner can change. The numbers here are the ones chosen for the fake café."""

    margin_pct: float = LOW_MARGIN_PCT
    waste_pct: float = WASTE_LIMIT_PCT
    staff: int = MINIMUM_STAFF
    smallest: float = SMALLEST_PROBLEM_AED
    receipts_known: bool = True  # False when the sales file has no receipt numbers


LEVELS = ("low", "medium", "high")
WEIGHTS = {"high": 1.0, "medium": 0.75, "low": 0.5}  # ranking = money x weight

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_GROUPS = ((0, 1, 2, 3, 4), (5, 6))  # working days and the UAE weekend, never mixed
SEASONS = "Ramadan, Eid, school holidays or summer heat can change sales for a while."

NAMES = {
    1: "Popular products that earn little profit",
    2: "Profit falling over time",
    3: "Item cost rising while the price stays the same",
    4: "Spending per receipt falling while the number of receipts is steady or rising",
    5: "Unusually weak days or hours",
    6: "Days with regularly higher expenses",
    7: "More staff hours than the sales at that time need",
    8: "High waste, or stock that does not add up",
    9: "Regular customers coming back less",
}


# ---- What a finding is ----

@dataclass(frozen=True)
class Bars:
    """What the evidence chart draws. The marked bars are the ones the finding is about."""

    labels: tuple
    values: tuple
    marked: tuple
    axis: str


@dataclass(frozen=True)
class Evidence:
    table: pd.DataFrame
    chart: Bars
    sources: tuple  # (file name, number of rows used)
    period: str

    def __post_init__(self):
        if not isinstance(self.table, pd.DataFrame) or self.table.dropna(how="all").empty:
            raise ValueError("Evidence needs a table with figures.")
        if not isinstance(self.chart, Bars) or not self.chart.values:
            raise ValueError("Evidence needs a chart with figures.")
        if not self.sources or any(not name or rows < 1 for name, rows in self.sources):
            raise ValueError("Evidence must say which files and how many rows it came from.")
        if not self.period:
            raise ValueError("Evidence must say which dates it covers.")


@dataclass(frozen=True)
class Money:
    aed_per_month: float
    formula: str
    estimate: bool = True
    kind: str = "gross profit"

    def __post_init__(self):
        if not math.isfinite(self.aed_per_month) or self.aed_per_month <= 0 or not self.formula:
            raise ValueError("Money needs an amount above 0 and its formula.")


@dataclass(frozen=True)
class Finding:
    """One problem. All seven parts are required, so one without evidence cannot exist."""

    key: str
    title: str
    saw: str  # 1
    evidence: Evidence  # 2
    money: Money  # 3
    sure: str  # 4
    sure_why: str
    reasons: tuple  # 5: possible reasons, not proven
    others: tuple  # 5: other explanations
    check_first: tuple  # 6
    action: str  # 7

    def __post_init__(self):
        if not isinstance(self.evidence, Evidence):
            raise ValueError("A finding without evidence is not allowed.")
        if not isinstance(self.money, Money):
            raise ValueError("A finding must say how much money is involved.")
        if self.sure not in LEVELS:
            raise ValueError(f"How sure must be one of {LEVELS}.")
        for part in ("key", "title", "saw", "sure_why", "reasons", "others", "check_first", "action"):
            if not getattr(self, part):
                raise ValueError(f"A finding needs its '{part}' part.")

    @property
    def score(self):
        return self.money.aed_per_month * WEIGHTS[self.sure]


@dataclass
class CheckResult:
    """What one check did. It is never silent."""

    number: int
    not_checked: str = ""  # the reason, when the check could not run
    findings: list = field(default_factory=list)
    smaller: list = field(default_factory=list)  # (title, AED a month) of problems below the smallest
    notes: list = field(default_factory=list)
    smallest: float = SMALLEST_PROBLEM_AED

    @property
    def name(self):
        return NAMES[self.number]

    @property
    def status(self):
        if self.not_checked:
            return f"Not checked: {self.not_checked}"
        limit = f"{unit()} {self.smallest:,.0f} a month"
        text = f"{len(self.findings)} found" if self.findings else "Checked, nothing found"
        if not self.smaller:
            return text
        biggest = sorted(self.smaller, key=lambda one: -one[1])
        names = [f"{title} (about {_aed(aed)})" for title, aed in biggest[:SMALL_ONES_NAMED]]
        if len(biggest) > SMALL_ONES_NAMED:
            names.append(f"and {len(biggest) - SMALL_ONES_NAMED} more")
        text += f". Smaller, under {limit}: " if self.findings else f" above {limit}. Smaller: "
        return text + "; ".join(names) + "."

    def add(self, finding):
        if finding.money.aed_per_month >= self.smallest:
            self.findings.append(finding)
        else:
            self.smaller.append((finding.title, finding.money.aed_per_month))


# ---- Running and ranking ----

def run_checks(lines, costs=None, expenses=None, inventory=None, shifts=None, customers=None, rules=Rules()):
    """Run every check. lines come from calculate.line_figures. A missing file is None."""
    data = _Data(lines, costs, expenses, inventory, shifts, customers, rules)
    return [check(data) for check in (low_margin, falling_profit, rising_cost, falling_spend, weak_times,
                                      dear_days, overstaffed, stock_problems, fewer_regulars)]


def ranked(results):
    """All findings, most important first: money x how sure we are."""
    found = [f for r in results for f in r.findings]
    return sorted(found, key=lambda f: (-f.score, f.key))


class _Data:
    """The sales, and which months are whole."""

    def __init__(self, lines, costs, expenses=None, inventory=None, shifts=None, customers=None,
                 rules=Rules()):
        self.lines, self.costs, self.rules = lines, costs, rules
        # A file with dates but no times puts every sale at midnight.
        self.times_known = bool((lines["sold_at"] != lines["sold_at"].dt.normalize()).any())
        self.expenses, self.inventory, self.shifts, self.customers = expenses, inventory, shifts, customers
        self.month = lines["sold_at"].dt.to_period("M")
        first, last = lines["sold_at"].min().normalize(), lines["sold_at"].max().normalize()
        spread = pd.period_range(first, last, freq="M")
        self.months = [m for m in spread if m.start_time >= first and m.end_time.normalize() <= last]
        self.recent = self.months[-RECENT_MONTHS:]
        self.names = overview.product_names(lines, costs) if costs is not None else {}

    def rows(self, months):
        return self.lines[self.month.isin(months)]

    def cost_rows(self, products):
        return int(self.costs["product_id"].isin(products).sum())

    def days(self):
        """Calendar days in the recent months. Days with no sales count here, which keeps
        the AED per month figure on the low side instead of too high."""
        return sum(m.days_in_month for m in self.recent)


# ---- Check 1 ----

def low_margin(data):
    result = CheckResult(1, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=True, months=1):
        return result
    now = data.rows(data.recent)
    products = calculate.by_product(now)
    products["items"] = calculate.items_made(now)
    _note_missing_costs(result, data, products[products["costed_net_sales"] <= 0].index)
    popular = ((products["items"] >= products["items"].median())
               | (products["net_sales"] >= products["net_sales"].median()))
    cafe = calculate.total(now)

    for product, row in products[popular & (products["margin_pct"] < data.rules.margin_pct)].iterrows():
        name = data.names[product]
        its_lines = data.lines[data.lines["product_id"] == product]
        by_month = calculate.by_month(its_lines)["margin_pct"].reindex(
            [m.start_time for m in data.months])
        lasted = _run_length(by_month < data.rules.margin_pct)
        sure = "high" if lasted >= 3 else "medium" if lasted == 2 else "low"
        why = f"The margin was below {data.rules.margin_pct:g}% in {_months(lasted)} in a row, up to the latest."
        sure, why = _less_sure_without_costs(sure, why, row["profit_covers_pct"])
        table = products.loc[[product], ["items", "net_sales", "item_cost", "gross_profit", "margin_pct"]]
        table = pd.concat([table.rename(index={product: name}),
                           cafe.to_frame("All products").T[["net_sales", "item_cost", "gross_profit",
                                                           "margin_pct"]]])
        table.loc["All products", "items"] = products["items"].sum()
        table = table.astype(float).rename(columns={
            "items": "Items sold", "net_sales": f"Net sales ({unit()})", "item_cost": f"Item cost ({unit()})",
            "gross_profit": f"Gross profit ({unit()})", "margin_pct": "Margin (%)"}).rename_axis("Product")
        money = calculate.missing_margin_per_month(row, data.rules.margin_pct, data.days())
        result.add(Finding(
            key=f"low_margin:{product}",
            title=f"{name} sells well but earns little",
            saw=(f"From {_period(data.recent)}, {name} was among the better-selling products "
                 f"({row['items']:,.0f} sold), but it kept only "
                 f"{row['margin_pct']:.1f}% of its net sales as gross profit. Your limit is {data.rules.margin_pct:g}%, "
                 f"and all products together kept {cafe['margin_pct']:.1f}%."),
            evidence=Evidence(
                table, Bars((name, "Your limit", "All products"),
                            (row["margin_pct"], float(data.rules.margin_pct), cafe["margin_pct"]), (name,), "Margin (%)"),
                (("sales.csv", int((now["product_id"] == product).sum())),
                 ("item_costs.csv", data.cost_rows([product]))), _period(data.recent)),
            money=Money(money, f"({data.rules.margin_pct:g}% x {_aed(row['costed_net_sales'])} net sales - "
                               f"{_aed(row['gross_profit'])} gross profit) / {data.days()} days x 30.4 days. "
                               "It assumes the same number would still be sold."),
            sure=sure, sure_why=why,
            reasons=("The price may be too low for what the item costs you.",
                     "It may use more, or dearer, materials than it needs."),
            others=("It may be cheap on purpose, to bring people in who also buy other things.",
                    "The cost in item_costs.csv may be wrong or out of date."),
            check_first=(f"Is the cost of {name} in item_costs.csv correct?",
                         "Do people who buy it usually buy something else too?"),
            action=f"Review the price, size or supplier of {name}."))
    return result


# ---- Check 2 ----

def falling_profit(data):
    result = CheckResult(2, smallest=data.rules.smallest)
    costed = data.costs is not None  # without costs, sales are followed instead of profit
    if _cannot_run(result, data, needs_costs=costed, months=2 * RECENT_MONTHS):
        return result
    figure, name = ("gross_profit", "gross profit") if costed else ("net_sales", "net sales")
    if not costed:
        result.notes.append("There is no item cost, so sales were followed instead of profit.")
    problem = "no weekday has sales in every month"
    for before, label in _earlier_periods(data):
        rows, weekdays = _same_weekdays(data, before + data.recent)
        if not weekdays:
            continue
        old, new = _in(rows, before), _in(rows, data.recent)
        covers = min(calculate.total(old)["profit_covers_pct"], calculate.total(new)["profit_covers_pct"])
        if costed and not covers >= GOOD_COVERAGE_PCT:
            covers = 0 if pd.isna(covers) else covers
            why = (f"only {covers:.0f}% of sales have an item cost in some months, so a change in "
                   "profit could just be a change in missing costs")
            if problem:
                problem = why
            else:  # the first comparison did run
                result.notes.append(f"Not compared with {label}: {why}.")
            continue
        problem = ""
        day_before, day_now = calculate.average_day(old), calculate.average_day(new)
        change = calculate.change_pct(day_before[figure], day_now[figure])
        if not change <= -REAL_CHANGE_PCT:
            continue
        months = _month_table(rows, before + data.recent)
        sure, why = _how_sure_of_fall(data, months[figure], before, figure)
        sure, why = _less_sure_if_luck(sure, why, calculate.by_day(old)[figure], calculate.by_day(new)[figure])
        margin_before = calculate.total(old)["margin_pct"]
        margin_now = calculate.total(new)["margin_pct"]
        result.add(Finding(
            key="falling_profit",
            title="Gross profit is falling" if costed else "Sales are falling",
            saw=(f"On an average day, {name} went from {_aed(day_before[figure])} "
                 f"({_period(before)}) to {_aed(day_now[figure])} ({_period(data.recent)}), "
                 f"a fall of {-change:.1f}%." + (
                     f" It happened at the same time as net sales per day went from "
                     f"{_aed(day_before['net_sales'])} to {_aed(day_now['net_sales'])}, and margin from "
                     f"{margin_before:.1f}% to {margin_now:.1f}%." if costed else
                     " Profit cannot be shown, because there is no item cost.")),
            evidence=Evidence(
                _shown_months(months, ["days", "net_sales", "gross_profit", "receipts"] if costed else ["days", "net_sales", "receipts"]),
                _month_bars(months, figure, data.recent, f"{name.capitalize()} on an average day ({unit()})"),
                (("sales.csv", len(rows)), *((("item_costs.csv", data.cost_rows(rows["product_id"])),) if costed else ())),
                f"{_period(before)} compared with {_period(data.recent)}"),
            money=Money(calculate.fall_per_month(day_before[figure], day_now[figure], len(weekdays)),
                        f"({_aed(day_before[figure])} - {_aed(day_now[figure])}) a day x "
                        f"{calculate.open_days_per_month(len(weekdays)):.1f} days open a month. "
                        f"Compared with {label}.", kind=name),
            sure=sure, sure_why=why,
            reasons=("Fewer visits, smaller purchases or higher item costs may each play a part.",
                     "Customers may be choosing products that earn less."),
            others=(SEASONS, "Roadworks, a new competitor or shorter opening hours may play a part."),
            check_first=("Which moved more: net sales or margin? The table shows both sales and profit.",
                         "Was the same dip there in the same months last year?"),
            action="Look at the products and days that fell most, and pick one to fix first."))
        if result.findings:
            break
    return _one_fall(result, problem)


# ---- Check 3 ----

def rising_cost(data):
    result = CheckResult(3, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=True, months=1):
        return result
    result.notes.append("Only sees cost changes that are written in item_costs.csv.")
    made = calculate.items_made(data.rows(data.recent))
    sold = data.lines[data.lines["quantity"] > 0].sort_values("sold_at", kind="stable")
    costed = sold[sold["unit_cost_aed"].notna()]
    _note_missing_costs(result, data, set(sold["product_id"].unique()) - set(costed["product_id"].unique()))

    for product, rows in costed.groupby("product_id"):
        cost = rows["unit_cost_aed"]
        first, latest = cost.iloc[0], cost.iloc[-1]
        rise = calculate.change_pct(first, latest)
        if not rise >= REAL_CHANGE_PCT or product not in made.index:
            continue
        old = rows[~cost.ne(first).cummax()]  # until the cost first changed
        new = rows[~cost.ne(latest)[::-1].cummax()[::-1]]  # since the latest cost began
        price_before, price_now = calculate.price_per_item(old), calculate.price_per_item(new)
        price_change = calculate.change_pct(price_before, price_now)
        money = calculate.cost_rise_per_month(latest - first, price_now - price_before,
                                              made[product], data.days())
        if not money > 0:
            continue  # the price went up enough to cover it
        name = data.names[product]
        same_price = abs(price_change) < 1
        low = rows.loc[cost.map(lambda c: calculate.change_pct(first, c)) < REAL_CHANGE_PCT, "sold_at"]
        since = rows.loc[rows["sold_at"] > low.max(), "sold_at"].min()
        weeks = (data.lines["sold_at"].max() - since).days // 7
        sure = "high" if weeks >= 8 else "medium" if weeks >= 4 else "low"
        # Exact only if the latest cost was in force for all of the recent months.
        whole = new["sold_at"].min().normalize() <= data.recent[0].start_time
        price_text = (f"its price stayed about the same ({_aed2(price_now)} without VAT)" if same_price else
                      f"its price went from {_aed2(price_before)} to {_aed2(price_now)} without VAT")
        table = pd.DataFrame({
            f"Cost per item ({unit()})": [first, latest], f"Price per item without VAT ({unit()})": [price_before, price_now],
            "Items sold": [old["quantity"].sum(), new["quantity"].sum()],
            "Sold from": [_day(old["sold_at"].min()), _day(new["sold_at"].min())],
            "Sold until": [_day(old["sold_at"].max()), _day(new["sold_at"].max())],
        }, index=pd.Index(["First cost", "Latest cost"], name=name))
        result.add(Finding(
            key=f"rising_cost:{product}",
            title=(f"{name} now costs you more, but its price "
                   + ("stayed the same" if same_price else "did not keep up")),
            saw=(f"The cost of one {name} rose from {_aed2(first)} to {_aed2(latest)} ({how_much_more(rise)}), "
                 f"while {price_text}. The cost has been higher since {_day(since)}."),
            evidence=Evidence(
                table, Bars(("Cost before", "Cost now", "Price before", "Price now"),
                            (first, latest, price_before, price_now), ("Cost now",), f"{unit()} per item, without VAT"),
                (("sales.csv", len(old) + len(new)), ("item_costs.csv", data.cost_rows([product]))),
                f"{_day(rows['sold_at'].min())} to {_day(rows['sold_at'].max())}"),
            money=Money(money, f"{_aed2(latest - first)} higher cost"
                               + (f" - {_aed2(price_now - price_before)} higher price" if price_now > price_before
                                  else "")
                               + f", x {calculate.per_month(made[product], data.days()):,.0f} sold a month "
                               f"(average of {_period(data.recent)}).", estimate=not whole),
            sure=sure, sure_why=f"The higher cost has lasted {weeks} weeks, up to the latest sale.",
            reasons=("The supplier may have raised a price.",
                     "What goes into it, its size or its packaging may have changed."),
            others=("The new cost may be a typing mistake, or an old cost may have been too low.",
                    "The rise may be short-lived, for example something out of season."),
            check_first=("Does the latest supplier invoice match the cost in item_costs.csv?",),
            action=f"Ask suppliers for a better price for {name}, or review what you charge for it."))
    return result


# ---- Check 4 ----

def falling_spend(data):
    result = CheckResult(4, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=False, months=2 * RECENT_MONTHS):
        return result
    if not data.rules.receipts_known:
        result.not_checked = "needs a receipt or order number for each sale"
        return result
    problem = "no weekday has sales in every month"
    for before, label in _earlier_periods(data):
        rows, weekdays = _same_weekdays(data, before + data.recent)
        if not weekdays:
            continue
        problem = ""
        old, new = _in(rows, before), _in(rows, data.recent)
        day_before, day_now = calculate.average_day(old), calculate.average_day(new)
        spend = calculate.change_pct(day_before["spend_per_receipt"], day_now["spend_per_receipt"])
        receipts = calculate.change_pct(day_before["receipts"], day_now["receipts"])
        if not (spend <= -REAL_CHANGE_PCT and receipts > -STEADY_RECEIPTS_PCT):
            continue
        rose = receipts >= STEADY_RECEIPTS_PCT
        months = _month_table(rows, before + data.recent)
        sure, why = _how_sure_of_fall(data, months["spend_per_receipt"], before, "spend_per_receipt")
        each_day = [t["net_sales"] / t["receipts"].where(t["receipts"] > 0) for t in map(calculate.full_day_table, (old, new))]
        sure, why = _less_sure_if_luck(sure, why, *each_day)
        sales = calculate.spend_fall_per_month(day_before, day_now, len(weekdays))
        fall = day_before["spend_per_receipt"] - day_now["spend_per_receipt"]
        a_month = day_now["receipts"] * calculate.open_days_per_month(len(weekdays))
        result.add(Finding(
            key="falling_spend",
            title="Customers spend less per visit",
            saw=(f"The average receipt went from {_aed2(day_before['spend_per_receipt'])} ({_period(before)}) to "
                 f"{_aed2(day_now['spend_per_receipt'])} ({_period(data.recent)}), {-spend:.1f}% less. "
                 f"At the same time the number of receipts {'rose' if rose else 'stayed steady'} ({day_before['receipts']:.0f} a day, "
                 f"then {day_now['receipts']:.0f}) and items per receipt went from "
                 f"{day_before['items_per_receipt']:.2f} to {day_now['items_per_receipt']:.2f}. "
                 + (f"Net sales went from {_aed(day_before['net_sales'])} to {_aed(day_now['net_sales'])} a day. "
                    if rose else "") + "Amounts are without VAT."),
            evidence=Evidence(
                _shown_months(months, ["days", "spend_per_receipt", "receipts", "items_per_receipt"]),
                _month_bars(months, "spend_per_receipt", data.recent, f"Spending per receipt ({unit()}, without VAT)"),
                (("sales.csv", len(rows)),), f"{_period(before)} compared with {_period(data.recent)}"),
            money=_from_sales(data, sales, f"{_aed2(fall)} less per receipt x {a_month:,.0f} receipts a month",
                              f"Compared with {label}."),
            sure=sure, sure_why=why,
            reasons=("Customers may be buying fewer extras.",
                     "Customers may be choosing cheaper products."),
            others=(SEASONS, "Discounts, or more people paying separately, also make receipts smaller.")
                   + (("More visitors who buy one small thing also bring the average down. That is not always a loss: "
                       "total sales can still be higher.",) if rose else ()),
            check_first=("Did items per receipt fall, or did people choose cheaper items?",
                         "Were there discounts or new products in these months?"),
            action="Try one simple offer, such as two products together for a little less, and compare receipts before and after."))
        if result.findings:
            break
    return _one_fall(result, problem)


# ---- Check 5 ----

def weak_times(data):
    result = CheckResult(5, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=False, months=1):
        return result
    now = data.rows(data.recent)
    hours = calculate.by_hour(now)
    typical = calculate.by_weekday(now)["net_sales"]
    counted = hours.groupby(hours.index.day_of_week).size()
    groups = [[d for d in group if counted.get(d, 0) >= 4] for group in DAY_GROUPS]
    groups = [g for g in groups if len(g) >= 2]
    if not groups:
        result.not_checked = "needs at least two similar weekdays with 4 or more days of sales each"
        return result
    result.notes.append("Working days are compared with each other, and Saturday with Sunday. "
                        "Hours that are quiet every day are normal and are not reported.")

    for group in groups:
        for day in group:
            peers = [d for d in group if d != day]
            who = "Saturday and Sunday" if group[0] >= 5 else "Monday to Friday"
            whole = _Gap(hours.sum(axis=1), day, peers)
            if whole.is_pattern(WEAK_DAY_PCT) and whole.signal >= CLEAR_DAY:
                chart = Bars(tuple(DAYS[d] for d in typical.index), tuple(typical), (DAYS[day],),
                             f"Net sales on an average day ({unit()})")
                result.add(_weak_finding(
                    data, now, whole, day, peers, f"weak_day:{day}", f"{DAYS[day]}s are unusually weak",
                    f"{DAYS[day]}s", who, chart))
                continue  # its hours are part of the same problem
            for block in _weak_hours(hours, day, peers):
                gap = _Gap(hours[block].sum(axis=1), day, peers)
                if not (gap.is_pattern(WEAK_HOURS_PCT) and gap.signal >= CLEAR_HOUR):
                    continue
                span = f"{block[0]:02d}:00 to {block[-1] + 1:02d}:00"
                chart = Bars(tuple(DAYS[d] for d in group), tuple(gap.average[d] for d in group), (DAYS[day],),
                             f"Net sales {span} ({unit()})")
                result.add(_weak_finding(
                    data, now, gap, day, peers, f"weak_hours:{day}:{block[0]}-{block[-1]}",
                    f"{DAYS[day]}s from {span} are unusually weak", f"{DAYS[day]}s from {span}", who, chart))
    return result


class _Gap:
    """How one weekday compares with similar weekdays, on average and week by week.

    side is -1 to ask whether the day is lower than the others, and 1 to ask whether it is higher.
    """

    def __init__(self, sales, day, peers, side=-1):
        weekday = sales.index.day_of_week
        self.average = sales.groupby(weekday).mean()
        self.count = sales.groupby(weekday).size()
        self.weak, self.usual = self.average[day], self.average[peers].mean()
        self.pct = side * calculate.change_pct(self.usual, self.weak)
        weeks = pd.DataFrame({"sales": sales.to_numpy(), "weekday": weekday,
                              "week": sales.index - pd.to_timedelta(weekday, unit="D")})
        weeks = weeks.pivot(index="week", columns="weekday", values="sales")
        both = pd.DataFrame({"day": weeks[day], "peers": weeks[peers].mean(axis=1)}).dropna()
        gaps = side * (both["day"] - both["peers"])
        wobble = gaps.std() / math.sqrt(len(both)) if len(both) > 1 else float("nan")
        self.signal = float("inf") if wobble == 0 else gaps.mean() / wobble
        self.weeks, self.below = len(both), int((side * (both["day"] - both["peers"]) > 0).sum())

    def is_pattern(self, limit_pct):
        return self.pct >= limit_pct and self.weeks > 0 and self.below / self.weeks >= PATTERN_SHARE

    def how_sure(self):
        if self.weeks < STRONG_WEEKS:
            return "low"
        return "high" if self.below / self.weeks >= STRONG_SHARE else "medium"


def _weak_hours(hours, day, peers):
    """Neighbouring hours that are all weak on this weekday, joined into blocks."""
    average = hours.groupby(hours.index.day_of_week).mean()
    weak = [h for h in hours.columns if
            -calculate.change_pct(average.loc[peers, h].mean(), average.loc[day, h]) >= WEAK_HOURS_PCT]
    blocks = []
    for hour in weak:
        if blocks and blocks[-1][-1] == hour - 1:
            blocks[-1].append(hour)
        else:
            blocks.append([hour])
    return blocks


def _weak_finding(data, now, gap, day, peers, key, title, what, who, chart):
    group = sorted([day, *peers])
    table = pd.DataFrame({f"Average net sales ({unit()})": [gap.average[d] for d in group],
                          "Days counted": [gap.count[d] for d in group]},
                         index=pd.Index([DAYS[d] for d in group], name="Weekday"))
    sales = calculate.weak_day_per_month(gap.usual, gap.weak)
    return Finding(
        key=key, title=title,
        saw=(f"From {_period(data.recent)}, {what} brought in {_aed(gap.weak)} of net sales on average. The other days from {who} "
             f"brought in {_aed(gap.usual)}, so this is {gap.pct:.0f}% lower. Days with no sales are left out."),
        evidence=Evidence(table, chart, (("sales.csv", int(now["sold_at"].dt.day_of_week.isin(group).sum())),),
                          _period(data.recent)),
        money=_from_sales(data, sales, f"({_aed(gap.usual)} - {_aed(gap.weak)}) x "
                                       f"{calculate.open_days_per_month(1):.2f} {DAYS[day]}s a month",
                          "It assumes the day could match the others, which may not be possible."),
        sure=gap.how_sure(),
        sure_why=f"It was below the other days in {gap.below} of {gap.weeks} weeks.",
        reasons=("Fewer people may be nearby at this time.",
                 "Opening late, closing early, or running out of popular items may play a part."),
        others=("This may simply be the normal rhythm of the area.",
                "A public holiday or event in these weeks can pull the average down."),
        check_first=("Were the opening hours and staff the same as on other days?",
                     "Is something nearby, such as an office or school, closed at this time?"),
        action=f"Try one small offer on {what} for four weeks and compare the sales, before changing hours or staff.")


# ---- Check 6 ----

def dear_days(data):
    result = CheckResult(6, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=False, months=1, file="expenses"):
        return result
    expenses = data.expenses
    daily = expenses[(expenses["covers"] == "day") & expenses["expense_date"].dt.to_period("M").isin(data.recent)]
    spent = calculate.expenses_by_day(daily)
    counted = spent.groupby(spent.index.day_of_week).size()
    groups = [[d for d in group if counted.get(d, 0) >= 4] for group in DAY_GROUPS]
    groups = [g for g in groups if len(g) >= 2]
    if not groups:
        result.not_checked = "needs expenses marked 'day' on at least two similar weekdays, 4 days each"
        return result
    result.notes.append("Only expenses marked 'day' are compared. Monthly bills are the same on every day.")
    categories = daily.pivot_table(index="expense_date", columns="category", values="amount_aed",
                                   aggfunc="sum", fill_value=0.0)
    typical = categories.groupby(categories.index.day_of_week).mean()

    for group in groups:
        for day in group:
            peers = [d for d in group if d != day]
            gap = _Gap(spent, day, peers, side=1)
            if not gap.is_pattern(DEAR_DAY_PCT):
                continue
            who = "Saturday and Sunday" if group[0] >= 5 else "Monday to Friday"
            table = pd.DataFrame({f"Average on {DAYS[day]}s ({unit()})": typical.loc[day],
                                  f"Average on the other days ({unit()})": typical.loc[peers].mean()})
            table = table.sort_values(table.columns[0], ascending=False).rename_axis("Category")
            biggest = (table.iloc[:, 0] - table.iloc[:, 1]).idxmax()
            shown = [d for d in typical.index if d in group]
            result.add(Finding(
                key=f"dear_day:{day}",
                title=f"{DAYS[day]}s cost more in daily expenses",
                saw=(f"From {_period(data.recent)}, daily expenses averaged {_aed(gap.weak)} on {DAYS[day]}s and "
                     f"{_aed(gap.usual)} on the other days from {who}, {how_much_more(gap.pct)}. The biggest part of "
                     f"the difference is in \"{biggest}\"."),
                evidence=Evidence(
                    table, Bars(tuple(DAYS[d] for d in shown), tuple(gap.average[d] for d in shown), (DAYS[day],),
                                f"Daily expenses on an average day ({unit()})"),
                    (("expenses.csv", int(daily["expense_date"].dt.day_of_week.isin(group).sum())),),
                    _period(data.recent)),
                money=Money(calculate.extra_expense_per_month(gap.usual, gap.weak),
                            f"({_aed(gap.weak)} - {_aed(gap.usual)}) x {calculate.open_days_per_month(1):.2f} "
                            f"{DAYS[day]}s a month. It assumes {DAYS[day]}s could cost the same as the other days.",
                            kind="extra expenses"),
                sure=gap.how_sure(),
                sure_why=f"It was above the other days in {gap.below} of {gap.weeks} weeks.",
                reasons=("Something may be bought or delivered in a hurry on this day.",
                         "An order placed too late in the week may play a part."),
                others=("A supplier or cleaner may simply bill on this day.",
                        "The expense may be needed, for example a weekly deep clean."),
                check_first=(f"Look at the {biggest} receipts from the last few {DAYS[day]}s. What was bought?",),
                action=f"Find out why \"{biggest}\" costs more on {DAYS[day]}s, and plan it ahead if it can be."))
    return result


# ---- Check 7 ----

def overstaffed(data):
    result = CheckResult(7, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=False, months=1, file="shifts"):
        return result
    if not data.times_known:
        result.not_checked = "needs the time of each sale, not only the date"
        return result
    now = data.rows(data.recent)
    sales = calculate.by_hour(now)
    staff = calculate.staff_by_hour(data.shifts)
    people = staff["people"].unstack(fill_value=0.0)
    wages = staff["wages"].unstack(fill_value=0.0)
    days = sales.index.intersection(people.index)  # only days with both sales and shifts
    if not len(days):
        result.not_checked = "no recent day has both sales and shifts"
        return result
    hours = sales.columns.union(people.columns)
    sales, people, wages = (t.reindex(index=days, columns=hours, fill_value=0.0) for t in (sales, people, wages))
    usual = sales.to_numpy().sum() / people.to_numpy().sum()
    result.notes.append("Sales are not the only work: preparing, cleaning and deliveries also need people. "
                        "Visitors who buy nothing cannot be seen.")
    if not usual > 0:
        result.not_checked = "there are no sales in the hours staff worked"
        return result

    blocks = []  # (weekday, its hours that are all overstaffed)
    slots = {}
    for day in range(7):
        its = days[days.day_of_week == day]
        if len(its) < 4:
            continue
        run = []
        for hour in [*hours, None]:
            if hour is not None:
                on, sold = people.loc[its, hour], sales.loc[its, hour]
                needed = calculate.people_needed(sold.mean(), usual, data.rules.staff)
                extra = on.mean() - needed
                hits = sum(o - calculate.people_needed(s, usual, data.rules.staff) >= EXTRA_PEOPLE - 1e-9
                           for o, s in zip(on, sold))
                if extra >= EXTRA_PEOPLE - 1e-9 and hits / len(its) >= PATTERN_SHARE:
                    cost = wages.loc[its, hour].mean() / on.mean()
                    slots[day, hour] = (on.mean(), needed, sold.mean(), extra, cost, int(hits), len(its))
                    if run and run[-1] != hour - 1:
                        blocks.append((day, run))
                        run = []
                    run.append(hour)
                    continue
            blocks.append((day, run))
            run = []
    blocks = [(day, run) for day, run in blocks if len(run) >= EXTRA_HOURS_IN_A_ROW]
    if not blocks:
        return result

    rows, by_day = [], {}
    for day, run in blocks:
        parts = [slots[day, hour] for hour in run]
        money = sum(calculate.extra_staff_per_month(p[3], p[4]) for p in parts)
        by_day[day] = by_day.get(day, 0.0) + money
        rows.append({"Time": f"{DAYS[day]} {run[0]:02d}:00 to {run[-1] + 1:02d}:00",
                     "People on shift": sum(p[0] for p in parts) / len(parts),
                     "People needed": sum(p[1] for p in parts) / len(parts),
                     f"Net sales an hour ({unit()})": sum(p[2] for p in parts) / len(parts),
                     "Extra staff hours a month": sum(p[3] for p in parts) * calculate.open_days_per_month(1),
                     f"Extra wages a month ({unit()})": money})
    table = pd.DataFrame(rows).set_index("Time").sort_values(f"Extra wages a month ({unit()})", ascending=False)
    total = table[f"Extra wages a month ({unit()})"].sum()
    extra_hours = table["Extra staff hours a month"].sum()
    used = [slots[day, hour] for day, run in blocks for hour in run]
    share = sum(p[5] for p in used) / sum(p[6] for p in used)
    weeks = min(p[6] for p in used)
    sure = "low" if weeks < STRONG_WEEKS else "high" if share >= STRONG_SHARE else "medium"
    top = table.iloc[0]
    shown = sorted(by_day)
    result.add(Finding(
        key="overstaffed",
        title="More staff on shift than sales need at some times",
        saw=(f"From {_period(data.recent)}, there were {len(table)} times in the week with at least one person more "
             f"than the sales needed, for {EXTRA_HOURS_IN_A_ROW} hours or more in a row. The biggest was "
             f"{table.index[0]}: {top['People on shift']:.1f} people on shift on average, "
             f"{top['People needed']:.1f} needed."),
        evidence=Evidence(
            table, Bars(tuple(DAYS[d] for d in shown), tuple(by_day[d] for d in shown),
                        tuple(DAYS[d] for d in shown), f"Extra wages a month ({unit()})"),
            (("staff_shifts.csv", int(data.shifts["shift_date"].isin(days).sum())),
             ("sales.csv", int(now["sold_at"].dt.normalize().isin(days).sum()))), _period(data.recent)),
        money=Money(total, f"{extra_hours:,.0f} extra staff hours a month x the hourly cost of the people on shift "
                           f"at those times. People needed = net sales in the hour / {_aed(usual)} (the usual "
                           f"sales per staff hour), rounded up, and never below {data.rules.staff}.",
                    kind="extra wages"),
        sure=sure,
        sure_why=(f"At these times there was an extra person in {share:.0%} of the days counted "
                  f"(at least {weeks} of each weekday)."),
        reasons=("The rota may be the same on quiet and busy days.",
                 "Shifts may overlap for longer than the handover needs."),
        others=("Staff may be preparing orders, cleaning, taking deliveries or training at these times.",
                "People may visit and buy nothing, which the data cannot show."),
        check_first=("What work is done at these times besides serving customers?",
                     "Would service still be fast enough with one person fewer?"),
        action="For four weeks, try starting or ending one shift so fewer people overlap at these times, "
               "then compare sales and service."))
    return result


# ---- Check 8 ----

def stock_problems(data):
    result = CheckResult(8, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=False, months=1, file="inventory"):
        return result
    stock = data.inventory.copy()
    stock["month"] = stock["count_date"].dt.to_period("M")
    stock["out_qty"] = stock["used_qty"] + stock["wasted_qty"]
    stock["waste_cost"] = stock["wasted_qty"] * stock["unit_cost_aed"]
    stock["out_cost"] = stock["out_qty"] * stock["unit_cost_aed"]
    difference = calculate.stock_difference(stock)
    stock["missing_qty"] = difference.where(difference > checks.STOCK_TOLERANCE, 0.0)
    stock["extra_qty"] = (-difference).where(difference < -checks.STOCK_TOLERANCE, 0.0)
    stock["missing_cost"] = stock["missing_qty"] * stock["unit_cost_aed"]
    now = stock[stock["month"].isin(data.recent)]
    if now.empty:
        result.not_checked = "inventory.csv has no counts in the latest whole months"
        return result
    result.notes.append("Sees only what the stock counts say. A count that is wrong but adds up cannot be seen.")

    for item, rows in now.groupby("stock_item"):
        sums = rows[["wasted_qty", "out_qty", "waste_cost", "out_cost", "missing_qty", "extra_qty",
                     "missing_cost"]].sum()
        share = 100 * sums["wasted_qty"] / sums["out_qty"] if sums["out_qty"] > 0 else 0.0
        if share > data.rules.waste_pct + 1e-9:
            _add_waste(result, data, stock[stock["stock_item"] == item], item, sums, share, len(rows))
        if sums["missing_qty"] > 0:
            _add_missing(result, data, item, rows, sums)
    return result


def _add_waste(result, data, history, item, sums, share, count):
    months = history.groupby("month")[["used_qty", "wasted_qty", "out_qty"]].sum()
    months = months.reindex(data.months).dropna()
    months["waste_pct"] = 100 * months["wasted_qty"] / months["out_qty"].where(months["out_qty"] > 0)
    lasted = _run_length(months["waste_pct"] > data.rules.waste_pct)
    sure = "high" if lasted >= 3 else "medium" if lasted == 2 else "low"
    table = months[["used_qty", "wasted_qty", "waste_pct"]].rename(columns={
        "used_qty": "Used", "wasted_qty": "Thrown away", "waste_pct": "Thrown away (%)"})
    table.index = pd.Index([m.strftime("%b %Y") for m in months.index], name="Month")
    money = calculate.waste_above_limit_per_month(sums["waste_cost"], sums["out_cost"], data.rules.waste_pct, data.days())
    if not money > 0:
        return
    result.add(Finding(
        key=f"waste:{item}",
        title=f"A lot of {item} is thrown away",
        saw=(f"From {_period(data.recent)}, {share:.1f}% of the {item} used or thrown away was thrown away "
             f"({sums['wasted_qty']:,.2f} of {sums['out_qty']:,.2f}). Your limit is {data.rules.waste_pct:g}%."),
        evidence=Evidence(
            table, _month_bars(months, "waste_pct", [m for m in data.recent if m in months.index],
                               "Thrown away (%)"),
            (("inventory.csv", count),), _period(data.recent)),
        money=Money(money, f"Only the waste above {data.rules.waste_pct:g}%: ({_aed(sums['waste_cost'])} thrown away - "
                           f"{data.rules.waste_pct:g}% x {_aed(sums['out_cost'])} used or thrown away) / {data.days()} days "
                           "x 30.4 days.", kind="wasted stock"),
        sure=sure, sure_why=f"It was above {data.rules.waste_pct:g}% in {_months(lasted)} in a row, up to the latest.",
        reasons=("More may be ordered or made than is sold.", "It may go off before it can be used."),
        others=("Deliveries may arrive close to their use-by date.",
                "Some waste may be on purpose, such as a full display until closing."),
        check_first=(f"How much {item} is ordered, and who decides?", "When in the day is it thrown away?"),
        action=f"Order or prepare a little less {item} for two weeks, and watch both waste and sold-out times."))


def _add_missing(result, data, item, rows, sums):
    wrong = rows[rows["missing_qty"] > 0]
    days = len(wrong)
    sure = "high" if days >= 8 else "medium" if days >= 3 else "low"
    months = rows.groupby("month")[["missing_qty", "missing_cost"]].sum().reindex(data.recent, fill_value=0.0)
    table = months.rename(columns={"missing_qty": "Missing", "missing_cost": f"Value missing ({unit()})"})
    table.insert(0, "Days that do not add up",
                 [int((wrong["month"] == m).sum()) for m in data.recent])
    table.index = pd.Index([m.strftime("%b %Y") for m in data.recent], name="Month")
    latest = ", ".join(_day(d) for d in wrong["count_date"].sort_values().iloc[-3:])
    more = f" On other days {sums['extra_qty']:,.2f} more was counted than expected." if sums["extra_qty"] else ""
    result.add(Finding(
        key=f"missing_stock:{item}",
        title=f"{item} stock does not add up",
        saw=(f"From {_period(data.recent)}, the count of {item} was lower than expected on {days} "
             f"{'day' if days == 1 else 'days'} ({sums['missing_qty']:,.2f} missing in total). Expected means "
             f"opening + received - used - thrown away. The latest: {latest}.{more}"),
        evidence=Evidence(
            table, _month_bars(months, "missing_cost", data.recent, f"Value missing ({unit()})"),
            (("inventory.csv", len(rows)),), _period(data.recent)),
        money=Money(calculate.per_month(sums["missing_cost"], data.days()),
                    f"{sums['missing_qty']:,.2f} missing x its unit cost / {data.days()} days x 30.4 days.",
                    kind="missing stock"),
        sure=sure, sure_why=f"The count was lower than expected on {days} of {len(rows)} days counted.",
        reasons=("Use or waste may not be written down.", "Counting or typing mistakes may play a part."),
        others=("A delivery may have been smaller than written.",
                "Stock may have been moved or taken without being recorded."),
        check_first=("Count this item twice for a week, at the same time of day.",
                     "Check delivery notes against what was written as received."),
        action=f"Count {item} carefully every day for two weeks and write down all use and waste."))


# ---- Check 9 ----

def fewer_regulars(data):
    result = CheckResult(9, smallest=data.rules.smallest)
    if _cannot_run(result, data, needs_costs=False, months=2 * RECENT_MONTHS, file="customers"):
        return result
    if not data.rules.receipts_known:
        result.not_checked = "needs a receipt or order number for each sale"
        return result
    if "customer_id" not in data.lines:
        result.not_checked = "needs a customer_id column in sales.csv"
        return result
    bought = data.lines[(data.lines["quantity"] > 0)
                        & data.lines["customer_id"].isin(data.customers["customer_id"])]
    if bought.empty:
        result.not_checked = "no sale has a customer id that is listed in customers.csv"
        return result
    month = bought["sold_at"].dt.to_period("M")
    visits = bought.assign(month=month, day=bought["sold_at"].dt.normalize())
    visits = visits.drop_duplicates(["receipt_id", "day"])
    per_member = visits.groupby(["month", "customer_id"]).size()
    regular = per_member[per_member >= REGULAR_VISITS]
    open_days = data.lines["sold_at"].dt.normalize().drop_duplicates()
    open_days = open_days.groupby(open_days.dt.to_period("M")).size()
    months = pd.DataFrame(index=pd.PeriodIndex(data.months, freq="M"))
    months["regulars"] = regular.groupby("month").size().reindex(months.index, fill_value=0)
    totals = regular.groupby("month").sum().reindex(months.index, fill_value=0)
    months["visits"] = calculate.per_month(totals, open_days.reindex(months.index))
    months["joined"] = (data.customers["joined_on"].dt.to_period("M").value_counts()
                        .reindex(months.index, fill_value=0))
    result.notes.append("Only loyalty members can be followed. People without a card, and visitors who buy "
                        "nothing, cannot be seen. New members can hide older ones coming less.")

    for before, label in _earlier_periods(data):
        old, new = months["visits"][before].mean(), months["visits"][data.recent].mean()
        change = calculate.change_pct(old, new)
        if not change <= -REGULARS_FALL_PCT:
            continue
        sure, why = _how_sure_of_fall(data, months["visits"], before)
        recent = bought[bought["sold_at"].dt.to_period("M").isin(data.recent)]
        keys = pd.MultiIndex.from_arrays([recent["sold_at"].dt.to_period("M"), recent["customer_id"]])
        spend = calculate.spend_per_visit(recent[keys.isin(regular.index)])
        if pd.isna(spend):  # no regulars left at all: use what members spent
            spend = calculate.spend_per_visit(recent if len(recent) else bought)
        lost = calculate.lost_visits_per_month(old, new, spend)
        shown = months.loc[before + data.recent]
        table = shown.rename(columns={"regulars": "Regulars", "visits": "Visits by regulars",
                                      "joined": "New members"})
        table.index = pd.Index([m.strftime("%b %Y") for m in shown.index], name="Month")
        result.add(Finding(
            key="fewer_regulars",
            title="Regular customers are coming back less",
            saw=(f"Visits by regulars (members who came {REGULAR_VISITS} or more times in a month) went from "
                 f"{old:,.0f} a month ({_period(before)}) to {new:,.0f} ({_period(data.recent)}), "
                 f"{-change:.1f}% fewer. The number of regulars went from {months['regulars'][before].mean():,.0f} "
                 f"to {months['regulars'][data.recent].mean():,.0f} a month."),
            evidence=Evidence(
                table, _month_bars(shown, "visits", data.recent, "Visits by regulars a month"),
                (("sales.csv", len(bought[month.isin(before + data.recent)])),
                 ("customers.csv", len(data.customers))),
                f"{_period(before)} compared with {_period(data.recent)}"),
            money=_from_sales(data, lost, f"{old - new:,.0f} fewer visits a month x {_aed2(spend)} a visit",
                              f"Compared with {label}."),
            sure=sure, sure_why=why,
            reasons=("Regulars may be going somewhere else.",
                     "Waiting times, prices or a change in what you sell may play a part."),
            others=(SEASONS, "Members may have stopped showing their card, or moved away."),
            check_first=("Ask a few regulars who have not been in lately why.",
                         "Do staff still ask for the loyalty card every time?"),
            action="Try one reason to return for members, such as a stamp-card reward, and watch their visits."))
        break
    return result


# ---- Shared helpers ----

FILE_OF = {"expenses": "expenses.csv", "shifts": "staff_shifts.csv", "inventory": "inventory.csv",
           "customers": "customers.csv"}


def _cannot_run(result, data, needs_costs, months, file=None):
    if file and getattr(data, file) is None:
        result.not_checked = f"needs {FILE_OF[file]}"
    elif needs_costs and data.costs is None:
        result.not_checked = "needs item_costs.csv"
    elif len(data.months) < months:
        have = _months(len(data.months)) if data.months else "none"
        result.not_checked = f"needs {_months(months)} of sales, and this file has {have}"
    elif needs_costs and data.rows(data.recent)["unit_cost_aed"].isna().all():
        result.not_checked = "no recent sale has an item cost in item_costs.csv"
    return bool(result.not_checked)


def _note_missing_costs(result, data, products):
    if len(products):
        names = ", ".join(str(data.names[p]) for p in sorted(products))
        result.notes.append(f"Not checked for {names}: no item cost.")


def _less_sure_without_costs(sure, why, covers_pct):
    if covers_pct >= GOOD_COVERAGE_PCT:
        return sure, why
    lower = LEVELS[max(LEVELS.index(sure) - 1, 0)]
    return lower, f"{why} Only {covers_pct:.0f}% of its sales have a cost, so we are less sure."


def _less_sure_if_luck(sure, why, old, new):
    """Low when days differ so much from each other that the fall could be chance. Weekdays are compared like with like."""
    spread = [(t - t.groupby(t.index.day_of_week).transform("mean")).var() / max(1, len(t)) for t in (old, new)]
    if old.mean() - new.mean() >= CLEAR_DAY * math.sqrt(sum(spread)):  # also False when there are too few days
        return sure, why
    return "low", f"{why} But single days differ so much from each other that this could be chance."


def _earlier_periods(data):
    """What "now" is compared with: the 3 months just before, then the first 3 months.

    The first catches a recent fall. The second catches a slow one.
    """
    just_before = data.months[-2 * RECENT_MONTHS:-RECENT_MONTHS]
    first = data.months[:RECENT_MONTHS]
    periods = [(just_before, "the 3 months just before")]
    if first != just_before and not set(first) & set(data.recent):
        periods.append((first, "the first 3 whole months"))
    return periods


def _one_fall(result, problem):
    """The same fall seen from two starting points is one problem. Say so if nothing was compared."""
    result.smaller = [] if result.findings else result.smaller[:1]
    result.not_checked = problem
    if not problem:
        if result.number == 4:
            result.notes.append("Does not report smaller receipts when the number of receipts also "
                                f"fell by {STEADY_RECEIPTS_PCT}% or more. That is a different problem.")
        else:
            result.notes.append("Compares 3-month averages, so a drop that began in the last month or two may "
                                "not show yet.")
    return result


def _same_weekdays(data, months):
    """Sales on the weekdays that appear in every month, so Mondays meet Mondays."""
    rows = data.rows(months)
    weekday = rows["sold_at"].dt.day_of_week
    in_months = weekday.groupby(rows["sold_at"].dt.to_period("M")).agg(set)
    shared = set.intersection(*in_months) if len(in_months) == len(months) else set()
    return rows[weekday.isin(shared)], shared


def _in(rows, months):
    return rows[rows["sold_at"].dt.to_period("M").isin(months)]


def _month_table(rows, months):
    """An average day in each month, and how many days had sales."""
    table = pd.DataFrame({m: calculate.average_day(_in(rows, [m])) for m in months}).T
    table.insert(0, "days", [_in(rows, [m])["sold_at"].dt.normalize().nunique() for m in months])
    return table


def _how_sure_of_fall(data, by_month, before, figure=None):
    """High needs proof that it is not the season, which needs the same months of last year."""
    old, new = by_month[before], by_month[data.recent]
    clear = new.max() < old.min()
    if clear:
        why = "Every recent month was lower than every earlier month."
    elif (new < old.mean()).all():
        why = "Every recent month was below the earlier average, but not below every earlier month."
    else:
        return "low", "Only some of the recent months were lower."

    last_year = [m - 12 for m in data.recent]
    if not set(last_year) <= set(data.months):
        return "medium", why + " The same months of last year are not in the data, so it could be the season."
    change = None
    if figure is None:  # the monthly figures themselves are compared
        change = calculate.change_pct(by_month[last_year].mean(), by_month[data.recent].mean())
    else:
        rows, weekdays = _same_weekdays(data, last_year + data.recent)
        if weekdays:
            change = calculate.change_pct(calculate.average_day(_in(rows, last_year))[figure],
                                          calculate.average_day(_in(rows, data.recent))[figure])
    if change is not None:
        if change <= -REAL_CHANGE_PCT:
            return ("high" if clear else "medium"), why + " It is also lower than the same months last year."
    return "low", why + " But it is not clearly lower than the same months last year, so it may be the season."


def _from_sales(data, sales, formula, assumption):
    """Turn a gap in net sales into gross profit, so all findings are ranked in the same money."""
    margin = calculate.total(data.rows(data.recent))["margin_pct"]
    if margin > 0:
        return Money(calculate.profit_share(sales, margin),
                     f"{formula} x {margin:.1f}% margin. {assumption}")
    return Money(sales, f"{formula}. This is net sales, not profit, because there is no item cost. {assumption}",
                 kind="net sales")


def _run_length(flags):
    """How many times in a row the answer was yes, counting back from the latest month."""
    count = 0
    for flag in reversed(list(flags)):
        if not flag:
            break
        count += 1
    return count


def column_names():
    return {"days": "Days with sales", "net_sales": f"Net sales a day ({unit()})",
                "gross_profit": f"Gross profit a day ({unit()})", "receipts": "Receipts a day",
                "spend_per_receipt": f"Spending per receipt ({unit()})", "items_per_receipt": "Items per receipt"}


def _shown_months(months, columns):
    table = months[columns].rename(columns=column_names())
    table.index = pd.Index([m.strftime("%b %Y") for m in months.index], name="Month")
    return table


def _month_bars(months, column, recent, axis):
    return Bars(tuple(m.strftime("%b %Y") for m in months.index), tuple(months[column]),
                tuple(m.strftime("%b %Y") for m in recent), axis)


def how_much_more(pct):
    """"78% more", but from 100% up "3.8 times as much", because "16874% more" is hard to picture."""
    if pct < 100:
        return f"{pct:.0f}% more"
    times = 1 + pct / 100
    return (f"{times:,.0f}" if times >= 10 else f"{times:.1f}".removesuffix(".0")) + " times as much"


def _period(months):
    first, last = months[0].strftime("%b %Y"), months[-1].strftime("%b %Y")
    return first if first == last else f"{first} to {last}"


def _months(count):
    return "1 whole month" if count == 1 else f"{count} whole months"


def _day(when):
    return f"{when.day} {when.strftime('%b %Y')}"


def _aed(value):
    return f"{unit()} {value:,.0f}"


def _aed2(value):
    return f"{unit()} {value:,.2f}"
