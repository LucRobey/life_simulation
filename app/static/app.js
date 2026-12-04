/* The shell (app/LAYOUT.md 3, docs/APP.md 10 M2).
 * State lives in the address: #/<chapter>?run=<id>&year=<y>&open=<object>&lens=<l>&gene=<g>, so any view can be
 * bookmarked; the current run and year are also kept in localStorage.
 * A chapter module (static/chapters/*.js) gets its scene and draws the island:
 *   make(scene, shell) -> {frame(s), click(s), hover(s) -> object or null}
 * (shell = what a chapter may ask of the shell: chapterShell() below, plus sheets and the lens of The years)
 * The shell owns the one stage, the tooltip, sheets, rooms, the caption and the menu. */
import * as toy from './lib/toy.js';
import * as cover from './chapters/cover.js';
import * as building from './chapters/building.js';
import * as rules from './chapters/rules.js';
import * as years from './chapters/years.js';
import * as workbench from './chapters/workbench.js';
import * as findings from './chapters/findings.js';
import * as people from './chapters/people.js';
import * as worlds from './chapters/worlds.js';
import * as shapes from './lib/shapes.js';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const KEY = 'lifesim.current', SEEN = 'lifesim.seen';
const MODULES = { cover, rules, years, workbench, findings, people, worlds };

let chapters = [], scene = null, view = null, catalog = null, objects = {};
const store = { get() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } },
  set(v) { localStorage.setItem(KEY, JSON.stringify(Object.assign(store.get(), v))); } };
const seen = new Set(JSON.parse(localStorage.getItem(SEEN) || '[]'));

