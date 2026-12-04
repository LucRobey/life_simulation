/*
 * MOCKUP (owner's idea, 2026-12-03): The years through a lens.
 * Real data of one run (analysis/export_lenses_mockup.py), drawn with the real kit (toy.home, toy.peg).
 * Exploration code: the bridges are drawn here, not in toy.js yet; the classes are computed here
 * from the exported values (a mockup may; the app will get them from the server).
 */
import * as toy from '../../lib/toy.js';

const $ = id => document.getElementById(id);
const RUN = new URLSearchParams(location.search).get('run') || 'fstable_s42';
const D = await (await fetch(`${RUN}.json`)).json();
const TRAITS = D.traits, NAMES = { I: 'intelligence', D: 'discipline', A: 'ambition', W: 'warmth', P: 'patience', C: 'contentment', G: 'engagement' };

/* ---------------- the lenses: how a household (or a person) gets its class ---------------- */
const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
const LENSES = {
  village: { chip: 'Village', q: 'Who lives here, and how?' },
  money: { chip: 'Money', q: 'Who is poor, who is rich, and who crosses?',
    names: ['Poorest', 'Middle', 'Richest'], why: ['under ½ the median', '½ to 2× the median', 'over 2× the median'],
    of: h => h[1] < 0.5 ? 0 : h[1] >= 2 ? 2 : 1,
    legend: 'Money: a household lives on the islet of its wealth per head against that year\'s median: under half, half to twice, over twice.' },
  happiness: { chip: 'Happiness', q: 'Who is happy, and does it last?',
    names: ['Unhappy', 'Content', 'Happy'], why: ['H under 0.6', 'H 0.6 to 0.75', 'H 0.75 and more'],
    of: h => { const m = mean(h[3].map(p => p[1])) / 100; return m < 0.6 ? 0 : m >= 0.75 ? 2 : 1; },
    legend: 'Happiness: a household lives on the islet of its members\' mean happiness H of the year.' },
  hunger: { chip: 'Hunger', q: 'Who goes hungry, and for how long?',
    names: ['Fed', 'Short of food', 'Hungry'], why: ['no hunger all year', 'some hunger', 'hunger 0.1 and more'],
    of: h => { const m = Math.max(...h[3].map(p => p[2])); return m <= 0 ? 0 : m >= 100 ? 2 : 1; },
    legend: 'Hunger: a household lives on the islet of its hungriest member (mean hunger of the year): none, some, 0.1 and more.' },
  genes: { chip: 'Genes', q: 'Which genes spread?', person: true, still: true,
    names: ['Low third', 'Middle third', 'High third'], value: (m, pp) => pp[2 + TRAITS.indexOf(gene)] / 100,
    legend: 'Genes: each person stands on the islet of their gene, cut at the founders\' thirds. Genes do not change in a life, so no one crosses: islets grow by births (+) and shrink by deaths (−).' },
  education: { chip: 'Education', q: 'Who studied, and does it pass on?', person: true,
    names: ['No school', 'Basic', 'Advanced'], value: m => m[3],
    legend: 'Education: each adult (18 and over) stands on the islet of the education they finished. Young people arrive (+) at 18, most with their level already set; only a few cross later, from basic to advanced (about 2 a year in the whole village).' },
  age: { chip: 'Age', q: 'How old is the village?', person: true,
    names: ['Children', 'Working age', 'Retired'], value: (m, pp, age) => age,
    legend: 'Age: children under 18, working age 18 to 64, retired from 65 (config/app.yaml). Everyone walks one way: the bridges only carry birthdays; babies arrive (+), the dead leave (−).' },
  family: { chip: 'Family', q: 'Who has children, and how many?', person: true,
    names: ['No child', '1 or 2', '3 and more'], value: m => m[4],
    legend: 'Family: each adult stands on the islet of their living children. A birth walks a parent right (→), a child\'s death walks them back (←); young people arrive (+) at 18.' },
  wage: { chip: 'Wage', q: 'Who earns what, and does it climb?', person: true,
    names: ['Low wage', 'Middle wage', 'High wage'], value: m => m[5] / 100,
    legend: 'Wage: each person of working age (18 to 64) stands on the islet of their wage of the year, cut at the founders\' thirds (so the islets show growth, not only rank). They arrive at 18 (+), leave at 65 or death (−).' },
};
const VILLAGE_LEGEND = 'Each home is a real household (one in ' + D.every + '): its look is its wealth per head against that year\'s median (ruin under ¼, shack under ½, house, nice house from 2×, manor from 3×); smoke = everyone ate enough all year. Each peg is a member: colour = happiness H (red low, green high), a slumped peg is unhappy (H under 0.6), a bread bubble = short of food, pale and pulsing = hungry.';
const MOODS = { money: ['dry', 'plain', 'lush'], happiness: ['dry', 'plain', 'lush'], hunger: ['lush', 'plain', 'dry'], wage: ['dry', 'plain', 'lush'] };
let lens = 'village', gene = 'D';
const cond = r => r < 0.25 ? 0 : r < 0.5 ? 1 : r < 2 ? 2 : r < 3 ? 3 : 4;
const CONDS = ['a ruin', 'a shack', 'a house', 'a nice house', 'a manor'];

