// Loading the owner's own files: choose them, check what AURELIA recognised, answer a few questions, analyse.
// The files go only to the AURELIA program on this computer. Nothing is sent to the internet.
window.Own = (() => {
  const { esc } = Aurelia;
  const $ = s => document.querySelector(s);
  const MONEY = { AED: "UAE dirham", SAR: "Saudi riyal", QAR: "Qatari riyal", KWD: "Kuwaiti dinar", BHD: "Bahraini dinar", OMR: "Omani rial",
    EGP: "Egyptian pound", JOD: "Jordanian dinar", USD: "US dollar", EUR: "Euro", GBP: "British pound", CAD: "Canadian dollar", AUD: "Australian dollar",
    INR: "Indian rupee", PKR: "Pakistani rupee", BDT: "Bangladeshi taka", LKR: "Sri Lankan rupee", PHP: "Philippine peso", MYR: "Malaysian ringgit",
    SGD: "Singapore dollar", TRY: "Turkish lira", ZAR: "South African rand", NGN: "Nigerian naira", KES: "Kenyan shilling", CHF: "Swiss franc", JPY: "Japanese yen" };
  const KEEP = "aurelia-about";
  let page, box, kinds = null, files = [], open = new Set(), dayFirst = null, busy = false, message = null, wanted = null;
  let about = { name: "", currency: "AED", vat: "5" };
  try { about = { ...about, ...JSON.parse(localStorage.getItem(KEEP)) }; } catch { /* starts with the usual */ }
  // Everything below is optional, and is forgotten when the page closes.
  const BILLS = ["Rent", "Wages", "Electricity and water", "Phone and internet", "Adverts", "Software", "Insurance"];
  const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  const more = { typing: new Set(), bills: BILLS.map(name => ({ name, amount: "" })), costs: {}, list: null, closed: new Set(), events: [], goal: "", note: "" };

  async function ask(path, body) {
    const reply = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return reply.json();
  }
  const read = file => new Promise((yes, no) => { const r = new FileReader(); r.onload = () => yes(String(r.result).split(",")[1] || ""); r.onerror = no; r.readAsDataURL(file); });
  const number = v => { const t = String(v ?? "").replace(/[%\s]/g, "").replace(/,(?=\d{3}(\D|$))/g, "").replace(",", "."); return t === "" ? null : Number.isFinite(+t) ? +t : t; };

  // ---- What is still missing ----
  const label = (kind, name) => kinds[kind].fields.find(f => f.name === name).label;
  const lacking = f => kinds[f.kind].needs.filter(group => !group.some(n => f.match[f.kind][n]));
  const of = kind => files.filter(f => f.kind === kind);
  const usable = kind => of(kind).some(f => !lacking(f).length);
  const costInSales = () => of("sales").some(f => f.match.sales.own_cost);
  const typedBills = () => more.bills.filter(b => b.name.trim() && String(b.amount).trim() !== "");
  const typedCosts = () => Object.entries(more.costs).filter(([, v]) => String(v).trim() !== "");

  // ---- Step 1: the files ----
  const TICK = `<svg class="o-mark" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/><path d="M6.5 12.5l3.6 3.6 7.4-8"/></svg>`;
  const ASK = `<svg class="o-mark ask" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/><path d="M12 6v7.5M12 17.4v.2"/></svg>`;
  const columnList = (f, now) => f.columns.map(c => `<option value="${esc(c)}"${c === now ? " selected" : ""}>${esc(c)}${f.example[c] ? ` (such as ${esc(f.example[c])})` : ""}</option>`).join("");
  const kindList = now => Object.entries(kinds).map(([k, v]) => `<option value="${k}"${k === now ? " selected" : ""}>${esc(v.label)}</option>`).join("");
  function fileRow(f) {
    const id = files.indexOf(f), need = f.kind && !f.error ? lacking(f) : [], title = f.sheet ? `${f.name}, sheet ${f.sheet}` : f.name;
    const about = f.error ? esc(f.error) : f.kind ? `${esc(kinds[f.kind].label)}, ${f.rows.toLocaleString("en-US")} rows` : "AURELIA could not tell what this is.";
    return `<li class="o-file">${f.error || !f.kind || need.length ? ASK : TICK}
      <div class="o-what"><b>${esc(title)}</b><span>${about}</span></div>
      <div class="o-do">${f.error || !f.kind ? "" : `<button data-open="${id}" aria-expanded="${open.has(f)}">${open.has(f) ? "Done" : "Change"}</button>`}<button data-drop="${id}" aria-label="Remove ${esc(title)}">Remove</button></div>
      ${!f.kind && !f.error ? `<label class="o-one">What is in it?<select id="k-${id}" data-kind="${id}"><option value="">Choose one</option>${kindList("")}</select></label>` : ""}
      ${open.has(f) ? "" : need.map(group => `<label class="o-one">Which column is this: ${esc(group.map(n => label(f.kind, n)).join(" or ").toLowerCase())}?<select id="n-${id}-${group[0]}" data-col="${group[0]}" data-file="${id}"><option value="">Choose a column</option>${columnList(f)}</select></label>`).join("")}
      ${open.has(f) && f.kind ? `<div class="o-change"><label class="o-one">This file is<select id="k-${id}" data-kind="${id}">${kindList(f.kind)}</select></label>
        <div class="o-grid">${kinds[f.kind].fields.map(({ name, label: text }) => `<label>${esc(text)}<select id="c-${id}-${name}" data-col="${name}" data-file="${id}"><option value="">Not in this file</option>${columnList(f, f.match[f.kind][name])}</select></label>`).join("")}</div></div>` : ""}</li>`;
  }

  // ---- Step 3: anything the owner wants to add ----
  const pickFile = (kind, words = "Add a file") => `<button data-want="${kind}">${words}</button>`;
  // For each kind of file: other ways of giving the same thing, and how to say that it does not apply.
  const OTHER = {
    item_costs: { type: "costs", none: "no_item_costs", say: "I only sell services", done: "Not needed: you only sell services." },
    expenses: { type: "bills" }, staff_shifts: { none: "no_staff", say: "I pay no wages", done: "Not needed: you pay no wages." },
    inventory: { none: "no_waste", say: "I throw nothing away", done: "Not needed: nothing is thrown away." } };
  function addRow(kind) {
    const k = kinds[kind], other = OTHER[kind] || {}, mine = of(kind), typing = other.type && more.typing.has(other.type);
    const typed = other.type === "costs" ? typedCosts().length : other.type === "bills" ? typedBills().length : 0;
    const wagesTyped = kind === "staff_shifts" && typedBills().some(b => /wage|salar/i.test(b.name)) && !of("expenses").length;
    const done = mine.length ? usable(kind) ? "Added." : "Added. One answer is needed above." : kind === "item_costs" && costInSales() ? "Found in your sales file."
      : other.none && about[other.none] ? other.done : typed ? `You typed ${typed}.` : wagesTyped ? "Your wages are typed under bills. Add shifts to see quiet hours with too many people." : "";
    const settled = done && !typed && !wagesTyped;
    return `<li class="o-add">${done && !(mine.length && !usable(kind)) ? TICK : `<i class="o-mark none"></i>`}<div class="o-what"><b>${esc(k.label)}</b><span>${done || esc(k.why)}</span></div>
      <div class="o-do">${mine.length ? pickFile(kind, "Add another") : other.none && about[other.none] ? `<button data-none="${other.none}">Undo</button>` : settled ? "" :
        `${pickFile(kind)}${other.type ? `<button data-type="${other.type}" aria-expanded="${!!typing}">${typing ? "Done" : "Type it in"}</button>` : ""}${other.none && !typed && !wagesTyped ? `<button data-none="${other.none}">${other.say}</button>` : ""}`}</div>
      ${typing && !settled ? other.type === "bills" ? billsForm() : costsForm() : ""}</li>`;
  }
  const billsForm = () => `<div class="o-change"><p>Write what you pay in a normal month, in ${esc(about.currency)}. Leave out what you do not have.</p><div class="o-pairs">${more.bills.map((b, i) => `<div>${i < BILLS.length ? `<label for="b-${i}">${b.name}</label>` : `<input id="bn-${i}" data-bill="${i}" data-part="name" maxlength="60" value="${esc(b.name)}" placeholder="What is it for?" aria-label="Name of this bill">`}<input id="b-${i}" data-bill="${i}" data-part="amount" inputmode="decimal" value="${esc(b.amount)}" placeholder="A month"${i < BILLS.length ? "" : ` aria-label="Amount a month"`}></div>`).join("")}</div>${more.bills.length < 40 ? "<button data-newbill>Add another bill</button>" : ""}</div>`;
  function costsForm() {
    if (!more.list) return `<div class="o-change"><p role="status">Looking for your products.</p></div>`;
    if (more.list.stop) return `<div class="o-change"><p>${esc(more.list.stop)}</p></div>`;
    return `<div class="o-change"><p>Write what one costs you to buy or make, in ${esc(about.currency)}. Start with the first few: they sell the most.${more.list.all > more.list.products.length ? ` These are the top ${more.list.products.length} of ${more.list.all}.` : ""} A product with no cost is left out of profit.</p>
      <div class="o-pairs">${more.list.products.map((p, i) => `<div><label for="p-${i}">${esc(p.name)}<small>sold at ${p.price.toLocaleString("en-US")}</small></label><input id="p-${i}" data-cost="${esc(p.name)}" inputmode="decimal" value="${esc(more.costs[p.name] || "")}" placeholder="Costs me"></div>`).join("")}</div></div>`;
  }
  const extra = (id, title, state, inside) => `<details class="o-extra" data-extra="${id}"${open.has(id) ? " open" : ""}><summary><b>${title}</b><span>${state}</span></summary><div>${inside}</div></details>`;
  function extras() {
    const limits = [["margin", "A product should keep at least this much of each sale, in %"], ["waste", "Throwing away more than this is too much, in %"], ["staff", "People needed at any time"], ["smallest", `Smallest problem worth showing, in ${about.currency} a month`]];
    const events = more.events.filter(e => e.what.trim() && e.from).length, set = limits.filter(([id]) => String(about[id] ?? "").trim() !== "").length;
    return extra("closed", "Days you are closed", more.closed.size ? [...more.closed].sort().map(d => DAYS[d]).join(", ") : "So quiet days are not taken for missing records", `<div class="o-days">${DAYS.map((d, i) => `<label><input type="checkbox" id="d-${i}" data-closed="${i}"${more.closed.has(i) ? " checked" : ""}><span>${d}</span></label>`).join("")}</div>`)
      + extra("events", "Special days or changes", events ? `${events} added` : "Ramadan, a sale, a new price, a renovation", `<p>AURELIA mentions these beside a problem that happened at the same time.</p>${more.events.map((e, i) => `<div class="o-event"><label>What happened<input id="e-${i}" data-event="${i}" data-part="what" maxlength="80" value="${esc(e.what)}"></label><label>From<input type="date" id="ef-${i}" data-event="${i}" data-part="from" value="${esc(e.from)}"></label><label>To, if longer than a day<input type="date" id="et-${i}" data-event="${i}" data-part="to" value="${esc(e.to)}"></label><button data-noevent="${i}">Remove</button></div>`).join("")}${more.events.length < 20 ? "<button data-newevent>Add a special day</button>" : ""}`)
      + extra("goal", "Your sales goal", String(more.goal).trim() ? `${esc(more.goal)} a month` : "See how far you are from it", `<label class="o-one">Sales you aim for in a month, in ${esc(about.currency)}, without tax<input id="o-goal" data-more="goal" inputmode="decimal" value="${esc(more.goal)}"></label>`)
      + extra("limits", "Your own limits", set ? `${set} set` : "AURELIA picks limits that fit your business", `<div class="o-grid">${limits.map(([id, text]) => `<label>${text}<input id="o-${id}" data-about="${id}" inputmode="decimal" value="${esc(about[id] || "")}" placeholder="Let AURELIA pick"></label>`).join("")}</div>`)
      + extra("note", "A note", more.note.trim() ? "Added" : "Anything else worth remembering", `<label class="o-one">It is shown with your results. It does not change any figure.<textarea id="o-note" data-more="note" rows="3" maxlength="1000">${esc(more.note)}</textarea></label>`);
  }

  // The line beside the button: what to do next, or which money and tax will be used.
  function say() {
    const ready = files.length && usable("sales");
    return message ? `<b>${esc(message)}</b>` : !files.length ? "" : ready ? `Ready. Amounts are in <b>${esc(about.currency)}</b>, with <b>${String(about.vat).trim() === "" ? "tax not filled in" : esc(about.vat) + "% tax"}</b> included.` : of("sales").length ? "Answer the question about your sales file to continue." : "Now add your sales file: what you sold, when and for how much.";
  }
  function draw() {
    const held = document.activeElement, inside = box.contains(held) && held !== box, focus = inside && held.id, mark = inside && [...held.attributes].find(a => a.name.startsWith("data-")), top = box.scrollTop, ready = files.length && usable("sales");
    box.innerHTML = `<div class="o-page">
      <button class="o-close" data-close>Close</button>
      <h1>Add your files</h1>
      <p class="o-lead">Excel and CSV files both work. They stay on this computer.</p>
      <label class="o-drop${files.length ? " small" : ""}" id="o-drop"><input type="file" id="o-input" multiple accept=".csv,.tsv,.txt,.xlsx,.xls"><b>${busy ? "Reading your files" : files.length ? "Add more files" : "Drop your sales file here"}</b>${files.length || busy ? "" : `<span>The list of what you sold, from your till, shop system or spreadsheet.</span><em>Choose files</em>`}</label>
      ${files.length ? `<ul class="o-files">${files.map(fileRow).join("")}</ul>` : ""}
      ${ready ? `<h2>Check three things</h2>
      <div class="o-about">
        <label>Business name<input id="o-name" data-about="name" maxlength="60" value="${esc(about.name)}" placeholder="My business"></label>
        <label>Currency<select id="o-currency" data-about="currency">${Object.entries(MONEY).map(([c, n]) => `<option value="${c}"${c === about.currency ? " selected" : ""}>${c}, ${n}</option>`).join("")}</select></label>
        <label>Tax inside your prices, in %<input id="o-vat" data-about="vat" inputmode="decimal" value="${esc(about.vat)}" placeholder="Write 0 if none"></label>
      </div>
      <h2>Add more to learn more</h2>
      <p class="o-lead">All of this is optional. Add as much or as little as you like.</p>
      <ul class="o-files">${Object.keys(kinds).filter(k => k !== "sales").map(addRow).join("")}</ul>
      <div class="o-extras">${extras()}</div>` : ""}
      ${files.length ? `<div class="o-foot">${message === "dates" ? `<div class="o-ask" role="alert"><p><b>One question about your dates.</b> In your files, does 03/04/2026 mean 3 April or 4 March?</p><button data-day="1">3 April, day first</button><button data-day="0">4 March, month first</button></div>`
        : `<p role="status" id="o-say">${say()}</p><button class="o-main" data-analyse${ready && !busy ? "" : " disabled"}>${busy ? "Working" : "Analyse my business"}</button>`}</div>` : message ? `<p role="alert" class="o-lead"><b>${esc(message)}</b></p>` : ""}</div>`;
    box.scrollTop = top;
    // Drawing again removes the button that was pressed. Its place is kept for people who use the keyboard.
    if (inside) ((focus && document.getElementById(focus)) || (mark && [...box.querySelectorAll(`[${mark.name}]`)].find(e => e.getAttribute(mark.name) === mark.value && !e.disabled)) || box.querySelector("[data-close]")).focus({ preventScroll: true });
  }

  // ---- What the buttons do ----
  const same = (a, b) => a.name === b.name && (a.sheet || "") === (b.sheet || "");
  async function take(list) {
    const chosen = [...list], hope = wanted; wanted = null; if (!chosen.length || busy) return;
    busy = true; message = null; draw();
    try {
      const sent = await Promise.all(chosen.map(async f => ({ name: f.name, data: await read(f) })));
      const found = await ask("api/look", { files: sent });
      if (found.stop) message = found.stop;
      else {
        kinds = found.kinds; more.list = null;
        for (const f of found.files) {
          f.data = sent.find(s => s.name === f.name).data;
          // The owner said what this file is by pressing the button beside it. That beats a guess, when it can be true.
          if (hope && !f.error && f.kind !== hope && (!f.kind || !lacking({ ...f, kind: hope }).length)) f.kind = hope;
          files = files.filter(old => !same(old, f)); files.push(f);
        }
      }
    } catch { message = "AURELIA is not answering. Is its window still open?"; }
    busy = false; draw();
  }
  const sending = (f) => ({ name: f.name, sheet: f.sheet || "", data: f.data, kind: f.kind, match: f.match[f.kind] });
  async function listProducts() {
    if (more.list) return;
    try { more.list = await ask("api/products", { files: of("sales").filter(f => !f.error && !lacking(f).length).map(sending), day_first: dayFirst }); }
    catch { more.list = { stop: "AURELIA is not answering. Is its window still open?" }; }
    draw();
  }
  // Something half typed would be left out without a word, so the owner is asked about it first.
  function halfTyped() {
    const text = v => String(v).trim(), names = new Set();
    if (!of("expenses").length) for (const [i, b] of more.bills.entries()) {
      if (i >= BILLS.length && !text(b.name) && text(b.amount)) return `One bill of ${text(b.amount)} has no name. Write what it is for, or clear the amount.`;
      if (i >= BILLS.length && text(b.name) && !text(b.amount)) return `The bill "${text(b.name)}" has no amount. Write what you pay a month, or clear its name.`;
      if (text(b.name) && text(b.amount)) { const n = text(b.name).toLowerCase(); if (names.has(n)) return `The bill "${text(b.name)}" is there twice. Put the two amounts together, or give one another name.`; names.add(n); }
    }
    for (const e of more.events) {
      if (text(e.what) && !e.from) return `The special day "${text(e.what)}" needs a date.`;
      if (!text(e.what) && (e.from || e.to)) return "A special day has a date but no name. Write what happened, or remove it.";
    }
    return null;
  }
  async function analyse() {
    message = halfTyped(); if (message) return draw();
    busy = true; message = null; draw();
    try {
      const without = id => about[id] === true && !of({ no_item_costs: "item_costs", no_staff: "staff_shifts", no_waste: "inventory" }[id]).length;
      const reply = await ask("api/analyse", {
        files: files.filter(f => f.kind && !f.error).map(sending), day_first: dayFirst,
        about: { name: about.name, currency: about.currency, vat: number(about.vat), no_item_costs: without("no_item_costs") && !costInSales(), no_staff: without("no_staff"), no_waste: without("no_waste") },
        limits: { margin: number(about.margin), waste: number(about.waste), staff: number(about.staff), smallest: number(about.smallest) },
        more: { bills: Object.fromEntries(typedBills().map(b => [b.name.trim(), number(b.amount)])), costs: Object.fromEntries(typedCosts().map(([n, v]) => [n, number(v)])),
          closed: [...more.closed], events: more.events.filter(e => e.what.trim() && e.from), goal: number(more.goal), note: more.note } });
      busy = false;
      if (reply.ask) message = "dates";
      else if (reply.stop) message = reply.stop;
      else { box.close(); return show(reply.report); }
    } catch { busy = false; message = "AURELIA is not answering. Is its window still open?"; }
    draw();
  }
  function show(report) {
    Aurelia.add("own", report); Aurelia.use("own"); page.load(); menu("own"); choices();
    if (document.body.classList.contains("off")) $("#go").click(); else page.change("own");
  }

  // ---- The start screen and the switcher ----
  const title = id => { const b = Aurelia.of(id); return id === "own" ? `${b.name} (your files)` : `${b.kind[0].toUpperCase()}${b.kind.slice(1)} (fake data)`; };
  let here = false;
  function menu(now) {
    $("#pick").innerHTML = Aurelia.ids.map(id => `<option value="${id}"${id === now ? " selected" : ""}>${esc(!Aurelia.phone() ? title(id) : innerWidth < 350 && Aurelia.of(id).fake ? `Fake ${Aurelia.of(id).kind}` : title(id).replace("fake data", "fake"))}</option>`).join("") + (here ? `<option value="load">${Aurelia.of("own") ? "Change my files" : "Use my own files"}</option>` : "");
  }
  // The businesses to choose from on the opening screen. The owner's own joins them once it is loaded.
  function choices() {
    $("#choose").querySelectorAll("label").forEach(l => l.remove());
    $("#choose").insertAdjacentHTML("beforeend", Aurelia.ids.map(id => `<label><input type="radio" name="b" value="${id}"${id === Aurelia.D.id ? " checked" : ""}>${esc(id === "own" ? Aurelia.of(id).name : title(id).replace(" (fake data)", ""))}</label>`).join(""));
  }
  // Back to the opening screen. Each look puts its own picture back in page.home().
  function home() {
    document.body.classList.add("off"); $("#go").disabled = $("#choose").disabled = $("#mine").disabled = false;
    $("#say").textContent = "See where any business's money really goes."; choices(); page.home(); $("#go").focus({ preventScroll: true });
  }
  function setup(given) {
    page = given;
    box = document.createElement("dialog"); box.id = "own"; box.setAttribute("aria-label", "Load your own files"); document.body.append(box);
    menu(Aurelia.D.id);
    choices();
    $("#choose").addEventListener("change", e => { Aurelia.use(e.target.value); page.load(); menu(e.target.value); });
    $("#pick").addEventListener("change", e => {
      const id = e.target.value;
      if (id === "load") { menu(Aurelia.D.id); start(); return; }
      Aurelia.use(id); page.load(); page.change(id);
    });
    $("#mine").addEventListener("click", start);
    // Own files need the AURELIA program. A copy on a website has none, so it never offers this.
    fetch("api/ready").then(r => r.json()).then(r => { here = r.ready === true; kinds = r.kinds; $("#mine").hidden = !here; menu(Aurelia.D.id); }).catch(() => { $("#choose legend").textContent = "Try an invented business"; });

    $("#back").addEventListener("click", home);
    document.addEventListener("click", e => { if (e.target.closest("[data-more-files]")) start(); });
    const flip = (set, v) => set.has(v) ? set.delete(v) : set.add(v);
    box.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      const s = b.dataset;
      if ("close" in s) return box.close();
      if ("analyse" in s) return analyse();
      if (s.day) { dayFirst = s.day === "1"; more.list = null; return analyse(); }
      if (s.want) { wanted = s.want; return $("#o-input").click(); }
      if (s.drop) { files.splice(+s.drop, 1); more.list = null; }
      else if (s.open) flip(open, files[s.open]);
      else if (s.none) about[s.none] = !about[s.none];
      else if (s.type) { flip(more.typing, s.type); if (s.type === "costs" && more.typing.has("costs")) listProducts(); }
      else if ("newbill" in s) more.bills.push({ name: "", amount: "" });
      else if ("newevent" in s) more.events.push({ what: "", from: "", to: "" });
      else if (s.noevent) more.events.splice(+s.noevent, 1);
      message = null; draw();
      if ("newbill" in s) $(`#bn-${more.bills.length - 1}`).focus();
      if ("newevent" in s) $(`#e-${more.events.length - 1}`).focus();
    });
    box.addEventListener("toggle", e => { const id = e.target.dataset?.extra; if (id) e.target.open ? open.add(id) : open.delete(id); }, true);
    // Typing is kept as it happens. The screen is only drawn again when something else on it changes.
    box.addEventListener("input", e => {
      const s = e.target.dataset, v = e.target.value;
      if (s.bill) more.bills[s.bill][s.part] = v;
      else if ("cost" in s) more.costs[s.cost] = v;
      else if (s.event) more.events[s.event][s.part] = v;
      else if (s.more) more[s.more] = v;
      else if (s.about && e.target.tagName === "INPUT") about[s.about] = v;
      else return;
      message = null; const line = $("#o-say"); if (line) line.innerHTML = say();
    });
    box.addEventListener("change", e => {
      const s = e.target.dataset, v = e.target.value || null;
      if (e.target.id === "o-input") return take(e.target.files);
      if (s.kind) { files[s.kind].kind = v; more.list = null; }
      else if (s.col) { const f = files[s.file], m = f.match[f.kind]; for (const n in m) if (v && m[n] === v) m[n] = null; m[s.col] = v; more.list = null; }
      else if (s.closed) flip(more.closed, +s.closed);
      else if (s.about === "currency") { about.currency = v; about.vat = v === "AED" ? "5" : ""; remember(); } // other countries: the owner must say
      else { if (s.about) remember(); return; }
      if (more.typing.has("costs") && !more.list) listProducts();
      message = null; draw();
    });
    const over = on => e => { e.preventDefault(); $("#o-drop")?.classList.toggle("over", on); };
    // Closing the file window without choosing forgets which button opened it.
    box.addEventListener("cancel", () => { wanted = null; });
    box.addEventListener("dragover", over(true)); box.addEventListener("dragleave", over(false));
    box.addEventListener("drop", e => { over(false)(e); wanted = null; take(e.dataTransfer.files); });
    // A file dropped anywhere on the page opens this screen with it.
    document.addEventListener("dragover", e => { if (here) e.preventDefault(); });
    document.addEventListener("drop", e => { if (!here || box.open || !e.dataTransfer?.files.length) return; e.preventDefault(); start(); take(e.dataTransfer.files); });
  }
  function remember() { try { localStorage.setItem(KEEP, JSON.stringify({ name: about.name, currency: about.currency, vat: about.vat })); } catch { /* asked again next time */ } }
  function start() { message = null; draw(); box.showModal(); }
  return { setup };
})();
