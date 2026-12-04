/* The findings (LAYOUT.md §4.5, APP.md §8.3 P1 P3 Z2, M5): what emerged, and is it real?
 * The island is the village of the shared year (drawn by years.js from the scene's one `village`
 * row, no time bar); a flag stands where each finding lives (the place comes from the server).
 * A flag says its verdict three times: colour, a mark on the cloth, and its word when pointed at.
 * Only supported and refuted findings get a flag (M7); every finding has a sheet, an evidence card.
 * The notice board lists every finding with chips by verdict and by topic (P5) and walks into the
 * rooms: the hypothesis board (P6, M7), Gene fate (P1), Winners by criterion (P3), the Breeding bench (Z2).
 * God's hand: pegs turn toward the mouse (F, from the village); a pointed flag rises and shows its
 * word (A); the selected flag keeps a ring while its sheet is open. Idle: the cloths flutter. */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';
import * as years from './years.js';

const VERDICT = { supported: ['work', 'ok'], refuted: ['danger', 'no'], undecided: ['stoneShade', 'wait'], 'not testable yet': ['stoneShade', 'wait'] };
const CLS = { supported: 'ok', refuted: 'no', undecided: 'wait', 'not testable yet': 'wait' };
const pill = (verdict, word) => el('span', 'verdict ' + (CLS[verdict] || 'wait'), word || verdict);
let byId = {};                       // the scene's objects, for the evidence cards opened inside a room
const FLAG_K = 2.6;                  // taller than the roofs, as in the mockup
/* where the flags of one place stand around it (logical units from the place's foot), first ones first */
const SPOTS = [[9, 2], [-10, 3], [14, -5], [-14, -4], [4, 8], [-5, 9], [18, 4], [-18, 5]];
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const q = v => encodeURIComponent(v ?? '');

export function make(scene) {
  byId = Object.fromEntries(scene.objects.map(o => [o.id, o]));
  const base = years.make({ ...scene, timeline: [scene.village] });
  const count = {};
  const flags = scene.objects.filter(o => o.kind === 'flag').map((o, i) => ({ o, i, n: (count[o.place] = (count[o.place] ?? -1) + 1), lift: 0 }));
  const view = { selected: null, sheetOpen: 0, shift: 0, hits: [] };
  let hover = null, flagHits = [];

  view.frame = (s, dt) => {
    base.selected = flags.some(f => f.o.id === view.selected) ? null : view.selected; base.sheetOpen = view.sheetOpen;
    base.frame(s, dt);
    view.shift = base.shift;
    const c = s.ctx, t = toy.tokens(), bob = toy.bob(s.t, 0, 0.5), at = Object.fromEntries(base.hits.map(h => [h.id, h]));
    c.save(); c.translate(base.shift, 0);
    const hits = [], items = [];
    for (const f of flags) {
      const h = at[f.o.place] || at.board; if (!h) continue;
      const [dx, dy] = SPOTS[f.n % SPOTS.length], x = h.x + dx, y = h.y + 6 + dy;
      const on = (hover && hover.f === f) || view.selected === f.o.id;
      f.lift = toy.lerp(f.lift, on && !s.reduced ? 2 : 0, 0.2);
      hits.push({ f, id: f.o.id, x: x + 2 * FLAG_K, y: y - 8 * FLAG_K, r: 4 * FLAG_K });
      const [col, mark] = VERDICT[f.o.verdict] || VERDICT['not testable yet'];
      items.push({ y, d() {
        if (view.selected === f.o.id) toy.ring(c, x + 0.4, y + bob, 2.5 * FLAG_K, { selected: true });
        toy.flag(c, x, y + bob, t[col], { k: FLAG_K, t: s.t, phase: f.i * 1.7, mark, lift: f.lift, word: on ? f.o.verdict : null });
      } });
    }
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    c.restore();
    flagHits = hits; view.hits = hits;
  };

  view.hover = s => {
    const place = base.hover(s);
    const mm = s.mouse ? { x: s.mouse.x - base.shift, y: s.mouse.y } : null; hover = null;
    if (mm) { let best = Infinity; for (const h of flagHits) { const d = Math.hypot(mm.x - h.x, mm.y - h.y); if (d < h.r && d < best) { best = d; hover = h; } } }
    return hover ? hover.f.o : place;
  };
  view.where = id => { const h = flagHits.find(x => x.id === id); return h ? { x: (h.x + base.shift) / 320, y: h.y / 200 } : base.where(id); };
  view.sheetPart = (sh, o, shell) => o.id === 'board' ? noticeBoard(sh, o, shell) : evidence(sh, o, shell);
  view.room = room;
  return view;
}

