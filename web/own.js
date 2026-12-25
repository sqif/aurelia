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
  let page, box, kinds = null, files = [], open = new Set(), dayFirst = null, busy = false, message = null;
  let about = { name: "", currency: "AED", vat: "5" };
  try { about = { ...about, ...JSON.parse(localStorage.getItem(KEEP)) }; } catch { /* starts with the usual */ }

  async function ask(path, body) {
    const reply = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return reply.json();
  }
  const read = file => new Promise((yes, no) => { const r = new FileReader(); r.onload = () => yes(String(r.result).split(",")[1] || ""); r.onerror = no; r.readAsDataURL(file); });

  // ---- What is still missing ----
  const label = (kind, name) => kinds[kind].fields.find(f => f.name === name).label;
  const lacking = f => kinds[f.kind].needs.filter(group => !group.some(n => f.match[f.kind][n])).map(g => g.map(n => label(f.kind, n)).join(" or "));
  const of = kind => files.filter(f => f.kind === kind);
  const usable = kind => of(kind).some(f => !lacking(f).length);
  const costInSales = () => of("sales").some(f => f.match.sales.own_cost);

  // ---- Drawing the screen ----
  function columns(f) {
    const need = lacking(f), id = files.indexOf(f);
    return `<details class="o-cols" data-file="${id}"${need.length || open.has(f) ? " open" : ""}><summary>${need.length ? "Match the columns" : "Check the columns"}</summary>
      <div class="o-grid">${kinds[f.kind].fields.map(({ name, label: text }) => {
        const col = f.match[f.kind][name], needed = kinds[f.kind].needs.some(g => g.includes(name) && !g.some(n => f.match[f.kind][n]));
        return `<label class="${needed ? "o-need" : ""}"><span>${esc(text)}</span><select id="c-${id}-${name}" data-col="${name}" data-file="${id}"><option value="">Not in this file</option>${f.columns.map(c => `<option${c === col ? " selected" : ""}>${esc(c)}</option>`).join("")}</select><small>${col ? `For example: ${esc(f.example[col] || "empty")}` : needed ? "Needed" : ""}</small></label>`;
      }).join("")}</div></details>`;
  }
  function given(f) {
    const need = lacking(f), id = files.indexOf(f);
    return `<div class="o-file"><b>${esc(f.name)}</b><span>${f.rows.toLocaleString("en-US")} rows</span>${need.length ? `<p class="o-need">Which column is this? ${esc(need.join(", "))}</p>` : ""}${columns(f)}
      <div class="o-row"><label>This file is<select id="k-${id}" data-kind="${id}">${options(f.kind)}</select></label><button data-drop="${id}">Remove</button></div></div>`;
  }
  const options = now => `<option value="">${now ? "Do not use it" : "Choose what it is"}</option>` + Object.entries(kinds).map(([k, v]) => `<option value="${k}"${k === now ? " selected" : ""}>${esc(v.label)}</option>`).join("");
  function slot(kind) {
    const mine = of(kind), k = kinds[kind];
    return `<section class="o-slot ${mine.length ? usable(kind) ? "full" : "wait" : ""}"><h3>${esc(k.label)}</h3>${mine.length ? mine.map(given).join("") : `<p>${esc(k.why)}</p>`}</section>`;
  }
  const tick = (id, text, when) => when ? `<label class="o-tick"><input type="checkbox" id="o-${id}" data-about="${id}"${about[id] ? " checked" : ""}><span>${text}</span></label>` : "";

  // The line beside the button: what to do next, or which money and tax will be used.
  function say() {
    const ready = files.length && usable("sales");
    return message ? `<b>${esc(message)}</b>` : !files.length ? "" : ready ? `Amounts are in <b>${esc(about.currency)}</b>, with <b>${about.vat === "" ? "tax not filled in" : esc(about.vat) + "% tax"}</b> included. You can change this above.${files.some(f => f.kind && !f.error && lacking(f).length) ? " Files with columns still to match are left out." : ""}` : of("sales").length ? "Match the columns marked in the sales file to continue." : "Add your sales file to continue.";
  }
  function draw() {
    const focus = document.activeElement?.id, top = box.scrollTop, stray = files.filter(f => !f.kind || f.error);
    const ready = files.length && usable("sales");
    box.innerHTML = `<div class="o-page">
      <button class="o-close" data-close>Close</button>
      <h1>${files.length ? "Check your files" : "Load your own files"}</h1>
      <p class="o-lead">Any business works: a shop, a salon, a restaurant, an online store. Save each table from your till, shop system or Excel as a CSV file, then drop them all here together. They stay on this computer.</p>
      <label class="o-drop" id="o-drop"><input type="file" id="o-input" multiple accept=".csv,.tsv,.txt,.xlsx,.xls"><b>${busy ? "Reading" : files.length ? "Add more files" : "Drop files here, or choose them"}</b><span>Only the sales file is needed. Each other file shows you more.</span></label>
      ${stray.length ? `<div class="o-stray">${stray.map(f => { const id = files.indexOf(f); return `<div class="o-file"><b>${esc(f.name)}</b>${f.error ? `<p class="o-need">${esc(f.error)}</p>` : `<p>AURELIA could not tell what this file is, so it is not used.</p>`}<div class="o-row">${f.error ? "" : `<label>This file is<select id="k-${id}" data-kind="${id}">${options("")}</select></label>`}<button data-drop="${id}">Remove</button></div></div>`; }).join("")}</div>` : ""}
      ${kinds ? `<div class="o-slots">${Object.keys(kinds).map(slot).join("")}</div>` : ""}
      ${ready ? `<h2>About the business</h2>
      <div class="o-about">
        <label>Name<input id="o-name" data-about="name" maxlength="60" value="${esc(about.name)}" placeholder="My business"></label>
        <label>Currency<select id="o-currency" data-about="currency">${Object.entries(MONEY).map(([c, n]) => `<option value="${c}"${c === about.currency ? " selected" : ""}>${c}, ${n}</option>`).join("")}</select></label>
        <label>Tax (VAT) included in your prices, in %<input id="o-vat" data-about="vat" inputmode="decimal" value="${esc(about.vat)}" placeholder="Write 0 if none"></label>
      </div>
      ${tick("no_item_costs", "I sell services, so what I sell costs me nothing to buy or make", !of("item_costs").length && !costInSales())}
      ${tick("no_staff", "I pay no wages", !of("staff_shifts").length)}
      ${tick("no_waste", "I have no stock that gets thrown away", !of("inventory").length)}
      <details class="o-limits"><summary>Change the limits</summary><p>Leave these empty and AURELIA picks limits that fit the size of the business.</p><div class="o-about">
        ${[["margin", "A product should keep at least this much of each sale, in %"], ["waste", "Throwing away more than this is too much, in % (usually 8)"], ["staff", "People needed at any time (usually 1)"], ["smallest", "Smallest problem worth showing, in money a month"]].map(([id, text]) => `<label>${text}<input id="o-${id}" data-about="${id}" inputmode="decimal" value="${esc(about[id] || "")}"></label>`).join("")}
      </div></details>` : ""}
      <div class="o-foot">${message === "dates" ? `<div class="o-ask" role="alert"><p><b>One question about your dates.</b> In your files, does 03/04/2026 mean 3 April or 4 March?</p><button data-day="1">3 April, day first</button><button data-day="0">4 March, month first</button></div>`
        : `<p role="status" id="o-say">${say()}</p>
          ${files.length ? `<button class="o-main" data-analyse${ready && !busy ? "" : " disabled"}>${busy ? "Working" : "Analyse my business"}</button>` : ""}`}</div></div>`;
    box.scrollTop = top;
    if (focus) document.getElementById(focus)?.focus({ preventScroll: true });
    if (message) $(".o-foot").scrollIntoView({ block: "nearest" });
  }

  // ---- What the buttons do ----
  async function take(list) {
    const chosen = [...list]; if (!chosen.length || busy) return;
    busy = true; message = null; draw();
    try {
      const sent = await Promise.all(chosen.map(async f => ({ name: f.name, data: await read(f) })));
      const found = await ask("api/look", { files: sent });
      if (found.stop) message = found.stop;
      else {
        kinds = found.kinds;
        found.files.forEach((f, i) => { files = files.filter(old => old.name !== f.name); files.push({ ...f, data: sent[i].data }); });
      }
    } catch { message = "AURELIA is not answering. Is its window still open?"; }
    busy = false; draw();
  }
  const number = v => { const t = String(v ?? "").replace(",", ".").replace("%", "").trim(); return t === "" ? null : Number.isFinite(+t) ? +t : t; };
  async function analyse() {
    busy = true; message = null; draw();
    try {
      const yes = id => $(`#o-${id}`)?.checked === true;
      const reply = await ask("api/analyse", {
        files: files.filter(f => f.kind && !f.error).map(f => ({ name: f.name, data: f.data, kind: f.kind, match: f.match[f.kind] })), day_first: dayFirst,
        about: { name: about.name, currency: about.currency, vat: number(about.vat), no_item_costs: yes("no_item_costs"), no_staff: yes("no_staff"), no_waste: yes("no_waste") },
        limits: { margin: number(about.margin), waste: number(about.waste), staff: number(about.staff), smallest: number(about.smallest) } });
      busy = false;
      if (reply.ask) message = "dates";
      else if (reply.stop) message = reply.stop;
      else { box.close(); return show(reply.report); }
    } catch { busy = false; message = "AURELIA is not answering. Is its window still open?"; }
    draw();
  }
  function show(report) {
    Aurelia.add("own", report); Aurelia.use("own"); page.load(); menu("own");
    if (document.body.classList.contains("off")) $("#go").click(); else page.change("own");
  }

  // ---- The start screen and the switcher ----
  const title = id => { const b = Aurelia.of(id); return id === "own" ? `${b.name} (your files)` : `${b.kind[0].toUpperCase()}${b.kind.slice(1)} (fake data)`; };
  let here = false;
  function menu(now) {
    $("#pick").innerHTML = Aurelia.ids.map(id => `<option value="${id}"${id === now ? " selected" : ""}>${esc(title(id))}</option>`).join("") + (here ? `<option value="load">${Aurelia.of("own") ? "Change my files" : "Use my own files"}</option>` : "");
  }
  function setup(given) {
    page = given;
    box = document.createElement("dialog"); box.id = "own"; box.setAttribute("aria-label", "Load your own files"); document.body.append(box);
    menu(Aurelia.D.id);
    $("#choose").insertAdjacentHTML("beforeend", Aurelia.ids.map((id, i) => `<label><input type="radio" name="b" value="${id}"${i ? "" : " checked"}>${esc(title(id).replace(" (fake data)", ""))}</label>`).join(""));
    $("#choose").addEventListener("change", e => { Aurelia.use(e.target.value); page.load(); menu(e.target.value); });
    $("#pick").addEventListener("change", e => {
      const id = e.target.value;
      if (id === "load") { menu(Aurelia.D.id); start(); return; }
      Aurelia.use(id); page.load(); page.change(id);
    });
    $("#mine").addEventListener("click", start);
    // Own files need the AURELIA program. A copy on a website has none, so it never offers this.
    fetch("api/ready").then(r => r.json()).then(r => { here = r.ready === true; kinds = r.kinds; $("#mine").hidden = !here; menu(Aurelia.D.id); }).catch(() => { $("#choose legend").textContent = "Try an invented business"; });

    box.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      const s = b.dataset;
      if ("close" in s) box.close();
      else if ("analyse" in s) analyse();
      else if (s.day) { dayFirst = s.day === "1"; analyse(); }
      else if (s.drop) { files.splice(+s.drop, 1); message = null; draw(); }
    });
    box.addEventListener("toggle", e => { const f = files[e.target.dataset?.file]; if (f) e.target.open ? open.add(f) : open.delete(f); }, true);
    box.addEventListener("change", e => {
      const s = e.target.dataset;
      if (e.target.id === "o-input") return take(e.target.files);
      if (s.kind) files[s.kind].kind = e.target.value || null;
      else if (s.col) { const f = files[s.file], m = f.match[f.kind], v = e.target.value || null; for (const n in m) if (v && m[n] === v) m[n] = null; m[s.col] = v; open.add(f); }
      else if (s.about) {
        about[s.about] = e.target.type === "checkbox" ? e.target.checked : e.target.value;
        if (s.about === "currency") about.vat = e.target.value === "AED" ? "5" : ""; // other countries: the owner must say
        else if (e.target.type !== "checkbox") return remember();
        remember();
      } else return;
      message = null; draw();
    });
    box.addEventListener("input", e => { const s = e.target.dataset; if (s.about && e.target.tagName === "INPUT" && e.target.type !== "checkbox") { about[s.about] = e.target.value; message = null; const line = $("#o-say"); if (line) line.innerHTML = say(); } });
    const over = on => e => { e.preventDefault(); $("#o-drop").classList.toggle("over", on); };
    box.addEventListener("dragover", over(true)); box.addEventListener("dragleave", over(false));
    box.addEventListener("drop", e => { over(false)(e); take(e.dataTransfer.files); });
  }
  function remember() { try { localStorage.setItem(KEEP, JSON.stringify({ name: about.name, currency: about.currency, vat: about.vat })); } catch { /* asked again next time */ } }
  function start() { message = null; draw(); box.showModal(); }
  return { setup };
})();
