"""The small web server behind AURELIA. It runs on the owner's own computer and answers nobody else.

It listens on 127.0.0.1 (this computer only), keeps the owner's files in memory while it works on them,
and never writes them to disk or sends them anywhere.
"""

import base64
import binascii
import json
import re
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from aurelia import extras, load, match, report

WEB = Path(__file__).resolve().parent.parent / "web"
BIGGEST_MB, MOST_FILES = 60, 40
MOST_TYPED = 30  # products whose cost can be typed by hand
KINDS = {**match.KINDS, "daily": extras.DAILY}
# The page may load its fonts and the 3D library, but it may only send data back to this computer.
POLICY = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
          "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
          "img-src 'self' data:; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")


class BadRequest(Exception):
    """The page sent something this server does not understand."""


def _read(sent):
    if not isinstance(sent, dict) or not isinstance(sent.get("name"), str) or not isinstance(sent.get("data"), str):
        raise BadRequest("A file is missing its name or contents.")
    try:
        return sent["name"], base64.b64decode(sent["data"], validate=True)
    except (binascii.Error, ValueError) as error:
        raise BadRequest("A file arrived damaged.") from error


def _files(request):
    files = request.get("files")
    if not isinstance(files, list) or not files or len(files) > MOST_FILES:
        raise BadRequest(f"Give between 1 and {MOST_FILES} files.")
    return files


def about():
    """What the page needs to draw the matching screen."""
    return {kind: {"label": k["label"], "why": k["why"], "needs": k["needs"],
                   "fields": [{"name": f.name, "label": f.label} for f in k["fields"]]} for kind, k in KINDS.items()}


def look(request):
    """Step 1: what is in each file? Nothing is calculated yet."""
    found = []
    for sent in _files(request):
        name, data = _read(sent)
        try:
            tables = match.read_tables(data)
        except load.LoadError as error:
            found.append({"name": name, "error": str(error)})
            continue
        found += [_describe(name, sheet, table) for sheet, table in tables]
    return {"files": found, "kinds": about()}


def _describe(name, sheet, table):
    if table.empty:
        return {"name": name, "sheet": sheet, "error": "The file has column names but no rows."}
    example = {c: next((v for v in table[c].head(200) if v.strip()), "")[:40] for c in table.columns}
    found = {kind: match.guess_columns(table, kind) for kind in match.KINDS}
    found["daily"] = extras.guess_columns(table)
    kind = match.guess_kind(f"{name} {sheet}", table) or ("daily" if found["daily"]["day"] else None)
    return {"name": name, "sheet": sheet, "rows": len(table), "columns": list(map(str, table.columns)), "example": example,
            "kind": kind, "match": found}


def _number(value, low, high, words):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise match.Problem(f"{words} must be a number from {low:,} to {high:,}.")
    return value


def _given(request):
    """The files as (name, kind, table, mapping), with every part checked."""
    given = []
    for sent in _files(request):
        name, data = _read(sent)
        kind, mapping = sent.get("kind"), sent.get("match")
        if kind not in KINDS or not isinstance(mapping, dict):
            raise BadRequest("A file has no kind.")
        try:
            table = match.read_table(data, sent.get("sheet") if isinstance(sent.get("sheet"), str) else None)
        except load.LoadError as error:
            raise match.Problem(f"{name}: {error}") from error
        allowed = {f.name for f in KINDS[kind]["fields"]}
        if any(k not in allowed or (c is not None and c not in table.columns) for k, c in mapping.items()):
            raise BadRequest("A column in the matching does not exist.")
        given.append((name, kind, table, mapping))
    return given


def products(request):
    """The best-selling products, so that the owner can type what each one costs."""
    given = [(kind, table, mapping) for _, kind, table, mapping in _given(request) if kind == "sales"]
    try:
        files = match.prepare(given, request.get("day_first") is not False)  # only the names are used, so either order will do
    except match.Problem as problem:
        return {"stop": report.plain(str(problem))}
    lines = files.sales.clean
    sold = (lines["quantity"] * lines["unit_price_aed"]).groupby(lines["product_id"]).sum().sort_values(ascending=False)
    price = lines.groupby("product_id")["unit_price_aed"].median()
    return {"products": [{"name": str(files.names.get(i, i)), "price": round(float(price[i]), 2)} for i in sold.index[:MOST_TYPED]],
            "all": len(sold)}


def _text(value, longest):
    return str(value).strip()[:longest] if isinstance(value, str) else ""


def _amounts(sent, words, most):
    """{name: amount} typed by the owner. Empty boxes are left out."""
    if not isinstance(sent, dict) or len(sent) > most:
        return {}
    amounts = {_text(name, 200): _number(value, 0, 10**10, words) for name, value in sent.items()}
    return {name: value for name, value in amounts.items() if name and value is not None}


def _day(value):
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise match.Problem("A special day needs a date.") from None


