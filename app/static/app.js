/* The shell (app/LAYOUT.md 3, docs/APP.md 10 M2).
 * State lives in the address: #/<chapter>?run=<id>&year=<y>&open=<object>, so any view can be
 * bookmarked; the current run and year are also kept in localStorage.
 * A chapter module (static/chapters/*.js) gets its scene and draws the island:
 *   make(scene, shell) -> {frame(s), click(s), hover(s) -> object or null}
 * The shell owns the one stage, the tooltip, sheets, rooms, the caption and the menu. */
import * as toy from './lib/toy.js';
import * as cover from './chapters/cover.js';
import * as building from './chapters/building.js';
import * as rules from './chapters/rules.js';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const KEY = 'lifesim.current', SEEN = 'lifesim.seen';
const MODULES = { cover, rules };

let chapters = [], scene = null, view = null, catalog = null, objects = {};
const store = { get() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } },
  set(v) { localStorage.setItem(KEY, JSON.stringify(Object.assign(store.get(), v))); } };
const seen = new Set(JSON.parse(localStorage.getItem(SEEN) || '[]'));

/* ---------------- the address ---------------- */
function address() {
  const [path, q] = location.hash.replace(/^#\/?/, '').split('?');
  const p = new URLSearchParams(q || '');
  return { chapter: path || 'cover', run: p.get('run') || store.get().run || '', year: p.get('year') || '', open: p.get('open') || '' };
}
function write(a, push = false) {
  const p = new URLSearchParams();
  for (const k of ['run', 'year', 'open']) if (a[k]) p.set(k, a[k]);
  const h = `#/${a.chapter}${p.toString() ? '?' + p : ''}`;
  if (h === location.hash) return;
  if (push) location.hash = h; else history.replaceState(null, '', h);
}
const go = (chapter, extra = {}) => { const a = address(); write({ ...a, chapter, open: '', ...extra }, true); };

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
const mark = id => document.querySelectorAll('#signs .sign').forEach(b => b.classList.toggle('on', b.dataset.id === id));

/* ---------------- caption, legend, next row ---------------- */
function caption(ch, ctx) {
  const i = chapters.findIndex(c => c.id === ch.id);
  $('capnum').textContent = ch.bench ? ch.sign : i === 0 ? 'Cover' : `Chapter ${i} of 6`;
  $('captitle').textContent = ch.title;
  $('capctx').textContent = ctx && ctx.run ? `World ${ctx.world} · seed ${ctx.seed} · year ${ctx.year ?? '–'}` : 'No run chosen';
  $('capq2').textContent = ch.question; $('capdo').textContent = ch.todo;
  $('cap').classList.toggle('small', seen.has(ch.id));
  seen.add(ch.id); localStorage.setItem(SEEN, JSON.stringify([...seen]));
  $('bridge').textContent = ch.bridge;
  const story = chapters.filter(c => !c.bench), j = story.findIndex(c => c.id === ch.id);
  const nxt = ch.bench ? story[0] : j === story.length - 1 ? story[1] : story[j + 1];
  $('next').textContent = `${j === story.length - 1 ? '↺ ' : ''}${nxt.sign === 'Cover' ? '' : nxt.sign + ' · '}${nxt.title} →`;
  $('next').onclick = () => go(nxt.id);
}
$('capq').onclick = () => $('cap').classList.toggle('small');

/* ---------------- sheets ---------------- */
function closeSheet(keep = false) {
  $('sheet').classList.remove('open'); $('wrap').classList.remove('has-sheet');
  if (view) view.selected = null;
  if (!keep) write({ ...address(), open: '' });
}
function sheetFrame(cls) {
  const sh = $('sheet'); sh.className = 'sheetbox ' + (cls || ''); sh.replaceChildren();
  const x = el('button', 'mini x', 'Close'); x.onclick = () => closeSheet(); sh.append(x);
  void sh.offsetWidth;                                       // start the slide from where it is
  sh.classList.add('open'); $('wrap').classList.add('has-sheet');
  return sh;
}
function openObject(id) {
  const o = objects[id]; if (!o) return;
  const sh = sheetFrame(o.sheet.topic ? 'topic-' + o.sheet.topic : ''), d = o.sheet;
  sh.append(el('div', 'section-title', o.label), el('div', 'title', d.title));
  sh.lastChild.id = 'sheettitle';
  if (d.claim) sh.append(el('p', 'claim', d.claim));
  if (d.tex) { const eq = el('div', 'eq'); sh.append(eq); try { katex.render(d.tex, eq, { throwOnError: false, trust: true, strict: false }); } catch { eq.textContent = d.tex; } }
  if (d.rows) {
    const st = el('div', 'stats');
    for (const [k, v] of d.rows) { const s = el('div', 'stat'); s.append(el('small', null, k), el('b', null, v)); st.append(s); }
    sh.append(st);
  }
  const row = el('p'), room = o.opens && o.opens.depth === 'room';
  if (d.tables || room) { const w = el('button', 'pill', 'Walk in'); w.onclick = () => openRoom(o); row.append(w, ' '); }
  const target = o.opens && o.opens.go && chapters.find(c => c.id === o.opens.go);
  if (target) { const b = el('button', 'pill', `Go to ${target.title} →`); b.onclick = () => go(target.id); row.append(b); }
  if (room && row.childNodes.length) sh.append(row);                 // a room is the main way on: show it first
  if (d.list) for (const it of d.list) {
    const r = el('button', 'row'), sp = el('span', null, it.label); sp.append(el('br'), el('small', null, it.value)); r.append(sp);
    r.onclick = () => openObject(it.open); sh.append(r);
  }
  if (d.note) sh.append(el('p', 'note', d.note));
  if (!room && row.childNodes.length) sh.append(row);
  if (view) view.selected = id;
  write({ ...address(), open: id });
}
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
let roomToken = 0;
function openRoom(o) {
  const room = $('room'), mine = ++roomToken; room.replaceChildren(); room.className = 'inside room';
  if (o.opens && o.opens.depth === 'room' && view && view.room) {       // a chapter draws its own rooms
    const ctx = scene.context || {};
    const shell = { api, run: ctx.run, year: ctx.year, back: closeRoom,
      open: id => { if (objects[id]) { openRoom(objects[id]); room.scrollTop = 0; } } };
    view.room(room, o, shell).catch(e => { if (mine === roomToken) room.append(el('p', 'claim', e.message)); });
  } else {
    const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island');
    back.onclick = closeRoom;
    const t = el('div'); t.append(el('small', null, 'Inside'), el('div', 'title', o.sheet.title));
    head.append(back, t); room.append(head);
    if (o.sheet.claim) room.append(el('p', null, o.sheet.claim));
    for (const tb of o.sheet.tables || []) room.append(el('div', 'section-title', tb.title), table(tb));
  }
  const at = view && view.where ? view.where(o.id) : null;
  room.style.setProperty('--zx', at ? at.x * 100 + '%' : '50%'); room.style.setProperty('--zy', at ? at.y * 100 + '%' : '50%');
  closeSheet(true); room.classList.add('open'); $('wrap').classList.add('in');
  write({ ...address(), open: 'room:' + o.id });
}
function closeRoom() { $('room').classList.remove('open'); $('wrap').classList.remove('in'); write({ ...address(), open: '' }); }

/* ---------------- the stage: one loop, the chapter draws ---------------- */
const tipEl = $('tip');
const st = toy.stage($('stage'), {
  onFrame(s, dt) {
    if (!view) { toy.sea(s.ctx, s.W, s.H, s.t); return; }
    view.sheetOpen = $('sheet').classList.contains('open') && innerWidth > 999 ? 380 / $('stage').clientWidth : 0;
    view.frame(s, dt);
    const h = $('room').classList.contains('open') ? null : view.hover(s);
    $('stage').style.cursor = h ? 'pointer' : '';
    toy.tip(tipEl, s.mouse, h ? `<b>${h.label}</b><br>${h.tip}` : null);
  },
  onClick(s) {
    if (!view) return;
    const h = view.hover(s);
    if (h) { view.click && view.click(s, h); openObject(h.id); } else if ($('sheet').classList.contains('open')) closeSheet();
  } });
addEventListener('keydown', e => { if (e.key === 'Escape') { if ($('room').classList.contains('open')) closeRoom(); else closeSheet(); } });

/* ---------------- routing ---------------- */
let token = 0;
async function route() {
  const a = address(), ch = chapters.find(c => c.id === a.chapter) || chapters[0], mine = ++token;
  mark(ch.id);
  $('room').classList.remove('open'); $('wrap').classList.remove('in');
  let sc;
  try { sc = await api(`scene/${ch.id}?run=${encodeURIComponent(a.run)}&year=${encodeURIComponent(a.year)}`); }
  catch (e) {
    if (mine !== token) return;
    view = null; caption(ch, null); $('legend').textContent = '';
    const run = a.run || (catalog && defaultRun);
    message('Nothing to show yet', e.message, e.status === 409 && run ? { label: 'Compute it now', run: () => compute(run) } : null);
    return;
  }
  if (mine !== token) return;
  scene = sc; objects = Object.fromEntries(sc.objects.map(o => [o.id, o]));
  view = (ch.built && MODULES[ch.id] ? MODULES[ch.id] : building).make(sc, { t0: st.t });
  caption(ch, sc.context);
  $('legend').textContent = sc.legend ? 'How to read the island: ' + sc.legend : '';
  if (sc.context.run) store.set({ run: sc.context.run });
  worldChip(sc.context);
  closeSheet(true);
  if (a.open.startsWith('room:') && objects[a.open.slice(5)]) openRoom(objects[a.open.slice(5)]);
  else if (a.open === 'worlds') pickWorld();
  else if (objects[a.open]) openObject(a.open);
}
addEventListener('hashchange', route);

/* ---------------- the world chip and the run picker sheet ---------------- */
let defaultRun = null;
function worldChip(ctx) { $('world').textContent = ctx && ctx.run ? `${ctx.world} · seed ${ctx.seed} ▾` : 'choose a world ▾'; }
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
    else { const b = el('button', 'mini', 'Use this run'); b.onclick = () => use(id); row.append(b); }
    row.title = id; card.append(row);
  }
  return card;
}
function use(run) { store.set({ run }); write({ ...address(), run, year: '', open: '' }, true); refreshSigns(run); }
$('world').onclick = pickWorld;

