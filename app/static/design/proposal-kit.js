// Shared mock pieces for the two layout proposals (proposal-a.html, proposal-b.html).
// Exploration only. All data here is INVENTED; equations are placeholders (mockups may, app/CLAUDE.md).
// Everything in the world is drawn through toy.js; colors come from tokens.
import * as toy from '../lib/toy.js';

const FIRST = ['Hugo', 'Ada', 'Lena', 'Milo', 'Nora', 'Otto', 'Iris', 'Emil', 'Zoe', 'Karl', 'Maya', 'Leo', 'Anna', 'Paul', 'Rosa', 'Theo'];
const SUR = ['Varga', 'Lind', 'Moreau', 'Okafor', 'Brandt', 'Sato', 'Rossi', 'Novak'];
const CLASSES = ['bottom', 'lower middle', 'middle', 'upper middle', 'top'];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
function rng(seed) { let s = seed % 2147483647; return () => (s = s * 16807 % 2147483647) / 2147483647; }

let tipNode = null;
function tipEl() { if (!tipNode) { tipNode = document.createElement('div'); tipNode.className = 'tip'; tipNode.style.display = 'none'; document.body.append(tipNode); } return tipNode; }

export const TOPICS = [['Money', 'money'], ['Body', 'food'], ['Mind', 'happy-4'], ['Family', 'love'], ['Learning', 'school'], ['Genes', 'ink-muted']];
export const NOTIONS = [
  ['Money', ['Money value λ & spending', 'Wage', 'Security & savings', 'Inequality & mobility']],
  ['Body', ['Hunger & food', 'Fatigue & rest', 'Mortality', 'Food price & Malthus']],
  ['Mind', ['Happiness', 'Comfort & aspiration']],
  ['Family', ['Love market', 'Children & care', 'Gifts & bequests']],
  ['Learning', ['Work effort', 'Skill', 'School']],
  ['Genes', ['Genome & traits']]];

/* ---------- small helpers ---------- */
export function renderTex(root) { if (window.katex) root.querySelectorAll('[data-tex]').forEach(e => window.katex.render(e.dataset.tex, e, { throwOnError: false })); }
export function topicsRow() {
  return '<div class="navrow"><button class="topic on">All</button>' + TOPICS.map(([n, c]) => `<button class="topic" style="--edge:var(--${c})"><i></i>${n}</button>`).join('') + '</div>';
}
/** The letter "i" as a peg (tier A idea). */
export function pegLetter(canvas, fam) {
  toy.stage(canvas, { w: 6, h: 12, onFrame(s) { s.ctx.clearRect(0, 0, 6, 12); toy.peg(s.ctx, 3, 11.3, { color: toy.tokens().coral, k: 1.3, lift: toy.hop(s.t * 0.12, fam, 0.5) }); } });
}
/** Job indicator: a peg carrying a log, walking on the spot. */
export function carrier(canvas) {
  toy.stage(canvas, { w: 22, h: 13, onFrame(s) { const c = s.ctx, t = toy.tokens(); c.clearRect(0, 0, 22, 13);
    const x = 11 + Math.sin(s.t * 1.4) * 5, l = toy.hop(s.t * 0.6, 0, 0.8);
    toy.peg(c, x, 12, { fam: 4, k: 1.1, lift: l }); c.fillStyle = t.wood; c.fillRect(x - 3.4, 12 - 8.6 - l, 6.8, 1.6); c.fillStyle = t.woodDark; c.fillRect(x + 2.6, 12 - 8.6 - l, 0.8, 1.6); } });
}
/** A peg riding a slider (tier A idea): the control stays a normal range input. */
export function rider(input, fam = 0) {
  const c = document.createElement('canvas'); c.className = 'rider'; input.before(c); let last = +input.value, move = 0;
  toy.stage(c, { w: 100, h: 9, onFrame(s) { s.ctx.clearRect(0, 0, 100, 9);
    const f = (input.value - input.min) / (input.max - input.min); move = Math.max(0, move - 0.05); if (+input.value !== last) { last = +input.value; move = 1; }
    toy.peg(s.ctx, 3.5 + f * 93, 8.6, { fam, k: 0.95, lift: move ? toy.hop(s.t, 0, 1.2) * move : 0 }); } });
}

