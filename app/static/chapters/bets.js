/* The next bet (chapter 6, G1 the Betting Book, docs/APP.md §9.6): one easel per question; the notice board
 * holds the book of every bet. An easel's room: the board you draw your guess on, the lock, the reveal.
 * The server keeps the bets and the sealed worlds: no result is here before POST bets/reveal.
 * God's hand: a pointed easel rises (A); a click opens it (E). */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';
import { hash } from './cover.js';
import { stand } from './village.js';
import { ISLAND } from '../lib/streets.js';
import { twinsRoom } from './twins.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const { x: CX, y: CY } = ISLAND, BOARD = { x: CX - 96, y: CY + 14 };
const last = key => key.split('.').pop();

export function make(scene, shell) {
  const obj = id => scene.objects.find(o => o.id === id);
  shell.setScene(scene);                                                // the chapter's sign follows the bets
  const easels = scene.objects.filter(o => o.kind === 'easel'), n = easels.length;
  /* along the trail, left to right */
  const spots = easels.map((o, i) => { const u = n === 1 ? 0.5 : i / (n - 1); return { o, x: CX - 52 + 112 * u, y: CY + 20 - 22 * Math.sin(u * Math.PI) + (n === 1 ? 14 : 0), lift: 0 }; });
  const K = n <= 3 ? 2.4 : 1.7;
  const MIRROR = { x: CX + 98, y: CY + 2, lift: 0 };
  const trees = [0.3, 1.0, 2.2, 2.8, 5.6].map((a, i) => ({ x: CX + 118 * Math.cos(a), y: CY - 58 * Math.sin(a), ph: hash('bet' + i) * 6 }));
  const path = [[BOARD.x + 8, BOARD.y + 4], ...spots.map(p => [p.x, p.y + 2]), [CX + 88, CY + 14]];
  const view = { selected: null, hits: [], world: 'easels' };
  let hover = null;

  view.frame = s => {
    const c = s.ctx, t = toy.tokens();
    toy.sea(c, s.W, s.H, s.t, s.view);
    c.save();
    const hits = [], items = [], up = s.rise || (() => 1), size = Math.max(3.2, Math.min(5.5, 13 / s.at.k));
    const put = (p, draw) => stand(c, p.x, p.y, up(p.x, p.y), 1, draw), name = (p, text, line) => { if (up(p.x, p.y) > 0.85) toy.nameTag(c, text, p.x, p.y + size + 3 + line * (size + 2.6), size * (line ? 0.86 : 1)); };
    toy.land(c, CX, CY, ISLAND.rx, ISLAND.ry, { t: s.t });
    c.save(); c.globalAlpha = s.roads ?? 1; toy.trail(c, path); c.restore();
    const ring = (id, x, y, r) => { if (view.selected === id) toy.ring(c, x, y, r, { selected: true }); else if (hover === id) toy.ring(c, x, y, r); };
    for (const p of spots) {
      p.lift = toy.lerp(p.lift, hover === p.o.id && !s.reduced ? 2 : 0, 0.2);
      hits.push({ id: p.o.id, x: p.x, y: p.y - 9 * K, r: 11 * K });
      items.push({ y: p.y, d() { ring(p.o.id, p.x, p.y, 8 * K);
        put(p, () => toy.easel(c, 0, 0, { k: K, lift: p.lift, t: s.reduced ? 0 : s.t, flag: p.o.state === 'ready to reveal', curve: p.o.state === 'place your bet' ? null : [0.2, 0.35, 0.7, 0.9] }));
        name(p, last(p.o.knob), 0); name(p, p.o.state, 1); } });
    }
    hits.push({ id: 'book', x: BOARD.x, y: BOARD.y - 10, r: 11 });
    items.push({ y: BOARD.y, d() { ring('book', BOARD.x, BOARD.y, 10); put(BOARD, () => toy.noticeBoard(c, 0, 0, 1.5, Math.min(6, (obj('book').sheet.table.rows || []).length))); } });
    if (obj('mirror')) {
      MIRROR.lift = toy.lerp(MIRROR.lift, hover === 'mirror' && !s.reduced ? 2 : 0, 0.2);
      hits.push({ id: 'mirror', x: MIRROR.x, y: MIRROR.y - 16, r: 17 });
      items.push({ y: MIRROR.y, d() { ring('mirror', MIRROR.x, MIRROR.y, 12); put(MIRROR, () => toy.mirror(c, 0, 0, { k: 1.6, t: s.reduced ? 0 : s.t, lift: MIRROR.lift })); name(MIRROR, 'twin worlds', 0); } });
    }
    for (const tr of trees) items.push({ y: tr.y, d() { put(tr, () => toy.tree(c, 0, 0, 1.5, toy.bob(s.t, tr.ph, 0.3, 5))); } });
    /* a hiker walks the trail, for the pleasure of it */
    const u = s.reduced ? 0.15 : (s.t * 0.03) % 1, f = u * (path.length - 1), i = Math.min(path.length - 2, Math.floor(f));
    const hx = toy.lerp(path[i][0], path[i + 1][0], f - i), hy = toy.lerp(path[i][1], path[i + 1][1], f - i);
    items.push({ y: hy, d() { toy.hiker(c, hx, hy, { fam: 0, t: s.t, moving: !s.reduced }); } });
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    c.restore();
    view.hits = hits;
  };
  view.hover = s => {
    hover = null;
    if (!s.mouse) return null;
    const x = s.mouse.x;
    for (const h of view.hits) if (Math.hypot(x - h.x, s.mouse.y - h.y) < h.r) hover = h.id;
    return hover ? obj(hover) : null;
  };
  view.where = id => { const h = view.hits.find(x => x.id === id); return h ? { x: h.x / 320, y: h.y / 200 } : null; };
  view.sheetPart = (sh, o) => {
    const tb = o.sheet.table;
    if (!tb) return;
    if (!tb.rows.length) { sh.append(el('p', null, 'No bet yet: walk into an easel and draw your first guess.')); return; }
    sh.append(table(tb.columns, tb.rows));
  };
  view.room = (roomEl, o, sh) => o.kind === 'mirror' ? twinsRoom(roomEl, sh) : betRoom(roomEl, o.question, sh);
  /* open=twins:<set>: the mirror's room on one twin world (from the experiment room, M20) */
  view.openAddress = open => {
    if (!(open || '').startsWith('twins:')) return false;
    const room = shell.walkIn(null, open);
    twinsRoom(room, shell, open.slice(6)).catch(e => room.append(el('p', 'claim', e.message)));
    return true;
  };
  return view;
}

