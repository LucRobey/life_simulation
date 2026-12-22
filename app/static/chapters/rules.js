/* The rules (LAYOUT.md §4.1, APP.md §8.5, M3): an empty meadow with one hut per rule, grouped by
 * topic, its name on a tag, its roof in the topic's colour. Paths show for the hut you point at only: in its colour what
 * it feeds, white what feeds it (from the systems' READS/WRITES). A hut without a curve yet stands under scaffolding. Inside a hut: the schoolroom.
 * God's hand: pointing at a hut lights its own paths and fades the rest (B); a hovered hut rises;
 * the teacher walks under the term you point at; sign-carrying pegs hop with their sliders.
 * The ripple (T5, MODEL.md C7): after a parameter moved in a schoolroom, the meadow runs a bead
 * along each followed arrow, one distance after the other, twice, and the reached huts carry ↑ / ↓.
 * The subject you follow (M18) keeps its huts bright and fades the rest; its lesson is a room (lesson.js).
 * The lever rack (T9, M17) at the meadow's left edge opens Which knobs matter (levers.js). */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';
import { tubeRoom } from './tube.js';
import { leversRoom } from './levers.js';
import { lessonRoom } from './lesson.js';
import { stand } from './village.js';
import { ISLAND } from '../lib/streets.js';

const { x: CX, y: CY } = ISLAND, HUT_K = 2;
/* where each topic's huts stand, from the middle of the island, and one hut from the middle of its group */
const GROUPS = { money: [-56, -28], body: [62, -28], mind: [110, 17], family: [50, 42], learning: [-46, 42], genes: [-112, 8] };
const STAND = { 1: [[0, 0]], 2: [[-15, -4], [13, 6]], 3: [[-23, -6], [19, -6], [-2, 13]], 4: [[-21, -12], [21, -12], [-21, 12], [21, 12]] };
const HALL = 17, NAME_PX = 13;                            // how high a hut reaches; its name's size on the screen, the same at any zoom
const BOARD = { x: CX, y: CY + 6 };
const TUBE = { x: CX + 102, y: CY + 49 };                // the test tube, at the meadow's edge (T6)
const LEVERS = { x: CX - 102, y: CY + 49 };              // the lever rack, at the other edge (T9)
const STEP = 0.9;                                         // T5: seconds for a bead to run one path

/* T5: the last ripple, kept by the chapter: a schoolroom sets it, the meadow plays it when it shows.
 * {order: [{id, dist, sign}], edges: [{from, to}], t0 (meadow time it started, null = not yet)} */
let lastRipple = null;