/* ---------------- the address ---------------- */
function address() {
  const [path, q] = location.hash.replace(/^#\/?/, '').split('?');
  const p = new URLSearchParams(q || '');
  return { chapter: path || 'cover', run: p.get('run') || store.get().run || '', year: p.get('year') || String(store.get().year ?? ''), open: p.get('open') || '',
    lens: p.get('lens') || '', gene: p.get('gene') || '' };
}
function write(a, push = false) {
  const p = new URLSearchParams();
  for (const k of ['run', 'year', 'open', 'lens', 'gene']) if (a[k]) p.set(k, a[k]);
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
const mark = id => document.querySelectorAll('#signs .sign').forEach(b => b.classList.toggle('on', b.dataset.id === id));

/* ---------------- caption, legend, next row ---------------- */
function caption(ch, ctx) {
  const i = chapters.findIndex(c => c.id === ch.id);
  $('capnum').textContent = ch.bench ? ch.sign : i === 0 ? 'Cover' : `Chapter ${i} of 6`;
  $('captitle').textContent = ch.title;
  ctxLine(ctx);
  $('capq2').textContent = ch.question; $('capdo').textContent = ch.todo;
  $('cap').classList.toggle('small', seen.has(ch.id));
  seen.add(ch.id); localStorage.setItem(SEEN, JSON.stringify([...seen]));
  $('bridge').textContent = ch.bridge;
  const story = chapters.filter(c => !c.bench), j = story.findIndex(c => c.id === ch.id);
  const nxt = ch.bench ? story[0] : j === story.length - 1 ? story[1] : story[j + 1];
  $('next').textContent = `${j === story.length - 1 ? '↺ ' : ''}${nxt.sign === 'Cover' ? '' : nxt.sign + ' · '}${nxt.title} →`;
  $('next').onclick = () => go(nxt.id);
}
function ctxLine(ctx) { $('capctx').textContent = ctx && ctx.run ? `World ${ctx.world} · seed ${ctx.seed} · year ${ctx.year ?? '–'}` : 'No run chosen'; }
$('capq').onclick = () => $('cap').classList.toggle('small');

/* ---------------- sheets ---------------- */
function closeSheet(keep = false) {
  $('sheet').classList.remove('open'); $('wrap').classList.remove('has-sheet');
  if (view) view.selected = null;
  if (view && view.closed) view.closed();                    // e.g. The years stops following someone
  if (!keep) write({ ...address(), open: '' });
}
function sheetFrame(cls) {
  if (view && view.closed) view.closed();
  const sh = $('sheet'); sh.className = 'sheetbox ' + (cls || ''); sh.replaceChildren();
  const x = el('button', 'mini x', 'Close'); x.onclick = () => closeSheet(); sh.append(x);
  void sh.offsetWidth;                                       // start the slide from where it is
  sh.classList.add('open'); $('wrap').classList.add('has-sheet');
  return sh;
}
function openObject(id, o = objects[id]) {
  if (!o) return;
  const sh = sheetFrame(o.sheet.topic ? 'topic-' + o.sheet.topic : ''), d = o.sheet;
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
/* a series board in a sheet: a switch between the place's series, Everyone / Rich and poor, the
   note, and "Pin to my workbench". The peg stands at the shared year. */
const seriesCache = new Map();
function seriesData(sid, run) {
  const key = run + '|' + sid;
  if (!seriesCache.has(key)) seriesCache.set(key, api(`series/${encodeURIComponent(sid)}?run=${encodeURIComponent(run)}&split=1`)
    .catch(e => { seriesCache.delete(key); throw e; }));
  return seriesCache.get(key);
}
const onlyAll = d => d && { ...d, series: d.series.filter(x => x.role !== 'poor' && x.role !== 'rich') };
function seriesPart(sh, sids, titles) {
  const ctx = scene.context, box = el('div');
  let k = 0, split = false, data = null, mine = 0;
  if (sids.length > 1) {
    const sw = el('div', 'switch');
    sids.forEach((sid, i) => { const b = el('button', i ? null : 'on', titles[i]);
      b.onclick = () => { k = i; sw.querySelectorAll('button').forEach((x, j) => x.classList.toggle('on', j === i)); load(); }; sw.append(b); });
    box.append(sw);
  }
  const cv = el('canvas', 'board'), chips = el('div', 'chips hide'), all = el('button', 'chip on', 'Everyone'), rp = el('button', 'chip', 'Rich and poor');
  const note = el('p', 'note'), pinb = el('button', 'pill', 'Pin to my workbench'), pinrow = el('p');
  const pin = () => ({ series: sids[k], split: split && !!(data && data.split), run: ctx.run, title: data ? data.title : titles[k],
    topic: data ? data.topic : null, world: ctx.world, seed: ctx.seed });
  const pinState = () => { const on = pins.has(pin()); pinb.textContent = on ? 'Pinned ✓' : 'Pin to my workbench'; pinb.disabled = on || !data; };
  const pick = v => { split = v; all.classList.toggle('on', !v); rp.classList.toggle('on', v); pinState(); };
  all.onclick = () => pick(false); rp.onclick = () => pick(true);
  pinb.onclick = () => { pins.add(pin()); pinState(); };
  chips.append(all, rp); pinrow.append(pinb); box.append(cv, chips, note, pinrow); sh.append(box);
  shapes.seriesBoard(cv, () => split ? data : onlyAll(data), { year: () => curYear });
  const load = async () => {
    const my = ++mine; data = null; note.textContent = ''; pinState();
    try { const d = await seriesData(sids[k], ctx.run); if (my !== mine) return;
      data = d; note.textContent = d.note; chips.classList.toggle('hide', !d.split); pinState(); }
    catch (e) { if (my === mine) note.textContent = e.message; }
  };
  load();
}

/* ---------------- pins: boards kept for the workbench (localStorage) ---------------- */
const PINS = 'lifesim.pins';
const pinKey = p => `${p.run}|${p.series}|${p.split ? 1 : 0}`;
const pins = {
  all() { try { return JSON.parse(localStorage.getItem(PINS)) || []; } catch { return []; } },
  save(list) { localStorage.setItem(PINS, JSON.stringify(list)); benchSign(); },
  has(p) { return this.all().some(q => pinKey(q) === pinKey(p)); },
  add(p) { if (!this.has(p)) this.save([...this.all(), p]); },
  remove(p) { this.save(this.all().filter(q => pinKey(q) !== pinKey(p))); },
};
function benchSign() {
  const n = pins.all().length, b = document.querySelector('#signs .sign.bench i');
  if (b) b.textContent = n ? `${n} chart${n > 1 ? 's' : ''}` : 'no chart yet';
}

/* ---------------- my workbench: the pinned boards, side by side (a room that opens at once) ---------------- */
function openBench() {
  const room = $('room'), ctx = scene.context || {}; room.replaceChildren(); room.className = 'inside room';
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the story'), t = el('div');
  back.onclick = () => go('cover');
  t.append(el('small', null, 'Outside the story'), el('div', 'title', 'My workbench')); head.append(back, t); room.append(head);
  const bar = el('div', 'card benchyear'), say = el('b'), r = el('input'), rw = el('div');
  r.type = 'range'; r.min = 0; r.max = Math.max(0, (ctx.years || 1) - 1); r.setAttribute('aria-label', 'Year');
  const show = () => { say.textContent = `Year ${curYear}`; r.value = curYear; };
  r.oninput = () => { curYear = +r.value; ctx.year = curYear; ctxLine(ctx); store.set({ year: curYear }); write({ ...address(), year: String(curYear) }); show(); };
  rw.append(r); bar.append(say, rw); room.append(bar); toy.rider(r);
  if (curYear == null) curYear = +r.max;
  show();
  const grid = el('div', 'pins'); room.append(grid);
  const render = () => {
    const list = pins.all(); grid.replaceChildren();
    if (!list.length) { grid.append(el('p', 'note', 'Nothing here yet. Open a place in The years and press "Pin to my workbench": its board waits here.')); return; }
    for (const p of list) {
      const card = el('div', 'card'), cv = el('canvas', 'board'), acts = el('p');
      card.append(el('small', null, `The years · ${p.world} · seed ${p.seed}${p.split ? ' · rich and poor' : ''}`), el('div', 'title', p.title), cv);
      let data = null;
      seriesData(p.series, p.run).then(d => { data = d; }).catch(e => card.append(el('p', 'note', e.message)));
      shapes.seriesBoard(cv, () => p.split ? data : onlyAll(data), { year: () => curYear });
      const open = el('button', 'mini', 'Open in The years'), rm = el('button', 'mini', 'Remove');
      open.onclick = () => go('years', { run: p.run, open: 'series:' + p.series });
      rm.onclick = () => { pins.remove(p); render(); };
      acts.append(open, ' ', rm); card.append(acts); grid.append(card);
    }
  };
  render();
  room.append(el('p', 'note', 'A pinned board keeps its run; its peg stands at the year above, which is the year of every chapter.'));
  room.style.setProperty('--zx', '50%'); room.style.setProperty('--zy', '50%');
  closeSheet(true); room.classList.add('open'); $('wrap').classList.add('in');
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
const VERDICT_CLS = { supported: 'ok', refuted: 'no', undecided: 'wait', 'not testable yet': 'wait' };
/* what a chapter module may ask of the shell (its rooms and its sheet parts) */
function chapterShell() {
  const ctx = scene.context || {}, room = $('room');
  const own = p => ({ ...p, split: false, run: ctx.run, world: ctx.world, seed: ctx.seed });
  return { api, run: ctx.run, year: ctx.year, back: closeRoom, go: (chapter, extra) => go(chapter, extra),
    closeSheet: () => closeSheet(), openObj: o => openObject(o.id, o),
    roomEl: () => room, walkIn: (at, keep) => walkIn(at, keep), stage: () => st, wrap: $('wrap'),
    setYear: y => setYear(y), address: (open) => write({ ...address(), open: open || '' }),
    legend: text => { $('legend').textContent = text ? 'How to read the island: ' + text : ''; },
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
let roomToken = 0;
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
  room.style.setProperty('--zx', at ? at.x * 100 + '%' : '50%'); room.style.setProperty('--zy', at ? at.y * 100 + '%' : '50%');
  closeSheet(true); room.classList.add('open'); $('wrap').classList.add('in');
  write({ ...address(), open: 'room:' + o.id });
}
/* a room a chapter fills itself (The people: the family river, two fates): open it, zoomed from `at` */
function walkIn(at, keep) {
  const room = $('room'); ++roomToken; room.replaceChildren(); room.className = 'inside room';
  room.style.setProperty('--zx', at ? at.x * 100 + '%' : '50%'); room.style.setProperty('--zy', at ? at.y * 100 + '%' : '50%');
  closeSheet(true); room.classList.add('open'); $('wrap').classList.add('in'); room.scrollTop = 0;
  if (keep) write({ ...address(), open: keep });
  return room;
}
function closeRoom() { $('room').classList.remove('open'); $('wrap').classList.remove('in'); write({ ...address(), open: '' }); }

/* ---------------- the time bar (The years): one shared year, Play only when pressed ---------------- */
const trange = $('trange');
let curYear = null, playing = false, playAcc = 0;
toy.rider(trange);
function stopPlay() { playing = false; $('tplay').textContent = '▶ Play'; }
function showBar() {
  const on = !!(view && view.timeline);
  $('timebar').classList.toggle('hide', !on); stopPlay();
  $('timebar').classList.toggle('slim', !!(view && view.slim));               // The people: a slim strip with its chips
  if (!on) return;
  const ys = view.timeline.map(r => r.year);
  trange.min = ys[0]; trange.max = ys[ys.length - 1];
  setYear(scene.context.year ?? ys[ys.length - 1]);
}
function setYear(y) {
  if (!view || !view.setYear) return;
  view.setYear(Math.max(+trange.min, Math.min(+trange.max, Math.round(y))));
  const r = view.row(); curYear = r.year; trange.value = r.year;
  $('tyear').textContent = `Year ${r.year}`; $('tsay').textContent = r.say;
  scene.context.year = r.year; ctxLine(scene.context);
  store.set({ year: r.year }); write({ ...address(), year: String(r.year) });
}
$('tplay').onclick = () => {
  if (playing) return stopPlay();
  if (curYear >= +trange.max) setYear(+trange.min);
  playing = true; playAcc = 0; $('tplay').textContent = '❚❚ Pause';
};
trange.oninput = () => { stopPlay(); setYear(+trange.value); };

/* ---------------- the stage: one loop, the chapter draws ---------------- */
const tipEl = $('tip');
const st = toy.stage($('stage'), {
  onFrame(s, dt) {
    if (!view) { toy.sea(s.ctx, s.W, s.H, s.t); return; }
    if (playing && view.timeline) {                                  // about ten years a second
      playAcc += dt * 10;
      if (playAcc >= 1) { const n = Math.floor(playAcc); playAcc -= n; setYear(curYear + n); if (curYear >= +trange.max) stopPlay(); }
    }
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
addEventListener('keydown', e => { if (e.key === 'Escape') { if ($('room').classList.contains('open')) { if (!(view && view.bench)) closeRoom(); } else closeSheet(); } });

/* ---------------- routing ---------------- */
let token = 0;
async function route() {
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
    view = null; showBar(); caption(ch, null); $('legend').textContent = '';
    const run = a.run || (catalog && defaultRun);
    message('Nothing to show yet', e.message, e.status === 409 && run ? { label: 'Compute it now', run: () => compute(run) } : null);
    return;
  }
  if (mine !== token) return;
  scene = sc; objects = Object.fromEntries(sc.objects.map(o => [o.id, o]));
  view = null;
  view = (ch.built && MODULES[ch.id] ? MODULES[ch.id] : building).make(sc, { t0: st.t, ...chapterShell() });
  caption(ch, sc.context);
  curYear = sc.context.year; showBar();
  const legend = view.legend ? view.legend() : sc.legend;
  if (view.question && view.question()) $('capq2').textContent = view.question();
  $('legend').textContent = legend ? 'How to read the island: ' + legend : '';
  if (sc.context.run) store.set({ run: sc.context.run });
  worldChip(sc.context);
  closeSheet(true);
  if (view.bench) openBench();
  else if (a.open.startsWith('room:') && objects[a.open.slice(5)]) openRoom(objects[a.open.slice(5)]);
  else if (a.open === 'worlds') pickWorld();
  else if (a.open.startsWith('series:') && view.timeline) openSeries(a.open.slice(7));
  else if (view.openAddress && view.openAddress(a.open)) { /* the chapter opened it (The people: person:, river:, fates:) */ }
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
  let d;
  try { d = await api(`chapters?run=${encodeURIComponent(address().run)}`); }
  catch (e) {   // a run kept in localStorage may have been deleted: start again from the default
    store.set({ run: '' }); d = await api('chapters');
  }
  chapters = d.chapters; defaultRun = d.run;
  signs(); benchSign();
  if (!location.hash) write({ chapter: 'cover', run: address().run || d.run, year: '', open: '' });
  route();
}
start();
