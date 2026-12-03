// Proposal B2: the world is the page. Exploration only, all data INVENTED.
// One stage, six chapter scenes; sheets open from the objects you click.
// Objects that toy.js does not have yet (half-built house, sign post, well, roots, need bubbles,
// fishing rod, branch) are drawn here from tokens; the ones the owner keeps get promoted to toy.js.
import * as toy from '../../lib/toy.js';
import * as kit from '../reference/mockup-kit.js';

const $ = id => document.getElementById(id), T = () => toy.tokens(), lerp = toy.lerp;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
function rng(seed) { let s = seed; return () => (s = s * 16807 % 2147483647) / 2147483647; }
const r = rng(5);
const FIRST = ['Hugo', 'Ada', 'Lena', 'Milo', 'Nora', 'Otto', 'Iris', 'Emil', 'Zoe', 'Karl', 'Maya', 'Leo', 'Anna', 'Paul', 'Rosa', 'Theo'];
const SUR = ['Varga', 'Lind', 'Moreau', 'Okafor', 'Brandt', 'Sato', 'Rossi', 'Novak'];
const CLASSES = ['bottom', 'lower middle', 'middle', 'upper middle', 'top'];

/* ---------------- the world (one island, shared by every chapter) ---------------- */
const CX = 160, CY = 104, IR = 140, RX = 106, RY = 52;
const BAKERY = { x: 128, y: 97 }, SCHOOL = { x: 196, y: 84 }, WELL = { x: 160, y: 112 };
const far = (x, y, list, d) => list.every(h => Math.hypot(h.x - x, (h.y - y) * 1.9) > d);
const spot = () => { const a = r() * 6.283, d = Math.sqrt(r()); return { x: CX + Math.cos(a) * RX * d, y: CY + Math.sin(a) * RY * d }; };
const houses = [];
for (let guard = 0; houses.length < 14 && guard < 4000; guard++) { const p = spot(); if (p.x > 203 && p.y > 108) continue;
  if (far(p.x, p.y, [...houses, BAKERY, SCHOOL, WELL], 19)) houses.push({ ...p, w: r(), born: houses.length / 14 * 0.7, i: houses.length }); }
const manor = houses.reduce((a, b) => (b.w > a.w ? b : a)); manor.born = 0; manor.w = 1;
const sizeOf = (h, f) => (h === manor && f > 0.2) || h.w > 1 - 0.2 * f ? 2 : h.w < 0.6 * f ? 0 : 1;
const trees = []; for (let g = 0; trees.length < 9 && g < 2000; g++) { const p = spot(); if (far(p.x, p.y, [...houses, BAKERY, SCHOOL, WELL, ...trees], 11) && !(p.x > 203 && p.y > 108)) trees.push({ ...p, ph: r() * 6, k: 1.5 + r() * 0.6, shake: 0 }); }
const graves = Array.from({ length: 20 }, (_, i) => ({ x: 212 + (i % 4) * 7 + Math.floor(i / 4) * 1.5, y: 116 + Math.floor(i / 4) * 5.4 }));
const pegs = Array.from({ length: 28 }, (_, i) => { const home = houses[i % houses.length], age = Math.floor(r() * 80), fam = home.i % 8;
  return { i, home, fam, x: home.x + r() * 8 - 4, y: home.y + 3 + r() * 3, tx: home.x, ty: home.y + 4, sex: +[1, 2, 4, 6, 8, 10, 12, 14].includes(i % 16), age, child: age < 14, old: age > 60, sp: 2 + r() * 2.5, lift: 0, ph: r() * 6,
    name: FIRST[i % 16] + ' ' + SUR[fam], born: 300 - age, cls: Math.floor(home.w * 4.99), kids: age > 25 ? Math.floor(r() * 4) : 0,
    need: { hunger: r() * 0.9, fatigue: r() * 0.9, love: r() * 0.9 }, H: 0.3 + r() * 0.6 }; });
const NEEDS = [['hunger', 'food'], ['fatigue', 'school'], ['love', 'love']];
const worst = p => NEEDS.reduce((a, b) => (p.need[b[0]] > p.need[a[0]] ? b : a));

/* chapter 2: the worlds on the sea */
const worlds = [
  { n: 'default', x: 58, y: 100, seeds: [1, 1, 1], gini: '0.48 ± 0.02', cur: true },
  { n: 'τ = 0.1', x: 182, y: 46, seeds: [1, 1, 1], gini: '0.52 ± 0.03' },
  { n: 'τ = 0.3', x: 262, y: 88, seeds: [1, 1, 1], gini: '0.44 ± 0.02' },
  { n: 'τ = 0.5', x: 134, y: 152, seeds: [1, 0.4, 0.08], gini: 'not known yet' },
  { n: 'empty plot', x: 232, y: 150, plot: true, seeds: [] }];
const SEEDS = [42, 7, 11], running = () => worlds.flatMap(w => w.seeds).filter(p => p < 1).length;