export function make(scene, shell) {
  const obj = id => scene.objects.find(o => o.id === id);
  const topics = scene.objects.filter(o => o.kind === 'sign').map(o => o.topic);
  const huts = [], groups = {};
  for (const topic of topics) {
    const mine = scene.objects.filter(o => o.kind === 'hut' && o.topic === topic), [gx, gy] = GROUPS[topic] || [0, 0], stand = STAND[Math.min(4, mine.length)] || [];
    mine.forEach((o, j) => { const [dx, dy] = stand[j % 4]; huts.push({ id: o.id, o, topic, x: CX + gx + dx, y: CY + gy + dy + Math.floor(j / 4) * 24, lift: 0 }); });
    groups[topic] = { id: `sign-${topic}`, x: CX + gx, y: CY + gy + Math.min(...stand.map(p => p[1])) - HALL - 2 };
  }
  const at = Object.fromEntries(huts.map(h => [h.id, h]));
  const view = { selected: null, hits: [], world: 'huts' };
  let hover = null;

  view.frame = s => {
    const c = s.ctx, t = toy.tokens(), size = Math.max(3, Math.min(5.5, NAME_PX / s.at.k));
    const up = s.rise || (() => 1), name = (text, x, y) => toy.nameTag(c, text, x, y, size);
    toy.sea(c, s.W, s.H, s.t, s.view);
    c.save();
    toy.land(c, CX, CY, ISLAND.rx, ISLAND.ry, { t: s.t });
    const hv = hover && at[hover.id] ? hover.id : view.selected && at[view.selected] ? view.selected : null;
    const followed = shell && shell.subject && shell.subject(), mine = !hv && followed ? new Set(followed.rules) : null;   // M18
    const linked = mine || new Set(hv ? [hv] : []), MID = { to: { x: CX, y: CY } };
    /* only the paths of the hut you point at: white for what feeds it, then in its topic's colour what it feeds; beads run from cause to effect */
    if (hv && up(CX, CY) === 1) for (const out of [false, true]) for (const e of scene.edges || []) {
      const a = at[e.from], b = at[e.to]; if (!a || !b || (out ? e.from : e.to) !== hv) continue;
      linked.add(a.id); linked.add(b.id);
      toy.path(c, a.x, a.y, b.x, b.y, { on: true, w: 1, color: out ? toy.topicColor(at[hv].topic) : null, ...MID });
      for (let i = 0; i < 3; i++) toy.pathBead(c, a.x, a.y, b.x, b.y, ((s.reduced ? 0 : s.t * 0.3) + (i + 0.5) / 3) % 1, { k: 1.1, ...MID });
    }
    const rp = lastRipple, dist = rp ? Object.fromEntries(rp.order.map(r => [r.id, r.dist])) : {};
    let since = 0;
    if (rp) {                                              // the ripple's beads: one distance after the other, twice
      if (rp.t0 == null) rp.t0 = s.t;
      since = s.t - rp.t0;
      const far = Math.max(1, ...rp.edges.map(e => dist[e.to])), cycle = far * STEP + 0.6;
      const k = Math.floor(since / cycle), local = since - k * cycle;
      if (!hv && (s.reduced || k < 2)) for (const e of rp.edges) if (at[e.from] && at[e.to]) toy.path(c, at[e.from].x, at[e.from].y, at[e.to].x, at[e.to].y, { w: 0.9, ...MID });
      if (!s.reduced && k < 2) for (const e of rp.edges) {
        const a = at[e.from], b = at[e.to], f = (local - dist[e.from] * STEP) / STEP;
        if (a && b && f > 0 && f < 1) toy.pathBead(c, a.x, a.y, b.x, b.y, f, { k: 1.4, a: Math.sin(Math.PI * f) * 0.6 + 0.4, ...MID });
      }
    }
    const hits = [];
    for (const topic of topics) {                          // the topic over its huts: click it for its list of rules
      const g = groups[topic], hot = hover && hover.id === g.id;
      c.save(); c.globalAlpha = up(g.x, g.y); toy.label(c, obj(g.id).label.toUpperCase(), g.x, g.y, { size: size * 1.05, weight: 600, color: hot ? t.ink : t.earthDark, align: 'center' }); c.restore();
      hits.push({ id: g.id, x: g.x, y: g.y - 1.5, r: 9 });
    }
    hits.push({ id: 'board', x: BOARD.x, y: BOARD.y - 10, r: 9 });
    if (view.selected === 'board' || (hover && hover.id === 'board')) toy.ring(c, BOARD.x, BOARD.y, 9, { selected: view.selected === 'board' });
    stand(c, BOARD.x, BOARD.y, up(BOARD.x, BOARD.y), 1, () => toy.noticeBoard(c, 0, 0, 1.3, 5));
    if (obj('testtube')) {                                 // the test tube: a house under a glass bell
      const hot = hover && hover.id === 'testtube';
      view.tubeLift = toy.lerp(view.tubeLift || 0, hot && !s.reduced ? 1.2 : 0, 0.2);
      if (view.selected === 'testtube' || hot) toy.ring(c, TUBE.x, TUBE.y, 9, { selected: view.selected === 'testtube' });
      stand(c, TUBE.x, TUBE.y, up(TUBE.x, TUBE.y), 1, () => toy.tubeHouse(c, 0, 0, { k: 1.25, lift: view.tubeLift }));
      if (up(TUBE.x, TUBE.y) > 0.85) name('Test tube', TUBE.x, TUBE.y + 3 + size);
      hits.push({ id: 'testtube', x: TUBE.x, y: TUBE.y - 6, r: 8 });
    }
    if (obj('levers')) {                                   // the lever rack: which knobs matter (T9)
      const hot = hover && hover.id === 'levers';
      view.leverLift = toy.lerp(view.leverLift || 0, hot && !s.reduced ? 1.2 : 0, 0.2);
      if (view.selected === 'levers' || hot) toy.ring(c, LEVERS.x, LEVERS.y, 9, { selected: view.selected === 'levers' });
      stand(c, LEVERS.x, LEVERS.y, up(LEVERS.x, LEVERS.y), 1, () => toy.leverRack(c, 0, 0, { k: 1.1, t: s.reduced ? null : s.t, lift: view.leverLift }));
      if (up(LEVERS.x, LEVERS.y) > 0.85) name('Levers', LEVERS.x, LEVERS.y + 3 + size);
      hits.push({ id: 'levers', x: LEVERS.x, y: LEVERS.y - 6, r: 8 });
    }
    for (const h of [...huts].sort((p, q) => p.y - q.y)) {
      const isHot = h.id === hv, g = up(h.x, h.y);
      h.lift = toy.lerp(h.lift, isHot && !s.reduced ? 2 : 0, 0.2);
      c.save(); c.globalAlpha = (hv || mine) && !linked.has(h.id) ? 0.4 : 1;
      if (isHot) toy.ring(c, h.x + 0.5, h.y - 1, 10, { selected: view.selected === h.id });
      stand(c, h.x, h.y - h.lift, g, 1, () => toy.hut(c, 0, 0, toy.topicColor(h.topic), { k: HUT_K, built: h.o.built }));
      if (g > 0.85) name(h.o.short || h.o.label, h.x, h.y + 2 + size);
      c.restore();
      hits.push({ id: h.id, x: h.x, y: h.y - 4, r: 10 });
    }
    if (rp) for (const r of rp.order) {                    // the plates, once the bead has arrived
      const h = at[r.id];
      if (!h || !r.sign) continue;
      const a = s.reduced ? 1 : Math.max(0, Math.min(1, (since - r.dist * STEP) / 0.4));
      if (a > 0) toy.rippleSign(c, h.x - 9, h.y - 8, r.sign, { k: 1.5, a, lift: s.reduced ? 0 : toy.bob(s.t, h.x, 0.3) });
    }
    c.restore();
    view.hits = hits;
  };

  view.hover = s => {
    const mm = s.mouse ? { x: s.mouse.x, y: s.mouse.y } : null; hover = null;
    if (!mm) return null;
    let best = Infinity;
    for (const h of view.hits) { const d = Math.hypot(mm.x - h.x, (mm.y - h.y) * 1.3); if (d < h.r && d < best) { best = d; hover = h; } }
    return hover ? obj(hover.id) : null;
  };
  view.where = id => { const h = view.hits.find(x => x.id === id); return h ? { x: h.x / 320, y: h.y / 200 } : null; };
  view.room = room;
  view.legend = () => { const f = shell && shell.subject && shell.subject(); return scene.legend + (f ? ` You follow ${f.title}: its huts are bright, the others faded.` : ''); };
  /* open=lesson:<subject>[:<step>]: the lesson's room (M18) */
  view.openAddress = open => {
    const m = /^lesson:([a-z]+)(?::(\d))?$/.exec(open || '');
    if (!m) return false;
    const el_ = shell.walkIn(null, open);
    lessonRoom(el_, shell, m[1], +(m[2] || 1)).catch(e => { const back = el('button', 'pill', '← Back to the meadow'); back.onclick = shell.back; el_.replaceChildren(back, el('p', 'claim', e.message)); });
    return true;
  };
  return view;
}