/* ---------------- stable spots: a forward pass with a free list ---------------- */
/** perYear[y] = [[key, class], ...] → {at: [Map key → [class, slot]], N: slots used per class}. */
function assign(perYear) {
  const now = new Map(), free = [[], [], []], top = [0, 0, 0], at = [], used = [];
  const take = c => { if (free[c].length) { free[c].sort((a, b) => a - b); return free[c].shift(); } return top[c]++; };
  for (const rows of perYear) {
    const here = new Map(rows);
    for (const [k, [c, i]] of now) if (here.get(k) !== c) { free[c].push(i); now.delete(k); }
    for (const [k, c] of rows) if (!now.has(k)) now.set(k, [c, take(c)]);
    at.push(new Map(now));
    const u = [6, 6, 6]; for (const [c, i] of now.values()) u[c] = Math.max(u[c], i + 1); used.push(u);
  }
  return { at, used };   // used[y][c]: the slots in use on islet c in year y (the spiral is spread over them)
}
const plans = {};
function plan(name) {
  const key = name === 'genes' ? 'genes_' + gene : name, L = LENSES[name];
  if (plans[key]) return plans[key];
  if (!L.person) return plans[key] = assign(D.years.map(Y => Y.households.map(h => [h[0], name === 'village' ? 0 : L.of(h)])));
  const { cuts, ages: [lo, hi] } = D.lenses[name === 'genes' ? 'gene_' + gene : name];
  return plans[key] = assign(D.years.map(Y => Y.households.flatMap(h => h[3].flatMap(m => {
    const pp = D.people[m[0]], age = Y.year - pp[1];
    if ((lo != null && age < lo) || (hi != null && age >= hi)) return [];
    const v = L.value(m, pp, age);
    return [['p' + m[0], v < cuts[0] ? 0 : v >= cuts[1] ? 2 : 1]];
  }))));
}

/* ---------------- the stage ---------------- */
const sun = (i, N) => { const a = i * 2.39996, d = Math.sqrt((i + 0.5) / N); return [d * Math.cos(a), d * Math.sin(a)]; };
const CY = 106;
let yi = 0, playing = false, acc = 0;
const isl = [0, 1, 2].map(() => ({ cx: 160, r: 40, tcx: 160, tr: 40 }));
const ents = new Map();
const tipEl = $('tip');

function layout() {                       // the islets' target sizes: radius ∝ √share of the whole population
  if (lens === 'village') return;
  const n = D.lenses[lensName()].rows[yi].n, tot = n.reduce((a, b) => a + b, 0) || 1;
  const r = n.map(v => 16 + 44 * Math.sqrt(v / tot)), gap = 15, w = 2 * (r[0] + r[1] + r[2]) + 2 * gap;
  let x = 164 - w / 2;
  r.forEach((ri, c) => { isl[c].tr = ri; isl[c].tcx = x + ri; x += 2 * ri + gap; });
}
const lensName = () => lens === 'genes' ? 'gene_' + gene : lens;

