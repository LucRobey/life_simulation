/* The years (LAYOUT.md §4.3, APP.md §8.3 B1 B2 B10, M4 + M7b): the village in the year of the time bar,
 * seen through a lens.
 * - Village: the island with its seven places, the notice board, the graves and the trees (the
 *   scene's timeline, as in M4); its homes are the real followed households (the scene's `homes`),
 *   each drawn by its state (toy.home, toy.peg), on the spot of a stable slot.
 * - Any other lens: three islets sized by the share of the whole population, joined by two bridges;
 *   homes (household lenses) or people (person lenses) stand on the islet of their class and walk
 *   across the bridges when it changes. Signs and bridge counts come from the server.
 * The server places everything (classes, slots, counts, names, legends): this module only draws,
 * animates and formats numbers for tooltips.
 * God's hand: pointed things get a ring, places rise a little (A); click someone to follow them:
 * ring, flag, dotted trail and their story sheet (pattern: the hand picks one, the world keeps its trail). */
import * as toy from '../lib/toy.js';
import { hash } from './cover.js';
import * as shapes from '../lib/shapes.js';
import { newbornRoom } from './newborns.js';

const CX = 162, CY = 106, IR = 140, HOUSE_K = 1.6, TREE_K = 1.5, HOME_K = 1.3, LCY = 106;
const PLACES = {
  square: { x: CX - 76, y: CY + 4 }, board: { x: CX - 62, y: CY + 27 }, bakery: { x: CX - 50, y: CY - 30 },
  school: { x: CX + 46, y: CY - 34 }, market: { x: CX - 24, y: CY + 38 }, nursery: { x: CX + 22, y: CY + 40 },
  graveyard: { x: CX + 72, y: CY + 18 }, manor: { x: CX + 4, y: CY - 40 }, stand: { x: CX - 94, y: CY + 26 },
};
const STAND_K = 1.2;
const SIGN = { bakery: 'body', school: 'learning', market: 'money', nursery: 'family', manor: 'money' };
const CONDS = ['a ruin', 'a shack', 'a house', 'a nice house', 'a manor'];
const EDU = ['no school', 'basic school', 'advanced school'];
const far = (p, list, d) => list.every(q => Math.hypot(p.x - q.x, (p.y - q.y) * 1.4) > d);
const sun = (i, N) => { const a = i * 2.39996, d = Math.sqrt((i + 0.5) / N); return [d * Math.cos(a), d * Math.sin(a)]; };
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const WOMAN = 0;                                         // sex 0 = woman (src/lifesim/state.py); toy.peg wants 1 for a woman
export const pegSex = sex => (sex === WOMAN ? 1 : 0);

/* The village's layout, shared with The people (same homes on the same spots, M8). */
export const VILLAGE = { CX, CY, IR, HOUSE_K, TREE_K, HOME_K, PLACES };
/* the homes' spots: a sunflower spiral around the places, the first ones in the middle; `most` = the
   largest slot count of the run (lens.used), so the same run always gets the same spots */
export function villageSpots(most) {
  const spots = [], avoid = Object.values(PLACES), N0 = Math.max(most, 60);
  let spotI = 0;
  const spotsFor = n => { for (; spots.length < n && spotI < N0 * 12; spotI++) {
    const i = spotI, r = Math.sqrt((i + 0.5) / (N0 * 1.6)), a = i * 2.39996;
    const p = { x: CX - 6 + r * 100 * Math.cos(a), y: CY - 4 + r * 50 * Math.sin(a) };
    if (far(p, [...avoid, ...spots], 13)) spots.push({ x: p.x + (hash('h' + i) - 0.5) * 2, y: p.y + (hash(i + 'h') - 0.5) * 1.5 });
  } };
  spotsFor(most);
  return { spots, spotsFor };
}
export function villageTrees() {
  const treeSpots = [], avoid = Object.values(PLACES);
  for (let i = 0; treeSpots.length < 24 && i < 160; i++) {
    const a = hash('tree' + i) * 6.283, p = { x: CX + 106 * Math.cos(a), y: CY - 2 + 53 * Math.sin(a) };
    if (far(p, [...avoid, ...treeSpots], 12)) treeSpots.push({ ...p, ph: hash('ph' + i) * 6 });
  }
  return treeSpots;
}

/**
 * Mobility in the era of the shown year (B5): /api/rules/mobility/matrix, the era whose children
 * were born around the year o.year() (the whole run before the first era with enough families).
 * The board is the matrix (shapes.matrixBoard), then its memory, rank slope and IGE in words, the
 * eigenvalues in the note, "Walk into the mobility room" (o.go) and "Pin" (o.pin). The era follows
 * the year without asking the server again. Used by the richest house's sheet and the workbench.
 */
