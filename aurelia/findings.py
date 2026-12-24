"""Checks 1 to 5: they look for problems, show the evidence and rank them.

Every AED figure comes from calculate.py. This file only compares figures with fixed rules.
Checks compare like with like: whole months only, and days with no sales are never counted as 0.
AURELIA sees what happened together. It cannot prove why, so reasons are always "not proven".
"""

import math
from dataclasses import dataclass, field

import pandas as pd

from aurelia import calculate, overview

# ---- The rules. The first two are the owner's choices, the rest are explained in PROGRESS.md ----
LOW_MARGIN_PCT = 50  # a product below this margin earns too little
SMALLEST_PROBLEM_AED = 500  # a month; smaller problems are counted but not shown
RECENT_MONTHS = 3  # "now" means the latest 3 whole months
REAL_CHANGE_PCT = 5  # smaller changes are treated as ordinary ups and downs
STEADY_RECEIPTS_PCT = 10  # receipts are "steady" when they moved less than this
WEAK_DAY_PCT = 15  # a weekday this far below similar weekdays is weak
WEAK_HOURS_PCT = 30  # one hour jumps around more than a whole day, so the gap must be bigger
PATTERN_SHARE = 0.65  # a weak day must be weak in at least this share of weeks
STRONG_SHARE, STRONG_WEEKS = 0.80, 8  # needed for "high"
GOOD_COVERAGE_PCT = 95  # with fewer sales that have a cost, we are less sure

LEVELS = ("low", "medium", "high")
WEIGHTS = {"high": 1.0, "medium": 0.75, "low": 0.5}  # ranking = money x weight

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
DAY_GROUPS = ((0, 1, 2, 3, 4), (5, 6))  # working days and the UAE weekend, never mixed
SEASONS = "Ramadan, Eid, school holidays or summer heat can change sales for a while."