/* ------------------------------------------------------------------ a flag's sheet: the evidence card */
let wantGene = null;                                     // set by an evidence card before it walks into Gene fate

function evidence(sh, o, shell, inRoom = false) {
  const ev = o.sheet && o.sheet.evidence; if (!ev) return;
  const box = el('div', 'evidence'), b = ev.board, cv = el('canvas', 'board');
  box.append(pill(ev.verdict, ev.word), cv);
  let data = null;
  const fail = e => box.append(el('p', 'note', e.message));
  if (b.kind === 'fate') {
    shapes.funnelBoard(cv, () => data && data.funnel, { at: () => data && data.peg != null ? data.funnel.x[data.peg] : null });
    shell.api(`genes/fate/${q(b.gene)}?run=${q(shell.run)}&year=${q(shell.year)}`).then(d => { data = d; box.insertBefore(el('p', 'note', d.funnel.note), dl); }).catch(fail);
  } else if (b.kind === 'winners') {
    shapes.dotWhisker(cv, () => data);
    shell.api(`winners?run=${q(shell.run)}`).then(d => {
      if (!d.testable) return fail(new Error(d.say));
      data = { title: `${d.columns[0].title}: their character`, rows: d.columns[0].rows };
      box.insertBefore(el('p', 'note', d.note), dl);
    }).catch(fail);
  } else if (b.kind === 'hypothesis') {
    if (b.z.length) {
      data = { labels: b.labels, names: b.names, z: b.z, flag: b.flag, grey: b.flag, ylabel: 'z of the test (+ = as predicted)' };
      shapes.zBars(cv, () => data, { topic: b.topic });
    } else cv.remove();
  } else {
    data = { labels: b.genes.map(g => b.short[g]), names: b.genes.map(g => b.names[g]), z: b.genes.map(g => b.Z[g]),
      flag: b.flag, grey: 2, ylabel: 'pooled Z of each gene' };
    shapes.zBars(cv, () => data);
  }
  const dl = el('dl'), hyp = b.kind === 'hypothesis';
  dl.append(el('dt', null, hyp ? 'The test' : 'Effect against drift'), el('dd', null, ev.effect),
    el('dt', null, hyp ? 'Why it is here' : 'Why this flag'), el('dd', null, `${ev.why} ${ev.here}`));
  if (hyp && b.z.length) dl.append(el('dd', null, `The board: one bar per part of the test, its z; grey while |z| < ${b.flag}, dashes at ±${b.flag} (the verdict's line).`));
  box.append(dl);
  const walk = { P1: ['fate', 'Walk into Gene fate'], P3: ['winners', 'Walk into Winners by criterion'],
    P6: ['hypotheses', 'Walk into the hypothesis board'] }[ev.lens];
  if (walk && !(inRoom && ev.lens === 'P6')) {
    const p = el('p'), w = el('button', 'pill', walk[1]);
    w.onclick = () => { wantGene = b.gene || (b.genes && b.genes[0]) || null; shell.room(walk[0]); };
    p.append(w); box.append(p);
  }
  sh.append(box);
}