/* computing a missing summary or digest: the job indicator carries a log meanwhile */
toy.carrier($('jobpeg'));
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

/* ---------------- search: chapters and runs (rules, people and places come later) ---------------- */
$('find').oninput = async e => {
  const q = e.target.value.trim().toLowerCase(), box = $('results');
  if (!catalog) catalog = await api('catalog');
  const hits = [];
  if (q) {
    for (const c of chapters) if ((c.title + ' ' + c.question).toLowerCase().includes(q)) hits.push([c.title, c.sign.toLowerCase(), () => go(c.id)]);
    for (const [id, r] of Object.entries(catalog.runs)) if ((id + ' ' + (r.world || '')).toLowerCase().includes(q)) hits.push([id, 'a run', () => use(id)]);
  }
  box.replaceChildren(...hits.slice(0, 8).map(([t, k, f]) => { const b = el('button', 'row'); b.append(el('span', null, t), el('small', null, k));
    b.onclick = () => { f(); e.target.value = ''; box.classList.add('hide'); }; return b; }));
  box.classList.toggle('hide', !hits.length);
};

/* ---------------- start ---------------- */
async function refreshSigns(run) {
  const d = await api(`chapters?run=${encodeURIComponent(run || '')}`);
  chapters = d.chapters; defaultRun = d.run;
  const on = document.querySelector('#signs .sign.on');
  for (const c of chapters) { const b = document.querySelector(`#signs .sign[data-id="${c.id}"] i`); if (b) b.textContent = c.status; }
  return on;
}
async function start() {
  toy.branch($('branch'));
  let d;
  try { d = await api(`chapters?run=${encodeURIComponent(address().run)}`); }
  catch (e) {   // a run kept in localStorage may have been deleted: start again from the default
    store.set({ run: '' }); d = await api('chapters');
  }
  chapters = d.chapters; defaultRun = d.run;
  signs();
  if (!location.hash) write({ chapter: 'cover', run: address().run || d.run, year: '', open: '' });
  route();
}
start();
