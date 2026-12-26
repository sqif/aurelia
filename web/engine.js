// The 3D engine: one blade for each day of sales. Used by the blue look and the mixed look.
{
const { aed, esc } = Aurelia;
const $ = s => document.querySelector(s), stage = $("#stage"), marks = $("#marks"), tip = $("#tip");
const calm = matchMedia("(prefers-reduced-motion:reduce)").matches, TAU = Math.PI * 2;
// The colours of this look. Each page sets its own in window.LOOK, and leaves out what stays the same.
const LOOK = { gray: [.16, .18, .21], lit3: [1.5, 1.55, 1.65], dim: [.055, .075, .16], light: [.3, .33, .38], busy: q => [.05 + q * .3, .055 + q * .32, .065 + q * .36],
  sky: 0xdfe8ff, ground: 0x0a1a66, side: 0x7ea2ff, metal: 0x24272b, hub: 0x08090a, coreOff: [.08, .12, .2], coreOn: [.3, .52, 1], coins: null, ...window.LOOK };
const MOST = 1500; // the most days shown as blades: about four years
let D, days, n, topDay, first, span, wide, cut = 0;
const HUB = 1.55, LONG = 3.6;
const nice = d => new Date(d + "T12:00:00").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });

var mode = "off"; // off, spin or on
let gl = null, scene, cam, mesh, rig, ring, core, W = 1, H = 1;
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
    c.tc = mode === "off" ? LOOK.coins[["cost", "wages", "bills", "waste"][i % 4]] : view === "home" ? LOOK.coins[c.kind] : LOOK.coins.quiet;
    if (mode === "off" && i % 9 === 0) c.tc = LOOK.coins.kept;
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
  ring = new THREE.Mesh(new THREE.TorusGeometry(HUB + LONG + .32, .045, 12, 220), metal); ring.rotation.x = Math.PI / 2; rig.add(ring);
  if (LOOK.coins) {
    ring.visible = false; purse = new THREE.InstancedMesh(new THREE.CylinderGeometry(.155, .155, .07, 28), new THREE.MeshStandardMaterial({ metalness: .25, roughness: .45 }), 100);
    purse.frustumCulled = false; for (let i = 0; i < 100; i++) { coins.push({ s: 1, ts: 1, r: 3, a: i * 2.4, tr: 3, ta: i * 2.4, c: [.5, .3, .15], tc: [.5, .3, .15], tip: "" }); purse.setColorAt(i, new THREE.Color(.5, .3, .15)); } rig.add(purse);
  }
}
let yaw = 0, tilt = .95, drag = null, speed = .02, fast = 0, labels = [], lit = 0, zoom = 1;
const angle = d => (Date.parse(d) - first) / 864e5 / span * TAU;
build(); load();

