/* The shell (app/LAYOUT.md 3, docs/APP.md 10 M2 and M19).
 * State lives in the address: #/<chapter>?run=<id>&year=<y>&open=<object>&lens=<l>&gene=<g>&subject=<s>, so any view can be
 * bookmarked; the current run and year are also kept in localStorage.
 * A chapter module (static/chapters/*.js) gets its scene and draws the island:
 *   make(scene, shell) -> {frame(s), click(s), hover(s) -> object or null}
 * (shell = what a chapter may ask of the shell: chapterShell() below, plus sheets and the lens of The years)
 * The shell owns the one stage and where the island sits on it, the tooltip, sheets, rooms, the title card,
 * the year bar and the menu. */
import * as toy from './lib/toy.js';
import * as cover from './chapters/cover.js';
import * as building from './chapters/building.js';
import * as rules from './chapters/rules.js';
import * as years from './chapters/years.js';
import * as workbench from './chapters/workbench.js';
import * as findings from './chapters/findings.js';
import * as people from './chapters/people.js';
import * as worlds from './chapters/worlds.js';
import * as bets from './chapters/bets.js';
import * as shapes from './lib/shapes.js';
import * as subjects from './subjects.js';
import { MARKS, drawMark } from './marks.js';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const KEY = 'lifesim.current';
const MODULES = { cover, rules, years, workbench, findings, people, worlds, bets };

let chapters = [], scene = null, view = null, catalog = null, objects = {};
const store = { get() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } },
  set(v) { localStorage.setItem(KEY, JSON.stringify(Object.assign(store.get(), v))); } };