/* ---------- the island village ---------- */
/**
 * village(canvas, {w, h, cx, cy, r, state(s) -> {houses, pegs, graves (0..1), flags (n), carry, k}, onPick(person|null)})
 * God's hand: trees shake under the mouse, a hovered peg is lifted, a click picks it up.
 */
export function village(canvas, o = {}) {
  const W = o.w || 320, H = o.h || 200, r = rng(o.seed || 11);
  const cx = o.cx ?? W / 2, cy = o.cy ?? H * 0.5, R = o.r ?? Math.min(W * 0.42, H * 0.7), rx = R * 0.76, ry = R * 0.55 * 0.72;
  const spot = () => { const a = r() * 6.283, d = Math.sqrt(r()); return { x: cx + Math.cos(a) * rx * d, y: cy + Math.sin(a) * ry * d }; };
  const houses = Array.from({ length: o.nHouses ?? 8 }, () => ({ ...spot(), size: [0, 0, 1, 1, 1, 2][Math.floor(r() * 6)] }));
  const trees = Array.from({ length: o.nTrees ?? 6 }, () => ({ ...spot(), ph: r() * 6, k: 0.8 + r() * 0.4, shake: 0 }));
  const graves = Array.from({ length: o.nGraves ?? 5 }, () => { const a = r() * 0.9 - 0.2; return { x: cx + Math.cos(a) * rx * 0.8 - r() * 6, y: cy + Math.sin(a) * ry * 0.8 + r() * 3 }; });
  const pegs = Array.from({ length: o.nPegs ?? 16 }, (_, i) => { const p = spot(), q = spot(), fam = Math.floor(r() * 8), age = Math.floor(r() * 80);
    return { ...p, tx: q.x, ty: q.y, i, fam, sex: +[1, 2, 4, 6, 8, 10, 12, 14].includes(i % 16), age, child: age < 14, old: age > 60, ph: r() * 6, sp: 1.5 + r() * 2, lift: 0,
      name: FIRST[i % 16] + ' ' + SUR[fam], born: 300 - age, cls: Math.floor(r() * 5), kids: age > 25 ? Math.floor(r() * 4) : 0, H: 0.35 + r() * 0.55, hunger: r() * 0.6, tired: r() * 0.7 }; });
  let hover = null, picked = null; const tipE = tipEl();
  canvas.addEventListener('pointerleave', () => { tipE.style.display = 'none'; });
  return toy.stage(canvas, { w: W, h: H,
    onClick() { picked = hover; o.onPick && o.onPick(picked); },
    onFrame(s, dt) {
      const t = toy.tokens(), ctx = s.ctx, c = Object.assign({ houses: 1, pegs: 1, graves: 1, flags: 0, carry: false, k: 1 }, o.state ? o.state(s) : {});
      toy.sea(ctx, W, H, s.t); const dy = toy.bob(s.t); toy.island(ctx, cx, cy + dy, R);
      const items = [];
      houses.slice(0, Math.round(houses.length * c.houses)).forEach((h, i) => items.push({ y: h.y, d() { toy.house(ctx, h.x, h.y + dy, h.size); if (i < c.flags) toy.flag(ctx, h.x + 3.4, h.y + dy - 1, t.coral); } }));
      trees.forEach(tr => { const near = s.mouse && Math.hypot(s.mouse.x - tr.x, s.mouse.y - (tr.y - 4)) < 7; tr.shake = toy.lerp(tr.shake, near ? 1 : 0, 0.1);
        items.push({ y: tr.y, d() { toy.tree(ctx, tr.x, tr.y + dy, tr.k, toy.bob(s.t, tr.ph, 0.3, 5) + tr.shake * Math.sin(s.t * 22) * 0.6); } }); });
      graves.slice(0, Math.round(graves.length * c.graves)).forEach(g => items.push({ y: g.y, d() { toy.grave(ctx, g.x, g.y + dy, 0.7); } }));
      const live = pegs.slice(0, Math.round(pegs.length * c.pegs)); hover = null; let best = 6 * c.k;
      for (const p of live) {
        if (!s.reduced && p !== picked) { const d = Math.hypot(p.tx - p.x, p.ty - p.y); if (d < 1) { const q = spot(); p.tx = q.x; p.ty = q.y; } else { p.x += (p.tx - p.x) / d * dt * p.sp; p.y += (p.ty - p.y) / d * dt * p.sp; } }
        if (s.mouse) { const d = Math.hypot(s.mouse.x - p.x, s.mouse.y - (p.y - 3 * c.k)); if (d < best) { best = d; hover = p; } }
      }
      for (const p of live) { p.lift = toy.lerp(p.lift, p === picked ? 5 : p === hover ? 2 : 0, 0.2);
        items.push({ y: p.y, d() { toy.peg(ctx, p.x, p.y + dy, { fam: p.fam, sex: p.sex, child: p.child, old: p.old, k: c.k, lift: p.lift });
          if (c.carry && p.i % 2 === 0 && !p.child) { ctx.fillStyle = t.wood; ctx.fillRect(p.x - 2.6, p.y + dy - 7.4 * c.k - p.lift, 5.2, 1.3); } } }); }
      items.sort((a, b) => a.y - b.y).forEach(it => it.d());
      canvas.style.cursor = hover ? 'pointer' : 'crosshair';
      if (s.mouse) toy.tip(tipE, s.mouse, hover ? `<b>${hover.name}</b><br>${hover.age} years old, ${CLASSES[hover.cls]} fifth` : null);
    } });
}