NAMES = {
    1: "Popular products that earn little profit",
    2: "Profit falling over time",
    3: "Item cost rising while the price stays the same",
    4: "Spending per receipt falling while the number of receipts is steady",
    5: "Unusually weak days or hours",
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
    small: int = 0  # problems below SMALLEST_PROBLEM_AED
    notes: list = field(default_factory=list)

    @property
    def name(self):
        return NAMES[self.number]

    @property
    def status(self):
        if self.not_checked:
            return f"Not checked: {self.not_checked}"
        if self.findings:
            text = f"{len(self.findings)} found"
        else:
            text = "Checked, nothing found"
        if self.small:
            text += f" ({self.small} under AED {SMALLEST_PROBLEM_AED:,} a month not shown)"
        return text

    def add(self, finding):
        if finding.money.aed_per_month >= SMALLEST_PROBLEM_AED:
            self.findings.append(finding)
        else:
            self.small += 1


# ---- Running and ranking ----

def run_checks(lines, costs=None):
    """Run every check. lines come from calculate.line_figures. costs is None if the file is missing."""
    data = _Data(lines, costs)
    return [check(data) for check in (low_margin, falling_profit, rising_cost, falling_spend, weak_times)]


def ranked(results):
    """All findings, most important first: money x how sure we are."""
    found = [f for r in results for f in r.findings]
    return sorted(found, key=lambda f: (-f.score, f.key))


class _Data:
    """The sales, and which months are whole."""

    def __init__(self, lines, costs):
        self.lines, self.costs = lines, costs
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
    result = CheckResult(1)
    if _cannot_run(result, data, needs_costs=True, months=1):
        return result
    now = data.rows(data.recent)
    products = calculate.by_product(now)
    products["items"] = calculate.items_made(now)
    _note_missing_costs(result, data, products[products["costed_net_sales"] <= 0].index)
    popular = ((products["items"] >= products["items"].median())
               | (products["net_sales"] >= products["net_sales"].median()))
    cafe = calculate.total(now)

    for product, row in products[popular & (products["margin_pct"] < LOW_MARGIN_PCT)].iterrows():
        name = data.names[product]
        its_lines = data.lines[data.lines["product_id"] == product]
        by_month = calculate.by_month(its_lines)["margin_pct"].reindex(
            [m.start_time for m in data.months])
        lasted = _run_length(by_month < LOW_MARGIN_PCT)
        sure = "high" if lasted >= 3 else "medium" if lasted == 2 else "low"
        why = f"The margin was below {LOW_MARGIN_PCT}% in {_months(lasted)} in a row, up to the latest."
        sure, why = _less_sure_without_costs(sure, why, row["profit_covers_pct"])
        table = products.loc[[product], ["items", "net_sales", "item_cost", "gross_profit", "margin_pct"]]
        table = pd.concat([table.rename(index={product: name}),
                           cafe.to_frame("All products").T[["net_sales", "item_cost", "gross_profit",
                                                           "margin_pct"]]])
        table.loc["All products", "items"] = products["items"].sum()
        table = table.astype(float).rename(columns={
            "items": "Items sold", "net_sales": "Net sales (AED)", "item_cost": "Item cost (AED)",
            "gross_profit": "Gross profit (AED)", "margin_pct": "Margin (%)"}).rename_axis("Product")
        money = calculate.missing_margin_per_month(row, LOW_MARGIN_PCT, data.days())
        result.add(Finding(
            key=f"low_margin:{product}",
            title=f"{name} sells well but earns little",
            saw=(f"From {_period(data.recent)}, {name} was among the better-selling products "
                 f"({row['items']:,.0f} sold), but it kept only "
                 f"{row['margin_pct']:.1f}% of its net sales as gross profit. Your limit is {LOW_MARGIN_PCT}%, "
                 f"and all products together kept {cafe['margin_pct']:.1f}%."),
            evidence=Evidence(
                table, Bars((name, "Your limit", "All products"),
                            (row["margin_pct"], float(LOW_MARGIN_PCT), cafe["margin_pct"]), (name,), "Margin (%)"),
                (("sales.csv", int((now["product_id"] == product).sum())),
                 ("item_costs.csv", data.cost_rows([product]))), _period(data.recent)),
            money=Money(money, f"({LOW_MARGIN_PCT}% x {_aed(row['costed_net_sales'])} net sales - "
                               f"{_aed(row['gross_profit'])} gross profit) / {data.days()} days x 30.4 days. "
                               "It assumes the same number would still be sold."),
            sure=sure, sure_why=why,
            reasons=("The price may be too low for what the item costs to make.",
                     "The recipe or portion may use more, or dearer, ingredients than needed."),
            others=("It may be cheap on purpose, to bring people in who also buy other things.",
                    "The cost in item_costs.csv may be wrong or out of date."),
            check_first=(f"Is the cost of {name} in item_costs.csv correct?",
                         "Do people who buy it usually buy something else too?"),
            action=f"Review the price, portion or supplier of {name}."))
    return result


# ---- Check 2 ----

def falling_profit(data):
    result = CheckResult(2)
    if _cannot_run(result, data, needs_costs=True, months=2 * RECENT_MONTHS):
        return result
    problem = "no weekday has sales in every month"
    for before, label in _earlier_periods(data):
        rows, weekdays = _same_weekdays(data, before + data.recent)
        if not weekdays:
            continue
        old, new = _in(rows, before), _in(rows, data.recent)
        covers = min(calculate.total(old)["profit_covers_pct"], calculate.total(new)["profit_covers_pct"])
        if not covers >= GOOD_COVERAGE_PCT:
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
        change = calculate.change_pct(day_before["gross_profit"], day_now["gross_profit"])
        if not change <= -REAL_CHANGE_PCT:
            continue
        months = _month_table(rows, before + data.recent)
        sure, why = _how_sure_of_fall(data, months["gross_profit"], before, "gross_profit")
        margin_before = calculate.total(old)["margin_pct"]
        margin_now = calculate.total(new)["margin_pct"]
        result.add(Finding(
            key="falling_profit",
            title="Gross profit is falling",
            saw=(f"On an average day, gross profit went from {_aed(day_before['gross_profit'])} "
                 f"({_period(before)}) to {_aed(day_now['gross_profit'])} ({_period(data.recent)}), "
                 f"a fall of {-change:.1f}%. It happened at the same time as net sales per day went from "
                 f"{_aed(day_before['net_sales'])} to {_aed(day_now['net_sales'])}, and margin from "
                 f"{margin_before:.1f}% to {margin_now:.1f}%."),
            evidence=Evidence(
                _shown_months(months, ["days", "net_sales", "gross_profit", "receipts"]),
                _month_bars(months, "gross_profit", data.recent, "Gross profit on an average day (AED)"),
                (("sales.csv", len(rows)), ("item_costs.csv", data.cost_rows(rows["product_id"]))),
                f"{_period(before)} compared with {_period(data.recent)}"),
            money=Money(calculate.profit_fall_per_month(day_before, day_now, len(weekdays)),
                        f"({_aed(day_before['gross_profit'])} - {_aed(day_now['gross_profit'])}) a day x "
                        f"{calculate.open_days_per_month(len(weekdays)):.1f} days open a month. "
                        f"Compared with {label}."),
            sure=sure, sure_why=why,
            reasons=("Fewer visits, smaller purchases or higher item costs may each play a part.",
                     "Customers may be choosing products that earn less."),
            others=(SEASONS, "Roadworks, a new competitor or shorter opening hours may play a part."),
            check_first=("Which moved more: net sales or margin? The table shows both sales and profit.",
                         "Was the same dip there in the same months last year?"),
            action="Look at the products and days that fell most on the Overview screen, and pick one to fix first."))
        if result.findings:
            break
    return _one_fall(result, problem)


# ---- Check 3 ----

def rising_cost(data):
    result = CheckResult(3)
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
            "Cost per item (AED)": [first, latest], "Price per item without VAT (AED)": [price_before, price_now],
            "Items sold": [old["quantity"].sum(), new["quantity"].sum()],
            "Sold from": [_day(old["sold_at"].min()), _day(new["sold_at"].min())],
            "Sold until": [_day(old["sold_at"].max()), _day(new["sold_at"].max())],
        }, index=pd.Index(["First cost", "Latest cost"], name=name))
        result.add(Finding(
            key=f"rising_cost:{product}",
            title=(f"{name} costs more to make, but its price "
                   + ("stayed the same" if same_price else "did not keep up")),
            saw=(f"The cost of one {name} rose from {_aed2(first)} to {_aed2(latest)} ({rise:.0f}% more), "
                 f"while {price_text}. The cost has been higher since {_day(since)}."),
            evidence=Evidence(
                table, Bars(("Cost before", "Cost now", "Price before", "Price now"),
                            (first, latest, price_before, price_now), ("Cost now",), "AED per item, without VAT"),
                (("sales.csv", len(old) + len(new)), ("item_costs.csv", data.cost_rows([product]))),
                f"{_day(rows['sold_at'].min())} to {_day(rows['sold_at'].max())}"),
            money=Money(money, f"{_aed2(latest - first)} higher cost"
                               + (f" - {_aed2(price_now - price_before)} higher price" if price_now > price_before
                                  else "")
                               + f", x {calculate.per_month(made[product], data.days()):,.0f} sold a month "
                               f"(average of {_period(data.recent)}).", estimate=not whole),
            sure=sure, sure_why=f"The higher cost has lasted {weeks} weeks, up to the latest sale.",
            reasons=("The supplier may have raised the price of an ingredient.",
                     "The recipe, portion or packaging may have changed."),
            others=("The new cost may be a typing mistake, or an old cost may have been too low.",
                    "The rise may be short-lived, for example an ingredient out of season."),
            check_first=("Does the latest supplier invoice match the cost in item_costs.csv?",),
            action=f"Ask suppliers for a better price on {name}'s ingredients, or review its menu price."))
    return result