/* ---------------- the address ---------------- */
function address() {
  const [path, q] = location.hash.replace(/^#\/?/, '').split('?');
  const p = new URLSearchParams(q || '');
  return { chapter: path || 'cover', run: p.get('run') || store.get().run || '', year: p.get('year') || String(store.get().year ?? ''), open: p.get('open') || '',
    lens: p.get('lens') || '', gene: p.get('gene') || '', subject: p.get('subject') || '' };
}
function write(a, push = false) {
  const p = new URLSearchParams();
  for (const k of ['run', 'year', 'open', 'lens', 'gene', 'subject']) if (a[k]) p.set(k, a[k]);
  const h = `#/${a.chapter}${p.toString() ? '?' + p : ''}`;
  if (h === location.hash) return;
  if (push) location.hash = h; else history.replaceState(null, '', h);
}
const go = (chapter, extra = {}) => { const a = address(); write({ ...a, chapter, open: '', lens: '', gene: '', ...extra }, true); };

async function api(path, opts) {
  const r = await fetch('api/' + path, opts), body = await r.json();
  if (!r.ok) throw Object.assign(new Error(body.error || r.statusText), { status: r.status });
  return body;
}

/* ---------------- the branch menu ---------------- */
function signs() {
  const box = $('signs'); box.replaceChildren();
  for (const c of chapters) {
    const b = el('button', 'sign' + (c.bench ? ' bench' : ''));
    b.dataset.id = c.id;
    b.append(el('small', null, c.sign), el('b', null, c.title), el('i', null, c.status));
    b.onclick = () => go(c.id);
    box.append(b);
  }
  toy.climber(box);
}
function mark(id) {
  document.querySelectorAll('#signs .sign').forEach(b => b.classList.toggle('on', b.dataset.id === id));
  const on = document.querySelector('#signs .sign.on'), menu = $('menu');
  if (on && innerWidth < 900) menu.scrollLeft = on.offsetLeft - (menu.clientWidth - on.offsetWidth) / 2;      // the row of signs of a small window
}

/* ---------------- the title card, the top right, the ways on ---------------- */
let here = null, legendText = '';                            // the chapter shown; its exact rules, for "How to read"
function caption(ch, ctx) {
  const i = chapters.findIndex(c => c.id === ch.id);
  here = ch;
  $('capnum').textContent = ch.bench ? ch.sign : i === 0 ? 'Cover' : `Chapter ${i} of 6`;
  $('captitle').textContent = ch.title;
  ctxLine(ctx);
  subjects.button($('capsub'), address().subject, subjectShell);
  $('capq2').textContent = ch.question;
  $('bridge').textContent = ch.bridge;
  const story = chapters.filter(c => !c.bench), j = story.findIndex(c => c.id === ch.id);
  const nxt = ch.bench ? story[0] : j === story.length - 1 ? story[1] : story[j + 1];
  $('nextname').textContent = `${j === story.length - 1 ? '↺ ' : ''}${nxt.sign === 'Cover' ? '' : nxt.sign + ' · '}${nxt.title} →`;
  $('next').onclick = () => go(nxt.id);
}
/* the world, the seed and the year: always shown; a click opens the list of worlds */
function ctxLine(ctx) {
  if (!ctx || !ctx.run) { $('world').textContent = 'choose a world ▾'; return; }
  $('world').replaceChildren(`${ctx.world} · seed ${ctx.seed}`, ...(ctx.year == null ? [] : [' · ', el('b', null, `year ${ctx.year}`)]), ' ▾');
}
function setLegend(text) { legendText = text || ''; if ($('legend')) $('legend').textContent = legendText; }
const listObject = () => objects.board || objects.book || null;     // the chapter's plain list
$('all').onclick = () => { const o = listObject(); if (o) openObject(o.id); };
$('how').onclick = () => openHow();
/* "How to read": what to do here, each mark drawn with one sentence, then the exact rules (the server's words) */
function openHow() {
  const sh = sheetFrame(), title = el('div', 'title', here.title); title.id = 'sheettitle';
  sh.append(el('div', 'section-title', 'How to read'), title, el('p', null, here.todo), el('p', 'note', 'The wheel brings you closer, dragging moves the island, Esc shows all of it again.'));
  for (const m of MARKS[here.id] || []) {
    const r = el('div', 'markrow'), cv = el('canvas', 'mark'); cv.setAttribute('aria-hidden', 'true');
    r.append(cv, el('span', null, m.text)); sh.append(r); drawMark(cv, m);
  }
  const p = el('p', null, legendText); p.id = 'legend';
  if (legendText) sh.append(el('div', 'section-title', 'The exact rules'), p);
  write({ ...address(), open: 'how' });
}

/* ---------------- the subject you follow (M18): chips on the cover, a button in the caption, its sheets ---------------- */
const subjectShell = { api, go, sheetFrame: cls => sheetFrame(cls), closeSheet: () => closeSheet(), run: () => address().run,
  address: open => write({ ...address(), open }),
  choose: id => { write({ ...address(), subject: id }); subjects.button($('capsub'), id, subjectShell);
    if (view && view.legend) setLegend(view.legend()); if ($('subjects').childNodes.length) subjects.chips($('subjects'), subjectShell, id); } };

/* ---------------- sheets ---------------- */
function closeSheet(keep = false) {
  $('sheet').classList.remove('open'); $('wrap').classList.remove('has-sheet', 'has-wide');
  if (view) view.selected = null;
  if (view && view.closed) view.closed();                    // e.g. The years stops following someone
  if (!keep) write({ ...address(), open: '' });
}
function sheetFrame(cls) {
  if (view && view.closed) view.closed();
  const sh = $('sheet'); sh.className = 'sheetbox ' + (cls || ''); sh.replaceChildren();
  const x = el('button', 'mini x', 'Close'); x.onclick = () => closeSheet(); sh.append(x);
  void sh.offsetWidth;                                       // start the slide from where it is
  sh.classList.add('open'); $('wrap').classList.add('has-sheet'); $('wrap').classList.toggle('has-wide', sh.classList.contains('wide'));
  return sh;
}
function openObject(id, o = objects[id]) {
  if (!o) return;
  const sh = sheetFrame((o.sheet.topic ? 'topic-' + o.sheet.topic : '') + (o.sheet.wide ? ' wide' : '')), d = o.sheet;   // wide: the Gazette's front page
  sh.append(el('div', 'section-title', o.label), el('div', 'title', d.title));
  sh.lastChild.id = 'sheettitle';
  if (d.claim) sh.append(el('p', 'claim', d.claim));
  if (view && view.sheetPart) view.sheetPart(sh, o, chapterShell());      // a chapter's own part of a sheet (an evidence card)
  if (d.tex) { const eq = el('div', 'eq'); sh.append(eq); try { katex.render(d.tex, eq, { throwOnError: false, trust: true, strict: false }); } catch { eq.textContent = d.tex; } }
  if (d.rows) {
    const st = el('div', 'stats');
    for (const [k, v] of d.rows) { const s = el('div', 'stat'); s.append(el('small', null, k), el('b', null, v)); st.append(s); }
    sh.append(st);
  }
  if (d.series) seriesPart(sh, d.series, d.titles || d.series);
  if (view && view.sheetEnd) view.sheetEnd(sh, o, chapterShell());     // a second board (the richest house: B5)
  if (d.groups && view && view.timeline) {                            // The years: the seeds of this world (B8)
    sh.append(el('div', 'section-title', 'This world'));
    const r = el('button', 'row'), n = (scene.seeds || []).length, sp = el('span', null, 'The seeds of this world');
    sp.append(el('br'), el('small', null, `${n ? `${n} seed${n > 1 ? 's' : ''} · ` : ''}every headline number, seed by seed`)); r.append(sp);
    r.onclick = () => openSeeds(); sh.append(r);
  }
  if (d.groups) for (const g of d.groups) {                           // the notice board: every series by topic
    sh.append(el('div', 'section-title', g.title));
    for (const it of g.items) {
      const r = el('button', 'row'), sp = el('span', null, it.label); sp.append(el('br'), el('small', null, it.value)); r.append(sp);
      r.onclick = () => openSeries(it.series); sh.append(r);
    }
  }
  const row = el('p'), room = o.opens && o.opens.depth === 'room';
  if (d.tables || room) { const w = el('button', 'pill', 'Walk in'); w.onclick = () => openRoom(o); row.append(w, ' '); }
  const target = o.opens && o.opens.go && chapters.find(c => c.id === o.opens.go);
  if (target) { const b = el('button', 'pill', `Go to ${target.title} →`); b.onclick = () => go(target.id); row.append(b); }
  if (room && row.childNodes.length) sh.append(row);                 // a room is the main way on: show it first
  if (d.list) for (const it of d.list) {                              // a row opens an object's sheet, or walks into a room
    const r = el('button', 'row'), sp = el('span', null, it.label);
    sp.append(el('br'), it.verdict ? el('span', 'verdict ' + (VERDICT_CLS[it.verdict] || 'wait'), it.word || it.verdict) : el('small', null, it.value)); r.append(sp);
    r.onclick = () => it.room && objects[it.open] ? openRoom(objects[it.open]) : openObject(it.open); sh.append(r);
  }
  if (d.note) sh.append(el('p', 'note', d.note));
  if (!room && row.childNodes.length) sh.append(row);
  if (view) view.selected = id;
  write({ ...address(), open: id });
}
/* one series of the notice board, in its own sheet (address open=series:<id>) */
function openSeries(sid) {
  const g = (scene.lists || []).find(l => l.items.some(it => it.series === sid)), it = g && g.items.find(x => x.series === sid);
  const sh = sheetFrame(g ? 'topic-' + g.topic : '');
  const back = el('button', 'mini', '← Every series'); back.onclick = () => openObject('board');
  sh.append(el('div', 'section-title', 'The notice board'), el('div', 'title', it ? it.label : sid), back);
  sh.children[2].id = 'sheettitle';
  seriesPart(sh, [sid], [it ? it.label : sid]);
  if (view) view.selected = 'board';
  write({ ...address(), open: 'series:' + sid });
}
/* ---------------- compare and seeds (B8): one choice for every board, kept in localStorage ---------------- */
const CMP = 'lifesim.compare';
const cmp = Object.assign({ world: '', seeds: false, options: [] }, (() => { try { return JSON.parse(localStorage.getItem(CMP)) || {}; } catch { return {}; } })());
const followers = new Set();                       // boards that ask again when compare or seeds change; f() === false: gone
function cmpChanged() {
  localStorage.setItem(CMP, JSON.stringify(cmp));
  for (const f of [...followers]) if (f() === false) followers.delete(f);
}
const enc = encodeURIComponent;
const cmpQuery = () => `${cmp.seeds ? '&seeds=1' : ''}${cmp.world ? '&compare=' + enc(cmp.world) : ''}`;
const worldName = id => (cmp.options.find(o => o.id === id) || {}).label || id;
/* a "Compare with" select and a "Show the seeds" checkbox (standard controls) bound to the shared choice */
function compareControls(sel, box) {
  const none = el('option', null, 'no other world'); none.value = '';
  sel.replaceChildren(none, ...cmp.options.map(o => { const op = el('option', null, `${o.label} · ${o.n_seeds} seed${o.n_seeds > 1 ? 's' : ''}`); op.value = o.id; return op; }));
  if (cmp.world && !cmp.options.some(o => o.id === cmp.world)) { cmp.world = ''; localStorage.setItem(CMP, JSON.stringify(cmp)); }
  sel.value = cmp.world; box.checked = cmp.seeds;
  sel.onchange = () => { cmp.world = sel.value; cmpChanged(); };
  box.onchange = () => { cmp.seeds = box.checked; cmpChanged(); };
}
/* a board whose route is missing or older than the app says so plainly */
const OLDER = "This run's digest is older than the app: compute it again.";
const missing = e => (e.status === 404 && /Unknown address/.test(e.message)) ? OLDER : e.message;

/* a series board in a sheet: a switch between the place's series, the views "Over the years |
   Distribution" (logged columns only), the splits, the note, "Pin to my workbench". The peg stands at
   the shared year; every board follows "Compare with" and "Show the seeds". */
const cache = new Map();
function cached(key, ask) {
  if (!cache.has(key)) cache.set(key, ask().catch(e => { cache.delete(key); throw e; }));
  return cache.get(key);
}
const seriesData = (sid, run, split = 'none', extra = '') =>
  cached(`s|${run}|${sid}|${split}|${extra}`, () => api(`series/${enc(sid)}?run=${enc(run)}&split=${split}${extra}`));
const distData = (col, run, group) => cached(`d|${run}|${col}|${group}`, () => api(`dist/${enc(col)}?run=${enc(run)}&group=${group}`));
/* everyone, and women and men when mirrored: {all, women?, men?, mirror} or {say} */
async function distBundle(col, run, mirror) {
  try {
    const [all, women, men] = await Promise.all([distData(col, run, 'all'), ...(mirror ? [distData(col, run, 'sex_0'), distData(col, run, 'sex_1')] : [])]);
    return { all, women, men, mirror };
  } catch (e) { return { say: missing(e) }; }
}
const SPLITS = [['none', 'Everyone'], ['rich_poor', 'Rich and poor'], ['fifths', 'All five fifths'], ['age', 'By age'], ['sex', 'Women and men']];
/* the legend sentence of a series board: what each line is */
function seriesSay(d) {
  const out = [], gs = d.series.filter(x => x.role === 'group'), seeds = d.series.filter(x => x.role === 'seed');
  if (gs.length) out.push(`Thin lines, light to dark: ${gs.map(g => g.label).join(', ')}.`);
  if (d.series.some(x => x.role === 'poor')) out.push('Thin lines: the poorest (blue) and the richest (coral) fifth.');
  const mine = seeds.filter(x => x.world !== 'other').length, theirs = seeds.length - mine;
  if (seeds.length) out.push(`Faint lines: the seeds, ${mine} of this world${theirs ? ` and ${theirs} of the other (dashed)` : ''}.`);
  const o = d.series.find(x => x.role === 'other');
  if (o) out.push(`Thick dashes: ${o.label}.`);
  if (d.seed_band) out.push(`The stone band: ${d.seed_band.label || "the mean of this world's seeds ± one sd"}.`);
  return out.join(' ');
}
function seriesPart(sh, sids, titles) {
  const ctx = scene.context, box = el('div');
  let k = 0, split = 'none', show = 'years', mirror = false, data = null, dist = null, mine = 0, failed = null;
  if (sids.length > 1) {
    const sw = el('div', 'switch');
    sids.forEach((sid, i) => { const b = el('button', i ? null : 'on', titles[i]);
      b.onclick = () => { k = i; sw.querySelectorAll('button').forEach((x, j) => x.classList.toggle('on', j === i)); load(); }; sw.append(b); });
    box.append(sw, ' ');
  }
  const views = el('div', 'switch hide'), vy = el('button', 'on', 'Over the years'), vd = el('button', null, 'Distribution');
  views.append(vy, vd);
  const cv = el('canvas', 'board'), dcv = el('canvas', 'board tall hide');
  const chips = el('div', 'chips hide'), dchips = el('div', 'chips hide');
  const splitBtns = SPLITS.map(([id, label]) => { const b = el('button', 'chip' + (id === split ? ' on' : ''), label); b.onclick = () => { split = id; mark(); load(); }; chips.append(b); return [id, b]; });
  const dAll = el('button', 'chip on', 'Everyone'), dSex = el('button', 'chip', 'Women and men');
  dAll.onclick = () => { mirror = false; mark(); load(); }; dSex.onclick = () => { mirror = true; mark(); load(); };
  dchips.append(dAll, dSex);
  const say = el('p', 'readout hide'), legend = el('p', 'note'), note = el('p', 'note');
  const pinb = el('button', 'pill', 'Pin to my workbench'), pinrow = el('p');
  const isCol = () => sids[k].startsWith('col:');
  const mark = () => {
    for (const [id, b] of splitBtns) b.classList.toggle('on', id === split);
    dAll.classList.toggle('on', !mirror); dSex.classList.toggle('on', mirror);
    vy.classList.toggle('on', show === 'years'); vd.classList.toggle('on', show === 'dist');
    cv.classList.toggle('hide', show !== 'years'); dcv.classList.toggle('hide', show !== 'dist');
    chips.classList.toggle('hide', show !== 'years' || !(data && data.split)); dchips.classList.toggle('hide', show !== 'dist');
  };
  vy.onclick = () => { show = 'years'; mark(); load(); }; vd.onclick = () => { show = 'dist'; mark(); load(); };
  const title = () => (data && data.title) || titles[k];
  const pin = () => show === 'dist'
    ? { kind: 'dist', args: { column: sids[k].slice(4), group: mirror ? 'sex' : 'all' }, title: `${title()}: how it is spread`, topic: data && data.topic }
    : { kind: 'series', args: { series: sids[k], split: data && data.split ? split : 'none' }, title: title(), topic: data && data.topic };
  const own = p => ({ ...p, run: ctx.run, world: ctx.world, seed: ctx.seed });
  const pinState = () => { const on = pins.has(own(pin())); pinb.textContent = on ? 'Pinned ✓' : 'Pin to my workbench'; pinb.disabled = on || (show === 'years' ? !data : !(dist && dist.all)); };
  pinb.onclick = () => { pins.add(own(pin())); pinState(); };
  pinrow.append(pinb);
  box.append(views, cv, dcv, chips, dchips, say, legend, note, pinrow); sh.append(box);
  shapes.seriesBoard(cv, () => data, { year: () => curYear, waiting: () => failed || 'reading the run…' });
  shapes.distBoard(dcv, () => dist, { year: () => curYear });
  const load = async () => {
    const my = ++mine; failed = null; pinState();
    views.classList.toggle('hide', !isCol());
    if (!isCol()) show = 'years';
    if (show === 'dist') {
      dist = null; say.classList.add('hide'); legend.textContent = ''; mark();
      const d = await distBundle(sids[k].slice(4), ctx.run, mirror); if (my !== mine) return;
      dist = d; note.textContent = d.say ? '' : `${d.all.note || ''} ${mirror ? 'Women above the line, men below; the bars are people when the run says how many.' : ''}`.trim();
      legend.textContent = d.say ? '' : 'One strip per year, the first at the top; a darker cell holds a larger share of the people of that year; the 0 cell on the left holds the exact zeros. The ringed strip is the shared year, drawn again above with a peg at its median.';
      pinState(); return;
    }
    data = null; mark();
    try {
      const d = await seriesData(sids[k], ctx.run, split, cmpQuery()); if (my !== mine) return;
      data = d; note.textContent = d.note || '';
      const groups = d.series.some(x => ['group', 'poor', 'rich'].includes(x.role));
      legend.textContent = split !== 'none' && d.split && !groups ? OLDER : seriesSay(d);
      const s = cmp.world ? shapes.compareSay(d.diff) || (d.series.some(x => x.role === 'other') ? '' : OLDER) : '';
      say.textContent = s; say.classList.toggle('hide', !s);
      mark(); pinState();
    } catch (e) { if (my === mine) { failed = missing(e); note.textContent = failed; } }
  };
  followers.add(() => { if (!box.isConnected) return false; if (show === 'years') load(); });
  load();
}

/* ---------------- pins: boards kept for the workbench (localStorage) ----------------
 * A pin is {kind, args, run, world, seed, title, topic}; kind = series, dist, mobility, relation,
 * landscape, customs, personality (APP.md 9.9). A pin stored before M10 ({series, split: bool}) is a series. */
const PINS = 'lifesim.pins';
function normPin(p) {
  if (p.kind) return p;
  return { kind: 'series', args: { series: p.series, split: p.split === true ? 'rich_poor' : p.split || 'none' },
    run: p.run, world: p.world, seed: p.seed, title: p.title, topic: p.topic };
}
const pinKey = p => { const q = normPin(p), a = q.args || {}; return `${q.run}|${q.kind}|${JSON.stringify(Object.keys(a).sort().map(k => [k, a[k] ?? null]))}`; };
const pins = {
  all() { try { return (JSON.parse(localStorage.getItem(PINS)) || []).map(normPin); } catch { return []; } },
  save(list) { localStorage.setItem(PINS, JSON.stringify(list)); benchSign(); },
  has(p) { return this.all().some(q => pinKey(q) === pinKey(p)); },
  add(p) { if (!this.has(p)) this.save([...this.all(), normPin(p)]); },
  remove(p) { this.save(this.all().filter(q => pinKey(q) !== pinKey(p))); },
};
function benchSign() {
  const n = pins.all().length, b = document.querySelector('#signs .sign.bench i');
  if (b) b.textContent = n ? `${n} chart${n > 1 ? 's' : ''}` : 'no chart yet';
}

/* ---------------- the seeds of a world (B8): every headline number, seed by seed ---------------- */
async function seedsTable(box, run, compare) {
  box.replaceChildren(el('p', 'note', 'Reading the seeds…'));
  let d;
  try { d = await api(`seeds?run=${enc(run)}${compare ? '&compare=' + enc(compare) : ''}`); }
  catch (e) { box.replaceChildren(el('p', 'note', missing(e))); return; }
  const f = v => v == null ? '–' : shapes.number(v), other = d.other && Object.fromEntries(d.other.rows.map(r => [r.key, r]));
  const columns = ['Number', ...d.seeds.map(s => `seed ${s.seed ?? s}`), 'mean ± sd'];
  if (other) columns.push(`${worldName(d.other.world)} (${d.other.seeds.length} seeds)`, 'd');
  const rows = d.rows.map(r => {
    const row = [r.label, ...r.values.map(f), `${f(r.mean)} ± ${f(r.sd)}`];
    if (other) { const o = other[r.key], dd = d.d && d.d[r.key]; row.push(o ? `${f(o.mean)} ± ${f(o.sd)}` : '–', dd == null ? '–' : `${dd >= 0 ? '+' : '−'}${Math.abs(dd).toFixed(1)}`); }
    return row;
  });
  box.replaceChildren(el('p', null, `The world ${worldName(d.world)}: ${d.seeds.length} seed${d.seeds.length > 1 ? 's' : ''}, one column each, then their mean and the spread between seeds (sd).` +
    (other ? ` Beside it the world ${worldName(d.other.world)}, and d, the difference in seed spreads (Welch): shown only from 3 seeds a world; |d| ≥ 3 reads as a real difference.` : '')),
  table({ columns, rows }));
}
function openSeeds() {
  const ctx = scene.context, sh = sheetFrame('wide');
  const back = el('button', 'mini', '← Every series'); back.onclick = () => openObject('board');
  sh.append(el('div', 'section-title', 'The notice board'), el('div', 'title', 'The seeds of this world'), back);
  sh.children[2].id = 'sheettitle';
  const box = el('div'); sh.append(box);
  const draw = () => box.isConnected ? (seedsTable(box, ctx.run, cmp.world), true) : false;
  followers.add(draw); seedsTable(box, ctx.run, cmp.world);
  sh.append(el('p', 'note', '"Compare" on the year bar adds another world beside this one.'));
  if (view) view.selected = 'board';
  write({ ...address(), open: 'seeds' });
}

/* ---------------- my workbench: the pinned boards, side by side (a room that opens at once) ---------------- */
const GROUPS = [['everyone', 'everyone'], ['adults', 'adults (18–64)'], ['children', 'children'], ['retired', 'the retired'],
  ['wealth_1', 'the poorest fifth'], ['wealth_2', 'the second fifth'], ['wealth_3', 'the middle fifth'], ['wealth_4', 'the fourth fifth'],
  ['wealth_5', 'the richest fifth'], ['women', 'women'], ['men', 'men']];
const YEARS = [['burn', 'the years after the burn-in'], ['window', 'the 10 years up to the shared year'], ['all', 'all the years']];
/* the four ready-made charts (the old report's cross-sections); a column is found by id, else by its name */
const PRESETS = [
  { label: 'The Engel curve', y: [['food_share', 'hh_food_share'], /food share/i], x: [['income_pc', 'hh_income_pc', 'income_per_member'], /income per member/i], group: 'everyone' },
  { label: 'Money and happiness', y: [['H_mean'], /^happiness/i], x: [['money_pc'], /^money per member/i], group: 'adults' },
  { label: 'Effort against λ (workers)', y: [['effort_mean'], /effort/i], x: [['lambda_mean'], /value of money/i], group: 'adults' },
  { label: 'Effort against wealth rank (workers)', y: [['effort_mean'], /effort/i], x: [['wealth_rank'], /wealth rank/i], group: 'adults' },
];
const relQuery = (a, run) => `relation?run=${enc(run)}&x=${enc(a.x)}&y=${enc(a.y)}&group=${enc(a.group)}&years=${enc(a.years)}` +
  (a.years === 'window' ? `&year=${curYear ?? ''}` : '') + ((cmp.world || a.compare) ? `&compare=${enc(cmp.world || a.compare)}` : '');
const relData = (a, run) => cached(`r|${relQuery(a, run)}`, () => api(relQuery(a, run)));
const relColumns = run => cached(`rc|${run}`, async () => {
  const r = await api(`relation/columns?run=${enc(run)}`);
  if (Array.isArray(r)) return r;
  if (r.topics) return r.topics;
  const by = {};
  for (const c of r.columns || []) (by[c.topic] = by[c.topic] || { topic: c.topic, title: c.topic, columns: [] }).columns.push(c);
  return Object.values(by);
});

/* each kind of pin redraws from its route; all follow the workbench year, compare and seeds */
const BENCH = {
  series(card, p) {
    const cv = el('canvas', 'board'), say = el('p', 'note'); card.append(cv, say);
    let data = null, err = null;
    seriesData(p.args.series, p.run, p.args.split || 'none', cmpQuery()).then(d => { data = d; say.textContent = [seriesSay(d), cmp.world ? shapes.compareSay(d.diff) : ''].join(' ').trim(); })
      .catch(e => { err = missing(e); say.textContent = err; });
    shapes.seriesBoard(cv, () => data, { topic: p.topic, year: () => curYear, waiting: () => err || 'reading the run…' });
  },
  dist(card, p) {
    const cv = el('canvas', 'board tall'); card.append(cv);
    let data = null; distBundle(p.args.column, p.run, p.args.group === 'sex').then(d => { data = d; });
    shapes.distBoard(cv, () => data, { topic: p.topic, year: () => curYear });
  },
  mobility(card, p) { years.mobilityPart(card, { api, run: p.run, year: () => curYear }); },
  relation(card, p) {
    const cv = el('canvas', 'board'), say = el('p', 'note'); card.append(cv, say);
    let data = null, err = null;
    relData(p.args, p.run).then(d => { data = d; say.textContent = d.slope ? d.slope.say : ''; }).catch(e => { err = missing(e); say.textContent = err; });
    shapes.relationBoard(cv, () => data, { otherLabel: () => worldName(cmp.world || p.args.compare), waiting: () => err || 'reading the run…' });
  },
  landscape(card, p) {
    const a = p.args, cv = el('canvas', a.trait2 ? 'board tall' : 'board'), say = el('p', 'note'); card.append(cv, say);
    let data = null;
    api(`landscape?run=${enc(p.run)}&trait=${enc(a.trait)}${a.trait2 ? '&trait2=' + enc(a.trait2) : ''}&half=${enc(a.half || 'all')}`)
      .then(d => { data = d; say.textContent = d.note || ''; }).catch(e => { say.textContent = missing(e); });
    if (a.trait2) shapes.heatTable(cv, () => data && data.map && { title: `relative fitness by ${a.trait} and ${a.trait2}`, ...data.map }, { valueName: 'ω̄', strengthName: '(ω̄ − 1) / se' });
    else shapes.landscapeBoard(cv, () => data, { name: () => a.name || a.trait });
  },
  customs(card, p) {
    const cv = el('canvas', 'board'), say = el('p', 'note'); card.append(cv, say);
    let data = null;
    api(`customs?run=${enc(p.run)}`).then(d => { data = d.customs.find(c => c.id === p.args.custom) || { say: 'This custom is not measured in this run.' }; say.textContent = data.say || ''; })
      .catch(e => { say.textContent = missing(e); });
    shapes.customsBoard(cv, () => data);
  },
  personality(card, p) {
    const a = p.args, cv = el('canvas', 'board tall'), say = el('p', 'note'); card.append(cv, say);
    let data = null;
    api(`personality?run=${enc(p.run)}&outcome=${enc(a.outcome)}&x=${enc(a.x || '')}&y=${enc(a.y || '')}`)
      .then(d => { data = d; say.textContent = d.note || ''; }).catch(e => { say.textContent = missing(e); });
    shapes.heatTable(cv, () => data && data.map && { title: `${a.outcome}: above (coral) or below (sky) the mean`, ...data.map }, { valueName: 'difference', strengthName: 'z' });
  },
};
const FROM = { series: 'The years', dist: 'The years', mobility: 'The years', relation: 'My workbench', landscape: 'The findings', customs: 'The findings', personality: 'The findings' };
let benchToken = 0;
function openBench() {
  const room = $('room'), ctx = scene.context || {}, mine = ++benchToken; room.replaceChildren(); room.className = 'inside room';
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the story'), t = el('div');
  back.onclick = () => go('cover');
  t.append(el('small', null, 'Outside the story'), el('div', 'title', 'My workbench')); head.append(back, t); room.append(head);
  const bar = el('div', 'card benchyear'), say = el('b'), r = el('input'), rw = el('div');
  r.type = 'range'; r.min = 0; r.max = Math.max(0, (ctx.years || 1) - 1); r.setAttribute('aria-label', 'Year');
  const show = () => { say.textContent = `Year ${curYear}`; r.value = curYear; };
  r.oninput = () => { curYear = +r.value; ctx.year = curYear; ctxLine(ctx); store.set({ year: curYear }); write({ ...address(), year: String(curYear) }); show(); };
  const cmpRow = el('div', 'barrow'), sel = el('select'), cb = el('input'), l1 = el('label', null, 'Compare with '), l2 = el('label');
  cb.type = 'checkbox'; l1.append(sel); l2.append(cb, ' Show the seeds'); cmpRow.append(l1, l2);
  compareControls(sel, cb);
  rw.append(r, cmpRow); bar.append(say, rw); room.append(bar); toy.rider(r);
  if (curYear == null) curYear = +r.max;
  show();
  if (ctx.run) room.append(drawChart(ctx));
  const grid = el('div', 'pins'); room.append(el('div', 'section-title', 'Pinned boards'), grid);
  const render = () => {
    const list = pins.all(); grid.replaceChildren();
    if (!list.length) { grid.append(el('p', 'note', 'Nothing here yet. Open a place in The years and press "Pin to my workbench": its board waits here.')); return; }
    for (const p of list) {
      const card = el('div', 'card'), acts = el('p'), a = p.args || {};
      const how = p.kind === 'series' && a.split && a.split !== 'none' ? ` · ${(SPLITS.find(s => s[0] === a.split) || [, a.split])[1].toLowerCase()}` : p.kind === 'dist' && a.group === 'sex' ? ' · women and men' : '';
      card.append(el('small', null, `${FROM[p.kind] || ''} · ${p.world} · seed ${p.seed}${how}`), el('div', 'title', p.title));
      try { (BENCH[p.kind] || BENCH.series)(card, p); } catch (e) { card.append(el('p', 'note', e.message)); }
      const rm = el('button', 'mini', 'Remove');
      if (p.kind === 'series' || p.kind === 'dist') {
        const open = el('button', 'mini', 'Open in The years');
        open.onclick = () => go('years', { run: p.run, open: 'series:' + (p.kind === 'dist' ? 'col:' + a.column : a.series) });
        acts.append(open, ' ');
      }
      rm.onclick = () => { pins.remove(p); render(); };
      acts.append(rm); card.append(acts); grid.append(card);
    }
  };
  render(); benchRender = render;
  followers.add(() => { if (mine !== benchToken || !room.classList.contains('open')) return false; render(); });
  room.append(el('p', 'note', 'A pinned board keeps its run; its peg stands at the year above, which is the year of every chapter. "Compare with" and "Show the seeds" apply to every board that can show them.'));
  showRoom(null);
}

/* P4: "Draw a new chart": show [y] against [x] for [group] in [years], compared with the shared world */
function drawChart(ctx) {
  const card = el('div', 'card'), presets = el('div', 'chips'), form = el('div', 'barrow');
  const sel = () => el('select'), ys = sel(), xs = sel(), gs = sel(), yrs = sel();
  const lab = (text, s) => { const l = el('label', null, text); l.append(' ', s); return l; };
  form.append(lab('Show', ys), lab('against', xs), lab('for', gs), lab('in', yrs));
  for (const [s, list] of [[gs, GROUPS], [yrs, YEARS]]) s.append(...list.map(([v, t]) => { const o = el('option', null, t); o.value = v; return o; }));
  const cv = el('canvas', 'board'), say = el('p', 'readout hide'), note = el('p', 'note'), pinb = el('button', 'pill', 'Keep on the workbench'), pinrow = el('p');
  pinrow.append(pinb);
  card.append(el('div', 'section-title', 'Draw a new chart'), presets, form, cv, say, note, pinrow);
  let data = null, err = null, cols = [], mine = 0;
  shapes.relationBoard(cv, () => data, { otherLabel: () => worldName(cmp.world), waiting: () => err || 'choose two columns, or a ready-made chart' });
  const args = () => ({ x: xs.value, y: ys.value, group: gs.value, years: yrs.value });
  const name = id => { for (const g of cols) for (const c of g.columns) if (c.id === id) return c.title; return id; };
  const own = () => ({ kind: 'relation', args: args(), run: ctx.run, world: ctx.world, seed: ctx.seed, title: `${name(ys.value)} against ${name(xs.value)}, ${gs.selectedOptions[0].text}` });
  const pinState = () => { const on = data && pins.has(own()); pinb.textContent = on ? 'On the workbench ✓' : 'Keep on the workbench'; pinb.disabled = !data || on; };
  pinb.onclick = () => { pins.add(own()); pinState(); if (benchRender) benchRender(); };
  const ask = async () => {
    const my = ++mine; data = null; err = null; say.classList.add('hide'); note.textContent = ''; pinState();
    if (!xs.value || !ys.value) return;
    try {
      const d = await relData(args(), ctx.run); if (my !== mine) return;
      data = d; note.textContent = d.note || ''; say.textContent = d.slope ? d.slope.say : ''; say.classList.toggle('hide', !d.slope);
    } catch (e) { if (my === mine) { err = missing(e); note.textContent = err; } }
    pinState();
  };
  for (const s of [xs, ys, gs, yrs]) s.onchange = () => { presets.querySelectorAll('.chip').forEach(b => b.classList.remove('on')); ask(); };
  const find = ([ids, re]) => { const all = cols.flatMap(g => g.columns); return (all.find(c => ids.includes(c.id)) || all.find(c => re.test(c.title)) || {}).id; };
  relColumns(ctx.run).then(list => {
    cols = list;
    for (const s of [ys, xs]) {
      const none = el('option', null, '…'); none.value = ''; s.append(none);
      for (const g of list) {
        const og = el('optgroup'); og.label = g.title || g.topic;
        og.append(...g.columns.map(c => { const o = el('option', null, c.title + (c.household ? ' (household)' : '')); o.value = c.id; return o; }));
        s.append(og);
      }
    }
    for (const pr of PRESETS) {
      const b = el('button', 'chip', pr.label), x = find(pr.x), y = find(pr.y);
      b.disabled = !x || !y; if (b.disabled) b.title = 'This run does not have these columns yet';
      b.onclick = () => { xs.value = x; ys.value = y; gs.value = pr.group; yrs.value = 'burn'; presets.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c === b)); ask(); };
      presets.append(b);
    }
  }).catch(e => { err = missing(e); note.textContent = err; form.classList.add('hide'); });
  followers.add(() => { if (!card.isConnected) return false; ask(); });
  card.append(el('p', 'note', 'Each point is the mean of y in one of 15 bins of x holding as many people (or households) each; the band is ± 1.96 standard errors counted person by person, so a long life does not count as many independent years. A compared world is dashed.'));
  return card;
}
let benchRender = null;