function spotOf(c, i, N, g) {             // a slot's place on its island (g = the island's grass)
  const [u, v] = sun(i, N);
  return [g.cx + u * g.rx * 0.9, g.cy + (v * 0.72 + 0.2) * g.ry];
}
function bridgeEnds(j) {                  // the bridge between islet j and j + 1
  const a = isl[j], b = isl[j + 1];
  return [a.cx + a.r * 0.9, b.cx - b.r * 0.9];
}

function stepEnts(s, dt, places) {
  for (const [k, e] of ents) {
    const p = places.get(k);
    if (!p) { ents.delete(k); continue; }
    let goal = e.path.length ? e.path[0] : null;
    let tx, ty;
    if (goal != null) { const [x0, x1] = bridgeEnds(goal.j); tx = goal.end ? (goal.up ? x1 : x0) : (goal.up ? x0 : x1); ty = CY - 1; }
    else [tx, ty] = p.xy;
    const dx = tx - e.x, dy = ty - e.y, d = Math.hypot(dx, dy);
    if (s.reduced) { e.x = p.xy[0]; e.y = p.xy[1]; e.path = []; continue; }
    const step = Math.min(d, Math.max(50, d * 5) * dt);
    if (d > 0.01) { e.x += dx / d * step; e.y += dy / d * step; }
    if (goal != null && d < 1) e.path.shift();
  }
}

function onYear() {                       // a new year (or a new lens): every entity gets its place and maybe a path
  layout();
  const P = plan(lens), at = P.at[yi];
  for (const [k, [c]] of at) {
    const e = ents.get(k);
    if (!e) {
      const hhOf = typeof k === 'string' ? householdOf(+k.slice(1)) : null;
      const from = hhOf != null && ents.get(hhOf);
      ents.set(k, { x: from ? from.x : null, y: from ? from.y : null, c, path: [] });
      continue;
    }
    if (lens !== 'village' && e.c != null && e.c !== c && e.lens === lens) {
      const up = c > e.c, path = [];
      for (let j = up ? e.c : e.c - 1; up ? j < c : j >= c; j += up ? 1 : -1) path.push({ j, up }, { j, up, end: true });
      e.path = path;
    }
    e.c = c;
  }
  for (const e of ents.values()) e.lens = lens;
  for (const k of [...ents.keys()]) if (!at.has(k)) ents.delete(k);
  writeText();
}
const hhIndex = new Map();
function householdOf(id) { return hhIndex.get(id); }