/* ---------- a chart on a wooden board, with its hiker ---------- */
/** chart(canvas, {title, fn(f)->0..1, band(f), color, xl:[a,b], fmt(f,v), x() shared position, rest, fam}) */
export function chart(canvas, o) {
  const W = o.w || 160, H = o.h || 100, x0 = 14, x1 = W - 10, yb = H - 18, yt = 24; let cur = o.rest ?? 0.6;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const t = toy.tokens(), ctx = s.ctx, col = t[o.color || 'coral'], X = f => x0 + f * (x1 - x0), Y = v => yb - clamp(v) * (yb - yt), fn = o.fn;
    ctx.clearRect(0, 0, W, H); toy.board(ctx, 2, 1, W - 4, H - 5, { title: o.title });
    ctx.strokeStyle = t.wallShade; ctx.lineWidth = 0.5; ctx.beginPath(); ctx.moveTo(x0, yt - 4); ctx.lineTo(x0, yb); ctx.lineTo(x1, yb); ctx.stroke();
    if (o.band) { ctx.globalAlpha = 0.22; ctx.fillStyle = col; ctx.beginPath(); for (let i = 0; i <= 40; i++) ctx.lineTo(X(i / 40), Y(fn(i / 40) + o.band(i / 40))); for (let i = 40; i >= 0; i--) ctx.lineTo(X(i / 40), Y(fn(i / 40) - o.band(i / 40))); ctx.fill(); ctx.globalAlpha = 1; }
    ctx.strokeStyle = col; ctx.lineWidth = 1.3; ctx.lineJoin = 'round'; ctx.beginPath(); for (let i = 0; i <= 60; i++) ctx.lineTo(X(i / 60), Y(fn(i / 60))); ctx.stroke();
    (o.more || []).forEach(m => { ctx.globalAlpha = m.a ?? 0.5; ctx.strokeStyle = t[m.color] || col; ctx.lineWidth = m.w || 0.7; ctx.beginPath(); for (let i = 0; i <= 60; i++) ctx.lineTo(X(i / 60), Y(m.fn(i / 60))); ctx.stroke(); ctx.globalAlpha = 1; if (m.label) toy.label(ctx, m.label, x1, Y(m.fn(1)) - 2, { size: 3.4, color: t.inkSoft, align: 'right' }); });
    if (o.fn2) { ctx.strokeStyle = t.inkMuted; ctx.lineWidth = 1; ctx.setLineDash([2, 1.5]); ctx.beginPath(); for (let i = 0; i <= 60; i++) ctx.lineTo(X(i / 60), Y(o.fn2(i / 60))); ctx.stroke(); ctx.setLineDash([]); if (o.l2) toy.label(ctx, o.l2, x1, Y(o.fn2(1)) - 2.5, { size: 3.4, color: t.inkMuted, align: 'right' }); }
    (o.marks ? o.marks() : []).forEach(m => { const mx = X(m.f), my = Y(fn(m.f)); toy.peg(ctx, mx, my, { fam: m.fam, k: 1 }); toy.label(ctx, m.label, mx, my - 9, { size: 3.6, weight: 600, color: t.ink, align: 'center' }); });
    if (o.xl) { toy.label(ctx, o.xl[0], x0, H - 10, { size: 3.6, color: t.inkMuted }); toy.label(ctx, o.xl[1], x1, H - 10, { size: 3.6, color: t.inkMuted, align: 'right' }); }
    const inside = s.mouse && s.mouse.x > x0 - 4 && s.mouse.x < x1 + 4, target = clamp(inside ? (s.mouse.x - x0) / (x1 - x0) : o.x ? o.x() : o.rest ?? 0.6);
    const moving = Math.abs(target - cur) > 0.004; cur = toy.lerp(cur, target, 0.18);
    const px = X(cur), py = Y(fn(cur)); toy.peg(ctx, px, py, { fam: o.fam ?? 0, k: 1.1, lift: moving ? toy.hop(s.t, 0, 1) : 0 });
    if (o.fmt) { const txt = o.fmt(cur, fn(cur)); ctx.font = `500 3.8px ${t.font}`; const w = ctx.measureText(txt).width + 6, bx = clamp(px - w / 2, 4, W - 4 - w), by = Math.max(12, py - 18);
      toy.card(ctx, bx, by, w, 7, { r: 2.5, lipH: 0.8, fill: t.skyWash }); toy.label(ctx, txt, bx + 3, by + 5, { size: 3.8, color: t.ink }); }
  } });
}