function message(title, text, action) {
  const sh = sheetFrame();
  sh.append(el('div', 'title', title), el('p', 'claim', text));
  if (action) { const b = el('button', 'pill', action.label); b.onclick = action.run; sh.append(b); }
}

/* ---------------- rooms: the inside of an object ---------------- */
function table(tb) {
  const t = el('table', 'plain'), head = el('tr');
  tb.columns.forEach(c => head.append(el('th', null, c)));
  t.append(head);
  for (const r of tb.rows) { const tr = el('tr'); r.forEach((v, i) => tr.append(el('td', i ? 'n' : null, v))); t.append(tr); }
  return t;
}
const VERDICT_CLS = { supported: 'ok', refuted: 'no', undecided: 'wait', 'not testable yet': 'wait' };
/* what a chapter module may ask of the shell (its rooms and its sheet parts) */
function chapterShell() {
  const ctx = scene.context || {}, room = $('room');
  const own = p => normPin({ split: false, ...p, run: ctx.run, world: ctx.world, seed: ctx.seed });
  return { api, run: ctx.run, year: ctx.year, yearNow: () => curYear, look, playing: () => playing && (lived() ? 'live' : 'fast'), phase: () => playAcc, back: closeRoom, go: (chapter, extra) => go(chapter, extra),
    /* M10: compare and seeds, the seeds table, a missing route said plainly */
    cmp: () => cmp, follow: f => followers.add(f), seedsTable: (box, run, compare) => seedsTable(box, run, compare), missing,
    subject: () => subjects.find(address().subject), openSubject: id => subjects.sheet(id, subjectShell),
    closeSheet: () => closeSheet(), openObj: o => openObject(o.id, o),
    roomEl: () => room, walkIn: (at, keep) => walkIn(at, keep), stage: () => st, wrap: $('wrap'),
    setYear: y => setYear(y), address: (open) => write({ ...address(), open: open || '' }),
    legend: setLegend,
    refreshBar: () => { if (curYear != null) setYear(curYear); },
    question: q => { const ch = chapters.find(c => c.id === address().chapter); $('capq2').textContent = q || (ch ? ch.question : ''); },
    setLens: (lens, gene) => write({ ...address(), lens: lens === 'village' ? '' : lens, gene: lens === 'genes' ? gene : '' }),
    open: id => { if (objects[id]) { openRoom(objects[id]); room.scrollTop = 0; } },
    room: id => { if (objects[id]) { openRoom(objects[id]); room.scrollTop = 0; } },
    sheet: arg => { if (objects[arg]) { openObject(arg); return null; } return sheetFrame(arg); },   // an object's sheet, or an empty one (a class)
    pin: p => pins.add(own(p)), pinned: p => pins.has(own(p)),
    /* A new world (M9): a scene asked again (the queue moves), the current world, the job indicator */
    setScene: sc => { scene = sc; objects = Object.fromEntries(sc.objects.map(o => [o.id, o]));
      const i = document.querySelector(`#signs .sign[data-id="${address().chapter}"] i`); if (i && sc.status) i.textContent = sc.status; },
    useRun: run => use(run), reload: () => route(),
    jobs: text => { $('jobs').classList.toggle('hide', !text); $('jobsay').textContent = text || ''; } };
}
let roomToken = 0, roomFrames = 0;
/* the room opens from where its object stands: `at` = fractions of the 320 x 200 frame, or null = its middle */
function showRoom(at) {
  const room = $('room'), px = (v, n, o, off) => at ? `${st.at[o] + v * n * st.at.k - off}px` : '50%';
  room.style.setProperty('--zx', px(at && at.x, st.W, 'x', room.offsetLeft)); room.style.setProperty('--zy', px(at && at.y, st.H, 'y', room.offsetTop));
  stopPlay(); closeSheet(true); room.classList.add('open'); $('wrap').classList.add('in'); roomFrames = 0;
}
function openRoom(o) {
  const room = $('room'), mine = ++roomToken; room.replaceChildren(); room.className = 'inside room';
  if (o.opens && o.opens.depth === 'room' && view && view.room) {       // a chapter draws its own rooms
    view.room(room, o, chapterShell()).catch(e => { if (mine === roomToken) room.append(el('p', 'claim', e.message)); });
  } else {
    const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island');
    back.onclick = closeRoom;
    const t = el('div'); t.append(el('small', null, 'Inside'), el('div', 'title', o.sheet.title));
    head.append(back, t); room.append(head);
    if (o.sheet.claim) room.append(el('p', null, o.sheet.claim));
    for (const tb of o.sheet.tables || []) room.append(el('div', 'section-title', tb.title), table(tb));
  }
  const at = view && view.where ? view.where(o.id) : null;
  showRoom(at);
  write({ ...address(), open: 'room:' + o.id });
}
/* a room a chapter fills itself (The people: the family river, two fates): open it, zoomed from `at` */
function walkIn(at, keep) {
  const room = $('room'); ++roomToken; room.replaceChildren(); room.className = 'inside room';
  showRoom(at); room.scrollTop = 0;
  if (keep) write({ ...address(), open: keep });
  return room;
}
function closeRoom() { $('room').classList.remove('open'); $('wrap').classList.remove('in'); write({ ...address(), open: '' }); }

