"""Reads any business's files: guesses what each file is, matches its columns, and tidies how things are written.

Every till, shop system and spreadsheet names its columns differently. This file turns them into the
six tables that checks.py knows. It never invents a figure: what is missing stays missing, and
everything it had to assume is written down as a note for the owner.
"""

import csv
import io
import re
import unicodedata
from dataclasses import dataclass

import pandas as pd

from aurelia import checks, excel, load
from aurelia.checks import Issue


@dataclass(frozen=True)
class Field:
    name: str  # our name for the column
    label: str  # what the owner reads
    type: str  # "date", "time", "number" or "text"
    words: tuple  # other names for it, the most usual first


def _f(name, label, type_, words):
    return Field(name, label, type_, tuple(w.strip() for w in words.split(",")))


DATE_WORDS = "date, day, date & time, datetime, timestamp, created at, created"
KINDS = {
    "sales": {
        "label": "Sales", "why": "What was sold, when and for how much. This one is needed.",
        "file_words": "sale till order transaction receipt invoice pos",
        "fields": (
            _f("sold_at", "Date of the sale", "date", "sold at, sale date, order date, transaction date, invoice date, "
               "bill date, date of sale, date sold, purchase date, paid at, " + DATE_WORDS),
            _f("time", "Time (if in its own column)", "time", "time, sale time, order time, transaction time, time of sale, hour"),
            _f("product_name", "Product or service name", "text", "product name, item name, product, item, description, "
               "lineitem name, product title, title, service, service name, menu item, article, treatment, product description, "
               "item description, name"),
            _f("product_id", "Product code", "text", "product id, sku, product code, item code, item id, code, barcode, "
               "stock code, lineitem sku, upc, plu, article number, part number, item number, item no, product no, ref"),
            _f("quantity", "How many", "number", "quantity, qty, units, units sold, quantity sold, qty sold, items sold, count, "
               "lineitem quantity, number sold, pcs, pieces, no of items, amount sold"),
            _f("unit_price_aed", "Price of one", "number", "unit price aed, unit price, price, price each, price per unit, "
               "selling price, sale price, item price, lineitem price, retail price, rate, price per item"),
            _f("total", "Total for the line", "number", "total, line total, total price, line amount, total amount, amount, "
               "gross sales, net sales, sales amount, sales, subtotal, sub total, revenue, value, total sales, amount paid, paid, "
               "fee, turnover"),
            _f("own_cost", "What one costs you", "number", "unit cost, cost per item, cost price, cost each, cost per unit, "
               "buying price, purchase price, item cost, cost, wholesale price"),
            _f("receipt_id", "Receipt or order number", "text", "receipt id, receipt no, receipt number, receipt, order id, "
               "order number, order no, order, bill no, bill number, invoice no, invoice number, invoice, transaction id, "
               "transaction number, transaction, ticket, ticket number, sale id, check number, booking id, booking, name"),
            _f("customer_id", "Customer", "text", "customer id, customer, member card, customer number, client id, client, "
               "member id, loyalty id, loyalty card, customer code, account, account id, account number, customer name, client name, member, card"),
        ),
        "needs": (("sold_at",), ("product_name", "product_id"), ("unit_price_aed", "total")),
    },
    "item_costs": {
        "label": "What each product costs you", "why": "Needed for profit. Without it, AURELIA can only show sales.",
        "file_words": "cost product price catalog catalogue supplier",
        "fields": (
            _f("product_name", "Product name", "text", "product name, item name, product, item, description, title, name, article, "
               "product title, service"),
            _f("product_id", "Product code", "text", "product id, sku, product code, item code, item id, code, barcode, stock code, "
               "variant sku, upc, plu, article number, part number, item number, ref"),
            _f("unit_cost_aed", "What one costs you", "number", "unit cost aed, unit cost, cost, cost per item, cost price, "
               "cost each, cost per unit, buying price, purchase price, item cost, wholesale price, supplier price"),
            _f("category", "Group", "text", "category, group, type, department, product type, collection, family, section"),
            _f("effective_from", "Cost starts on", "date", "effective from, valid from, start date, from, from date, since, "
               "cost date, updated, last updated, date"),
        ),
        "needs": (("product_name", "product_id"), ("unit_cost_aed",)),
    },
    "expenses": {
        "label": "Bills and expenses", "why": "Rent, electricity, repairs and so on.",
        "file_words": "expense bill cost payment spending overhead",
        "fields": (
            _f("expense_date", "Date", "date", "expense date, paid on, payment date, bill date, invoice date, date paid, "
               + DATE_WORDS),
            _f("category", "What it was for", "text", "category, what for, expense, expense type, type, description, account, "
               "expense category, purpose, details, item, supplier, vendor, payee, name"),
            _f("amount_aed", "Amount", "number", "amount aed, amount, total, cost, value, aed, paid, amount paid, price, total amount, "
               "debit, sum"),
            _f("covers", "Covers a day or a month", "text", "covers, day or month, period, frequency, how often, recurring"),
        ),
        "needs": (("expense_date",), ("category",), ("amount_aed",)),
    },
    "inventory": {
        "label": "Stock counts", "why": "Shows what is thrown away and what goes missing.",
        "file_words": "stock inventory count waste",
        "fields": (
            _f("count_date", "Date of the count", "date", "count date, counted on, stock date, " + DATE_WORDS),
            _f("stock_item", "Stock item", "text", "stock item, item, item name, product, product name, description, material, "
               "ingredient, name, sku"),
            _f("opening_qty", "At the start", "number", "opening qty, opening, start, opening stock, opening balance, begin, beginning, "
               "beginning inventory, start qty"),
            _f("received_qty", "Received", "number", "received qty, received, in, purchased, delivered, delivery, stock in, bought, "
               "added"),
            _f("used_qty", "Used or sold", "number", "used qty, used, used or sold, sold, consumed, stock out, out, usage, sales"),
            _f("wasted_qty", "Thrown away", "number", "wasted qty, wasted, waste, binned, thrown away, spoiled, damaged, expired, "
               "written off, write off, loss, shrinkage"),
            _f("closing_qty", "At the end", "number", "closing qty, closing, end, closing stock, closing balance, counted, count, "
               "ending, ending inventory, on hand, end qty"),
            _f("unit_cost_aed", "Cost of one", "number", "unit cost aed, unit cost, cost each, cost, cost per unit, cost price, "
               "price, cost per item"),
        ),
        "needs": tuple((name,) for name in load.COLUMNS["inventory"]["required"]),
    },
    "customers": {
        "label": "Regular customers or members", "why": "Shows whether regulars are coming back less.",
        "file_words": "customer member client loyalty account",
        "fields": (
            _f("customer_id", "Customer", "text", "customer id, card, member id, member card, client id, customer, customer number, "
               "loyalty id, member, client, customer code, account, account id, account number, id, customer name, name, email"),
            _f("joined_on", "Joined on", "date", "joined on, joined, join date, date joined, signup date, sign up date, "
               "registered, registration date, member since, customer since, since, first visit, first order, " + DATE_WORDS),
        ),
        "needs": (("customer_id",), ("joined_on",)),
    },
    "staff_shifts": {
        "label": "Staff shifts", "why": "Shows wages, and times with more people than needed.",
        "file_words": "shift rota roster staff timesheet schedule employee",
        "fields": (
            _f("shift_date", "Date", "date", "shift date, work date, " + DATE_WORDS),
            _f("staff_id", "Person", "text", "staff id, staff no, employee id, employee, staff, staff name, employee name, person, "
               "worker, name, team member"),
            _f("start_time", "Start", "time", "start time, start, in, clock in, time in, from, shift start, begin, started"),
            _f("end_time", "End", "time", "end time, end, out, clock out, time out, to, until, shift end, finish, finished"),
            _f("hourly_cost_aed", "Pay for one hour", "number", "hourly cost aed, hourly cost, cost per hour, hourly rate, "
               "rate, pay rate, hourly pay, hourly wage, wage, pay, rate per hour"),
            _f("role", "Job", "text", "role, job, position, job title, title, department"),
        ),
        "needs": tuple((name,) for name in load.COLUMNS["staff_shifts"]["required"]),
    },
}


