/* The findings (LAYOUT.md §4.5, APP.md §8.3 P1 P3 Z2, M5): what emerged, and is it real?
 * The island is the village of the shared year (drawn by years.js from the same timeline, walked by the
 * year bar, M19); the findings are about the whole run, so the flags stay. A flag stands where each finding lives (the place comes from the server).
 * A flag says its verdict three times: colour, a mark on the cloth, and its word when pointed at.
 * Only supported and refuted findings get a flag (M7); every finding has a sheet, an evidence card.
 * The notice board lists every finding with chips by verdict and by topic (P5) and walks into the
 * rooms: the hypothesis board (P6, M7), Gene fate (P1), Winners by criterion (P3), the Breeding bench (Z2),
 * and from M10 the Fitness landscape (P2), Emerging customs (P7, with "By generation") and the Personality map (P8).
 * God's hand: pegs turn toward the mouse (F, from the village); a pointed flag rises and shows its
 * word (A); the selected flag keeps a ring while its sheet is open. Idle: the cloths flutter. */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';
import * as years from './years.js';
import { ISLAND } from '../lib/streets.js';
import { patternRoom } from './patterns.js';

const VERDICT = { supported: ['work', 'ok'], refuted: ['danger', 'no'], undecided: ['stoneShade', 'wait'], 'not testable yet': ['stoneShade', 'wait'] };
const CLS = { supported: 'ok', refuted: 'no', undecided: 'wait', 'not testable yet': 'wait' };
const pill = (verdict, word) => el('span', 'verdict ' + (CLS[verdict] || 'wait'), word || verdict);
let byId = {};                       // the scene's objects, for the evidence cards opened inside a room
const FLAG_K = 2.6;                  // taller than the roofs, as in the mockup
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const q = v => encodeURIComponent(v ?? '');