function onFrame(s, dt) {
  const c = s.ctx, t = toy.tokens();
  if (playing) { acc += dt * 10; while (acc >= 1) { acc -= 1; if (yi < D.years.length - 1) setYear(yi + 1); else { stop(); break; } } }
  toy.sea(c, 320, 200, s.t);
  const vf = s.reduced ? 1 : Math.min(1, dt * 5), want = pinned ? [0.72, 2, 30] : [1, 0, 0];
  view.k += (want[0] - view.k) * vf; view.x += (want[1] - view.x) * vf; view.y += (want[2] - view.y) * vf;
  c.translate(view.x, view.y); c.scale(view.k, view.k);
  const mouse = s.mouse && { x: (s.mouse.x - view.x) / view.k, y: (s.mouse.y - view.y) / view.k };
  const Y = D.years[yi], P = plan(lens), at = P.at[yi];
  hhIndex.clear(); for (const h of Y.households) for (const p of h[3]) hhIndex.set(p[0], h[0]);
  const places = new Map(), hits = [];
  if (lens === 'village') {
    const g = toy.island(c, 168, 100, 134, { side: 7 });
    [[-0.93, -0.1], [0.92, -0.25], [-0.55, -0.82], [0.6, 0.8], [-0.2, 0.95]].forEach(([u, v], i) =>
      toy.tree(c, g.cx + u * g.rx, g.cy + v * g.ry, 1.3, toy.bob(s.t, i, 0.4, 5)));
    for (const [k, [cl, i]] of at) places.set(k, { xy: spotOf(0, i, P.used[yi][0], g), k: 1.55 });
  } else {
    for (const I of isl) { const f = s.reduced ? 1 : Math.min(1, dt * 6); I.cx += (I.tcx - I.cx) * f; I.r += (I.tr - I.r) * f; }
    const gs = isl.map((I, k) => { const g = toy.island(c, I.cx, CY, I.r, { side: 5 }); decor(c, s, g, (MOODS[lens] || [])[k] || 'plain', k); return g; });
    for (let j = 0; j < 2; j++) bridge(c, ...bridgeEnds(j), CY - 0.5);
    const counts = [0, 0, 0]; for (const [, [cl]] of at) counts[cl]++;
    for (const [k, [cl, i]] of at) {
      const g = gs[cl], room = Math.sqrt(Math.PI * g.rx * g.ry / Math.max(1, counts[cl]));
      places.set(k, { xy: spotOf(cl, i, P.used[yi][cl], g), k: Math.max(0.7, Math.min(1.5, room / 10)) });
    }
  }
  for (const [k, p] of places) { const e = ents.get(k); if (e && e.x == null) { e.x = p.xy[0]; e.y = p.xy[1]; } }
  stepEnts(s, dt, places);

  /* draw back to front */
  const byKey = new Map(Y.households.map(h => [h[0], h]));
  const order = [...ents.entries()].sort((a, b) => a[1].y - b[1].y);
  for (const [k, e] of order) {
    const k2 = places.get(k).k;
    if (typeof k === 'string') {                         // a person (genes lens)
      const id = +k.slice(1), h = byKey.get(hhIndex.get(id)), m = h && h[3].find(p => p[0] === id);
      if (!m) continue;
      drawPeg(c, s, e.x, e.y, id, m, Math.min(k2, 1.1), Y.year);
      hits.push({ id, x: e.x, y: e.y - 3 * k2, r: 3.2 * k2, html: () => personTip(id, m, Y.year) });
      continue;
    }
    const h = byKey.get(k); if (!h) continue;
    c.save(); c.translate(e.x, e.y); c.scale(k2, k2);
    toy.home(c, 0, 0, cond(h[1]), { smoke: !!h[2], t: s.t + k * 0.37 });
    c.restore();
    const n = h[3].length;
    h[3].forEach((m, j) => drawPeg(c, s, e.x + (j - (n - 1) / 2) * 2.5 * k2 + 0.4 * k2, e.y + 2.6 * k2, m[0], m, k2 * 0.8, Y.year));
    const eldest = h[3].reduce((a, m) => D.people[m[0]][1] < D.people[a[0]][1] ? m : a)[0];   // a home: follow its eldest
    hits.push({ id: eldest, x: e.x, y: e.y - 2 * k2, r: 5.5 * k2, html: () => homeTip(h, Y.year) });
  }
  if (pinned) follow(c, s, t, at);
  if (lens !== 'village') signs(c, t);

  /* the hand: the nearest home or person under the mouse */
  let best = null, bd = 1e9;
  if (mouse) for (const h of hits) { const d = Math.hypot(mouse.x - h.x, mouse.y - h.y); if (d < h.r && d < bd) { bd = d; best = h; } }
  toy.tip(tipEl, s.mouse, best && best.html() + '<br><i>click to follow</i>');
  s.ctx.canvas.style.cursor = best ? 'pointer' : '';
  under = best;
}

