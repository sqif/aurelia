"""Works out the three fake businesses for the start screen, with the same code an owner's files go through.

Run with:  python make_examples.py   (only needed after changing the checks or the sample data)
"""

import json
from pathlib import Path

from aurelia import extras, match, report, sample

WEB = Path(__file__).resolve().parent / "web"
CAFE_LIMITS = {"margin_pct": 50, "waste_pct": 8, "staff": 2, "smallest": 500}  # the owner's choices for the café
TECH_LIMITS = {"margin_pct": 40, "waste_pct": 8, "staff": 2, "smallest": 5000}
# What an owner could add by hand. Invented, like everything else about Halvora.
TECH_TOLD = {"goal": 2_500_000, "events": [{"what": "New prices from the storage supplier", "from": "2026-07-01", "to": "2026-07-01"},
                                           {"what": "Autumn product launch", "from": "2026-10-06", "to": "2026-10-09"}]}


def example(folder, name, kind, currency="AED", vat=5, told=None, **limits):
    given, daily = [], []
    for path in sorted(folder.glob("*.csv")):
        table = match.read_table(path.read_bytes())
        found = match.guess_kind(path.name, table)
        if found:
            given.append((found, table, match.guess_columns(table, found)))
        else:  # visitors and adverts by day
            daily.append((path.name, table, extras.guess_columns(table)))
    made = report.build(match.prepare(given, day_first=True), name, kind, currency, vat, {**(told or {}), "daily": daily}, **limits)
    assert made["fake"], "The start screen may only show our own fake businesses."
    return made


def write(name, made):
    text = json.dumps(made, ensure_ascii=False, separators=(",", ":"))
    (WEB / f"{name}.js").write_text(
        "// Worked out by AURELIA's own code from FAKE data. Do not edit by hand: run make_examples.py.\n"
        f"(window.EXAMPLES = window.EXAMPLES || {{}}).{name} = {text};\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write("tech", example(sample.TECH, "Halvora", "technology company", "USD", 0, TECH_TOLD, **TECH_LIMITS))
    write("cafe", example(sample.SAMPLES, "Creekside Coffee", "café", **CAFE_LIMITS))
    write("flowers", example(sample.SECOND, "Marigold Lane", "flower shop", **CAFE_LIMITS))
    print("Done.")