/* ---------- section bodies (shared by both proposals) ---------- */
const NOTE = '<p class="note">Invented data and placeholder equations: this is a mockup of the layout, not of the results.</p>';

export function theory(el) {
  el.innerHTML = `
  <div class="navrow" style="margin:0 0 var(--sp-4)"><span class="chip on">Mortality</span><span class="chip">Hunger &amp; food</span><span class="chip">Fatigue &amp; rest</span><span class="chip">Food price &amp; Malthus</span></div>
  <div class="sheets">
    <div class="sheet" style="--edge:var(--food)">
      <div class="section-title">Notion sheet · Body</div>
      <div class="title">Mortality</div>
      <p>Each year a person dies with a probability that grows with age, and grows faster when the person is hungry.</p>
      <div class="eq" data-tex="h(a)=h_0\\,e^{\\,g\\,a}\\,\\bigl(1+\\kappa\\,\\mathrm{hunger}\\bigr)">h(a) = h0 · exp(g·a) · (1 + κ · hunger)</div>
      <p><b>h₀</b> is the risk at birth. <b>g</b> is how fast the body wears out: the risk doubles every ln 2 / g years. <b>κ</b> says how much an empty stomach adds.</p>
      <div class="section-title" style="margin-top:var(--sp-4)">Parameters</div>
      <div class="row"><span>h₀ · risk at birth</span><b>0.0003</b></div>
      <div class="row"><span>g · ageing speed</span><b class="gv">0.085</b></div>
      <div class="row"><span>κ · weight of hunger</span><b>2.0</b></div>
      <div class="section-title" style="margin-top:var(--sp-4)">Feeds · is fed by</div>
      <p>Fed by <b>hunger &amp; food</b>. Feeds <b>gifts &amp; bequests</b>, <b>food price &amp; Malthus</b>.</p>
    </div>
    <div class="sheet">
      <div class="section-title">Workbench</div>
      <canvas class="board"></canvas>
      <p>The peg stands on the survival curve. Move the mouse over the board, or a slider: the curve is redrawn and the peg walks.</p>
      <label>Ageing speed <i>g</i></label><input type="range" class="g" min="0.06" max="0.11" step="0.001" value="0.085">
      <label>Hunger of this person</label><input type="range" class="hu" min="0" max="1" step="0.01" value="0.1">
      <div class="readout" style="margin-top:var(--sp-3)"></div>
    </div>
  </div>${NOTE}`;
  const g = el.querySelector('.g'), hu = el.querySelector('.hu'), out = el.querySelector('.readout');
  const S = f => Math.exp(-0.0003 / g.value * (Math.exp(g.value * f * 100) - 1) * (1 + 2 * hu.value));
  chart(el.querySelector('canvas.board'), { title: 'Share of people still alive, by age', fn: S, color: 'stoneShade', xl: ['age 0', '100'], rest: 0.6,
    fmt: (f, v) => `age ${Math.round(f * 100)}: ${Math.round(v * 100)} % alive` });
  const upd = () => { el.querySelector('.gv').textContent = (+g.value).toFixed(3); let a = 0; while (a < 100 && S(a / 100) > 0.5) a++; out.innerHTML = `With these values, <b>half of the people are dead at ${a}</b>. The risk doubles every ${(Math.log(2) / g.value).toFixed(1)} years.`; };
  g.oninput = hu.oninput = upd; upd(); rider(g, 1); rider(hu, 2); renderTex(el);
}