/* ---------------- follow one person (pattern: the hand picks one, the world keeps its trail) ---------------- */
let pinned = null, under = null, trail = [];
const view = { k: 1, x: 0, y: 0 };
function keyOf(id) { return LENSES[lens].person ? 'p' + id : hhIndex.get(id); }
function follow(c, s, t, at) {
  const k = keyOf(pinned.id), e = k != null && at.has(k) && ents.get(k);
  if (e && e.x != null) {
    const last = trail[trail.length - 1];
    if (!last || Math.hypot(last[0] - e.x, last[1] - e.y) > 1.2) { trail.push([e.x, e.y]); if (trail.length > 600) trail.shift(); }
  }
  if (trail.length > 1) {
    c.save(); c.strokeStyle = t.coral; c.globalAlpha = 0.9; c.lineWidth = 1; c.setLineDash([1.8, 1.2]); c.lineCap = 'round';
    c.beginPath(); trail.forEach(([x, y], i) => i ? c.lineTo(x, y + 0.6) : c.moveTo(x, y + 0.6)); c.stroke(); c.restore();
  }
  if (e && e.x != null) {
    toy.ring(c, e.x, e.y + 0.6, 5.5, { ry: 2.4, selected: true, width: 0.8 });
    toy.flag(c, e.x + 3, e.y - 9, t.coral, { k: 0.8, t: s.t });
  } else if (trail.length) {                                     // gone: a grave where the trail ends, if they died
    const end = D.people[pinned.id].at(-1), [x, y] = trail[trail.length - 1];
    if (end >= 0 && D.years[yi].year > end) toy.grave(c, x, y + 1, 1.1);
  }
}
function pickAt(hit) {
  if (!hit) { pinned = null; trail = []; story(); return; }
  pinned = { id: hit.id }; trail = []; story();
}
/** The person's life, year by year, from the sample: households, crossings in this lens, children, hunger, death. */
function lifeOf(id) {
  const pp = D.people[id], out = [], P = plan(lens), L = LENSES[lens];
  let hh = null, cl = null, kids = null, short = false, seen = false, gone = null;
  D.years.forEach((Y, y) => {
    let row = null, h0 = null;
    for (const h of Y.households) { const m = h[3].find(m => m[0] === id); if (m) { row = m; h0 = h; break; } }
    if (!row) { if (seen && gone == null) gone = Y.year; return; }
    if (gone != null) { out.push([gone, 'left the followed households for a while']); gone = null; }
    const age = Y.year - pp[1];
    if (!seen) out.push([Y.year, Y.year === D.years[0].year ? `a founder, ${age} years old` : age <= 1 ? 'born' : `joins household ${h0[0]}, ${age} years old`]);
    else if (h0[0] !== hh) out.push([Y.year, `moved to household ${h0[0]}, ${age} years old`]);
    const a = P.at[y].get(L.person ? 'p' + id : h0[0]);
    const c2 = a ? a[0] : null;
    if (lens !== 'village' && c2 != null && c2 !== cl) out.push([Y.year, `${cl == null ? 'stands on' : 'crosses to'} ${L.names[c2]}`]);
    if (kids != null && row[4] !== kids) out.push([Y.year, `living children ${kids} → ${row[4]}`]);
    if (row[2] > 0 && !short) out.push([Y.year, 'goes short of food']);
    short = row[2] > 0; seen = true; hh = h0[0]; cl = c2; kids = row[4];
  });
  const end = pp[pp.length - 1];
  if (end >= 0) out.push([end, `last year alive, at ${end - pp[1]}`]);
  else if (gone != null) out.push([gone, 'moved out of the followed households (alive at the end)']);
  return out;
}
function story() {
  const el = $('story'), wrap = el.parentElement;
  if (!pinned) { el.classList.remove('open'); wrap.classList.remove('has-sheet'); return; }
  const id = pinned.id, pp = D.people[id], year = D.years[yi].year, life = lifeOf(id);
  const now = life.filter(([y]) => y <= year), next = life.find(([y]) => y > year);
  el.innerHTML = `<button class="mini x" id="unpin">Stop following</button>
    <small>Following one person · ${LENSES[lens].chip}</small>
    <p class="claim">${pp[0] ? 'A woman' : 'A man'} born in year ${pp[1]}</p>` +
    now.map(([y, w]) => `<p><b>${y}</b> · ${w}</p>`).join('') +
    (next ? `<p class="note">Press Play to see what comes next.</p>` : '');
  el.classList.add('open'); wrap.classList.add('has-sheet');
  $('unpin').onclick = () => pickAt(null);
}