/* ---------------- the year bar: one shared year, a hill to walk it on, Play only when pressed ---------------- */
const trange = $('trange'), HILL = 'lifesim.hill', PACE = 'lifesim.pace';
let curYear = null, playing = false, playAcc = 0, pace = localStorage.getItem(PACE) === 'fast' ? 'fast' : 'live';
/* "Live it" (a year in look.live_seconds, with its events) where the chapter can play one, else "Fast" */
const lived = () => pace === 'live' && !!(view && view.live);
/* the four numbers of a year: their place in a timeline row, their series (for the seeds and the other world), their colour */
const NUMS = [
  { key: 'pop', label: 'People alive', series: 'pop', color: t => t.leafLight, say: v => Math.round(v).toLocaleString('en').replace(/,/g, ' ') },
  { key: 'happiness', label: 'Happiness', series: 'mean:H_mean', color: t => t.happy[3], say: v => v.toFixed(2) },
  { key: 'gini', label: 'Gini of wealth', series: 'gini_wealth', color: t => t.money, say: v => v.toFixed(2) },
  { key: 'food', label: 'Food price', series: 'p_food', color: t => t.food, say: v => v.toFixed(2) }];
let shown = NUMS.find(n => n.key === localStorage.getItem(HILL)) || NUMS[0], hillData = null, hillAsk = 0;
toy.hill(trange, () => hillData);
$('tnums').append(...NUMS.map(n => {
  const b = el('button'); b.append(el('small', null, n.label), el('b')); b.dataset.key = n.key;
  b.onclick = () => { shown = n; localStorage.setItem(HILL, n.key); drawHill(); };
  return b;
}));
/* the hill of the chosen number; "Compare with" and "Show the seeds" add their lines on the same scale */
async function drawHill() {
  const mine = ++hillAsk, rows = view && view.timeline;
  for (const b of $('tnums').children) { const on = b.dataset.key === shown.key; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }
  $('tcmpsay').textContent = '';
  if (!rows) { hillData = null; return; }
  hillData = { y: rows.map(r => r[shown.key]), color: shown.color(toy.tokens()), lines: [] };
  if (!cmp.world && !cmp.seeds) return;
  try {
    const run = scene.context.run, d = await seriesData(shown.series, run, 'none', cmpQuery()); if (mine !== hillAsk) return;
    const on = x => { const at = new Map(d.x.map((y, i) => [y, x.y[i]])); return rows.map(r => at.get(r.year) ?? null); };
    hillData = { ...hillData, lines: d.series.filter(x => x.role === 'seed' || x.role === 'other').map(x => ({ y: on(x), dash: x.role === 'other' })) };
    $('tcmpsay').textContent = [seriesSay(d), cmp.world ? shapes.compareSay(d.diff) : ''].filter(Boolean).join(' ');
  } catch (e) { if (mine === hillAsk) $('tcmpsay').textContent = missing(e); }
}
followers.add(() => { cmpButton(); drawHill(); });
const cmpButton = () => $('tcmpbtn').classList.toggle('on', !!(cmp.world || cmp.seeds));
$('tcmpbtn').onclick = () => $('tcmpbtn').setAttribute('aria-expanded', !$('tcmprow').classList.toggle('hide'));
function stopPlay() { playing = false; $('tplay').textContent = '▶ Play'; }
function showBar() {
  const on = !!(view && view.timeline);
  $('timebar').classList.toggle('hide', !on); stopPlay();
  if (!on) { drawHill(); return; }
  cmp.options = scene.compare || []; compareControls($('tcompare'), $('tseeds')); cmpButton();
  $('tpace').classList.toggle('hide', !view.live); showPace();
  const ys = view.timeline.map(r => r.year);
  trange.min = ys[0]; trange.max = ys[ys.length - 1];
  setYear(scene.context.year ?? ys[ys.length - 1]); drawHill();
}
function setYear(y, live = false) {
  if (!view || !view.setYear) return;
  view.setYear(Math.max(+trange.min, Math.min(+trange.max, Math.round(y))), live);
  const r = view.row(), row = view.timeline.find(x => x.year === r.year) || {}; curYear = r.year; trange.value = r.year;
  $('tyear').textContent = `Year ${r.year}`; $('tsay').textContent = $('tsay').title = r.say;
  for (const b of $('tnums').children) { const n = NUMS.find(x => x.key === b.dataset.key), v = row[n.key]; b.lastChild.textContent = v == null ? '–' : n.say(v); }
  scene.context.year = r.year; ctxLine(scene.context);
  store.set({ year: r.year }); write({ ...address(), year: String(r.year) });
}
$('tplay').onclick = () => {
  if (playing) return stopPlay();
  if (curYear >= +trange.max) setYear(+trange.min);
  playing = true; playAcc = lived() ? 0.8 : 0; $('tplay').textContent = '❚❚ Pause';        // the first lived year starts soon after the click
};
const showPace = () => { for (const b of $('tpace').children) { const on = b.dataset.pace === pace; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); } };
$('tpace').onclick = e => { const p = e.target.dataset.pace; if (!p) return; pace = p; localStorage.setItem(PACE, p); playAcc = 0; showPace(); };
trange.oninput = () => { stopPlay(); setYear(+trange.value); };

