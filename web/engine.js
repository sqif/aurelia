// The 3D engine: one blade for each day of sales. Used by the blue look and the mixed look.
{
const { aed, esc } = Aurelia;
const $ = s => document.querySelector(s), stage = $("#stage"), marks = $("#marks"), tip = $("#tip");
const calm = matchMedia("(prefers-reduced-motion:reduce)").matches, touch = matchMedia("(hover:none)").matches, TAU = Math.PI * 2;
// The colours of this look. Each page sets its own in window.LOOK, and leaves out what stays the same.
const LOOK = { gray: [.16, .18, .21], lit3: [1.5, 1.55, 1.65], dim: [.055, .075, .16], light: [.3, .33, .38], busy: q => [.05 + q * .3, .055 + q * .32, .065 + q * .36],
  sky: 0xdfe8ff, ground: 0x0a1a66, side: 0x7ea2ff, metal: 0x24272b, hub: 0x08090a, coreOff: [.08, .12, .2], coreOn: [.3, .52, 1], coins: null, ...window.LOOK };
const MOST = 1500; // the most days shown as blades: about four years
let usual = []; // the average sales of each weekday
let D, days, n, topDay, first, span, wide, cut = 0;
const HUB = 1.55, LONG = 3.6;
const nice = d => new Date(d + "T12:00:00").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });

var mode = "off"; // off, spin or on
let gl = null, scene, cam, mesh, rig, ring, core, badge, W = 1, H = 1;
const blades = [];
// Loads the chosen business: one blade for each day of sales.
function load() {
  D = Aurelia.D; days = D.days.slice(-MOST); n = days.length; first = Date.parse(days[0][0]); span = (Date.parse(D.to) - first) / 864e5 + 1;
  // A few extreme days would make all the others look tiny, so those are cut short, and the caption says so.
  const s = days.map(d => d[1]).sort((a, b) => a - b), high = s[Math.floor(n * .97)] * 1.15;
  topDay = Math.max(.01, high > 0 && s[n - 1] > high * 1.5 ? high : s[n - 1]); cut = s.filter(v => v > topDay).length;
  wide = Math.min(.036, TAU * HUB / span * 1.25);
  blades.length = Math.min(blades.length, n);
  while (blades.length < n) blades.push({ a: 0, ta: 0, l: .02, tl: .02, y: 0, ty: 0, w: .03, tw: .03, c: [.2, .21, .23], tc: [.2, .21, .23], tip: "" });
  days.forEach(([d, net, gross], i) => Object.assign(blades[i], { d, net, gross }));
  usual = [0, 1, 2, 3, 4, 5, 6].map(w => { const same = days.filter(x => Aurelia.weekday(x[0]) === w); return same.length > 3 ? same.reduce((a, x) => a + x[1], 0) / same.length : 0; });
  if (mesh) mesh.count = n;
  if (mode === "off") { blades.forEach(b => { b.a = b.ta = angle(b.d); b.tl = .55; b.ty = 0; b.tw = .03; b.tc = GRAY; }); share("home"); }
}
// The mixed look has 100 coins around the engine: where every 100 of sales goes. While the engine is off they lie in a swirl.
const coins = []; let purse = null;
function share(view) {
  if (!LOOK.coins) return;
  const parts = Aurelia.parts(), sum = parts.reduce((a, p) => a + p[1], 0) || 1, raw = parts.map(p => p[1] / sum * 100), n = raw.map(Math.floor);
  raw.map((v, i) => [v - n[i], i]).sort((a, b) => b[0] - a[0]).slice(0, 100 - n.reduce((a, b) => a + b, 0)).forEach(([, i]) => n[i]++);
  let k = 0; parts.forEach(([name, , kind], j) => { for (let i = 0; i < n[j]; i++, k++) Object.assign(coins[k], { kind, tip: `${name}: ${n[j]} of every 100 coins` }); });
  coins.forEach((c, i) => {
    c.tr = mode === "off" ? Math.sqrt(5.6 + i * .085) : HUB + LONG + .36; c.ta = mode === "off" ? i * 2.39996 : (i + .5) / 100 * TAU;
    c.tc = mode === "off" ? LOOK.swirl[i % 4] : view === "home" ? LOOK.coins[c.kind] : LOOK.coins.quiet;
    if (mode === "off" && i % 9 === 0) c.tc = LOOK.swirl[4];
    c.ts = mode === "off" || view === "home" ? 1 : .45; // small when the ring has nothing to say
    c.a = ((c.a - c.ta) % TAU + TAU) % TAU + c.ta; if (c.a - c.ta > Math.PI) c.a -= TAU; // the short way round
  });
}
const { gray: GRAY, lit3: WHITE, dim: DIM, light: LIGHT, busy: steel } = LOOK; // busier days are lighter

