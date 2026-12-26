"""The fake café's sample files: loading them, and recognising copies of our three fake businesses."""

from functools import lru_cache
from pathlib import Path

import pandas as pd

from aurelia import checks, load

ROOT = Path(__file__).resolve().parent.parent
SAMPLES, SECOND, TECH = ROOT / "sample_data", ROOT / "second_business", ROOT / "tech_company"
FAKE_LABEL = "**FAKE DATA:** Creekside Coffee does not exist. Every figure is invented."
SECOND_LABEL = "**FAKE DATA:** Marigold Lane (a flower shop) does not exist. Every figure is invented."
TECH_LABEL = "**FAKE DATA:** Halvora (a technology company) does not exist. Every figure is invented."


OTHER_KINDS = ("expenses", "inventory", "customers", "staff_shifts")


def _load(kind):
    raw = load.read_csv((SAMPLES / checks.FILE_NAMES[kind]).read_bytes())
    return checks.CHECKS[kind](raw, load.guess_mapping(raw.columns, kind))


def load_sample():
    """The checked sales and item costs of the fake café."""
    return [_load("sales"), _load("item_costs")]


def load_others():
    """The checked files added in step 6, by kind."""
    return {kind: _load(kind) for kind in OTHER_KINDS}


@lru_cache(maxsize=3)
def _keys(label):
    """Receipt and day pairs in one of our fake businesses."""
    if label == FAKE_LABEL:
        table = load.read_csv((SAMPLES / "sales.csv").read_bytes())
        return frozenset(zip(table["receipt_id"], table["sold_at"].str[:10]))
    if label == TECH_LABEL:
        table = load.read_csv((TECH / "FAKE_orders.csv").read_bytes())
        return frozenset(zip(table["Order No"], table["Ordered at"].str[:10]))
    table = load.read_csv((SECOND / "FAKE_till_export.csv").read_bytes())
    days = pd.to_datetime(table["Date & Time"].str[:10], format="%d/%m/%Y", errors="coerce")
    return frozenset(zip(table["Bill No"], days.dt.strftime("%Y-%m-%d")))


def fake_label(clean_sales):
    """The label to show when most of these sales are copied from a fake business of ours, else None."""
    pairs = set(zip(clean_sales["receipt_id"], clean_sales["sold_at"].dt.strftime("%Y-%m-%d")))
    return next((label for label in (FAKE_LABEL, SECOND_LABEL, TECH_LABEL) if len(pairs & _keys(label)) > len(pairs) / 2), None)
