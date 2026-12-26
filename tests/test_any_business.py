"""Any business's files: reading them, matching the columns, and the figures that come out. All data is invented."""

import base64
import json
import threading
import urllib.error
import urllib.request

import pandas as pd
import pytest

from aurelia import calculate, load, match, report, sample, server


def table(text):
    return match.read_table(text.encode("utf-8"))


def given(**texts):
    """kind=text of the file, with the columns matched by AURELIA."""
    tables = {kind: table(text) for kind, text in texts.items()}
    return [(kind, t, match.guess_columns(t, kind)) for kind, t in tables.items()]


def tidy(function, *values):
    return list(function(pd.Series(values)))


# ---- Reading and tidying ----

@pytest.mark.parametrize("text", ["a,b\n1,2\n", "a;b\n1;2\n", "a\tb\n1\t2\n", "a|b\n1|2\n", "My shop\nMarch\na;b\n1;2\n"])
def test_other_marks_and_title_lines(text):
    got = table(text)
    assert list(got.columns) == ["a", "b"] and got.iloc[0].tolist() == ["1", "2"]


def test_a_decimal_comma_is_not_mistaken_for_the_mark_between_cells():
    assert list(table("Article;Price\nA;4,10\nB;0,85\n").columns) == ["Article", "Price"]


def test_excel_and_empty_files_are_explained():
    with pytest.raises(load.LoadError, match="Save As"):
        match.read_table(b"PK\x03\x04\x00\x00")
    with pytest.raises(load.LoadError, match="empty"):
        match.read_table(b" \n ")


def test_numbers_are_tidied_but_words_are_not():
    assert tidy(match.tidy_numbers, "$1,250.00", "AED 12.5", "(5.00)", "30 kg", "-$4", "7") == ["1250.00", "12.5", "-5.00", "30", "-4", "7"]
    assert tidy(match.tidy_numbers, "1.250,50", "10,5", "€ 3,00") == ["1250.50", "10.5", "3.00"]
    assert tidy(match.tidy_numbers, "two", "", "n/a") == ["two", "", "n/a"]


def test_dates_are_tidied_without_guessing_day_or_month():
    assert tidy(match.tidy_dates, "3 Mar 2026", "March 3, 2026 2:05 PM", "2026-03-03T07:02:11.000Z", "Tue 03-Mar-26", "20260303",
                "2026-03-03 07:02:11 +0400") == ["2026-03-03", "2026-03-03 14:05:00", "2026-03-03 07:02:11", "2026-03-03", "2026-03-03",
                                                "2026-03-03 07:02:11"]
    assert tidy(match.tidy_dates, "3/4/26 12:10 AM", "soon") == ["3/4/2026 00:10:00", "soon"]


# ---- Matching ----

def test_every_column_of_the_flower_shop_is_matched_without_help():
    kinds = {}
    for path in sample.SECOND.glob("*.csv"):
        t = match.read_table(path.read_bytes())
        kind = match.guess_kind("x.csv", t)  # the name gives nothing away
        kinds[kind] = match.guess_columns(t, kind)
        assert not match.missing_fields(kind, kinds[kind]), path.name
    assert set(kinds) == set(match.KINDS)
    assert kinds["staff_shifts"]["start_time"] == "In" and kinds["inventory"]["received_qty"] == "In"


def test_our_own_column_names_match_themselves():
    for kind, columns in load.COLUMNS.items():
        for name in columns["required"]:
            field = next((f for f in match.KINDS[kind]["fields"] if f.name == name), None)
            assert field and match._name_score(field, name) >= 90, (kind, name)


def test_an_order_number_called_name_is_not_a_product():
    t = table("Name,Created at,Lineitem name,Lineitem price\n#1,2026-01-01,Hat,10\n#2,2026-01-02,Sock,5\n")
    got = match.guess_columns(t, "sales")
    assert got["receipt_id"] == "Name" and got["product_name"] == "Lineitem name"


def test_a_date_column_with_an_unusual_name_is_found_by_what_is_in_it():
    assert match.guess_columns(table("When it happened,Service,Paid\n2026-01-01,Oil change,20\n"), "sales")["sold_at"] == "When it happened"


# ---- From files to figures ----

SALES = "Date,Item,Qty,Price\n2026-01-01,Rope (m),2.5,4\n2026-01-02,Nail box,1,$10\n2026-01-02,Nail box,1,$10\n"
COSTS = "Item,Cost\nrope (m),1\nNail Box,6\n"