/* chapter 1: the notion huts */
const TOPIC_COL = t => ({ Money: t.money, Body: t.food, Mind: t.happy[3], Family: t.love, Learning: t.school, Genes: t.inkMuted });
const huts = []; kit.NOTIONS.forEach(([topic, list], ti) => { const a = -1.25 + ti * 0.92, c = { x: CX + Math.cos(a) * RX * 0.68, y: CY + Math.sin(a) * RY * 0.82 };
  list.forEach((n, j) => huts.push({ n, topic, x: c.x + (j % 2) * 19 - 9 + (j > 1 ? 5 : 0), y: c.y + Math.floor(j / 2) * 13 - 5, c })); });
const hut = n => huts.find(h => h.n.startsWith(n));
const edges = [['Hunger', 'Mortality'], ['Food price', 'Hunger'], ['Wage', 'Money value'], ['Money value', 'Hunger'], ['Work effort', 'Wage'], ['Skill', 'Wage'], ['School', 'Skill'], ['Fatigue', 'Work effort'],
  ['Money value', 'Happiness'], ['Comfort', 'Happiness'], ['Love', 'Children'], ['Children', 'Gifts'], ['Mortality', 'Gifts'], ['Genome', 'Work effort'], ['Genome', 'Love'], ['Security', 'Happiness'], ['Mortality', 'Food price']]
  .map(([a, b]) => [hut(a), hut(b)]);

/* chapter 5: the findings, planted where they live */
const findings = [
  { at: manor, dx: 9, v: 'supported', cls: 'ok', col: 'work', claim: 'Where you are born still shows two generations later.', effect: 'Rank correlation parent to child 0.41; memory of about 2.3 generations. Seeds: ±0.04.', why: 'hypothesis 5 of the analysis plan',
    chart: { title: "Child's rank by parent's rank", fn: f => 0.3 + 0.41 * f, band: () => 0.04, color: 'money', xl: ['poorest parents', 'richest'], fmt: (f, v) => `child ends at ${Math.round(v * 100)} %` } },
  { at: WELL, dx: 8, v: 'supported', cls: 'ok', col: 'work', claim: 'Patience spread: the patience gene rose well outside what chance alone gives.', effect: '+0.9 standard deviations in 300 years, 3.1 times the drift band. Same sign in 3 seeds of 3.', why: 'largest gene shift against drift in this run',
    chart: { title: 'Mean patience gene and its drift band', fn: f => 0.5 + 0.34 * f * f, band: f => 0.07 * Math.sqrt(f), color: 'inkMuted', xl: ['year 0', '300'], fmt: f => `year ${Math.round(f * 300)}` } },
  { at: houses[3], dx: 8, v: 'refuted', cls: 'no', col: 'danger', claim: 'Richer couples do not have more surviving children.', effect: 'Flat within the seed spread above the second fifth. Caveat: the bottom fifth does have fewer.', why: 'prediction C5.2 of the model',
    chart: { title: "Surviving children by parents' wealth", fn: f => 0.5 * (1 - Math.exp(-f * 9)) + 0.05, band: () => 0.06, color: 'love', xl: ['poorest', 'richest'], fmt: (f, v) => `${(v * 4).toFixed(1)} children` } },
  { at: SCHOOL, dx: 9, v: 'not testable yet', cls: '', col: 'stoneShade', claim: 'School pays back within one generation.', effect: 'Too few diplomas after the burn-in (38 people) to compare. A world with cheaper school would decide it.', why: 'hypothesis 7 of the analysis plan' }];

/* chapter 3: what each place tells */
const POP = f => 0.25 + 0.6 / (1 + Math.exp(-(f - 0.35) * 10)), GINI = f => 0.3 + 0.45 * (1 - Math.exp(-f * 3.2));
const places = {
  bakery: { title: 'The bakery', topic: 'food', text: 'Bread gets dearer as the island fills up; when it is too dear, people stop having children. That is the ceiling of this world.',
    chart: { title: 'Price of a loaf', fn: f => 0.2 + 0.55 / (1 + Math.exp(-(f - 0.42) * 12)), color: 'food', fmt: (f, v) => `year ${Math.round(f * 300)}: ${(v * 4).toFixed(1)} coins` } },
  manor: { title: 'The richest house', topic: 'money', text: 'Everybody started with the same house. The houses you see are drawn from the wealth shares of the year.',
    chart: { title: 'Inequality of wealth (Gini)', fn: GINI, band: () => 0.05, color: 'money', fmt: (f, v) => `year ${Math.round(f * 300)}: Gini ${(v * 0.8).toFixed(2)}` } },
  graves: { title: 'The graveyard', topic: 'stone-shade', text: 'One stone for the dead of each decade. Flowers grow on the graves of people whose line still lives on the island.',
    chart: { title: 'Mean age at death', fn: f => 0.45 + 0.3 * (1 - Math.exp(-f * 4)) - 0.08 * Math.exp(-((f - 0.45) ** 2) / 0.01), color: 'stoneShade', fmt: (f, v) => `year ${Math.round(f * 300)}: ${Math.round(v * 90)} years` } },
  well: { title: 'The village square', topic: 'love', text: 'How happy the adults are, on average. It dips when bread first gets dear, then people adjust what they hope for.',
    chart: { title: 'Mean happiness', fn: f => 0.62 - 0.22 * Math.exp(-((f - 0.4) ** 2) / 0.02) + 0.05 * f, color: 'love', fmt: (f, v) => `year ${Math.round(f * 300)}: H = ${v.toFixed(2)}` } },
  school: { title: 'The school', topic: 'school', text: 'Share of adults with a diploma. School costs years of wages, so it starts in the big houses.',
    chart: { title: 'Adults with a diploma', fn: f => 0.05 + 0.3 * f * f, color: 'school', fmt: (f, v) => `year ${Math.round(f * 300)}: ${Math.round(v * 100)} %` } } };

