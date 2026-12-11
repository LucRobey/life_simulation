/* The atlas (B9, docs/APP.md §9.5): the room inside the telescope of A new world. One number of the runs along
 * one knob (M15, a line) or over two (M16, a map), a world per value; a click picks a world, whose card lets you walk into it. The server does the math. */
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const last = key => key.split('.').pop();
const say = (m, sd) => m == null ? '–' : shapes.number(m) + (sd == null ? '' : ` ± ${shapes.number(sd)}`);

/** plant({years, n0, set}) opens the launch form filled in with a world that does not exist yet. */
export async function atlasRoom(roomEl, shell, plant) {
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div'), title = el('div', 'title', 'The atlas');
  back.onclick = shell.back;
  tt.append(el('small', null, 'A new world · the telescope'), title); head.append(back, tt);
  const claim = el('p', 'claim', 'Looking over the sea…'), sw = el('div', 'switch'), bar = el('div', 'barrow'), grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  const pickExp = el('select'), pickOut = el('select'), line = el('canvas', 'board'), map = el('canvas', 'board'), key = el('p', 'note');
  pickExp.setAttribute('aria-label', 'The experiment'); pickOut.setAttribute('aria-label', 'Another number');
  line.setAttribute('role', 'img'); map.setAttribute('role', 'img');
  bar.append(pickExp, pickOut); left.append(line, map, key); grid.append(left, right);
  roomEl.append(head, claim, sw, bar, grid);

  let d = null, k = 0, asked = 0;
  const isMap = () => d && d.kind === 'map', places = () => isMap() ? d.cells : d.points;
  const build = p => plant({ years: d.years, n0: d.n0, set: { [d.knobs[0]]: p.x, [d.knobs[1]]: p.y } });
  const pick = i => { if (places()[i].missing) return build(places()[i]); k = i; card(); };
  shapes.mapBoard(map, () => isMap() && { title: d.label, topic: d.topic, xs: d.xs, ys: d.ys, xlabel: d.knobs[0], ylabel: d.knobs[1], cells: d.cells, selected: k }, { onPick: pick });
  shapes.atlasBoard(line, () => d && !isMap() && { title: d.label, topic: d.topic, xlabel: last(d.knob), points: d.points, selected: k, tips: d.tips }, { onPick: pick });
  const mine = () => places().findIndex(p => p.seeds.some(s => s.run === shell.run));

  async function load(experiment, outcome) {
    const me = ++asked, was = d && d.experiment, s = new URLSearchParams(Object.entries({ experiment, outcome }).filter(([, v]) => v));
    try { const got = await shell.api(`atlas?${s}`); if (me !== asked) return; d = got; } catch (e) { if (me === asked) claim.textContent = e.message; return; }
    if (d.experiment !== was) k = mine() >= 0 ? mine() : Math.max(0, places().findIndex(p => p.default && !p.missing));
    draw();
  }
  pickExp.onchange = () => load(pickExp.value, d.outcome);
  pickOut.onchange = () => pickOut.value && load(d.experiment, pickOut.value);

  function draw() {
    const P = places(), name = isMap() ? d.knobs.map(last).join(' and ') : last(d.knob), cv = isMap() ? map : line;
    title.textContent = `The atlas: ${isMap() ? d.knobs.join(' × ') : d.knob}`;
    line.classList.toggle('hide', isMap()); map.classList.toggle('hide', !isMap());
    claim.textContent = isMap() ? mapSays() : d.span == null ? `${d.label}, in ${P.length} worlds that differ only by ${name}. There are too few seeds, or they vary too little, to tell the knob from luck.`
      : `From ${name} = ${P[0].x} to ${P[P.length - 1].x}, the worlds' means spread over ${d.span.toFixed(1)} seed spreads. Luck alone would give about ${d.luck.toFixed(1)}.`;
    cv.setAttribute('aria-label', `${d.label} ${isMap() ? 'over' : 'along'} ${name}; the same numbers are in the table`);
    const options = (sel, list, now) => sel.replaceChildren(...list.map(([v, text]) => { const o = el('option', null, text); o.value = v; o.selected = v === now; return o; }));
    const heads = d.outcomes.slice(0, 4), more = d.outcomes.slice(4);
    sw.replaceChildren(...heads.map(o => { const b = el('button', o.key === d.outcome ? 'on' : null, o.label); b.onclick = () => load(d.experiment, o.key); return b; }));
    options(pickExp, d.experiments.map(e => [e.id, e.label]), d.experiment); pickExp.classList.toggle('hide', d.experiments.length < 2);
    options(pickOut, [['', 'Another number…'], ...more.map(o => [o.key, o.label])], more.some(o => o.key === d.outcome) ? d.outcome : '');
    pickOut.classList.toggle('hide', !more.length);
    key.textContent = (isMap() ? 'Each cell is a world, its number the mean of its seeds; darker is higher. Bold: the default values.' + (P.some(p => p.missing) ? ' +: no such world yet, click to build it.' : '')
      : 'Thick line: the mean of each world. Band: one standard deviation over its seeds. Small dots: the seeds.')
      + (P.some(p => p.few && p.n) ? ` Hatched: fewer than ${d.min_seeds} seeds, too few to trust.` : '')
      + (P.some(p => p.sealed) ? ' Sealed: a bet of The next bet hides it.' : '')
      + ((d.tips || []).length ? ` Shaded: a tipping point (a step far above the seeds' spread), ${d.tips.map(([a, b]) => `${a} to ${b}`).join(', ')}.` : '')
      + (d.spread == null ? '' : ` One seed spread = ${shapes.number(d.spread)}.`);
    card();
  }

  /* the claim of a map: what each knob does alone, then together */
  function mapSays() {
    const n = d.cells.filter(p => !p.missing).length, [a, b] = d.knobs.map(last);
    if (d.twist == null) return `${d.label} in ${n} worlds that differ by ${a} and ${b}. The map has holes, too few seeds, or seeds that vary too little, to say how the two act together.`;
    return `Averaged over the other knob, ${a} moves the worlds' means by ${d.alone[0].toFixed(1)} seed spreads and ${b} by ${d.alone[1].toFixed(1)}. `
      + `The twist, what one knob's effect owes to the other, is ${d.twist.toFixed(2)}; luck alone would give about ${d.luck.toFixed(2)}.`;
  }

  /* the map again, as a table: one row per value of the second knob, the highest on top as on the board */
  function mapTable() {
    const t = el('table', 'plain'), hr = el('tr'), [a, b] = d.knobs.map(last), n = d.xs.length;
    [`${b} ↓ · ${a} →`, ...d.xs].forEach(x => hr.append(el('th', null, String(x)))); t.append(hr);
    for (let j = d.ys.length - 1; j >= 0; j--) {
      const tr = el('tr'); tr.append(el('td', null, String(d.ys[j])));
      d.xs.forEach((x, i) => {
        const at = j * n + i, q = d.cells[at], td = el('td', 'n'), btn = el('button', at === k ? 'pill on' : 'pill', q.missing ? '+' : q.sealed ? 'sealed' : shapes.number(q.mean));
        btn.setAttribute('aria-label', `${a} = ${q.x}, ${b} = ${q.y}: ${q.missing ? 'build this world' : q.sealed ? 'sealed' : say(q.mean, q.sd)}`);
        btn.setAttribute('aria-pressed', String(at === k)); btn.dataset.cell = at;
        btn.onclick = () => { pick(at); const again = right.querySelector(`button[data-cell="${at}"]`); if (again) again.focus(); };
        td.append(btn); if (q.sd != null) td.append(el('br'), el('small', null, `± ${shapes.number(q.sd)}`)); tr.append(td);
      });
      t.append(tr);
    }
    return t;
  }

  function card() {
    const p = places()[k], name = isMap() ? null : last(d.knob), box = el('div', 'card');
    const what = isMap() ? `${last(d.knobs[0])} = ${p.x}, ${last(d.knobs[1])} = ${p.y}` : `${name} = ${p.x}`;
    box.append(el('div', 'section-title', p.missing ? 'No such world yet' : p.default ? 'The default world' : 'The world you picked'), el('div', 'title', what));
    if (p.missing) { const b = el('button', 'pill on', 'Build this world'); b.onclick = () => build(p); box.append(b); }
    else if (p.sealed) box.append(el('p', null, 'This world is sealed: it holds the answer to a bet. Reveal it in The next bet.'));
    else {
      const st = el('div', 'stats');
      for (const h of p.headline) { const x = el('div', 'stat'); x.append(el('small', null, h.label), el('b', null, say(h.mean, h.sd))); st.append(x); }
      box.append(st);
      const row = el('p');
      if (k === mine()) row.append(el('span', 'chip on', 'the world you are in'), ' ');
      else if (p.typical && p.n) { const b = el('button', 'pill on', 'Enter this world'); b.onclick = () => shell.useRun(p.typical); row.append(b, ' '); }
      if (p.typical && p.n) { const y = el('button', 'pill', 'Watch its years →'); y.onclick = () => shell.go('years', { run: p.typical }); row.append(y); }
      box.append(row);
    }
    if (isMap()) { right.replaceChildren(box, el('div', 'section-title', `${d.label}, ± one standard deviation over the seeds`), mapTable()); return; }
    const t = el('table', 'plain'), hr = el('tr');
    [name, d.label, 'Seeds'].forEach(x => hr.append(el('th', null, x))); t.append(hr);
    d.points.forEach((q, i) => {
      const tr = el('tr'), td = el('td'), b = el('button', i === k ? 'pill on' : 'pill', String(q.x));
      b.setAttribute('aria-pressed', String(i === k));
      b.onclick = () => { pick(i); right.querySelectorAll('button[aria-pressed]')[i].focus(); };
      td.append(b); tr.append(td, el('td', 'n', q.sealed ? 'sealed' : say(q.mean, q.sd)), el('td', 'n', String(q.n))); t.append(tr);
    });
    right.replaceChildren(box, el('div', 'section-title', 'All its worlds'), t);
  }
  await load();
}