# ---- Reading a file ----

def read_tables(data):
    """Every table in a file, as [(sheet name, table)]. A CSV file has one table and no sheet name."""
    if excel.is_old_excel(data):
        raise load.LoadError(f"This is an old Excel file, or it has a password. {excel.HELP}")
    if data[:2] != b"PK":
        return [("", _read_text(data))]
    found = []
    for name, rows in excel.sheets(data):
        table = _from_rows(rows)
        if len(table) and table.shape[1] > 1:
            found.append((name, table))
    if not found:
        raise load.LoadError("No table was found in this Excel file.")
    return found


def read_table(data, sheet=None):
    """One table: the sheet asked for, or the first."""
    tables = read_tables(data)
    return dict(reversed(tables)).get(sheet, tables[0][1]) if sheet else tables[0][1]


def _read_text(data):
    """The bytes of a text file as a table. Copes with ; or tabs between cells, and with a title above the table."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        data = data.decode("utf-16", errors="replace").encode("utf-8")
    if b"\x00" in data:
        raise load.LoadError(f"This is not a file AURELIA can read. {excel.HELP}")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    top = [line for line in text.splitlines()[:30] if line.strip()]
    if not top:
        raise load.LoadError("The file is empty.")
    # The mark between cells is the one found on the most lines: 4,10 can hold a comma too.
    mark = max(",;\t|", key=lambda m: (sum(m in line for line in top), sum(line.count(m) for line in top)))
    rows = list(csv.reader(io.StringIO(text), delimiter=mark))
    return load.read_csv(data) if mark == "," and _top_row(rows) == 0 else _from_rows(rows)


def _top_row(rows):
    """The row with the column names: the first one that is about as full as the rest."""
    filled = [sum(bool(cell.strip()) for cell in row) for row in rows[:30]]
    usual = sorted(n for n in filled if n)[len([n for n in filled if n]) // 2]
    return next((i for i, n in enumerate(filled) if n >= max(1, usual * 0.8)), 0)


def _from_rows(rows):
    first, out = _top_row(rows), io.StringIO()
    csv.writer(out).writerows(rows[first:])
    return load.read_csv(out.getvalue().encode("utf-8"))


# ---- Guessing ----

UNITS = r"\b(?:incl|excl|including|excluding|inc|ex|vat|tax|gst|aed|usd|eur|gbp|sar|qar|kwd|bhd|omr|egp|inr|pkr)\b"


def _words(text):
    """'Lineitem_name', 'lineItemName' and 'Lineitem name' all become 'lineitem name'."""
    text = unicodedata.normalize("NFKD", str(text))
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", "".join(c for c in text if not unicodedata.combining(c)))
    return " ".join(re.findall(r"[a-z0-9]+|[^\W\d_]+", text.lower()))


def _forms(column):
    bare = re.sub(r"\([^)]*\)", " ", str(column))
    forms = [_words(column), _words(bare), " ".join(re.sub(UNITS, " ", _words(bare)).split())]
    return [f for f in dict.fromkeys(forms) if f]


def _name_score(field, column):
    """How well a column's name fits: 100 for the usual name, less for unusual ones, 0 for no match."""
    names = [_words(field.name), *(_words(w) for w in field.words)]
    best = 0
    for form in _forms(column):
        squeezed = form.replace(" ", "")
        for place, name in enumerate(names):
            if squeezed == name.replace(" ", ""):
                best = max(best, 100 - place)
            elif len(name) >= 4 and set(name.split()) <= set(form.split()):
                best = max(best, 55 - place / 2 - 5 * (len(form.split()) - len(name.split())))
    return best


