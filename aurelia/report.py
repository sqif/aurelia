"""Turns one business's checked files into everything the screen shows. All maths stays in calculate.py."""

import math
import re

import pandas as pd

from aurelia import analyst, calculate, checks, extras, findings, match, overview, questions, sample

FILE_WORDS = {"sales.csv": "sales file", "item_costs.csv": "item costs file", "expenses.csv": "expenses file",
              "inventory.csv": "stock counts file", "customers.csv": "customers file", "staff_shifts.csv": "staff shifts file"}


def plain(text):
    """'sales.csv: 3 rows' becomes 'Sales file: 3 rows', because an owner's file can have any name."""
    for name, words in FILE_WORDS.items():
        text = re.sub(rf"^{re.escape(name)}", words.capitalize(), text)
        text = text.replace(f"in {name}", f"in the {words}").replace(f" a {name}", f" a {words}").replace(name, f"the {words}")
    return text.replace("customer_id column", "customer column")


def suggest_rules(lines, receipts_known=True, **chosen):
    """Limits that fit the size and type of business. Anything the owner chose is kept."""
    total, months = calculate.total(lines), max(1, (lines["sold_at"].max() - lines["sold_at"].min()).days / calculate.DAYS_IN_MONTH)
    margin = total["margin_pct"]
    # Ten points under the business's own average, so a food shop and a hair salon are not judged alike.
    limit = findings.LOW_MARGIN_PCT if pd.isna(margin) else max(5, 5 * math.floor((margin - 10) / 5))
    rules = {"margin_pct": limit, "staff": 1, "smallest": _round_number(0.004 * total["net_sales"] / months)}
    rules.update({k: v for k, v in chosen.items() if v is not None})
    return findings.Rules(receipts_known=receipts_known, **rules)


def _round_number(value):
    """The nearest of 1, 2, 5, 10, 20, 50, 100 and so on."""
    if not value > 1:
        return 1
    size = 10 ** math.floor(math.log10(value))
    return min((size * n for n in (1, 2, 5, 10)), key=lambda n: abs(n - value))


def _r(value, digits=2):
    return None if value is None or pd.isna(value) or math.isinf(value) else round(float(value), digits)


def _finding(f):
    table = f.evidence.table.copy()
    for c in table:
        if pd.api.types.is_numeric_dtype(table[c]):
            table[c] = [overview.number(v, c) for v in table[c]]
    named, chart = table.index.name is not None, f.evidence.chart
    return {
        "key": f.key, "title": f.title, "saw": plain(f.saw), "aed": _r(f.money.aed_per_month, 0), "estimate": f.money.estimate,
        "kind": f.money.kind, "formula": plain(f.money.formula), "sure": f.sure, "why": plain(f.sure_why),
        "reasons": [plain(t) for t in f.reasons], "others": [plain(t) for t in f.others],
        "check": [plain(t) for t in f.check_first], "action": plain(f.action), "period": f.evidence.period,
        "sources": [[FILE_WORDS.get(name, name), rows] for name, rows in f.evidence.sources],
        "chart": {"axis": chart.axis, "bars": [[str(l), _r(v), l in chart.marked] for l, v in zip(chart.labels, chart.values)]},
        "table": {"cols": [table.index.name] * named + [str(c) for c in table.columns],
                  "rows": [[str(i)] * named + [str(c) for c in row] for i, row in zip(table.index, table.values)]}}


def _in_plain_words(asked):
    """No file names in the answers, and a capital letter after each full stop."""
    for one in asked:
        one["text"] = re.sub(r"(?<=[.:] )the (?=\w+ (?:\w+ )?file\b)", "The ", plain(one["text"]))
        one["notes"], one["points"] = [plain(n) for n in one["notes"]], [plain(p) for p in one["points"]]
        one["sources"] = [[when, [[FILE_WORDS.get(name, name), rows] for name, rows in used]] for when, used in one["sources"]]
    return asked


def _without_vat_words(part):
    if isinstance(part, str):
        return re.sub(r",? without VAT", "", part.replace(" Amounts are without VAT.", ""))
    if isinstance(part, dict):
        return {k: _without_vat_words(v) for k, v in part.items()}
    return [_without_vat_words(v) for v in part] if isinstance(part, list) else part


def build(files, name, kind, currency="AED", vat=calculate.DEFAULT_VAT_PERCENT, told=None, **limits):
    """files comes from match.prepare. Returns plain lists and numbers, ready to send to the screen.

    told: the optional things the owner added (closed, events, goal, note, daily). See extras.py.
    """
    token = overview.CURRENCY.set(currency)
    try:
        return _build(files, name, kind, currency, vat, told or {}, limits)
    finally:
        overview.CURRENCY.reset(token)


