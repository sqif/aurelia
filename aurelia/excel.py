"""Reads Excel (.xlsx) files with Python's own tools. An .xlsx file is a zip folder of small XML files.

Only the values are read: no formulas are run, and no macros. Each sheet becomes a list of rows of text.
"""

import io
import re
import zipfile
from datetime import datetime, timedelta
from functools import lru_cache
from xml.etree import ElementTree

from aurelia.load import LoadError

BIGGEST = 400 * 1024 * 1024  # once unpacked, so that a small file cannot fill the computer's memory
MOST_SHEETS, MOST_COLUMNS = 20, 200
HELP = "In Excel, use File, Save As, and choose Excel Workbook (.xlsx) or CSV."
DATE_FORMATS = {*range(14, 23), *range(27, 37), *range(45, 48), *range(50, 59)}  # Excel's own numbers for date styles


def is_old_excel(data):
    """An .xls file, or a workbook with a password."""
    return data[:4] == b"\xd0\xcf\x11\xe0"


@lru_cache(maxsize=4)  # the page sends a file again when it is analysed, so the last few are remembered until the app closes
def sheets(data):
    """[(sheet name, rows)], for every visible sheet that has something in it. Do not change the rows."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            if sum(i.file_size for i in book.infolist()) > BIGGEST:
                raise LoadError("This Excel file is too big to open. Save the sheet you need as a CSV file.")
            return _sheets(book)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, ValueError, RuntimeError, NotImplementedError) as error:
        raise LoadError(f"This Excel file could not be opened. {HELP}") from error


def _parse(book, path):
    text = book.read(path)
    if b"<!DOCTYPE" in text[:2000]:
        raise ValueError("not a normal workbook")
    root = ElementTree.fromstring(text)
    for part in root.iter():
        part.tag = part.tag.rsplit("}", 1)[-1]  # the long web address in front of every name is not needed
    return root


def _sheets(book):
    names = set(book.namelist())
    root = _parse(book, "xl/workbook.xml")
    links = {r.get("Id"): r.get("Target", "") for r in _parse(book, "xl/_rels/workbook.xml.rels")}
    old_calendar = any(p.get("date1904") in ("1", "true") for p in root.iter("workbookPr"))
    words = [_text(s) for s in _parse(book, "xl/sharedStrings.xml").iter("si")] if "xl/sharedStrings.xml" in names else []
    dates = _date_styles(book) if "xl/styles.xml" in names else set()
    found = []
    for sheet in list(root.iter("sheet"))[:MOST_SHEETS]:
        target = links.get(next((v for k, v in sheet.attrib.items() if k.endswith("}id")), ""), "")
        path = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
        if sheet.get("state", "visible") == "visible" and path in names and "worksheet" in path:
            rows = _rows(_parse(book, path), words, dates, datetime(1904, 1, 1) if old_calendar else datetime(1899, 12, 30))
            if rows:
                found.append((sheet.get("name", ""), rows))
    return found


def _text(part):
    """All the words in a cell, without the reading help that Japanese files can hold."""
    helpers = {t for h in part.iter("rPh") for t in h.iter("t")}
    return "".join(t.text or "" for t in part.iter("t") if t not in helpers)


def _date_styles(book):
    """The numbers of the cell styles that show a date or a time."""
    root = _parse(book, "xl/styles.xml")
    own = {int(f.get("numFmtId")) for f in root.iter("numFmt")
           if re.search(r"[ymdhs]", re.sub(r'"[^"]*"|\\.|\[[^\]]*\]', "", f.get("formatCode", "")).lower())}
    styles = next(iter(root.iter("cellXfs")), [])
    return {i for i, x in enumerate(styles) if int(x.get("numFmtId", 0)) in DATE_FORMATS | own}


@lru_cache(maxsize=1000)
def _column(letters):
    """'B' is column 1, counted from 0."""
    number = 0
    for letter in letters:
        number = number * 26 + ord(letter) - 64
    return number - 1


def _rows(root, words, dates, start):
    rows = []
    for row in root.iter("row"):
        cells = {}
        for place, cell in enumerate(row.iter("c")):
            at = _column(cell.get("r").rstrip("0123456789")) if cell.get("r") else place
            if at < MOST_COLUMNS:
                cells[at] = _value(cell, words, dates, start)
        rows.append([cells.get(i, "") for i in range(max(cells, default=-1) + 1)])
    used = [i for i in range(max(map(len, rows), default=0)) if any(i < len(r) and r[i].strip() for r in rows)]
    return [[r[i] if i < len(r) else "" for i in used] for r in rows if any(c.strip() for c in r)]


def _value(cell, words, dates, start):
    kind, inside = cell.get("t", "n"), cell.find("v")
    value = "" if inside is None else inside.text or ""
    if kind == "inlineStr":
        return _text(cell)
    if kind == "s":
        return words[int(value)] if value else ""
    if kind == "e":
        return ""  # #N/A and other errors are empty cells
    if kind != "n" or not value:
        return value
    number = float(value)
    if int(cell.get("s", 0)) in dates:
        when = start + timedelta(seconds=round(number * 86400))
        if number < 1:
            return f"{when:%H:%M:%S}"
        return f"{when:%Y-%m-%d}" if number % 1 == 0 else f"{when:%Y-%m-%d %H:%M:%S}"
    return str(int(number)) if number.is_integer() and abs(number) < 1e15 else f"{number:.12g}"