/* ---------------- where the island sits: the largest place left free by what floats on the stage ----------------
 * A chapter may set view.box = {x, y, w, h}, the part of the 320 x 200 frame that must stay visible (then the title
 * card stays above it); without it the island is round (ISLE) and its empty corners may pass beside the cards. */
const ISLE = { x: 12, y: 18, w: 300, h: 178, cx: 162, cy: 106, rx: 147, ry: 86 };
const lerpAt = (a, b, f) => ({ x: toy.lerp(a.x, b.x, f), y: toy.lerp(a.y, b.y, f), k: toy.lerp(a.k, b.k, f) });
function place() {
  const W = $('stage').clientWidth, H = $('stage').clientHeight, small = innerWidth < 900, open = $('sheet').classList.contains('open');
  const box = (view && view.box) || ISLE, round = box === ISLE, dock = $('dock'), mid = $('mid'), tl = $('topleft'), co = $('corner');
  const card = { x: tl.offsetLeft + tl.offsetWidth + 8, y: tl.offsetTop + tl.offsetHeight + 8 };
  const L = small ? 8 : tl.offsetLeft;
  let R = W - 12, T = small || !round ? card.y : 50, B = H - 14;
  if (mid.offsetHeight) B = dock.offsetTop + mid.offsetTop - 6; else if (small || !round) B = dock.offsetTop - 6;
  if (open) { if (small) B = Math.min(B, $('sheet').offsetTop - 6); else R = $('sheet').offsetLeft - 10; }
  const fit = () => { const k = Math.max(0.3, Math.min((R - L) / box.w, (B - T) / box.h));
    return { k, x: (L + R) / 2 - (box.x + box.w / 2) * k, y: (T + B) / 2 - (box.y + box.h / 2) * k }; };
  const covers = (f, x, y) => Math.hypot((x - f.x - ISLE.cx * f.k) / (ISLE.rx * f.k), (y - f.y - ISLE.cy * f.k) / (ISLE.ry * f.k)) < 1;
  let f = fit();
  if (round && !small) {
    while (T < card.y && covers(f, card.x, card.y)) { T += 6; f = fit(); }                       // the title card never covers the island
    if (co.offsetHeight) { const x = dock.offsetLeft + co.offsetLeft - 8, y = dock.offsetTop + co.offsetTop - 8;
      while (B > y && covers(f, x, y)) { B -= 6; f = fit(); } }
  }
  f.box = box; f.cx = (L + R) / 2; f.cy = (T + B) / 2;
  return f;
}
let spot = null, spotSize = '';