export function bigpicture(el) {
  el.innerHTML = `
  <div class="sheets four">
    <div class="sheet" style="--edge:var(--food)"><canvas class="board"></canvas><p>Population grows until food gets too expensive, then holds.</p></div>
    <div class="sheet" style="--edge:var(--money)"><canvas class="board"></canvas><p>Inequality of wealth (Gini). The band is the spread over 3 seeds.</p></div>
    <div class="sheet" style="--edge:var(--happy-4)"><canvas class="board"></canvas><p>Mean happiness of adults.</p></div>
    <div class="sheet" style="--edge:var(--food)"><canvas class="board"></canvas><p>Price of food, in coins per loaf.</p></div>
  </div>
  <div class="timebar"><div><div class="section-title" style="margin:0">Year</div><b class="yr">180</b></div><div><input type="range" min="0" max="300" value="180"></div></div>${NOTE}`;
  const sl = el.querySelector('input'), x = () => sl.value / 300, c = el.querySelectorAll('canvas.board');
  const pop = f => 0.25 + 0.6 / (1 + Math.exp(-(f - 0.35) * 10)), gini = f => 0.3 + 0.45 * (1 - Math.exp(-f * 3.2)), hap = f => 0.62 - 0.22 * Math.exp(-((f - 0.4) ** 2) / 0.02) + 0.05 * f, price = f => 0.2 + 0.55 / (1 + Math.exp(-(f - 0.42) * 12));
  chart(c[0], { title: 'Population', fn: pop, color: 'work', xl: ['year 0', '300'], x, fam: 4, fmt: (f, v) => `${Math.round(v * 2800)} people` });
  chart(c[1], { title: 'Inequality of wealth', fn: gini, band: () => 0.05, color: 'money', xl: ['year 0', '300'], x, fam: 1, fmt: (f, v) => `Gini ${(v * 0.8).toFixed(2)}` });
  chart(c[2], { title: 'Happiness', fn: hap, color: 'love', xl: ['year 0', '300'], x, fam: 0, fmt: (f, v) => `H = ${v.toFixed(2)}` });
  chart(c[3], { title: 'Food price', fn: price, color: 'food', xl: ['year 0', '300'], x, fam: 7, fmt: (f, v) => `${(v * 4).toFixed(1)} coins` });
  sl.oninput = () => { el.querySelector('.yr').textContent = sl.value; }; rider(sl, 3);
}

