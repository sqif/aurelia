"""The fake café's sample files: loading them, and recognising copies of them."""

from functools import lru_cache
from pathlib import Path

from aurelia import checks, load

SAMPLES = Path(__file__).resolve().parent.parent / "sample_data"
FAKE_LABEL = "**FAKE DATA:** Creekside Coffee does not exist. Every figure is invented."


def load_sample():
    """The checked sales and item costs of the fake café."""
    results = []
    for kind, check in (("sales", checks.check_sales), ("item_costs", checks.check_item_costs)):
        raw = load.read_csv((SAMPLES / checks.FILE_NAMES[kind]).read_bytes())
        results.append(check(raw, load.guess_mapping(raw.columns, kind)))
    return results


@lru_cache(maxsize=1)
def _sample_keys():
    """Receipt and day pairs in the fake café."""
    table = load.read_csv((SAMPLES / "sales.csv").read_bytes())
    return frozenset(zip(table["receipt_id"], table["sold_at"].str[:10]))


def looks_fake(clean_sales):
    """True when most of these sales are copied from the fake café."""
    pairs = set(zip(clean_sales["receipt_id"], clean_sales["sold_at"].dt.strftime("%Y-%m-%d")))
    return len(pairs & _sample_keys()) > len(pairs) / 2