export function make(scene, shell = {}) {
  byId = Object.fromEntries(scene.objects.map(o => [o.id, o]));
  const base = years.make(scene, { playing: shell.playing, phase: shell.phase, look: shell.look });
  /* the flags stand round the square on two rings, topic by topic, so none hides another */
  const topic = o => (o.sheet && o.sheet.topic) || '';
  const flags = scene.objects.filter(o => o.kind === 'flag').sort((a, b) => topic(a) < topic(b) ? -1 : topic(a) > topic(b) ? 1 : 0).map((o, i, all) => {
    const a = i / all.length * Math.PI * 2 - 1.9, r = i % 2 ? 80 : 50; return { o, i, lift: 0, x: ISLAND.x + Math.cos(a) * r, y: ISLAND.y + 6 + Math.sin(a) * r * 0.53 }; });
  const view = { selected: null, hits: [], timeline: scene.timeline, live: base.live, world: 'village', setYear: (y, live) => base.setYear(y, live), row: () => base.row() };
  let hover = null, flagHits = [], age = 0;                   // age: seconds since the chapter opened, the flags are planted one by one

  view.frame = (s, dt) => {
    base.selected = flags.some(f => f.o.id === view.selected) ? null : view.selected;
    base.frame(s, dt);
    const c = s.ctx, t = toy.tokens();
    age = s.reduced ? 99 : s.rise ? 0 : age + dt;
    toy.grass(c, ISLAND.x, ISLAND.y, ISLAND.rx, ISLAND.ry, toy.alpha(t.highlightRgb, 0.4 * Math.min(1, age / 0.6)));        // the village pales: the flags come first
    c.save();
    const hits = [], items = [];
    for (const f of flags) {
      const { x, y } = f;
      const on = (hover && hover.f === f) || view.selected === f.o.id;
      f.lift = toy.lerp(f.lift, on && !s.reduced ? 2 : 0, 0.2);
      hits.push({ f, id: f.o.id, x: x + 2 * FLAG_K, y: y - 8 * FLAG_K, r: 4 * FLAG_K });
      const [col, mark] = VERDICT[f.o.verdict] || VERDICT['not testable yet'];
      items.push({ y, d() {
        if (view.selected === f.o.id) toy.ring(c, x + 0.4, y, 2.5 * FLAG_K, { selected: true });
        const g = Math.max(0, Math.min(1, (age - 0.2 - f.i * 0.05) / 0.35)); if (!g) return;
        toy.flag(c, x, y, t[col], { k: FLAG_K * g, t: s.t, phase: f.i * 1.7, mark, lift: f.lift, word: on ? f.o.verdict : null });
      } });
    }
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    c.restore();
    flagHits = hits; view.hits = hits;
  };

  view.hover = s => {
    const place = base.hover(s);
    const mm = s.mouse ? { x: s.mouse.x, y: s.mouse.y } : null; hover = null;
    if (mm) { let best = Infinity; for (const h of flagHits) { const d = Math.hypot(mm.x - h.x, mm.y - h.y); if (d < h.r && d < best) { best = d; hover = h; } } }
    return hover ? hover.f.o : place;
  };
  view.where = id => { const h = flagHits.find(x => x.id === id); return h ? { x: h.x / 320, y: h.y / 200 } : base.where(id); };
  view.sheetPart = (sh, o, shell) => o.id === 'board' ? noticeBoard(sh, o, shell) : evidence(sh, o, shell);
  view.room = room;
  /* open=patterns:<subject | all>: the pattern search (M21) */
  view.openAddress = open => {
    const m = /^patterns:([a-z]+)$/.exec(open || ''); if (!m) return false;
    const box = shell.walkIn(null, open);
    patternRoom(box, shell, m[1]).catch(e => { const back = el('button', 'pill', '← Back to the island'); back.onclick = shell.back; box.replaceChildren(back, el('p', 'claim', e.message)); });
    return true;
  };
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
  } else if (b.kind === 'custom' || b.kind === 'customs') {               // a custom's card (P7): its windows and trend
    shapes.customsBoard(cv, () => data);
    shell.api(`customs?run=${q(shell.run)}`).then(d => { data = d.customs.find(c => c.id === (b.custom || b.id)) || { say: 'This custom is not measured in this run.' }; })
      .catch(e => fail(new Error(missing(shell, e))));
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
    P6: ['hypotheses', 'Walk into the hypothesis board'], P2: ['landscape', 'Walk into the fitness landscape'],
    P7: ['customs', 'Walk into Emerging customs'], P8: ['personality', 'Walk into the personality map'] }[ev.lens];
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
  const s = shell.subject && shell.subject(), pr = el('button', 'row'), ps = el('span', null, s ? `What emerged around ${s.title.toLowerCase()}?` : 'What emerged?');
  ps.append(el('br'), el('small', null, 'The links between two facts of people\'s lives that hold in every world and that no rule contains.'));
  pr.append(ps); pr.onclick = () => shell.go('findings', { open: `patterns:${s ? s.id : 'all'}` }); sh.append(pr);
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
  if (o.panel === 'P2' || o.id === 'landscape') return landscapeRoom(roomEl, shell);
  if (o.panel === 'P7' || o.id === 'customs') return customsRoom(roomEl, shell);
  if (o.panel === 'P8' || o.id === 'personality') return personalityRoom(roomEl, shell);
}

/* ------------------------------------------------------------------ M10 rooms: P2, P7, P8 */
const sign = v => `${v >= 0 ? '+' : '−'}${shapes.number(Math.abs(v))}`;
const missing = (shell, e) => (shell.missing ? shell.missing(e) : e.message);
/* a "Pin to my workbench" button for a general pin {kind, args, title, topic} */
function pinButton(shell, make) {
  const b = el('button', 'pill');
  const state = () => { const p = make(); const on = p && shell.pinned(p); b.textContent = on ? 'Pinned ✓' : 'Pin to my workbench'; b.disabled = !p || on; };
  b.onclick = () => { const p = make(); if (p) shell.pin(p); state(); };
  state(); b.refresh = state; return b;
}
const TRAITS_FIRST = ['I', 'D', 'A', 'W', 'P', 'C', 'G'];

