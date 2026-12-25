"""Step 10: large rises read plainly, text is easy to read, and charts do not rely on colour alone."""

import tomllib
from pathlib import Path

import pandas as pd
import pytest

from aurelia import charts, findings

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("pct, words", [
    (8, "8% more"), (99, "99% more"), (100, "2 times as much"), (280, "3.8 times as much"),
    (16874, "170 times as much"),
])
def test_a_large_rise_is_said_in_times_not_per_cent(pct, words):
    assert findings.how_much_more(pct) == words


def _contrast(first, second):
    def light(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    high, low = sorted((light(first), light(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("text, background", [
    ("textColor", "backgroundColor"), ("textColor", "secondaryBackgroundColor"),
    ("grayTextColor", "backgroundColor"), ("yellowTextColor", "yellowBackgroundColor"),
    ("primaryColor", "backgroundColor"),
])
def test_text_colours_are_easy_to_read(text, background):
    theme = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))["theme"]
    assert _contrast(theme[text], theme[background]) >= 4.5  # the usual minimum for small text


def test_operating_profit_is_striped_so_colour_is_not_the_only_difference():
    index = pd.to_datetime(["2026-01-01"])
    months = pd.DataFrame({"net_sales": [2.0], "item_cost": [1.0], "gross_profit": [1.0], "margin_pct": [50.0]}, index)
    figure = charts.profit_by_month(months, pd.DataFrame({"operating_profit": [0.5]}, index))
    assert figure.data[1].marker.pattern.shape == "/"


def test_where_the_money_went_lies_on_its_side_so_phones_can_read_it():
    figures = {"net_sales": 100.0, "item_cost": 30.0, "expenses": 20.0, "wages": 25.0, "waste": 5.0,
               "operating_profit": 20.0}
    trace = charts.where_money_went(figures).data[0]
    assert trace.orientation == "h"
    assert list(trace.y)[0] == "Net sales<br>AED 100"
    assert list(trace.x) == [100.0, -30.0, -20.0, -25.0, -5.0, 20.0]