def _fits(field, values):
    """Do the values look like this kind of thing? Most of them must."""
    if values.empty:
        return False
    if field.name == "receipt_id":
        return values.str.contains(r"\d").mean() >= 0.9
    if field.name == "product_name":  # a till's "Name" can be an order number such as #1001
        return values.str.match(r"^#?[\d.,]+$").mean() < 0.5
    if field.type == "number":
        return pd.to_numeric(tidy_numbers(values), errors="coerce").notna().mean() >= 0.6
    if field.type == "date":
        return tidy_dates(values).str.contains(A_DATE).mean() >= 0.6
    if field.type == "time":
        return tidy_times(values).str.match(checks.CLOCK).mean() >= 0.6
    return True


A_DATE = re.sub(r"\?P<\w+>", "?:", checks.ISO_DATE + "|" + checks.LOCAL_DATE)


def guess_columns(table, kind):
    """For each of our fields, the file's column that fits best, or None. No column is used twice."""
    sample = {c: v[v.str.strip() != ""].head(200) for c, v in table.items()}
    scores = sorted(((_name_score(f, c), -i, -j, f, c) for i, f in enumerate(KINDS[kind]["fields"])
                     for j, c in enumerate(table.columns)), key=lambda s: s[:3], reverse=True)
    found, used = {}, set()
    for score, _, _, field, column in scores:
        if score >= 30 and field.name not in found and column not in used and _fits(field, sample[column]):
            found[field.name] = column
            used.add(column)
    if kind == "sales" and "sold_at" not in found:  # a date column with an unusual name, if it is the only one
        field = next(f for f in KINDS[kind]["fields"] if f.name == "sold_at")
        dates = [c for c in table.columns if c not in used and _fits(field, sample[c])]
        if len(dates) == 1:
            found["sold_at"] = dates[0]
    if kind == "sales" and "unit_price_aed" in found:
        found.pop("total", None)  # a total can be the whole receipt's, so the price of one is safer
    return {f.name: found.get(f.name) for f in KINDS[kind]["fields"]}