function personHtml(p) {
  if (!p) return `<div class="title">Nobody in hand</div><p>Point at someone on the island and click to pick them up. Click the sea to put them down.</p>`;
  const bar = (n, v, c) => `<div class="stat"><small>${n}</small><b style="color:var(--${c})">${Math.round(v * 100)} %</b></div>`;
  return `<div class="title">${p.name}</div>
    <p>${p.name.split(' ')[0]} was born in year ${p.born} into the ${CLASSES[p.cls]} fifth. ${p.child ? 'Still a child, at home.' : p.kids ? `Raised ${p.kids} ${p.kids > 1 ? 'children' : 'child'}.` : 'No children so far.'} ${p.old ? 'Now retired.' : ''}</p>
    <div class="section-title">What ${p.sex ? 'she' : 'he'} needs today</div>
    <div class="stats">${bar('hunger', p.hunger, 'food')}${bar('fatigue', p.tired, 'school')}${bar('happiness', p.H, 'love')}<div class="stat"><small>age</small><b>${p.age}</b></div></div>
    <div><button class="mini">Open this life</button> <button class="mini">Family river</button> <button class="mini">Put down</button></div>`;
}

/** Zoom as a diorama (proposal A): the village close up + the story panel. */
export function zoomDiorama(el) {
  el.innerHTML = `<div class="main"><div><div class="stage"><canvas></canvas></div><p class="hint">Hand of God: point at a peg to lift it, click to pick it up. Trees shake under your hand.</p></div>
    <div class="panel"><div class="who"></div><div class="section-title">Legend</div><p>One peg is one person; the colour is the family. Pale heads are over 60, small pegs are children. Stones are the dead of the last 20 years.</p>${NOTE}</div></div>`;
  const who = el.querySelector('.who'); who.innerHTML = personHtml(null);
  village(el.querySelector('canvas'), { w: 320, h: 200, r: 120, cy: 96, nPegs: 18, nHouses: 9, nTrees: 8, state: () => ({ k: 1.6 }), onPick: p => { who.innerHTML = personHtml(p); } });
}

/** Zoom as sheets (proposal B): the island band above is the place to pick people; here is the life. */
export function zoomSheets(el) {
  el.innerHTML = `<div class="sheets"><div class="sheet" style="--edge:var(--money)"><canvas class="board"></canvas><p>Wealth rank of this person, year by year. The peg walks the life; the mouse is the age.</p></div>
    <div class="sheet" style="--edge:var(--love)"><div class="section-title">A life</div><div class="who"></div></div></div>${NOTE}`;
  const who = el.querySelector('.who'); let seed = 3; who.innerHTML = personHtml(null).replace('on the island', 'on the island above');
  chart(el.querySelector('canvas'), { title: 'Wealth rank over the life', fn: f => clamp(0.45 + 0.3 * Math.sin(f * 3 + seed) * f + 0.15 * Math.sin(f * 9 + seed * 2)), color: 'money', xl: ['birth', 'age 80'], rest: 0.5,
    fmt: (f, v) => `age ${Math.round(f * 80)}: richer than ${Math.round(v * 100)} %` });
  return p => { if (p) seed = p.i; who.innerHTML = personHtml(p); };
}