/* ---------------- the camera (LIVING_ISLAND.md §3.5): it goes to whoever the chapter follows (view.focus()) and stays with
 * them; the wheel zooms where the pointer is, dragging moves, Esc goes back to the whole island. cam.z = the zoom you chose,
 * cam.at = the place you chose; null = the chapter's own. */
const cam = { z: null, at: null, id: null };
const wide = () => { cam.z = cam.at = null; };
function shot(f) {                                          // the place of the island, seen through the camera
  const F = (view && view.focus && view.focus()) || null, id = F ? F.id : null;
  if (id !== cam.id) { cam.id = id; if (id != null) wide(); }                    // someone new in hand: go to them
  const z = cam.z || (F ? look.zoom_person : 1), b = f.box, free = Math.min(1, (z - 1) / 0.8), mx = b.x + b.w / 2, my = b.y + b.h / 2;
  const near = (v, m, half) => m + Math.max(-half, Math.min(half, v - m)) * free, to = cam.at || F || { x: mx, y: my };
  const x = near(to.x, mx, b.w / 2), y = near(to.y, my, b.h / 2), k = f.k * z;
  $('whole').classList.toggle('hide', !cam.z && !cam.at);
  return { k, x: (z > 1 ? f.cx : f.x + mx * f.k) - x * k, y: (z > 1 ? f.cy : f.y + my * f.k) - y * k, z, mid: { x, y } };
}
let shotNow = null;
function zoomBy(delta) {
  const m = st.mouse, z0 = shotNow ? shotNow.z : 1, z = Math.max(1, Math.min(look.zoom_max, z0 * Math.exp(-delta * 0.0012)));
  if (z <= 1.001 && cam.id == null) return wide();
  const held = cam.id != null && !cam.at;                    // following someone: they stay in the middle
  if (!held && m && shotNow) { const c = shotNow.mid, f = 1 - z0 / z, X = (m.px - shotNow.x) / shotNow.k, Y = (m.py - shotNow.y) / shotNow.k;
    cam.at = { x: c.x + (X - c.x) * f, y: c.y + (Y - c.y) * f }; }
  cam.z = z;
}
function dragBy(dx, dy) {
  if (!shotNow || shotNow.z <= 1.001) return;                // the whole island is already in sight
  cam.z = shotNow.z; cam.at = { x: shotNow.mid.x - dx / shotNow.k, y: shotNow.mid.y - dy / shotNow.k };
}
$('whole').onclick = () => { if (cam.id != null) closeSheet(); wide(); };
/* ---------------- a change of chapter on the same island (LIVING_ISLAND.md §3.3): what the old chapter had sinks into the
 * ground from the square outwards, then what the new one has rises the same way. Chapters that show the same things
 * (view.world: the village, the huts) simply swap; one without a world of this island changes at once. */
