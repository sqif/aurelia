"""Works out the two fake businesses for the start screen, with the same code an owner's files go through.

Run with:  python make_examples.py   (only needed after changing the checks or the sample data)
"""

import json
from pathlib import Path

from aurelia import match, report, sample

WEB = Path(__file__).resolve().parent / "web"
CAFE_LIMITS = {"margin_pct": 50, "waste_pct": 8, "staff": 2, "smallest": 500}  # the owner's choices for the café


def example(folder, name, kind, **limits):
    given = []
    for path in sorted(folder.glob("*.csv")):
        table = match.read_table(path.read_bytes())
        found = match.guess_kind(path.name, table)
        given.append((found, table, match.guess_columns(table, found)))
    made = report.build(match.prepare(given, day_first=True), name, kind, **limits)
    assert made["fake"], "The start screen may only show our own fake businesses."
    return made


def write(name, made):
    text = json.dumps(made, ensure_ascii=False, separators=(",", ":"))
    (WEB / f"{name}.js").write_text(
        "// Worked out by AURELIA's own code from FAKE data. Do not edit by hand: run make_examples.py.\n"
        f"(window.EXAMPLES = window.EXAMPLES || {{}}).{name} = {text};\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write("cafe", example(sample.SAMPLES, "Creekside Coffee", "café", **CAFE_LIMITS))
    write("flowers", example(sample.SECOND, "Marigold Lane", "flower shop", **CAFE_LIMITS))
    print("Done.")