/* ---------------- drawing helpers (tokens only) ---------------- */
let ctx;
const at = (x, y, k, fn) => { ctx.save(); ctx.translate(x, y); ctx.scale(k, k); fn(); ctx.restore(); };
const poly = (pts, fill) => { ctx.fillStyle = fill; ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill(); };
function signPost(x, y, col) { const t = T(); ctx.fillStyle = t.woodDark; ctx.fillRect(x - 0.4, y - 9, 0.8, 9); toy.ellipse(ctx, x, y - 10, 2.6, 2.6, t.card); toy.ellipse(ctx, x, y - 10, 1.8, 1.8, col); }
function ring(x, y, rx) { const t = T(); ctx.strokeStyle = t.card; ctx.lineWidth = 0.9; ctx.setLineDash([2, 1.5]); ctx.beginPath(); ctx.ellipse(x, y - 1, rx, rx * 0.5, 0, 0, 7); ctx.stroke(); ctx.setLineDash([]); }
function well(x, y) { const t = T(); toy.shadow(ctx, x + 1, y + 1, 6, 2.6); toy.ellipse(ctx, x, y, 5, 2.6, t.stoneShade); toy.ellipse(ctx, x, y - 1.6, 5, 2.6, t.stone); toy.ellipse(ctx, x, y - 1.6, 3.4, 1.6, t.seaDeep); }
/** A house going up: walls rise with the progress p, scaffolding until the roof is on. */
function buildHouse(x, y, size, p) {
  if (p >= 1) return toy.house(ctx, x, y, size);
  const t = T(), w = [2.2, 3, 3.8][size], h = [2.2, 3, 3.6][size] * clamp(p, 0.12, 1);
  toy.shadow(ctx, x + 1, y - 0.6, w * 1.4, w * 0.6, 0.15);
  poly([[x - w, y - w / 2], [x, y], [x, y - h], [x - w, y - w / 2 - h]], t.wall); poly([[x, y], [x + w, y - w / 2], [x + w, y - w / 2 - h], [x, y - h]], t.wallShade);
  poly([[x - w, y - w / 2 - h], [x, y - h], [x + w, y - w / 2 - h], [x, y - w - h]], t.woodLight);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - w - 0.7, y - w / 2 - 6, 0.4, 6); ctx.fillRect(x + w + 0.4, y - w / 2 - 6, 0.4, 6); ctx.fillRect(x - w - 0.7, y - w / 2 - 4, 2 * w + 1.5, 0.35);
}
function bubbles(p, x, y, big) { const t = T(); NEEDS.forEach(([n, c], j) => { const bx = x + (j - 1) * (big ? 8 : 5), by = y - (j === 1 ? 4 : 0), rr = big ? 3.4 : 2;
  toy.ellipse(ctx, bx, by + 0.6, rr, rr, t.lip); toy.ellipse(ctx, bx, by, rr, rr, t.card);
  ctx.fillStyle = t[c]; ctx.beginPath(); ctx.moveTo(bx, by); ctx.arc(bx, by, rr - 0.7, -Math.PI / 2, -Math.PI / 2 + p.need[n] * 6.283); ctx.fill(); }); }
function fisher(x, y, s, fam) { const t = T(), b = toy.bob(s.t, x, 0.6, 2.5); toy.peg(ctx, x, y, { fam, k: 1.2 });
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.5; ctx.beginPath(); ctx.moveTo(x + 1, y - 4); ctx.lineTo(x + 10, y - 10); ctx.stroke();
  ctx.strokeStyle = t.inkMuted; ctx.lineWidth = 0.25; ctx.beginPath(); ctx.moveTo(x + 10, y - 10); ctx.lineTo(x + 10, y + 7 + b); ctx.stroke(); toy.ellipse(ctx, x + 10, y + 7 + b, 0.9, 0.9, t.coral); }

/* ---------------- state ---------------- */
let cur = 0, f = 0.6, touched = -99, picked = null, hover = null, cy = CY, ox = 0, openKey = null, hits = [], focusX = CX;
const yearEl = $('year'), sheet = $('sheet'), body = $('sheetbody'), tipE = document.createElement('div'); tipE.className = 'tip'; tipE.style.display = 'none'; document.body.append(tipE);
function open(key, build, wide) { openKey = key; focusX = hover ? hover.x : CX; sheet.parentElement.classList.add('has-sheet'); body.innerHTML = ''; build(body); sheet.classList.toggle('wide', !!wide); sheet.classList.add('open'); sheet.scrollTop = 0; }
function close() { openKey = null; picked = null; sheet.parentElement.classList.remove('has-sheet'); sheet.classList.remove('open'); }
$('close').onclick = close;
const head = (title, sub, col) => `<div class="section-title" style="margin-top:0;color:var(--${col || 'label'})">${sub}</div><div class="title">${title}</div>`;

