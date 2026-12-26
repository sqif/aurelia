"""The ready-made questions on the Ask screen. No AI is used and nothing is sent anywhere.

Each question goes through the real analyst.ask(), so the figures, the refusals and the check on the words
are all real. Only the AI's two replies are stood in for, by our own code:
  its choice of calculations  the "picks" below
  its words                   a sentence WE wrote, filled in with the figures analyst.ask() supplies
This works for any business. If an owner's data does not suit a question, that question is left out.
"""

import re

import pandas as pd

from aurelia import analyst

MOST_FIGURES = 8  # shown under one answer
KEPT = "left for the owner"


def _pick(calculation, measures=(), when=None, before=None, check=0):
    day = lambda period, end: f"{period.end_time if end else period.start_time:%Y-%m-%d}" if period else ""  # noqa: E731
    return {"calculation": calculation, "measures": list(measures), "start": day(when, False), "end": day(when, True),
            "compare_start": day(before, False), "compare_end": day(before, True), "products": [], "check": check}


def _in(period):
    return f"from {period}" if " to " in period else f"in {period}"


def _profit(facts):
    say = lambda name, value: f"{name.replace('profit', 'loss')} was {value.replace('-', '')}" if "-" in value else f"{name} was {value}"  # noqa: E731
    said = " and ".join(say(f["measure"].lower(), f["value"]) for f in facts)
    return f"In {facts[0]['dates']}, {said}."


def _best(facts):
    best = facts[0]
    return f"{best['product']} had the highest {best['measure'].lower()}: {best['value']} {_in(best['dates'])}."


def _compared(facts):
    old, new = facts[:2]
    change = next((f["value"] for f in facts if f["measure"].endswith("(%)")), "no change")
    said = f"Net sales went from {old['value']} {_in(old['dates'])} to {new['value']} {_in(new['dates'])}."
    return said if change == "no change" else f"{said} Net sales {'rose' if change[0] == '+' else 'fell'} by {change[1:]}."


def _quote(title):
    return lambda facts: " ".join(f["value"] for f in facts if re.split(r"[.:] ", f["value"])[0] == title)


def _stand_in(pick, words):
    """Plays the AI's part."""
    def ai(system, data, schema):
        if "facts" in data:
            return {"answers_question": True, "answer": words(data["facts"])}
        return {"calculations": [pick]}
    return ai


def _list(business, months, recent, ranked, money, demo):
    """Each question: its text, a short name for the picture, a note, the pick, our words, and what the picture shows."""
    asked = []

    def add(question, short, about, pick, words, show=None):
        asked.append((question, short, about, pick, words, show or {}))

    full = [m for m in months if m.start_time >= business.first and m.end_time.normalize() <= business.last]
    known = [m for m in full if not pd.isna(months[m]["op"])]
    if full:
        m = (known or full)[-1]
        op = months[m]["op"]
        shown = {"value": op, "label": KEPT} if known else {"value": months[m]["net"], "label": "sales"}
        add(f"Did we make a profit in {m:%B %Y}?", "Profit",
            "Gross profit is what is left after paying for what was sold. Operating profit is what is left for the owner "
            "after the wages and other bills too.",
            _pick("total", ["gross_profit", "operating_profit"], m), _profit, {"from": f"{m}", "to": f"{m}", **shown})

    if len(business.labels) > 1:
        costed = business.costs is not None and business.lines["unit_cost_aed"].notna().any()
        add("Which product earned the most gross profit?" if costed else "Which product had the highest sales?", "Best product",
            "Gross profit is what is left after paying for what was sold." if costed else "",
            _pick("by_product", ["gross_profit" if costed else "net_sales"]), _best, {"product": True})

    if ranked:
        add("Which problem should I look at first?", "First problem", "The answer is AURELIA's biggest finding, word for word. "
            "Less certain findings are moved down.", _pick("findings"), _quote(business.safe(ranked[0].title)),
            {"finding": ranked[0].key})

    if len(recent) > 1:
        old, new = recent[-2:]
        add(f"How did sales in {new:%B %Y} compare with {old:%B %Y}?", "Sales change", "",
            _pick("compare", ["net_sales"], new, old), _compared,
            {"from": f"{old}", "to": f"{new}", "value": months[new]["net"], "label": "sales"})

    add("Is any data missing?", "Missing data", "", _pick("missing_data"), None)

    if demo and known:  # two examples of how AURELIA stops a bad answer
        after = business.last.to_period("M") + 1
        add(f"What was our profit in {after:%B %Y}?", "No data", "The files stop before this month, so AURELIA refuses instead of guessing.",
            _pick("total", ["gross_profit"], after), _profit)
        wrong = f"In {known[-1]:%B %Y}, gross profit was {money(round(months[known[-1]]['gross'] * 1.3, -3))}."
        add(f"How good was {known[-1]:%B %Y}?", "Wrong answer", f"We wrote a wrong answer on purpose, to show the check stop it. It said: \u201c{wrong}\u201d",
            _pick("total", ["gross_profit", "operating_profit"], known[-1]), lambda facts: wrong,
            {"from": f"{known[-1]}", "to": f"{known[-1]}", "value": months[known[-1]]["gross"], "label": "the real gross profit"})
    return asked


def build(business, view, recent, ranked, names, money, demo):
    """Every ready-made question with its answer, as plain lists for the screen.

    recent: the latest whole months. ranked: the findings, biggest first. demo: one of our own fake businesses.
    """
    months = {m.to_period("M"): {"net": a["net_sales"], "gross": a["gross_profit"],
                                 "op": view.operating_months.loc[m, "operating_profit"]} for m, a in view.months.iterrows()}
    by_label = {label: names[product] for product, label in business.labels.items()}
    made = []
    for question, short, about, pick, words, show in _list(business, months, recent, ranked, money, demo):
        answer = analyst.ask(question, business, _stand_in(pick, words), free=True)
        if answer.status == "failed" or answer.status == "blocked" and short != "Wrong answer":
            continue  # our sentence does not suit this business's data, so the question is not offered
        first, _, rest = answer.text.partition("\n")
        text = rest if first.startswith("Dates used:") else answer.text
        if answer.status == "blocked":
            text = "This answer did not pass AURELIA's check, so it is not shown. These are the figures AURELIA calculated."
        points = business.warnings if pick["calculation"] == "missing_data" else []
        if points:
            text = text.split(" Incomplete data:")[0] + " But some records are incomplete:"
        figures = [f for f in answer.facts if f.measure]
        if "product" in show:
            show = {"product": by_label[figures[0].subject]} if answer.status == "answered" else {}
        show = {k: round(float(v), 2) if k == "value" else v for k, v in show.items()}
        made.append({
            "q": question, "short": short, "about": about, "status": answer.status, "text": text, "points": points,
            "figures": [[f.subject, f.measure, f.period, f.text] for f in figures[:MOST_FIGURES]], "more": max(0, len(figures) - MOST_FIGURES),
            "sources": [[used.period, [list(file) for file in used.files]] for used in answer.evidence],
            "notes": [n for n in answer.notes if n != analyst.TOGETHER and n not in business.warnings and "Findings screen" not in n],
            "show": show if answer.status != "refused" else {}})
    return made
