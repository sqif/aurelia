// Shared by both looks: the text panel, the decisions and the price tester.
// Every figure was worked out by AURELIA's Python code. Only the price tester calculates here.
window.Aurelia = (() => {
  const ALL = window.EXAMPLES;
  let D, byKey, biggest;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const aed = (v, d = 0) => v === null || v === undefined ? "not known" : D.currency + "\u00a0" + Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const list = items => `<ul>${items.map(i => `<li>${esc(i)}</li>`).join("")}</ul>`;

  // How the kinds of finding are grouped in the menu. A kind that is not listed counts as a problem.
  const KINDS = { overstaffed: "inefficiencies", dear_day: "inefficiencies", waste: "inefficiencies", stock_gap: "inefficiencies",
    low_margin: "opportunities", rising_cost: "opportunities" };
  const kind = f => f.key.split(":")[0];
  const groupOf = f => KINDS[kind(f)] || "problems";
  const VIEWS = [["home", "Money"], ["problems", "Problems"], ["inefficiencies", "Inefficiencies"],
    ["opportunities", "Opportunities"], ["products", "Best products"], ["decisions", "My decisions"], ["ask", "Ask"]];
  const group = view => D.findings.filter(f => groupOf(f) === view);
  const productOf = f => f && groupOf(f) === "opportunities" ? D.products.find(p => p.id === f.key.split(":")[1])?.name : null;

  // A few words for a finding, to write next to the picture.
  const SHORT = { overstaffed: "Staff hours", falling_spend: "Spend per visit", falling_profit: "Gross profit", falling_sales: "Sales", fewer_regulars: "Regulars", waste: "Thrown away", stock_gap: "Missing stock", low_margin: "Low margin", rising_cost: "Rising cost" };
  function short(f) {
    const [k, id] = f.key.split(":"), day = /^(weak|dear)_/.test(k) && /^[0-6]$/.test(id || "") ? WEEK[(+id + 1) % 7] : "";
    if (day) return k === "dear_day" ? `${day} bills` : k === "weak_hours" ? `${day} hours` : `${day}s`;
    const thing = k === "waste" || k === "stock_gap" ? id : D.products.find(p => p.id === id)?.name;
    return SHORT[k] ? SHORT[k] + (thing ? `: ${thing}` : "") : f.title.split(" ").slice(0, 3).join(" ");
  }

  // Chooses which business to show: an example, or the owner's own.
  function use(id) {
    D = ALL[id]; D.id = id;
    byKey = Object.fromEntries(D.findings.map(f => [f.key, f]));
    biggest = Math.max(1, ...D.findings.map(f => f.aed));
  }
  use(Object.keys(ALL)[0]);

  const month = (d, long) => new Date(d + "T12:00:00").toLocaleDateString("en-US", { month: long ? "long" : "short", year: "numeric" });
  const period = () => `${month(D.from)} to ${month(D.to)}`;
  // Where the money went. When costs are missing, only what is really known is shown.
  const complete = () => D.operating.operating_profit !== null;
  const priced = () => D.total.gross_profit !== null; // at least one product has a cost
  function parts() {
    const o = D.operating, t = D.total;
    if (complete()) return [["Cost of what was sold", o.item_cost, "cost"], ["Wages", o.wages, "wages"], [o.wages ? "Rent and other bills" : "All bills", o.expenses, "bills"],
      ["Stock thrown away", o.waste, "waste"], ["Left for the owner", o.operating_profit, "kept"]].filter(p => p[1] > 0);
    return [["Cost of what was sold", t.item_cost, "cost"], ["Gross profit, before bills", t.gross_profit, "gross"],
      ["Sales with no known cost", t.net_sales - t.costed_net_sales, "unknown"]].filter(p => p[1] > 0);
  }

  // Which days a finding is about: the marked weekdays, in the latest months of the data.
  const WEEK = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const weekday = d => new Date(d + "T12:00:00").getDay(); // 0 is Sunday
  const recent = d => d >= D.recent.from.slice(0, d.length) && d <= D.recent.to.slice(0, d.length);
  const marked = f => f.chart.bars.filter(b => b[2] && WEEK.includes(b[0])).map(b => WEEK.indexOf(b[0]));
  const isDay = f => { const w = marked(f); return d => recent(d) && (!w.length || w.includes(weekday(d))); };

  const COUNT = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
  const PLACE = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"];
  const SORTS = { gross: ["Earns the most", p => p.gross ?? -1], units: ["Sells the most", p => p.units], margin: ["Keeps the most of each sale", p => p.margin ?? -1] };

  // A phone or a small tablet, upright or on its side. The same rule is in own.css.
  const phone = () => matchMedia("(max-width:900px),(orientation:landscape) and (max-height:520px) and (min-width:560px)").matches;
  function start({ panel, nav, key, onChange }) {
    const state = { view: "home", finding: null, product: null, asked: null, top: "results", part: "evidence", sort: "gross", lab: {}, from: null };
    let decided = {};
    // The decisions belong to the business, not to the look. They used to be kept apart for each look, so those are read too.
    const place = () => `aurelia-decisions-${D.id}${D.id === "own" ? "-" + D.name : ""}`;
    const before = () => [key, "aurelia-mixed", "aurelia-cream", "aurelia-blue"].map(k => D.id === "cafe" ? k : `${k}-${D.id}${D.id === "own" ? "-" + D.name : ""}`);
    const nice = v => [.06, .12, .3, .6, 1.2, 3, 6, 12, 24, 36, 60, 120, 240, 600, 1200, 3000, 6000, 12000, 60000, 240000].reduce((a, b) => Math.abs(b - v) < Math.abs(a - v) ? b : a);
    const testable = () => D.products.filter(p => p.rcost !== null && p.runits > 0 && p.rnet > 0);
    function setLab(name) { if (!name) { state.lab = {}; return; } const p = D.products.find(x => x.name === name), max = nice(p.rnet / p.runits * .3); state.lab = { name, max, up: max / 3, lost: 5 }; }
    const chances = () => [...new Set(group("opportunities").map(productOf).filter(Boolean))];
    function ready() {
      decided = {};
      try { decided = JSON.parse([place(), ...before()].map(k => localStorage.getItem(k)).find(Boolean)) || {}; } catch { /* starts empty */ }
      const can = testable(); setLab((can.find(p => chances().includes(p.name)) || can[0])?.name);
    }
    ready();
    const save = () => { try { localStorage.setItem(place(), JSON.stringify(decided)); } catch { /* kept until the page closes */ } };
    const done = () => D.findings.filter(f => decided[f.key]).length;
    const money = f => `${f.estimate ? "about " : ""}${aed(f.aed)}`;

    const gaps = () => D.warnings.length ? `<details class="gaps"><summary>${D.warnings.length} ${D.warnings.length === 1 ? "gap" : "gaps"} in the data</summary>${list(D.warnings)}</details>` : "";
    // The three small tabs at the top of the panel. The last two say how the results were found.
    const TOPS = [["results", "Results"], ["checked", "What was checked"], ["files", "Files and limits"]];
    const hasTops = () => !byKey[state.finding] && (state.view === "home" || !!HEAD[state.view]);
    const PARTS = [["evidence", "Evidence"], ["money", "Money"], ["sure", "How sure"], ["reasons", "Reasons"], ["action", "Action"]]; // the same, inside one finding
    const strip = (all, kind, now) => `<div class="tops ${kind}" role="group" aria-label="What to show">${all.map(([id, n]) => `<button data-${kind}="${id}" aria-pressed="${id === now}">${n}</button>`).join("")}</div>`;
    const line = (name, value, more = "") => `<li><span>${esc(name)}</span><b>${esc(value)}</b>${more}</li>`;
    function checked() {
      const rows = D.checks.map(c => {
        const found = /^\d+ found/.exec(c.status), short = found ? found[0] : /^Checked, nothing found/.test(c.status) ? "Nothing found" : "Not checked";
        const more = c.status.replace(/^(\d+ found|Checked, nothing found|Not checked:)[. ]*/, "").replace(/^above (.+? a month)\. Smaller:/, "Smaller, under $1:");
        return more ? `<li><details name="check"><summary><span>${esc(c.name)}</span><b>${short}</b></summary><p>${esc(more[0].toUpperCase() + more.slice(1))}</p></details></li>` : line(c.name, short);
      });
      return `<h1>What AURELIA checked</h1><p class="lead">The same ${D.checks.length} checks are run for every business.${rows.some(r => r.includes("<details")) ? " Click a line with a + to read more." : ""}</p><ul class="lines">${rows.join("")}</ul>`;
    }
    const files = () => `<h1>Files and limits</h1><h2>Files used</h2><ul class="lines">${D.used.map(([n, rows, aside]) => line(n, `${rows.toLocaleString("en-US")} ${rows === 1 ? "row" : "rows"}`, aside ? `<small>${aside.toLocaleString("en-US")} more set aside</small>` : "")).join("")}</ul>
        <h2>Limits used</h2><ul class="lines">${line("A product earns too little when it keeps less than", `${D.rules.margin}% of a sale`)}${line("Too much is thrown away above", `${D.rules.waste}%`)}${line("Needed at any time", `${D.rules.staff} ${D.rules.staff === 1 ? "person" : "people"}`)}${line("Smallest problem shown", `${aed(D.rules.smallest)} a month`)}</ul>
        ${D.notes.length ? `<details><summary>Notes about the files</summary>${list(D.notes)}</details>` : ""}`;
    // The optional things the owner added: a goal, other numbers by day, special days and a note.
    function told() {
      const t = D.told; if (!t || !(t.goal || t.links.length || t.events.length || t.note)) return "";
      const day = d => new Date(d + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
      const bars = rows => { const top = Math.max(1e-9, ...rows.map(r => r[1])); return `<div class="bars">${rows.map(([l, v, on], i) => `<div class="${on ? "on" : ""}" style="--share:${(Math.max(0, v) / top * 100).toFixed(1)}%;--i:${i}"><span>${esc(l)}</span><i></i><b>${Math.round(v).toLocaleString("en-US")}</b></div>`).join("")}</div>`; };
      const g = t.goal;
      return `<h2>From the extra information</h2>
        ${g ? g.now === null ? `<p>Your goal of ${aed(g.target)} a month cannot be compared yet: there is no whole month of sales.</p>` : `<p><b>Sales goal.</b> ${g.now >= g.target ? "Reached" : `${aed(g.target - g.now)} a month to go`}, looking at the latest ${g.months === 1 ? "whole month" : `${g.months} whole months`}.</p>${bars([["Goal", g.target], ["Now, a month", g.now, true]])}` : ""}
        ${t.links.map(l => `<p><b>${esc(l.name)}.</b> ${esc(l.words)}</p>${l.bars.length ? bars(l.bars.map((b, i) => [...b, i === 1])) : ""}`).join("")}
        ${t.events.length ? `<p><b>Special days.</b> These are mentioned beside any problem from the same time.</p>${list(t.events.map(e => `${e.what}: ${e.from === e.to ? day(e.from) : `${day(e.from)} to ${day(e.to)}`}`))}` : ""}
        ${t.note ? `<p><b>Your note.</b> It does not change any figure.</p><p class="note">${esc(t.note)}</p>` : ""}`;
    }
    const row = f => `<button class="row" data-finding="${esc(f.key)}" style="--share:${(f.aed / biggest * 100).toFixed(1)}%">
        <span class="row-title">${esc(f.title)}</span>
        <span class="row-money">${money(f)}<small> a month</small></span>
        <span class="meter"><i></i></span>
        <span class="row-foot"><span class="sure ${f.sure}">${f.sure[0].toUpperCase() + f.sure.slice(1)} certainty</span>${decided[f.key] ? `<b class="stamp">${decided[f.key].what}</b>` : ""}</span>
      </button>`;

    const HEAD = {
      problems: n => [`${COUNT[n] || n} problem${n === 1 ? "" : "s"} to look at`, n ? "Biggest first. Less certain ones are moved down." : "Nothing big enough was found. Open What was checked, above, to see what could not be."],
      inefficiencies: n => [`${COUNT[n] || n} place${n === 1 ? "" : "s"} where money may be wasted`, n ? "Costs that look higher than they need to be." : "Nothing big enough was found, or a file is missing. Open What was checked, above."],
      opportunities: n => [`${COUNT[n] || n} chance${n === 1 ? "" : "s"} to earn more`, n ? "Popular products that keep too little of each sale." : "No popular product keeps too little of each sale, or its cost is not known."],
    };

    // The way to the other look. It starts the page again, so it is not offered while an owner's own files are loaded.
    const other = () => { const b = document.body.dataset; return b.other && !ALL.own ? `<p class="small">You are using the ${esc(b.look.toLowerCase())} look. <a href="${esc(b.address)}">Try the ${esc(b.other.toLowerCase())} look</a></p>` : ""; };

    function home() {
      const o = D.operating, t = D.total, full = complete();
      const whole = Math.max(1e-9, t.net_sales, ...parts().map(p => p[1]));  // a cost bigger than all sales still fits
      const c = D.currency, kept = full ? o.operating_profit / o.net_sales * 100 : t.margin_pct;
      const title = full ? `Out of every ${c} 100 sold, the business ${kept < 0 ? "loses" : "keeps"} ${c}\u00a0${Math.abs(kept).toFixed(2)}`
        : kept !== null ? `Out of every ${c} 100 sold, ${c}\u00a0${kept.toFixed(2)} is left after paying for what was sold` : `Sales were ${aed(t.net_sales)}. Profit cannot be shown yet`;
      return `<h1>${title}</h1>
        <p class="lead">Sales were ${aed(t.net_sales)} from ${period()}${D.vat ? ", without VAT" : ""}. ${kept === null ? "Add a file with what each product costs you to see profit." : "This is where it went."} ${D.fake ? `${esc(D.name)} is an invented ${esc(D.kind)}.` : `These are ${esc(D.name)}'s own files.`}</p>
        ${full ? "" : `<div class="stop"><b>What is left for the owner cannot be shown yet</b><p>Some records are missing, and AURELIA does not guess:</p>${list(D.missing.map(([why, days]) => `${why} (${days} ${days === 1 ? "day" : "days"})`))}${D.fake ? "" : `<p><button class="main" data-more-files>Add what is missing</button></p>`}</div>`}
        ${gaps()}
        <dl class="split">${parts().map(([n, v, c]) => `<div class="${c}" style="--share:${(v / whole * 100).toFixed(1)}%"><dt>${n}</dt><dd>${aed(v)}</dd><i></i></div>`).join("")}</dl>
        ${D.findings.length ? `<button class="main" data-finding="${esc(D.findings[0].key)}">Show me what to look at first</button>` : `<p>No problem of ${aed(D.rules.smallest)} a month or more was found.</p>`}${told()}${other()}`;
    }

    function findings(view) {
      const [title, lead] = HEAD[view](group(view).length);
      return `<h1>${title}</h1><p class="lead">${lead}</p>${gaps()}<div class="rows">${group(view).map(row).join("")}</div>
        ${group(view).length > 1 ? `<p class="small">Two findings can be about the same money, so do not add them up.</p>` : ""}
        ${view === "opportunities" ? lab() : ""}`;
    }

    function detail(f) {
      const top = Math.max(1e-9, ...f.chart.bars.map(b => b[1]));
      const unit = f.chart.axis.includes("%") ? v => v.toFixed(1) + "%" : v => v.toLocaleString("en-US", { maximumFractionDigits: v < 100 ? 2 : 0, minimumFractionDigits: v < 100 ? 2 : 0 });
      const d = decided[f.key];
      const about = {
        evidence: () => `<p>${esc(f.saw)}</p>
          <h2>The evidence</h2><p class="small">${esc(f.chart.axis)}. The strong bars are the ones this is about.</p>
          <div class="bars">${f.chart.bars.map(([l, v, on], i) => `<div class="${on ? "on" : ""}" style="--share:${(Math.max(0, v) / top * 100).toFixed(1)}%;--i:${i}"><span>${esc(l)}</span><i></i><b>${unit(v)}</b></div>`).join("")}</div>
          <details><summary>The same figures as a table</summary><div class="scroll"><table><thead><tr>${f.table.cols.map(c => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${f.table.rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
            <p class="small">From ${f.sources.map(s => `${esc(s[0])} (${s[1].toLocaleString("en-US")} ${s[1] === 1 ? "row" : "rows"})`).join(" and ")}. Dates: ${esc(f.period)}.</p></details>`,
        money: () => `<h2>How the money is worked out</h2><p>${esc(f.formula)}</p>`,
        sure: () => `<h2>How sure we are: ${esc(f.sure)}</h2><p>${esc(f.why)}</p>`,
        reasons: () => `<h2>Possible reasons, not proven</h2>${list(f.reasons)}<h2>Other explanations</h2>${list(f.others)}`,
        action: () => `<h2>Check this first</h2>${list(f.check)}
          <div class="act"><h2>Suggested action</h2><p>${esc(f.action)}</p>
            <div class="choose"><button class="main" data-decide="Approved" aria-pressed="${d?.what === "Approved"}">Approve</button><button data-decide="Rejected" aria-pressed="${d?.what === "Rejected"}">Reject</button></div>
            <p class="small" role="status">${d ? `${d.what}. You can still change your mind.` : "This only saves your decision. It changes nothing in the business."}</p>${d && after(f) ? `<button data-finding="${esc(after(f).key)}">Next: ${esc(after(f).title)}</button>` : ""}</div>`,
      };
      // The title and the amount stay in sight. The tabs at the top change what is below them.
      return `${strip(PARTS, "part", state.part)}<button class="back" data-back>${!state.from ? "Back to the list" : state.from.view === "ask" ? "Back to the question" : "Back to my decisions"}</button>
        <h1>${esc(f.title)}</h1>
        <p class="big">${money(f)}<small> a month, ${esc(f.kind)}${f.estimate ? ", an estimate" : ""}. ${f.sure[0].toUpperCase() + f.sure.slice(1)} certainty.</small></p>
        ${about[state.part]()}${state.part === "action" ? "" : `<p><button class="main" data-part="action">What to do about it</button></p>`}`;
    }
    // The next finding without a decision, so the owner can go through them one by one.
    const after = f => { const i = D.findings.indexOf(f); return [...D.findings.slice(i + 1), ...D.findings.slice(0, i)].find(x => !decided[x.key]); };

    // The price tester: plain arithmetic on the sales of the latest whole months, turned into an average month of 30.4 days.
    function sums() {
      const { name, up, lost } = state.lab, p = D.products.find(x => x.name === name);
      const units = p.runits / D.recent.days * 30.4, price = p.rnet / p.runits, cost = p.rcost / p.runits;
      const change = units * (1 - lost / 100) * (price + up - cost) - units * (price - cost);
      return { units, price, cost, change, safe: up > 0 ? up / (price + up - cost) * 100 : 0 };
    }
    function lab() {
      if (!state.lab.name) return "";
      return `<section class="lab"><h2>Try a new price</h2>
        <label for="lab-name">Product</label><select id="lab-name">${testable().map(p => `<option${p.name === state.lab.name ? " selected" : ""}>${esc(p.name)}</option>`).join("")}</select>
        <label for="lab-up">Raise the price by <output id="out-up"></output></label><input id="lab-up" type="range" min="0" max="${state.lab.max}" step="${state.lab.max / 12}" value="${state.lab.up}">
        <label for="lab-lost">Buyers who stop buying it <output id="out-lost"></output></label><input id="lab-lost" type="range" min="0" max="60" step="1" value="${state.lab.lost}">
        <p class="big" id="out-money" aria-live="polite"></p><p id="out-safe"></p>
        <p class="small">This is arithmetic, not a forecast. AURELIA cannot know how many buyers would leave. ${D.vat ? "Prices are without VAT. " : ""}Sales are the monthly average of ${esc(D.recent.label)}.</p></section>`;
    }
    function fillLab() {
      const $ = id => panel.querySelector("#" + id);
      if (!$("lab-up")) return;
      const s = sums(), l = state.lab;
      $("out-up").textContent = aed(l.up, 2);
      $("out-lost").textContent = l.lost + "%";
      $("out-money").textContent = Math.abs(s.change) < 0.5 ? "No change a month" : `${aed(Math.abs(s.change))} ${s.change > 0 ? "more" : "less"} a month`;
      $("out-money").classList.toggle("down", s.change <= -0.5);
      $("out-safe").textContent = `Today: sold for ${aed(s.price, 2)}, costs ${aed(s.cost, 2)}, about ${Math.round(s.units).toLocaleString("en-US")} a month. `
        + (l.up > 0 ? `At the new price you could lose up to ${s.safe.toFixed(1)}% of those sales before you earn less than today.` : "Move the first slider to test a higher price.");
    }

    const sorted = () => [...D.products].sort((a, b) => SORTS[state.sort][1](b) - SORTS[state.sort][1](a));
    function products() {
      if (!priced()) state.sort = "units";
      const top = Math.max(1e-9, ...D.products.map(SORTS[state.sort][1])), all = sorted();
      const show = p => state.sort === "units" ? p.units.toLocaleString("en-US") + " sold" : p.gross === null ? "cost not known" : state.sort === "gross" ? aed(p.gross) : p.margin.toFixed(1) + "%";
      const best = D.products[0], most = [...D.products].sort((a, b) => b.units - a.units)[0], at = D.products.indexOf(most);
      return `<h1>${!priced() ? `${esc(most.name)} sells the most.` : best === most ? `${esc(best.name)} earns the most and sells the most.` : `${esc(best.name)} earns the most. ${esc(most.name)} sells the most.`}</h1>
        <p class="lead">${!priced() ? "What each product earns is not known, because there are no costs. " : best === most || most.margin === null ? "" : `${esc(most.name)} keeps only ${most.margin.toFixed(1)}% of each sale, so it comes ${PLACE[at] || at + 1 + "th"} in profit. `}Pick a product to see it in the picture.</p>${gaps()}
        <div class="sorts" role="group" aria-label="Sort products">${Object.entries(SORTS).filter(([k]) => priced() || k === "units").map(([k, [n]]) => `<button data-sort="${k}" aria-pressed="${k === state.sort}">${n}</button>`).join("")}</div>
        <div class="rows">${all.slice(0, 60).map((p, i) => `<button class="row product" data-product="${esc(p.name)}" aria-pressed="${p.name === state.product}" style="--share:${(Math.max(0, SORTS[state.sort][1](p)) / top * 100).toFixed(1)}%">
          <span class="row-title">${i + 1}. ${esc(p.name)}</span><span class="row-money">${show(p)}</span><span class="meter"><i></i></span>
          <span class="row-foot">${p.name === state.product ? `Sales ${aed(p.net)}. ${p.gross === null ? "Its cost is missing from the files, so its profit is not known." : `Gross profit ${aed(p.gross)}. Keeps ${p.margin.toFixed(1)}% of each sale.`} ${p.units.toLocaleString("en-US")} sold after refunds.` : ""}</span></button>`).join("")}</div>
        ${all.length > 60 ? `<p class="small">The first 60 of ${all.length.toLocaleString("en-US")} products. All of them are in the totals.</p>` : ""}
        <p class="small">Gross profit is before rent, wages and other bills.</p>`;
    }

    function decisions() {
      const mine = D.findings.filter(f => decided[f.key]);
      const next = D.findings.find(f => !decided[f.key]);
      return `<h1>${mine.length ? `You have decided ${mine.length} of ${D.findings.length}` : "No decisions yet"}</h1>
        <p class="lead">${next ? "Open a finding, read the evidence, then approve or reject it." : mine.length ? "Every finding has your decision." : "There are no findings to decide on."}</p>
        <div class="progress">${D.findings.map(f => `<i class="${decided[f.key]?.what || ""}" title="${esc(f.title)}"></i>`).join("")}</div>
        <div class="rows">${mine.map(row).join("")}</div>
        ${next ? `<button class="main" data-finding="${esc(next.key)}">${mine.length ? "Review the next one" : "Start with the biggest"}</button>` : ""}
        ${mine.length ? `<button data-clear>Clear my decisions</button>` : ""}
        <p class="small">Saved in this browser only. AURELIA changes nothing in the business.</p>`;
    }

    // Ask AURELIA: ready-made questions. AURELIA's own code worked out every answer, so no AI is needed.
    const STATUS = { answered: "Answered", refused: "Not answered, and here is why", blocked: "Stopped by the check" };
    function ask() {
      const all = D.ask, a = all[state.asked], show = a ? a.show : {};
      const others = `<div class="asks">${all.map((q, i) => i === state.asked ? "" : `<button data-ask="${i}">${esc(q.q)}</button>`).join("")}</div>`;
      const off = `<p class="small">The AI is switched off, so you cannot type your own question yet. ${D.fake ? "We wrote these sentences, not an AI. The figures, refusals and checks are real." : "AURELIA's own code answers these. Nothing is sent anywhere."}</p>`;
      if (!a) return `<h1>Ask AURELIA</h1><p class="lead">Pick a question. The answer comes from ${D.fake ? `the files of ${esc(D.name)}` : "your files"}, with the figures behind it.</p>${others}${off}`;
      return `<h1 class="asked">${esc(a.q)}</h1>
        <div class="answer ${a.status}"><b>${STATUS[a.status]}</b><p>${esc(a.text)}</p>${a.points.length ? list(a.points) : ""}</div>
        ${a.about ? `<p class="small">${esc(a.about)}</p>` : ""}
        ${show.finding ? `<div class="rows">${row(byKey[show.finding])}</div>` : show.product ? `<button class="main" data-see="${esc(show.product)}">See it next to the others</button>` : ""}
        ${a.figures.length ? `<details${a.status === "blocked" ? " open" : ""}><summary>The figures behind it</summary><div class="scroll"><table><tbody>${a.figures.map(([who, what, when, v]) => `<tr><td>${esc(who || what)}<br><span class="small">${esc(who ? `${what}, ${when}` : when)}</span></td><td>${esc(v)}</td></tr>`).join("")}</tbody></table></div>${a.more ? `<p class="small">And ${a.more.toLocaleString("en-US")} more, on Best products.</p>` : ""}</details>` : ""}
        ${a.sources.length || a.notes.length ? `<details><summary>Where it comes from</summary>${a.sources.map(([when, used]) => `<p>${esc(when)}. From ${used.map(([n, rows]) => `the ${esc(n)} (${rows.toLocaleString("en-US")} ${rows === 1 ? "row" : "rows"})`).join(", ")}.</p>`).join("")}${a.notes.length ? list(a.notes) : ""}</details>` : ""}
        <h2>Ask something else</h2>${others}${off}`;
    }

    // still: only the words change, so the picture stays as close as the owner zoomed in.
    function draw(keep, still) {
      const held = document.activeElement, holder = panel.contains(held) ? panel : nav.contains(held) ? nav : null, mark = holder && [...held.attributes].find(a => a.name.startsWith("data-"));
      const f = byKey[state.finding];
      const was = panel.scrollTop;
      panel.innerHTML = '<div class="sheet">' + (hasTops() ? strip(TOPS, "top", state.top) : "") + (f ? detail(f) : hasTops() && state.top === "checked" ? checked() : hasTops() && state.top === "files" ? files() : state.view === "home" ? home() : state.view === "products" ? products() : state.view === "decisions" ? decisions() : state.view === "ask" ? ask() : findings(state.view)) + "</div>";
      // On a phone the text slides up over the picture. A new tab inside the panel must not make it fall down again.
      if (!keep) panel.scrollTop = still && phone() ? Math.min(was, parseFloat(getComputedStyle(panel).paddingTop)) : 0;
      fillLab();
      nav.innerHTML = VIEWS.map(([id, n]) => `<button data-view="${id}"${id === state.view ? ' aria-current="page"' : ""}>${n}${id === "decisions" ? ` <small>${done()}/${D.findings.length}</small>` : HEAD[id] ? ` <small>${group(id).length}</small>` : ""}</button>`).join("");
      const at = nav.querySelector("[aria-current]");
      nav.scrollLeft = at.offsetLeft - (nav.clientWidth - at.offsetWidth) / 2;
      // Drawing again removes the button that was pressed. Its place is kept for people who use the keyboard.
      if (holder) ((mark && [...holder.querySelectorAll(`[${mark.name}]`)].find(e => e.getAttribute(mark.name) === mark.value)) || panel).focus({ preventScroll: true });
      if (!still) tell();
    }
    // The picture has room for 16 products. With more, it shows the first 11, and adds up the rest as one.
    function shown(lit) {
      const all = sorted(), must = p => lit.includes(p.name);
      if (all.length <= 16) return all;
      const pick = new Set([...all.filter(must), ...all].slice(0, 11)), first = all.filter(p => pick.has(p)), rest = all.filter(p => !pick.has(p));
      const sum = k => rest.reduce((a, p) => a + (p[k] || 0), 0), net = sum("net"), gross = sum("gross");
      return [...first, { rest: true, name: `${rest.length} others`, net, gross, units: sum("units"), margin: net > 0 ? Math.max(0, gross / net * 100) : 0 }];
    }
    // Tells the picture what to show: which layout, and which products to light up.
    function tell() {
      if (state.view === "ask") return tellAsk();
      const f = byKey[state.finding], view = state.view === "opportunities" && !f, about = productOf(f);
      const one = state.product || about || (view && state.tested ? state.lab.name : null);
      const light = one ? [one] : view ? chances() : [];
      onChange({ ...state, found: state.view === "decisions" ? D.findings : group(state.view), decided: Object.fromEntries(D.findings.map(x => [x.key, decided[x.key]?.what || ""])), layout: about ? "products" : f ? "finding" : view ? "products" : state.view, lit: light, order: shown(light) });
    }
    // For a question, the picture shows what the answer is about: its days, its product or its finding.
    function tellAsk() {
      const a = D.ask[state.asked], show = a ? a.show : {}, f = byKey[show.finding], base = { ...state, decided: {}, lit: [], order: [], found: [], questions: D.ask };
      if (f) { const g = groupOf(f), about = productOf(f), lit = about ? [about] : []; return onChange({ ...base, view: g, finding: f.key, found: group(g), layout: about ? "products" : "finding", lit, order: shown(lit) }); }
      if (show.product) { const kept = state.sort; state.sort = priced() ? "gross" : "units"; const lit = [show.product], order = shown(lit); base.sort = state.sort; state.sort = kept; return onChange({ ...base, view: "products", layout: "products", lit, order }); }
      onChange({ ...base, layout: show.from ? "months" : "ask", about: show });
    }
    const go = change => { Object.assign(state, { finding: null, product: null, asked: null, top: "results", part: "evidence", tested: false, from: null }, change); draw(); };
    // For the picture: opens a finding, or chooses one product. The list of best products stays where it was scrolled to.
    const open = id => go({ finding: id, view: groupOf(byKey[id]), from: byKey[state.finding] ? state.from : ["decisions", "ask"].includes(state.view) ? { view: state.view, asked: state.asked } : null });
    function pick(name) { if (state.view === "ask") return go({ view: "products", product: name }); state.product = state.product === name ? null : name; draw(true); [...panel.querySelectorAll("[data-product]")].find(b => b.dataset.product === state.product)?.scrollIntoView({ block: "nearest" }); }
    function question(i) { go({ view: "ask", asked: +i }); panel.focus({ preventScroll: true }); }
    // Changes to another business and starts again at Money.
    function change(id) { use(id); ready(); go({ view: "home" }); }

    nav.addEventListener("click", e => { const b = e.target.closest("[data-view]"); if (b) go({ view: b.dataset.view }); });
    panel.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      const s = b.dataset;
      if (s.finding) open(s.finding);
      else if (s.ask) question(s.ask);
      else if (s.see) go({ view: "products", product: s.see });
      else if (s.top || s.part) { if (s.top) state.top = s.top; else state.part = s.part; draw(false, true); panel.querySelector(".tops [aria-pressed=true]").focus({ preventScroll: true }); }
      else if ("back" in s) go(state.from || {});
      else if (s.sort) { state.sort = s.sort; draw(true); }
      else if (s.product) pick(s.product);
      else if ("clear" in s) { decided = {}; save(); draw(); }
      else if (s.decide) { decided[state.finding] = { what: s.decide }; save(); draw(true, true); panel.querySelector(`[data-decide="${s.decide}"]`).focus(); }
    });
    panel.addEventListener("input", e => {
      const l = state.lab, v = e.target.value;
      if (e.target.id === "lab-name") { setLab(v); state.tested = true; draw(true); panel.querySelector("#lab-name").focus(); return; } else if (e.target.id === "lab-up") l.up = +v; else if (e.target.id === "lab-lost") l.lost = +v; else return;
      fillLab();
    });
    draw();
    return { go, open, pick, question, state, change, redraw: () => draw(true) };
  }
  return { get D() { return D; }, get byKey() { return byKey; }, get ids() { return Object.keys(ALL); }, of: id => ALL[id], add: (id, data) => { ALL[id] = data; }, use, parts, complete, priced, period, month, recent, marked, isDay, short, kind, groupOf, productOf, aed, esc, start, weekday, phone };
})();