def missing_fields(kind, mapping):
    """The needed things no column was matched to, in the owner's words."""
    label = {f.name: f.label for f in KINDS[kind]["fields"]}
    return [" or ".join(label[n] for n in group) for group in KINDS[kind]["needs"] if not any(mapping.get(n) for n in group)]


def guess_kind(name, table):
    """What kind of file this is most likely to be, or None when nothing fits."""
    words = " " + _words(name) + " "
    best, top = None, 0
    for kind, about in KINDS.items():
        mapping = guess_columns(table, kind)
        have = [any(mapping[n] for n in group) for group in about["needs"]]
        share = sum(have) / len(have)
        score = share * 10 + sum(v is not None for v in mapping.values())
        score += 3 * any(f" {w}" in words for w in about["file_words"].split())
        if share == 1:
            score += 6
        if score > top and share >= 0.6:
            best, top = kind, score
    return best


# ---- Tidying how things are written ----

def tidy_numbers(text):
    """'AED 1,250.00', '$12' and '(5.00)' become plain numbers. Words stay as they are, so they are set aside later."""
    text = text.str.strip()
    odd = pd.to_numeric(text, errors="coerce").isna() & (text != "")
    if not odd.any():
        return text
    plain = text.str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    plain = plain.str.replace(r"(?i)^(-?)\s*(?:[a-z]{1,3}\.?|د\.إ|[^\w\s.,()+-])\s*(?=[-\d.])", r"\1", regex=True)
    plain = plain.str.replace(r"(?i)(?<=\d)\s*(?:[a-z]{1,4}\.?|د\.إ|[^\w\s.,()+%-])$", "", regex=True)
    plain = plain.str.replace(r"(?<=\d)[\s\u00a0'](?=\d{3})", "", regex=True)
    if plain.str.match(checks.DECIMAL_COMMA).any() and not plain.str.contains(r"\.\d{1,2}$").any():
        plain = plain.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)  # 1.250,50 is 1250.50
    else:
        commas = plain.str.match(checks.THOUSANDS)
        plain = plain.mask(commas, plain.str.replace(",", ""))
    return text.mask(odd, plain)


CLOCK_AT_END = re.compile(r"(?:^|[ T,]+)(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*([ap])?\.?(?:m\.?)?\s*"
                          r"(?:Z|UTC|GMT|[+-]\d{2}:?\d{2})?\s*$", re.I)
MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def _split_clock(text):
    """('the rest', 'HH:MM:SS' or '')."""
    found = CLOCK_AT_END.search(text)
    if not found:
        return text, ""
    hour, minute, second, half = int(found[1]), found[2], found[3] or "00", (found[4] or "").lower()
    if half:
        hour = hour % 12 + (12 if half == "p" else 0)
    return text[:found.start()].strip(" ,T"), f"{hour:02d}:{minute}:{second}"


def _one_date(text):
    day, clock = _split_clock(re.sub(r"(?i)^(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*[,. ]+", "", text.strip()))
    if m := re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", day):
        day = f"{m[1]}-{m[2]}-{m[3]}"
    elif m := re.fullmatch(r"(20\d{2})(\d{2})(\d{2})", day):
        day = f"{m[1]}-{m[2]}-{m[3]}"
    elif m := re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})", day):
        day = f"{m[1]}/{m[2]}/{m[3] if len(m[3]) == 4 else '20' + m[3]}"
    else:
        m = re.fullmatch(r"(?P<d>\d{1,2})(?:st|nd|rd|th)?[ -]+(?P<m>[a-z]{3,9})\.?[ ,-]+(?P<y>\d{4}|\d{2})", day, re.I) \
            or re.fullmatch(r"(?P<m>[a-z]{3,9})\.? +(?P<d>\d{1,2})(?:st|nd|rd|th)?,? +(?P<y>\d{4})", day, re.I)
        month = MONTHS.get(m["m"][:3].lower()) if m else None
        if not month:
            return text
        day = f"{m['y'] if len(m['y']) == 4 else '20' + m['y']}-{month:02d}-{int(m['d']):02d}"
    return f"{day} {clock}".strip()