function placeSheet(k) { const p = places[k]; open(k, el => { el.innerHTML = head(p.title, 'What this place tells', p.topic) + `<p>${p.text}</p><canvas class="board"></canvas><p>The peg on the curve stands at the year of the time bar. Drag the bar and it walks.</p>`;
  kit.chart(el.querySelector('canvas'), { ...p.chart, xl: ['year 0', '300'], x: () => f, fam: 2 }); }); }
function personSheet(p) { open('p' + p.i, el => { const bar = ([n, c]) => `<div class="stat"><small>${n}</small><b style="color:var(--${c})">${Math.round(p.need[n] * 100)} %</b></div>`;
  el.innerHTML = head(p.name, `The ${SUR[p.fam]} family`) + `<p>${p.name.split(' ')[0]} was born in year ${p.born} into the ${CLASSES[p.cls]} fifth. ${p.child ? 'Still a child, at home.' : p.kids ? `Raised ${p.kids} ${p.kids > 1 ? 'children' : 'child'}.` : 'No children so far.'}${p.old ? ' Now retired.' : ''}</p>
    <div class="section-title">What ${p.sex ? 'she' : 'he'} needs today</div><div class="stats">${NEEDS.map(bar).join('')}<div class="stat"><small>happiness</small><b>${p.H.toFixed(2)}</b></div></div>
    <p>The three bubbles over the head are these needs: the fuller the bubble, the stronger the need.</p>
    <div class="section-title">Under the island</div><p>The roots are ${p.name.split(' ')[0]}'s parents and grandparents. Pale heads have died. The rest of the ${SUR[p.fam]} family stays bright on the island; everybody else fades.</p>
    <canvas class="board"></canvas><p><button class="mini">Open the whole life</button> <button class="mini">Family river</button></p>`;
  kit.chart(el.querySelector('canvas'), { title: 'Wealth rank over the life', fn: x => clamp(0.2 + p.cls * 0.15 + 0.2 * Math.sin(x * 3 + p.i) * x + 0.1 * Math.sin(x * 9 + p.i * 2)), color: 'money', xl: ['birth', `age ${p.age}`], rest: 1, fam: p.fam, fmt: (x, v) => `age ${Math.round(x * p.age)}: richer than ${Math.round(v * 100)} %` }); }); }
function worldSheet(w) { open('w' + w.n, el => {
  if (w.plot) { el.innerHTML = head('An empty plot', 'A new world') + `<p>Change one rule, choose the seeds, and three houses go up here.</p>
      <div class="row"><span>Inheritance tax τ</span><b>0.7</b></div><div class="row"><span>Seeds</span><b>42, 7, 11</b></div><div class="row"><span>Years</span><b>300</b></div>
      <div class="readout">3 runs, about 18 minutes, 350 MB.</div><p style="margin-top:var(--sp-3)"><button class="pill" id="launch">Launch 3 runs</button></p>`;
    el.querySelector('#launch').onclick = () => { w.plot = false; w.n = 'τ = 0.7'; w.gini = 'not known yet'; w.seeds = [0, 0, 0]; worldSheet(w); }; return; }
  const row = (p, i) => `<div class="row"><span><b>seed ${SEEDS[i]}</b> ${p >= 1 ? '· finished · 118 MB' : `· year ${Math.round(p * 300)} of 300`}</span>${p >= 1 ? '<button class="mini">Open</button>' : '<button class="mini">Cancel</button>'}</div>`;
  el.innerHTML = head(w.n, w.cur ? 'The world you are in' : 'A world') + `<p>One house per seed. A house grows with the years already simulated; the roof goes on when the run is done. Builders with nothing left to do go fishing.</p>
    ${w.seeds.map(row).join('')}<div class="stats"><div class="stat"><small>Gini of wealth</small><b style="font-size:var(--fs-body)">${w.gini}</b></div><div class="stat"><small>disk</small><b style="font-size:var(--fs-body)">${w.seeds.filter(p => p >= 1).length * 118} MB</b></div></div>
    <p><button class="pill" data-go="3">Enter this world</button> <button class="mini danger">Move to trash</button></p>`; }); }
function hutSheet(h) { if (h.n === 'Mortality') return open('h' + h.n, el => kit.theory(el), true);
  open('h' + h.n, el => { el.innerHTML = head(h.n, 'A rule · ' + h.topic) + `<p>This hut holds the sheet of <b>${h.n}</b>: its equation, what each term means, its parameters and a workbench where a peg walks the curve.</p><p>The paths leaving the hut show what it feeds and what feeds it.</p><div class="readout">The mockup only draws one full sheet: click the hut with the flag (Mortality).</div>`; }); }