function build() {
  if (!window.THREE) return;
  try { gl = new THREE.WebGLRenderer({ antialias: true, alpha: true }); } catch { return; }
  gl.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); stage.prepend(gl.domElement);
  scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(36, 1, .1, 100); rig = new THREE.Group(); scene.add(rig);
  scene.add(new THREE.HemisphereLight(LOOK.sky, LOOK.ground, .75));
  const key = new THREE.DirectionalLight(0xffffff, 1.5); key.position.set(-5, 9, 4); scene.add(key);
  const side = new THREE.DirectionalLight(LOOK.side, 1.1); side.position.set(8, 3, -6); scene.add(side);
  const g = new THREE.BoxGeometry(1, .34, 1); g.translate(.5, 0, 0);
  { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const out = p.getX(i) > .5; p.setY(i, p.getY(i) * (out ? .55 : 1)); p.setZ(i, p.getZ(i) * (out ? 1.7 : .8)); } g.computeVertexNormals(); }
  mesh = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ metalness: .1, roughness: .7 }), MOST);
  mesh.frustumCulled = false; for (let i = 0; i < MOST; i++) mesh.setColorAt(i, new THREE.Color(.2, .2, .2)); rig.add(mesh);
  const metal = new THREE.MeshStandardMaterial({ color: LOOK.metal, metalness: .7, roughness: .3 }), black = new THREE.MeshStandardMaterial({ color: LOOK.hub, metalness: .5, roughness: .25 });
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(1.42, 1.58, .62, 96), black); rig.add(hub);
  [[1.5, .07, .3], [1.12, .035, .33], [.8, .035, .33]].forEach(([r, t, y]) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r, t, 16, 120), metal); m.rotation.x = Math.PI / 2; m.position.y = y; rig.add(m); });
  core = new THREE.Mesh(new THREE.CylinderGeometry(.62, .62, .1, 72), new THREE.MeshBasicMaterial({ color: 0x101820 })); core.position.y = .32; rig.add(core);
  badge = engraved(); scene.add(badge); // not part of what turns, so it can always be read
  ring = new THREE.Mesh(new THREE.TorusGeometry(HUB + LONG + .32, .045, 12, 220), metal); ring.rotation.x = Math.PI / 2; rig.add(ring);
  if (LOOK.coins) {
    ring.visible = false; purse = new THREE.InstancedMesh(new THREE.CylinderGeometry(.155, .155, .07, 28), new THREE.MeshStandardMaterial({ metalness: .25, roughness: .45 }), 100);
    purse.frustumCulled = false; for (let i = 0; i < 100; i++) { coins.push({ s: 1, ts: 1, r: 3, a: i * 2.4, tr: 3, ta: i * 2.4, c: [.5, .3, .15], tc: [.5, .3, .15], tip: "" }); purse.setColorAt(i, new THREE.Color(.5, .3, .15)); } rig.add(purse);
  }
}
// The name on the middle, inside a ring of small marks. It is clear only when the picture is close.
function engraved() {
  const c = document.createElement("canvas"), g = c.getContext("2d"), N = c.width = c.height = 1024, own = getComputedStyle($(".brand")), font = px => `600 ${px}px ${own.fontFamily}`;
  const map = new THREE.CanvasTexture(c); map.anisotropy = gl.capabilities.getMaxAnisotropy();
  const write = () => {
    g.clearRect(0, 0, N, N); g.fillStyle = g.strokeStyle = "#" + new THREE.Color(LOOK.hub).getHexString(); g.textAlign = "center"; g.textBaseline = "middle";
    g.font = font(100); g.font = font(100 * N * .74 / g.measureText("AURELIA").width); g.fillText("AURELIA", N / 2, N / 2);
    g.lineWidth = 5; g.lineCap = "round"; for (let i = 0; i < 72; i++) { const a = i / 72 * TAU, x = Math.cos(a) * N / 2, y = Math.sin(a) * N / 2, from = i % 6 ? .9 : .86; g.beginPath(); g.moveTo(N / 2 + x * from, N / 2 + y * from); g.lineTo(N / 2 + x * .94, N / 2 + y * .94); g.stroke(); }
    map.needsUpdate = true;
  };
  write(); document.fonts?.load(font(100), "AURELIA").then(write, () => {});
  const m = new THREE.Mesh(new THREE.CircleGeometry(.61, 72), new THREE.MeshBasicMaterial({ map, transparent: true, opacity: 0, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.position.y = .376; m.visible = false; return m;
}
let hot = null, over = false; // the part under the mouse, and whether the mouse is on the picture
const eye = { z: 1, x: .5, y: .5 }, seen = { z: 1, x: .5, y: .5 }; // how close, and the middle of the view: wanted, and now
let yaw = 0, tilt = .95, drag = null, speed = .02, fast = 0, labels = [], lit = 0, zoom = 1;
const angle = d => (Date.parse(d) - first) / 864e5 / span * TAU;
build(); load();

// What the pop-up says about a day.
function aboutDay(b) {
  const w = Aurelia.weekday(b.d), by = usual[w] > 0 ? Math.round((b.net / usual[w] - 1) * 100) : null, name = nice(b.d).split(/[ ,]/)[0];
  return `${nice(b.d)}\n${aed(b.net)} of sales${by === null ? "" : `\n${by ? `${Math.abs(by)}% ${by < 0 ? "below" : "above"}` : "The same as"} the average ${name}`}`;
}
// Every blade is one day. Its length is that day's sales.
function byDay(test, lead) { // lead: which months keep a bright name
  blades.forEach(b => {
    const on = test && test(b.d);
    b.ta = angle(b.d); b.tl = Math.min(1, b.net / topDay) * LONG; b.tw = wide; b.ty = on ? .5 : 0; b.tc = !test ? steel(Math.min(1, b.net / topDay)) : on ? WHITE : DIM;
    b.tip = aboutDay(b); b.group = b.go = null;
  });
  const months = D.months.filter(m => m.ym >= days[0][0].slice(0, 7)), every = Math.ceil(months.length / 12);
  labels = months.map((m, i) => ({ a: angle(m.ym + "-15"), text: months.length > 12 && (!i || m.m === "Jan") ? `${m.m} ${m.ym.slice(0, 4)}` : m.m, dim: lead && !lead(m.ym), low: i % every > 0 }));
}
// The same blades shared between products: more blades mean more gross profit, longer blades mean more is kept of each sale.
function byProduct(all, chosen, found) {
  fans(all.filter(p => p.gross > 0).map((p, j) => {
    const on = chosen.includes(p.name);
    const about = found.find(f => Aurelia.productOf(f) === p.name);
    return { go: about && { finding: about.key }, size: p.gross, long: p.margin / 100 * 1.15, text: p.name, on, dim: chosen.length && !on, color: on ? WHITE : chosen.length ? DIM : j % 2 ? GRAY : LIGHT, tip: `${p.name}: gross profit ${aed(p.gross)}, keeps ${p.margin.toFixed(1)}% of each sale` };
  }), .07);
}
// Shares the blades between groups, with a gap between them. A group has a size (its share of the circle) and a length from 0 to 1.
function fans(groups, gap) {
  const sum = groups.reduce((a, g) => a + g.size, 0), raw = groups.map(g => g.size / sum * n), c = raw.map(Math.floor);
  raw.map((r, i) => [r - c[i], i]).sort((a, b) => b[0] - a[0]).slice(0, n - c.reduce((a, b) => a + b, 0)).forEach(([, i]) => c[i]++);
  let k = 0, a = 0; labels = []; const room = TAU - gap * groups.length;
  groups.forEach((g, j) => {
    const part = c[j] / n * room;
    labels.push({ a: a + part / 2, text: g.text, dim: g.dim, low: !g.on && c[j] / n < .055 });
    for (let i = 0; i < c[j]; i++, k++) Object.assign(blades[k], { ta: a + (i + .5) / c[j] * part, tl: Math.max(.05, g.round ? g.long * (.45 + .55 * Math.sin((i + .5) / c[j] * Math.PI)) : g.long) * LONG, tw: wide, ty: g.on ? .5 : 0, tc: g.color, tip: g.tip, group: j + 1, go: g.go || null });
    a += part + gap;
  });
}
// Problems: seven petals. The same days as before, put together by day of the week.
function byWeekday(test, found) {
  const NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], petals = NAMES.map(() => []);
  blades.forEach(b => petals[(Aurelia.weekday(b.d) + 6) % 7].push(b));
  const open = petals.filter(p => p.length).length, gap = open > 1 ? .16 : 0; let a = 0; labels = [];
  petals.forEach((p, w) => {
    if (!p.length) return;
    const part = p.length / n * (TAU - gap * open), lit = p.some(b => test(b.d)), about = found.find(f => Aurelia.marked(f).includes((w + 1) % 7)), go = about ? { finding: about.key } : null;
    labels.push({ a: a + part / 2, text: NAMES[w], dim: !lit, on: lit });
    p.forEach((b, i) => { const on = test(b.d); Object.assign(b, { ta: a + (i + .5) / p.length * part, tl: Math.min(1, b.net / topDay) * LONG, tw: wide, ty: on ? .5 : 0, tc: on ? WHITE : lit ? LIGHT : DIM, tip: aboutDay(b), group: go ? w + 1 : null, go }); });
    a += part + gap;
  });
}
// Inefficiencies: one wide fan for each leak. Longer means more money.
function byLeak(found, f) {
  const most = Math.max(...found.map(x => x.aed), .01), lead = f || found.reduce((a, x) => x.aed > a.aed ? x : a);
  fans(found.map(x => ({ go: { finding: x.key }, size: 1, long: .3 + .7 * x.aed / most, text: Aurelia.short(x), on: x === lead, dim: f && x !== f, color: x === lead ? WHITE : f ? DIM : LIGHT, tip: `${x.title}: ${aed(x.aed)} a month` })), found.length > 1 ? .5 / Math.max(1, found.length / 4) : 0);
}
// Best products: a shell, from the first in the list to the last. The three at the front are lit.
function byRank(all, chosen, sort) {
  const worth = p => Math.max(0, p[sort] ?? 0), order = all.filter(p => worth(p) > 0), top = Math.max(...order.map(worth)), front = Math.min(3, Math.floor(order.length / 2));
  const say = p => sort === "gross" ? `gross profit ${aed(p.gross)}` : sort === "units" ? `${p.units.toLocaleString("en-US")} sold` : `keeps ${p.margin.toFixed(1)}% of each sale`;
  fans(order.map((p, j) => { const on = chosen.length ? chosen.includes(p.name) : j < front && !p.rest; return { go: p.rest ? null : { product: p.name }, size: 1, long: .12 + .88 * worth(p) / top, text: p.name, on, dim: !on, color: on ? WHITE : chosen.length ? DIM : LIGHT, tip: `${p.name}: ${say(p)}` }; }), .02);
}
// My decisions: a dial with one equal part for each finding. It fills up as the owner decides.
function byDecision(found, decided) {
  fans(found.map(f => { const d = decided[f.key]; return { go: { finding: f.key }, size: 1, long: d ? .78 : .5, text: Aurelia.short(f), on: d === "Approved", dim: !d, color: d === "Approved" ? WHITE : d ? LIGHT : DIM, tip: `${f.title}: ${d ? d.toLowerCase() : "not decided yet"}` }; }), .1);
}
// Ask: a flower with one rounded petal for each question.
function byQuestion(all, asked) {
  fans(all.map((q, i) => ({ go: { question: i }, size: 1, round: true, long: i === asked ? 1 : .8, text: q.short, on: i === asked, dim: asked !== null && i !== asked, color: i === asked ? WHITE : asked !== null ? DIM : LIGHT, tip: q.q })), .1);
}
function show(v, text, money = true) {
  const from = lit, t0 = performance.now(); lit = v; $("#numtext").textContent = text;
  const step = t => { if (lit !== v) return; const q = calm ? 1 : Math.min(1, (t - t0) / 900), e = 1 - (1 - q) ** 3, x = from + (v - from) * e; $("#num").textContent = money ? aed(x) : Math.round(x); if (q < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
function arrange(st) {
  mode = "on"; hot = null; tip.style.opacity = 0; look(1); const f = Aurelia.byKey[st.finding], key = $("#key"); share(st.view === "home" && !f ? "home" : "");
  const petal = x => Aurelia.marked(x).length > 0, leaks = st.view === "inefficiencies" && st.found.length;
  if (st.layout === "months") {
    const { from, to, value, label } = st.about, inside = d => d.slice(0, 7) >= from && d.slice(0, 7) <= to; byDay(inside, inside);
    key.textContent = `Each blade is one day of sales. The raised ${LOOK.lit} blades are the days you asked about.`; show(value, `${label}, ${Aurelia.month(to + "-15", true)}`);
  } else if (st.layout === "ask") {
    byQuestion(st.questions, st.asked); key.textContent = "Each petal is one question. Click one to ask it."; show(st.questions.length, "questions ready to ask", false);
  } else if (st.view === "products" && st.order.some(p => p[st.sort] > 0)) {
    byRank(st.order, st.lit, st.sort); const p = st.lit.length === 1 && D.products.find(x => x.name === st.lit[0]);
    key.textContent = `From first to last. Longer means it ${{ gross: "earns more", units: "sells more", margin: "keeps more of each sale" }[st.sort]}.${p || st.order.length < 2 ? "" : ` ${LOOK.lit === "gold" ? "Gold" : "White"} is the top of the list.`}`;
    p && p.gross !== null ? show(p.gross, `gross profit from ${p.name}, ${Aurelia.period()}`) : D.total.gross_profit !== null ? show(D.total.gross_profit, `gross profit from all products, ${Aurelia.period()}`) : show(D.total.net_sales, `sales, ${Aurelia.period()}`);
  } else if (st.view === "decisions" && st.found.length) {
    const made = st.found.filter(x => st.decided[x.key]).length; byDecision(st.found, st.decided);
    key.textContent = `Each part is one finding. ${LOOK.lit === "gold" ? "Gold" : "White"} is approved, ${LOOK.lit === "gold" ? "cream" : "gray"} is rejected, and ${LOOK.lit === "gold" ? "blue" : "dark"} is not decided yet.`; show(made, `of ${st.found.length} findings decided`, false);
  } else if (leaks) {
    byLeak(st.found, f); const top = f || st.found.reduce((a, x) => x.aed > a.aed ? x : a);
    key.textContent = `Each fan is one place where money may be wasted. Longer means more money.${f ? "" : ` ${LOOK.lit === "gold" ? "Gold" : "White"} is the biggest.`}`; show(top.aed, `a month${top.estimate ? ", an estimate" : ""}${f || st.found.length < 2 ? "" : ", for the biggest one"}`);
  } else if (st.view === "problems" && (f ? petal(f) : st.found.length)) {
    const about = (f ? [f] : st.found.filter(petal)).map(Aurelia.isDay), test = d => about.some(t => t(d)); byWeekday(test, st.found);
    key.textContent = `Each petal is one day of the week, and each blade is one day of sales.${about.length ? ` The raised ${LOOK.lit} blades are the days ${f ? "this finding is" : "the findings are"} about.` : ""}`;
    f ? show(f.aed, `a month${f.estimate ? ", an estimate" : ""}`) : show(D.total.net_sales, `sales${D.vat ? " without VAT" : ""}, ${Aurelia.period()}`);
  } else if (st.layout === "products" && D.products.some(p => p.gross > 0)) {
    byProduct(st.order, st.lit, st.found); const none = D.products.filter(p => p.gross === null).map(p => p.name).slice(0, 5); key.textContent = `More blades mean more gross profit. Longer blades mean more is kept of each sale.${none.length ? ` ${none.join(", ")} left out: the cost is missing.` : ""}`;
    const p = st.lit.length === 1 && D.products.find(x => x.name === st.lit[0]);
    p && p.gross !== null ? show(p.gross, `gross profit from ${p.name}, ${Aurelia.period()}`) : show(D.total.gross_profit, `gross profit from all products, ${Aurelia.period()}`);
  } else if (f) {
    const test = Aurelia.isDay(f); byDay(test, Aurelia.recent);
    const count = days.filter(d => test(d[0])).length;
    key.textContent = `The ${count} raised ${LOOK.lit} blades are the days this finding is about.`; show(f.aed, `a month${f.estimate ? ", an estimate" : ""}`);
  } else {
    byDay(null); key.textContent = `Each blade is one day of sales. Longer means more. ${cut ? `The ${cut} busiest days are cut short to fit.` : n < Math.round(span) ? "Gaps are days with no sales." : ""} ${LOOK.coins && st.view === "home" && Aurelia.priced() ? `The ring is every 100 of ${Aurelia.complete() && D.operating.operating_profit <= 0 ? "costs" : "sales"}.${Aurelia.complete() && D.operating.operating_profit > 0 ? " Gold is what is kept." : ""}` : "Drag to turn it."}`;
    st.view !== "home" ? show(D.total.net_sales, `sales${D.vat ? " without VAT" : ""}, ${Aurelia.period()}`) : Aurelia.complete() ? show(D.operating.operating_profit, `left for the owner, ${Aurelia.period()}`) : !Aurelia.priced() ? show(D.total.net_sales, "sales. Profit needs the cost of each product") : show(D.total.gross_profit, "gross profit, before rent, wages and other bills");
  }
  near.firstChild.textContent = `Scroll to zoom. ${blades.some(b => b.go) ? "Click a part to open it." : "Point at a day to read it."}`;
  if (touch) key.textContent = key.textContent.replace(" Drag to turn it.", "").replace("Click one", "Tap one") + " Pinch to zoom.";
  marks.innerHTML = labels.map(l => `<span class="${l.dim ? "dim" : ""} ${l.low ? "low" : ""}">${esc(W < 600 ? l.text.split(":")[0] : l.text)}</span>`).join("");
}

function size() {
  const r = stage.getBoundingClientRect(); W = r.width; H = r.height; if (!gl) return;
  gl.setSize(W, H); cam.aspect = W / H; zoom = Math.max(1, 1.1 / cam.aspect) * (W < 600 || Aurelia.phone() ? 1.12 : 1); cam.updateProjectionMatrix();
  const z = $("#zoom"); if (z) { const p = Aurelia.phone(); z.style.right = innerWidth - r.right + (p ? 10 : 20) + "px"; z.style.bottom = innerHeight - r.bottom + (p ? 8 : r.right < innerWidth ? 98 : 44) + "px"; }
}
const sizer = new ResizeObserver(size); sizer.observe(stage); size();

const M = gl && new THREE.Matrix4(), P = gl && new THREE.Vector3(), Q = gl && new THREE.Quaternion(), S = gl && new THREE.Vector3(), E = gl && new THREE.Euler(0, 0, 0, "YXZ"), C = gl && new THREE.Color();
let last = performance.now();
function frame(t) {
  requestAnimationFrame(frame);
  const dt = Math.min(.1, (t - last) / 1000), k = calm ? 1 : 1 - Math.exp(-dt * 5); last = t;
  fast += ((mode === "spin" ? 9 : 0) - fast) * Math.min(1, dt * (mode === "spin" ? 1.6 : 2.6));
  if (mode !== "on" || !(drag || over || eye.z > 1)) yaw += calm ? 0 : (speed + fast) * dt;
  const far = (mode === "on" ? Aurelia.phone() ? 16 : 20.4 : 17.5) * zoom * (LOOK.coins && W < 600 && mode === "off" ? .7 : 1), want = mode === "off" ? 1.18 : tilt;
  cam.userData.t = cam.userData.t === undefined ? want : cam.userData.t + (want - cam.userData.t) * k; cam.userData.f = cam.userData.f === undefined ? far : cam.userData.f + (far - cam.userData.f) * k;
  cam.position.set(0, Math.sin(cam.userData.t) * cam.userData.f, Math.cos(cam.userData.t) * cam.userData.f); cam.lookAt(0, 0, mode === "on" ? (Aurelia.phone() ? -.2 : .95) : 0);
  rig.rotation.y = yaw;
  // Zooming shows a smaller part of the same picture.
  for (const a of ["z", "x", "y"]) seen[a] += (eye[a] - seen[a]) * (calm ? 1 : 1 - Math.exp(-dt * 11));
  if (seen.z > 1.002) cam.setViewOffset(W, H, (seen.x - .5 / seen.z) * W, (seen.y - .5 / seen.z) * H, W / seen.z, H / seen.z); else if (cam.view) cam.clearViewOffset();
  blades.forEach((b, i) => {
    let da = (b.ta - b.a); b.a += da * k; b.l += (b.tl - b.l) * k; b.y += (b.ty + (hot && (hot === b || (b.group && b.group === hot.group)) ? .28 : 0) - b.y) * k; b.w += (b.tw - b.w) * k;
    for (let j = 0; j < 3; j++) b.c[j] += (b.tc[j] - b.c[j]) * k;
    P.set(Math.cos(b.a) * HUB, b.y, Math.sin(b.a) * HUB); E.set(.62, -b.a, 0); Q.setFromEuler(E); S.set(Math.max(.01, b.l), 1, b.w);
    mesh.setMatrixAt(i, M.compose(P, Q, S)); mesh.setColorAt(i, C.setRGB(b.c[0], b.c[1], b.c[2]));
  });
  mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true;
  if (purse) {
    coins.forEach((c, i) => {
      c.r += (c.tr - c.r) * k * .7; c.a += (c.ta - c.a) * k * .7; c.s += (c.ts - c.s) * k; for (let j = 0; j < 3; j++) c.c[j] += (c.tc[j] - c.c[j]) * k;
      P.set(Math.cos(c.a) * c.r, .06, Math.sin(c.a) * c.r); E.set(0, 0, 0); Q.setFromEuler(E); S.set(c.s, 1, c.s);
      purse.setMatrixAt(i, M.compose(P, Q, S)); purse.setColorAt(i, C.setRGB(...c.c));
    });
    purse.instanceMatrix.needsUpdate = purse.instanceColor.needsUpdate = true;
  }
  core.material.color.setRGB(...(mode === "off" ? LOOK.coreOff : LOOK.coreOn));
  const clear = mode === "on" ? Math.max(0, Math.min(1, (seen.z - 1.5) / 3.7)) : 0; badge.material.opacity = clear * clear * (3 - 2 * clear); badge.visible = clear > 0;
  gl.render(scene, cam);
  const spans = marks.children, phone = Aurelia.phone(), put = [];
  labels.forEach((l, i) => {
    if (!spans[i]) return;
    const r = HUB + LONG + (labels.length > 11 ? .95 : .8) + (LOOK.coins ? .1 : 0) + (W > 600 && l.text.length > 14 ? .3 : 0); P.set(Math.cos(l.a) * r, .1, Math.sin(l.a) * r).applyMatrix4(rig.matrixWorld).project(cam);
    const x = (P.x + 1) / 2 * W, y = (1 - P.y) / 2 * H, near = seen.z > 1.02;
    spans[i].style.visibility = near && (x < 30 || x > W - 30 || y < 60 || y > H - 20) ? "hidden" : "";
    if (near) { spans[i].style.left = x + "px"; spans[i].style.top = y + "px"; return; }
    const side = W > 600 ? 62 : 44, sx = Math.max(side, Math.min(W - side, x)); let sy = phone ? Math.max(6, Math.min(H - 8, y)) : Math.min(H - 112, y);
    // On a small picture two names can meet. The second one makes room, a little at a time.
    if (phone && spans[i].offsetWidth) { for (const o of put) { const dx = Math.abs(o.x - sx), dy = sy - o.y; if (dx < 74 && Math.abs(dy) < 14) sy = o.y + (dy < 0 || !dy && sy < H / 2 ? -1 : 1) * (Math.abs(dy) + (14 - Math.abs(dy)) * Math.min(1, (74 - dx) / 14)); } put.push({ x: sx, y: sy }); }
    spans[i].style.left = sx + "px"; spans[i].style.top = sy + "px";
  });
}
if (gl) requestAnimationFrame(frame);
else { const p = document.createElement("p"); p.style.cssText = "position:absolute;top:45%;left:10%;right:10%;text-align:center"; p.textContent = "This browser cannot draw the 3D engine. Everything in the panel still works."; stage.append(p); }

// Point at a part to read it, click it to open it, drag to turn. Scroll or pinch to zoom in there; then dragging moves the picture.
const near = document.createElement("div"), fingers = new Map(); let pinch = null;
near.id = "zoom"; near.setAttribute("role", "group"); near.setAttribute("aria-label", "Zoom");
near.innerHTML = `<p>Scroll to zoom. Click a part to open it.</p><button data-by="0" hidden>Show all</button><button data-by=".62" aria-label="Zoom out" disabled>−</button><button data-by="1.6" aria-label="Zoom in">+</button>`;
document.body.append(near); size();
// Sets how close the picture is, keeping the point at (u, v) in place. Both run from 0 to 1.
function look(z, u = .5, v = .5) {
  z = Math.max(1, Math.min(6, z)); if (z < 1.04) z = 1;
  const px = eye.x + (u - .5) / eye.z, py = eye.y + (v - .5) / eye.z; eye.z = z; move(px - (u - .5) / z, py - (v - .5) / z);
  document.body.classList.toggle("near", z > 1); near.querySelector("[data-by='0']").hidden = z === 1; near.querySelector("[data-by='.62']").disabled = z === 1; near.querySelector("[data-by='1.6']").disabled = z === 6;
}
function move(x, y) { const half = .5 / eye.z, keep = v => Math.max(half, Math.min(1 - half, v)); eye.x = keep(x); eye.y = keep(y); }
// How far down the picture its middle is, so that the buttons zoom to it.
function heart() { if (!gl) return .5; const c = cam.clone(); c.clearViewOffset(); return (1 - new THREE.Vector3(0, .37, 0).project(c).y) / 2; }
near.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; const by = +b.dataset.by; look(by ? eye.z * by : 1, .5, heart()); if (b.hidden || b.disabled) near.querySelector("[data-by='1.6']").focus(); });
stage.addEventListener("wheel", e => {
  if (mode !== "on") return; e.preventDefault(); const r = stage.getBoundingClientRect();
  look(eye.z * Math.exp(-Math.max(-120, Math.min(120, e.deltaY * (e.deltaMode ? 30 : 1))) * (e.ctrlKey ? .01 : .0022)), (e.clientX - r.left) / W, (e.clientY - r.top) / H); near.classList.add("known");
}, { passive: false });

// The part of the picture at this point of the screen.
function at(e) {
  if (!gl || mode !== "on") return null;
  const r = stage.getBoundingClientRect(), ray = new THREE.Raycaster(); ray.setFromCamera({ x: (e.clientX - r.left) / r.width * 2 - 1, y: 1 - (e.clientY - r.top) / r.height * 2 }, cam);
  const hit = ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3()); if (!hit) return null;
  rig.worldToLocal(hit); const q = Math.hypot(hit.x, hit.z), a = (Math.atan2(hit.z, hit.x) + TAU) % TAU; let best = null, close = .03;
  if (q > HUB && q < HUB + LONG + 1.4) for (const b of blades) { const m = Math.min(Math.abs(b.a - a), TAU - Math.abs(b.a - a)); if (m < close && (b.go || q < HUB + b.l + .4)) { close = m; best = b; } }
  if (!best && purse && labels.length && coins[0].ts === 1 && Math.abs(q - HUB - LONG - .36) < .3) best = coins[Math.floor(a / TAU * 100)];
  return best;
}
function point(e) {
  hot = at(e); stage.style.cursor = hot?.go ? "pointer" : ""; tip.style.opacity = hot ? 1 : 0; if (!hot) return;
  const lit = app && app.state.finding && hot.go?.finding === app.state.finding;
  tip.textContent = hot.tip + (hot.go && !lit ? hot.go.product ? "\nClick to see only this one" : "question" in hot.go ? hot.go.question === app.state.asked ? "" : "\nClick to ask it" : "\nClick to open it" : "").replace("Click to", touch ? "Tap to" : "Click to");
  tip.style.left = Math.max(8, Math.min(innerWidth - 270, e.clientX + 16)) + "px"; tip.style.top = Math.min(innerHeight - 110, e.clientY + 18) + "px";
}
stage.addEventListener("pointerdown", e => {
  fingers.set(e.pointerId, e); stage.setPointerCapture(e.pointerId);
  if (fingers.size === 2) { const [a, b] = [...fingers.values()]; pinch = { far: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), z: eye.z }; drag = null; return; }
  drag = { x: e.clientX, y: e.clientY, yaw, tilt, ex: eye.x, ey: eye.y, moved: false };
});
stage.addEventListener("pointermove", e => {
  if (fingers.has(e.pointerId)) fingers.set(e.pointerId, e);
  if (pinch && fingers.size === 2) {
    const [a, b] = [...fingers.values()], r = stage.getBoundingClientRect();
    if (mode === "on") look(pinch.z * Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) / Math.max(20, pinch.far), ((a.clientX + b.clientX) / 2 - r.left) / W, ((a.clientY + b.clientY) / 2 - r.top) / H); return;
  }
  over = e.pointerType === "mouse";
  if (drag) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.hypot(dx, dy) > 6) drag.moved = true;
    if (drag.moved && eye.z > 1) { move(drag.ex - dx / W / eye.z, drag.ey - dy / H / eye.z); if (!calm) Object.assign(seen, { x: eye.x, y: eye.y }); }
    else if (drag.moved) { yaw = drag.yaw + dx * .006; tilt = Math.max(.35, Math.min(1.45, drag.tilt + dy * .004)); }
    if (drag.moved) { hot = null; tip.style.opacity = 0; stage.style.cursor = ""; return; }
  }
  point(e);
});
const lift = e => { fingers.delete(e.pointerId); if (fingers.size < 2) pinch = null; };
stage.addEventListener("pointerup", e => {
  const tapped = drag && !drag.moved && !pinch; lift(e); drag = null; if (!tapped || mode !== "on" || e.button > 0) return;
  const part = at(e); near.classList.add("known");
  if (part?.go?.finding && part.go.finding !== app.state.finding) app.open(part.go.finding); else if (part?.go?.product) app.pick(part.go.product); else if (part?.go && "question" in part.go) app.question(part.go.question); else point(e);
});
stage.addEventListener("pointercancel", e => { lift(e); drag = null; });
stage.addEventListener("pointerleave", e => { over = false; if (e.pointerType === "mouse") { hot = null; tip.style.opacity = 0; } });