/* ------------------------------------------------------------------ the notice board: the rooms and P5, every finding with chips */
function noticeBoard(sh, o, shell) {
  const d = o.sheet; if (!d.findings) return;
  sh.append(el('div', 'section-title', 'Rooms'));
  for (const it of d.rooms) {
    const r = el('button', 'row'), sp = el('span', null, it.label); sp.append(el('br'), el('small', null, it.value)); r.append(sp);
    r.onclick = () => shell.room(it.open); sh.append(r);
  }
  sh.append(el('div', 'section-title', 'Every finding, the strongest first'));
  const vchips = el('div', 'chips'), tchips = el('div', 'chips'), list = el('div'), say = el('p', 'note');
  const want = { verdict: null, topic: null };
  const chip = (kind, c, box) => {
    const b = el('button', 'chip', `${c.label} ${c.n}`); b.dataset.id = c.id;
    if (kind === 'topic') { b.classList.add('topic-' + c.id); b.prepend(el('i')); }
    b.onclick = () => { want[kind] = want[kind] === c.id ? null : c.id; draw(); };
    box.append(b);
  };
  d.chips.verdicts.forEach(c => chip('verdict', c, vchips)); d.chips.topics.forEach(c => chip('topic', c, tchips));
  sh.append(vchips, tchips, say, list);
  function draw() {
    vchips.querySelectorAll('.chip').forEach(b => b.classList.toggle('on', b.dataset.id === want.verdict));
    tchips.querySelectorAll('.chip').forEach(b => b.classList.toggle('on', b.dataset.id === want.topic));
    const rows = d.findings.filter(it => (!want.verdict || it.verdict === want.verdict) && (!want.topic || it.topic === want.topic));
    say.textContent = `${rows.length} of ${d.findings.length} findings` + (want.verdict || want.topic ? ` (${[want.verdict, want.topic].filter(Boolean).join(', ')}); click a chip again to show all.` : '; a chip keeps only its verdict or its topic.');
    list.replaceChildren(...rows.map(it => {
      const r = el('button', 'row'), sp = el('span', null, it.label); sp.append(el('br'), pill(it.verdict, it.word)); r.append(sp);
      r.onclick = () => shell.sheet(it.open); return r;
    }));
  }
  draw();
}

/* ------------------------------------------------------------------ the rooms */
function head(roomEl, shell, panel, title) {
  roomEl.classList.add('topic-genes');
  const h = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div');
  back.onclick = shell.back;
  tt.append(el('small', null, `A room of The findings · ${panel}`), el('div', 'title', title));
  h.append(back, tt); roomEl.append(h);
}

/** Fill a room of The findings. shell = {api(path), run, year, back(), open(id), room(id), pin(p), pinned(p)}. */
export async function room(roomEl, o, shell) {
  if (o.id === 'hypotheses') return hypothesisRoom(roomEl, shell);
  if (o.id === 'fate') return fateRoom(roomEl, shell);
  if (o.id === 'winners') return winnersRoom(roomEl, shell);
  if (o.id === 'bench') return benchRoom(roomEl, shell);
}

/* P6: every prediction, grouped by where it was written; a row opens its evidence card under it */
async function hypothesisRoom(roomEl, shell) {
  head(roomEl, shell, 'P6', 'The hypothesis board');
  const d = await shell.api(`hypotheses?run=${q(shell.run)}`);
  roomEl.append(el('p', 'claim', d.say));
  const fmt = z => z == null ? '–' : `z = ${z >= 0 ? '+' : '−'}${Math.abs(z).toFixed(1)}`;
  let open = null;
  for (const g of d.groups) {
    roomEl.append(el('div', 'section-title', g.title));
    for (const r of g.rows) {
      const b = el('button', 'hyp'), sp = el('span', null, r.prediction), vs = el('span');
      if (r.waits) sp.append(el('small', null, `Waits for ${r.waits}.`));
      else if (r.note) sp.append(el('small', null, `${r.note[0].toUpperCase()}${r.note.slice(1)}.`));
      vs.append(pill(r.verdict, r.word));
      b.append(el('b', null, r.number), sp, vs, el('span', 'z', fmt(r.z)));
      b.title = `${r.word}: open its evidence`;
      b.onclick = () => {
        const was = open && open.b === b;
        if (open) { open.b.classList.remove('on'); open.box.remove(); open = null; }
        if (was || !byId[r.id]) return;
        const box = el('div'); b.classList.add('on'); b.after(box);
        evidence(box, byId[r.id], shell, true);
        const card = box.firstChild; if (card) { box.replaceWith(card); open = { b, box: card }; }
      };
      roomEl.append(b);
    }
  }
  roomEl.append(el('p', 'note', d.note));
}