function findingSheet(g) { open('f' + g.claim, el => { el.innerHTML = `<span class="verdict ${g.cls}">${g.v}</span><p class="claim">${g.claim}</p>${g.chart ? '<canvas class="board"></canvas>' : ''}<p><b>Effect:</b> ${g.effect}</p><p><b>Why this flag:</b> ${g.why}.</p>${g.chart ? '' : '<p><button class="mini" data-go="2">Launch that world</button></p>'}`;
  if (g.chart) kit.chart(el.querySelector('canvas'), { ...g.chart, rest: 0.6 }); }); }

/* ---------------- scenes ---------------- */
function village(s, dt, o) {
  const t = T(), dy = cy - CY, items = [], fam = picked ? picked.fam : null, dimmed = p => fam != null && p.fam !== fam;
  toy.island(ctx, CX, cy + toy.bob(s.t, 0, 0.5), IR);
  // paths worn into the grass: the more years, the deeper
  if (o.paths) { ctx.lineCap = 'round'; houses.forEach(h => { if (h.born > o.f) return; ctx.globalAlpha = clamp((o.f - h.born) * 1.4) * 0.8; ctx.strokeStyle = t.sand; ctx.lineWidth = 1 + (o.f - h.born) * 1.6;
    ctx.beginPath(); ctx.moveTo(h.x, h.y + dy + 1); ctx.quadraticCurveTo((h.x + WELL.x) / 2, (h.y + WELL.y) / 2 + dy + 4, BAKERY.x + 3, BAKERY.y + dy + 2); ctx.stroke(); }); ctx.globalAlpha = 1; }
  const place = (kind, x, y, rad, tip, draw) => { hits.push({ x, y: y + dy - 4, r: rad, kind, tip }); items.push({ y, d() { if (hover && hover.kind === kind) ring(x, y + dy, rad + 2); draw(); } }); };
  houses.forEach(h => { if (h.born > o.f) return; const sz = sizeOf(h, o.f), mine = fam != null && h.i % 8 === fam;
    const d = () => { if (mine) ring(h.x, h.y + dy, 11); ctx.globalAlpha = fam != null && !mine ? 0.45 : 1; at(h.x, h.y + dy, 1.9, () => toy.house(ctx, 0, 0, sz)); ctx.globalAlpha = 1; if (h === manor && o.places) signPost(h.x + 9, h.y + dy - 2, t.money); };
    if (h === manor && o.places) place('manor', h.x, h.y, 10, '<b>The richest house</b><br>click: inequality over the years', d); else items.push({ y: h.y, d }); });
  if (o.places !== false) {
    place(o.places ? 'bakery' : '-', BAKERY.x, BAKERY.y, 9, o.places && '<b>The bakery</b><br>click: the price of bread', () => { at(BAKERY.x, BAKERY.y + dy, 1.9, () => toy.house(ctx, 0, 0, 1)); signPost(BAKERY.x + 8, BAKERY.y + dy - 1, t.food); });
    place(o.places ? 'school' : '-', SCHOOL.x, SCHOOL.y, 9, o.places && '<b>The school</b><br>click: who gets a diploma', () => { at(SCHOOL.x, SCHOOL.y + dy, 1.9, () => toy.house(ctx, 0, 0, 1)); signPost(SCHOOL.x + 8, SCHOOL.y + dy - 1, t.school); });
    place(o.places ? 'well' : '-', WELL.x, WELL.y, 8, o.places && '<b>The village square</b><br>click: happiness', () => well(WELL.x, WELL.y + dy));
    if (o.places) hits.push({ x: 224, y: 128 + dy, r: 16, kind: 'graves', tip: '<b>The graveyard</b><br>click: age at death' });
  }
  const ng = Math.round(graves.length * o.f ** 1.4);
  graves.slice(0, ng).forEach((g, i) => items.push({ y: g.y, d() { if (!i && hover && hover.kind === 'graves') ring(224, 130 + dy, 18); toy.grave(ctx, g.x, g.y + dy, 1.1); if (i % 3 === 0 && o.f > 0.5) { toy.ellipse(ctx, g.x - 2.4, g.y + dy - 0.6, 0.9, 0.9, t.love); toy.ellipse(ctx, g.x + 2.6, g.y + dy - 0.3, 0.7, 0.7, t.sun || t.money); } } }));
  trees.forEach(tr => { const near = s.mouse && Math.hypot(s.mouse.x - ox - tr.x, s.mouse.y - (tr.y + dy - 8)) < 9; tr.shake = lerp(tr.shake, near ? 1 : 0, 0.1); const autumn = o.seasons ? clamp(Math.sin(o.f * 300 * 6.283) * 2) : 0;
    items.push({ y: tr.y, d() { const sw = toy.bob(s.t, tr.ph, 0.3, 5) + tr.shake * Math.sin(s.t * 22) * 0.6; toy.tree(ctx, tr.x, tr.y + dy, tr.k, sw); if (autumn > 0.02) { ctx.globalAlpha = autumn * 0.85; toy.ellipse(ctx, tr.x + sw, tr.y + dy - 4.6 * tr.k, 2.4 * tr.k, 2.4 * tr.k, t.leafAutumn || t.food); ctx.globalAlpha = 1; } } }); });
  if (o.pegs !== false) pegs.forEach(p => { if (p.home.born > o.f || p.i / pegs.length > 0.25 + 0.75 * POP(o.f) / POP(1)) return;
    if (!s.reduced && p !== picked) { const d = Math.hypot(p.tx - p.x, p.ty - p.y); if (d < 1) { const g = [p.home, p.home, BAKERY, WELL, p.child ? SCHOOL : spot(), spot()][Math.floor(r() * 6)]; p.tx = g.x + r() * 12 - 6; p.ty = g.y + 4 + r() * 4; } else { p.x += (p.tx - p.x) / d * dt * p.sp; p.y += (p.ty - p.y) / d * dt * p.sp; } }
    if (o.pick) hits.push({ x: p.x, y: p.y + dy - 5, r: 6, kind: 'peg', ref: p, tip: `<b>${p.name}</b><br>${p.age} years old · needs ${worst(p)[0] === 'love' ? 'company' : worst(p)[0] === 'hunger' ? 'food' : 'rest'}` });
    p.lift = lerp(p.lift, p === picked ? 9 : hover && hover.ref === p ? 2.5 : 0, 0.2);
    items.push({ y: p.y, d() { toy.peg(ctx, p.x, p.y + dy, { fam: p.fam, sex: p.sex, child: p.child, old: p.old, k: o.k || 1.3, lift: p.lift, dim: dimmed(p) });
      const top = p.y + dy - p.lift - 6.6 * (o.k || 1.3) * (p.child ? 0.62 : 1);
      if (o.needs && !dimmed(p)) { if (p === picked) bubbles(p, p.x, top - 5, true); else if (hover && hover.ref === p) bubbles(p, p.x, top - 3.5, false); else { const [n, c] = worst(p); if (p.need[n] > 0.62) toy.ellipse(ctx, p.x, top - 1.6, 1, 1, t[c]); } } } }); });
  (o.flags || []).forEach(g => { const x = g.at.x + g.dx, y = g.at.y + 1; hits.push({ x, y: y + dy - 8, r: 9, kind: 'flag', ref: g, tip: `<b>${g.v}</b><br>${g.claim}` });
    items.push({ y: y + 0.1, d() { at(x, y + dy - (hover && hover.ref === g ? 2 : 0), 1.7, () => toy.flag(ctx, 0, 0, t[g.col])); } }); });
  items.sort((a, b) => a.y - b.y).forEach(it => it.d());
  // roots: the ancestors of the person in hand, under the island
  if (picked && cy < CY - 6) { const p = picked, k = Math.sqrt(Math.max(0, 1 - ((p.x - CX) / IR) ** 2)), yb = cy + IR * 0.55 * k + 6, a = clamp((CY - 6 - cy) / 8);
    ctx.globalAlpha = a; ctx.strokeStyle = t.earthDark; ctx.lineWidth = 0.9; ctx.lineCap = 'round'; const node = (x, y, c, dead) => { toy.ellipse(ctx, x, y, 2.2, 2.2, c); toy.ellipse(ctx, x, y - 2.6, 1.5, 1.5, dead ? t.hairOld : t.woodLight); };
    const px = clamp(p.x, 60, 260), ln = (x1, y1, x2, y2) => { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.quadraticCurveTo(x1, y2, x2, y2); ctx.stroke(); };
    [-1, 1].forEach(sd => { const mx = px + sd * 16, my = yb + 9; ln(px, yb - 3, mx, my); [-1, 1].forEach(s2 => { const gx = mx + s2 * 9, gy = my + 10; ln(mx, my, gx, gy); node(gx, gy, toy.famColor(sd < 0 ? p.fam : p.fam + 3 + s2), true); }); node(mx, my, toy.famColor(sd < 0 ? p.fam : p.fam + 3), p.age > 35); });
    ctx.globalAlpha = 1; }
}