const SINK_S = 0.6, RISE_S = 0.9, WAVE = 0.45;               // seconds; WAVE = the share of the time the edge waits for the square
let ghost = null, turn = 9;                                  // the chapter that leaves; seconds since the change
function change(old, next) {
  const same = old && next && old.world === next.world, on = !st.reduced && !same && next && next.world && old;
  ghost = on && old.world ? old : null; turn = on ? (ghost ? 0 : SINK_S) : 9;
}
const wave = f => (x, y) => { const d = Math.min(1, Math.hypot(x - ISLE.cx, (y - ISLE.cy) * 1.8) / ISLE.rx) * WAVE, g = Math.max(0, Math.min(1, (f - d) / (1 - WAVE))); return g * g * (3 - 2 * g); };
function turning(s, dt) {                                    // sets s.rise(x, y) and s.roads (the streets) for the chapters; true while the old one is still there
  if (turn >= SINK_S + RISE_S) { s.rise = null; s.roads = 1; ghost = null; return false; }
  turn += dt;
  const out = ghost && turn < SINK_S, f = Math.min(1, out ? turn / SINK_S : (turn - SINK_S) / RISE_S), w = wave(f);
  s.rise = out ? (x, y) => 1 - w(x, y) : w; s.roads = out ? 1 - f : f;
  if (!out) ghost = null;
  return out;
}
/* night: only where the chapter asks for it (view.night, the cover); it falls and lifts in about a second */
let dark = 0, lights = null;
function nightfall(s, dt) {
  const n = !ghost && view.night; if (n) lights = n;
  dark = s.reduced ? +!!n : Math.max(0, Math.min(1, dark + (n ? 0.9 : -1.6) * dt));
  if (dark > 0 && lights) toy.night(s.ctx, s.view, dark * dark * (3 - 2 * dark), lights, s.t);
}
/* A new world is seen from above (§3.3): the camera starts where your island filled the window and moves up until it is one
 * of many, and back down when you leave. view.mine() = where your own island is in the sea of worlds. */
let mineWas = null;
function above(next) {
  const m = next.mine && next.mine(); if (st.reduced || !spot || !shotNow) { mineWas = m; return; }
  const isl = p => ({ x: spot.x + p.x * spot.k, y: spot.y + p.y * spot.k, r: p.r * spot.k });
  const from = m ? !mineWas && isl({ x: ISLE.cx, y: ISLE.cy, r: ISLE.rx }) : mineWas && isl(mineWas), to = m || { x: ISLE.cx, y: ISLE.cy, r: ISLE.rx };
  if (from) { const k = from.r / to.r; spot = { k, x: from.x - to.x * k, y: from.y - to.y * k }; }
  mineWas = m;
}
/* a dotted thread ties what is selected on the island to its sheet */
function thread(s) {
  const sh = $('sheet'); if (!sh.classList.contains('open') || innerWidth < 900 || !view || inRoom()) return;
  const F = view.focus && view.focus(), w = !F && view.selected && view.where && view.where(view.selected);
  if (!F && !w) return;
  const x = (F ? F.x : w.x * 320) * s.at.k + s.at.x, y = (F ? F.y - F.top : w.y * 200) * s.at.k + s.at.y, d = s.ctx.canvas.width / $('stage').clientWidth;
  s.ctx.save(); s.ctx.setTransform(d, 0, 0, d, 0, 0);
  toy.thread(s.ctx, x, y - 8, sh.offsetLeft, sh.offsetTop + 58, s.t); s.ctx.restore();
}

$('tbar').addEventListener('wheel', e => { if (!e.deltaX) { $('tbar').scrollLeft += e.deltaY; e.preventDefault(); } }, { passive: false });

/* ---------------- the stage: one loop, the chapter draws ---------------- */
const tipEl = $('tip');
const inRoom = () => $('room').classList.contains('open');
const st = toy.stage($('stage'), {
  frame(s, dt) {
    const want = shotNow = shot(place()), size = `${innerWidth}x${innerHeight}`;
    spot = !spot || size !== spotSize || s.reduced ? want : lerpAt(spot, want, Math.min(1, dt * (s.dragging ? 30 : cam.z ? 12 : 5))); spotSize = size;
    return spot;
  },
  still: () => inRoom() && ++roomFrames > 40,                         // nothing moves under an open room
  onFrame(s, dt) {
    if (!view) { toy.sea(s.ctx, s.W, s.H, s.t, s.view); return; }
    if (turning(s, dt)) { ghost.frame(s, dt); nightfall(s, dt); return; }
    if (playing && view.timeline) {
      playAcc += dt * (lived() ? 1 / look.live_seconds : look.fast_years);
      if (playAcc >= 1) { const n = Math.floor(playAcc); playAcc -= n; setYear(curYear + n, lived()); if (curYear >= +trange.max) stopPlay(); }
    }
    view.frame(s, dt);
    nightfall(s, dt);
    thread(s);
    const h = inRoom() || s.dragging || s.rise ? null : view.hover(s);
    $('stage').style.cursor = s.dragging ? 'grabbing' : h ? 'pointer' : shotNow.z > 1.001 ? 'grab' : '';
    toy.tip(tipEl, s.mouse, h ? `<b>${h.label}</b><br>${h.tip}` : null);
  },
  onDrag: dragBy, onWheel: zoomBy,
  onClick(s) {
    if (!view) return;
    const h = view.hover(s);
    if (h) { view.click && view.click(s, h); openObject(h.id); } else if ($('sheet').classList.contains('open')) closeSheet();
  } });
addEventListener('keydown', e => { if (e.key === 'Escape') { if ($('room').classList.contains('open')) { if (!(view && view.bench)) closeRoom(); } else { closeSheet(); wide(); } } });