# ---- Check 4 ----

def falling_spend(data):
    result = CheckResult(4)
    if _cannot_run(result, data, needs_costs=False, months=2 * RECENT_MONTHS):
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
        if not (spend <= -REAL_CHANGE_PCT and abs(receipts) < STEADY_RECEIPTS_PCT):
            continue
        months = _month_table(rows, before + data.recent)
        sure, why = _how_sure_of_fall(data, months["spend_per_receipt"], before, "spend_per_receipt")
        sales = calculate.spend_fall_per_month(day_before, day_now, len(weekdays))
        fall = day_before["spend_per_receipt"] - day_now["spend_per_receipt"]
        a_month = day_now["receipts"] * calculate.open_days_per_month(len(weekdays))
        result.add(Finding(
            key="falling_spend",
            title="Customers spend less per visit",
            saw=(f"The average receipt went from {_aed2(day_before['spend_per_receipt'])} ({_period(before)}) to "
                 f"{_aed2(day_now['spend_per_receipt'])} ({_period(data.recent)}), {-spend:.1f}% less. "
                 f"It happened at the same time as the number of receipts stayed steady ({day_before['receipts']:.0f} a day, "
                 f"then {day_now['receipts']:.0f}) and items per receipt went from "
                 f"{day_before['items_per_receipt']:.2f} to {day_now['items_per_receipt']:.2f}. "
                 "Amounts are without VAT."),
            evidence=Evidence(
                _shown_months(months, ["days", "spend_per_receipt", "receipts", "items_per_receipt"]),
                _month_bars(months, "spend_per_receipt", data.recent, "Spending per receipt (AED, without VAT)"),
                (("sales.csv", len(rows)),), f"{_period(before)} compared with {_period(data.recent)}"),
            money=_from_sales(data, sales, f"{_aed2(fall)} less per receipt x {a_month:,.0f} receipts a month",
                              f"Compared with {label}."),
            sure=sure, sure_why=why,
            reasons=("Customers may be skipping extras such as food.",
                     "Customers may be choosing cheaper products."),
            others=(SEASONS, "Discounts, or more people paying separately, also make receipts smaller."),
            check_first=("Did items per receipt fall, or did people choose cheaper items?",
                         "Were there discounts or menu changes in these months?"),
            action="Try one simple offer, such as a drink with a pastry, and compare receipts before and after."))
        if result.findings:
            break
    return _one_fall(result, problem)