function seaOfWorlds(s, dt) { const t = T(); let idle = running() === 0;
  worlds.forEach((w, wi) => { const hov = hover && hover.ref === w; w.lift = lerp(w.lift || 0, hov ? 3 : 0, 0.2); const y = w.y + toy.bob(s.t, wi * 1.7) - w.lift;
    hits.push({ x: w.x, y: w.y, r: 30, kind: 'world', ref: w, tip: w.plot ? '<b>An empty plot</b><br>click to build a new world here' : `<b>${w.n}</b><br>${w.seeds.filter(p => p >= 1).length} of ${w.seeds.length} runs finished` });
    toy.island(ctx, w.x, y + w.lift, 34, { lift: w.lift, ring: w.cur ? 'select' : hov || w.plot ? 'hover' : null, side: 5 });
    if (w.plot) { toy.label(ctx, '+', w.x, y + 3, { size: 12, weight: 600, color: t.card, align: 'center' }); }
    w.seeds.forEach((p, i) => { const hx = w.x - 14 + i * 14, hy = y + (i === 1 ? 7 : 1); if (p < 1 && !s.reduced) w.seeds[i] = Math.min(1, p + dt * 0.012);
      at(hx, hy, 1.9, () => buildHouse(0, 0, 1, w.seeds[i]));
      if (p < 1) { const u = (s.t * 0.25 + i * 0.4) % 1, bx = lerp(w.x - 24, hx - 5, u), by = lerp(y + 9, hy + 2, u), l = toy.hop(s.t * 0.5, i, 0.8); toy.peg(ctx, bx, by, { fam: wi + i, k: 1.2, lift: l }); ctx.fillStyle = t.wood; ctx.fillRect(bx - 3, by - 9.2 - l, 6, 1.5);
        toy.label(ctx, `${Math.round(p * 100)} %`, hx, hy - 14, { size: 4, weight: 600, color: t.ink, align: 'center' }); } });
    if (w.cur || (idle && !w.plot)) fisher(w.x + 22, y + 6, s, wi + 2);
    if (w.cur) at(w.x - 24, y + 2, 1.3, () => toy.flag(ctx, 0, 0, t.coral));
    toy.label(ctx, w.n, w.x, y + 30, { size: 4.6, weight: 600, color: t.seaDeep, align: 'center' }); });
  $('jobtxt').textContent = idle ? 'nothing being built' : `${running()} being built`;
}