/* ---------------- routing ---------------- */
let token = 0;
async function route() {
  if (!chapters.length) return;                                             // the chapter list is still loading: start() routes once it has come
  const a = address(), ch = chapters.find(c => c.id === a.chapter) || chapters[0], mine = ++token;
  mark(ch.id);
  if (ch.id !== 'worlds') $('jobs').classList.add('hide');                   // A new world keeps it up to date
  $('room').classList.remove('open'); $('room').replaceChildren(); $('wrap').classList.remove('in');
  let sc;
  $('lenses').classList.add('hide'); $('genes').classList.add('hide');            // The years shows its lens chips
  $('tbar').classList.add('hide'); $('tbar').replaceChildren();                   // The people shows its casting chips
  const lensq = ch.id === 'years' && a.lens ? `&lens=${encodeURIComponent(a.lens)}&gene=${encodeURIComponent(a.gene)}` : '';
  try { sc = await api(`scene/${ch.id}?run=${encodeURIComponent(a.run)}&year=${encodeURIComponent(a.year)}${lensq}`); }
  catch (e) {
    if (mine !== token) return;
    view = null; objects = {}; showBar(); caption(ch, null); setLegend(''); $('all').classList.add('hide');
    const run = a.run || (catalog && defaultRun);
    message('Nothing to show yet', e.message, e.status === 409 && run ? { label: 'Compute it now', run: () => compute(run) } : null);
    return;
  }
  if (mine !== token) return;
  scene = sc; objects = Object.fromEntries(sc.objects.map(o => [o.id, o]));
  $('subjects').classList.toggle('hide', ch.id !== 'cover'); $('subjects').replaceChildren();
  if (ch.id === 'cover') subjects.chips($('subjects'), subjectShell, a.subject);
  if (view && view.leave) view.leave();                                      // the chapter you leave lets go of the keys
  const old = view; view = null; wide(); cam.id = null;
  view = (ch.built && MODULES[ch.id] ? MODULES[ch.id] : building).make(sc, { t0: st.t, ...chapterShell() });
  change(old, view); above(view); $('wrap').classList.toggle('night', !!view.night);
  caption(ch, sc.context);
  curYear = sc.context.year; showBar();
  const legend = view.legend ? view.legend() : sc.legend;
  if (view.question && view.question()) $('capq2').textContent = view.question();
  setLegend(legend);
  $('all').classList.toggle('hide', !listObject());
  $('corner').classList.toggle('hide', !!view.bench);
  if (sc.context.run) store.set({ run: sc.context.run });
  closeSheet(true);
  if (view.bench) openBench();
  else if (a.open.startsWith('room:') && objects[a.open.slice(5)]) openRoom(objects[a.open.slice(5)]);
  else if (a.open === 'worlds') pickWorld();
  else if (a.open === 'how') openHow();
  else if (a.open === 'subjects') subjects.all(subjectShell);
  else if (a.open.startsWith('subject:')) subjects.sheet(a.open.slice(8), subjectShell);
  else if (a.open === 'seeds' && view.timeline) openSeeds();
  else if (a.open.startsWith('series:') && view.timeline) openSeries(a.open.slice(7));
  else if (view.openAddress && view.openAddress(a.open)) { /* the chapter opened it (The people: person:, river:, fates:) */ }
  else if (objects[a.open]) openObject(a.open);
}
addEventListener('hashchange', route);

/* ---------------- the world chip and the run picker sheet ---------------- */
let defaultRun = null, look = null;                         // look = config/app.yaml `look`: the colours of happiness, the speeds of Play
const num = (v, like = v) => v == null ? '–' : Math.abs(like) >= 100 ? Math.round(v).toLocaleString('en').replace(/,/g, ' ') : v.toFixed(3);
const NAMES = { pop_mean: 'people', gini_wealth: 'Gini of wealth', mean_H: 'happiness', lambda2: 'λ₂ (memory of origin)' };
const mb = b => b >= 1e9 ? `${(b / 1e9).toFixed(1)} GB` : `${Math.round(b / 1e6)} MB`;

async function pickWorld() {
  catalog = await api('catalog');
  const sh = sheetFrame('wide'), cur = address().run || defaultRun;
  sh.append(el('div', 'section-title', 'The current world'), el('div', 'title', 'Choose a world'));
  sh.lastChild.id = 'sheettitle';
  sh.append(el('p', null, `${Object.keys(catalog.runs).length} runs in ${Object.keys(catalog.worlds).length} worlds, ${mb(catalog.bytes_total)} on disk. ` +
    'A world is every run with the same rules except the seed; each chapter uses its typical seed unless you pick another.'));
  const groups = [...catalog.experiments.map(e => [`Experiment: ${e.label}`, e.worlds]), ['Default worlds', catalog.baselines],
    ['Other worlds', catalog.other_worlds], ['Scratch runs', catalog.scratch]];
  const done = new Set();
  for (const [title, ids] of groups) {
    const list = ids.filter(w => !done.has(w)); if (!list.length) continue;
    sh.append(el('div', 'section-title', title));
    for (const wid of list) { done.add(wid); sh.append(worldCard(catalog.worlds[wid], cur)); }
  }
  if (catalog.older.n_runs) sh.append(el('p', 'note', `${catalog.older.n_runs} runs from older model versions (${mb(catalog.older.bytes)}) are not comparable and are not shown.`));
  write({ ...address(), open: 'worlds' });
}
function worldCard(w, cur) {
  const card = el('div', 'card');
  card.append(el('b', null, w.label));
  card.append(el('p', null, `${w.n_seeds} seed${w.n_seeds > 1 ? 's' : ''} · ${mb(w.bytes)}` +
    Object.entries(w.headline).map(([k, s]) => s ? ` · ${NAMES[k] || k} ${num(s.mean)}` : '').join('')));
  for (const id of w.runs) {
    const r = catalog.runs[id], row = el('div', 'row');
    row.append(el('span', null, `seed ${r.seed} · ${r.years} years${r.typical || id === w.typical ? ' · typical seed' : ''}`));
    if (r.failed) row.append(el('small', 'chip', 'failed'));
    if (r.logs_deleted) row.append(el('small', 'chip', 'logs deleted'));
    if (id === cur) row.append(el('small', 'chip on', 'in use'));
    else if (r.sealed) row.append(el('small', 'chip', 'sealed by a bet'));
    else { const b = el('button', 'mini', 'Use this run'); b.onclick = () => use(id); row.append(b); }
    row.title = id; card.append(row);
  }
  return card;
}
function use(run) { store.set({ run, year: '' }); write({ ...address(), run, year: '', open: '' }, true); refreshSigns(run); }
$('world').onclick = pickWorld;

/* computing a missing summary or digest: the job indicator carries a log meanwhile */
toy.carrier($('jobpeg'));
$('jobs').onclick = () => go('worlds');                    // the runs being built live in A new world
async function compute(run) {
  $('jobs').classList.remove('hide'); $('jobsay').textContent = 'reading the run…';
  try {
    catalog = await api('catalog');
    if (catalog.runs[run] && catalog.runs[run].summary_missing) await api(`runs/${encodeURIComponent(run)}/summarise`, { method: 'POST' });
    await api(`runs/${encodeURIComponent(run)}/digest`, { method: 'POST' });
  } catch (e) { message('It did not work', e.message); return; }
  finally { $('jobs').classList.add('hide'); }
  await refreshSigns(run); route();
}

/* ---------------- search: chapters, runs and people (Z9: by name or id, M8) ---------------- */
let findToken = 0;
$('find').oninput = async e => {
  const q = e.target.value.trim().toLowerCase(), box = $('results'), mine = ++findToken;
  if (!catalog) catalog = await api('catalog');
  const hits = [], run = (scene && scene.context && scene.context.run) || address().run || defaultRun;
  if (q) {
    for (const c of chapters) if ((c.title + ' ' + c.question).toLowerCase().includes(q)) hits.push([c.title, c.sign.toLowerCase(), () => go(c.id)]);
    for (const [id, r] of Object.entries(catalog.runs)) if ((id + ' ' + (r.world || '')).toLowerCase().includes(q)) hits.push([id, 'a run', () => use(id)]);
    if (run && (q.length >= 2 || /^#?\d+$/.test(q))) {
      try {
        const d = await api(`runs/${encodeURIComponent(run)}/search?q=${encodeURIComponent(q)}`);
        if (mine !== findToken) return;
        for (const p of d.results) hits.push([p.name, `a person · ${p.born ?? '?'}–${p.died ?? ''} · #${p.id}${p.sample ? ' · on the island' : ''}`,
          () => go('people', { open: 'person:' + p.id })]);
      } catch { /* a run without logs: no people to find */ }
    }
  }
  if (mine !== findToken) return;
  box.replaceChildren(...hits.slice(0, 12).map(([t, k, f]) => { const b = el('button', 'row'); b.append(el('span', null, t), el('small', null, k));
    b.onclick = () => { f(); e.target.value = ''; box.classList.add('hide'); }; return b; }));
  box.classList.toggle('hide', !hits.length);
};

/* ---------------- start ---------------- */
async function refreshSigns(run) {
  const d = await api(`chapters?run=${encodeURIComponent(run || '')}`);
  chapters = d.chapters; defaultRun = d.run;
  const on = document.querySelector('#signs .sign.on');
  for (const c of chapters) { const b = document.querySelector(`#signs .sign[data-id="${c.id}"] i`); if (b) b.textContent = c.status; }
  benchSign();
  return on;
}
async function start() {
  toy.branch($('branch'));
  const known = subjects.load(api);                          // the subjects come before the first chapter is shown
  let d;
  try { d = await api(`chapters?run=${encodeURIComponent(address().run)}`); }
  catch (e) {   // a run kept in localStorage may have been deleted: start again from the default
    store.set({ run: '' }); d = await api('chapters');
  }
  await known;
  chapters = d.chapters; defaultRun = d.run; look = d.look; toy.setHappyRange(look.happiness);
  signs(); benchSign();
  if (!location.hash) write({ chapter: 'cover', run: address().run || d.run, year: '', open: '' });
  route();
}
start();