/* P2: the fitness landscape of one trait (curve), or of two (map); all cohorts or one half of them */
async function landscapeRoom(roomEl, shell) {
  head(roomEl, shell, 'P2', 'Fitness landscape');
  const say = el('p', 'claim'), chips = el('div', 'chips'), chips2 = el('div', 'chips'), halves = el('div', 'switch');
  const cv = el('canvas', 'board'), mcv = el('canvas', 'board tall hide'), note = el('p', 'note'), legend = el('p', 'note');
  let genes = [];
  try { genes = (await shell.api(`genes/gradients?run=${q(shell.run)}`)).genes; } catch (e) { roomEl.append(el('p', 'claim', missing(shell, e))); return; }
  genes = [...genes].sort((a, b) => (TRAITS_FIRST.indexOf(a.id) + 1 || 99) - (TRAITS_FIRST.indexOf(b.id) + 1 || 99));
  let trait = genes[0] && genes[0].id, trait2 = '', half = 'all', d = null, mine = 0, err = null;
  const nameOf = id => (genes.find(g => g.id === id) || { name: id }).name;
  const pin = pinButton(shell, () => d && { kind: 'landscape', args: { trait, trait2, half, name: nameOf(trait) }, topic: 'genes',
    title: trait2 ? `Fitness by ${nameOf(trait)} and ${nameOf(trait2)}` : `Fitness against ${nameOf(trait)}` });
  const prow = el('p'); prow.append(pin);
  roomEl.append(say, el('div', 'section-title', 'The trait'), chips, el('div', 'section-title', 'A second trait: the map'), chips2, halves, cv, mcv, legend, note, prow);
  for (const g of genes) { const b = el('button', 'chip', g.short || g.id); b.title = g.name; b.dataset.id = g.id; b.onclick = () => { trait = g.id; load(); }; chips.append(b); }
  for (const g of [{ id: '', short: 'none' }, ...genes]) { const b = el('button', 'chip', g.short || g.id); b.title = g.name || 'one trait only'; b.dataset.id = g.id; b.onclick = () => { trait2 = g.id; load(); }; chips2.append(b); }
  for (const [id, label] of [['all', 'All complete cohorts'], ['early', 'The earlier half'], ['late', 'The later half']]) {
    const b = el('button', id === half ? 'on' : null, label); b.dataset.id = id; b.onclick = () => { half = id; load(); }; halves.append(b);
  }
  shapes.landscapeBoard(cv, () => d, { name: () => nameOf(trait), waiting: () => err });
  shapes.heatTable(mcv, () => d && d.map && { title: `relative fitness: ${nameOf(trait)} (rows) × ${nameOf(trait2)} (columns)`,
    rows: d.map.rows.map(String), cols: d.map.cols.map(String), value: d.map.value, strength: d.map.strength }, { valueName: 'ω̄', strengthName: '(ω̄ − 1) / se' });
  const words = r => {
    const zb = r.se_beta ? r.beta / r.se_beta : null, zg = r.se_gamma ? r.gamma / r.se_gamma : null;
    const b = `β = ${sign(r.beta)} ± ${shapes.number(r.se_beta)}: ${zb != null && Math.abs(zb) >= 3 ? `more ${nameOf(trait).toLowerCase()} gives ${r.beta > 0 ? 'more' : 'fewer'} children` : 'no clear push either way (|β| under 3 se)'}`;
    const g = `γ = ${sign(r.gamma)} ± ${shapes.number(r.se_gamma)}: ${zg != null && zg <= -3 ? 'a best inside value (the middle has more children than both ends)' : zg != null && zg >= 3 ? 'the ends do better than the middle' : 'no clear bend'}`;
    return `${nameOf(trait)}: ${b}; ${g}.`;
  };
  async function load() {
    const my = ++mine; d = null; err = null; pin.refresh();
    chips.querySelectorAll('.chip').forEach(b => b.classList.toggle('on', b.dataset.id === trait));
    chips2.querySelectorAll('.chip').forEach(b => b.classList.toggle('on', b.dataset.id === trait2));
    halves.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.id === half));
    mcv.classList.toggle('hide', !trait2);
    legend.textContent = 'Each dot: the people of one eighth of the trait (equal counts), their relative fitness ω̄ = children who reached 18 ÷ the mean of their own cohort, ± 1.96 se; '
      + 'a flat line at 1 means no selection on this trait. β (slope) and γ (bend) are fitted on the trait standardised inside each cohort (Lande–Arnold).'
      + (trait2 ? ' The map: one cell per sixth of each trait; coral = more children than the cohort (ω̄ > 1), sky = fewer; a stronger colour is more standard errors from 1; blank cells hold under 30 people.' : '');
    try {
      const r = await shell.api(`landscape?run=${q(shell.run)}&trait=${q(trait)}${trait2 ? '&trait2=' + q(trait2) : ''}&half=${q(half)}`);
      if (my !== mine) return;
      d = r; say.textContent = words(r); note.textContent = r.note || '';
    } catch (e) { if (my === mine) { err = missing(shell, e); say.textContent = err; } }
    pin.refresh();
  }
  await load();
}