export function mobilityPart(box, o) {
  const f = v => v == null ? '–' : Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(2);
  const cv = el('canvas', 'board'), say = el('p', 'readout'), note = el('p', 'note');
  box.append(el('div', 'section-title', 'Who ends where, in the era of this year'), cv, say, note);
  let m = null, err = null, shown;
  const era = () => {
    if (!m) return null;
    const y = o.year ? o.year() : null, e = y == null ? null : m.eras.find(x => y >= x.from && y < x.to);
    return e || (y != null && m.eras.length && y >= m.eras[m.eras.length - 1].to ? m.eras[m.eras.length - 1] : null);
  };
  const words = e => {
    const name = `Children born ${e.from}–${e.to}`;
    if (e.too_few) return `${name}: ${e.say}.`;
    const ige = e.ige == null ? 'not measured yet (the digest is older than the app)' : `${f(e.ige)} ± ${f(e.ige_se)} over ${(e.n_ige ?? e.n_pairs).toLocaleString('en')} pairs (0 = the child's money forgets the parents', 1 = copies it in proportion)`;
    return `${name}: ${e.n_pairs.toLocaleString('en')} families. The origin is forgotten after about ${e.memory == null ? 'never' : f(e.memory) + ' generations'} (λ₂ = ${f(e.lambda2)}); `
      + `rank slope ${f(e.rank_slope)} (0 = no memory, 1 = rank inherited); elasticity of money (IGE) ${ige}.`;
  };
  const tell = () => {                                         // the era changed with the year: say it again
    const e = era();
    if (!m || e === shown) return e;
    shown = e;
    say.textContent = e ? words(e) : `Before the first era: the whole run instead. ${words({ ...m.all, from: m.eras.length ? m.eras[0].from : 0, to: m.eras.length ? m.eras[m.eras.length - 1].to : 0 })}`;
    const ev = (e && e.eigenvalues) || (m.all && m.all.eigenvalues);
    note.textContent = 'Each row is the parents\' wealth fifth when the child was 10, each column the child\'s fifth at 35–45; a darker cell is a more likely move, the ringed diagonal is staying. '
      + (ev ? `Eigenvalues of the matrix: ${ev.map(z => Array.isArray(z) ? (Math.abs(z[1]) > 1e-9 ? `${f(z[0])} ${z[1] < 0 ? '−' : '+'} ${f(Math.abs(z[1]))}i` : f(z[0])) : f(z)).join(', ')}.` : '');   // [re, im] pairs
    return e;
  };
  shapes.matrixBoard(cv, () => {
    if (err) return { say: err };
    if (!m) return null;
    const e = tell(), b = e || m.all;
    return b.too_few ? { say: `${b.say}` } : { P: b.P, title: e ? `Born ${e.from}–${e.to}` : 'Whole run', rows: m.rows, cols: m.cols,
      side: { x: m.eras.map(x => x.from), y: m.eras.map(x => x.too_few ? null : x.memory), xlabel: 'children born', ylabel: 'memory, generations', at: e ? m.eras.indexOf(e) : -1 } };
  }, { topic: 'money' });
  o.api(`rules/mobility/matrix?run=${encodeURIComponent(o.run || '')}`).then(d => { m = d; tell(); }).catch(e => { err = e.message; say.textContent = e.message; });
  const timer = setInterval(() => { if (!box.isConnected) clearInterval(timer); else tell(); }, 400);   // the words follow the year even off-screen
  const row = el('p');
  if (o.go) { const w = el('button', 'pill', 'Walk into the mobility room'); w.onclick = () => o.go('rules', { open: 'room:mobility' }); row.append(w, ' '); }
  if (o.pin) {
    const p = { kind: 'mobility', args: {}, title: 'Who ends where (mobility by era)', topic: 'money' }, b = el('button', 'pill');
    const state = () => { const on = o.pinned(p); b.textContent = on ? 'Pinned ✓' : 'Pin to my workbench'; b.disabled = on; };
    b.onclick = () => { o.pin(p); state(); }; state(); row.append(b);
  }
  if (row.childNodes.length) box.append(row);
}