def test_names_join_the_files_when_there_are_no_codes_and_fractions_count():
    files = match.prepare(given(sales=SALES, item_costs=COSTS))
    total = calculate.total(calculate.line_figures(files.sales.clean, files.costs.clean, 0))
    # 2.5 x 4 + 10 + 10 = 30, and costs 2.5 x 1 + 6 + 6 = 14.5. Equal rows without a receipt number are both real sales.
    assert total["net_sales"] == pytest.approx(30) and total["item_cost"] == pytest.approx(14.5)
    assert not files.receipts_known
    made = report.build(files, "Shop", "business", "EUR", 0)
    assert {p["name"] for p in made["products"]} == {"rope (m)", "Nail Box"}  # the names in the costs file
    assert made["currency"] == "EUR" and not made["fake"]


def test_a_line_total_gives_the_price_and_a_negative_one_is_a_refund():
    files = match.prepare(given(sales="Date,Item,Qty,Total\n2026-01-01,A,4,20\n2026-01-02,A,1,-5\n"))
    assert files.sales.clean["quantity"].tolist() == [4, -1]
    assert calculate.total(calculate.line_figures(files.sales.clean, None, 0))["net_sales"] == pytest.approx(15)


def test_a_receipt_total_repeated_on_each_line_is_refused():
    rows = "".join(f"2026-01-01,{r},{item},1,50\n" for r in range(6) for item in "AB")
    with pytest.raises(match.Problem, match="several times"):
        match.prepare(given(sales="Date,Order no,Item,Qty,Total\n" + rows))


def test_no_sales_file_and_no_product_are_explained():
    with pytest.raises(match.Problem, match="sales file is needed"):
        match.prepare(given(item_costs=COSTS))
    with pytest.raises(match.Problem, match="nothing is matched"):
        match.prepare(given(sales="Date,Qty\n2026-01-01,1\n"))


def test_the_owner_is_asked_when_dates_can_be_read_two_ways():
    unclear = given(sales="Date,Item,Price\n03/04/2026,A,5\n05/04/2026,A,5\n")
    with pytest.raises(match.DateOrder):
        match.prepare(unclear)
    assert match.prepare(unclear, day_first=True).sales.clean["sold_at"].iloc[0] == pd.Timestamp("2026-04-03")
    assert match.prepare(unclear, day_first=False).sales.clean["sold_at"].iloc[0] == pd.Timestamp("2026-03-04")


def test_monthly_files_are_joined_and_the_same_file_twice_is_counted_once():
    later = SALES.replace("2026-01", "2026-02")
    files = match.prepare(given(sales=SALES) + given(sales=later) + given(sales=SALES))
    assert len(files.sales.clean) == 6
    assert any("given twice" in n.message for n in files.notes)


def test_discounts_that_are_left_out_are_mentioned():
    files = match.prepare(given(sales="Date,Item,Price,Discount\n2026-01-01,A,5,1\n"))
    assert any(i.level == "Warning" and "Discount" in i.message for i in files.notes)


def test_costs_written_in_the_sales_file_follow_their_dates():
    files = match.prepare(given(sales="Date,Item,Price,Unit cost\n2026-01-01,A,10,4\n2026-01-02,A,10,4\n2026-01-03,A,10,5\n"))
    assert files.costs.clean["unit_cost_aed"].tolist() == [4, 5]
    assert calculate.total(calculate.line_figures(files.sales.clean, files.costs.clean, 0))["item_cost"] == pytest.approx(13)


def test_a_service_business_can_get_to_what_is_left_for_the_owner():
    bills = "Date,Vendor,Amount\n2026-01-01,Rent,31\n2026-01-05,Salaries,62\n"
    sales = "Date,Service,Price\n" + "".join(f"2026-01-{d:02d},Haircut,10\n" for d in range(1, 32))
    files = match.prepare(given(sales=sales, expenses=bills), no_item_costs=True, no_waste=True)
    made = report.build(files, "Salon", "business", "USD", 0)
    assert made["operating"]["operating_profit"] == pytest.approx(310 - 31 - 62)
    assert made["missing"] == []


def test_a_missing_file_is_still_missing_unless_the_owner_says_so():
    files = match.prepare(given(sales=SALES, item_costs=COSTS))
    made = report.build(files, "Shop", "business", "AED", 0)
    assert made["operating"]["operating_profit"] is None and len(made["missing"]) == 3


def test_checks_that_need_receipts_or_times_say_so():
    made = report.build(match.prepare(given(sales=SALES)), "Shop", "business", "AED", 0)
    status = {c["n"]: c["status"] for c in made["checks"]}
    assert "receipt" in status[4] or "months" in status[4]
    assert "item costs file" in status[1] and made["total"]["gross_profit"] is None


def falling(price_later):
    rows = "".join(f"{d:%Y-%m-%d},A,{10 if d.month < 4 else price_later}\n" for d in pd.date_range("2026-01-01", "2026-06-30"))
    return "Date,Item,Price\n" + rows