/* ---------------- an islet's character: dry and bare, plain, or lush (mockup; toy.js if approved) ---------------- */
function decor(c, s, g, mood, k) {
  const t = toy.tokens(), rim = (a, f = 0.93) => [g.cx + Math.cos(a) * g.rx * f, g.cy + Math.sin(a) * g.ry * f];
  if (mood === 'dry') {
    c.save(); c.globalAlpha = 0.55;
    [[-0.45, -0.3, 0.42], [0.35, 0.25, 0.36], [0.1, -0.5, 0.25]].forEach(([u, v, r]) => toy.ellipse(c, g.cx + u * g.rx, g.cy + v * g.ry, g.rx * r, g.ry * r * 0.8, t.sand));
    c.restore();
    c.strokeStyle = t.earthDark; c.lineWidth = 0.25;                                       // cracks in the earth
    [[-0.5, -0.2], [0.4, 0.3]].forEach(([u, v]) => { const x = g.cx + u * g.rx, y = g.cy + v * g.ry; c.beginPath(); c.moveTo(x - 2, y); c.lineTo(x, y + 0.6); c.lineTo(x + 1.6, y - 0.3); c.moveTo(x, y + 0.6); c.lineTo(x + 0.4, y + 1.6); c.stroke(); });
    [3.6, 5.6].forEach((a, i) => { const [x, y] = rim(a); bareTree(c, x, y, 1 + i * 0.15, t); });
    [2.4, 0.5, 4.4].forEach(a => { const [x, y] = rim(a, 0.88); toy.ellipse(c, x, y, 1.6, 1, t.stoneShade); toy.ellipse(c, x - 0.2, y - 0.3, 1.4, 0.8, t.stone); });
  } else if (mood === 'lush') {
    [[-0.4, -0.3, 0.38], [0.4, 0.3, 0.3]].forEach(([u, v, r]) => toy.ellipse(c, g.cx + u * g.rx, g.cy + v * g.ry, g.rx * r, g.ry * r * 0.8, t.grass3));
    [3.4, 4.3, 5.2, 6.0].forEach((a, i) => { const [x, y] = rim(a); toy.tree(c, x, y, 1.05 + (i % 2) * 0.2, toy.bob(s.t, i + k, 0.35, 5)); });
    for (let i = 0; i < 9; i++) { const [x, y] = rim(0.3 + i * 0.33, 0.82 + (i % 3) * 0.05); toy.ellipse(c, x, y, 0.5, 0.5, [t.love, t.money, t.sun][i % 3]); }
  } else {
    [3.7, 5.5].forEach((a, i) => { const [x, y] = rim(a); toy.tree(c, x, y, 1.05, toy.bob(s.t, i + k, 0.35, 5)); });
  }
}
function bareTree(c, x, y, k, t) {                                                       // a dry tree: trunk, bare branches, a few autumn leaves
  toy.shadow(c, x + 0.6, y, 2 * k, 0.8 * k, 0.14);
  c.strokeStyle = t.trunk; c.lineCap = 'round'; c.lineWidth = 0.9 * k; c.beginPath(); c.moveTo(x, y); c.lineTo(x, y - 4 * k); c.stroke();
  c.lineWidth = 0.45 * k; c.beginPath();
  c.moveTo(x, y - 2.6 * k); c.lineTo(x - 1.8 * k, y - 4.4 * k); c.moveTo(x, y - 3.3 * k); c.lineTo(x + 1.6 * k, y - 5 * k); c.moveTo(x, y - 4 * k); c.lineTo(x - 0.3 * k, y - 5.6 * k); c.stroke();
  [[-1.8, -4.4], [1.6, -5]].forEach(([dx, dy]) => toy.ellipse(c, x + dx * k, y + dy * k, 0.55 * k, 0.4 * k, t.wood));
}