def tidy_dates(text):
    """Many ways of writing a date, turned into the two that checks.py reads. It never guesses day or month order."""
    return text.map({t: _one_date(t) for t in text.unique()})


def tidy_times(text):
    """'9:00 am' and '2026-01-01 09:00' become '09:00:00'. '9' is not a time."""
    return text.map({t: _split_clock(t.strip())[1] or t.strip() for t in text.unique()})


# ---- Building the tables ----

def _pick(table, kind, mapping):
    """The matched columns, under our names and tidied. Empty rows are dropped."""
    types = {f.name: f.type for f in KINDS[kind]["fields"]}
    tidy = {"date": tidy_dates, "time": tidy_times, "number": tidy_numbers, "text": lambda t: t.str.strip()}
    table = table[(table.apply(lambda c: c.str.strip()) != "").any(axis=1)]
    return pd.DataFrame({name: tidy[types[name]](table[column]) for name, column in mapping.items() if column},
                        index=table.index)


def _number(text):
    return pd.to_numeric(text, errors="coerce")


def _sales(tables, notes):
    """All sales files as one table, with every way of giving a price turned into quantity x price of one."""
    ready = []
    for i, table in enumerate(tables):
        table = table.copy()
        if "time" in table:
            day = table["sold_at"].map({d: _split_clock(d)[0] for d in table["sold_at"].unique()})
            table["sold_at"] = (day + " " + table.pop("time")).str.strip()
        if "quantity" not in table:
            table["quantity"] = "1"
            level = "Warning" if "unit_price_aed" in table else "Note"  # with a line total, the money is right either way
            notes.append(Issue(level, "Sales file: no column says how many were sold, so each row counts as 1."))
        if "receipt_id" not in table:
            table["receipt_id"] = [f"row {i + 1}-{n}" for n in range(len(table))]
            notes.append(Issue("Note", "Sales file: no receipt numbers, so spending per receipt cannot be checked."))
        if "unit_price_aed" not in table:
            _whole_receipt_totals(table)
            total, count = _number(table.pop("total")), _number(table["quantity"])
            table["quantity"] = table["quantity"].mask((total < 0) & (count > 0), "-" + table["quantity"])
            price = (total / count).abs().where(count != 0)
            table["unit_price_aed"] = price.map(lambda p: "" if pd.isna(p) else repr(float(p)))
        elif "total" in table:
            total, asked = _number(table.pop("total")), _number(table["unit_price_aed"]) * _number(table["quantity"])
            both = total.notna() & asked.notna()
            if asked[both].sum() > 0 and total[both].sum() < 0.99 * asked[both].sum():
                less = 100 - 100 * total[both].sum() / asked[both].sum()
                notes.append(Issue("Warning", f"Sales file: the totals are {less:.1f}% lower than price x quantity, perhaps because "
                                              "of discounts. AURELIA used the price. To use the totals, unmatch the price."))
        else:
            price, count = _number(table["unit_price_aed"]), _number(table["quantity"])
            back = (price < 0) & (count > 0)  # a refund written as a negative price
            table["quantity"] = table["quantity"].mask(back, "-" + table["quantity"])
            table["unit_price_aed"] = table["unit_price_aed"].mask(back, table["unit_price_aed"].str.lstrip("-"))
        ready.append(table)
    return pd.concat(ready, ignore_index=True).fillna("")


class Problem(Exception):
    """Something the owner must put right before anything can be calculated."""


def _whole_receipt_totals(table):
    """Some shop systems repeat the whole receipt's total on each line. Adding those up would be badly wrong."""
    receipts = table.groupby("receipt_id")
    product = "product_id" if "product_id" in table else "product_name"
    several = receipts[product].nunique()
    several = several[several > 1].index
    if len(several) >= 5 and (receipts["total"].nunique().loc[several] == 1).mean() > 0.8:
        raise Problem("The total column repeats the whole receipt's total on every line, so sales would be counted several "
                      "times. Match the price of one item instead.")