/* ------------------------------------------------------------------ the schoolroom */
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const fmt = shapes.number;

/** A slider for a parameter or a state: linear or log, with its value kept as a number. */
function slider(p) {
  const i = el('input'); i.type = 'range'; i.min = 0; i.max = 1000; i.step = 1;
  const to = v => p.log ? (Math.log(v) - Math.log(p.lo)) / (Math.log(p.hi) - Math.log(p.lo)) * 1000 : (v - p.lo) / ((p.hi - p.lo) || 1) * 1000;
  const from = u => p.log ? Math.exp(Math.log(p.lo) + u / 1000 * (Math.log(p.hi) - Math.log(p.lo))) : p.lo + u / 1000 * (p.hi - p.lo);
  let exact = null;                                   // a value put in stays exact until the hand moves it
  i.get = () => exact ?? from(+i.value);
  i.put = v => { exact = Math.max(p.lo, Math.min(p.hi, v)); i.value = Math.round(to(exact)); };
  i.addEventListener('input', () => { exact = null; });
  i.put(p.value);
  return i;
}

/**
 * Fill a room element for a hut. shell = {api(path), run, year, open(id) (walk to another room), back()}.
 */
export async function room(roomEl, o, shell) {
  if (o.kind === 'tube') return tubeRoom(roomEl, o, shell);
  if (o.kind === 'levers') return leversRoom(roomEl, o, shell);
  const r = await shell.api(`rules/${o.id}?run=${encodeURIComponent(shell.run || '')}`);
  roomEl.classList.add('topic-' + r.topic);
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the meadow'), tt = el('div');
  back.onclick = shell.back;
  tt.append(el('small', null, `A rule · ${r.topic_title}`), el('div', 'title', r.title));
  head.append(back, tt); roomEl.append(head);

  const doors = el('div', 'doors'), door = d => { const b = el('button', 'door', d.title); b.append(el('br'), el('small', null, d.via)); b.title = `${d.title}, through ${d.via}`; b.onclick = () => shell.open(d.id); return b; };
  doors.append(el('span', null, 'Fed by'), ...(r.fed_by.length ? r.fed_by.map(door) : [el('i', null, 'nothing: it starts here')]),
    el('span', 'sp'), el('span', null, 'Feeds'), ...(r.feeds.length ? r.feeds.map(door) : [el('i', null, 'nothing further')]));
  roomEl.append(doors);

  const grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  grid.append(left, right); roomEl.append(grid);
  /* the blackboard: KaTeX; every tagged term becomes a .term the teacher can walk to */
  const bb = el('div', 'bb'), eq = el('div'), say = el('div', 'readout', 'Point at a term on the blackboard: the teacher says what it is.');
  bb.append(eq); left.append(bb, say, el('p', 'claim', r.line));
  try { window.katex.render(r.tex, eq, { throwOnError: false, trust: true, strict: false }); } catch { eq.textContent = r.tex; }
  eq.querySelectorAll('[data-t]').forEach(e => { e.classList.add('term'); });
  toy.blackboardTeacher(bb, e => {
    const term = e && r.terms[e.dataset.t];
    say.replaceChildren();
    if (term) { say.append(el('b', null, term.symbol), ' — ' + term.say); } else say.textContent = 'Point at a term on the blackboard: the teacher says what it is.';
  });
  const read = el('button', 'mini', 'Read the full section'), sec = el('div', 'card hide');
  sec.innerHTML = r.section;                             // the server's HTML of the doc's own section
  read.onclick = () => { sec.classList.toggle('hide'); read.textContent = sec.classList.contains('hide') ? 'Read the full section' : 'Hide the section'; };
  const rp = el('p'); rp.append(read, ' ', el('small', null, r.source)); left.append(rp, sec);

  if (r.board === 'matrix') return matrixRoom(right, r, shell);
  if (!r.views.length) {                                  // no curve yet: say when it comes
    right.append(el('div', 'section-title', 'The curve'), el('p', 'claim', `No curve yet: ${r.later}.`),
      el('p', 'note', 'The hut stands under scaffolding on the meadow until then.'));
    return;
  }
  /* the curve board, asked from the server each time a slider stops moving */
  let view = r.views[0].id, data = null, mark = null, timer = null, asked = 0;
  if (r.views.length > 1) {
    const sw = el('div', 'switch');
    for (const v of r.views) { const b = el('button', v.id === view ? 'on' : null, v.title); b.onclick = () => { view = v.id; mark = null; if (theory) showCurve(); sw.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); ask(0); }; sw.append(b); }
    right.append(sw);
  }
  const cv = el('canvas', 'board'); right.append(cv);
  let theory = null;                                      // T7: the runs on the board, over the formula's prediction
  shapes.curveBoard(cv, () => theory || data, { topic: r.topic, mark: () => theory ? null : mark, rest: () => !theory && mark && mark.x });
  const note = el('p', 'note'); right.append(note);
  const inputs = [];
  const values = () => Object.fromEntries(inputs.map(({ p, i }) => [p.key, i.get()]));
  async function ask(delay = 140) {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const mine = ++asked, q = new URLSearchParams({ run: shell.run || '', view });
      for (const [k, v] of Object.entries(values())) q.set(k, +v.toPrecision(6));
      try { const d = await shell.api(`rules/${r.id}/curve?${q}`); if (mine === asked) { data = d; note.textContent = d.note || ''; } }
      catch (e) { note.textContent = e.message; }
    }, delay);
  }
  /* sliders: the model's parameters carried by pegs with signs, then the state of one person */
  const knobRows = (list, kind) => {
    for (let k = 0; k < list.length; k += 3) {
      const row = el('div', 'knobs');
      for (const p of list.slice(k, k + 3)) {
        const lab = el('label', null, kind === 'param' ? p.symbol : `${p.label} ${p.symbol}`), i = slider(p);
        lab.append(i); row.append(lab); inputs.push({ p, i, kind, moved: 0, last: +i.value });
        i.oninput = () => { if (kind === 'state') mark = null; if (theory) showCurve(); ask(); };
      }
      right.append(row);
    }
  };
  /* T5: which rules shift downstream when a parameter moves (MODEL.md C7), as plain text */
  const down = el('p', 'claim'), downNote = el('p', 'note');
  let rippleAsked = 0, rippleTimer = null;
  async function askRipple() {
    const ps = inputs.filter(x => x.kind === 'param');
    const moved = ps.some(({ p, i }) => Math.abs(i.get() - p.value) > 1e-9 * Math.max(1, Math.abs(p.value)));
    const mine = ++rippleAsked;
    if (!moved) { lastRipple = null; down.textContent = 'Downstream: move a parameter to see which rules shift.'; downNote.textContent = ''; return; }
    const q = new URLSearchParams({ run: shell.run || '', year: shell.year ?? '' });
    for (const { p, i } of ps) q.set(p.key, +i.get().toPrecision(6));
    try {
      const d = await shell.api(`rules/${r.id}/ripple?${q}`);
      if (mine !== rippleAsked) return;
      lastRipple = { order: d.order, edges: d.edges, t0: null };
      const pct = x => Math.abs(x.r) >= 0.995 ? '' : ` ${Math.round(Math.abs(x.r) * 100)} %`;
      const moves = d.order.filter(x => x.sign), still = d.order.filter(x => !x.sign);
      down.replaceChildren(el('b', null, 'Downstream: '),
        moves.length ? moves.map(x => `${x.title} ${x.sign === 'up' ? '↑' : '↓'}${pct(x)}`).join(' · ') : `nothing moves by ${Math.round(d.threshold * 100)} % or more`,
        still.length ? el('br') : '', still.length ? el('small', null, `No change: ${still.map(x => x.title).join(', ')}.`) : '');
      downNote.textContent = `For the run's typical working-age person of year ${d.year} (each value a median), each rule is computed once along the arrows, nearest first: `
        + `the first effect of the change, with no feedback. ↑ or ↓ when the rule's measure moves by at least ${Math.round(d.threshold * 100)} %. The meadow shows it on its huts.`;
    } catch (e) { if (mine === rippleAsked) { down.textContent = e.message; downNote.textContent = ''; } }
  }
  const rippleSoon = () => { if (r.ripple) { clearTimeout(rippleTimer); rippleTimer = setTimeout(askRipple, 300); } };
  if (r.params.length) {
    right.append(el('div', 'section-title', 'The parameters: what if?'));
    const pegs = el('canvas', 'signpegs'); right.append(pegs);
    knobRows(r.params, 'param');
    for (const x of inputs) x.i.addEventListener('input', rippleSoon);
    if (r.ripple) { right.append(down, downNote); down.textContent = 'Downstream: move a parameter to see which rules shift.'; }
    const ps = inputs.filter(x => x.kind === 'param');
    toy.rider(ps[0].i, 2);
    toy.stage(pegs, { w: 190, h: 46, onFrame(s, dt) {
      const c = s.ctx; c.clearRect(0, 0, 190, 46);
      ps.forEach((x, n) => {
        if (+x.i.value !== x.last) { x.last = +x.i.value; x.moved = 1; } x.moved = Math.max(0, x.moved - dt * 2);
        const lift = s.reduced ? 0 : x.moved ? toy.hop(s.t, n, 2.5) * x.moved : toy.bob(s.t, n, 0.4);
        toy.signCarrier(c, (n + 0.5) / ps.length * 190 - 4, 44, `${x.p.symbol} = ${fmt(x.i.get())}`, { fam: n + 1, lift, k: ps.length > 3 ? 2 : 2.6 });
      });
    } });
  }
  if (r.states.length) { right.append(el('div', 'section-title', 'The person or household')); knobRows(r.states, 'state'); }
  const reset = el('button', 'mini', "Back to the run's values");
  reset.onclick = () => { for (const { p, i } of inputs) i.put(p.value); mark = null; who.textContent = ''; ask(0); rippleSoon(); };
  const foot = el('p'); foot.append(reset);
  const who = el('p', 'claim');
  if (r.person) {
    let k = 0;
    const put = el('button', 'pill', 'Put someone from this run on the board');
    put.onclick = async () => {
      try {
        const d = await shell.api(`rules/${r.id}/person?run=${encodeURIComponent(shell.run || '')}&year=${encodeURIComponent(shell.year ?? '')}&k=${k++}`);
        for (const x of inputs) if (x.kind === 'state' && d.states[x.p.key] != null) x.i.put(d.states[x.p.key]);
        if (d.view !== view && r.views.length > 1) { view = d.view; right.querySelectorAll('.switch button').forEach((b, n) => b.classList.toggle('on', r.views[n].id === view)); }
        if (theory) showCurve();
        data = d.curve; asked++;
        mark = d.x == null ? null : { x: d.x, label: d.label };
        who.textContent = `Year ${d.year}. ${d.say}` + (d.x == null ? ' (this rule has no place for one person on its curve: the curve is now theirs.)' : '');
        put.textContent = 'Another person';
      } catch (e) { who.textContent = e.message; }
    };
    foot.prepend(put, ' ');
  }
  /* T7: the runs of this world drawn under the formula's prediction (MODEL.md C6), and back */
  const runsBtn = el('button', 'pill', 'Put the runs on the board'), theorySay = el('p', 'claim'), theoryLegend = el('p', 'note');
  function showCurve() { theory = null; runsBtn.textContent = 'Put the runs on the board'; theorySay.textContent = ''; theoryLegend.textContent = ''; note.textContent = data && data.note || ''; }
  if (r.prediction) {
    runsBtn.onclick = async () => {
      if (theory) { showCurve(); return; }
      runsBtn.disabled = true; theorySay.textContent = 'Reading the runs of this world…';
      try {
        const d = await shell.api(`rules/${r.id}/theory?run=${encodeURIComponent(shell.run || '')}`);
        theory = d; mark = null; who.textContent = '';
        theorySay.textContent = d.say; theoryLegend.textContent = d.legend; note.textContent = '';
        runsBtn.textContent = 'Back to the curve';
      } catch (e) { theorySay.textContent = e.message; }
      runsBtn.disabled = false;
    };
    foot.prepend(runsBtn, ' ');
  }
  right.append(foot, who, theorySay, theoryLegend, el('p', 'note', 'Sliders only ask "what if": the run and its world are not changed. The curve is computed by the model\'s own code.'));
  ask(0);
}