function drawPeg(c, s, x, y, id, m, k, year) {
  const pp = D.people[id], age = year - pp[1], H = m[1] / 100, hun = m[2];
  const happy = H >= 0.75 && !s.reduced, ph = (id * 0.618) % 1 * 6.28;
  const lift = happy && Math.sin(s.t * 0.9 + ph) > 0.8 ? toy.hop(s.t, ph, 1.2) * k : 0;
  toy.peg(c, x, y, { color: toy.happyColor(H), sex: pp[0], child: age < 16, old: age >= 60, k,
    slump: H < 0.6 ? Math.min(1, (0.6 - H) / 0.3) : 0, need: hun >= 100 ? 2 : hun > 0 ? 1 : 0, t: s.t + ph, lift });
}

/* ---------------- bridges (mockup only; toy.bridge if approved) ---------------- */
function bridge(c, x0, x1, y) {
  const t = toy.tokens(), sag = 1.6, n = Math.max(3, Math.floor((x1 - x0) / 1.7));
  const at = f => y + Math.sin(Math.PI * f) * sag;
  for (let i = 0; i <= n; i++) {
    const f = i / n, x = x0 + (x1 - x0) * f;
    c.fillStyle = i % 2 ? t.woodLight : t.wood; c.fillRect(x - 0.6, at(f) - 1.3, 1.2, 2.6);
  }
  c.strokeStyle = t.woodDark; c.lineWidth = 0.3;
  for (const dy of [-2.8, 1.6]) { c.beginPath(); c.moveTo(x0, y + dy - 1.2); c.quadraticCurveTo((x0 + x1) / 2, y + dy + sag * 2, x1, y + dy - 1.2); c.stroke(); }
  c.fillStyle = t.woodDark; for (const x of [x0, x1]) { c.fillRect(x - 0.3, y - 4.2, 0.6, 4.2); c.fillRect(x - 0.3, y + 0.4, 0.6, 2.6); }
}

/* ---------------- the islets' signs and the bridges' counts ---------------- */
function signs(c, t) {
  const L = LENSES[lens], row = D.lenses[lensName()].rows[yi], tot = row.n.reduce((a, b) => a + b, 0) || 1;
  isl.forEach((I, k) => {
    const top = CY - I.r * 0.55 - 6;
    const line2 = L.person ? `${Math.round(row.n[k] / tot * 100)} % · +${row.in[k]} −${row.out[k]}` : `${Math.round(row.n[k] / tot * 100)} % · ${row.n[k]} people`;
    pill(c, I.cx, top - 8, [L.names[k], line2], t);
  });
  const m = row.moves;
  if (L.still) return;
  const up = [m[0][1] + m[0][2], m[0][2] + m[1][2]], down = [m[1][0] + m[2][0], m[2][1] + m[2][0]];
  for (let j = 0; j < 2; j++) {
    const [x0, x1] = bridgeEnds(j), x = (x0 + x1) / 2;
    pill(c, x, CY + 9, [`→ ${up[j]}`, `← ${down[j]}`], t, 3);
  }
}
function pill(c, x, y, lines, t, size = 3.4) {
  c.font = `600 ${size}px ${t.font}`;
  const w = Math.max(...lines.map(l => c.measureText(l).width)) + 4, h = lines.length * (size + 1) + 2;
  toy.card(c, x - w / 2, y - size - 0.6, w, h, { r: 1.4, lipH: 0.6 });
  lines.forEach((l, i) => toy.label(c, l, x, y + i * (size + 1), { size, weight: i ? 500 : 600, color: i ? t.inkSoft : t.ink, align: 'center' }));
}