export function make(scene, shell = {}) {
  const obj = id => scene.objects.find(o => o.id === id);
  const rows = scene.timeline, byYear = new Map(rows.map((r, i) => [r.year, i]));
  const people = scene.people, chips = scene.lenses || [];
  let lens = scene.lens, yi = rows.length - 1, row = rows[yi];
  const blocks = new Map([[lens.id + ':' + lens.gene, lens]]);

  const most = Math.max(6, ...lens.id === 'village' ? lens.used.map(u => u[0]) : [80]);
  const { spots, spotsFor } = villageSpots(most);
  const treeSpots = villageTrees();

  const view = { selected: null, sheetOpen: 0, hits: [], timeline: rows };
  const tf = { k: 1, x: 0, y: 0 };                      // the world shrinks left while a sheet is open
  const isl = [0, 1, 2].map(() => ({ cx: 160, r: 30, tcx: 160, tr: 30 }));
  const ents = new Map();
  let hover = null, pinned = null, trail = [], storyBox = null, story = null;

  /* ---------------- who is where this year ---------------- */
  const homesOf = i => scene.homes[i] || [];
  const hhOf = new Map();                                // person id -> household, this year
  const isPerson = () => lens.person;
  const keyOf = (id) => isPerson() ? 'p' + id : (hhOf.has(id) ? 'h' + hhOf.get(id) : null);
  function layoutIslets() {
    if (lens.id === 'village') return;
    const Y = lens.years[yi], tot = Y.n.reduce((a, b) => a + b, 0) || 1;
    const r = Y.n.map(v => 16 + 44 * Math.sqrt(v / tot)), gap = 15, w = 2 * (r[0] + r[1] + r[2]) + 2 * gap;
    let x = 164 - w / 2;
    r.forEach((ri, c) => { isl[c].tr = ri; isl[c].tcx = x + ri; x += 2 * ri + gap; });
    if (!isl.drawn) for (const I of isl) { I.cx = I.tcx; I.r = I.tr; }   // first time: no slide in from nowhere
    isl.drawn = true;
  }
  function onYear(fresh) {                              // a new year (or a new lens): every entity gets its class, maybe a path
    hhOf.clear();
    for (const h of homesOf(yi)) for (const m of h[3]) hhOf.set(m[0], h[0]);
    layoutIslets();
    const here = new Set();
    for (const [key, c] of lens.at[yi]) {
      const k = (isPerson() ? 'p' : 'h') + key; here.add(k);
      const e = ents.get(k);
      if (!e) {
        const from = isPerson() && ents.get('h' + hhOf.get(key));
        ents.set(k, { x: from ? from.x : null, y: from ? from.y : null, c, path: [], lens: lens.id });
        continue;
      }
      if (lens.id !== 'village' && !fresh && e.c !== c && e.lens === lens.id) {
        const up = c > e.c, path = [];
        for (let j = up ? e.c : e.c - 1; up ? j < c : j >= c; j += up ? 1 : -1) path.push({ j, up }, { j, up, end: true });
        e.path = path;
      }
      e.c = c; e.lens = lens.id;
    }
    for (const k of [...ents.keys()]) if (!here.has(k)) ents.delete(k);
    if (lens.id === 'village') spotsFor(Math.max(...lens.used[yi]));
    if (pinned) renderStory();
  }

  view.setYear = y => {                                 // the year asked, or the nearest one logged
    let i = byYear.get(y);
    if (i == null) i = rows.reduce((b, x, j) => Math.abs(x.year - y) < Math.abs(rows[b].year - y) ? j : b, 0);
    if (i !== yi || !ents.size) { const was = row.year; yi = i; row = rows[i]; onYear(false); gazette.crossed(was, row.year); }
  };
  view.row = () => ({ year: row.year, say: lens.id === 'village' ? `${row.say} · ${homesOf(yi).length} followed households` : lens.years[yi].say });

  /* ---------------- the lens chips (above the stage) ---------------- */
  const lensEl = document.getElementById('lenses'), geneEl = document.getElementById('genes');
  function chipRow(box, items, on, pick) {
    box.replaceChildren(...items.map(([k, text]) => {
      const b = el('button', 'chip' + (k === on ? ' on' : ''), text);
      b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', k === on);
      b.onclick = () => { [...box.children].forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-selected', x === b); }); pick(k); };
      return b;
    }));
    box.classList.remove('hide');
  }
  const traits = (chips.find(c => c.id === 'genes') || { traits: [] }).traits;
  function showChips() {
    if (!lensEl) return;
    if (!chips.length) { lensEl.classList.add('hide'); geneEl.classList.add('hide'); return; }   // the findings borrow the Village: no chips
    chipRow(lensEl, chips.map(c => [c.id, c.chip]), lens.id, id => setLens(id, lens.gene));
    chipRow(geneEl, traits.map(g => [g.id, `${g.name} ${g.id}`]), lens.gene, g => setLens('genes', g));
    geneEl.classList.toggle('hide', lens.id !== 'genes');
  }
  let asking = 0;
  async function setLens(id, gene) {
    const key = id + ':' + (id === 'genes' ? gene : lens.gene), mine = ++asking;
    let b = blocks.get(key) || blocks.get(id + ':' + gene);
    if (!b) {
      try { b = await shell.api(`lens/${id}?run=${encodeURIComponent(scene.context.run)}&gene=${encodeURIComponent(gene)}`); }
      catch (e) { if (shell.legend) shell.legend(e.message); return; }
      blocks.set(id + ':' + b.gene, b);
    }
    if (mine !== asking) return;
    lens = b; trail = [];
    geneEl && geneEl.classList.toggle('hide', id !== 'genes');
    onYear(true);
    if (shell.setLens) shell.setLens(lens.id, lens.gene);
    if (shell.legend) shell.legend(view.legend());
    if (shell.refreshBar) shell.refreshBar();
    if (shell.question) shell.question(lens.id === 'village' ? null : lens.q);
    if (pinned) { story = null; loadStory(); }
  }
  showChips();
  view.legend = () => lens.id === 'village' ? `${lens.legend} ${scene.legend}` : lens.legend;
  view.question = () => (lens.id === 'village' ? null : lens.q);

  /* ---------------- drawing ---------------- */
  function drawPeg(c, s, x, y, id, m, k) {
    const p = people[id], age = row.year - p[1], H = m[1] / 100, ph = (id * 0.618) % 1 * 6.28;
    const happy = m[2] === 0 && H >= 0.75 && !s.reduced;
    const lift = happy && Math.sin(s.t * 0.9 + ph) > 0.8 ? toy.hop(s.t, ph, 1.2) * k : 0;
    toy.peg(c, x, y, { color: toy.happyColor(H), sex: pegSex(p[0]), child: age < 16, old: age >= 60, k,
      slump: m[2] / 100, need: m[3], t: s.t + ph, lift });
  }
  const who = id => { const p = people[id], a = row.year - p[1]; return `${a < 16 ? (p[0] === WOMAN ? 'girl' : 'boy') : p[0] === WOMAN ? 'woman' : 'man'}, ${a}`; };
  const fed = m => m[7] > 0 ? ` · hunger ${(m[7] / 1000).toFixed(2)}` : '';
  function homeTip(h) {
    const ms = h[3].map(m => `${who(m[0])}: H ${(m[1] / 100).toFixed(2)}${fed(m)}`).join('<br>');
    const cls = lens.id !== 'village' && !isPerson() ? (ents.get('h' + h[0]) || {}).c : null;
    return `${CONDS[h[1]]}${cls != null ? ` on ${lens.names[cls]}` : ''}<br>${h[2] ? 'smoke: everyone ate enough' : 'no smoke: someone went short'}<br>${ms}<br><i>click to follow its eldest</i>`;
  }
  function personTip(id, m) {
    const p = people[id], gi = traits.findIndex(g => g.id === lens.gene), c = (ents.get('p' + id) || {}).c;
    const what = { genes: `${traits[gi] ? traits[gi].name : ''} ${(p[3 + gi] / 100).toFixed(2)}`, education: EDU[m[4]],
      age: `born in year ${p[1]}`, family: `${m[5]} living ${m[5] === 1 ? 'child' : 'children'}`, wage: `wage ${(m[6] / 100).toFixed(2)}` }[lens.id] || '';
    return `${what}${c != null ? ` · ${lens.names[c]}` : ''}<br>H ${(m[1] / 100).toFixed(2)}${fed(m)}<br><i>click to follow</i>`;
  }
  function pill(c, x, y, lines, size = 3.4) {
    const t = toy.tokens(); c.font = `600 ${size}px ${t.font}`;
    const w = Math.max(...lines.map(l => c.measureText(l).width)) + 4, h = lines.length * (size + 1) + 2;
    toy.card(c, x - w / 2, y - size - 0.6, w, h, { r: 1.4, lipH: 0.6 });
    lines.forEach((l, i) => toy.label(c, l, x, y + i * (size + 1), { size, weight: i ? 500 : 600, color: i ? t.inkSoft : t.ink, align: 'center' }));
    return { x, y: y - size - 0.6 + h / 2, w, h };
  }
  const bridgeEnds = j => [isl[j].cx + isl[j].r * 0.9, isl[j + 1].cx - isl[j + 1].r * 0.9];

  function step(s, dt, places) {                        // walk every entity toward its place (over the bridges)
    for (const [k, e] of ents) {
      const p = places.get(k); if (!p) continue;
      if (e.x == null || s.reduced) { e.x = p.xy[0]; e.y = p.xy[1]; e.path = []; continue; }
      const goal = e.path.length ? e.path[0] : null;
      let tx, ty;
      if (goal) { const [x0, x1] = bridgeEnds(goal.j); tx = goal.end ? (goal.up ? x1 : x0) : (goal.up ? x0 : x1); ty = LCY - 1; }
      else [tx, ty] = p.xy;
      const dx = tx - e.x, dy = ty - e.y, d = Math.hypot(dx, dy), st = Math.min(d, Math.max(50, d * 5) * dt);
      if (d > 0.01) { e.x += dx / d * st; e.y += dy / d * st; }
      if (goal && d < 1) e.path.shift();
    }
  }

  function village(c, s, mm, hits, items, places) {
    const t = toy.tokens(), bob = toy.bob(s.t, 0, 0.5);
    const at = (x, y, k, fn) => { c.save(); c.translate(x, y + bob); c.scale(k, k); fn(); c.restore(); };
    const g = toy.island(c, CX, CY + bob, IR, { side: 10 });
    const G = PLACES.graveyard;
    toy.ellipse(c, G.x, G.y - 2 + bob, 20, 9, t.sand);
    const ring = (id, x, y, rx) => {
      if (view.selected === id) toy.ring(c, x, y + bob, rx, { selected: true });
      else if (hover && hover.id === id) toy.ring(c, x, y + bob, rx); };
    const lift = id => (hover && hover.id === id && !s.reduced ? 1.2 : 0);
    const place = (id, x, y, r, draw) => { hits.push({ id, x, y: y - 6, r }); items.push({ y, d() { ring(id, x, y, r); draw(); } }); };
    for (const id of ['bakery', 'school', 'market', 'nursery', 'manor']) {
      const p = PLACES[id];
      place(id, p.x, p.y, 9, () => { at(p.x, p.y - lift(id), HOUSE_K, () => toy.house(c, 0, 0, id === 'nursery' ? 0 : id === 'manor' ? 2 : 1)); toy.signPost(c, p.x + 8, p.y + bob - 1, toy.topicColor(SIGN[id]), 0.8); });
    }
    place('square', PLACES.square.x, PLACES.square.y, 8, () => toy.well(c, PLACES.square.x, PLACES.square.y + bob - lift('square'), 1.2));
    place('board', PLACES.board.x, PLACES.board.y, 8, () => toy.noticeBoard(c, PLACES.board.x, PLACES.board.y + bob - lift('board'), 1.2, 5));
    const S = PLACES.stand;                                              // the Gazette: one paper on the pile per issue printed
    place('stand', S.x + 3, S.y, 9, () => toy.newsStand(c, S.x, S.y + bob - lift('stand'), STAND_K, gazette.printed(row.year)));
    boyItems(c, s, hits, items, g);
    hits.push({ id: 'graveyard', x: G.x, y: G.y - 3, r: 18 });
    items.push({ y: G.y - 12, d() { ring('graveyard', G.x, G.y - 1, 22); } });
    for (let i = 0, cols = 7; i < row.graves; i++) {
      const gx = G.x - 15 + (i % cols) * 5 + (Math.floor(i / cols) % 2) * 2.5, gy = G.y - 8 + Math.floor(i / cols) * 4.5;
      if (gy > G.y + 8) break;                                             // the graveyard is full: the count is in its sheet
      items.push({ y: gy, d() { toy.grave(c, gx, gy + bob, 1); } });
    }
    for (const tr of treeSpots.slice(0, row.trees)) items.push({ y: tr.y, d() { toy.tree(c, tr.x, tr.y + bob, TREE_K, toy.bob(s.t, tr.ph, 0.3, 5)); } });
    for (const [key, , slot] of lens.at[yi]) { const sp = spots[slot] || { x: g.cx, y: g.cy }; places.set('h' + key, { xy: [sp.x, sp.y + bob], k: HOME_K }); }
  }

  function islets(c, s, places) {
    const f = s.reduced ? 1 : Math.min(1, 0.1);
    for (const I of isl) { I.cx += (I.tcx - I.cx) * f; I.r += (I.tr - I.r) * f; }
    const gs = isl.map((I, k) => { const g = toy.island(c, I.cx, LCY, I.r, { side: 5 }); toy.isletMood(c, g, lens.moods[k], { t: s.t, phase: k }); return g; });
    for (let j = 0; j < 2; j++) toy.bridge(c, ...bridgeEnds(j), LCY - 0.5);
    const counts = [0, 0, 0]; for (const [, cl] of lens.at[yi]) counts[cl]++;
    const pre = isPerson() ? 'p' : 'h';
    for (const [key, cl, slot] of lens.at[yi]) {
      const g = gs[cl], room = Math.sqrt(Math.PI * g.rx * g.ry / Math.max(1, counts[cl])), [u, v] = sun(slot, lens.used[yi][cl]);
      places.set(pre + key, { xy: [g.cx + u * g.rx * 0.9, g.cy + (v * 0.72 + 0.2) * g.ry], k: Math.max(0.7, Math.min(1.5, room / 10)) });
    }
  }

  function signs(c, hits) {
    const Y = lens.years[yi];
    isl.forEach((I, k) => {
      const line2 = isPerson() ? `${Y.share[k]} % · ${Y.n[k]} · +${Y.in[k]} −${Y.out[k]}` : `${Y.share[k]} % · ${Y.n[k]} people`;
      const b = pill(c, I.cx, LCY - I.r * 0.55 - 14, [lens.names[k], line2]);
      hits.push({ id: 'islet-' + k, x: b.x, y: b.y, r: b.w / 2, islet: k });
      if (view.selected === 'islet-' + k) toy.ring(c, I.cx, LCY, I.r * 0.95, { ry: I.r * 0.5, selected: true });
    });
    if (lens.still) return;
    for (let j = 0; j < 2; j++) { const [x0, x1] = bridgeEnds(j); pill(c, (x0 + x1) / 2, LCY + 9, [`→ ${Y.bridges[j][0]}`, `← ${Y.bridges[j][1]}`], 3); }
  }

  view.frame = (s, dt) => {
    const c = s.ctx, t = toy.tokens();
    const k = Math.max(0.5, Math.min(1, 0.97 - view.sheetOpen));            // the world shrinks left, beside the sheet
    const vf = s.reduced ? 1 : Math.min(1, dt * 5), want = view.sheetOpen ? [k, 2, (1 - k) * 100] : [1, 0, 0];
    tf.k += (want[0] - tf.k) * vf; tf.x += (want[1] - tf.x) * vf; tf.y += (want[2] - tf.y) * vf;
    toy.sea(c, s.W, s.H, s.t);
    c.save(); c.translate(tf.x, tf.y); c.scale(tf.k, tf.k);
    const mm = s.mouse ? { x: (s.mouse.x - tf.x) / tf.k, y: (s.mouse.y - tf.y) / tf.k } : null;
    const hits = [], items = [], places = new Map();
    if (lens.id === 'village') village(c, s, mm, hits, items, places); else islets(c, s, places);
    step(s, dt, places);
    /* the homes and people, back to front with the places */
    const byHh = new Map(homesOf(yi).map(h => [h[0], h]));
    const pm = new Map(); for (const h of homesOf(yi)) for (const m of h[3]) pm.set(m[0], m);
    for (const [k, e] of ents) {
      const p = places.get(k); if (!p || e.x == null) continue;
      const kk = p.k;
      if (k[0] === 'p') {
        const id = +k.slice(1), m = pm.get(id); if (!m) continue;
        items.push({ y: e.y, d() { drawPeg(c, s, e.x, e.y, id, m, Math.min(kk, 1.1)); } });
        hits.push({ id: 'person:' + id, x: e.x, y: e.y - 3 * kk, r: 3.2 * kk, follow: id, label: who(id), tip: () => personTip(id, m) });
        continue;
      }
      const h = byHh.get(+k.slice(1)); if (!h) continue;
      const eldest = h[3].reduce((a, m) => people[m[0]][1] < people[a[0]][1] ? m : a)[0];
      items.push({ y: e.y, d() {
        if (hover && hover.id === 'home:' + h[0]) toy.ring(c, e.x, e.y + 1, 6 * kk);
        c.save(); c.translate(e.x, e.y); c.scale(kk, kk); toy.home(c, 0, 0, h[1], { smoke: !!h[2], t: s.t + h[0] * 0.37 }); c.restore();
        const n = h[3].length;
        h[3].forEach((m, j) => drawPeg(c, s, e.x + (j - (n - 1) / 2) * 2.5 * kk + 0.4 * kk, e.y + 2.6 * kk, m[0], m, kk * 0.8));
      } });
      hits.push({ id: 'home:' + h[0], x: e.x, y: e.y - 2 * kk, r: 5.5 * kk, follow: eldest, label: `Household ${h[0]}`, tip: () => homeTip(h) });
    }
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    if (lens.id === 'village') boySign(c, s, hits);
    if (pinned) follow(c, s);
    if (lens.id !== 'village') signs(c, hits);
    c.restore();
    view.hits = hits; view.mm = mm;
  };

  /* ---------------- follow one person ---------------- */
  function follow(c, s) {
    const k = keyOf(pinned.id), e = k && ents.get(k);
    if (e && e.x != null) {
      const last = trail[trail.length - 1];
      if (!last || Math.hypot(last[0] - e.x, last[1] - e.y) > 1.2) { trail.push([e.x, e.y]); if (trail.length > 600) trail.shift(); }
    }
    toy.trail(c, trail);
    if (e && e.x != null) toy.followMark(c, e.x, e.y, { t: s.t });
    else if (trail.length) {                                     // gone: a grave where the trail ends, if they died
      const end = people[pinned.id][2], [x, y] = trail[trail.length - 1];
      if (end >= 0 && row.year > end) toy.grave(c, x, y + 1, 1.1);
    }
  }
  const stories = new Map();
  async function loadStory() {
    const id = pinned && pinned.id; if (id == null) return;
    const key = `${lens.id}:${lens.gene}:${id}`;
    if (!stories.has(key)) stories.set(key, shell.api(`lens/${lens.id}/story/${id}?run=${encodeURIComponent(scene.context.run)}&gene=${lens.gene}`)
      .catch(e => { stories.delete(key); return { title: 'Their story', events: [], note: e.message }; }));
    const st = await stories.get(key);
    if (!pinned || pinned.id !== id) return;
    story = st; renderStory();
  }
  function renderStory() {
    if (!storyBox || !story) return;
    const now = story.events.filter(([y]) => y <= row.year), more = story.events.some(([y]) => y > row.year);
    const chip = (chips.find(x => x.id === lens.id) || {}).chip || lens.id;
    storyBox.replaceChildren(el('div', 'section-title', `Following one person · ${chip}`), el('div', 'title', story.title),
      ...now.map(([y, w]) => { const p = el('p'); p.append(el('b', null, String(y)), ` · ${w}`); return p; }));
    if (!now.length) storyBox.append(el('p', null, 'Not born yet in this year: press Play.'));
    if (more) storyBox.append(el('p', 'note', 'Press Play to see what comes next.'));
    storyBox.append(el('p', 'note', `${story.note} The dotted trail is their path; a grave ends it.`));
    const stop = el('button', 'pill', 'Stop following'); stop.onclick = () => shell.closeSheet && shell.closeSheet();
    const life = el('button', 'pill', 'Open their life →'), id = pinned.id;                 // Z4 in The people (M8)
    life.onclick = () => shell.go && shell.go('people', { open: 'person:' + id, year: String(row.year) });
    storyBox.append(life, ' ', stop);
  }
  function pick(id) {
    const sh = shell.sheet && shell.sheet('topic-family');
    if (!sh) return;
    pinned = { id }; trail = []; story = null;
    storyBox = el('div'); sh.append(storyBox);
    storyBox.append(el('p', 'note', 'Reading their life…'));
    loadStory();
  }
  view.closed = () => { pinned = null; trail = []; storyBox = null; story = null; gazette.close(); };

  /* ---------------- the Gazette (B7, M11): the stand, the paper boy, the front page ----------------
   * The server writes every word (/api/gazette); here: the pile (issues printed by the shown year), the
   * boy who runs out with each new front page while Play crosses an issue (reduced motion: the sign
   * alone, over the stand), the front page in the stand's sheet with its strip of papers, and the
   * time-lapse "Read through the years" (any click stops it). */
  const gazette = (() => {
    const G = scene.gazette || { years_per_issue: 10, boy_seconds: 3, flip_seconds: 4 };
    const P = G.years_per_issue, run = scene.context.run, now = () => performance.now() / 1000;
    let list = null, listErr = null, boy = null, box = null, shown = -1, flip = null;
    const pages = new Map();
    const ask = () => shell.api ? shell.api(`gazette?run=${encodeURIComponent(run)}`) : Promise.reject(new Error('no server'));
    const listed = ask().then(d => { list = d.issues; return list; }).catch(e => { listErr = e.message; return null; });
    const page = k => {
      if (!pages.has(k)) pages.set(k, shell.api(`gazette?run=${encodeURIComponent(run)}&issue=${k}`).catch(e => { pages.delete(k); throw e; }));
      return pages.get(k);
    };
    const issueOf = y => { const k = Math.floor(y / P); return list ? Math.max(0, Math.min(list.length - 1, k)) : k; };
    const me = {
      /* papers on the pile: the issues whose last year is at or before the shown year */
      printed: y => list ? list.filter(i => i.years[1] <= y).length : Math.floor((y + 1) / P),
      crossed(was, y) {                                  // the year moved: a new issue printed while Play runs -> the boy
        const n0 = me.printed(was), n1 = me.printed(y);
        if (n1 > n0 && shell.playing && shell.playing() && list && list[n1 - 1]) {
          const t = now(), dur = G.boy_seconds;
          const keep = boy && t - boy.start < dur ? Math.min(t - boy.start, 0.15 * dur) : 0;   // already out: he stays on the edge
          boy = { start: t - keep, text: list[n1 - 1].lead, issue: n1 - 1 };
        }
        if (box && box.isConnected && issueOf(y) !== shown) render(issueOf(y));
      },
      boy: () => boy,
      open(sh) {
        box = el('div'); sh.append(box);
        box.append(el('p', 'note', 'Printing the Gazette…'));
        listed.then(() => { if (box && box.isConnected) render(issueOf(row.year)); });
      },
      close() { stopFlip(); box = null; shown = -1; },
    };

    /* the boy's path: out of the stand (first 15 %), up the island's left edge and back (to 85 %), home
       (the left edge stays clear of the caption and the time bar) */
    me.where = (g, f) => {
      const S = PLACES.stand, home = [S.x + 4, S.y + 3];
      const a0 = Math.atan2((S.y - g.cy) / g.ry, (S.x - g.cx) / g.rx), edge = a => [g.cx + Math.cos(a) * g.rx * 0.93, g.cy + Math.sin(a) * g.ry * 0.9];
      const e0 = edge(a0);
      if (f < 0.15) { const u = f / 0.15; return { xy: [home[0] + (e0[0] - home[0]) * u, home[1] + (e0[1] - home[1]) * u], dir: -1 }; }
      if (f < 0.85) { const u = (f - 0.15) / 0.7, a = a0 + 0.75 * Math.sin(Math.PI * u); return { xy: edge(a), dir: u < 0.5 ? -1 : 1 }; }
      const u = (f - 0.85) / 0.15; return { xy: [e0[0] + (home[0] - e0[0]) * u, e0[1] + (home[1] - e0[1]) * u], dir: 1 };
    };

    function link(text, people) {                      // the names of a story, as links to their lives in The people
      const frag = document.createDocumentFragment(), names = [...new Map(people.map(p => [p.name, p])).values()].sort((a, b) => b.name.length - a.name.length);
      if (!names.length) { frag.append(text); return frag; }
      const re = new RegExp(names.map(p => p.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'g'), by = new Map(names.map(p => [p.name, p]));
      let at = 0;
      for (const m of text.matchAll(re)) {
        frag.append(text.slice(at, m.index));
        const p = by.get(m[0]), a = el('a', 'who', m[0]);
        a.href = `#/people?run=${encodeURIComponent(run)}&year=${row.year}&open=person:${p.id}`;
        a.title = `Open the life of ${p.name} in The people`;
        frag.append(a); at = m.index + m[0].length;
      }
      frag.append(text.slice(at));
      return frag;
    }
    function story(s, lead) {
      const d = el('div', lead ? 'leadstory' : 'story'), h = el(lead ? 'h3' : 'h4'), p = el('p');
      h.append(link(s.title, s.people)); p.append(link(s.text, s.people));
      d.append(h, el('span', 'why', s.why), p);
      return d;
    }
    async function render(k) {
      if (!box) return;
      shown = k;
      if (!list) { box.replaceChildren(el('p', 'claim', listErr || 'The Gazette could not be printed.')); return; }
      const strip = el('div', 'papers');
      list.forEach(i => {
        const b = el('button', (i.issue === k ? 'on' : '') + (i.years[1] > row.year ? ' later' : ''), String(i.number));
        b.title = `No. ${i.number} · years ${i.years[0]}–${i.years[1]}: ${i.lead}`;
        b.setAttribute('aria-label', b.title);
        b.onclick = () => { stopFlip(); if (shell.setYear) shell.setYear(i.years[1]); if (shown !== i.issue) render(i.issue); };
        strip.append(b);
      });
      const read = el('button', 'pill', flip ? 'Stop reading' : 'Read through the years');
      read.onclick = () => { if (flip) stopFlip(); else if (performance.now() - stoppedAt > 400) startFlip(); };   // the click that stopped it does not restart it
      const row_ = el('p'); row_.append(read);
      let d;
      try { d = await page(k); } catch (e) { if (shown === k && box) box.replaceChildren(strip, el('p', 'claim', e.message)); return; }
      if (shown !== k || !box) return;
      const paper = el('div', 'gazette'), mast = el('div', 'mast'), sm = el('small');
      sm.append(el('span', null, `No. ${d.number} of ${d.count}`), el('span', null, `Years ${d.years[0]}–${d.years[1]}`));
      mast.append(sm, el('b', null, d.name));
      paper.append(mast);
      if (d.quiet) paper.append(el('div', 'quiet', 'A quiet decade'));
      else {
        paper.append(story(d.lead, true));
        const cols = el('div', 'cols'); d.shorts.forEach(s => cols.append(story(s, false))); paper.append(cols);
      }
      const nb = el('div', 'numbers'); nb.append(el('span', 't', 'The numbers'));
      for (const [a, b] of d.numbers) nb.append(el('span', null, a), el('b', null, b));
      paper.append(nb);
      const note = el('p', 'note', `Under each headline, the rule that chose it. A story's place on the page is its score: the share of this run's issues where the same rule found something no bigger. Click a name to open that life.`);
      box.replaceChildren(strip, paper, row_, note);
      const on = strip.querySelector('.on'); if (on) on.scrollIntoView({ block: 'nearest', inline: 'center' });
    }

    /* the time-lapse: one page every flip_seconds, the shared year and the village following */
    let stopper = null, stoppedAt = -1e9;
    function startFlip() {
      if (!list || !list.length) return;
      let k = shown >= list.length - 1 ? 0 : Math.max(0, shown);
      const show = () => { if (shell.setYear) shell.setYear(list[k].years[1]); if (shown !== k) render(k); };
      show();
      flip = setInterval(() => { if (!box || !box.isConnected || k >= list.length - 1) return stopFlip(); k++; show(); }, G.flip_seconds * 1000);
      stopper = () => stopFlip();
      setTimeout(() => { if (flip) addEventListener('pointerdown', stopper, { capture: true, once: true }); }, 0);   // any click stops it
      render(shown);
    }
    function stopFlip() {
      if (!flip) return;
      clearInterval(flip); flip = null; stoppedAt = performance.now();
      if (stopper) removeEventListener('pointerdown', stopper, { capture: true });
      stopper = null;
      if (box && box.isConnected) { const b = [...box.querySelectorAll('button.pill')].find(x => x.textContent === 'Stop reading'); if (b) b.textContent = 'Read through the years'; }
    }
    return me;
  })();

  /* the boy on the island (Play crossed an issue): drawn among the houses, back to front */
  function boyItems(c, s, hits, items, g) {
    const b = gazette.boy(); if (!b || s.reduced) return;
    const age = performance.now() / 1000 - b.start, dur = (scene.gazette || {}).boy_seconds || 3;
    if (age > dur) return;
    const w = gazette.where(g, age / dur), [x, y] = w.xy;
    b.at = [x, y];
    items.push({ y, d() { toy.paperBoy(c, x, y, { t: s.t, run: true, dir: w.dir, k: 1.1 }); } });
    hits.push({ id: 'stand', x, y: y - 4, r: 5 });
  }
  /* the boy's sign (or, with reduced motion, the sign alone over the stand), on top of everything */
  function boySign(c, s, hits) {
    const b = gazette.boy(); if (!b) return;
    const age = performance.now() / 1000 - b.start, dur = (scene.gazette || {}).boy_seconds || 3;
    if (age > dur) return;
    const S = PLACES.stand, bob = toy.bob(s.t, 0, 0.5);
    const [x, y] = s.reduced || !b.at ? [S.x, S.y + bob - 16] : [b.at[0], b.at[1] - 8];
    const r = toy.paperSign(c, Math.max(40, Math.min(280, x)), Math.max(16, y), b.text, { maxW: 72, size: 3.4 });
    hits.push({ id: 'stand', x: r.x, y: r.y, r: r.w / 2 });
  }

  /* ---------------- the hand ---------------- */
  view.hover = s => {
    const mm = s.mouse ? { x: (s.mouse.x - tf.x) / tf.k, y: (s.mouse.y - tf.y) / tf.k } : null; hover = null;
    if (!mm) return null;
    let best = Infinity;
    for (const h of view.hits) { const d = Math.hypot(mm.x - h.x, (mm.y - h.y) * (h.follow ? 1 : 1.3)); if (d < h.r && d < best) { best = d; hover = h; } }
    if (!hover) return null;
    if (hover.islet != null) return lens.islets[hover.islet];
    if (hover.follow != null) return { id: hover.id, label: hover.label, tip: hover.tip() };
    return obj(hover.id);
  };
  view.click = (s, o) => {
    if (hover && hover.follow != null) return pick(hover.follow);
    if (hover && hover.islet != null && shell.openObj) shell.openObj(lens.islets[hover.islet]);
  };
  /* an islet's sheet: the year shown, with its expected stay pooled over the last years */
  view.sheetPart = (sh, o) => {
    if (o.sheet && o.sheet.gazette) return gazette.open(sh);
    if (!o.id.startsWith('islet-')) return;
    const k = +o.id.slice(6), Y = lens.years[yi], st = Y.stay[k];
    const box = el('div', 'stats');
    for (const [a, b] of [[`Year ${row.year}`, `${Y.n[k]} people · ${Y.share[k]} %`], ['Arrived · left', `+${Y.in[k]} · −${Y.out[k]}`],
      ['Expected stay, last years pooled', st == null ? 'nobody left' : `${st} years`]]) { const s = el('div', 'stat'); s.append(el('small', null, a), el('b', null, b)); box.append(s); }
    sh.append(box);
  };
  view.where = id => { const h = view.hits.find(x => x.id === id); return h ? { x: (h.x * tf.k + tf.x) / 320, y: (h.y * tf.k + tf.y) / 200 } : null; };
  /* the richest house's second board (B5, `also: ["B5"]` in the scene): the mobility of the shown year's era */
  const adopt = () => { const room = shell.walkIn(view.where('nursery'), 'newborns'); newbornRoom(room, { ...shell, year: row.year }); };
  view.openAddress = open => { if (open !== 'newborns') return false; adopt(); return true; };   // G2: a kept address
  view.sheetEnd = (sh, o, sh2) => {
    if (o.id === 'nursery') {                                            // G2 (M13): the game starts here
      const b = el('button', 'pill', 'Adopt a newborn'), p = el('p'); b.onclick = adopt; p.append(b);
      sh.append(el('div', 'section-title', 'A game'), el('p', null, 'Eight babies in their cradles. Adopt the one with the best life ahead, then watch.'), p);
    }
    if (!((o.also || (o.sheet && o.sheet.also) || []).includes('B5'))) return;
    mobilityPart(sh, { api: sh2.api, run: scene.context.run, year: sh2.yearNow, go: sh2.go, pin: sh2.pin, pinned: sh2.pinned });
  };
  onYear(true);
  return view;
}
