"""The Overview screen must show exactly the figures calculate.py gives (step 3)."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from aurelia import calculate, charts, checks, overview, sample, settings

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def cafe():
    sales, costs = sample.load_sample()
    lines = calculate.line_figures(sales.clean, costs.clean, 5)
    return lines, overview.product_names(lines, costs.clean)


def expected_rows(lines, start, end, products):
    """The same filtering written the long way, to check the screen's version."""
    day = lines["sold_at"].dt.date
    keep = (day >= start) & (day <= end)
    if products:
        keep &= lines["product_id"].isin(products)
    return lines[keep]


FILTERS = [
    (date(2026, 1, 1), date(2026, 11, 30), []),
    (date(2026, 3, 10), date(2026, 5, 2), []),
    (date(2026, 1, 1), date(2026, 11, 30), 2),
    (date(2026, 6, 1), date(2026, 6, 1), 1),
]


@pytest.mark.parametrize("start, end, picked", FILTERS)
def test_charts_get_the_step_3_figures(cafe, start, end, picked):
    lines, names = cafe
    products = sorted(names)[:picked] if picked else []
    rows = expected_rows(lines, start, end, products)
    view = overview.figures(lines, start, end, products)

    pd.testing.assert_series_equal(view.total, calculate.total(rows))

    month = charts.profit_by_month(view.months).data[0]
    assert list(month.y) == list(calculate.by_month(rows)["gross_profit"])
    assert len(month.x) == len(calculate.by_month(rows))

    by_product = calculate.by_product(rows).rename(index=names)
    for chart, column in ((charts.profit_by_product, "gross_profit"), (charts.margin_by_product, "margin_pct")):
        trace = chart(view.products, names).data[0]
        assert dict(zip(trace.y, trace.x)) == by_product[column].to_dict()

    days = charts.sales_by_day(view.days).data[0]
    assert list(days.y) == list(calculate.by_day(rows)["net_sales"])


def test_a_figure_that_cannot_be_calculated_is_a_dash_not_zero():
    empty = float("nan")
    assert overview.money(empty) == overview.percent(empty) == "—"
    assert overview.money(0.0) == "AED 0.00"
    months = pd.DataFrame({"net_sales": [10.0], "item_cost": [empty], "gross_profit": [empty],
                           "margin_pct": [empty]}, index=[pd.Timestamp("2026-01-01")])
    figure = charts.profit_by_month(months)
    assert pd.isna(figure.data[0].y[0])
    assert [a.text for a in figure.layout.annotations] == ["—"]


def test_coverage_is_never_rounded_up_to_100():
    assert overview.coverage_note(100.0) is None
    assert "99.9%" in overview.coverage_note(99.99)
    assert overview.coverage_note(float("nan")) is None


def open_overview(monkeypatch, allowed=False, state=None):
    monkeypatch.setattr(settings, "uploads_allowed", lambda *args: allowed)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)
    for key, value in (state or {}).items():
        app.session_state[key] = value
    app.run()
    app.switch_page("screens/overview.py").run()
    assert not app.exception
    return app


def shown(app):
    return {m.label: m.value for m in app.metric}


def as_shown(total):
    return {"Net sales": overview.money(total["net_sales"]),
            "Item cost": overview.money(total["item_cost"]),
            "Gross profit": overview.money(total["gross_profit"]),
            "Margin": overview.percent(total["margin_pct"])}


def test_screen_shows_the_figures_labels_and_filters(monkeypatch, cafe):
    lines, names = cafe
    app = open_overview(monkeypatch)
    sales_figures = as_shown(calculate.total(lines))
    assert {label: shown(app)[label] for label in sales_figures} == sales_figures
    assert shown(app)["Net sales"] == "AED 1,657,770.48"
    assert any("FAKE DATA" in w.value for w in app.warning)
    # Operating profit is on this screen, so the caption says which figures are before running costs.
    assert any("Gross profit is before rent, wages and other expenses" in c.value for c in app.caption)

    first = sorted(names)[0]
    app.date_input[0].set_value((date(2026, 3, 1), date(2026, 3, 31)))
    app.multiselect[0].set_value([first])
    app.run()
    rows = expected_rows(lines, date(2026, 3, 1), date(2026, 3, 31), [first])
    assert shown(app) == as_shown(calculate.total(rows))  # one product: no operating profit
    assert any(c.value == "Before rent, wages and other expenses." for c in app.caption)


def test_own_files_with_a_missing_cost(monkeypatch):
    raw = pd.DataFrame({"receipt_id": ["A", "B"], "sold_at": ["2026-01-01", "2026-01-03"],
                        "product_id": ["X", "Y"], "quantity": ["1", "1"], "unit_price_aed": ["21", "21"]})
    costs = pd.DataFrame({"product_id": ["X"], "product_name": ["Tea"], "category": ["Drinks"],
                          "unit_cost_aed": ["6"], "effective_from": ["2026-01-01"]})
    own = {"sales": checks.check_sales(raw, {c: c for c in raw.columns}),
           "item_costs": checks.check_item_costs(costs, {c: c for c in costs.columns})}
    app = open_overview(monkeypatch, True, {"use_own": True, "own": own})
    warnings = " ".join(w.value for w in app.warning)
    assert "FAKE DATA" not in warnings
    assert "No cost in force" in warnings and "no sales" in warnings
    assert any("50.0%" in c.value for c in app.caption)

    app.multiselect[0].set_value(["Y"]).run()
    assert shown(app)["Item cost"] == shown(app)["Gross profit"] == shown(app)["Margin"] == "—"


def test_own_files_chosen_but_not_uploaded_shows_no_figures(monkeypatch):
    app = open_overview(monkeypatch, True, {"use_own": True})
    assert not app.metric
    assert any("Your data" in i.value for i in app.info)


def test_public_copy_ignores_own_files(monkeypatch):
    app = open_overview(monkeypatch, False, {"use_own": True})
    assert shown(app)["Net sales"] == "AED 1,657,770.48"
