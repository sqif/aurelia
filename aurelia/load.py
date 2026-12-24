"""Reads CSV files and matches their column names to the ones AURELIA expects."""

import io

import pandas as pd

COLUMNS = {
    "sales": {
        "required": ["receipt_id", "sold_at", "product_id", "quantity", "unit_price_aed"],
        "optional": ["customer_id"],
    },
    "item_costs": {
        "required": ["product_id", "product_name", "category", "unit_cost_aed", "effective_from"],
        "optional": [],
    },
    "expenses": {"required": ["expense_date", "category", "amount_aed", "covers"], "optional": []},
    "inventory": {
        "required": ["count_date", "stock_item", "opening_qty", "received_qty", "used_qty", "wasted_qty",
                     "closing_qty", "unit_cost_aed"],
        "optional": [],
    },
    "customers": {"required": ["customer_id", "joined_on"], "optional": []},
    "staff_shifts": {
        "required": ["shift_date", "staff_id", "start_time", "end_time", "hourly_cost_aed"],
        "optional": ["role"],
    },
}


class LoadError(Exception):
    """The file cannot be read as a table."""


def read_csv(data):
    """Turn the bytes of a CSV file into a table of text. Nothing is converted yet."""
    if b"\x00" in data:
        raise LoadError("This is not a plain CSV file. In Excel, use 'Save As' and choose CSV.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # older Excel files
    if not text.strip():
        raise LoadError("The file is empty.")
    try:
        table = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False,
                            skip_blank_lines=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise LoadError(f"The file could not be read as a table: {error}") from error
    # pandas does this quietly when rows have more cells than the header
    if not isinstance(table.index, pd.RangeIndex):
        raise LoadError("Some rows have more cells than the header row.")
    return table.fillna("")


def _simple(name):
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


def guess_mapping(file_columns, kind):
    """For each expected column, the file's column with the same name, or None."""
    by_name = {_simple(c): c for c in file_columns}
    wanted = COLUMNS[kind]["required"] + COLUMNS[kind]["optional"]
    return {name: by_name.get(_simple(name)) for name in wanted}
