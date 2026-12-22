/* A new world (LAYOUT.md §4.2, APP.md §9.1, M9): the sea of worlds.
 * One islet per world (the scene's `worlds`): the islets of an experiment stand in a row, in the
 * order the server gives (by the knob's value); positions come from that order (lib/sea.js),
 * so the same worlds always look the same. One house per run, drawn by its job's state
 * (toy.runHouse); a builder carries logs to each house being built; builders with nothing to do
 * fish from the shores (the scene's idle_builders). The current world has the coral flag. On the
 * shore: the notice board (every world, run and job, scratch and older ones too) and the trash crate.
 * The empty plot opens the launch form, which also leads to the experiment room (experiment.js, M20); the telescope (when there is an experiment) the atlas (atlas.js).
 * Sheets: a world (headline numbers, its seeds, Enter this world, Move to trash), a run (who it is,
 * last lines when it failed, the chapters that open it, Cancel), the launch form (GET /api/params,
 * POST /api/jobs), the trash (GET /api/trash, restore, empty) and the delete dialog
 * (POST /api/runs/<id>/delete). The queue's routes live in app/jobs.py; when they are missing the
 * sheets say so. While jobs are active the scene is asked again every 2 s.
 * God's hand: a pointed islet rises (A) and its builders hop (B); the sea tilts a little with the
 * hand (G); a click pins an object and opens its sheet (E). */
import * as toy from '../lib/toy.js';
import * as sea from '../lib/sea.js';
import { hash } from './cover.js';
import { atlasRoom } from './atlas.js';
import { experimentRoom } from './experiment.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const q = v => encodeURIComponent(v ?? '');
const SHORE = { x: 42, y: 160, r: 25 }, PLOT = { x: 284, y: 164, r: 19 };
const ACTIVE = ['queued', 'running', 'digesting'];
const POLL_MS = 2000;
let live = null;                                              // the view on screen (polling stops when it changes)

/* ------------------------------------------------------------------ placing the islets */
function layout(sc) {
  const at = sea.islets(sc.worlds, sc.experiments || []);
  return sc.worlds.map(w => ({ w, ...at[w.id], lift: 0, ph: hash(w.id) * 6.28 }));
}
/* the shore's board and the plot's plus: no sign may cover them */
const KEEP = [{ x: SHORE.x - 24, y: SHORE.y - 15, w: 24, h: 24 }, { x: PLOT.x - 8, y: PLOT.y - 17, w: 16, h: 24 }];
/* the houses on an islet: a row for three seeds, a small grid for more */
function homes(n, r) {
  const cols = n <= 3 ? Math.max(1, n) : Math.min(n, Math.ceil(Math.sqrt(n * 2.2))), rows = Math.ceil(n / cols);
  const dx = Math.min(14 * r / 34, 1.5 * r / cols), dy = Math.min(9 * r / 34, 0.7 * r / Math.max(1, rows));
  const k = Math.max(0.7, Math.min(1.9 * r / 34, dx / 7.4));
  return Array.from({ length: n }, (_, i) => { const c = i % cols, w = Math.floor(i / cols);
    return { dx: (c - (cols - 1) / 2) * dx, dy: (w - (rows - 1) / 2) * dy + (n <= 3 && c === 1 ? 6 : 0) + (n > 3 && c % 2 ? 2 : 0), k }; });
}