/* P1: one gene at a time (a switch over every gene), its funnel, its z, the Price split; the joint gradients */
async function fateRoom(roomEl, shell) {
  head(roomEl, shell, 'P1', 'Gene fate');
  const grad = await shell.api(`genes/gradients?run=${q(shell.run)}`);
  const strongest = [...grad.genes].sort((a, b) => Math.abs(b.Z ?? 0) - Math.abs(a.Z ?? 0))[0];
  let gene = wantGene || (strongest && strongest.id); wantGene = null;
  const say = el('p', 'claim'), chips = el('div', 'chips'), grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  const fcv = el('canvas', 'board'), fnote = el('p', 'note'), zcv = el('canvas', 'board'), znote = el('p', 'note');
  const pcv = el('canvas', 'board'), pnote = el('p', 'note'), tbl = el('div'), hcv = el('canvas', 'board tall');
  const pinb = el('button', 'pill'), pinrow = el('p');
  pinrow.append(pinb);
  left.append(el('div', 'section-title', 'The mean in its drift funnel'), fcv, fnote, el('div', 'section-title', 'Selection, generation by generation'), zcv, znote, pinrow);
  right.append(el('div', 'section-title', 'The Price split'), pcv, pnote, tbl);
  grid.append(left, right);
  roomEl.append(say, chips, grid, el('div', 'section-title', 'Joint gradients: every gene at once'), hcv, el('p', 'note', grad.note));
  for (const g of grad.genes) {
    const b = el('button', 'chip', `${g.short} ${g.Z == null ? '' : (g.Z >= 0 ? '+' : '−') + Math.abs(g.Z).toFixed(1)}`);
    b.title = `${g.name}: pooled Z`; b.dataset.gene = g.id; b.onclick = () => load(g.id); chips.append(b);
  }
  let d = null, mine = 0;
  const xAt = () => d && d.peg != null ? d.funnel.x[d.peg] : null;
  shapes.funnelBoard(fcv, () => d && d.funnel, { at: xAt });
  shapes.zBars(zcv, () => d && { labels: d.z.x.map(String), names: d.z.labels.map(l => `born ${l}`), z: d.z.z, flag: d.z.flag, grey: d.z.grey,
    ylabel: 'z of selection, per generation' }, { at: () => d ? d.peg : null });
  shapes.curveBoard(pcv, () => d && { x: d.price.x, xint: true, xlabel: 'generation (middle birth year)', ylabel: 'change of the mean per generation',
    series: [{ label: 'selection S', y: d.price.S, role: 'main' }, { label: 'transmission T', y: d.price.T, role: 'also' }] }, { topic: 'genes', rest: xAt });
  const pin = () => d && { series: `col:g_${d.gene}`, title: `Gene: ${d.name}`, topic: 'genes' };
  const pinState = () => { const on = d && shell.pinned(pin()); pinb.textContent = on ? 'Pinned ✓' : "Pin this gene's yearly mean to my workbench"; pinb.disabled = !d || on; };
  pinb.onclick = () => { shell.pin(pin()); pinState(); };
  const table = () => {
    const t = el('table', 'plain'), hr = el('tr');
    ['Born', 'Parents', 'N_e', 'w̄', 'S', 'T', 'Δz̄', 'z'].forEach(c => hr.append(el('th', null, c))); t.append(hr);
    const f = v => v == null ? '–' : shapes.number(v);
    d.gens.forEach((g, i) => { const tr = el('tr');
      [`${Math.round(g.from)}–${Math.round(g.to)}`, g.n, Math.round(g.Ne), f(g.wbar), f(d.price.S[i]), f(d.price.T[i]), f(d.price.dz[i]), f(d.z.z[i])]
        .forEach((v, j) => tr.append(el('td', j ? 'n' : null, String(v)))); t.append(tr); });
    return t;
  };
  async function load(g) {
    const my = ++mine; gene = g;
    chips.querySelectorAll('.chip').forEach(b => b.classList.toggle('on', b.dataset.gene === g));
    try {
      const r = await shell.api(`genes/fate/${q(g)}?run=${q(shell.run)}&year=${q(shell.year)}`); if (my !== mine) return;
      d = r; say.textContent = d.say; fnote.textContent = d.funnel.note; znote.textContent = d.z.note; pnote.textContent = d.price.note;
      tbl.replaceChildren(table()); pinState();
    } catch (e) { if (my === mine) say.textContent = e.message; }
  }
  const T = M => M.length ? M[0].map((_, j) => M.map(r => r[j])) : [];
  shapes.heatTable(hcv, () => grad.gens.length && ({ title: 'β, one row per gene, one column per generation', rows: grad.genes.map(g => g.short),
    cols: grad.gens.map(g => String(Math.round((g.from + g.to) / 2))), value: T(grad.beta), strength: T(grad.t), foot: grad.r2, footLabel: 'R²' }),
  { valueName: 'β', strengthName: 't' });
  pinState();
  await load(gene);
}

