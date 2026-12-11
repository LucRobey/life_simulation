/* The atlas (B9, docs/APP.md §9.5, M15): the room inside the telescope of A new world. One number of the runs along
 * one knob, a world per value; a click picks a world, whose card lets you walk into it. The server does the math. */
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const last = key => key.split('.').pop();
const say = (m, sd) => m == null ? '–' : shapes.number(m) + (sd == null ? '' : ` ± ${shapes.number(sd)}`);

export async function atlasRoom(roomEl, shell) {
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div'), title = el('div', 'title', 'The atlas');
  back.onclick = shell.back;
  tt.append(el('small', null, 'A new world · the telescope'), title); head.append(back, tt);
  const claim = el('p', 'claim', 'Looking over the sea…'), sw = el('div', 'switch'), bar = el('div', 'barrow'), grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  const pickExp = el('select'), pickOut = el('select'), cv = el('canvas', 'board'), key = el('p', 'note');
  pickExp.setAttribute('aria-label', 'The experiment'); pickOut.setAttribute('aria-label', 'Another number');
  cv.setAttribute('role', 'img');
  bar.append(pickExp, pickOut); left.append(cv, key); grid.append(left, right);
  roomEl.append(head, claim, sw, bar, grid);

  let d = null, k = 0, asked = 0;
  const pick = i => { k = i; card(); };
  shapes.atlasBoard(cv, () => d && { title: d.label, topic: d.topic, xlabel: last(d.knob), points: d.points, selected: k, tips: d.tips }, { onPick: pick });
  const mine = () => d.points.findIndex(p => p.seeds.some(s => s.run === shell.run));

  async function load(experiment, outcome) {
    const me = ++asked, was = d && d.experiment, s = new URLSearchParams(Object.entries({ experiment, outcome }).filter(([, v]) => v));
    try { const got = await shell.api(`atlas?${s}`); if (me !== asked) return; d = got; } catch (e) { if (me === asked) claim.textContent = e.message; return; }
    if (d.experiment !== was) k = Math.max(0, mine());
    draw();
  }
  pickExp.onchange = () => load(pickExp.value, d.outcome);
  pickOut.onchange = () => pickOut.value && load(d.experiment, pickOut.value);

  function draw() {
    const P = d.points, name = last(d.knob);
    title.textContent = `The atlas: ${d.knob}`;
    claim.textContent = d.span == null ? `${d.label}, in ${P.length} worlds that differ only by ${name}. There are too few seeds, or they vary too little, to tell the knob from luck.`
      : `From ${name} = ${P[0].x} to ${P[P.length - 1].x}, the worlds' means spread over ${d.span.toFixed(1)} seed spreads. Luck alone would give about ${d.luck.toFixed(1)}.`;
    cv.setAttribute('aria-label', `${d.label} along ${name}; the same numbers are in the table`);
    const options = (sel, list, now) => sel.replaceChildren(...list.map(([v, text]) => { const o = el('option', null, text); o.value = v; o.selected = v === now; return o; }));
    const heads = d.outcomes.slice(0, 4), more = d.outcomes.slice(4);
    sw.replaceChildren(...heads.map(o => { const b = el('button', o.key === d.outcome ? 'on' : null, o.label); b.onclick = () => load(d.experiment, o.key); return b; }));
    options(pickExp, d.experiments.map(e => [e.id, e.label]), d.experiment); pickExp.classList.toggle('hide', d.experiments.length < 2);
    options(pickOut, [['', 'Another number…'], ...more.map(o => [o.key, o.label])], more.some(o => o.key === d.outcome) ? d.outcome : '');
    pickOut.classList.toggle('hide', !more.length);
    key.textContent = 'Thick line: the mean of each world. Band: one standard deviation over its seeds. Small dots: the seeds.'
      + (P.some(p => p.few && p.n) ? ` Hatched: fewer than ${d.min_seeds} seeds, too few to trust.` : '')
      + (P.some(p => p.sealed) ? ' Sealed: a bet of The next bet hides it.' : '')
      + (d.tips.length ? ` Shaded: a tipping point (a step far above the seeds' spread), ${d.tips.map(([a, b]) => `${a} to ${b}`).join(', ')}.` : '')
      + (d.spread == null ? '' : ` One seed spread = ${shapes.number(d.spread)}.`);
    card();
  }

  function card() {
    const p = d.points[k], name = last(d.knob), box = el('div', 'card');
    box.append(el('div', 'section-title', p.default ? 'The default world' : 'The world you picked'), el('div', 'title', `${name} = ${p.x}`));
    if (p.sealed) box.append(el('p', null, 'This world is sealed: it holds the answer to a bet. Reveal it in The next bet.'));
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