export function make(scene, shell) {
  let sc = scene, isl = layout(sc), byId = {}, hover = null, hits = [], wanted = null;      // wanted: the world the atlas asks the launch form for
  const index = () => { byId = Object.fromEntries(sc.objects.map(o => [o.id, o])); };
  index();
  const view = { selected: null, box: { x: 0, y: 0, w: 320, h: 200 }, tiltX: 0, tiltY: 0, hits: [] };
  live = view;
  view.mine = () => isl.find(i => i.w.current) || isl[0] || { x: 160, y: 100, r: 34 };      // your island, for the camera that comes down from the village

  /* ---------------------------------------------------------------- drawing */
  view.frame = (s, dt) => {
    const c = s.ctx, t = toy.tokens(), m = s.mouse;
    view.tiltX = toy.lerp(view.tiltX, m && !s.reduced ? (m.x - 160) / 160 * 3 : 0, 0.06);     // G: the sea tilts with the hand
    view.tiltY = toy.lerp(view.tiltY, m && !s.reduced ? (m.y - 100) / 100 * 2 : 0, 0.06);
    toy.sea(c, s.W, s.H, s.t, s.view);
    c.save(); c.translate(view.tiltX, view.tiltY);
    const mm = m ? { x: m.x - view.tiltX, y: m.y - view.tiltY } : null;
    const H = [], items = [], ring = (id, x, y, rx) => {
      if (view.selected === id) toy.ring(c, x, y, rx, { selected: true }); else if (hover && hover.id === id) toy.ring(c, x, y, rx); };
    let fishers = sc.idle_builders, fam = 0;
    const fishAt = (x, y, ph) => { if (fishers <= 0) return; fishers--; const f = fam++;
      items.push({ y, d() { toy.fisher(c, x, y, s.t + ph, { fam: f + 2, k: 1.15 }); } }); };

    /* the islets, back to front */
    for (const it of [...isl].sort((a, b) => a.y - b.y)) {
      const w = it.w, id = 'world:' + w.id, on = hover && hover.world === w.id;
      it.lift = toy.lerp(it.lift, on && !s.reduced ? 3 : 0, 0.2);
      const y = it.y + toy.bob(s.t, it.ph, 0.6);
      const top = toy.island(c, it.x, y, it.r, { seed: it.ph, lift: it.lift, side: Math.max(3, it.r * 0.15), ring: w.current ? 'select' : on || view.selected === id ? 'hover' : null });
      H.push({ id, world: w.id, x: it.x, y: top.cy, r: it.r * 0.95, ry: it.r * 0.6, kind: 'islet' });
      const spots = homes(w.runs.length, it.r);
      /* several houses going up on one islet: one label with their mean progress, above the islet */
      const going = w.runs.filter(q => q.state === 'running'), building = going.length;
      if (building > 1) { const pc = Math.round(100 * going.reduce((a, q) => a + (q.progress || 0), 0) / building);
        items.push({ y: top.cy + it.r, d() { toy.label(c, `${building} building · ${pc} %`, it.x, top.cy - it.r * 0.55 - 3, { size: 3.6, weight: 600, color: t.ink, align: 'center' }); } }); }
      w.runs.forEach((run, i) => {
        const p = spots[i], hx = it.x + p.dx, hy = top.cy + 3 * it.r / 34 + p.dy;
        H.push({ id: run.object, world: w.id, x: hx, y: hy - 4 * p.k, r: 4.2 * p.k, kind: 'house' });
        items.push({ y: hy, d() {
          ring(run.object, hx, hy - 0.5, 4.4 * p.k);
          c.save(); c.translate(hx, hy); c.scale(p.k, p.k);
          toy.runHouse(c, 0, 0, run.state, { p: run.progress ?? 0.6, roof: run.state === 'digesting' ? (s.reduced ? 0.6 : 0.25 + 0.7 * ((s.t * 0.15 + i * 0.3) % 1)) : 0 });
          c.restore();
          if (run.state === 'running' && building === 1) toy.label(c, `${Math.round((run.progress || 0) * 100)} %`, hx, hy - 9.5 * p.k, { size: 3.6, weight: 600, color: t.ink, align: 'center' });
        } });
        if (run.state === 'running') {                       // a builder carries logs from the shore to the house
          const u = s.reduced ? 0.5 : (s.t * 0.22 + i * 0.37 + it.ph) % 1, back = u > 0.5, v = back ? 2 - 2 * u : 2 * u;
          const bx = toy.lerp(it.x - it.r * 0.72, hx - 4 * p.k, v), by = toy.lerp(top.cy + it.r * 0.28, hy + 1.5, v);
          const l = s.reduced ? 0 : toy.hop(s.t * 0.5, i, 0.8) + (on ? toy.hop(s.t, i, 1.5) : 0);
          items.push({ y: by, d() { if (back) toy.peg(c, bx, by, { fam: i + 1, k: 1.15, lift: l }); else toy.pegWithLog(c, bx, by, { fam: i + 1, k: 1.15, lift: l }); } });
        }
      });
      if (w.current) items.push({ y: top.cy + 1, d() { toy.flag(c, it.x - it.r * 0.72, top.cy + 2, t.coral, { k: 1.3 * it.r / 34, t: s.t, phase: it.ph }); } });
      fishAt(it.x + it.r * 0.66, top.cy + it.r * 0.2, it.ph);
    }

    /* their signs: the knob, the seeds and a headline number; a sign that would cover something is cut or waits for the hand */
    const first = w => (hover && hover.world === w.id ? 0 : view.selected === 'world:' + w.id ? 1 : w.current ? 2 : 3);
    const named = [...isl].sort((a, b) => first(a.w) - first(b.w)).map(it => ({ id: it.w.id, lines: it.w.sign || [it.w.short], always: first(it.w) < 2 }));
    const width = (text, size, weight) => { c.font = `${weight} ${size}px ${t.font}`; return c.measureText(text).width; };
    const signs = sea.signs(Object.fromEntries(isl.map(it => [it.w.id, it])), named, width, KEEP);
    for (const it of isl) {
      const g = signs[it.w.id], w = it.w; if (!g) continue;
      const sy = g.y + toy.bob(s.t, it.ph, 0.6), id = 'world:' + w.id;
      items.push({ y: 999, d() {
        toy.card(c, g.x, sy, g.w, g.h, { r: 2, lipH: 0.8, fill: w.current ? t.card : t.woodLight, lip: w.current ? t.lip : t.wood });
        toy.label(c, g.lines[0], it.x, sy + 5, { size: 4, weight: 600, color: t.ink, align: 'center' });
        g.lines.slice(1).forEach((ln, j) => toy.label(c, ln, it.x, sy + 9.2 + j * 4, { size: 3.2, color: t.inkSoft, align: 'center' }));
      } });
      H.push({ id, world: w.id, x: it.x, y: sy + g.h / 2, r: g.w / 2, ry: g.h / 2, kind: 'sign' });
    }

    /* the shore: the notice board, the trash crate, idle builders fishing */
    const sb = toy.bob(s.t, 2.2, 0.5), shore = toy.island(c, SHORE.x, SHORE.y + sb, SHORE.r, { side: 4 });
    H.push({ id: 'board', x: shore.cx - 8, y: shore.cy - 8, r: 7, kind: 'board' });
    items.push({ y: shore.cy - 1, d() { ring('board', shore.cx - 8, shore.cy, 7); toy.noticeBoard(c, shore.cx - 8, shore.cy, 1.1, Math.min(6, sc.worlds.length + 1)); } });
    H.push({ id: 'trash', x: shore.cx + 9, y: shore.cy - 2, r: 6, kind: 'crate' });
    items.push({ y: shore.cy + 1, d() { ring('trash', shore.cx + 9, shore.cy + 2, 6); toy.crate(c, shore.cx + 9, shore.cy + 3, { k: 1.3, n: sc.trash.n }); } });
    if (byId.atlas) {
      const son = hover && hover.id === 'atlas';
      H.push({ id: 'atlas', x: shore.cx - 17, y: shore.cy - 5, r: 6, kind: 'telescope' });
      items.push({ y: shore.cy + 4, d() { ring('atlas', shore.cx - 17, shore.cy + 4, 5); toy.telescope(c, shore.cx - 17, shore.cy + 4, { k: 1.1, t: s.reduced ? 0 : s.t, lift: son && !s.reduced ? 1.5 : 0 }); } });
    }
    fishAt(shore.cx + SHORE.r * 0.55, shore.cy + 6, 1.1); fishAt(shore.cx - SHORE.r * 0.2, shore.cy + 9, 2.3);

    /* the empty plot */
    const pon = hover && hover.id === 'plot', pb = toy.bob(s.t, 4.1, 0.6);
    const plot = toy.island(c, PLOT.x, PLOT.y + pb, PLOT.r, { side: 3, ring: 'hover', lift: pon && !s.reduced ? 2 : 0 });
    H.push({ id: 'plot', x: plot.cx, y: plot.cy - 4, r: 11, kind: 'plot' });
    items.push({ y: plot.cy, d() { if (view.selected === 'plot') toy.ring(c, plot.cx, plot.cy + 1, 13, { selected: true });
      toy.emptyPlot(c, plot.cx, plot.cy + 1, 1, { lift: pon && !s.reduced ? 1.5 : 0 }); } });

    items.sort((a, b) => a.y - b.y).forEach(i => i.d());
    if (fishers > 0) toy.label(c, `+ ${fishers} more builders idle`, shore.cx + SHORE.r + 4, shore.cy + 4, { size: 3.4, color: t.seaDeep });
    c.restore();
    hits = H; view.hits = H; view.mm = mm;
  };

  view.hover = s => {
    hover = null;
    const m = s.mouse; if (!m) return null;
    const mm = { x: m.x - view.tiltX, y: m.y - view.tiltY };
    let best = Infinity;
    for (const h of hits) {                                 // houses, signs and shore objects before islets
      const ry = h.ry || h.r, d = Math.hypot((mm.x - h.x) / h.r, (mm.y - h.y) / ry);
      const score = d + (h.kind === 'islet' ? 1 : 0);
      if (d < 1 && score < best) { best = score; hover = h; }
    }
    return hover ? byId[hover.id] || null : null;
  };
  view.where = id => { const h = hits.find(x => x.id === id); return h ? { x: h.x / 320, y: h.y / 200 } : null; };
  view.sheetPart = (sh, o) => part(sh, o);
  view.room = (roomEl, o, sh) => atlasRoom(roomEl, sh, w => { wanted = w; sh.back(); sh.openObj(byId.plot); });   // the telescope is the only room here

  /* open=grow:<years>:<seeds>: the launch form with the current world's rules and these seeds
     open=plant:<key>=<value>: the launch form with one parameter changed (the experiment room's "The form with every parameter", M20) */
  view.openAddress = open => {
    const x = /^experiment:([a-z]+|X-\d+)$/.exec(open || '');          // the experiment room (M20): a subject, or an experiment already asked
    if (x) {
      const room = shell.walkIn(null, open);
      experimentRoom(room, { ...shell, refresh }, x[1]).catch(e => { const back = el('button', 'pill', '← Back to the sea'); back.onclick = shell.back; room.replaceChildren(back, el('p', 'claim', e.message)); });
      return true;
    }
    const g = /^grow:(\d+):([\d,]+)$/.exec(open || ''), now = g && sc.worlds.find(w => w.current);      // more seeds of the current world (the pattern search, M21)
    if (now) { wanted = { years: +g[1], n0: now.n0, seeds: g[2].split(','), set: now.values }; shell.openObj(byId.plot); return true; }
    const m = /^plant:([\w.]+)=(-?[\d.eE+-]+)$/.exec(open || '');
    if (!m || !isFinite(+m[2])) return false;
    wanted = { set: { [m[1]]: +m[2] }, show: true }; shell.openObj(byId.plot); return true;
  };

  /* ---------------------------------------------------------------- the scene again, while jobs are active */
  const active = () => sc.worlds.some(w => w.runs.some(r => ACTIVE.includes(r.state))) || sc.waiting > 0;
  let timer = null;
  const update = next => {
    const before = Object.fromEntries(sc.objects.map(o => [o.id, `${o.state}|${o.kind === 'islet' ? o.tip : ''}`]));
    sc = next; index(); isl = layout(sc).map(n => ({ ...n, lift: (isl.find(o => o.w.id === n.w.id) || n).lift }));
    shell.setScene && shell.setScene(sc);
    shell.jobs && shell.jobs(sc.busy || sc.waiting ? `${sc.busy} being built${sc.waiting ? `, ${sc.waiting} waiting` : ''}` : null);
    const open = view.selected && byId[view.selected];                // a world's or a run's sheet is drawn again when its state changes
    if (open && (open.kind === 'islet' || open.kind === 'house') && before[open.id] !== `${open.state}|${open.kind === 'islet' ? open.tip : ''}`) shell.openObj(open);
    schedule();
  };
  const refresh = async () => { try { update(await shell.api(`scene/worlds?run=${q(shell.run)}`)); } catch (e) { schedule(); } };
  const schedule = () => { clearTimeout(timer); timer = null; if (live === view && active()) timer = setTimeout(() => live === view && refresh(), POLL_MS); };
  view.refresh = refresh;
  shell.jobs && shell.jobs(sc.busy || sc.waiting ? `${sc.busy} being built${sc.waiting ? `, ${sc.waiting} waiting` : ''}` : null);
  schedule();

  /* ---------------------------------------------------------------- sheets */
  function part(sh, o) {
    if (o.kind === 'islet') return worldSheet(sh, o);
    if (o.kind === 'house') return runSheet(sh, o);
    if (o.id === 'plot') return launchForm(sh);
    if (o.id === 'trash') return trashSheet(sh);
    if (o.id === 'board') return boardSheet(sh, o);
  }
  const facts = (sh, rows) => { for (const [k, v] of rows || []) { const x = el('div', 'row'); x.append(el('span', null, k), el('b', null, v)); sh.append(x); } };
  const worldOf = id => sc.worlds.find(w => w.id === id) || (byId['world:' + id] && byId['world:' + id]);
  const STATE = { queued: 'waits', running: 'being built', digesting: 'roof going on', done: 'finished', failed: 'failed', interrupted: 'interrupted' };

  function worldSheet(sh, o) {
    facts(sh, o.sheet.facts);
    const runs = sc.objects.filter(x => x.kind === 'house' && x.world === o.world);
    sh.append(el('div', 'section-title', `Its seeds (${runs.length})`));
    for (const r of runs) {
      const row = el('button', 'row'), sp = el('span', null, r.sheet.title); sp.append(el('br'), el('small', null, r.tip)); row.append(sp);
      if (r.state !== 'done') row.append(el('small', 'chip', STATE[r.state] || r.state));
      row.onclick = () => shell.openObj(r); sh.append(row);
    }
    const w = sc.worlds.find(x => x.id === o.world), all = runs.filter(r => r.run), p = el('p');
    const typical = w ? w.typical : null;
    const done = runs.filter(r => r.run && r.state === 'done'), any = typical || (done[0] && done[0].run);
    if (any && shell.seedsTable && !(o.sheet.claim || '').startsWith('Sealed')) {                       // B8: every headline number, seed by seed
      const row = el('button', 'row'), sp = el('span', null, 'All its numbers'), box = el('div');
      sp.append(el('br'), el('small', null, `every headline number of its ${done.length} seed${done.length > 1 ? 's' : ''}, their mean and spread`)); row.append(sp);
      row.onclick = () => { if (box.childNodes.length) { box.replaceChildren(); return; } shell.seedsTable(box, any); };
      sh.append(row, box);
    }
    if (typical && !(w && w.current)) {
      const enter = el('button', 'pill on', 'Enter this world');
      enter.onclick = () => shell.useRun(typical); p.append(enter, ' ');
    } else if (w && w.current) p.append(el('span', 'chip on', 'the world you are in'), ' ');
    if (all.length) { const del = el('button', 'mini danger', 'Move to trash'); del.onclick = () => deleteDialog(all.map(r => r.run), o.label); p.append(del); }
    sh.append(p);
  }

  function runSheet(sh, o) {
    facts(sh, o.sheet.facts);
    if (o.state === 'running' || o.state === 'digesting' || o.state === 'queued') {
      const pr = el('div', 'readout', o.state === 'running' ? `${Math.round((o.progress || 0) * 100)} % of its years are done.` : o.sheet.claim);
      sh.append(pr);
    }
    if (o.lines && o.lines.length) { sh.append(el('div', 'section-title', 'Its last lines')); sh.append(el('pre', 'lines', o.lines.join('\n'))); }
    const p = el('p');
    const NAMES = { cover: 'The story so far', years: 'The years', people: 'The people', findings: 'The findings' };
    for (const ch of o.chapters || []) { const b = el('button', 'pill', `Open in ${NAMES[ch] || ch} →`); b.onclick = () => shell.go(ch, { run: o.run }); p.append(b, ' '); }
    if (p.childNodes.length) { sh.append(el('div', 'section-title', 'Open it')); sh.append(p); }
    const acts = el('p');
    if (o.cancellable) { const b = el('button', 'mini danger', 'Cancel this run'); b.onclick = () => post(`jobs/${q(o.job)}/cancel`, null, acts); acts.append(b, ' '); }
    if (o.state === 'interrupted') { const b = el('button', 'mini', 'Resume the queue'); b.onclick = () => post('jobs/resume', null, acts); acts.append(b, ' '); }
    if (o.run && !ACTIVE.includes(o.state)) { const b = el('button', 'mini danger', 'Move to trash'); b.onclick = () => deleteDialog([o.run], o.label); acts.append(b); }
    const w = worldOf(o.world);
    if (w && byId['world:' + o.world]) { const b = el('button', 'mini', `← ${w.short || w.label}`); b.onclick = () => shell.openObj(byId['world:' + o.world]); acts.append(' ', b); }
    sh.append(acts);
  }

  /** The way into the experiment room (M20), about the subject being followed, or food. */
  function askButton(text) {
    const p = el('p'), b = el('button', 'pill', text), subject = shell.subject && shell.subject();
    b.onclick = () => shell.go('worlds', { open: `experiment:${subject ? subject.id : 'food'}` });
    p.append(b); return p;
  }
  function boardSheet(sh, o) {
    sh.append(askButton('Ask one question'));
    for (const g of o.sheet.worlds_board || []) {
      sh.append(el('div', 'section-title', g.title));
      for (const it of g.items) {
        const r = el('button', 'row'), sp = el('span', null, it.label); sp.append(el('br'), el('small', null, it.value)); r.append(sp);
        r.onclick = () => byId[it.open] && shell.openObj(byId[it.open]); sh.append(r);
      }
    }
    const b = sc.bulk || {}, p = el('p');
    if (b.scratch && b.scratch.runs.length) { const x = el('button', 'mini danger', `All scratch runs to the trash (${b.scratch.runs.length})`);
      x.onclick = () => deleteDialog(b.scratch.runs, 'all scratch runs'); p.append(x, ' '); }
    if (b.older && b.older.runs.length) { const x = el('button', 'mini danger', `All runs of older model versions (${b.older.runs.length})`);
      x.onclick = () => deleteDialog(b.older.runs, 'all runs of older model versions'); p.append(x, ' '); }
    if (sc.interrupted || (sc.waiting && !sc.busy)) { const x = el('button', 'mini', 'Resume the queue'); x.onclick = () => post('jobs/resume', null, p); p.append(x); }
    if (p.childNodes.length) { sh.append(el('div', 'section-title', 'Tidy up')); sh.append(p); }
  }

  /* ---------------------------------------------------------------- talking to the queue (app/jobs.py) */
  const MISSING = 'The queue (launch, delete, trash) arrives with the other half of milestone M9: this server has no such route yet.';
  async function call(path, body) {
    const r = await fetch('api/' + path, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
    let d = null; try { d = await r.json(); } catch { /* not JSON */ }
    if (r.status === 404 && (!d || /Unknown address|Not found/.test(d.error || ''))) throw new Error(MISSING);
    if (!r.ok) throw new Error((d && d.error) || r.statusText);
    return d;
  }
  async function post(path, body, where) {
    try { await call(path, body); await refresh(); return true; }
    catch (e) { if (where) where.append(el('p', 'warn', e.message)); return false; }
  }

  /* the delete dialog: only the logs (preselected) or everything, for one run or many */
  function deleteDialog(ids, what) {
    const sh = shell.sheet(''), runs = ids.map(id => sc.objects.find(o => o.run === id)).filter(Boolean);
    const bytes = runs.reduce((n, o) => n + (o.bytes || 0), 0);
    sh.append(el('div', 'section-title', 'Move to trash'), el('div', 'title', what));
    sh.lastChild.id = 'sheettitle';
    sh.append(el('p', 'claim', `${ids.length} run${ids.length > 1 ? 's' : ''}, ${mbs(bytes)}, go to the trash. Nothing is erased until you empty it.`));
    const name = 'delmode' + Math.random().toString(36).slice(2, 7);
    const pick = (mode, title, say, on) => { const l = el('label', 'choice'), i = el('input'); i.type = 'radio'; i.name = name; i.value = mode; i.checked = on;
      const sp = el('span', null, title); sp.append(el('small', null, say)); l.append(i, sp); sh.append(l); return i; };
    pick('logs', 'Only the logs', 'keeps the config, the meta and the summary: the run still counts in the Atlas and the bets, but no chapter can open it', true);
    pick('all', 'Everything', 'the whole folder goes to the trash', false);
    const p = el('p'), go = el('button', 'pill on', 'Move to trash'), no = el('button', 'mini', 'Keep them'), say = el('p', 'note');
    no.onclick = () => shell.closeSheet();
    go.onclick = async () => {
      go.disabled = true; const mode = sh.querySelector(`input[name=${name}]:checked`).value; let done = 0;
      for (const id of ids) {
        say.textContent = `${done} of ${ids.length}…`;
        try { await call(`runs/${q(id)}/delete`, { mode }); done++; }
        catch (e) { sh.append(el('p', 'warn', `${id}: ${e.message}`)); if (e.message === MISSING) break; }
      }
      say.textContent = `${done} of ${ids.length} moved to the trash.`;
      if (done) { await refresh(); if (shell.reload) shell.reload(); }
    };
    p.append(go, ' ', no); sh.append(p, say);
  }

  /* the trash: every trashed run, restore one, or empty it all (confirmation with count and size) */
  async function trashSheet(sh) {
    const box = el('div'); sh.append(box);
    let d;
    try { d = await call('trash'); } catch (e) { box.append(el('p', 'warn', e.message)); return; }
    const items = Array.isArray(d) ? d : d.items || d.runs || d.trash || [];
    if (!items.length) { box.append(el('p', null, 'Nothing in the trash.')); return; }
    let total = 0;
    for (const it of items) {
      const nm = it.name || it.folder || it.id, size = it.bytes ?? it.size ?? 0; total += +size || 0;
      const row = el('div', 'row'), sp = el('span', null, it.run_id || it.run || String(nm).split('__')[0]);
      sp.append(el('br'), el('small', null, [it.mode === 'logs' ? 'its logs' : it.mode === 'all' ? 'the whole run' : null, mbs(size), it.when || it.deleted || String(nm).split('__')[1]].filter(Boolean).join(' · ')));
      const b = el('button', 'mini', 'Restore'); b.onclick = async () => { b.disabled = true; if (await post(`trash/${q(nm)}/restore`, null, box)) { if (shell.reload) shell.reload(); } };
      row.append(sp, b); box.append(row);
    }
    const n = d.n ?? items.length, bytes = d.bytes ?? total;
    const p = el('p'), empty = el('button', 'mini danger', 'Empty the trash');
    empty.onclick = () => {
      const cf = el('div', 'confirm'), yes = el('button', 'mini danger', 'Erase them for good'), keep = el('button', 'mini', 'Keep them');
      cf.append(el('p', null, `Empty the trash for good: ${n} run${n > 1 ? 's' : ''}, ${mbs(bytes)}. This cannot be undone.`), yes, ' ', keep);
      keep.onclick = () => cf.remove();
      yes.onclick = async () => { yes.disabled = true; if (await post('trash/empty', null, cf)) shell.openObj(byId.trash); };
      p.replaceWith(cf);
    };
    p.append(empty); box.append(p);
  }

  /* ---------------------------------------------------------------- the launch form (GET /api/params, POST /api/jobs) */
  async function launchForm(sh) {
    const box = el('div'); sh.append(box);
    let raw;
    try { raw = await call('params'); } catch (e) { box.append(el('p', 'warn', e.message)); return; }
    const P = params(raw), plot = sc.plot || {}, W = wanted || {}; wanted = null;
    const filled = [];                                                // the fields the atlas filled in: marked changed once the form is whole
    const fields = P.fields, byKey = Object.fromEntries(fields.map(f => [f.key, f]));
    const defYears = byKey['sim.years'] ? byKey['sim.years'].def : null, defN0 = byKey['sim.n0'] ? byKey['sim.n0'].def : null;
    const st = { years: W.years ?? P.years ?? plot.years ?? 300, n0: W.n0 ?? P.n0 ?? defN0 ?? 1000, seeds: (W.seeds || P.seeds || plot.seeds || [42, 7, 11]).join(', '),
      label: '', set: {}, sweeps: [] };
    box.append(askButton('Ask one question instead'), el('p', 'note', 'An experiment changes one rule, runs pairs of twin worlds and answers in one sentence.'));
    const form = el('div', 'form');
    const field = (label, help, input, wide) => { const f = el('label', 'field' + (wide ? ' wide' : '')); f.append(el('span', null, label), input); if (help) f.append(el('small', null, help)); return f; };
    const num = (v, step) => { const i = el('input'); i.type = 'number'; i.value = v; i.step = step || 'any'; return i; };
    const yI = num(st.years, 1), nI = num(st.n0, 1), sI = el('input'), lI = el('input');
    sI.type = 'text'; sI.value = st.seeds; lI.type = 'text'; lI.placeholder = 'made from the changes';
    form.append(field('Years', 'how long each run lives', yI), field('Founders N₀', 'people on day 0', nI),
      field('Seeds', 'a list (42, 7, 11) or "5 from 1"', sI), field('Label', 'optional: names the runs\' folders', lI));
    box.append(form);
    /* the sweeps: one or two knobs, a list of values each */
    const sweepBox = el('div'), addSweep = el('button', 'mini', '+ Sweep a knob');
    const numeric = fields.filter(f => f.type === 'int' || f.type === 'float');
    addSweep.onclick = () => { if (st.sweeps.length < P.maxKnobs) { st.sweeps.push({ key: numeric[0] ? numeric[0].key : '', values: '' }); drawSweeps(); live_(); } };
    const drawSweeps = () => {
      sweepBox.replaceChildren();
      st.sweeps.forEach((sw, i) => {
        const sel = el('select'); for (const f of numeric) { const o = el('option', null, f.key); o.value = f.key; o.selected = f.key === sw.key; sel.append(o); }
        const vals = el('input'); vals.type = 'text'; vals.value = sw.values; vals.placeholder = '0.3, 0.5, 0.7';
        sel.onchange = () => { sw.key = sel.value; live_(); }; vals.oninput = () => { sw.values = vals.value; live_(); };
        const rm = el('button', 'mini', 'Remove'); rm.onclick = () => { st.sweeps.splice(i, 1); drawSweeps(); live_(); };
        const f = el('div', 'field wide changed'); f.append(el('span', null, `Sweep ${i + 1}: a knob and its values`), sel, vals, rm); sweepBox.append(f);
      });
      addSweep.classList.toggle('hide', st.sweeps.length >= P.maxKnobs || !numeric.length);
    };
    box.append(el('div', 'section-title', `Sweeps (up to ${P.maxKnobs})`), sweepBox, addSweep);
    drawSweeps();
    /* every other key, one group per config section; a changed field is highlighted */
    box.append(el('div', 'section-title', 'The rules'));
    for (const g of P.groups) {
      const det = el('details', 'group'), sum = el('summary', null, g.name); const shown = g.fields.filter(f => !['sim.years', 'sim.n0', 'sim.seed'].includes(f.key)); if (!shown.length) continue;
      sum.append(el('small', null, ` · ${shown.length} keys`));
      const inner = el('div', 'form'); det.append(sum, inner);
      for (const f of g.fields) {
        if (f.key === 'sim.years' || f.key === 'sim.n0' || f.key === 'sim.seed') continue;
        let input;
        if (f.type === 'bool') { input = el('input'); input.type = 'checkbox'; input.checked = !!f.def; }
        else if (f.options) { input = el('select'); for (const v of f.options) { const o = el('option', null, String(v)); o.value = String(v); o.selected = String(v) === String(f.def); input.append(o); } }
        else if (f.type === 'int' || f.type === 'float') input = num(f.def, f.type === 'int' ? 1 : 'any');
        else { input = el('input'); input.type = 'text'; input.value = f.def ?? ''; }
        const row = field(f.label, f.help ? `${f.key} · ${f.help}` : f.key, input);
        const read = () => f.type === 'bool' ? input.checked : f.type === 'int' ? parseInt(input.value, 10) : f.type === 'float' ? parseFloat(input.value) : input.value;
        input.addEventListener(f.type === 'bool' || f.options ? 'change' : 'input', () => {
          const v = read(), same = f.type === 'float' || f.type === 'int' ? v === +f.def : String(v) === String(f.def);
          if (same || (typeof v === 'number' && !isFinite(v))) delete st.set[f.key]; else st.set[f.key] = v;
          row.classList.toggle('changed', !same); sum.lastChild.textContent = ` · ${shown.length} keys` + (g.fields.some(x => x.key in st.set) ? ' · changed' : ''); live_();
        });
        inner.append(row);
        if (W.set && f.key in W.set && String(W.set[f.key]) !== String(f.def)) { if (f.type === 'bool') input.checked = !!W.set[f.key]; else input.value = W.set[f.key]; det.open = true; filled.push(input); }
      }
      box.append(det);
    }
    if (W.show && filled.length) filled[0].scrollIntoView({ block: 'center' });
    /* the live world label, the estimate, the dirty warning, Build */
    const say = el('div', 'readout'), worldsSay = el('p', 'note'), err = el('div');
    box.append(el('div', 'section-title', 'What will be built'), say, worldsSay);
    if (P.dirty) box.append(el('p', 'warn', 'The code has uncommitted changes: these runs cannot be reproduced exactly later.'));
    const p = el('p'), build = el('button', 'pill on', 'Build'); p.append(build); box.append(p, err);
    const seedsOf = () => { const s = sI.value.trim(), m = s.match(/^(\d+)\s*from\s*(\d+)$/i);
      if (m) return Array.from({ length: +m[1] }, (_, i) => +m[2] + i);
      const out = s.split(/[\s,;]+/).filter(Boolean).map(Number); return out.every(x => Number.isInteger(x) && x >= 0) ? out : null; };
    const sweepVals = sw => sw.values.split(/[\s,;]+/).filter(Boolean).map(Number);
    const fmt = v => typeof v === 'number' ? String(+v.toPrecision(6)) : String(v);
    const label = vals => { const years = +yI.value, n0 = +nI.value, keys = Object.keys(vals).sort();
      const parts = keys.length ? keys.map(k => `${k} = ${fmt(vals[k])}`) : ['default'];
      if (defYears == null || years !== +defYears) parts.push(`${fmt(years)} years`);
      if (defN0 == null || n0 !== +defN0) parts.push(`N0 = ${fmt(n0)}`);
      return parts.join(' · '); };
    const worlds = () => {           /* the cartesian product of the sweeps, on top of the changed fields */
      let combos = [{ ...st.set }];
      for (const sw of st.sweeps) { const vs = sweepVals(sw); if (!sw.key || !vs.length) continue;
        combos = combos.flatMap(cmb => vs.map(v => { const x = { ...cmb }; if (v === +(byKey[sw.key] || {}).def) delete x[sw.key]; else x[sw.key] = v; return x; })); }
      return combos;
    };
    function live_() {
      const seeds = seedsOf(), ws = worlds(), years = +yI.value, n0 = +nI.value;
      const bad = !seeds || !seeds.length ? 'Seeds: whole numbers, separated by commas.' : !(years >= 1 && Number.isInteger(years)) ? 'Years: a whole number, at least 1.'
        : !(n0 >= 1 && Number.isInteger(n0)) ? 'Founders: a whole number, at least 1.' : st.sweeps.some(sw => sweepVals(sw).some(v => !isFinite(v))) ? 'A sweep\'s values must be numbers.' : null;
      build.disabled = !!bad;
      if (bad) { say.textContent = bad; worldsSay.textContent = ''; return; }
      const runs = ws.length * seeds.length, unit = years * n0 / 1000, R = P.rates || (sc.plot && sc.plot.rates) || {};
      const workers = P.maxWorkers || sc.max_workers || 1, secs = R.sec_per_year_k * unit * runs / Math.min(workers, runs), bytes = R.kb_per_year_k * 1000 * unit * runs;
      const time = !isFinite(secs) ? 'time unknown' : secs < 90 ? `about ${Math.max(1, Math.round(secs))} seconds` : secs < 5400 ? `about ${Math.round(secs / 60)} minutes` : `about ${(secs / 3600).toFixed(1)} hours`;
      say.textContent = `${runs} run${runs > 1 ? 's' : ''} in ${ws.length} world${ws.length > 1 ? 's' : ''}, ${time}, ${isFinite(bytes) ? mbs(bytes) : 'size unknown'}.`;
      worldsSay.textContent = ws.slice(0, 6).map(label).join('; ') + (ws.length > 6 ? `; and ${ws.length - 6} more` : '') +
        (R.from ? `. Estimate from ${R.from}.` : '');
      build.textContent = `Build ${runs} run${runs > 1 ? 's' : ''}`;
    }
    [yI, nI, sI].forEach(i => i.addEventListener('input', live_));
    live_();
    filled.forEach(i => { i.dispatchEvent(new Event('input')); i.dispatchEvent(new Event('change')); });
    build.onclick = async () => {
      build.disabled = true; err.replaceChildren();
      const sweep = {}; for (const sw of st.sweeps) if (sw.key && sweepVals(sw).length) sweep[sw.key] = sweepVals(sw);
      const body = { years: +yI.value, n0: +nI.value, seeds: seedsOf(), label: lI.value.trim() || null, set: { ...st.set }, sweep };
      try { await call('jobs', body); shell.closeSheet(); await refresh(); }
      catch (e) { err.append(el('p', 'warn', e.message)); build.disabled = false; }
    };
  }
  return view;
}

const mbs = b => b >= 1e9 ? `${(b / 1e9).toFixed(1)} GB` : b >= 1e6 ? `${Math.round(b / 1e6)} MB` : `${Math.max(0, Math.round(b / 1e3))} kB`;

/* GET /api/params, read loosely (docs/APP.md §6: sections, keys, defaults, types, help text):
 * {sections: [{name, fields: [{key, default|value, type, options|choices, help}]}] or {name: {key: spec}},
 *  years, n0, seeds (or defaults: {...}), max_knobs, dirty, estimate: {sec_per_year_k, kb_per_year_k, from}, max_workers} */
export function params(raw) {
  raw = raw || {};
  const top = Object.assign({}, raw.jobs || {}, raw.defaults || {}, raw);
  let secs = raw.sections || raw.groups || raw.params || [];
  if (!Array.isArray(secs)) secs = Object.entries(secs).map(([name, f]) => ({ name, fields: f }));
  const groups = secs.map(s => {
    let fs = s.fields || s.keys || s.params || [];
    if (!Array.isArray(fs)) fs = Object.entries(fs).map(([key, v]) => (v && typeof v === 'object' && !Array.isArray(v) ? { key, ...v } : { key, default: v }));
    const name = s.name || s.title || s.section || '';
    return { name, fields: fs.map(f => {
      let key = f.key || f.name || f.id; if (name && !String(key).includes('.')) key = `${name}.${key}`;
      const def = f.default !== undefined ? f.default : f.value;
      const options = f.options || f.choices || f.enum || null;
      let type = f.type || (typeof def === 'boolean' ? 'bool' : typeof def === 'number' ? (Number.isInteger(def) ? 'int' : 'float') : 'str');
      type = { boolean: 'bool', switch: 'bool', integer: 'int', number: 'float', select: 'enum', string: 'str', text: 'str' }[type] || type;
      return { key, def, type, options, help: f.help || f.comment || f.doc || '', label: f.label || f.title || String(key).split('.').pop() };
    }) };
  });
  const est = raw.estimate || raw.rates || null;
  return { groups, fields: groups.flatMap(g => g.fields), years: top.years, n0: top.n0, seeds: top.seeds,
    maxKnobs: +(raw.max_knobs ?? (raw.catalog || {}).max_knobs ?? 2), dirty: !!raw.dirty, maxWorkers: raw.max_workers,
    rates: est && est.sec_per_year_k != null ? est : null };
}