function meadow(s) { const t = T(), col = TOPIC_COL(t), dy = cy - CY, hv = hover && hover.kind === 'hut' ? hover.ref : null;
  toy.island(ctx, CX, cy + toy.bob(s.t, 0, 0.5), IR); ctx.lineCap = 'round';
  edges.forEach(([a, b]) => { const on = hv && (a === hv || b === hv); ctx.globalAlpha = hv ? (on ? 1 : 0.2) : 0.75; ctx.strokeStyle = on ? t.card : t.sand; ctx.lineWidth = on ? 1.8 : 1.2;
    ctx.beginPath(); ctx.moveTo(a.x, a.y + dy + 1); ctx.quadraticCurveTo((a.x + b.x) / 2, (a.y + b.y) / 2 + dy + 5, b.x, b.y + dy + 1); ctx.stroke(); }); ctx.globalAlpha = 1;
  kit.NOTIONS.forEach(([topic], ti) => { const c = huts.find(h => h.topic === topic).c; toy.label(ctx, topic.toUpperCase(), c.x, c.y + dy - 19, { size: 4.2, weight: 600, color: t.leaf, align: 'center' }); });
  [...huts].sort((a, b) => a.y - b.y).forEach(h => { const linked = hv && (h === hv || edges.some(([a, b]) => (a === hv && b === h) || (b === hv && a === h)));
    hits.push({ x: h.x, y: h.y + dy - 3, r: 6.5, kind: 'hut', ref: h, tip: `<b>${h.n}</b><br>${h.topic} · click to open the rule` });
    ctx.globalAlpha = hv && !linked ? 0.4 : 1; if (h === hv) ring(h.x, h.y + dy, 8); at(h.x, h.y + dy - (h === hv ? 1.5 : 0), 2.2, () => toy.house(ctx, 0, 0, 0)); signPost(h.x + 7, h.y + dy - 1, col[h.topic]);
    if (h.n === 'Mortality') at(h.x - 5, h.y + dy, 1.2, () => toy.flag(ctx, 0, 0, t.coral)); ctx.globalAlpha = 1; });
}

/* ---------------- chapters ---------------- */
const C = [
  { name: 'The story so far', sign: 'year 300 · 2 140 alive', q: 'One experiment, six chapters.', todo: 'This is your world today. Follow the signs on the branch.', bridge: 'Start where every world starts: with its rules.', scene: (s, dt) => village(s, dt, { f: 1, paths: true, needs: false }) },
  { name: 'The rules', sign: '17 notions', q: 'What did you decide, and what does each rule do alone?', todo: 'Nobody lives here yet. Each hut is a rule; paths show what feeds what. Point at a hut, click to open it.', bridge: 'These rules say nothing about rich and poor. Put people under them and see.', scene: s => meadow(s) },
  { name: 'A new world', sign: '4 worlds · 2 being built', q: 'Which world do you put under these rules?', todo: 'Each island is a world, each house a run. Click a world, or the empty plot to build one.', bridge: 'The houses are up. Now let three centuries pass.', scene: seaOfWorlds },
  { name: 'The years', sign: '300 years', q: 'What did the whole society do, year after year?', todo: 'Drag the year. Then click the bakery, the richest house, the graveyard, the square or the school.', bridge: 'Inequality settled after year 120. Who lived through it?', scene: (s, dt) => village(s, dt, { f, paths: true, places: true, seasons: true }) },
  { name: 'The people', sign: '8 families to follow', q: 'What happened to this family, this life?', todo: 'A dot over a head is an urgent need. Point at someone to see their needs; click to pick them up.', bridge: 'One life is a story. Is it a pattern?', scene: (s, dt) => village(s, dt, { f: 1, paths: true, pick: true, needs: true, k: 1.7 }) },
  { name: 'The findings', sign: '2 supported · 1 refuted', q: 'What emerged, and is it real?', todo: 'A flag is planted where each finding lives. Green holds, red is refuted, grey cannot be tested yet. Click a flag.', bridge: 'Two findings hold. What would a different rule do? Bet before you look.', scene: (s, dt) => village(s, dt, { f: 1, paths: true, flags: findings }) },
  { name: 'The next bet', sign: '1 open bet', q: 'Guess first, then change a rule.', todo: 'Draw your trail on the board, then reveal: a peg hikes what the worlds really did.', bridge: 'The bet is written. Change the rule and build that world.', scene: (s, dt) => village(s, dt, { f: 1, paths: true }) }];