// A low rumble that rises, then one deep hit. Made here, no sound file.
let sound = true;
$("#mute").addEventListener("click", () => { sound = !sound; $("#mute").textContent = sound ? "Sound is on" : "Sound is off"; $("#mute").setAttribute("aria-pressed", !sound); });
function rumble() {
  if (!sound) return;
  try {
    const a = new (window.AudioContext || window.webkitAudioContext)(), t = a.currentTime, out = a.createGain(); out.gain.value = .5; out.connect(a.destination);
    const tone = (type, f0, f1, s, len, vol) => { const o = a.createOscillator(), g = a.createGain(), l = a.createBiquadFilter(); l.type = "lowpass"; l.frequency.value = 420; o.type = type; o.frequency.setValueAtTime(f0, t + s); o.frequency.exponentialRampToValueAtTime(f1, t + s + len); g.gain.setValueAtTime(.0001, t + s); g.gain.exponentialRampToValueAtTime(vol, t + s + Math.min(.12, len / 3)); g.gain.exponentialRampToValueAtTime(.0001, t + s + len); o.connect(l).connect(g).connect(out); o.start(t + s); o.stop(t + s + len + .05); };
    tone("sawtooth", 32, 130, 0, 2.7, .3); tone("triangle", 48, 190, .2, 2.5, .25); tone("sine", 120, 28, 2.6, 1.6, 1);
  } catch { /* no sound on this device */ }
}
// The start screen and the business switcher are shared by both looks: see own.js.
let app = null;
Own.setup({ load, change: id => app.change(id), home() {
  look(1); hot = null; mode = "off"; labels = []; marks.innerHTML = ""; tip.style.opacity = 0; document.body.classList.remove("boom"); $("#go span").textContent = "Start engine"; load(); size();
} });
const wait = ms => new Promise(r => setTimeout(r, calm ? 0 : ms));
$("#go").addEventListener("click", async () => {
  const say = $("#say"); $("#go").disabled = true; $("#choose").disabled = $("#mine").disabled = true; $("#go span").textContent = "Starting"; rumble(); mode = "spin"; share("home");
  blades.forEach(b => { b.tl = Math.min(1, b.net / topDay) * LONG; b.tc = GRAY; });
  say.textContent = D.used.length === 1 ? "Checking the file first." : `Checking the ${D.used.length} files first.`; await wait(1100);
  say.textContent = D.warnings.length ? `${D.warnings.length} ${D.warnings.length === 1 ? "gap" : "gaps"} found in the records. Listed inside.` : "No gaps found in the records."; await wait(1500);
  document.body.classList.remove("off"); document.body.classList.add("boom"); size();
  if (app) app.change(D.id); else app = Aurelia.start({ panel: $("#panel"), nav: $("nav"), key: LOOK.key, onChange: arrange });
  $("#panel").focus({ preventScroll: true });
});
}
