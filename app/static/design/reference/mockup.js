// THE REFERENCE MOCKUP (decision D-018). Exploration code with invented data: the real app is rebuilt
// properly from app/LAYOUT.md and docs/APP.md, it does not copy this file. Was proposal B4: the world is the page, and every object has an inside (rooms, family tree, workbench). Exploration only, all data INVENTED.
// One stage, six chapter scenes; sheets open from the objects you click.
// Objects that toy.js does not have yet (half-built house, sign post, well, roots, need bubbles,
// fishing rod, branch) are drawn here from tokens; the ones the owner keeps get promoted to toy.js.
import * as toy from '../../lib/toy.js';
import * as kit from './mockup-kit.js';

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
const pegs = Array.from({ length: 110 }, (_, i) => { const home = houses[i % houses.length], fam = home.i % 8, born = Math.round(-40 + (i * 37 % 110) / 110 * 330 + r() * 6), life = 45 + r() * 40;
  return { i, home, fam, born, death: born + life, samp: r(), x: home.x + r() * 8 - 4, y: home.y + 3 + r() * 3, tx: home.x, ty: home.y + 4, sex: +[1, 2, 4, 6, 8, 10, 12, 14].includes(i % 16), age: 0, child: false, old: false, sp: 2 + r() * 2.5, lift: 0, ph: r() * 6,
    name: FIRST[i % 16] + ' ' + SUR[fam], cls: Math.floor(home.w * 4.99), kids: Math.floor(r() * 4),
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
let zoom = 0, zoomT = 0, zx = 160, zy = 100;
let cur = 0, f = 0.6, touched = -99, picked = null, hover = null, cy = CY, ox = 0, openKey = null, hits = [], focusX = CX;
const yearEl = $('year'), sheet = $('sheet'), body = $('sheetbody'), tipE = document.createElement('div'); tipE.className = 'tip'; tipE.style.display = 'none'; document.body.append(tipE);
function open(key, build, wide) { openKey = key; focusX = hover ? hover.x : CX; sheet.parentElement.classList.add('has-sheet'); body.innerHTML = ''; build(body); sheet.classList.toggle('wide', !!wide); sheet.classList.add('open'); sheet.scrollTop = 0; }
function close() { openKey = null; picked = null; underT = 0; sheet.parentElement.classList.remove('has-sheet'); sheet.classList.remove('open'); }
$('close').onclick = close;
const head = (title, sub, col) => `<div class="section-title" style="margin-top:0;color:var(--${col || 'label'})">${sub}</div><div class="title">${title}</div>`;

function placeSheet(k) { const p = places[k]; seriesSheet(k, p.title, 'What this place tells', p.topic, p.text, p.chart); }
function personSheet(p) { open('p' + p.i, el => { const bar = ([n, c]) => `<div class="stat"><small>${n}</small><b style="color:var(--${c})">${Math.round(p.need[n] * 100)} %</b></div>`;
  el.innerHTML = head(p.name, `The ${SUR[p.fam]} family · in hand`) + `<p>${p.name.split(' ')[0]} ${p.born <= 0 ? 'was one of the founders, in' : `was born in year ${p.born} into`} the ${CLASSES[p.cls]} fifth, and is ${p.age} in year ${Math.round(f * 300)}. ${p.child ? 'Still a child, at home.' : p.age > 25 && p.kids ? `Raised ${p.kids} ${p.kids > 1 ? 'children' : 'child'}.` : 'No children so far.'}${p.old ? ' Now retired.' : ''}</p>
    <p><button class="pill" id="turn">Lift the island: the family roots</button></p>
    <div class="section-title">What ${p.sex ? 'she' : 'he'} needs today</div><div class="stats">${NEEDS.map(bar).join('')}<div class="stat"><small>happiness</small><b>${p.H.toFixed(2)}</b></div></div>
    <p>The three bubbles over the head are these needs: the fuller the bubble, the stronger the need. The roots under the island are the parents and grandparents.</p>
    <div class="slot"></div>`;
  el.querySelector('#turn').onclick = () => liftIsland(p);
  addBoard(el.querySelector('.slot'), { title: 'Wealth rank over the life', fn: x => clamp(0.2 + p.cls * 0.15 + 0.2 * Math.sin(x * 3 + p.i) * x + 0.1 * Math.sin(x * 9 + p.i * 2)), color: 'money', xl: ['birth', `age ${p.age}`], rest: 1, fam: p.fam, fmt: (x, v) => `age ${Math.round(x * p.age)}: richer than ${Math.round(v * 100)} %`, note: `${p.name}: wealth rank over the life.` }); }); }
function worldSheet(w) { open('w' + w.n, el => {
  if (w.plot) { el.innerHTML = head('An empty plot', 'A new world') + `<p>Change one rule, choose the seeds, and three houses go up here.</p>
      <div class="row"><span>Inheritance tax τ</span><b>0.7</b></div><div class="row"><span>Seeds</span><b>42, 7, 11</b></div><div class="row"><span>Years</span><b>300</b></div>
      <div class="readout">3 runs, about 18 minutes, 350 MB.</div><p style="margin-top:var(--sp-3)"><button class="pill" id="launch">Launch 3 runs</button></p>`;
    el.querySelector('#launch').onclick = () => { w.plot = false; w.n = 'τ = 0.7'; w.gini = 'not known yet'; w.seeds = [0, 0, 0]; worldSheet(w); }; return; }
  const row = (p, i) => `<div class="row"><span><b>seed ${SEEDS[i]}</b> ${p >= 1 ? '· finished · 118 MB' : `· year ${Math.round(p * 300)} of 300`}</span>${p >= 1 ? '<button class="mini">Open</button>' : '<button class="mini">Cancel</button>'}</div>`;
  el.innerHTML = head(w.n, w.cur ? 'The world you are in' : 'A world') + `<p>One house per seed. A house grows with the years already simulated; the roof goes on when the run is done. Builders with nothing left to do go fishing.</p>
    ${w.seeds.map(row).join('')}<div class="stats"><div class="stat"><small>Gini of wealth</small><b style="font-size:var(--fs-body)">${w.gini}</b></div><div class="stat"><small>disk</small><b style="font-size:var(--fs-body)">${w.seeds.filter(p => p >= 1).length * 118} MB</b></div></div>
    <p><button class="pill" data-go="3">Enter this world</button> <button class="mini danger">Move to trash</button></p>`; }); }
function findingSheet(g) { open('f' + g.claim, el => { el.innerHTML = `<span class="verdict ${g.cls}">${g.v}</span><p class="claim">${g.claim}</p>${g.chart ? '<div class="slot"></div>' : ''}<p><b>Effect:</b> ${g.effect}</p><p><b>Why this flag:</b> ${g.why}.</p><p>Found by the checks this run ran when it ended.</p>${g.chart ? '' : '<p><button class="mini" data-go="2">Launch that world</button></p>'}`;
  if (g.chart) addBoard(el.querySelector('.slot'), { ...g.chart, rest: 0.6, note: g.claim }); }); }

/* ---------------- scenes ---------------- */
function village(s, dt, o) {
  const t = T(), dy = cy - CY, items = [], fam = picked ? picked.fam : null, dimmed = p => (fam != null && p.fam !== fam) || (cast && o.pick && !picked && !cast.test(p)), yr = o.f * 300;
  toy.island(ctx, CX, cy + toy.bob(s.t, 0, 0.5), IR);
  // paths worn into the grass: the more years, the deeper
  if (o.paths) { ctx.lineCap = 'round'; houses.forEach(h => { if (h.born > o.f) return; ctx.globalAlpha = clamp((o.f - h.born) * 1.4) * 0.8; ctx.strokeStyle = t.sand; ctx.lineWidth = 1 + (o.f - h.born) * 1.6;
    ctx.beginPath(); ctx.moveTo(h.x, h.y + dy + 1); ctx.quadraticCurveTo((h.x + WELL.x) / 2, (h.y + WELL.y) / 2 + dy + 4, BAKERY.x + 3, BAKERY.y + dy + 2); ctx.stroke(); }); ctx.globalAlpha = 1; }
  const place = (kind, x, y, rad, tip, draw) => { hits.push({ x, y: y + dy - 4, r: rad, kind, tip }); items.push({ y, d() { if (hover && hover.kind === kind) ring(x, y + dy, rad + 2); draw(); } }); };
  houses.forEach(h => { if (h.born > o.f) return; const sz = sizeOf(h, o.f), mine = fam != null && h.i % 8 === fam;
    const d = () => { if (mine) ring(h.x, h.y + dy, 11); ctx.globalAlpha = fam != null && !mine ? 0.45 : 1; at(h.x, h.y + dy, 1.9, () => toy.house(ctx, 0, 0, sz)); ctx.globalAlpha = 1; if (h === manor && o.places) signPost(h.x + 9, h.y + dy - 2, t.money); };
    const role = o.places && ROLE.get(h); if (role) place(role.kind, h.x, h.y, 10, role.tip, () => { d(); if (role.col) signPost(h.x + 8, h.y + dy - 1, t[role.col]); }); else items.push({ y: h.y, d }); });
  if (o.places !== false) {
    place(o.places ? 'bakery' : '-', BAKERY.x, BAKERY.y, 9, o.places && '<b>The bakery</b><br>click: the price of bread', () => { at(BAKERY.x, BAKERY.y + dy, 1.9, () => toy.house(ctx, 0, 0, 1)); signPost(BAKERY.x + 8, BAKERY.y + dy - 1, t.food); });
    place(o.places ? 'school' : '-', SCHOOL.x, SCHOOL.y, 9, o.places && '<b>The school</b><br>click: who gets a diploma', () => { at(SCHOOL.x, SCHOOL.y + dy, 1.9, () => toy.house(ctx, 0, 0, 1)); signPost(SCHOOL.x + 8, SCHOOL.y + dy - 1, t.school); });
    place(o.places ? 'well' : '-', WELL.x, WELL.y, 8, o.places && '<b>The village square</b><br>click: happiness', () => well(WELL.x, WELL.y + dy));
    if (o.places) place('notice', WELL.x + 21, WELL.y + 10, 6, '<b>The notice board</b><br>click: every series of this run', () => noticeBoard(WELL.x + 21, WELL.y + 10 + dy));
    if (o.places) hits.push({ x: 224, y: 128 + dy, r: 16, kind: 'graves', tip: '<b>The graveyard</b><br>click: age at death' });
  }
  const ng = Math.round(graves.length * o.f ** 1.4);
  graves.slice(0, ng).forEach((g, i) => items.push({ y: g.y, d() { if (!i && hover && hover.kind === 'graves') ring(224, 130 + dy, 18); toy.grave(ctx, g.x, g.y + dy, 1.1); if (i % 3 === 0 && o.f > 0.5) { toy.ellipse(ctx, g.x - 2.4, g.y + dy - 0.6, 0.9, 0.9, t.love); toy.ellipse(ctx, g.x + 2.6, g.y + dy - 0.3, 0.7, 0.7, t.sun || t.money); } } }));
  trees.forEach(tr => { const near = s.mouse && Math.hypot(s.mouse.x - ox - tr.x, s.mouse.y - (tr.y + dy - 8)) < 9; tr.shake = lerp(tr.shake, near ? 1 : 0, 0.1); const autumn = o.seasons ? clamp(Math.sin(o.f * 300 * 6.283) * 2) : 0;
    items.push({ y: tr.y, d() { const sw = toy.bob(s.t, tr.ph, 0.3, 5) + tr.shake * Math.sin(s.t * 22) * 0.6; toy.tree(ctx, tr.x, tr.y + dy, tr.k, sw); if (autumn > 0.02) { ctx.globalAlpha = autumn * 0.85; toy.ellipse(ctx, tr.x + sw, tr.y + dy - 4.6 * tr.k, 2.4 * tr.k, 2.4 * tr.k, t.leafAutumn || t.food); ctx.globalAlpha = 1; } } }); });
  if (o.pegs !== false) pegs.forEach(p => { if (p !== picked && !(p.born <= yr && yr < p.death && p.home.born <= o.f && p.samp <= 0.3 + 0.7 * POP(o.f) / POP(1))) return; p.age = Math.max(0, Math.round(yr - p.born)); p.child = p.age < 14; p.old = p.age > 60;
    if (!s.reduced && p !== picked) { const d = Math.hypot(p.tx - p.x, p.ty - p.y); if (d < 1) { const g = [p.home, p.home, BAKERY, WELL, p.child ? SCHOOL : spot(), spot()][Math.floor(r() * 6)]; p.tx = g.x + r() * 12 - 6; p.ty = g.y + 4 + r() * 4; } else { p.x += (p.tx - p.x) / d * dt * p.sp; p.y += (p.ty - p.y) / d * dt * p.sp; } }
    if (o.pick) hits.push({ x: p.x, y: p.y + dy - 5, r: 6, kind: 'peg', ref: p, tip: `<b>${p.name}</b><br>${p.age} years old · needs ${worst(p)[0] === 'love' ? 'company' : worst(p)[0] === 'hunger' ? 'food' : 'rest'}` });
    p.lift = lerp(p.lift, p === picked ? 9 : hover && hover.ref === p ? 2.5 : 0, 0.2);
    items.push({ y: p.y, d() { if (cast && o.pick && !picked && cast.test(p)) ring(p.x, p.y + dy, 4.5); toy.peg(ctx, p.x, p.y + dy, { fam: p.fam, sex: p.sex, child: p.child, old: p.old, k: o.k || 1.3, lift: p.lift, dim: dimmed(p) });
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
  { name: 'The rules', sign: '17 notions', q: 'What did you decide, and what does each rule do alone?', todo: 'Nobody lives here yet. Each hut is a rule; paths show what feeds what. Point at a hut, click to walk in.', bridge: 'These rules say nothing about rich and poor. Put people under them and see.', scene: s => meadow(s) },
  { name: 'A new world', sign: '4 worlds · 2 being built', q: 'Which world do you put under these rules?', todo: 'Each island is a world, each house a run. Click a world, or the empty plot to build one.', bridge: 'The houses are up. Now let three centuries pass.', scene: seaOfWorlds },
  { name: 'The years', sign: '300 years', q: 'What did the whole society do, year after year?', todo: 'Drag the year. Then click the bakery, the richest house, the graveyard, the square or the school.', bridge: 'Inequality settled after year 120. Who lived through it?', scene: (s, dt) => village(s, dt, { f, paths: true, places: true, seasons: true }) },
  { name: 'The people', sign: '8 families to follow', q: 'What happened to this family, this life?', todo: 'This is the island in the year of the time bar. A dot over a head is an urgent need. Click someone to pick them up, then lift the island to see the family roots. Each peg is one real person: a sample of about 1 in 90 of those alive that year.', bridge: 'One life is a story. Is it a pattern?', scene: (s, dt) => village(s, dt, { f, paths: true, pick: true, needs: true, k: 1.7 }) },
  { name: 'The findings', sign: '2 supported · 1 refuted', q: 'What emerged, and is it real?', todo: 'A flag is planted where each finding lives. Green holds, red is refuted, grey cannot be tested yet. Click a flag.', bridge: 'Two findings hold. What would a different rule do? Bet before you look.', scene: (s, dt) => village(s, dt, { f: 1, paths: true, flags: findings }) },
  { name: 'The next bet', sign: '1 open bet', q: 'Guess first, then change a rule.', todo: 'Draw your trail on the board, then reveal: a peg hikes what the worlds really did.', bridge: 'The bet is written. Change the rule and build that world.', scene: (s, dt) => village(s, dt, { f: 1, paths: true }) }];

$('signs').innerHTML = C.map((c, i) => `<button class="sign" data-go="${i}"><small>${i ? 'Chapter ' + i : 'Cover'}</small><b>${c.name}</b><i>${c.sign}</i></button>`).join('') + '<button class="sign bench" id="benchsign"><small>Outside the story</small><b>My workbench</b><i id="pincount">no chart yet</i></button>';
function go(i) { cur = i; close(); leaveInside(); const c = C[i];
  document.querySelectorAll('.sign').forEach(b => b.classList.toggle('on', +b.dataset.go === i));
  $('num').textContent = i ? `Chapter ${i} of 6` : 'Cover'; $('title').textContent = c.name; $('question').textContent = c.q; $('todo').textContent = c.todo;
  $('timecard').classList.toggle('hide', i !== 3 && i !== 4); const n = i === 6 ? 1 : i + 1;
  $('bridge').textContent = c.bridge; $('next').textContent = `${i === 6 ? '↺ ' : ''}Chapter ${n} · ${C[n].name} →`; $('next').dataset.go = n;
  if (i === 6) open('bet', el => kit.play(el), true); }
document.addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (b) go(+b.dataset.go); });

yearEl.oninput = () => { f = yearEl.value / 300; touched = performance.now(); };
kit.rider(yearEl, 3);
const say = () => { $('say').innerHTML = cur === 4 ? `<b>Year ${Math.round(f * 300)}</b>` : `<b>Year ${Math.round(f * 300)}</b> · ${Math.round(POP(f) * 2520)} people · Gini ${(GINI(f) * 0.8).toFixed(2)} · ${Math.round(graves.length * f ** 1.4)} decades of graves`; };

const canvas = $('stage');
canvas.addEventListener('pointerleave', () => { tipE.style.display = 'none'; });
toy.stage(canvas, { w: 320, h: 200,
  onClick() { const h = hover;
    if (!h) { if (cur !== 6 && !underT) close(); return; }
    if (h.kind === 'peg') { picked = h.ref; personSheet(h.ref); } else if (h.kind === 'world') worldSheet(h.ref); else if (h.kind === 'hut') enterRoom(h.ref); else if (h.kind === 'flag') findingSheet(h.ref); else if (places[h.kind]) placeSheet(h.kind); else if (h.kind === 'notice') noticeSheet(); else if (h.kind === 'node') refocus(h.ref); },
  onFrame(s, dt) { ctx = s.ctx;
    if (cur === 3 || cur === 4) { if (cur === 3 && !s.reduced && performance.now() - touched > 5000) { f = (f + dt * 0.012) % 1; yearEl.value = Math.round(f * 300); } say(); }
    const wide = innerWidth > 1000 && sheet.classList.contains('open');
    ox = lerp(ox, wide ? clamp(160 * (1 - (sheet.offsetWidth + 12) / canvas.clientWidth) - focusX, -150, 30) : 0, 0.12); cy = lerp(cy, picked && !underT ? CY - 16 : CY, 0.12);
    zoom = lerp(zoom, zoomT, 0.14); const z = 1 + zoom * 2.6; toy.sea(ctx, 320, 200, s.t); hits = []; ctx.save(); ctx.translate(zx, zy); ctx.scale(z, z); ctx.translate(-zx, -zy); ctx.translate(ox, 0); C[cur].scene(s, dt); ctx.restore();
    hover = null; if (s.mouse && !zoomT) { let best = 1; for (const h of hits) { if (!h.tip) continue; const d = Math.hypot(s.mouse.x - ox - h.x, s.mouse.y - h.y) / h.r; if (d < best) { best = d; hover = h; } } }
    canvas.style.cursor = hover ? 'pointer' : 'crosshair'; if (s.mouse) toy.tip(tipE, s.mouse, hover ? hover.tip : null);
  } });

/* the branch the menu hangs from, the peg letters, the job indicator */
toy.stage($('branch'), { w: 100, h: 42, onFrame(s) { const c = s.ctx, t = T(); c.clearRect(0, 0, 100, 42); c.lineCap = 'round';
  c.strokeStyle = t.woodDark; c.lineWidth = 7.4; c.beginPath(); c.moveTo(3.6, 44); c.quadraticCurveTo(3, 26, 12, 20); c.stroke();
  c.strokeStyle = t.trunk; c.lineWidth = 6.5; c.beginPath(); c.moveTo(3.2, 44); c.quadraticCurveTo(3, 26, 12, 20); c.stroke();
  c.lineWidth = 3.4; c.beginPath(); c.moveTo(8, 23); c.quadraticCurveTo(50, 27, 96, 21); c.stroke();
  [[14, 11, 9], [30, 8, 8], [5, 6, 7], [48, 15, 6], [92, 15, 5], [72, 17, 5]].forEach(([x, y, rr], i) => { const sw = toy.bob(s.t, i, 0.5, 5); toy.ellipse(c, x + sw, y, rr, rr * 0.8, t.leaf); toy.ellipse(c, x - rr * 0.25 + sw, y - rr * 0.25, rr * 0.55, rr * 0.45, t.leafLight); });
} });
kit.carrier(document.querySelector('.jobs canvas'));

/* =====================================================================================
   B3 additions: every object has an inside (zoom in), the theory schoolroom, the family
   tree under the island, the workbench with pinned charts, and search.
   ===================================================================================== */
const inside = $('inside'); let clearTimer = 0;
const inhead = (title, sub) => `<div class="inhead"><button class="pill" data-back>← Back to the island</button><div><div class="section-title" style="margin:0">${sub}</div><div class="title" style="margin:0">${title}</div></div></div>`;
function enterInside(build, pt, cls = '') { close(); clearTimeout(clearTimer); const p = pt || (hover ? { x: hover.x + ox, y: hover.y } : { x: 160, y: 100 }); zx = p.x; zy = p.y; zoomT = 1;
  sheet.parentElement.classList.add('in'); inside.className = 'inside ' + cls; inside.style.setProperty('--zx', zx / 3.2 + '%'); inside.style.setProperty('--zy', zy / 2 + '%'); inside.innerHTML = ''; build(inside); inside.scrollTop = 0;
  tipE.style.display = 'none'; requestAnimationFrame(() => requestAnimationFrame(() => inside.classList.add('open'))); }
function leaveInside() { if (!zoomT) return; document.querySelectorAll('.sign').forEach(b => b.classList.toggle('on', +b.dataset.go === cur)); zoomT = 0; sheet.parentElement.classList.remove('in'); inside.classList.remove('open'); clearTimer = setTimeout(() => { inside.innerHTML = ''; }, 450); }
document.addEventListener('click', e => { if (e.target.closest('[data-back]')) leaveInside(); const d = e.target.closest('[data-room]'); if (d) { inside.innerHTML = ''; room(inside, hut(d.dataset.room)); inside.scrollTop = 0; } });

/* ---------- pinning a chart to the workbench ---------- */
const pins = [];
function pin(opts, btn) { pins.push({ ...opts }); btn.textContent = 'Pinned'; btn.disabled = true; $('pincount').textContent = `${pins.length} chart${pins.length > 1 ? 's' : ''}`;
  const a = btn.getBoundingClientRect(), b = $('benchsign').getBoundingClientRect(), fl = document.createElement('canvas'); fl.className = 'flyer'; fl.style.left = a.left + 'px'; fl.style.top = a.top - 20 + 'px'; document.body.append(fl); kit.carrier(fl);
  requestAnimationFrame(() => requestAnimationFrame(() => { fl.style.left = b.left + b.width / 2 + 'px'; fl.style.top = b.top + 'px'; })); setTimeout(() => { fl.remove(); $('benchsign').classList.add('bump'); setTimeout(() => $('benchsign').classList.remove('bump'), 500); }, 900); }
function addBoard(slot, opts) { slot.innerHTML = '<canvas class="board"></canvas><button class="mini pin">Pin to my workbench</button>'; kit.chart(slot.querySelector('canvas'), opts); slot.querySelector('.pin').onclick = e => pin(opts, e.target); }

/* ---------- theory: the schoolroom inside each rule's hut ---------- */
const term = (k, tex) => `\\htmlClass{term t-${k}}{${tex}}`;
const ROOMS = {
  'Mortality': { tex: `h(a)=${term('h0', 'h_0')}\\,e^{\\,${term('g', 'g')}\\,${term('a', 'a')}}\\bigl(1+${term('k', '\\kappa')}\\,${term('hu', '\\mathrm{hunger}')}\\bigr)`,
    say: 'Each year a person dies with a probability that grows with age, and grows faster when the person is hungry.',
    terms: { h0: '<b>h₀</b> is the risk of dying in the first year of life. It is tiny: 0.0003.', g: '<b>g</b> is how fast the body wears out. The risk doubles every ln 2 / g years.', a: '<b>a</b> is the age of the person, in years.', k: '<b>κ</b> says how much an empty stomach adds to the risk.', hu: '<b>hunger</b> is the person\'s hunger that year, between 0 and 1. It comes from the rule "Hunger & food".' },
    params: [{ k: 'g', label: 'g', name: 'ageing speed', min: 0.06, max: 0.11, step: 0.001, v: 0.085, d: 3 }, { k: 'kappa', label: 'κ', name: 'weight of hunger', min: 0, max: 4, step: 0.1, v: 2, d: 1 }, { k: 'hunger', label: 'hunger', name: 'hunger of this person', min: 0, max: 1, step: 0.01, v: 0.1, d: 2 }],
    chart: { title: 'Share of people still alive, by age', xl: ['age 0', '100'], color: 'stoneShade' }, fn: (v, x) => Math.exp(-0.0003 / v.g * (Math.exp(v.g * x * 100) - 1) * (1 + v.kappa * v.hunger)),
    fmt: (x, y) => `age ${Math.round(x * 100)}: ${Math.round(y * 100)} % alive`, mark: p => p.age / 100 },
  'Hunger & food': { tex: `s(c)=1-e^{-${term('c', 'c')}\\,/\\,${term('c0', 'c_0')}}`,
    say: 'How well fed a person is, given what they eat. The first loaf matters a lot, the fourth almost not.',
    terms: { c: '<b>c</b> is how much the person eats today, in loaves.', c0: '<b>c₀</b> is the appetite: how many loaves it takes to be about two thirds fed.' },
    params: [{ k: 'c0', label: 'c₀', name: 'appetite', min: 0.3, max: 2, step: 0.05, v: 0.8, d: 2 }],
    chart: { title: 'How fed, by loaves eaten', xl: ['0 loaves', '4 a day'], color: 'food' }, fn: (v, x) => 1 - Math.exp(-x * 4 / v.c0), fmt: (x, y) => `${(x * 4).toFixed(1)} loaves: ${Math.round(y * 100)} % fed`, mark: p => 0.15 + (1 - p.need.hunger) * 0.5 },
  'Food price & Malthus': { tex: `p(N)=${term('p0', 'p_0')}\\Bigl(\\frac{${term('N', 'N')}}{${term('Ns', 'N^{*}')}}\\Bigr)^{${term('e', '\\varepsilon')}}`,
    say: 'The island can only grow so much food. The more mouths, the dearer the bread.',
    terms: { p0: '<b>p₀</b> is the price of a loaf when the island is exactly at its comfortable size.', N: '<b>N</b> is the number of people alive.', Ns: '<b>N*</b> is the population the land feeds comfortably.', e: '<b>ε</b> is how sharply the price reacts once the island is crowded.' },
    params: [{ k: 'eps', label: 'ε', name: 'sharpness', min: 0.5, max: 3, step: 0.1, v: 1.6, d: 1 }, { k: 'Ns', label: 'N*', name: 'comfortable population', min: 1000, max: 4000, step: 100, v: 2500, d: 0 }],
    chart: { title: 'Price of a loaf, by population', xl: ['0 people', '4 000'], color: 'food' }, fn: (v, x) => clamp(0.25 * Math.pow(x * 4000 / v.Ns, v.eps)), fmt: (x, y) => `${Math.round(x * 4000)} people: ${(y * 8).toFixed(1)} coins`, mark: () => 0.53 } };

function room(el, h) {
  const R = ROOMS[h.n], fed = edges.filter(e => e[1] === h).map(e => e[0]), feeds = edges.filter(e => e[0] === h).map(e => e[1]);
  const door = x => `<button class="door" data-room="${x.n}">${x.n}${ROOMS[x.n] ? '' : ' <small>(sketch)</small>'}</button>`;
  el.innerHTML = inhead(h.n, 'A rule · ' + h.topic) + `<div class="doors"><span>Fed by</span>${fed.map(door).join('') || '<i>nothing: it starts here</i>'}<span class="sp"></span><span>Feeds</span>${feeds.map(door).join('') || '<i>nothing further</i>'}</div>` +
    (R ? `<div class="roomgrid"><div><div class="bb"><div class="eqn"></div><canvas class="teacher"></canvas></div><div class="readout say">Point at a term on the blackboard: the teacher explains it.</div><p>${R.say}</p><p><button class="mini">Read the full section of the model</button></p></div>
      <div><div class="slot"></div><canvas class="signpegs"></canvas><div class="knobs">${R.params.map(p => `<label>${p.name}<input type="range" data-k="${p.k}" min="${p.min}" max="${p.max}" step="${p.step}" value="${p.v}"></label>`).join('')}</div>
      <p><button class="mini" id="onboard">Put someone from this run on the board</button> <span class="who" style="font-size:var(--fs-sm);color:var(--ink-soft)"></span></p></div></div><p class="note">Placeholder equations and values, invented for the mockup. In the app the words come from the model document and the curve from the model's own code.</p>`
      : `<div class="roomgrid"><div><div class="bb"><div class="eqn" style="font-size:.7em">The blackboard of “${h.n}” is not drawn in this mockup.</div></div><p>Every hut has the same room: the equation with a teacher, the curve, the parameters as pegs carrying signs. Use the doors above to walk on, or try Mortality, Hunger &amp; food and Food price &amp; Malthus.</p></div><div></div></div>`);
  if (!R) return;
  const v = Object.fromEntries(R.params.map(p => [p.k, p.v])), moved = {}; let mark = null, hot = null;
  window.katex.render(R.tex, el.querySelector('.eqn'), { throwOnError: false, trust: true, strict: false });
  addBoard(el.querySelector('.slot'), { ...R.chart, fn: x => R.fn(v, x), fmt: R.fmt, rest: 0.55, marks: () => (mark ? [mark] : []) });
  el.querySelectorAll('.knobs input').forEach(i => { i.oninput = () => { v[i.dataset.k] = +i.value; moved[i.dataset.k] = 1; }; });
  el.querySelector('#onboard').onclick = () => { const p = pegs[Math.floor(Math.random() * pegs.length)]; mark = { f: clamp(R.mark(p)), fam: p.fam, label: p.name.split(' ')[0] }; el.querySelector('.who').textContent = `${p.name} now stands on the curve, in the ${SUR[p.fam]} colour.`; };
  // the parameters: pegs carrying signs (the sliders under them stay normal sliders)
  toy.stage(el.querySelector('canvas.signpegs'), { w: 190, h: 46, onFrame(s) { const c = s.ctx, t = T(); c.clearRect(0, 0, 190, 46); R.params.forEach((p, i) => { const x = (i + 0.5) / R.params.length * 190; moved[p.k] = Math.max(0, (moved[p.k] || 0) - 0.04); const l = moved[p.k] ? toy.hop(s.t, i, 2.5) * moved[p.k] : toy.bob(s.t, i, 0.4);
    toy.peg(c, x, 44, { fam: i + 1, k: 2.6 }); c.fillStyle = t.woodDark; c.fillRect(x + 3.4, 12 - l, 0.9, 22); const txt = `${p.label} = ${v[p.k].toFixed(p.d)}`; c.font = `600 6.5px ${t.font}`; const w = c.measureText(txt).width + 10;
    toy.card(c, x + 3.8 - w / 2, 3 - l, w, 12, { r: 3, lipH: 1.4, fill: t.woodLight, lip: t.wood }); toy.label(c, txt, x + 3.8, 11.4 - l, { size: 6.5, weight: 600, color: t.ink, align: 'center' }); }); } });
  // the teacher: walks under the term you point at and shows it
  const bb = el.querySelector('.bb'), say = el.querySelector('.say'), tc = el.querySelector('canvas.teacher'), br = bb.getBoundingClientRect(), TH = 100 * br.height / br.width; let px = 14;
  bb.querySelectorAll('.term').forEach(e => { const k = [...e.classList].find(c => c.startsWith('t-')).slice(2); e.onmouseenter = () => { hot = e; e.classList.add('hot'); say.innerHTML = R.terms[k]; }; e.onmouseleave = () => { e.classList.remove('hot'); if (hot === e) hot = null; }; });
  toy.stage(tc, { w: 100, h: TH, onFrame(s) { const c = s.ctx, t = T(); c.clearRect(0, 0, 100, TH); let tx = null, ty = 0; if (hot) { const a = hot.getBoundingClientRect(), b = bb.getBoundingClientRect(); tx = (a.left + a.width / 2 - b.left) / b.width * 100; ty = (a.bottom - b.top) / b.width * 100 + 1.5; }
    const goal = tx == null ? 14 : clamp(tx - 7, 6, 90), walking = Math.abs(goal - px) > 0.4; px = lerp(px, goal, 0.1); const fy = TH - 5, l = walking ? toy.hop(s.t, 0, 1) : 0;
    toy.peg(c, px, fy, { fam: 5, k: 2, old: true, lift: l }); c.strokeStyle = t.woodLight; c.lineWidth = 0.7; c.lineCap = 'round'; c.beginPath(); c.moveTo(px + 2, fy - 8 - l); if (tx == null) c.lineTo(px + 7, fy - 15 + toy.bob(s.t, 0, 0.6)); else c.lineTo(tx, ty); c.stroke(); } });
}
function enterRoom(h) { enterInside(el => room(el, h), { x: h.x, y: h.y + cy - CY }, 'room'); }

/* ---------- the people: turn the island over, the family tree ---------- */
let nid = 0; const GENES = ['patience', 'discipline', 'charm'];
function mkNode(fam, born, sex, name) { const q = rng(1000 + nid * 7919), life = 45 + q() * 40, n = { id: nid++, fam: ((fam % 8) + 8) % 8, born: Math.round(born), sex, genes: [q(), q(), q()], q };
  n.name = name || FIRST[[[0, 3, 5, 7, 9, 11, 13, 15], [1, 2, 4, 6, 8, 10, 12, 14]][sex][Math.floor(q() * 8)]] + ' ' + SUR[n.fam]; n.dead = n.born + life <= 300 ? Math.round(n.born + life) : null; return n; }
function parentsOf(n) { if (!n.fa) { const b = n.born - 22 - n.q() * 10; n.fa = mkNode(n.fam, b, 0); n.mo = mkNode(n.fam + 3 + Math.floor(n.q() * 3), b + n.q() * 6 - 2, 1); n.fa.partner = n.mo; n.mo.partner = n.fa; const sib = Math.floor(n.q() * 2.4), kids = [n];
    for (let i = 0; i < sib; i++) { const sx = +(n.q() > 0.5), sN = mkNode(n.fam, n.born + 2 + i * 3, sx); sN.fa = n.fa; sN.mo = n.mo; kids.push(sN); } n.fa.kids = n.mo.kids = kids; } return [n.fa, n.mo]; }
function kidsOf(n) { if (!n.kids) { n.kids = []; const k = n.born + 24 > 296 ? 0 : 1 + Math.floor(n.q() * 2.6); if (k && !n.partner) { n.partner = mkNode(n.fam + 2 + Math.floor(n.q() * 4), n.born + n.q() * 6 - 3, 1 - n.sex); n.partner.partner = n; n.partner.kids = n.kids; }
    for (let i = 0; i < k; i++) { const b = n.born + 24 + i * 3 + n.q() * 3; if (b > 299) break; const c = mkNode(n.sex ? n.partner.fam : n.fam, b, +(n.q() > 0.5)); c.fa = n.sex ? n.partner : n; c.mo = n.sex ? n : n.partner; n.kids.push(c); } } return n.kids; }

function enterTree(p) { const start = p; let focus = start, view = 'river';
  enterInside(el => { el.innerHTML = inhead('The family river', 'A family') + `<div class="treegrid"><div><div class="stage treestage"><canvas></canvas></div></div><div class="card side"></div></div>`;
    const side = el.querySelector('.side'), cv = el.querySelector('canvas'); let nodes = [], hv = null;
    el.querySelectorAll('[data-view]').forEach(b => { b.onclick = () => { view = b.dataset.view; el.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', x === b)); card(); }; });
    function card() { const n = focus; side.innerHTML = `<div class="section-title" style="margin-top:0">In hand</div><div class="title">${n.name}</div><p>Born in year ${n.born}${n.dead ? `, died in year ${n.dead} at ${n.dead - n.born}` : `, ${300 - n.born} years old today`}. ${kidsOf(n).length ? `${kidsOf(n).length} ${kidsOf(n).length > 1 ? 'children' : 'child'}${n.partner ? ' with ' + n.partner.name : ''}.` : 'No children.'}</p>
      <div class="section-title">Genes</div>${GENES.map((g, i) => `<div class="row"><span>${g}</span><b>${n.genes[i].toFixed(2)}</b></div>`).join('')}
      <div class="readout">${view === 'tree' ? 'Roots go down to the parents and grandparents; branches go up to the children. Click anyone to take them in hand: the tree turns around them and the year of the island follows.' : 'One strand per person, from birth to death. Height is the wealth rank that year; the colour is happiness. A child\'s strand leaves the parent\'s.'}</div>
      <p style="margin-top:var(--sp-3)"><button class="mini">Open this life</button> <button class="mini" data-back>Back to the roots</button></p><p class="note">Invented family. In the app: the real lineage of the run.</p>`; }
    function layout() { nodes = []; const put = (n, x, y, lab) => { nodes.push({ n, x, y, lab }); return { x, y }; }; const links = [];
      const F = put(focus, 130, 100, true); if (focus.partner) put(focus.partner, 150, 100, true);
      const up = (n, x, y, dx, depth) => { parentsOf(n).forEach((a, i) => { const ax = x + (i ? dx : -dx), ay = y + 26; links.push([x, y, ax, ay, 0]); put(a, ax, ay, depth < 2); if (depth < 3) up(a, ax, ay, dx / 2, depth + 1); }); }; up(focus, F.x, F.y, 56, 1);
      const ks = kidsOf(focus); ks.forEach((k, i) => { const kx = 130 + (i - (ks.length - 1) / 2) * 62, ky = 64; links.push([F.x + (focus.partner ? 9 : 0), 96, kx, ky, 1]); put(k, kx, ky, true); const g = kidsOf(k); g.forEach((c, j) => { const gx = kx + (j - (g.length - 1) / 2) * 22, gy = 32; links.push([kx, ky - 8, gx, gy, 1]); put(c, gx, gy, false); }); });
      return links; }
    let links = layout(); card();
    toy.stage(cv, { w: 260, h: 190, onClick() { if (view === 'tree' && hv && hv.n !== focus) { focus = hv.n; f = clamp((Math.min(300, focus.dead || 300, focus.born + 40)) / 300); yearEl.value = Math.round(f * 300); links = layout(); card(); } },
      onFrame(s) { const c = s.ctx, t = T(); c.fillStyle = t.seaTop; c.fillRect(0, 0, 260, 190); c.fillStyle = t.earth; c.fillRect(0, 108, 260, 82); c.fillStyle = t.earthDark; c.fillRect(0, 176, 260, 14); c.fillStyle = t.sand; c.fillRect(0, 104, 260, 6); c.fillStyle = t.grass; c.fillRect(0, 100, 260, 6);
        if (view === 'river') { const all = [...new Set([...parentsOf(focus), ...parentsOf(focus)[0].kids, focus, ...kidsOf(focus), ...kidsOf(focus).flatMap(kidsOf)])], y0 = Math.min(...all.map(n => n.born)), X = yr => 16 + (yr - y0) / (300 - y0) * 228; c.fillStyle = t.card; c.fillRect(0, 0, 260, 190); toy.board(c, 3, 2, 254, 182, { title: `The ${SUR[focus.fam]} family: wealth rank, year ${y0} to 300` }); c.lineCap = 'round';
          all.forEach((n, i) => { const end = n.dead || 300, par = n.fa && all.includes(n.fa) ? n.fa : null, R0 = m => 0.5 + 0.3 * Math.sin(m.id * 2.1), rank = (m, yr) => clamp(R0(m) + 0.18 * Math.sin((yr - m.born) / 14 + m.id), 0.05, 0.95);
            for (let yr = n.born; yr < end; yr += 3) { const a = Math.min(1, (yr - n.born) / 18), r1 = par ? lerp(rank(par, yr), rank(n, yr), a) : rank(n, yr), y2 = Math.min(end, yr + 3), a2 = Math.min(1, (y2 - n.born) / 18), r2 = par ? lerp(rank(par, y2), rank(n, y2), a2) : rank(n, y2);
              c.strokeStyle = toy.happyColor(clamp(0.5 + 0.4 * Math.sin(yr / 20 + n.id))); c.lineWidth = n === focus ? 2.2 : 1.3; c.beginPath(); c.moveTo(X(yr), 170 - r1 * 140); c.lineTo(X(y2), 170 - r2 * 140); c.stroke(); }
            if (n.dead) toy.ellipse(c, X(end), 170 - rank(n, end) * 140, 1.5, 1.5, t.stoneShade); if (i < 6) toy.label(c, n.name.split(' ')[0], X(n.born) + 2, 170 - (par ? rank(par, n.born) : rank(n, n.born)) * 140 - 3, { size: 3.6, color: t.ink }); });
          toy.label(c, 'poorest', 8, 174, { size: 3.4, color: t.inkMuted }); toy.label(c, 'richest', 8, 30, { size: 3.4, color: t.inkMuted }); cv.style.cursor = 'default'; return; }
        c.lineCap = 'round'; links.forEach(([x1, y1, x2, y2, upw]) => { c.strokeStyle = upw ? t.trunk : t.woodLight; c.lineWidth = upw ? 1.4 : 1.1; c.beginPath(); c.moveTo(x1, y1); c.quadraticCurveTo(x1, y2 + (upw ? 10 : -10), x2, y2 + (upw ? 0 : -9)); c.stroke(); });
        hv = null; let best = 9; nodes.forEach(o => { if (s.mouse) { const d = Math.hypot(s.mouse.x - o.x, s.mouse.y - (o.y - 4)); if (d < best) { best = d; hv = o; } } });
        nodes.forEach(o => { const n = o.n, me = n === focus, k = me ? 3 : o.lab ? 2.2 : 1.6; if (me) { c.strokeStyle = t.card; c.lineWidth = 0.9; c.setLineDash([2, 1.5]); c.beginPath(); c.ellipse(o.x, o.y - 1, 12, 5, 0, 0, 7); c.stroke(); c.setLineDash([]); }
          toy.peg(c, o.x, o.y, { fam: n.fam, sex: n.sex, old: !!n.dead, k, lift: o === hv ? 1.5 : 0 }); n.genes.forEach((g, i) => { c.fillStyle = o.y > 104 ? t.woodLight : t.inkMuted; c.fillRect(o.x + 2.2 * k + i * 1.3, o.y - g * 5 * k * 0.7, 0.9, g * 5 * k * 0.7); });
          if (o.lab) toy.label(c, n.name.split(' ')[0], o.x, o.y + 6.5, { size: me ? 6 : 4.8, weight: me ? 600 : 500, color: o.y > 104 ? t.card : t.ink, align: 'center' }); });
        cv.style.cursor = hv ? 'pointer' : 'crosshair'; if (s.mouse) toy.tip(tipE, s.mouse, hv ? `<b>${hv.n.name}</b><br>born ${hv.n.born}${hv.n.dead ? ', died ' + hv.n.dead : ', alive'} · click to take in hand` : null); } });
    cv.addEventListener('pointerleave', () => { tipE.style.display = 'none'; });
  }, { x: 160, y: 84 }, 'tree'); }

/* ---------- the workbench: your own charts, side by side ---------- */
const VARS = ['Wealth rank', 'Happiness', 'Hunger', 'Work effort', 'Skill', 'Surviving children', 'Age at death', 'Patience gene'], XS = ['Year', 'Age', "Parents' wealth rank", ...VARS], GROUPS = ['Everyone', 'Bottom fifth', 'Top fifth', 'Women', 'Men', 'Generation 5 and later'];
const hashOf = str => { let h = 7; for (const ch of str) h = (h * 31 + ch.charCodeAt(0)) % 9973; return h / 9973; };
function enterBench() { enterInside(el => { const sel = (id, list) => `<label>${id}<select data-s="${id}">${list.map(x => `<option>${x}</option>`).join('')}</select></label>`;
  el.innerHTML = inhead('My workbench', 'Outside the story · your own charts') + `<div class="card builder"><div class="section-title" style="margin-top:0">Draw a new chart</div><div class="selrow">${sel('Show', VARS)}${sel('Against', XS)}${sel('For', GROUPS)}${sel('Compare with', ['nothing', 'world τ = 0.1', 'world τ = 0.3', 'the theory'])}<button class="pill" id="draw">Draw it</button></div><div class="benchyear"><b id="by"></b><input type="range" id="byr" min="0" max="300"></div></div><div class="sheets" id="pinned"></div><p class="note">Charts built here use invented curves. Pinned charts stay linked to the year of the island.</p>`;
  document.querySelectorAll('.sign').forEach(b => b.classList.toggle('on', b.id === 'benchsign')); const byr = el.querySelector('#byr'), by = el.querySelector('#by'); byr.value = Math.round(f * 300); by.textContent = 'Year ' + byr.value; byr.oninput = () => { f = byr.value / 300; yearEl.value = byr.value; touched = performance.now(); by.textContent = 'Year ' + byr.value; };
  const list = el.querySelector('#pinned'); const render = () => { list.innerHTML = pins.length ? '' : '<p style="color:var(--ink-soft)">Nothing here yet. Pin any board in the app (a peg carries it here), or draw a chart above.</p>';
    pins.forEach((o, i) => { const d = document.createElement('div'); d.className = 'sheet'; d.innerHTML = `<canvas class="board"></canvas><p>${o.note || 'Pinned from the island.'} <button class="mini danger">Remove</button></p>`; list.append(d); kit.chart(d.querySelector('canvas'), o); d.querySelector('button').onclick = () => { pins.splice(i, 1); $('pincount').textContent = pins.length ? `${pins.length} chart${pins.length > 1 ? 's' : ''}` : 'no chart yet'; render(); }; }); }; render();
  el.querySelector('#draw').onclick = () => { const g = Object.fromEntries([...el.querySelectorAll('select')].map(s => [s.dataset.s, s.value])), h1 = hashOf(g.Show + g.Against), h2 = hashOf(g.Against + g.For + g.Show), fn = x => clamp(0.5 + 0.32 * Math.sin(x * (1.5 + 3 * h1) + 6 * h2) * (0.4 + 0.6 * x)), cmp = g['Compare with'];
    pins.unshift({ title: `${g.Show} by ${g.Against.toLowerCase()} · ${g.For.toLowerCase()}`, fn, band: () => 0.05, color: ['money', 'love', 'food', 'work', 'school'][Math.floor(h1 * 5)], xl: g.Against === 'Year' ? ['year 0', '300'] : ['low', 'high'], x: g.Against === 'Year' ? () => f : undefined, rest: 0.5, fmt: (x, y) => y.toFixed(2),
      fn2: cmp === 'nothing' ? undefined : x => clamp(fn(x) + 0.12 * Math.sin(x * 4 + h2 * 9) - 0.06), l2: cmp === 'nothing' ? '' : cmp, note: `${g.Show}, ${g.For.toLowerCase()}${cmp === 'nothing' ? '' : ', dashed: ' + cmp}.` }); $('pincount').textContent = `${pins.length} chart${pins.length > 1 ? 's' : ''}`; render(); };
}, { x: 20, y: 180 }, 'bench'); }
$('benchsign').onclick = enterBench;
// boards measured while the room was still zooming in are re-measured once it has landed
inside.addEventListener('animationend', () => inside.querySelectorAll('canvas').forEach(c => { c.style.outline = '1px solid transparent'; c.style.width = '99.8%'; requestAnimationFrame(() => { c.style.width = ''; }); }));

/* ---------- search: find anything and zoom to it ---------- */
const find = document.querySelector('.find'), results = $('results');
const INDEX = [...huts.map(h => ({ label: h.n, kind: 'rule', run() { go(1); setTimeout(() => enterRoom(h), 60); } })), ...pegs.map(p => ({ label: p.name, kind: 'person', run() { go(4); f = clamp((p.born + 30) / 300, 0.02, 1); yearEl.value = Math.round(f * 300); touched = performance.now(); picked = p; p.age = Math.round(f * 300 - p.born); hover = null; personSheet(p); focusX = p.x; } })),
  ...Object.entries(places).map(([k, p]) => ({ label: p.title, kind: 'place', run() { go(3); placeSheet(k); } })), { label: 'My workbench', kind: 'charts', run: enterBench }];
find.oninput = () => { const q = find.value.trim().toLowerCase(), m = q ? INDEX.filter(x => x.label.toLowerCase().includes(q)).slice(0, 7) : []; results.innerHTML = m.map((x, i) => `<button class="row" data-i="${INDEX.indexOf(x)}"><span>${x.label}</span><small>${x.kind}</small></button>`).join(''); results.classList.toggle('hide', !m.length); };
results.onclick = e => { const b = e.target.closest('[data-i]'); if (!b) return; find.value = ''; results.classList.add('hide'); INDEX[+b.dataset.i].run(); };


/* =====================================================================================
   B4 additions: the family roots under the lifted island, more places that carry data,
   compare worlds and seeds on the time bar, casting chips, standing context, calmer captions.
   ===================================================================================== */

/* ---------- more objects in "The years" ---------- */
const early = houses.filter(h => h !== manor && h.born < 0.3);
const ROLE = new Map([[manor, { kind: 'manor', tip: '<b>The richest house</b><br>click: inequality over the years' }],
  [early[0], { kind: 'market', col: 'work', tip: '<b>The market</b><br>click: wages and what money is worth' }],
  [early[1], { kind: 'nursery', col: 'love', tip: '<b>The nursery</b><br>click: births and couples' }]]);
Object.assign(places, {
  market: { title: 'The market', topic: 'work', text: 'What an hour of work buys. Wages follow skill; when bread gets dear, the same wage buys less and money matters more.',
    chart: { title: 'Bread bought by one day of work', fn: x => 0.75 - 0.4 / (1 + Math.exp(-(x - 0.4) * 10)) + 0.08 * x, color: 'work', fmt: (x, v) => `year ${Math.round(x * 300)}: ${(v * 6).toFixed(1)} loaves` } },
  nursery: { title: 'The nursery', topic: 'love', text: 'Children born per woman. It falls when bread is dear and when parents are tired of caring.',
    chart: { title: 'Children per woman', fn: x => 0.8 - 0.42 / (1 + Math.exp(-(x - 0.38) * 11)), color: 'love', fmt: (x, v) => `year ${Math.round(x * 300)}: ${(v * 5).toFixed(1)} children` } } });
function noticeBoard(x, y) { const t = T(); ctx.fillStyle = t.woodDark; ctx.fillRect(x - 3.6, y - 7, 0.7, 7); ctx.fillRect(x + 2.9, y - 7, 0.7, 7); toy.card(ctx, x - 5, y - 11, 10, 6.5, { r: 1.2, lipH: 0.8, fill: t.woodLight, lip: t.wood }); ctx.fillStyle = t.card; ctx.fillRect(x - 3.8, y - 10, 3, 3.6); ctx.fillRect(x + 0.4, y - 10, 3.2, 2.2); }

let cmp = '', seeds = false; const split = { on: false };
/** A series over the years, with the compare world, the seeds and the rich/poor split read live. */
function seriesOpts(base) { const fn = base.fn; return { ...base, xl: ['year 0', '300'], x: () => f, fam: 2,
  get fn2() { return cmp ? x => clamp(fn(x) + (cmp === 'τ = 0.1' ? 0.08 : -0.07) * x * (1 + 0.3 * Math.sin(x * 5))) : undefined; }, get l2() { return cmp ? 'world ' + cmp : ''; },
  get more() { const m = []; if (seeds) [1, 2].forEach(k => m.push({ fn: x => clamp(fn(x) + 0.035 * Math.sin(x * 7 * k + k)), a: 0.45 }));
    if (split.on) m.push({ fn: x => clamp(fn(x) * 0.8 - 0.03), color: 'school', a: 0.95, w: 1, label: 'bottom fifth' }, { fn: x => clamp(fn(x) * 1.12 + 0.04), color: 'coral', a: 0.95, w: 1, label: 'top fifth' }); return m; } }; }
function seriesSheet(key, title, sub, col, text, base) { split.on = false; open(key, el => {
  el.innerHTML = head(title, sub, col) + `<p>${text}</p><div class="chips"><button class="chip on" data-split="0">Everyone</button><button class="chip" data-split="1">Rich and poor</button></div><div class="slot"></div><p>The peg stands at the year of the time bar. The dashed line and the faint lines follow the "compare with" and "3 seeds" switches of the time bar.</p>`;
  el.querySelectorAll('[data-split]').forEach(b => { b.onclick = () => { split.on = b.dataset.split === '1'; el.querySelectorAll('[data-split]').forEach(x => x.classList.toggle('on', x === b)); }; });
  addBoard(el.querySelector('.slot'), { ...seriesOpts(base), note: title + ', over the years.' }); }); }
function noticeSheet() { open('notice', el => { el.innerHTML = head('The notice board', 'Every series of this run') + '<p>The places on the island are shortcuts. Everything the run recorded is listed here, by topic.</p>' +
  kit.NOTIONS.map(([topic, list]) => `<div class="grouphead">${topic}</div>` + list.map(n => `<div class="row"><span>${n}</span><button class="mini" data-series="${n}">Open</button></div>`).join('')).join('');
  el.querySelectorAll('[data-series]').forEach(b => { b.onclick = () => { const n = b.dataset.series, h1 = hashOf(n), h2 = hashOf(n + 'x');
    seriesSheet('s' + n, n, 'Over the years', 'label', 'Median of everyone alive that year (invented curve in this mockup).', { title: n + ', median by year', fn: x => clamp(0.5 + 0.3 * Math.sin(x * (1.5 + 3 * h1) + 6 * h2) * (0.4 + 0.6 * x)), color: ['money', 'love', 'food', 'work', 'school'][Math.floor(h1 * 5)], fmt: (x, v) => `year ${Math.round(x * 300)}: ${v.toFixed(2)}` }); }; }); }); }
$('cmp').onchange = e => { cmp = e.target.value; }; $('seeds').onchange = e => { seeds = e.target.checked; };

/* ---------- casting: who is worth following ---------- */
let cast = null; const CASTS = { rich: { test: p => p.cls === 4, say: 'People of the top fifth.' }, fall: { test: p => p.fam === 2, say: 'The Moreau line: top fifth in year 90, bottom fifth today.' }, long: { test: p => p.fam === 0, say: 'The Varga line: 11 generations, the longest.' }, hungry: { test: p => p.need.hunger > 0.6, say: 'People whose most urgent need is food.' } };
document.querySelectorAll('[data-cast]').forEach(b => { b.onclick = () => { const on = cast !== CASTS[b.dataset.cast]; cast = on ? CASTS[b.dataset.cast] : null; document.querySelectorAll('[data-cast]').forEach(x => x.classList.toggle('on', on && x === b)); $('castsay').textContent = on ? cast.say : ''; }; });

/* ---------- the family roots: lift the island ---------- */
let under = 0, underT = 0, tfocus = null, tnodes = [], grow = 0, gene = -1, gpath = new Set(), knot = null;
const ROOT_Y = 92, ROOT_K = 0.68;
function buildRoots() { tnodes = []; const rec = (c, x, y, g) => { if (g > 5 || c.born <= 0) return; parentsOf(c).forEach((a, i) => { const ax = x + (i ? 1 : -1) * 88 / 2 ** g, ay = Math.min(189, ROOT_Y + (tfocus.born - a.born) * ROOT_K); tnodes.push({ n: a, child: c, x: ax, y: ay, g, px: x, py: y, side: i }); rec(a, ax, ay, g + 1); }); }; rec(tfocus, 160, 84, 1);
  gpath = new Set(); knot = null; if (gene >= 0) { let c = tfocus, step = 0; for (;;) { const nx = tnodes.find(o => o.child === c && o.side === (c.id + gene) % 2); if (!nx) break; gpath.add(nx); if (++step === 3) knot = nx; c = nx.n; } } }
function refocus(n) { tfocus = n; grow = 0; buildRoots(); f = clamp(Math.min(300, n.dead || 300, n.born + 40) / 300); yearEl.value = Math.round(f * 300); treeCard(); }
function liftIsland(p) { const n = mkNode(p.fam, p.born, p.sex, p.name); n.dead = null; if (!(p.age > 25 && p.kids)) n.kids = []; underT = 1; refocus(n); }
function putDown() { underT = 0; close(); }
function treeCard() { const n = tfocus, anc = tnodes.length, founders = tnodes.filter(o => o.n.born <= 0).length; open('tree', el => {
  el.innerHTML = head(n.name, 'In hand · the roots of a family') + `<p>${n.born <= 0 ? 'One of the founders' : 'Born in year ' + n.born}${n.dead ? `, died in year ${n.dead} at ${n.dead - n.born}` : ', alive today'}. ${kidsOf(n).length ? `${kidsOf(n).length} ${kidsOf(n).length > 1 ? 'children' : 'child'}${n.partner ? ' with ' + n.partner.name : ''}, standing on the edge of the island.` : 'No children.'}</p>
    <div class="readout"><b>How to read the roots.</b> Deeper is older: the lines in the soil are 50 years apart. A root has the colour of that ancestor's family, so a marriage is a root of another colour joining. Thick roots are the last three generations; hair roots go back ${founders ? 'to the founders' : 'further'}. ${anc} ancestors shown.</div>
    <div class="section-title">Follow a gene</div><div class="chips">${['none', ...GENES].map((g, i) => `<button class="chip ${gene === i - 1 ? 'on' : ''}" data-gene="${i - 1}">${g}</button>`).join('')}</div>
    <p>${gene < 0 ? 'Choose a gene: one thread lights up from this person down to the founder it came from.' : `The bright thread is the copy of <b>${GENES[gene]}</b> this person carries (${n.genes[gene].toFixed(2)}). The knot is where it mutated.`}</p>
    <div class="section-title">Move</div><p>Click anyone to take them in hand. Keys: ← father, → mother, ↑ first child, S spouse, Esc puts the island down.</p>
    <p><button class="pill" id="down">Put the island down</button> <button class="mini" id="river">Family river</button></p><p class="note">Invented family. In the app: the real lineage of the run, laid out by the server.</p>`;
  el.querySelectorAll('[data-gene]').forEach(b => { b.onclick = () => { gene = +b.dataset.gene; buildRoots(); treeCard(); }; });
  el.querySelector('#down').onclick = putDown; el.querySelector('#river').onclick = () => enterTree(tfocus); }); focusX = CX; }
addEventListener('keydown', e => { if (!underT || zoomT || !tfocus) return; const go2 = n => { if (n) { e.preventDefault(); refocus(n); } };
  if (e.key === 'Escape') putDown(); else if (e.key === 'ArrowLeft' && tfocus.born > 0) go2(parentsOf(tfocus)[0]); else if (e.key === 'ArrowRight' && tfocus.born > 0) go2(parentsOf(tfocus)[1]); else if (e.key === 'ArrowUp') go2(kidsOf(tfocus)[0]); else if (e.key.toLowerCase() === 's') go2(tfocus.partner); });

function medal(x, y, n, rad) { const t = T(); toy.ellipse(ctx, x, y + 0.5, rad + 0.9, rad + 0.9, t.earthDark); toy.ellipse(ctx, x, y, rad + 0.7, rad + 0.7, toy.famColor(n.fam)); toy.ellipse(ctx, x, y, rad * 0.62, rad * 0.62, n.dead ? t.hairOld : t.woodLight); }
function underworld(s, dt, u) { const t = T(), a = clamp((u - 0.3) / 0.5); if (!s.reduced) grow = Math.min(7, grow + dt * 2.6); else grow = 7;
  const half = y => 96 - (y - 44) / 150 * 44;
  toy.ellipse(ctx, 166, 192, 92 * u, 7 * u, toy.alpha(t.seaShadowRgb, 0.16 * u));
  ctx.globalAlpha = clamp(u * 1.6); ctx.fillStyle = t.earth; ctx.beginPath(); ctx.moveTo(160 - half(44), 44); ctx.lineTo(160 + half(44), 44); ctx.bezierCurveTo(160 + half(110), 110, 160 + half(170), 178, 160 + half(194) - 14, 194); ctx.lineTo(160 - half(194) + 14, 194); ctx.bezierCurveTo(160 - half(170), 178, 160 - half(110), 110, 160 - half(44), 44); ctx.fill();
  ctx.globalAlpha = a; ctx.lineCap = 'round';
  for (let Y = Math.floor((tfocus.born - 1) / 50) * 50; Y >= 0; Y -= 50) { const y = ROOT_Y + (tfocus.born - Y) * ROOT_K; if (y > 190) break; ctx.strokeStyle = t.earthDark; ctx.lineWidth = 0.4; ctx.beginPath(); ctx.moveTo(160 - half(y) + 4, y); ctx.lineTo(160 + half(y) - 4, y); ctx.stroke(); toy.label(ctx, `year ${Y}`, 160 - half(y) + 6, y - 1.2, { size: 3.4, color: t.woodLight }); }
  // the trunk root, from the island down to the person in hand
  ctx.strokeStyle = toy.famColor(tfocus.fam); ctx.lineWidth = 2.8; ctx.beginPath(); ctx.moveTo(160, 70); ctx.lineTo(160, 84); ctx.stroke();
  const W = [2.4, 1.8, 1.3, 0.6, 0.45];
  tnodes.forEach(o => { if (o.g > grow) return; const part = clamp(grow - o.g + 1), hot = hover && hover.ref === o.n, onG = gpath.has(o); ctx.globalAlpha = a * (gene >= 0 && !onG ? 0.5 : 1);
    ctx.strokeStyle = onG ? t.card : toy.famColor(o.n.fam); ctx.lineWidth = W[o.g - 1] + (hot ? 1 : 0) + (onG ? 0.9 : 0); const ex = lerp(o.px, o.x, part), ey = lerp(o.py, o.y, part);
    ctx.beginPath(); ctx.moveTo(o.px, o.py); ctx.quadraticCurveTo(lerp(o.px, o.x, 0.85), o.py + (o.y - o.py) * 0.25, ex, ey); ctx.stroke(); });
  tnodes.forEach(o => { if (o.g > grow - 0.6) return; const hot = hover && hover.ref === o.n, rad = o.g <= 2 ? 3 : o.g === 3 ? 2.1 : 1.1; ctx.globalAlpha = a * (gene >= 0 && !gpath.has(o) ? 0.55 : 1);
    if (o.g <= 3 || hot) medal(o.x, o.y, o.n, hot ? rad + 0.8 : rad); else toy.ellipse(ctx, o.x, o.y, rad, rad, toy.famColor(o.n.fam));
    if (o === knot) { toy.ellipse(ctx, o.x, o.y - rad - 2.2, 1.5, 1.5, t.card); toy.ellipse(ctx, o.x, o.y - rad - 2.2, 0.8, 0.8, t.coral); }
    if (o.g <= 2) toy.label(ctx, o.n.name.split(' ')[0], o.x, o.y + rad + 4.6, { size: 4, weight: 500, color: t.card, align: 'center' });
    hits.push({ x: o.x, y: o.y, r: o.g <= 3 ? 6 : 3.4, kind: 'node', ref: o.n, tip: `<b>${o.n.name}</b><br>${o.n.born <= 0 ? 'a founder' : 'born ' + o.n.born}${o.n.dead ? ', died ' + o.n.dead : ''} · ${['', 'parent', 'grandparent', 'great-grandparent', '4 generations back', '5 generations back'][o.g]}<br>click to take in hand` }); });
  ctx.globalAlpha = a; medal(160, 84, tfocus, 4.2); toy.label(ctx, tfocus.name.split(' ')[0], 168, 86, { size: 5, weight: 600, color: t.card });
  // the descendants stand on the edge of the island
  const ks = kidsOf(tfocus); ks.forEach((k, i) => { const kx = 160 + (i - (ks.length - 1) / 2) * 24 + (ks.length % 2 ? 0 : 0), ky = 67, hot = hover && hover.ref === k, g = kidsOf(k).length;
    ctx.strokeStyle = toy.famColor(k.fam); ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(160, 80); ctx.quadraticCurveTo(kx, 78, kx, ky); ctx.stroke(); toy.peg(ctx, kx, ky, { fam: k.fam, sex: k.sex, old: !!k.dead, k: 1.7, lift: hot ? 1.5 : 0 });
    toy.label(ctx, k.name.split(' ')[0] + (g ? ` +${g}` : ''), kx, ky - 13, { size: 3.8, weight: 600, color: t.ink, align: 'center' });
    hits.push({ x: kx, y: ky - 5, r: 7, kind: 'node', ref: k, tip: `<b>${k.name}</b><br>child, born ${k.born}${g ? ` · ${g} ${g > 1 ? 'children' : 'child'}` : ''}<br>click to take in hand` }); });
  ctx.globalAlpha = 1;
}
function peopleScene(s, dt) { under = lerp(under, underT, 0.09); if (under < 0.004) under = 0; const u = under, sc = 1 - 0.4 * u;
  if (u > 0.01 && tfocus) underworld(s, dt, u);
  ctx.save(); ctx.translate(160, lerp(CY, 22, u)); ctx.scale(sc, sc); ctx.translate(-160, -CY); const keep = hits; hits = [];
  village(s, dt, { f, paths: true, pick: u < 0.15, needs: u < 0.15, k: 1.7 }); const vh = hits; hits = keep; if (u < 0.15) hits.push(...vh); ctx.restore(); }
C[4].scene = peopleScene;

/* ---------- standing context and calmer captions ---------- */
const visited = new Set(), cap = document.querySelector('.cap2');
$('capbtn').onclick = () => cap.classList.toggle('small');
const CTX = ['World default · seed 42', 'The model · default values', 'All the worlds on this machine', 'World default · seed 42', 'World default · seed 42', 'World default · seed 42', 'Experiment: inheritance tax τ'];
setInterval(() => { const yr = [0, 5].includes(cur) ? ' · year 300' : cur === 3 || cur === 4 ? ` · year ${Math.round(f * 300)}` : ''; const txt = CTX[cur] + yr; if ($('ctxline').textContent !== txt) $('ctxline').textContent = txt; $('timecard').classList.toggle('hide', !(cur === 3 || (cur === 4 && !underT))); }, 200);
const go0 = go; go = function (i) { go0(i); cap.classList.toggle('small', visited.has(i)); visited.add(i); $('cmprow').classList.toggle('hide', i !== 3); $('castrow').classList.toggle('hide', i !== 4); $('timecard').classList.toggle('slim', i === 4); $('castsay').textContent = ''; cast = null; document.querySelectorAll('[data-cast]').forEach(x => x.classList.remove('on')); };

/* ---------- the climber: sits on the sign of the page you are on, climbs the rope when you change ---------- */
const climber = document.createElement('canvas'); climber.className = 'climber'; $('signs').append(climber); let seatTop = null, climbing = 0;
toy.stage(climber, { w: 13, h: 20, onFrame(s, dt) { const c = s.ctx; c.clearRect(0, 0, 13, 20); climbing = Math.max(0, climbing - dt);
  const sway = climbing ? Math.sin(s.t * 14) * 1.1 : 0, l = climbing ? toy.hop(s.t * 1.3, 0, 1.6) : toy.bob(s.t, 0, 0.35, 3);
  if (climbing) { const t = T(); c.strokeStyle = t.woodDark; c.lineWidth = 0.6; c.beginPath(); c.moveTo(6.5 + sway, 7 - l); c.lineTo(6.5, 0); c.stroke(); }
  toy.peg(c, 6.5 + sway, 19.4, { fam: 6, k: 1.9, lift: l }); } });
setInterval(() => { const on = document.querySelector('.sign.on'); if (!on) return; const top = on.offsetTop - 42; if (top === seatTop) return;
  const first = seatTop == null, dist = first ? 0 : Math.abs(top - seatTop), dur = first ? 0 : Math.min(1.6, 0.35 + dist / 260); seatTop = top; climbing = dur;
  climber.style.transitionDuration = dur + 's'; climber.style.top = top + 'px'; }, 120);

go(0);