def _build(files, name, kind, currency, vat, told, limits):
    sales, others = files.sales, files.others
    costs = files.costs if files.costs and files.costs.can_continue else None
    lines = calculate.line_figures(sales.clean, costs.clean if costs else None, vat)
    rules = suggest_rules(lines, files.receipts_known, **limits)
    running = calculate.RunningCosts(lines, others["expenses"], others["inventory"], others["staff_shifts"], none=files.none)
    first, last = lines["sold_at"].min().normalize(), lines["sold_at"].max().normalize()
    view = overview.figures(lines, first, last, [], running)

    def rows(kind_):
        result = others[kind_]
        return result.clean if result and result.can_continue else None

    results = findings.run_checks(lines, costs.clean if costs else None, rows("expenses"), rows("inventory"),
                                  rows("staff_shifts"), rows("customers"), rules)
    in_costs = costs.clean if costs else pd.DataFrame({"product_id": [], "product_name": [], "effective_from": []})
    in_sales = pd.DataFrame({"product_id": files.names.index, "product_name": files.names.to_numpy(),
                             "effective_from": pd.Timestamp("1900-01-01")})
    names = overview.product_names(lines, pd.concat([in_sales, in_costs[in_sales.columns]], ignore_index=True)
                                   if len(in_costs) else in_sales)

    # "Now" is the latest three whole months, the same as in the checks. Short files use everything they have.
    whole = findings._Data(lines, None).recent
    start, end = (whole[0].start_time, whole[-1].end_time.normalize()) if whole else (first, last)
    recent = lines[lines["sold_at"].dt.normalize().between(start, end)]
    now, sold, sold_now = calculate.by_product(recent), lines.groupby("product_id")["quantity"].sum(), \
        recent.groupby("product_id")["quantity"].sum()
    label = f"{start:%b %Y}" if len(whole) == 1 else f"{start:%b %Y} to {end:%b %Y}" if whole else "the whole period"

    issues = list(files.notes) + checks.all_issues(sales, costs, others)
    if told.get("closed"):
        issues = extras.closed_days(issues, sales.clean, told["closed"])
    problems = [_finding(f) for f in findings.ranked(results)]
    near = extras.near(told.get("events", ()), start - pd.DateOffset(months=len(whole)), end)
    for problem in problems:
        problem["others"] += near
    if not vat:  # there is no tax in these prices, so the words about it would only confuse
        problems = _without_vat_words(problems)
    if files.costs and not costs:
        issues += [i for i in files.costs.issues if i.level != "Note"]
    aside = {"Sales": sales, "Item costs": files.costs, **{match.KINDS[k]["label"]: r for k, r in others.items()}}
    seen = lambda *levels: list(dict.fromkeys(plain(i.message) for i in issues if i.level in levels))  # noqa: E731
    fake = bool(files.receipts_known and sample.fake_label(sales.clean))
    unneeded = [kind_ for kind_, cost in (("staff_shifts", "wages"), ("inventory", "waste")) if cost in files.none]
    business = analyst.Business(sales, costs, others, vat, names, running, results, seen("Stop", "Warning"), unneeded)
    asked = _in_plain_words(questions.build(business, view, whole, findings.ranked(results), names, overview.money, fake))
    return {
        "kind": kind, "name": name, "currency": currency, "vat": vat,
        "fake": fake,
        "rules": {"margin": rules.margin_pct, "waste": rules.waste_pct, "staff": rules.staff, "smallest": rules.smallest},
        "from": f"{first:%Y-%m-%d}", "to": f"{last:%Y-%m-%d}",
        "recent": {"from": f"{start:%Y-%m-%d}", "to": f"{end:%Y-%m-%d}", "days": (end - start).days + 1, "label": label},
        "missing": [[plain(reason), len(days)] for reason, days in view.missing],
        "warnings": seen("Stop", "Warning"), "notes": seen("Note"),
        "used": [[label_, len(r.clean), len(r.rejected)] for label_, r in aside.items() if r],
        "total": {k: _r(v) for k, v in view.total.items()},
        "operating": {k: _r(v) for k, v in view.operating.items()},
        "months": [{"m": f"{m:%b}", "ym": f"{m:%Y-%m}", "net": _r(a.net_sales), "gross": _r(a.gross_profit),
                    "op": _r(view.operating_months.loc[m, "operating_profit"])} for m, a in view.months.iterrows()],
        "days": [[f"{d:%Y-%m-%d}", _r(a.net_sales, 0), _r(a.gross_profit, 0)] for d, a in view.days.iterrows()],
        "products": sorted(({"id": i, "name": names[i], "net": _r(a.net_sales), "gross": _r(a.gross_profit),
                             "margin": _r(a.margin_pct, 1), "units": _r(sold[i]), "rnet": _r(now["net_sales"].get(i)),
                             "rcost": _r(now["item_cost"].get(i)), "runits": _r(sold_now.get(i, 0))}
                            for i, a in view.products.iterrows()), key=lambda p: (-(p["gross"] or 0), -p["net"])),
        "checks": [{"n": c.number, "name": c.name, "status": plain(c.status), "notes": [plain(n) for n in c.notes]} for c in results],
        "findings": problems,
        "ask": asked if vat else _without_vat_words(asked),
        "told": {"events": told.get("events", []), "note": told.get("note", ""), "goal": extras.goal(lines, told.get("goal")),
                 "links": extras.links(lines, told.get("daily", ()), told.get("day_first"))},
    }
