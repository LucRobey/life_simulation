/* Which knobs matter (T9, docs/APP.md §9.11, M17): the room of the lever rack at the meadow's edge. Each knob of the screen
 * at half and double its default, against the default world: one lever per knob, ranked by how far it moves a headline
 * number, in seed spreads. A click on a lever shows that knob's three worlds as an Atlas line, and lets you walk into one.
 * The server does the math (GET /api/screen, GET /api/atlas). */
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const fmt = shapes.number, last = key => key.split('.').pop();
const signed = v => v == null ? '–' : (v > 0 ? '+' : '') + fmt(v);

export async function leversRoom(roomEl, o, shell) {
  const d = await shell.api('screen');
  roomEl.classList.add('topic-family');
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the meadow'), tt = el('div');
  back.onclick = shell.back;
  tt.append(el('small', null, 'The rules · the lever rack'), el('div', 'title', 'Which knobs matter'));
  head.append(back, tt);
  const claim = el('p', 'claim'), sw = el('div', 'switch'), grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  const board = el('canvas', 'board levers'), key = el('p', 'note'), all = el('div');
  board.setAttribute('role', 'img');
  left.append(board, key); grid.append(left, right);
  roomEl.append(head, claim, sw, grid, all);

  let out = d.outcomes[0].key, k = 0, line = null, asked = 0;
  const run = d.knobs.filter(r => !r.missing).length, n = d.knobs.length;
  /* the board ranks the knobs by the number it shows (the table keeps the server's rank over every number); placebo last */
  const size = i => { const E = (d.knobs[i].cells[out] || {}).E; return E == null ? -1 : Math.abs(E); };
  const order = () => d.knobs.map((_, i) => i).sort((a, b) => (d.knobs[a].placebo - d.knobs[b].placebo) || (size(b) - size(a)) || (a - b));
  const rows = () => order().map(i => d.knobs[i]).map(r => { const c = r.cells[out] || {};
    return { label: r.key + (r.placebo ? ' (placebo)' : ''), E: c.E, luck: c.luckE, beyond: c.beyond, bent: c.bent, few: r.few,
             missing: r.missing, placebo: r.placebo, range: `${fmt(r.lo)}\u00a0→\u00a0${fmt(r.hi)}` }; });
  const label = () => d.outcomes.find(x => x.key === out);
  shapes.leverBoard(board, () => ({ title: `${label().label}: what halving and doubling each knob does`, topic: label().topic, k: d.beyond,
                                     rows: rows(), selected: order().indexOf(k) }), { onPick: i => { k = order()[i]; side(); table(); } });
  const lineCv = el('canvas', 'board');
  lineCv.setAttribute('role', 'img');
  shapes.atlasBoard(lineCv, () => line && { title: line.label, topic: line.topic, xlabel: last(line.knob), points: line.points,
                                              selected: line.points.findIndex(p => p.default) }, {});

  function draw() {
    const top = order().map(i => d.knobs[i]).filter(r => (r.cells[out] || {}).beyond && !r.placebo);
    claim.textContent = `Each knob at half and double its default, ${fmt(d.years)} years, against the default world: `
      + `${run} of ${n} knobs screened. For ${label().label.toLowerCase()}, ${top.length ? top.length + ' move it beyond luck, the most ' + top.slice(0, 3).map(r => last(r.key)).join(', ') : 'none moves it beyond luck'}.`;
    sw.replaceChildren(...d.outcomes.map(x => { const b = el('button', x.key === out ? 'on' : null, x.label); b.onclick = () => { out = x.key; draw(); }; return b; }));
    board.setAttribute('aria-label', `${label().label}: one lever per knob; the same numbers are in the table below`);
    key.textContent = `A lever leans from the middle by how far the number moved between half and double the knob, in seed spreads `
      + `(one seed spread of ${label().label.toLowerCase()} = ${fmt(d.spread[out])}). Grey zone: what luck alone reaches (${fmt(d.beyond)} sd). `
      + `Coloured knob: beyond luck; stone: within it. Small arc: the response bends (the default world is not halfway). `
      + `Hatched: fewer than ${d.min_seeds} seeds. +: a world not run yet. The placebo is read by no rule: it must not move.`;
    side(); table();
  }

  /* the picked knob: its numbers, and its three worlds as an Atlas line */
  async function side() {
    const r = d.knobs[k], c = r.cells[out] || {}, box = el('div', 'card'), me = ++asked;
    box.append(el('div', 'section-title', r.placebo ? 'The placebo' : 'The knob you picked'), el('div', 'title', r.key));
    const st = el('div', 'stats');
    for (const [l, v] of [['Values', `${fmt(r.lo)} · ${fmt(r.x0)} · ${fmt(r.hi)}`], ['Effect E', signed(c.E)], ['Bend B', signed(c.B)],
                          ['Luck alone (E)', c.luckE == null ? '–' : `± ${fmt(d.beyond * c.luckE)}`]]) {
      const x = el('div', 'stat'); x.append(el('small', null, l), el('b', null, v)); st.append(x);
    }
    box.append(st);
    if (r.missing) box.append(el('p', 'note', 'A world of this knob is not run yet: python analysis/screen.py plan lists the runs to make.'));
    else box.append(el('p', null, c.E == null ? 'Too few seeds to say.' : `${c.beyond ? 'Beyond luck' : 'Within luck'}${c.bent ? ', and the response bends' : ''}.`));
    right.replaceChildren(box);
    if (!r.experiment) { line = null; return; }
    try { const got = await shell.api(`atlas?${new URLSearchParams({ experiment: r.experiment, outcome: out })}`); if (me !== asked) return; line = got; }
    catch (e) { if (me === asked) right.append(el('p', 'note', e.message)); return; }
    const ws = el('p');
    line.points.forEach(p => { if (!p.typical || !p.n) return;
      const b = el('button', 'pill', `Enter ${last(line.knob)} = ${fmt(p.x)}`); b.onclick = () => shell.useRun(p.typical); ws.append(b, ' '); });
    right.append(el('div', 'section-title', 'Its worlds, as in the atlas'), lineCv, ws);
  }

  /* every number, as a plain table */
  function table() {
    const t = el('table', 'plain'), hr = el('tr');
    ['Knob', 'Half → double', ...d.outcomes.map(x => x.label)].forEach(x => hr.append(el('th', null, x))); t.append(hr);
    d.knobs.forEach((r, i) => {
      const tr = el('tr'), td = el('td'), b = el('button', i === k ? 'pill on' : 'pill', r.key + (r.placebo ? ' (placebo)' : ''));
      b.onclick = () => { k = i; side(); table(); };
      td.append(b); tr.append(td, el('td', 'n', `${fmt(r.lo)}\u00a0→\u00a0${fmt(r.hi)}`));
      for (const x of d.outcomes) { const c = r.cells[x.key] || {};
        tr.append(el('td', 'n', r.missing ? '+' : c.E == null ? '–' : signed(c.E) + (c.beyond ? ' ●' : '') + (c.bent ? ' ⌒' : ''))); }
      t.append(tr);
    });
    all.replaceChildren(el('div', 'section-title', 'Every knob: the effect E in seed spreads (● beyond luck, ⌒ bent)'), t);
  }
  draw();
}