/* P3: three columns (most descendants, richest, happiest), one dot per trait; the overlaps in words */
async function winnersRoom(roomEl, shell) {
  head(roomEl, shell, 'P3', 'Winners by criterion');
  const d = await shell.api(`winners?run=${q(shell.run)}`);
  if (!d.testable) { roomEl.append(el('p', 'claim', d.say)); return; }
  roomEl.append(el('p', 'claim', d.claim));
  const trio = el('div', 'trio');
  for (const col of d.columns) {
    const card = el('div', 'card'), cv = el('canvas', 'board');
    card.append(el('div', 'title', col.title), el('small', null, `by ${col.by}`), cv);
    shapes.dotWhisker(cv, () => ({ title: 'their character', rows: col.rows }));
    trio.append(card);
  }
  roomEl.append(trio, el('div', 'section-title', 'Are they the same people?'));
  for (const w of d.words) roomEl.append(el('p', null, w));
  roomEl.append(el('p', 'note', d.note));
}

/* Z2: two parents (by id, or a random couple of the shared year), their children gene by gene, five look-alikes */
async function benchRoom(roomEl, shell) {
  head(roomEl, shell, 'Z2', 'The breeding bench');
  roomEl.append(el('p', null, 'Pick two parents by their id, or let the bench pick a couple who lived together in the shared year. ' +
    "The children come from the model's own inheritance rule; nothing is invented here."));
  const form = el('div', 'bench2'), mi = el('input'), fi = el('input');
  for (const [i, label] of [[mi, "Mother's id"], [fi, "Father's id"]]) { i.type = 'number'; i.min = 0; i.setAttribute('aria-label', label); }
  const go = el('button', 'pill on', 'Breed these two'), rnd = el('button', 'pill', `A random couple of year ${shell.year ?? ''}`), again = el('button', 'mini', 'Another couple');
  form.append(el('span', null, 'Mother'), mi, el('span', null, 'Father'), fi, go, rnd, again);
  const out = el('div');
  roomEl.append(form, out);
  let draw = 0, mine = 0;
  const show = async query => {
    const my = ++mine; out.replaceChildren(el('p', 'note', 'The bench is drawing the children…'));
    try { const d = await shell.api(`genes/breed?run=${q(shell.run)}&year=${q(shell.year)}&${query}`); if (my === mine) render(d); }
    catch (e) { if (my === mine) out.replaceChildren(el('p', 'claim', e.message)); }
  };
  go.onclick = () => show(`mother=${q(mi.value)}&father=${q(fi.value)}`);
  rnd.onclick = () => { draw = 0; show('mother=random&father=random&draw=0'); };
  again.onclick = () => { draw += 1; show(`mother=random&father=random&draw=${draw}`); };
  function render(d) {
    mi.value = d.mother.id; fi.value = d.father.id;
    out.replaceChildren(el('p', 'claim', `The children of ${d.mother.say} and ${d.father.say}: ${d.n} drawn.`),
      el('div', 'section-title', 'Their children, gene by gene'));
    for (const s of d.strips) { const cv = el('canvas', 'strip'); out.append(cv); shapes.stripHist(cv, () => s); }
    out.append(el('p', 'note', d.note), el('div', 'section-title', 'People of this run who look like these children'));
    const t = el('table', 'plain'), hr = el('tr');
    ['Person', 'Born', 'Children who reached 18', 'Mean wealth rank', 'Mean happiness', 'Distance'].forEach(c => hr.append(el('th', null, c))); t.append(hr);
    for (const p of d.lookalikes) {
      const tr = el('tr');
      [`${p.sex === 0 ? 'woman' : p.sex === 1 ? 'man' : 'person'} ${p.id}`, Math.round(p.birth), p.w, shapes.number(p.wealth), shapes.number(p.H), shapes.number(p.distance)]
        .forEach((v, j) => tr.append(el('td', j ? 'n' : null, String(v))));
      t.append(tr);
    }
    out.append(t, el('p', 'note', 'The five people born after the burn-in whose seven traits are nearest (straight-line distance between traits from 0 to 1) to the children\'s median traits; wealth rank 0 = poorest, 1 = richest, both averaged over their adult years.'));
  }
  await show(`mother=random&father=random&draw=0`);
}