# ---- Check 5 ----

def weak_times(data):
    result = CheckResult(5)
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
            if whole.is_pattern(WEAK_DAY_PCT):
                chart = Bars(tuple(DAYS[d] for d in typical.index), tuple(typical), (DAYS[day],),
                             "Net sales on an average day (AED)")
                result.add(_weak_finding(
                    data, now, whole, day, peers, f"weak_day:{day}", f"{DAYS[day]}s are unusually weak",
                    f"{DAYS[day]}s", who, chart))
                continue  # its hours are part of the same problem
            for block in _weak_hours(hours, day, peers):
                gap = _Gap(hours[block].sum(axis=1), day, peers)
                if not gap.is_pattern(WEAK_HOURS_PCT):
                    continue
                span = f"{block[0]:02d}:00 to {block[-1] + 1:02d}:00"
                chart = Bars(tuple(DAYS[d] for d in group), tuple(gap.average[d] for d in group), (DAYS[day],),
                             f"Net sales {span} (AED)")
                result.add(_weak_finding(
                    data, now, gap, day, peers, f"weak_hours:{day}:{block[0]}-{block[-1]}",
                    f"{DAYS[day]}s from {span} are unusually weak", f"{DAYS[day]}s from {span}", who, chart))
    return result


class _Gap:
    """How one weekday compares with similar weekdays, on average and week by week."""

    def __init__(self, sales, day, peers):
        weekday = sales.index.day_of_week
        self.average = sales.groupby(weekday).mean()
        self.count = sales.groupby(weekday).size()
        self.weak, self.usual = self.average[day], self.average[peers].mean()
        self.pct = -calculate.change_pct(self.usual, self.weak)
        weeks = pd.DataFrame({"sales": sales.to_numpy(), "weekday": weekday,
                              "week": sales.index - pd.to_timedelta(weekday, unit="D")})
        weeks = weeks.pivot(index="week", columns="weekday", values="sales")
        both = pd.DataFrame({"day": weeks[day], "peers": weeks[peers].mean(axis=1)}).dropna()
        self.weeks, self.below = len(both), int((both["day"] < both["peers"]).sum())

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
    table = pd.DataFrame({"Average net sales (AED)": [gap.average[d] for d in group],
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


# ---- Shared helpers ----

def _cannot_run(result, data, needs_costs, months):
    if needs_costs and data.costs is None:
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
    result.small = 0 if result.findings else min(result.small, 1)
    result.not_checked = problem
    if not problem:
        if result.number == 4:
            result.notes.append("Only reports a fall in spending while the number of receipts moves less than "
                                f"{STEADY_RECEIPTS_PCT}%. If receipts rise or fall more than that, a drop in "
                                "spending per receipt is not reported.")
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


def _how_sure_of_fall(data, by_month, before, figure):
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
    rows, weekdays = _same_weekdays(data, last_year + data.recent)
    if weekdays:
        change = calculate.change_pct(calculate.average_day(_in(rows, last_year))[figure],
                                      calculate.average_day(_in(rows, data.recent))[figure])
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


COLUMN_NAMES = {"days": "Days with sales", "net_sales": "Net sales a day (AED)",
                "gross_profit": "Gross profit a day (AED)", "receipts": "Receipts a day",
                "spend_per_receipt": "Spending per receipt (AED)", "items_per_receipt": "Items per receipt"}


def _shown_months(months, columns):
    table = months[columns].rename(columns=COLUMN_NAMES)
    table.index = pd.Index([m.strftime("%b %Y") for m in months.index], name="Month")
    return table


def _month_bars(months, column, recent, axis):
    return Bars(tuple(m.strftime("%b %Y") for m in months.index), tuple(months[column]),
                tuple(m.strftime("%b %Y") for m in recent), axis)


def _period(months):
    first, last = months[0].strftime("%b %Y"), months[-1].strftime("%b %Y")
    return first if first == last else f"{first} to {last}"


def _months(count):
    return "1 whole month" if count == 1 else f"{count} whole months"


def _day(when):
    return f"{when.day} {when.strftime('%b %Y')}"


def _aed(value):
    return f"AED {value:,.0f}"


def _aed2(value):
    return f"AED {value:,.2f}"