def test_falling_sales_are_found_without_any_costs():
    made = report.build(match.prepare(given(sales=falling(8))), "Shop", "business", "GBP", 0)
    found = {f["key"]: f for f in made["findings"]}["falling_profit"]
    assert found["title"] == "Sales are falling" and found["kind"] == "net sales"
    assert found["aed"] == round(2 * 365 / 12)  # 2 less a day
    assert "GBP" in found["saw"] and "AED" not in json.dumps(made).replace("aed", "")


def test_limits_follow_the_business_but_the_owner_has_the_last_word():
    files = match.prepare(given(sales=falling(10), item_costs="Item,Cost\nA,8\n"))
    made = report.build(files, "Grocer", "business", "AED", 0)
    assert made["rules"]["margin"] == 10  # its own margin is 20%, not a café's 60%
    assert report.build(files, "Grocer", "business", "AED", 0, margin_pct=35)["rules"]["margin"] == 35


def test_the_cafe_gives_the_same_figures_through_the_new_door():
    files = match.prepare([(k, t, match.guess_columns(t, k)) for k, t in (
        (k, match.read_table((sample.SAMPLES / n).read_bytes())) for k, n in report.checks.FILE_NAMES.items())])
    made = report.build(files, "Creekside Coffee", "café")
    assert made["operating"]["operating_profit"] == 69443.10 and made["fake"]


# ---- The local server ----

@pytest.fixture(scope="module")
def address():
    running = server.make_server(8700)
    threading.Thread(target=running.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{running.server_address[1]}"
    running.shutdown()
    running.server_close()


def call(url, body=None, **headers):
    data = None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json", **{k.replace("_", "-"): v for k, v in headers.items()}})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            return reply.status, reply.read(), reply.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers


def as_file(name, text):
    return {"name": name, "data": base64.b64encode(text.encode()).decode()}


def test_look_then_analyse(address):
    status, reply, _ = call(address + "/api/look", {"files": [as_file("sales.csv", SALES), as_file("x.xlsx", "PK\x00")]})
    good, bad = json.loads(reply)["files"]
    assert status == 200 and good["kind"] == "sales" and "Save As" in bad["error"]
    sent = {**as_file("sales.csv", SALES), "kind": "sales", "match": good["match"]["sales"]}
    status, reply, _ = call(address + "/api/analyse", {"files": [sent], "about": {"name": "Rope & Co", "currency": "EUR", "vat": 0}})
    made = json.loads(reply)["report"]
    assert status == 200 and made["name"] == "Rope & Co" and made["total"]["net_sales"] == 30


def test_a_tax_or_limit_that_makes_no_sense_is_explained(address):
    sent = {**as_file("s.csv", SALES), "kind": "sales", "match": match.guess_columns(table(SALES), "sales")}
    for about, limits in (({"vat": None}, {}), ({"vat": "five"}, {}), ({"vat": 500}, {}), ({"vat": 5}, {"margin": -1})):
        status, reply, _ = call(address + "/api/analyse", {"files": [sent], "about": about, "limits": limits})
        assert status == 200 and "stop" in json.loads(reply)


@pytest.mark.parametrize("headers", [{"Origin": "https://example.com"}, {"Host": "evil.example"}, {"Content_Type": "text/plain"}])
def test_other_websites_cannot_talk_to_it(address, headers):
    assert call(address + "/api/look", {"files": []}, **headers)[0] == 403


def test_bad_requests_are_refused(address):
    assert call(address + "/api/look", b"not json")[0] == 400
    assert call(address + "/api/look", {"files": []})[0] == 400
    assert call(address + "/api/look", {"files": [{"name": "a", "data": "***"}]})[0] == 400
    assert call(address + "/api/other", {})[0] == 404


def test_only_the_web_folder_is_served_and_only_on_this_computer(address):
    status, page, headers = call(address + "/")
    assert status == 200 and b"AURELIA" in page and "connect-src 'self'" in headers["Content-Security-Policy"]
    for path in ("/../local_settings.toml", "/%2e%2e/local_settings.toml", "/..%5clocal_settings.toml", "/local_settings.toml", "//C:%5cWindows%5cwin.ini"):
        assert call(address + path)[0] == 404
    assert server.make_server(8750).server_address[0] == "127.0.0.1"


def test_the_start_screen_examples_are_up_to_date_and_fake():
    for name in ("tech", "cafe", "flowers"):
        text = (server.WEB / f"{name}.js").read_text(encoding="utf-8")
        assert json.loads(text.split(f".{name} = ", 1)[1].strip().rstrip(";"))["fake"] is True


def test_the_new_code_never_reads_the_answer_folder():
    root = server.WEB.parent
    for path in (root / "start.py", root / "make_examples.py", *server.WEB.iterdir()):
        assert "fake_data_maker" not in path.read_text(encoding="utf-8"), path