export function patterns(el) {
  el.innerHTML = `
  <div class="sheets">
    <div class="sheet" style="--edge:var(--ink-muted)"><span class="verdict ok">supported</span>
      <p class="claim">Patience spread: the patience gene rose well outside what chance alone gives.</p>
      <canvas class="board"></canvas>
      <p><b>Effect:</b> +0.9 standard deviations in 300 years, 3.1 times the drift band. <b>Seeds:</b> same sign in 3 of 3.</p>
      <p><b>Why this card:</b> largest gene shift against drift in this run.</p></div>
    <div class="sheet" style="--edge:var(--money)"><span class="verdict ok">supported</span>
      <p class="claim">Where you are born still shows two generations later.</p>
      <canvas class="board"></canvas>
      <p><b>Effect:</b> rank correlation parent to child 0.41; memory of about 2.3 generations. <b>Seeds:</b> ±0.04.</p>
      <p><b>Why this card:</b> hypothesis 5 of the analysis plan.</p></div>
    <div class="sheet" style="--edge:var(--love)"><span class="verdict no">refuted</span>
      <p class="claim">Richer couples do not have more surviving children.</p>
      <canvas class="board"></canvas>
      <p><b>Effect:</b> flat within the seed spread above the second fifth. <b>Caveat:</b> the bottom fifth does have fewer.</p>
      <p><b>Why this card:</b> prediction C5.2 of the model.</p></div>
    <div class="sheet" style="--edge:var(--school)"><span class="verdict">not testable yet</span>
      <p class="claim">School pays back within one generation.</p>
      <p>This run has too few diplomas after the burn-in (38 people) to compare. A world with cheaper school would decide it.</p>
      <p><button class="mini">Launch that world</button></p></div>
  </div>${NOTE}`;
  const c = el.querySelectorAll('canvas.board');
  chart(c[0], { title: 'Mean patience gene vs the drift band', fn: f => 0.5 + 0.34 * f * f + 0.02 * Math.sin(f * 20), band: f => 0.07 * Math.sqrt(f), color: 'inkMuted', xl: ['year 0', '300'], rest: 0.9, fam: 3, fmt: (f, v) => `year ${Math.round(f * 300)}` });
  chart(c[1], { title: "Child's rank by parent's rank", fn: f => 0.3 + 0.41 * f, band: () => 0.04, color: 'money', xl: ['poorest parents', 'richest'], rest: 0.5, fam: 1, fmt: (f, v) => `child ends at ${Math.round(v * 100)} %` });
  chart(c[2], { title: "Surviving children by parents' wealth", fn: f => 0.5 * (1 - Math.exp(-f * 9)) + 0.05, band: () => 0.06, color: 'love', xl: ['poorest', 'richest'], rest: 0.7, fam: 0, fmt: (f, v) => `${(v * 4).toFixed(1)} children` });
}

export function runs(el) {
  const row = (n, d, f = '') => `<div class="row"><span><b>${n}</b> ${d}</span>${f}<button class="mini">Open</button><button class="mini danger">Delete</button></div>`;
  el.innerHTML = `<div class="work"><div class="card">
      <div class="grouphead">Baseline <small>· the default world · 300 years</small></div>
      ${row('default · seed 42', '· 118 MB', '<span class="chip">typical</span>')}${row('default · seed 7', '· 117 MB')}${row('default · seed 11', '· 119 MB')}
      <div class="grouphead">Experiment: inheritance tax τ <small>· 4 worlds, 12 runs, 1.3 GB</small></div>
      ${row('τ = 0.1', '· 3 seeds · Gini 0.52 ± 0.03')}${row('τ = 0.3', '· 3 seeds · Gini 0.44 ± 0.02')}${row('τ = 0.5', '· 1 seed, 2 being built')}
      <div class="grouphead">Trash <small>· 2 runs, 240 MB</small></div>
      <div class="row"><span>Nothing is erased until you empty the trash.</span><button class="mini">Restore</button><button class="mini danger">Empty</button></div>
    </div>
    <div class="card"><div class="section-title" style="margin-top:0">Being built</div><canvas class="site"></canvas>
      <p style="font-size:14px;color:var(--ink-soft)">One house per run. The house grows with the years already simulated; the roof goes on when the run is done.</p>
      <div class="section-title">New run</div>
      <div class="row"><span>Inheritance tax τ</span><b>0.5</b></div><div class="row"><span>Seeds</span><b>42, 7, 11</b></div><div class="row"><span>Years</span><b>300</b></div>
      <div class="readout">3 runs, about 18 minutes, 350 MB.</div><p style="margin-top:var(--sp-3)"><button class="pill">Launch 3 runs</button></p>${NOTE}</div></div>`;
  const jobs = [['τ 0.5 · seed 7', 0.15], ['τ 0.5 · seed 11', 0.55], ['τ 0.7 · seed 42', 0.8]];
  toy.stage(el.querySelector('canvas.site'), { w: 160, h: 62, onFrame(s) { const c = s.ctx, t = toy.tokens(); c.clearRect(0, 0, 160, 62);
    jobs.forEach(([n, p0], i) => { const x = 28 + i * 52, p = (p0 + s.t * 0.012) % 1; toy.island(c, x, 30, 20, { side: 4 });
      if (p > 0.12) toy.house(c, x + 3, 33, p < 0.45 ? 0 : p < 0.8 ? 1 : 2);
      const px = x - 12 + ((s.t * 3 + i * 5) % 12), l = toy.hop(s.t * 0.5, i, 0.7); toy.peg(c, px, 34, { fam: i + 2, lift: l }); c.fillStyle = t.wood; c.fillRect(px - 2.6, 34 - 7.6 - l, 5.2, 1.3);
      toy.label(c, n, x, 52, { size: 3.8, align: 'center', color: t.ink }); toy.label(c, `year ${Math.round(p * 300)} of 300`, x, 57.5, { size: 3.4, align: 'center', color: t.inkMuted }); }); } });
}