def _match_products(sales, costs):
    """Choose the code or the name, whichever joins the two files best. Both tables get a product_id."""
    keys = ("product_id", "product_name")
    simple = lambda t: t.str.strip().str.upper()  # noqa: E731
    left = [k for k in keys if k in sales and (sales[k] != "").any()]
    if not left:
        raise Problem("The sales file has no product names or codes.")
    best, right = left[0], None
    if costs is not None:
        top = -1
        for s in left:
            sold = set(simple(sales[s])) - {""}
            for c in (k for k in keys if k in costs):
                share = len(sold & set(simple(costs[c]))) / max(1, len(sold))
                if share > top + 1e-9:
                    best, right, top = s, c, share
    shown = sales["product_name"] if "product_name" in sales else sales[best]
    code = sales[best].where(sales[best] != "", shown)
    names = pd.DataFrame({"id": simple(code), "name": shown.str.strip()})
    names = names[names["name"] != ""].drop_duplicates("id").set_index("id")["name"]
    sales = sales.assign(product_id=simple(code)).drop(columns="product_name", errors="ignore")
    if costs is not None:
        given = costs["product_name"] if "product_name" in costs else pd.Series("", index=costs.index)
        ids = simple(costs[right])
        given = given.where(given != "", ids.map(names)).fillna("")
        costs = costs.assign(product_id=ids, product_name=given.where(given != "", costs[right]))
    return sales, costs, names


def _costs(costs, notes):
    if "category" not in costs:
        costs["category"] = "Not given"
    costs["category"] = costs["category"].where(costs["category"] != "", "Not given")
    if "effective_from" not in costs:
        costs["effective_from"] = "2000-01-01"
        notes.append(Issue("Note", "Item costs file: no start dates, so each cost is used for the whole period. A cost that "
                                   "went up cannot be seen."))
    return costs


def costs_in_sales(clean, names):
    """The item costs written on the sales rows themselves, one row each time a product's cost changes. None if there are none."""
    if "own_cost" not in clean:
        return None
    cost = _number(clean["own_cost"])
    rows = pd.DataFrame({"product_id": clean["product_id"], "unit_cost_aed": cost, "day": clean["sold_at"].dt.normalize()})
    rows = rows[cost > 0].sort_values("day", kind="stable").drop_duplicates(["product_id", "day"])
    rows = rows[rows["unit_cost_aed"] != rows.groupby("product_id")["unit_cost_aed"].shift()]
    if rows.empty:
        return None
    return checks.Result(clean=pd.DataFrame({
        "product_id": rows["product_id"], "product_name": rows["product_id"].map(names).fillna(rows["product_id"]),
        "category": "Not given", "unit_cost_aed": rows["unit_cost_aed"], "effective_from": rows["day"]}).reset_index(drop=True))


def _expenses(table, day_first, notes):
    if "covers" in table:
        said = table["covers"].str.lower()
        table["covers"] = said.mask(said.str.contains("dai|day|once"), "day").mask(said.str.contains("month"), "month")
        return table
    dates, unclear = checks.parse_dates(table["expense_date"], day_first)
    if unclear:
        table["covers"] = "day"  # the owner is asked about the dates first
        return table
    month = dates.dt.to_period("M")
    often = table.groupby("category")["category"].size() / month.groupby(table["category"]).nunique().clip(lower=1)
    table["covers"] = table["category"].map(often).le(1.5).map({True: "month", False: "day"})
    monthly = sorted(often[often <= 1.5].index)
    if monthly:
        shown = ", ".join(monthly[:6]) + (f" and {len(monthly) - 6} more" if len(monthly) > 6 else "")
        notes.append(Issue("Note", f"Expenses file: bills that come about once a month are spread over that month: {shown}."))
    return table


@dataclass
class Files:
    """Everything given, checked and ready for calculate.py."""

    sales: checks.Result
    costs: checks.Result | None
    others: dict
    names: pd.Series  # product id to the name written in the sales file
    notes: list
    none: tuple  # costs the business does not have, for calculate.RunningCosts
    receipts_known: bool