/* ---------------- tooltips ---------------- */
const who = (id, year) => { const p = D.people[id], a = year - p[1]; return `${a < 16 ? (p[0] ? 'girl' : 'boy') : p[0] ? 'woman' : 'man'}, ${a}`; };
function homeTip(h, year) {
  const rows = h[3].map(m => `${who(m[0], year)}: H ${(m[1] / 100).toFixed(2)}${m[2] > 0 ? ` · hunger ${(m[2] / 1000).toFixed(2)}` : ''}`).join('<br>');
  return `<b>Household ${h[0]}</b><br>wealth ${h[1].toFixed(2)}× the median: ${CONDS[cond(h[1])]}<br>${h[2] ? 'smoke: everyone ate enough' : 'no smoke: someone went short'}<br>${rows}`;
}
function personTip(id, m, year) {
  const p = D.people[id], gi = TRAITS.indexOf(gene);
  const what = { genes: `${NAMES[gene]} (${gene}) ${(p[2 + gi] / 100).toFixed(2)}`, education: ['no school', 'basic education', 'advanced education'][m[3]],
    age: `born in year ${p[1]}`, family: `${m[4]} living ${m[4] === 1 ? 'child' : 'children'}`, wage: `wage ${(m[5] / 100).toFixed(2)}` }[lens];
  return `<b>${who(id, year)}</b><br>${what}<br>H ${(m[1] / 100).toFixed(2)}${m[2] > 0 ? ` · hunger ${(m[2] / 1000).toFixed(2)}` : ''}`;
}

/* ---------------- text, chips, time ---------------- */
function writeText() {
  const Y = D.years[yi], L = LENSES[lens];
  $('ctx').textContent = `${D.run} · year ${Y.year}`;
  $('q').textContent = lens === 'genes' ? `Which genes spread? Here: ${NAMES[gene]} (${gene}).` : L.q;
  $('tyear').textContent = `Year ${Y.year}`;
  const np = Y.households.reduce((a, h) => a + h[3].length, 0);
  if (lens === 'village') $('tsay').textContent = `${Y.households.length} households of the sample, ${np} people`;
  else {
    const n = D.lenses[lensName()].rows[yi].n, tot = n.reduce((a, b) => a + b, 0) || 1;
    $('tsay').textContent = `all ${tot} people: ` + n.map((v, k) => `${Math.round(v / tot * 100)} % ${L.names[k].toLowerCase()}`).join(' · ');
  }
  $('legend').textContent = VILLAGE_LEGEND + (lens === 'village' ? '' : ' ' + L.legend + (L.still ? '' : ' A bridge counts everyone (not only the sample) who crossed it since last year: → toward the right islet, ← back.'));
}
function setYear(i) { yi = i; $('trange').value = i; onYear(); if (pinned) story(); }
function stop() { playing = false; $('tplay').textContent = '▶ Play'; }
$('tplay').onclick = () => { if (playing) return stop(); if (yi >= D.years.length - 1) setYear(0); playing = true; acc = 0; $('tplay').textContent = '❚❚ Pause'; };
const tr = $('trange'); tr.max = D.years.length - 1; tr.oninput = () => { stop(); setYear(+tr.value); }; toy.rider(tr);

function chips(el, items, on, pick) {
  el.replaceChildren(...items.map(([k, text]) => {
    const b = document.createElement('button'); b.className = 'chip' + (k === on ? ' on' : ''); b.textContent = text;
    b.onclick = () => { pick(k); [...el.children].forEach(x => x.classList.toggle('on', x === b)); }; return b;
  }));
}
chips($('lenses'), Object.entries(LENSES).map(([k, L]) => [k, L.chip]), lens, k => { lens = k; trail = []; $('genes').classList.toggle('hide', k !== 'genes'); onYear(); if (pinned) story(); });
chips($('genes'), TRAITS.map(g => [g, `${NAMES[g]} ${g}`]), gene, g => { gene = g; trail = []; onYear(); if (pinned) story(); });

$('runname').textContent = D.run; $('every').textContent = D.every;
toy.stage($('stage'), { onFrame, onClick: () => pickAt(under) });
setYear(0);