/* P7: one small board per custom (sorted by |z|), then "By generation" */
const GEN_COLUMNS = [['H_mean', 'Happiness'], ['money_pc', 'Money per member'], ['wage_mean', 'Wage'], ['effort_mean', 'Work effort'],
  ['edu', 'Diploma level'], ['n_children', 'Children born'], ['hunger_mean', 'Hunger'], ['skill', 'Skill']];
async function customsRoom(roomEl, shell) {
  head(roomEl, shell, 'P7', 'Emerging customs');
  roomEl.classList.remove('topic-genes'); roomEl.classList.add('topic-family');
  roomEl.append(el('p', 'claim', 'Habits nobody wrote into the rules: how couples pair, share the care, space their children and pass on their money, measured window by window.'));
  const grid = el('div', 'trio'); roomEl.append(grid);
  try {
    const d = await shell.api(`customs?run=${q(shell.run)}`);
    const list = [...d.customs].sort((a, b) => Math.abs(b.z ?? 0) - Math.abs(a.z ?? 0));
    if (!list.length) grid.append(el('p', 'note', 'No custom could be measured in this run (too few couples or mothers in every window).'));
    for (const c of list) {
      const card = el('div', 'card'), cv = el('canvas', 'board'), p = el('p');
      card.append(cv, el('p', null, c.say || ''));
      shapes.customsBoard(cv, () => c, { topic: c.topic });
      p.append(pinButton(shell, () => ({ kind: 'customs', args: { custom: c.id }, title: c.title, topic: c.topic })));
      card.append(p); grid.append(card);
    }
    roomEl.append(el('p', 'note', `${d.note || ''} A dot is one window of years with ± 1.96 se; the line is the weighted trend per generation, coloured when |z| ≥ 3 ("a change over generations"), grey and dashed below.`));
  } catch (e) { grid.append(el('p', 'claim', missing(shell, e))); }
  /* by generation: generation 0 = the founders, then 1 + the larger of the parents' generations */
  roomEl.append(el('div', 'section-title', 'By generation'));
  const chips = el('div', 'chips'), cv = el('canvas', 'board'), note = el('p', 'note');
  roomEl.append(el('p', null, 'Did a later generation live better than an earlier one? Each dot is the mean, over the people of one generation, of their own lifetime mean (adult years), ± 1.96 se; generations with too few people are left out.'), chips, cv, note);
  let col = GEN_COLUMNS[0][0], d = null, mine = 0;
  shapes.generationBoard(cv, () => d, { title: () => (GEN_COLUMNS.find(c => c[0] === col) || [])[1] });
  const load = async () => {
    const my = ++mine; d = null; note.textContent = '';
    chips.querySelectorAll('.chip').forEach(b => b.classList.toggle('on', b.dataset.id === col));
    try { const r = await shell.api(`generations?run=${q(shell.run)}&column=${q(col)}`); if (my === mine) { d = r; note.textContent = r.note || ''; } }
    catch (e) { if (my === mine) note.textContent = missing(shell, e); }
  };
  for (const [id, label] of GEN_COLUMNS) { const b = el('button', 'chip', label); b.dataset.id = id; b.onclick = () => { col = id; load(); }; chips.append(b); }
  await load();
}