def prepare(given, day_first=None, no_item_costs=False, no_staff=False, no_waste=False, typed_costs=None, bills=None):
    """given: a list of (kind, table, mapping). Returns Files, or raises Problem when the owner must act first.

    typed_costs {product: cost of one} and bills(sales) are used only when there is no file with the same thing.
    """
    notes, by_kind = [], {}
    for kind, table, mapping in given:
        lacking = missing_fields(kind, mapping)
        if lacking:
            text = f"{KINDS[kind]['label']} file: nothing is matched to {', '.join(lacking)}."
            if kind == "sales":
                raise Problem(text)
            notes.append(Issue("Warning", text + " The file is not used."))
            continue
        picked = _pick(table, kind, mapping)
        if any(picked.equals(other) for other in by_kind.get(kind, [])):
            notes.append(Issue("Warning", f"{KINDS[kind]['label']}: the same file was given twice. It is counted once."))
            continue
        by_kind.setdefault(kind, []).append(picked)
        if kind == "sales" and not mapping.get("total"):
            off = [c for c in table.columns if "discount" in _words(c)]
            if off:
                notes.append(Issue("Warning", f"Sales file: the column '{off[0]}' is not used, so sales may be shown too high."))
    if "sales" not in by_kind:
        raise Problem("A sales file is needed: what was sold, when and for how much.")

    if typed_costs and "item_costs" not in by_kind:
        by_kind["item_costs"] = [pd.DataFrame({"product_name": list(typed_costs), "unit_cost_aed": [repr(float(c)) for c in typed_costs.values()]})]
        notes.append(Issue("Note", f"You typed the cost of {len(typed_costs)} products. They are used for the whole period."))
    receipts_known = all("receipt_id" in t for t in by_kind["sales"])
    sales = _sales(by_kind["sales"], notes)
    costs = pd.concat(by_kind["item_costs"], ignore_index=True).fillna("") if "item_costs" in by_kind and not no_item_costs else None
    sales, costs, names = _match_products(sales, costs)

    def check(kind, table, **more):
        return checks.CHECKS[kind](table, {c: c for c in table.columns}, day_first=day_first, **more)

    results = {"sales": check("sales", sales)}
    if costs is not None:
        results["item_costs"] = check("item_costs", _costs(costs, notes))
    if bills and "expenses" not in by_kind and results["sales"].can_continue:
        by_kind["expenses"] = [bills(results["sales"].clean)]
        notes.append(Issue("Note", "You typed your monthly bills. The same amounts are used for every month."))
    for kind in ("expenses", "inventory", "customers", "staff_shifts"):
        if kind not in by_kind:
            continue
        table = pd.concat(by_kind[kind], ignore_index=True).fillna("")
        more = {}
        if kind == "expenses":
            table = _expenses(table, day_first, notes)
            paid = table["category"].str.lower().str.contains(checks.WAGES, regex=True).any()
            if paid and "staff_shifts" not in by_kind and not no_staff:
                no_staff = True
                notes.append(Issue("Note", "Expenses file: wages are in this file, so no staff shifts file is needed for profit."))
            more = {"wages_here": "staff_shifts" not in by_kind, "stock_here": no_item_costs}
        results[kind] = check(kind, table, **more)

    unclear = [KINDS[kind]["label"] for kind, r in results.items() if r.needs_date_order]
    if unclear:
        raise DateOrder(unclear)
    good = results["sales"]
    if not good.can_continue:
        raise Problem(" ".join(i.message for i in good.issues if i.level == "Stop"))
    item_costs = results.get("item_costs")
    if no_item_costs:
        ids = sorted(good.clean["product_id"].unique())
        item_costs = checks.Result(clean=pd.DataFrame({
            "product_id": ids, "product_name": pd.Series(ids).map(names).fillna(pd.Series(ids)), "category": "Not given",
            "unit_cost_aed": 0.0, "effective_from": pd.Timestamp("2000-01-01")}))
    elif item_costs is None or not item_costs.can_continue:
        found = costs_in_sales(good.clean, names)
        if found:
            item_costs = found
            notes.append(Issue("Note", "The cost of each product was read from the sales file."))
    others = {k: results.get(k) for k in ("expenses", "inventory", "customers", "staff_shifts")}
    none = ("wages",) * (no_staff and "staff_shifts" not in by_kind) + ("waste",) * (no_waste and "inventory" not in by_kind)
    return Files(good, item_costs, others, names, notes, none, receipts_known)


class DateOrder(Exception):
    """Dates such as 03/04/2026 can be read two ways, and only the owner knows which. args[0] lists the files."""