// Every blade is one day. Its length is that day's sales.
function byDay(test, lead) {
  blades.forEach(b => {
    const on = test && test(b.d);
    b.ta = angle(b.d); b.tl = Math.min(1, b.net / topDay) * LONG; b.tw = wide; b.ty = on ? .5 : 0; b.tc = !test ? steel(Math.min(1, b.net / topDay)) : on ? WHITE : DIM;
    b.tip = `${nice(b.d)}: ${aed(b.net)} of sales`;
  });
  const months = D.months.filter(m => m.ym >= days[0][0].slice(0, 7)), every = Math.ceil(months.length / 12);
  labels = months.map((m, i) => ({ a: angle(m.ym + "-15"), text: months.length > 12 && (!i || m.m === "Jan") ? `${m.m} ${m.ym.slice(0, 4)}` : m.m, dim: lead && !Aurelia.recent(m.ym), low: i % every > 0 }));
}
// The same blades shared between products: more blades mean more gross profit, longer blades mean more is kept of each sale.
function byProduct(all, chosen) {
  const order = all.filter(p => p.gross > 0);
  const sum = order.reduce((a, p) => a + p.gross, 0), raw = order.map(p => p.gross / sum * n), c = raw.map(Math.floor);
  raw.map((r, i) => [r - c[i], i]).sort((a, b) => b[0] - a[0]).slice(0, n - c.reduce((a, b) => a + b, 0)).forEach(([, i]) => c[i]++);
  let k = 0, a = 0; labels = []; const gap = .07, room = TAU - gap * order.length;
  order.forEach((p, j) => {
    const part = c[j] / n * room, on = chosen.includes(p.name);
    labels.push({ a: a + part / 2, text: p.name, dim: chosen.length && !on, low: !on && c[j] < 18 });
    for (let i = 0; i < c[j]; i++, k++) Object.assign(blades[k], { ta: a + (i + .5) / c[j] * part, tl: p.margin / 100 * LONG * 1.15, tw: wide, ty: on ? .5 : 0, tc: on ? WHITE : chosen.length ? DIM : j % 2 ? GRAY : LIGHT, tip: `${p.name}: gross profit ${aed(p.gross)}, keeps ${p.margin.toFixed(1)}% of each sale` });
    a += part + gap;
  });
}
function show(v, text, money = true) {
  const from = lit, t0 = performance.now(); lit = v; $("#numtext").textContent = text;
  const step = t => { if (lit !== v) return; const q = calm ? 1 : Math.min(1, (t - t0) / 900), e = 1 - (1 - q) ** 3, x = from + (v - from) * e; $("#num").textContent = money ? aed(x) : Math.round(x); if (q < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
function arrange(st) {
  mode = "on"; const f = Aurelia.byKey[st.finding], key = $("#key"); share(st.view === "home" && !f ? "home" : "");
  if (st.layout === "products" && D.products.some(p => p.gross > 0)) {
    byProduct(st.order, st.lit); const none = D.products.filter(p => p.gross === null).map(p => p.name).slice(0, 5); key.textContent = `More blades mean more gross profit. Longer blades mean more is kept of each sale.${none.length ? ` ${none.join(", ")} left out: the cost is missing.` : ""}`;
    const p = st.lit.length === 1 && D.products.find(x => x.name === st.lit[0]);
    p && p.gross !== null ? show(p.gross, `gross profit from ${p.name}, ${Aurelia.period()}`) : show(D.total.gross_profit, `gross profit from all products, ${Aurelia.period()}`);
  } else if (f) {
    const test = Aurelia.isDay(f); byDay(test, true);
    const count = days.filter(d => test(d[0])).length;
    key.textContent = `The ${count} raised ${LOOK.lit} blades are the days this finding is about.`; show(f.aed, `a month${f.estimate ? ", an estimate" : ""}`);
  } else {
    byDay(null); key.textContent = `Each blade is one day of sales. Longer means more. ${cut ? `The ${cut} busiest days are cut short to fit.` : "Gaps are days with no sales."} ${LOOK.coins && st.view === "home" && Aurelia.priced() ? `The ring is every 100 of ${Aurelia.complete() && D.operating.operating_profit <= 0 ? "costs" : "sales"}.${Aurelia.complete() && D.operating.operating_profit > 0 ? " Gold is what is kept." : ""}` : "Drag to turn it."}`;
    st.view !== "home" ? show(D.total.net_sales, `sales${D.vat ? " without VAT" : ""}, ${Aurelia.period()}`) : Aurelia.complete() ? show(D.operating.operating_profit, `left for the owner, ${Aurelia.period()}`) : !Aurelia.priced() ? show(D.total.net_sales, "sales. Profit needs the cost of each product") : show(D.total.gross_profit, "gross profit, before rent, wages and other bills");
  }
  marks.innerHTML = labels.map(l => `<span class="${l.dim ? "dim" : ""} ${l.low ? "low" : ""}">${esc(l.text)}</span>`).join("");
}

function size() {
  const r = stage.getBoundingClientRect(); W = r.width; H = r.height; if (!gl) return;
  gl.setSize(W, H); cam.aspect = W / H; zoom = Math.max(1, 1.1 / cam.aspect) * (W < 600 ? 1.12 : 1); cam.updateProjectionMatrix();
}
const sizer = new ResizeObserver(size); sizer.observe(stage); size();

const M = gl && new THREE.Matrix4(), P = gl && new THREE.Vector3(), Q = gl && new THREE.Quaternion(), S = gl && new THREE.Vector3(), E = gl && new THREE.Euler(0, 0, 0, "YXZ"), C = gl && new THREE.Color();
let last = performance.now();
function frame(t) {
  requestAnimationFrame(frame);
  const dt = Math.min(.1, (t - last) / 1000), k = calm ? 1 : 1 - Math.exp(-dt * 5); last = t;
  fast += ((mode === "spin" ? 9 : 0) - fast) * Math.min(1, dt * (mode === "spin" ? 1.6 : 2.6));
  if (!drag && !calm) yaw += (speed + fast) * dt;
  const far = (mode === "on" ? 20.4 : 17.5) * zoom * (LOOK.coins && W < 600 && mode === "off" ? .7 : 1), want = mode === "off" ? 1.18 : tilt;
  cam.userData.t = cam.userData.t === undefined ? want : cam.userData.t + (want - cam.userData.t) * k; cam.userData.f = cam.userData.f === undefined ? far : cam.userData.f + (far - cam.userData.f) * k;
  cam.position.set(0, Math.sin(cam.userData.t) * cam.userData.f, Math.cos(cam.userData.t) * cam.userData.f); cam.lookAt(0, 0, mode === "on" ? (W > 600 ? .95 : .85) : 0);
  rig.rotation.y = yaw;
  blades.forEach((b, i) => {
    let da = (b.ta - b.a); b.a += da * k; b.l += (b.tl - b.l) * k; b.y += (b.ty - b.y) * k; b.w += (b.tw - b.w) * k;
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
  gl.render(scene, cam);
  const spans = marks.children;
  labels.forEach((l, i) => {
    if (!spans[i]) return;
    const r = HUB + LONG + (labels.length > 11 ? .95 : .8) + (LOOK.coins ? .1 : 0); P.set(Math.cos(l.a) * r, .1, Math.sin(l.a) * r).applyMatrix4(rig.matrixWorld).project(cam);
    spans[i].style.left = Math.max(44, Math.min(W - 44, (P.x + 1) / 2 * W)) + "px"; spans[i].style.top = (1 - P.y) / 2 * H + "px";
  });
}
if (gl) requestAnimationFrame(frame);
else { const p = document.createElement("p"); p.style.cssText = "position:absolute;top:45%;left:10%;right:10%;text-align:center"; p.textContent = "This browser cannot draw the 3D engine. Everything in the panel still works."; stage.append(p); }

// Turn it by dragging. Point at a blade to read its day.
stage.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, yaw, tilt }; stage.setPointerCapture(e.pointerId); });
stage.addEventListener("pointerup", () => { drag = null; }); stage.addEventListener("pointercancel", () => { drag = null; });
stage.addEventListener("pointermove", e => {
  if (drag) { yaw = drag.yaw + (e.clientX - drag.x) * .006; tilt = Math.max(.35, Math.min(1.45, drag.tilt + (e.clientY - drag.y) * .004)); }
  if (!gl || mode !== "on") return;
  const r = stage.getBoundingClientRect(), ray = new THREE.Raycaster(); ray.setFromCamera({ x: (e.clientX - r.left) / r.width * 2 - 1, y: 1 - (e.clientY - r.top) / r.height * 2 }, cam);
  const hit = ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3()); let best = null;
  if (hit) {
    rig.worldToLocal(hit); const q = Math.hypot(hit.x, hit.z), a = (Math.atan2(hit.z, hit.x) + TAU) % TAU; let near = .03;
    if (q > HUB && q < HUB + LONG + .3) for (const b of blades) { const m = Math.abs(b.a - a); if (m < near && q < HUB + b.l + .4) { near = m; best = b; } }
  }
  if (hit && purse && !best) { const q = Math.hypot(hit.x, hit.z), i = Math.floor((Math.atan2(hit.z, hit.x) + TAU) % TAU / TAU * 100); if (Math.abs(q - HUB - LONG - .36) < .3) best = coins[i]; }
  tip.style.opacity = best ? 1 : 0;
  if (best) { tip.textContent = best.tip; tip.style.left = Math.min(innerWidth - 270, e.clientX + 16) + "px"; tip.style.top = e.clientY + 18 + "px"; }
});
stage.addEventListener("pointerleave", () => { tip.style.opacity = 0; });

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
  mode = "off"; labels = []; marks.innerHTML = ""; tip.style.opacity = 0; document.body.classList.remove("boom"); $("#go span").textContent = "Start engine"; load(); size();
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