function table(columns, rows) {
  const t = el('table', 'plain'), head = el('tr');
  columns.forEach(c => head.append(el('th', null, c))); t.append(head);
  for (const r of rows) { const tr = el('tr'); r.forEach((v, i) => tr.append(el('td', i ? 'n' : null, v))); t.append(tr); }
  return t;
}

async function betRoom(roomEl, qid, shell) {
  const head = el('div', 'inhead'), tt = el('div'), back = el('button', 'pill', '← Back to the island');
  back.onclick = () => shell.reload();                                  // asked again: the easel's sign may have changed
  head.append(back, tt); roomEl.append(head);
  const claim = el('p', 'claim'), sw = el('div', 'switch'), grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  const cv = el('canvas', 'board'), key = el('p', 'note'), err = el('p', 'warn hide');
  left.append(cv, key); grid.append(left, right); roomEl.append(claim, sw, err, grid);
  let d = await shell.api(`bets?question=${encodeURIComponent(qid)}`);
  let k = 0, guess = null, why = '', p = 1, inputs = [], again = false, busy = false;
  const draft = {};                                                      // each outcome keeps its own unlocked guess
  const O = () => d.outcomes[k], betsOf = () => d.bets.filter(b => b.outcome === O().key);
  const bet = () => again ? null : betsOf().slice(-1)[0] || null;
  tt.append(el('small', null, 'The next bet'), el('div', 'title', d.id));
  const fail = e => { err.textContent = e ? e.message : ''; err.classList.toggle('hide', !e); };
  const big = () => O().hi > 10;
  const show = v => big() ? String(Math.round(v)) : v.toFixed(3);

  shapes.guessBoard(cv, () => {
    if (!d.outcomes.length) return null;
    const b = bet(), o = O(), base = { title: o.label, topic: o.topic, lo: o.lo, hi: o.hi, xlabel: last(d.knob) };
    if (!b) return guess && { ...base, xs: [d.start_x, ...d.xs], start: o.start, guess, locked: false };
    if (b.revealed && p < 1) p = Math.min(1, p + 1 / 240);               // about four seconds of hiking
    return { ...base, xs: [b.start.x, ...b.x], start: b.revealed ? b.revealed.mean[0] : b.start.y, guess: b.guess, locked: true, real: b.revealed, p };
  }, { onDrag: (i, v) => { guess[i] = +(big() ? v.toFixed(0) : v.toFixed(3)); if (inputs[i]) inputs[i].value = show(guess[i]); } });

  async function post(path, body) {
    if (busy) return false;
    busy = true;
    try { d = await shell.api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); fail(); return true; }
    catch (e) { fail(e); return false; } finally { busy = false; }
  }

  function draw() {
    if (!d.outcomes.length) { claim.textContent = 'The default world has no finished run yet: there is nothing to start from.'; return; }
    claim.textContent = d.say;
    sw.replaceChildren(...d.outcomes.map((o, i) => { const b = el('button', i === k ? 'on' : null, o.label); b.onclick = () => { k = i; again = false; p = 1; fail(); draw(); }; return b; }));
    const b = bet(), box = el('div', 'card');
    inputs = [];
    key.textContent = b && b.revealed ? 'Coral: your guess. Thick line: what the worlds really did, each dot the mean of its seeds and its whisker one sd. Dashed: "nothing changes".'
      : 'Coral: your guess. The peg stands on the world you already know. Dashed: your opponent, "nothing changes".';
    if (!b) {
      const o = O();
      guess = draft[o.key] || (draft[o.key] = d.xs.map(() => o.start));
      box.append(el('div', 'section-title', 'Your guess'), el('p', null, `At ${last(d.knob)} = ${d.start_x}, the ${o.label} is ${show(o.start)}. Drag the points, or type.`));
      const form = el('div', 'form');
      d.xs.forEach((x, i) => {
        const f = el('label', 'field', `${last(d.knob)} = ${x}`), inp = el('input');
        inp.type = 'number'; inp.min = o.lo; inp.max = o.hi; inp.step = big() ? 10 : 0.005; inp.value = show(guess[i]);
        inp.oninput = () => { const v = parseFloat(inp.value); if (Number.isFinite(v) && v >= o.lo && v <= o.hi) guess[i] = v; };
        inp.onchange = () => { inp.value = show(guess[i]); };
        inputs.push(inp); f.append(inp); form.append(f);
      });
      const wf = el('label', 'field wide', 'Why I think so (optional)'), wi = el('input');
      wi.type = 'text'; wi.maxLength = 500; wi.value = why; wi.oninput = () => { why = wi.value; }; wf.append(wi); form.append(wf);
      const lock = el('button', 'pill on', 'Lock my bet'), row = el('p');
      lock.onclick = async () => { if (await post('bets', { question: d.id, outcome: o.key, guess, why })) { delete draft[o.key]; why = ''; again = false; draw(); } };
      row.append(lock); box.append(form, row, el('p', 'note', d.sealed
        ? 'A locked bet cannot be changed. These worlds stay sealed until you reveal a bet: no chapter shows their results.'
        : 'A locked bet cannot be changed. These worlds are open: the book will say you may have seen their results.'));
    } else if (!b.revealed) {
      box.append(el('div', 'section-title', `Bet ${b.id}, locked ${b.date.slice(0, 10)}`));
      if (b.why) box.append(el('p', null, `"${b.why}"`));
      box.append(el('p', null, b.ready ? 'Every world is built. Ready?' : `${b.done} of ${b.need} runs are finished.`));
      if (b.ready) {
        const go = el('button', 'pill on', 'Reveal'), row = el('p');
        go.onclick = async () => { if (await post('bets/reveal', { id: b.id })) { p = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 0; draw(); } };
        row.append(go); box.append(row);
      } else box.append(el('p', 'note', `Still missing: ${last(d.knob)} = ${b.missing.join(', ')}. Runs are launched from A new world.`));
      if (d.sealed) box.append(el('p', 'note', 'Revealing opens these worlds: lock your other guesses (the tabs above) first.'));
    } else {
      const r = b.revealed, f2 = v => v == null ? '–' : v.toFixed(2);
      const verdict = r.score == null ? 'The seeds do not vary: there is no score.' : r.score < r.nothing ? 'You beat "nothing changes"!' : r.score === r.nothing ? 'A draw with "nothing changes".' : '"Nothing changes" beat you.';
      box.append(el('div', 'section-title', `Bet ${b.id}, revealed ${r.date.slice(0, 10)}`), el('div', 'title', verdict));
      const st = el('div', 'stats');
      for (const [a, v] of [['Your score', f2(r.score)], ['Nothing changes', f2(r.nothing)], ['A perfect guess', `≈ ${f2(r.floor)}`], ['One seed spread', r.spread == null ? '–' : shapes.number(r.spread)]]) { const x = el('div', 'stat'); x.append(el('small', null, a), el('b', null, v)); st.append(x); }
      box.append(st);
      box.append(table([last(b.knob), 'Your guess', 'Really', '± sd'], b.x.map((x, i) => [String(x), show(b.guess[i]), show(r.mean[i + 1]), r.sd[i + 1] == null ? '–' : shapes.number(r.sd[i + 1])])));
      if (b.why) box.append(el('p', null, `You wrote: "${b.why}"`));
      box.append(el('p', 'note', `A score is the mean miss, in seed spreads: lower is better.${b.worlds_open ? ' These worlds were already open when you bet.' : ''}`));
      const more = el('button', 'mini', 'Bet again'), row = el('p'), hike = el('button', 'mini', 'Hike again');
      more.onclick = () => { again = true; draw(); }; hike.onclick = () => { p = 0; };
      row.append(hike, ' ', more); box.append(row);
    }
    right.replaceChildren(box);
  }
  draw();
}