export function play(el) {
  el.innerHTML = `<div class="main"><div class="sheet"><canvas class="board wide"></canvas></div>
    <div class="panel"><div class="title">Bet on the trail</div>
      <p>Before looking: <b>how does inequality change when the inheritance tax τ goes from 0 to 1?</b> Draw the trail on the board with the mouse.</p>
      <p><button class="pill rev">Reveal</button> <button class="mini clr">Clear</button></p>
      <div class="readout">Nothing is shown until your bet is saved.</div>
      <div class="section-title">Scoreboard</div><div class="row"><span>You</span><b>4 bets · mean miss 1.8 spreads</b></div><div class="row"><span>The theory</span><b>2 bets · mean miss 0.9</b></div>${NOTE}</div></div>`;
  const cv = el.querySelector('canvas'), out = el.querySelector('.readout'), W = 200, H = 120, x0 = 16, x1 = W - 10, yb = H - 20, yt = 24, N = 40;
  let pts = new Array(N + 1).fill(null), down = false, rev = 0; const truth = f => 0.75 - 0.5 / (1 + Math.exp(-(f - 0.45) * 9));
  cv.addEventListener('pointerdown', () => { down = true; }); addEventListener('pointerup', () => { down = false; });
  toy.stage(cv, { w: W, h: H, onFrame(s, dt) { const c = s.ctx, t = toy.tokens(), X = f => x0 + f * (x1 - x0), Y = v => yb - v * (yb - yt);
    if (down && s.mouse && !rev) { const i = Math.round((s.mouse.x - x0) / (x1 - x0) * N); if (i >= 0 && i <= N) pts[i] = clamp((yb - s.mouse.y) / (yb - yt)); }
    c.clearRect(0, 0, W, H); toy.board(c, 2, 1, W - 4, H - 5, { title: 'Inequality of wealth (Gini) by inheritance tax' });
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt - 4); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    toy.label(c, 'τ = 0', x0, H - 12, { size: 3.6, color: t.inkMuted }); toy.label(c, 'τ = 1', x1, H - 12, { size: 3.6, color: t.inkMuted, align: 'right' });
    pts.forEach((v, i) => { if (v != null) toy.ellipse(c, X(i / N), Y(v), 1.1, 1.1, t.sky); });
    if (rev) { rev = Math.min(1, rev + dt / 3); c.strokeStyle = t.coral; c.lineWidth = 1.3; c.beginPath(); for (let f = 0; f <= rev; f += 0.02) c.lineTo(X(f), Y(truth(f))); c.stroke(); toy.peg(c, X(rev), Y(truth(rev)), { fam: 0, k: 1.1, lift: rev < 1 ? toy.hop(s.t, 0, 1) : 0 }); }
  } });
  el.querySelector('.rev').onclick = () => { const d = pts.map((v, i) => v == null ? null : Math.abs(v - truth(i / N))).filter(v => v != null);
    if (!d.length) { out.textContent = 'Draw your trail first: the result stays hidden until you bet.'; return; }
    rev = 0.001; out.innerHTML = `The peg hikes what the worlds really did. <b>Your mean miss: ${(d.reduce((a, b) => a + b, 0) / d.length * 0.8).toFixed(2)} Gini points.</b>`; };
  el.querySelector('.clr').onclick = () => { pts.fill(null); rev = 0; out.textContent = 'Nothing is shown until your bet is saved.'; };
}