/** The mobility room (B5): the run's parent -> child matrix, one era at a time, and the eras' memory. */
async function matrixRoom(right, r, shell) {
  right.append(el('div', 'section-title', 'Who ends where'));
  const cv = el('canvas', 'board'), chips = el('div', 'chips'), say = el('p', 'claim');
  const legend = el('p', 'note', 'Each row is the parents\' wealth fifth when the child was 10, each column the child\'s fifth at 35–45 (fifths of money per member, ranked within each year). '
    + 'A darker cell is a more likely move; the ringed diagonal is staying in the parents\' fifth. Beside it, one point per era of the children\'s birth years: the memory −1/ln λ₂, in generations.');
  right.append(chips, cv, say, legend);
  let m;
  try { m = await shell.api(`rules/${r.id}/matrix?run=${encodeURIComponent(shell.run || '')}`); }
  catch (e) { cv.remove(); chips.remove(); say.textContent = e.message; return; }
  const blocks = [{ label: 'Whole run', b: m.all }, ...m.eras.map(e => ({ label: `Born ${e.from}–${e.to}`, b: e }))];
  const side = { x: m.eras.map(e => e.from), y: m.eras.map(e => e.too_few ? null : e.memory), xlabel: 'children born', ylabel: 'memory, generations' };
  let cur = blocks.findIndex(x => !x.b.too_few);
  const pick = k => {
    cur = k; const { label, b } = blocks[k];
    chips.querySelectorAll('button').forEach((x, n) => x.classList.toggle('on', n === k));
    say.textContent = b.too_few ? `${label}: ${b.say}.`
      : `${label}: ${b.n_pairs.toLocaleString('en')} families. λ₂ = ${fmt(b.lambda2)}, so the origin is forgotten after about `
        + `${b.memory == null ? 'never' : fmt(b.memory) + ' generations'}; rank slope ${b.rank_slope == null ? '–' : fmt(b.rank_slope)} (0 = no memory, 1 = rank inherited).`;
  };
  blocks.forEach((x, k) => { const c = el('button', 'chip', x.label); c.title = x.b.too_few ? x.b.say : ''; c.onclick = () => pick(k); chips.append(c); });
  if (cur < 0) cur = 0;
  pick(cur);
  shapes.matrixBoard(cv, () => {
    const { label, b } = blocks[cur];
    return b.too_few ? { say: b.say } : { P: b.P, title: label, rows: m.rows, cols: m.cols, side: { ...side, at: cur - 1 } };
  }, { topic: r.topic });
  right.append(el('p', 'note', 'Measured on this run by the digest (docs/ANALYSIS.md, mobility per era); nothing here is a slider.'));
}