$('signs').innerHTML = C.map((c, i) => `<button class="sign" data-go="${i}"><small>${i ? 'Chapter ' + i : 'Cover'}</small><b>${c.name}</b><i>${c.sign}</i></button>`).join('');
function go(i) { cur = i; close(); const c = C[i];
  document.querySelectorAll('.sign').forEach(b => b.classList.toggle('on', +b.dataset.go === i));
  $('num').textContent = i ? `Chapter ${i} of 6` : 'Cover'; $('title').textContent = c.name; $('question').textContent = c.q; $('todo').textContent = c.todo;
  $('timecard').classList.toggle('hide', i !== 3); const n = i === 6 ? 1 : i + 1;
  $('bridge').textContent = c.bridge; $('next').textContent = `${i === 6 ? '↺ ' : ''}Chapter ${n} · ${C[n].name} →`; $('next').dataset.go = n;
  if (i === 6) open('bet', el => kit.play(el), true); }
document.addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (b) go(+b.dataset.go); });

yearEl.oninput = () => { f = yearEl.value / 300; touched = performance.now(); };
kit.rider(yearEl, 3);
const say = () => { $('say').innerHTML = `<b>Year ${Math.round(f * 300)}</b> · ${Math.round(POP(f) * 2520)} people · Gini ${(GINI(f) * 0.8).toFixed(2)} · ${Math.round(graves.length * f ** 1.4)} decades of graves`; };

const canvas = $('stage');
canvas.addEventListener('pointerleave', () => { tipE.style.display = 'none'; });
toy.stage(canvas, { w: 320, h: 200,
  onClick() { const h = hover;
    if (!h) { if (cur !== 6) close(); return; }
    if (h.kind === 'peg') { picked = h.ref; personSheet(h.ref); } else if (h.kind === 'world') worldSheet(h.ref); else if (h.kind === 'hut') hutSheet(h.ref); else if (h.kind === 'flag') findingSheet(h.ref); else if (places[h.kind]) placeSheet(h.kind); },
  onFrame(s, dt) { ctx = s.ctx;
    if (cur === 3) { if (!s.reduced && performance.now() - touched > 5000) { f = (f + dt * 0.012) % 1; yearEl.value = Math.round(f * 300); } say(); }
    const wide = innerWidth > 1000 && sheet.classList.contains('open');
    ox = lerp(ox, wide ? clamp(160 * (1 - (sheet.offsetWidth + 12) / canvas.clientWidth) - focusX, -150, 30) : 0, 0.12); cy = lerp(cy, picked ? CY - 16 : CY, 0.12);
    toy.sea(ctx, 320, 200, s.t); hits = []; ctx.save(); ctx.translate(ox, 0); C[cur].scene(s, dt); ctx.restore();
    hover = null; if (s.mouse) { let best = 1; for (const h of hits) { if (!h.tip) continue; const d = Math.hypot(s.mouse.x - ox - h.x, s.mouse.y - h.y) / h.r; if (d < best) { best = d; hover = h; } } }
    canvas.style.cursor = hover ? 'pointer' : 'crosshair'; if (s.mouse) toy.tip(tipE, s.mouse, hover ? hover.tip : null);
  } });

/* the branch the menu hangs from, the peg letters, the job indicator */
toy.stage($('branch'), { w: 100, h: 42, onFrame(s) { const c = s.ctx, t = T(); c.clearRect(0, 0, 100, 42); c.lineCap = 'round';
  c.strokeStyle = t.woodDark; c.lineWidth = 7.4; c.beginPath(); c.moveTo(3.6, 44); c.quadraticCurveTo(3, 26, 12, 20); c.stroke();
  c.strokeStyle = t.trunk; c.lineWidth = 6.5; c.beginPath(); c.moveTo(3.2, 44); c.quadraticCurveTo(3, 26, 12, 20); c.stroke();
  c.lineWidth = 3.4; c.beginPath(); c.moveTo(8, 23); c.quadraticCurveTo(50, 27, 96, 21); c.stroke();
  [[14, 11, 9], [30, 8, 8], [5, 6, 7], [48, 15, 6], [92, 15, 5], [72, 17, 5]].forEach(([x, y, rr], i) => { const sw = toy.bob(s.t, i, 0.5, 5); toy.ellipse(c, x + sw, y, rr, rr * 0.8, t.leaf); toy.ellipse(c, x - rr * 0.25 + sw, y - rr * 0.25, rr * 0.55, rr * 0.45, t.leafLight); });
  toy.peg(c, 60, 23.4, { fam: 6, k: 1.5 }); } });
kit.carrier(document.querySelector('.jobs canvas'));
go(0);
