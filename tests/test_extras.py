"""Excel files, and the optional things an owner can add. All data is invented."""

import base64
import io
import zipfile

import pandas as pd
import pytest

from aurelia import excel, extras, load, match, sample, server

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
LINK = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def workbook(sheets, styles=("0",), hidden=(), top=""):
    """sheets: {name: [[cell XML, ...], ...]}. Cells are written the way Excel writes them."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as book:
        listed = "".join(f'<sheet name="{n}" sheetId="{i}" r:id="r{i}"{" state=" + chr(34) + "hidden" + chr(34) if n in hidden else ""}/>'
                         for i, n in enumerate(sheets, 1))
        book.writestr("xl/workbook.xml", f'<workbook {NS} xmlns:r="{LINK}"><sheets>{listed}</sheets></workbook>')
        book.writestr("xl/_rels/workbook.xml.rels", "<Relationships>" + "".join(
            f'<Relationship Id="r{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        book.writestr("xl/styles.xml", f'<styleSheet {NS}><numFmts><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/>'
                      '<numFmt numFmtId="165" formatCode="&quot;days&quot; 0.00"/></numFmts><cellXfs>'
                      + "".join(f'<xf numFmtId="{s}"/>' for s in styles) + "</cellXfs></styleSheet>")
        book.writestr("xl/sharedStrings.xml", f"<sst {NS}><si><t>Item</t></si><si><r><t>Rope </t></r><r><t>(m)</t></r></si></sst>")
        for i, rows in enumerate(sheets.values(), 1):
            book.writestr(f"xl/worksheets/sheet{i}.xml", f"{top}<worksheet {NS}><sheetData>" + "".join(
                f'<row r="{n}">{"".join(cells)}</row>' for n, cells in enumerate(rows, 1)) + "</sheetData></worksheet>")
    return out.getvalue()


def cell(ref, value, style=0, kind=""):
    return f'<c r="{ref}" s="{style}"{f" t={chr(34)}{kind}{chr(34)}" if kind else ""}><v>{value}</v></c>'


def words(ref, text):
    return f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'


# ---- Excel ----

def test_excel_dates_words_numbers_and_gaps():
    rows = [[words("A1", "Date"), cell("B1", 0, kind="s"), words("D1", "Price"), words("E1", "Share")],
            [cell("A2", 46023, 1), cell("B2", 1, kind="s"), cell("D2", "0.1", 0), cell("E2", 46023, 2)],
            [cell("A3", 46023.5, 1), cell("D3", 0.30000000000000004), cell("E3", "#N/A", kind="e")]]
    (name, got), = match.read_tables(workbook({"May": rows}, styles=("0", "164", "165")))
    assert name == "May" and list(got.columns) == ["Date", "Item", "Price", "Share"]  # the empty column C is gone
    assert got.iloc[0].tolist() == ["2026-01-01", "Rope (m)", "0.1", "46023"]
    assert got.iloc[1].tolist() == ["2026-01-01 12:00:00", "", "0.3", ""]


def test_every_filled_sheet_is_offered_but_hidden_and_empty_ones_are_not():
    rows = [[words("A1", "a"), words("B1", "b")], [cell("A2", 1), cell("B2", 2)]]
    book = workbook({"One": rows, "Two": rows, "Secret": rows, "Empty": []}, hidden=("Secret",))
    assert [n for n, _ in match.read_tables(book)] == ["One", "Two"]
    assert match.read_table(book, "Two").iloc[0].tolist() == ["1", "2"]


@pytest.mark.parametrize("data", [b"PK\x03\x04\x00\x00", b"\xd0\xcf\x11\xe0" + b"\x00" * 50, b"a\x00b"])
def test_files_that_cannot_be_opened_say_what_to_do(data):
    with pytest.raises(load.LoadError, match="Save As"):
        match.read_table(data)


def test_a_workbook_that_tries_something_odd_is_refused(monkeypatch):
    rows = [[words("A1", "a"), words("B1", "b")], [cell("A2", 1), cell("B2", 2)]]
    with pytest.raises(load.LoadError):
        match.read_table(workbook({"One": rows}, top='<!DOCTYPE x [<!ENTITY e "boom">]>'))
    monkeypatch.setattr(excel, "BIGGEST", 100)
    with pytest.raises(load.LoadError, match="too big"):
        match.read_table(workbook({"One": rows}))


# ---- The optional extras, through the same door as the page ----

DAYS = [d for d in pd.date_range("2026-01-01", "2026-06-30") if d.day_of_week != 4]  # closed on Fridays
SOLD = {d: 10 + (d.day_of_year * 7) % 11 for d in DAYS}
SALES = "Date,Item,Qty,Price\n" + "".join(f"{d:%Y-%m-%d},{item},{n},{p}\n" for d, n in SOLD.items() for item, p in (("Cut", 50), ("Wax", 20)))


def send(name, text, kind):
    data = base64.b64encode(text.encode()).decode()
    found = server.look({"files": [{"name": name, "data": data}]})["files"][0]
    return {"name": name, "data": data, "kind": kind, "match": found["match"][kind]}


def ask(more=None, files=(), **about):
    return server.analyse({"files": [send("sales.csv", SALES, "sales"), *files], "more": more or {},
                           "about": {"name": "Test", "currency": "AED", "vat": 0, "no_waste": True, **about}})


def test_typed_bills_and_costs_are_enough_for_profit():
    made = ask({"bills": {"Rent": 1000, "Wages": 2000}, "costs": {"Cut": 10, "Wax": 5}})["report"]
    sold = sum(SOLD.values())
    assert made["total"]["item_cost"] == sold * 15 and made["operating"]["expenses"] == 6 * 3000
    assert made["operating"]["operating_profit"] == sold * (70 - 15) - 18000


def test_a_file_wins_over_what_was_typed():
    costs = send("costs.csv", "Item,Cost\nCut,11\nWax,5\n", "item_costs")
    assert ask({"costs": {"Cut": 1, "Wax": 1}}, [costs])["report"]["total"]["item_cost"] == sum(SOLD.values()) * 16


def test_a_typed_cost_that_is_not_a_number_is_explained():
    assert "cost" in ask({"costs": {"Cut": "ten"}})["stop"].lower()


def test_the_products_to_type_costs_for_start_with_the_best_seller():
    got = server.products({"files": [send("sales.csv", SALES, "sales")]})
    assert got["products"] == [{"name": "Cut", "price": 50.0}, {"name": "Wax", "price": 20.0}] and got["all"] == 2


def test_a_closed_day_is_no_longer_a_gap_but_sales_on_it_are_odd():
    assert any("Friday" in w for w in ask()["report"]["warnings"])
    assert not any("Friday" in w for w in ask({"closed": [4]})["report"]["warnings"])
    assert any("closed on Mondays" in w for w in ask({"closed": [0]})["report"]["warnings"])


def test_goal_note_and_special_days_are_shown_and_change_no_figure():
    plain = ask({"costs": {"Cut": 45, "Wax": 5}})["report"]
    told = ask({"costs": {"Cut": 45, "Wax": 5}, "goal": 50000, "note": "  New chairs ", "events": [
        {"what": "New chairs", "from": "2026-05-10"}, {"what": "Long ago", "from": "2025-01-01", "to": "2025-01-02"}]})["report"]
    assert told["told"]["goal"]["target"] == 50000 and told["told"]["goal"]["months"] == 3 and told["told"]["note"] == "New chairs"
    assert told["total"] == plain["total"] and [f["aed"] for f in told["findings"]] == [f["aed"] for f in plain["findings"]] != []
    others = " ".join(told["findings"][0]["others"])
    assert "New chairs" in others and "Long ago" not in others and "may play a part" in others


def test_a_special_day_without_a_real_date_is_explained():
    assert "date" in ask({"events": [{"what": "Sale", "from": "soon"}]})["stop"]


def follow(values):
    """Compares a daily number with the sales above."""
    return ask(files=[send("track.csv", "Day,Visitors\n" + "".join(f"{d:%Y-%m-%d},{v}\n" for d, v in values), "daily")])["report"]["told"]["links"][0]


def test_numbers_that_move_with_sales_are_shown_without_claiming_a_cause():
    up, down = follow((d, n * 3) for d, n in SOLD.items()), follow((d, 100 - n) for d, n in SOLD.items())
    assert up["link"] == "higher" and down["link"] == "lower"
    assert "does not prove" in up["words"] and up["bars"][0][1] < up["bars"][1][1]


def test_no_link_is_claimed_from_noise_a_weekday_pattern_or_too_few_days():
    assert follow((d, (d.day_of_year * 13) % 17) for d in SOLD)["link"] == "none"
    assert follow((d, 500 if d.day_of_week == 5 else 100 + d.day_of_year % 2) for d in SOLD)["link"] != "higher"
    few = follow(list((d, n) for d, n in SOLD.items())[:20])
    assert few["link"] is None and "only 20 days" in few["words"]


def test_codes_are_not_taken_for_numbers():
    table = match.read_table(b"Account,Joined\nA0001,2026-01-01\nA0002,2026-01-02\nA0003,2026-01-05\n")
    assert extras.guess_columns(table)["value"] is None


# ---- The main demo ----

def test_the_technology_company_is_labelled_fake_and_shows_different_problems():
    import make_examples
    made = make_examples.example(sample.TECH, "Halvora", "technology company", "USD", 0, make_examples.TECH_TOLD, **make_examples.TECH_LIMITS)
    assert not made["warnings"]  # the main demo has no gaps in its data
    assert made["fake"] and made["operating"]["operating_profit"] == 3483166.48  # worked out again without the app's code
    assert {f["key"].split(":")[0] for f in made["findings"]} >= {"low_margin", "rising_cost", "weak_day", "dear_day", "overstaffed", "waste", "fewer_regulars"}
    assert "VAT" not in str(made["findings"])


# ---- Messages an owner can act on ----

HEADS = "Date,Order,Product,Qty,Price\n"


def _look(text):
    return server.look({"files": [{"name": "sales.csv", "data": base64.b64encode(text.encode()).decode()}]})["files"][0]


def test_a_row_with_too_many_cells_is_named_in_plain_words():
    error = _look(HEADS + "2026-03-01,1,Soap,2,10\n2026-03-02,2,Soap,2,10,extra,cells\n")["error"]
    assert "line 3" in error and "Open the file" in error and "tokenizing" not in error


def test_when_every_row_is_set_aside_the_reason_is_told():
    text = HEADS + "".join(f"2099-03-{d:02d},{d},Soap,2,10\n" for d in range(13, 29))
    f = _look(text)
    reply = server.analyse({"files": [{"name": "sales.csv", "data": base64.b64encode(text.encode()).decode(), "kind": "sales",
                                       "match": f["match"]["sales"]}], "about": {"currency": "AED", "vat": 0}})
    assert "no usable rows are left" in reply["stop"] and "in the future" in reply["stop"]