/* P8: the seven traits by third, then the map of two chosen traits */
async function personalityRoom(roomEl, shell) {
  head(roomEl, shell, 'P8', 'Personality map');
  const outs = el('div', 'switch'), say = el('p', 'claim'), list = el('div'), dcv = el('canvas', 'board');
  const form = el('div', 'barrow'), xs = el('select'), ys = el('select'), mcv = el('canvas', 'board tall'), note = el('p', 'note');
  const lx = el('label', null, 'Rows: '), ly = el('label', null, 'columns: '); lx.append(xs); ly.append(ys); form.append(lx, ly);
  let outcome = 'wealth', x = '', y = '', d = null, mine = 0;
  const NAMES = { wealth: 'wealth rank', happiness: 'happiness', fitness: 'relative fitness' };
  const pin = pinButton(shell, () => d && { kind: 'personality', args: { outcome, x, y }, topic: 'genes', title: `Personality map: ${NAMES[outcome]}` });
  const prow = el('p'); prow.append(pin);
  for (const [id, label] of [['wealth', 'Wealth rank'], ['happiness', 'Happiness'], ['fitness', 'Fitness']]) {
    const b = el('button', id === outcome ? 'on' : null, label); b.dataset.id = id; b.onclick = () => { outcome = id; x = ''; y = ''; load(); }; outs.append(b);
  }
  roomEl.append(outs, say, el('div', 'section-title', 'The seven traits, by third'), dcv, list, el('div', 'section-title', 'The map of two traits'), form, mcv,
    el('p', 'note', 'A cell: the people in one sixth of each trait (equal counts); coral = their mean outcome above everyone\'s, sky = below; a stronger colour is more standard errors from the mean; blank cells hold under 30 people.'), note, prow);
  shapes.dotWhisker(dcv, () => d && { title: `${NAMES[outcome]}: high third − low third`, xlabel: 'gap, in the outcome\'s units (± 2 se)',
    rows: d.thirds.map(r => ({ label: r.trait, value: r.gap, se: r.se })) }, { span: 0.01, unit: '' });
  shapes.heatTable(mcv, () => d && d.map && { title: `${NAMES[outcome]}: ${traitName(d.map.x)} (rows) × ${traitName(d.map.y)} (columns)`,
    rows: d.map.rows.map(String), cols: d.map.cols.map(String), value: d.map.value, strength: d.map.strength }, { valueName: 'difference', strengthName: 'z' });
  const traitName = id => { const r = d && d.thirds.find(t => (t.id || t.trait) === id); return r ? r.trait : id; };
  xs.onchange = () => { x = xs.value; load(); }; ys.onchange = () => { y = ys.value; load(); };
  async function load() {
    const my = ++mine; pin.refresh();
    outs.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.id === outcome));
    try {
      const r = await shell.api(`personality?run=${q(shell.run)}&outcome=${q(outcome)}${x ? '&x=' + q(x) : ''}${y ? '&y=' + q(y) : ''}`);
      if (my !== mine) return;
      d = r; x = r.map.x; y = r.map.y; note.textContent = r.note || '';
      const top = r.thirds[0];
      say.textContent = top ? `The trait that splits ${NAMES[outcome]} most: ${top.trait}, its high third ${sign(top.gap)} against its low third (z = ${sign(top.z)}).` : '';
      for (const s of [xs, ys]) s.replaceChildren(...r.thirds.map(t => { const o = el('option', null, t.trait); o.value = t.id || t.trait; return o; }));
      xs.value = x; ys.value = y;
      const t = el('table', 'plain'), hr = el('tr');
      ['Trait', 'Low third', 'Middle', 'High third', 'Gap (high − low)', 'z'].forEach(c => hr.append(el('th', null, c))); t.append(hr);
      for (const row of r.thirds) {
        const tr = el('tr');
        [row.trait, shapes.number(row.low), shapes.number(row.mid), shapes.number(row.high), `${sign(row.gap)} ± ${shapes.number(row.se)}`, sign(row.z)]
          .forEach((v, j) => tr.append(el('td', j ? 'n' : null, v)));
        t.append(tr);
      }
      list.replaceChildren(t, el('p', 'note', `Sorted by the size of the gap. A third: traits below 1/3, between, and from 2/3 up; the outcome is ${outcome === 'wealth' ? 'the mean within-year wealth rank over the adult years (0 poorest, 1 richest)' : outcome === 'happiness' ? 'the mean happiness over the adult years' : 'children who reached 18 ÷ their cohort\'s mean (complete cohorts only)'}.`));
    } catch (e) { if (my === mine) { say.textContent = missing(shell, e); list.replaceChildren(); } }
    pin.refresh();
  }
  await load();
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