def _events(sent):
    events = []
    for event in sent[:20] if isinstance(sent, list) else []:
        if isinstance(event, dict) and (what := _text(event.get("what"), 80)):
            start = _day(event.get("from"))
            end = _day(event["to"]) if event.get("to") else start
            events.append({"what": what, "from": min(start, end), "to": max(start, end)})
    return events


def analyse(request):
    """Step 2: check, calculate and look for problems. Returns a report, a question, or what must be put right."""
    try:
        return _analyse(request)
    except match.DateOrder as question:
        return {"ask": "dates", "about": question.args[0]}
    except match.Problem as problem:
        return {"stop": report.plain(str(problem))}


def _analyse(request):
    given = _given(request)
    more = request.get("more") if isinstance(request.get("more"), dict) else {}
    about_it, limits = request.get("about") or {}, request.get("limits") or {}
    currency = str(about_it.get("currency", "AED"))
    if not re.fullmatch(r"[A-Z]{3}", currency):
        return {"stop": "The currency must be three letters, such as AED."}
    day_first = request.get("day_first") if isinstance(request.get("day_first"), bool) else None
    chosen = {"margin_pct": _number(limits.get("margin"), 0, 100, "The margin limit"),
              "waste_pct": _number(limits.get("waste"), 0, 100, "The waste limit"),
              "staff": _number(limits.get("staff"), 0, 1000, "The number of people"),
              "smallest": _number(limits.get("smallest"), 0, 10**9, "The smallest problem")}
    vat = _number(about_it.get("vat"), 0, 99, "The tax")
    if vat is None:
        raise match.Problem("Say how much tax (VAT) is included in your prices. Write 0 if there is none.")
    bills = _amounts(more.get("bills"), "A monthly bill", 40)
    files = match.prepare([(kind, table, mapping) for _, kind, table, mapping in given if kind != "daily"], day_first,
                          **{k: about_it.get(k) is True for k in ("no_item_costs", "no_staff", "no_waste")},
                          typed_costs=_amounts(more.get("costs"), "The cost of a product", MOST_TYPED),
                          bills=(lambda sales: extras.bills_table(bills, sales)) if bills else None)
    told = {"closed": sorted({d for d in more.get("closed") or [] if type(d) is int and 0 <= d <= 6}),
            "events": _events(more.get("events")), "goal": _number(more.get("goal"), 0, 10**12, "The goal"),
            "note": _text(more.get("note"), 1000), "day_first": day_first,
            "daily": [(name, table, mapping) for name, kind, table, mapping in given if kind == "daily"]}
    name = _text(about_it.get("name"), 60) or "My business"
    return {"report": report.build(files, name, "business", currency, vat, told, **chosen)}


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".html": "text/html; charset=utf-8"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def _from_here(self):
        """Refuses other websites that try to talk to this server through the owner's browser."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def end_headers(self):
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _answer(self, status, body):
        data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._from_here():
            return self._answer(403, {"stop": "Not allowed."})
        if self.path == "/api/ready":
            return self._answer(200, {"ready": True, "kinds": about()})
        if self.path.split("?")[0].lstrip("/") not in {"", *(f.name for f in WEB.iterdir() if f.is_file())}:
            return self._answer(404, {"stop": "Not found."})  # only the page's own files, by exact name
        return super().do_GET()

    def do_HEAD(self):
        self._answer(405, {})

    def do_POST(self):
        work = {"/api/look": look, "/api/products": products, "/api/analyse": analyse}.get(self.path)
        kind = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        size = self.headers.get("Content-Length") or ""
        if not self._from_here() or kind != "application/json":
            return self._refuse(403, "Not allowed.")
        if work is None or not size.isdigit():
            return self._refuse(404, "Not found.")
        if int(size) > BIGGEST_MB * 1024 * 1024 * 4 // 3:
            return self._refuse(413, f"These files are too big. Together they can be up to {BIGGEST_MB} MB.")
        try:
            request = json.loads(self.rfile.read(int(size)))
            if not isinstance(request, dict):
                raise BadRequest("Not understood.")
            return self._answer(200, work(request))
        except (BadRequest, ValueError) as error:
            return self._answer(400, {"stop": str(error) if isinstance(error, BadRequest) else "Not understood."})
        except Exception as error:  # the owner must see that it failed, never a half-finished result
            print(f"AURELIA could not finish: {type(error).__name__}: {error}")
            return self._answer(500, {"stop": "AURELIA could not finish with these files. Nothing was saved. "
                                              "Check that the columns are matched correctly, then try again."})

    def _refuse(self, status, text):
        self.close_connection = True  # the rest of the request is not read
        self._answer(status, {"stop": text})

    def log_message(self, *args):
        pass  # no record of what the owner does


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows, True would let two programs share one address


def make_server(port=8600):
    """The first free port from the one asked for."""
    for number in range(port, port + 20):
        try:
            return Server(("127.0.0.1", number), Handler)
        except OSError:
            continue
    raise OSError(f"No free port between {port} and {port + 19}.")
