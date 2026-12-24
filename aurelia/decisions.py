"""The approval log. It adds one line for each decision and can do nothing else.

On the owner's laptop the log is decisions.csv, which Git ignores. On the public site there is no
file: the screen keeps decisions in the visitor's session, which is forgotten when they leave.
"""

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOG_FILE = Path(__file__).resolve().parent.parent / "decisions.csv"
COLUMNS = ("decided_at", "decision", "title", "aed_per_month", "sure", "note", "data", "key")
CHOICES = ("Approved", "Rejected")
DUBAI = timezone(timedelta(hours=4))


def entry(finding, decision, note="", data="", now=None):
    """One line for the log. It copies the finding, so the log still makes sense later."""
    if decision not in CHOICES:
        raise ValueError(f"A decision must be one of {CHOICES}.")
    now = now or datetime.now(DUBAI)
    return {"decided_at": now.strftime("%Y-%m-%d %H:%M"), "decision": decision, "title": finding.title,
            "aed_per_month": f"{finding.money.aed_per_month:.2f}", "sure": finding.sure,
            "note": note.strip(), "data": data, "key": finding.key}


def save(line, path=None):
    """Add one line to the end of the file. Earlier lines are never changed."""
    path = Path(path or LOG_FILE)
    is_new = not path.exists() or path.stat().st_size == 0
    # utf-8-sig lets Excel show Arabic letters correctly
    with open(path, "a", newline="", encoding="utf-8-sig" if is_new else "utf-8") as f:
        writer = csv.DictWriter(f, COLUMNS)
        if is_new:
            writer.writeheader()
        writer.writerow(line)


def load(path=None):
    """Every decision, oldest first. An empty list when there is no log yet."""
    path = Path(path or LOG_FILE)
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if rows and not set(COLUMNS) <= set(reader.fieldnames):
        raise ValueError(f"{path.name} does not have the expected columns.")
    return [{c: row[c] or "" for c in COLUMNS} for row in rows]


def latest(log, key, data):
    """The newest decision about one finding, or None."""
    return next((d for d in reversed(log) if d["key"] == key and d["data"] == data), None)
