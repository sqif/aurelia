"""The ready-made questions on the Ask screen. All data is invented."""

import json
from pathlib import Path

import pandas as pd
import pytest

import make_examples
from aurelia import answer_check, match, overview, report, sample
from aurelia.answer_check import Fact

WEB = Path(__file__).resolve().parent.parent / "web"


def example(name):
    text = (WEB / f"{name}.js").read_text(encoding="utf-8")
    return json.loads(text.split(f").{name} = ", 1)[1].rstrip().removesuffix(";"))


def own(products=3, costs=True, currency="USD", **flags):
    """A small shop that is not one of our examples: three whole months, with a steady rise in sales."""
    days = pd.date_range("2026-01-01", "2026-03-31")
    rows = [f"{d:%Y-%m-%d} 10:00,R{n}-{p},Thing {p},{1 + (d.month if p == 1 else 0)},{10 + p % 7}.00"
            for n, d in enumerate(days) for p in range(1, products + 1)]
    texts = {"sales": "Date,Order number,Product,Quantity,Unit price\n" + "\n".join(rows)}
    if costs:
        texts["item_costs"] = "Product,Unit cost\n" + "\n".join(f"Thing {p},4.00" for p in range(1, products + 1))
    tables = {kind: match.read_table(t.encode()) for kind, t in texts.items()}
    given = [(kind, t, match.guess_columns(t, kind)) for kind, t in tables.items()]
    made = report.build(match.prepare(given, **flags), "My shop", "business", currency, 0)
    return made, {q["short"]: q for q in made["ask"]}


@pytest.mark.parametrize("name, unit, count", [("tech", "USD", 7), ("cafe", "AED", 7)])
def test_every_example_answers_its_questions_in_its_own_currency(name, unit, count):
    made = example(name)
    assert len(made["ask"]) == count
    asked = {q["short"]: q for q in made["ask"]}
    shown = json.dumps(made["ask"], ensure_ascii=False)
    assert ("AED" in shown, "USD" in shown) == (unit == "AED", unit == "USD")
    assert ".csv" not in shown and "Findings screen" not in shown and "NaN" not in shown

    # The answers agree with the other tabs.
    best = made["products"][0]
    assert asked["Best product"]["show"] == {"product": best["name"]}
    assert f"{best['name']} had the highest gross profit: {unit} {best['gross']:,.2f}" in asked["Best product"]["text"]
    first = made["findings"][0]
    assert asked["First problem"]["show"] == {"finding": first["key"]} and asked["First problem"]["text"].startswith(first["title"])
    now, before = made["months"][-1], made["months"][-2]
    assert f"{unit} {before['net']:,.2f}" in asked["Sales change"]["text"] and f"{unit} {now['net']:,.2f}" in asked["Sales change"]["text"]
    assert asked["Missing data"]["points"] == made["warnings"]


def test_the_examples_show_a_refusal_and_a_stopped_answer():
    for name in ("tech", "cafe"):
        asked = {q["short"]: q for q in example(name)["ask"]}
        assert asked["No data"]["status"] == "refused" and not asked["No data"]["figures"]
        wrong = asked["Wrong answer"]
        assert wrong["status"] == "blocked" and wrong["figures"] and "on purpose" in wrong["about"]
        assert wrong["about"].split(" was ")[1].split(".00")[0] not in wrong["text"]


def test_a_loss_is_called_a_loss_and_a_missing_cost_is_not_guessed():
    assert "operating loss was AED 4,760.73" in {q["short"]: q for q in example("cafe")["ask"]}["Profit"]["text"]
    # A messier shop, only used for testing: one of its products has no cost.
    messy = make_examples.example(sample.SECOND, "Marigold Lane", "flower shop", **make_examples.CAFE_LIMITS)
    profit = {q["short"]: q for q in messy["ask"]}["Profit"]
    assert profit["status"] == "refused" and "Glass Vase" in profit["text"] and profit["show"] == {}


def test_an_owners_own_files_get_answers_without_our_two_demonstrations():
    made, asked = own()
    assert not made["fake"] and not {"No data", "Wrong answer"} & set(asked)
    # Thing 1 sells 1 + the month's number each day, at 11.00: 3 a day in February, 4 in March. The others sell 1, at 12.00 and 13.00.
    assert asked["Sales change"]["text"] == ("Net sales went from USD 1,624.00 in Feb 2026 to USD 2,139.00 in Mar 2026. "
                                             "Net sales rose by 31.7%.")
    assert asked["Best product"]["text"].startswith("Thing 1 had the highest gross profit: USD ")
    assert asked["Profit"]["status"] == "refused" and "expenses file is missing" in asked["Profit"]["text"]


def test_without_costs_the_best_product_is_judged_by_sales():
    _, asked = own(costs=False)
    assert asked["Best product"]["q"] == "Which product had the highest sales?" and "highest net sales" in asked["Best product"]["text"]


def test_many_products_are_no_problem_because_nothing_is_sent():
    _, asked = own(products=320)
    assert asked["Best product"]["status"] == "answered"
    assert len(asked["Best product"]["figures"]) == 8 and asked["Best product"]["more"] == 312


def test_the_check_uses_the_business_currency():
    facts = (Fact("", "Net sales", "USD 1,200.00", "May 2026"),)
    token = overview.CURRENCY.set("USD")
    try:
        assert not answer_check.problems("Net sales were USD 1,200.00.", facts, ("May 2026",), ())
        assert answer_check.problems("Net sales were AED 1,200.00.", facts, ("May 2026",), ())
        assert answer_check.problems("Net sales were USD 1,300.00.", facts, ("May 2026",), ())
        assert answer_check.problems("Net sales were EUR 1,200.00.", facts, ("May 2026",), ())
    finally:
        overview.CURRENCY.reset(token)
