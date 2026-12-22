/* Adopt a newborn (G2, docs/ANALYSIS.md, docs/APP.md §9.7): the room inside the nursery of The years.
 * 1. Eight cradles: babies of one birth year. Point at one, its card tells what is known at birth.
 * 2. You pick a question and adopt one.
 * 3. The race: the eight grow up side by side on posts whose height is the question's measure.
 * 4. The end: won or lost, the eight lives, and how simple strategies do over the whole run.
 * The server deals and judges: nothing about a baby's future is here before POST …/reveal. */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const W = 240, H = 130, KEY = 'lifesim.newborns';
const pct = v => `${Math.round(v * 100)} %`;
const kids = n => n === 0 ? 'first child' : `${n} older sibling${n > 1 ? 's' : ''}`;
const first = name => name.split(' ')[0];

/* your record: {question: {deal: [won 0/1, luck]}}; a deal counts once, on the first question asked: after that
 * its eight lives are known. Written as soon as the server tells, so leaving the race early changes nothing. */
const record = {
  all() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } },
  add(question, deal, won, luck) {
    const r = this.all(), q = r[question] || (r[question] = {});
    if (Object.values(r).some(x => x[deal])) return false;
    q[deal] = [won ? 1 : 0, luck]; localStorage.setItem(KEY, JSON.stringify(r)); return true;
  },
  say(question) {
    const games = Object.values(this.all()[question] || {}), n = games.length;
    if (!n) return '';
    const won = games.reduce((a, g) => a + g[0], 0), luck = games.reduce((a, g) => a + g[1], 0);
    return `Your record on this question: ${won} won of ${n}. Luck alone would win about ${luck.toFixed(1)}.`;
  },
};

function table(columns, rows) {
  const t = el('table', 'plain'), head = el('tr');
  columns.forEach(c => head.append(el('th', null, c))); t.append(head);
  for (const r of rows) { const tr = el('tr'); r.forEach((v, i) => { const td = el('td', i ? 'n' : null); td.append(v); tr.append(td); }); t.append(tr); }
  return t;
}

export async function newbornRoom(roomEl, shell) {
  const run = shell.run || '', url = `runs/${encodeURIComponent(run)}/newborns`;
  roomEl.classList.add('topic-family');
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div');
  back.onclick = shell.back;
  tt.append(el('small', null, 'The years · the nursery'), el('div', 'title', 'Adopt a newborn'));
  head.append(back, tt); roomEl.append(head);
  const ask = el('p', 'claim', 'Eight babies…'), sw = el('div', 'switch'), bar = el('div', 'barrow');
  const yearLab = el('label', null, 'Born in year '), yearOut = el('b'), yearIn = el('input'), other = el('button', 'mini', 'Other babies');
  yearIn.type = 'range'; yearIn.setAttribute('aria-label', 'Birth year');
  yearLab.append(yearOut, yearIn); bar.append(sw, yearLab, other);
  const grid = el('div', 'roomgrid'), left = el('div'), right = el('div'), below = el('div');
  const cv = el('canvas', 'board wide'); left.append(cv); grid.append(left, right);
  roomEl.append(ask, bar, grid, below);

  let d = null, question = 'rich', chosen = 0, over = null, race = null, t = 0, playing = false, busy = false, asked = 0;

  /* ---------------- the deal ---------------- */
  async function deal(year, draw) {
    const mine = ++asked;
    race = null; playing = false; over = null;
    try {
      const got = await shell.api(`${url}?year=${encodeURIComponent(year ?? '')}&draw=${draw}`);
      if (mine !== asked) return;
      d = got; chosen = 0;
    } catch (e) { if (mine === asked) { ask.textContent = e.message; bar.classList.add('hide'); grid.classList.add('hide'); } return; }
    yearIn.min = d.range[0]; yearIn.max = d.range[1]; yearIn.value = d.year; yearOut.textContent = d.year;
    switchRow(); cards();
  }
  yearIn.oninput = () => { yearOut.textContent = yearIn.value; };
  yearIn.onchange = () => deal(yearIn.value, 0);
  other.onclick = () => d && deal(d.year, d.draw + 1);
  const Q = () => d.questions.find(q => q.id === question);
  function switchRow() {
    sw.replaceChildren(...d.questions.map(q => {
      const b = el('button', q.id === question ? 'on' : null, q.label);
      b.onclick = () => { question = q.id; if (race) { race = null; playing = false; cards(); } switchRow(); };
      return b;
    }));
    ask.textContent = `${Q().ask} Adopt that baby.`;
  }

  const cardBox = el('div', 'card'), bars = el('canvas', 'board');
  let barsOn = false, shown = null;
  const now = () => over != null ? over : chosen;
  function cards() {
    right.replaceChildren(cardBox, bars, el('p', 'note', 'Each bar is one of the baby\'s seven inborn traits, from 0 to 1; the small marks are the other seven babies. '
      + 'On the left, every cradle is a baby of this year: point at one to meet it, click it to keep it here.'));
    below.replaceChildren(el('div', 'section-title', `The eight, side by side (of the ${d.n} babies of year ${d.year})`),
      table(['Baby', 'Born into', 'Family', ...d.traits.map(x => x.label), ''], d.babies.map((b, i) => {
        const go = el('button', 'mini', 'Meet'); go.onclick = () => { chosen = i; over = null; };
        return [b.name, b.fifth, kids(b.siblings), ...d.traits.map(x => b.traits[x.key].toFixed(2)), go];
      })), el('p', 'note', 'Wealth is the household\'s money and possessions per member at the end of the birth year, among everyone alive.'));
    if (!barsOn) {
      barsOn = true;
      shapes.traitBars(bars, () => d && !race && { title: d.babies[now()].name, rows: d.traits.map(x => ({ label: x.label, value: d.babies[now()].traits[x.key],
        others: d.babies.filter((_, i) => i !== now()).map(b => b.traits[x.key]) })) });
    }
    shown = null; meet();
  }
  function meet() {
    const key = `${d.year}:${d.draw}:${now()}`;
    if (shown === key) return;
    shown = key;
    const b = d.babies[now()], go = el('button', 'pill on', `Adopt ${first(b.name)}`), p = el('p');
    go.onclick = () => adopt(b.id);
    p.append(go);
    cardBox.replaceChildren(el('div', 'title', b.name), el('p', null, `A ${b.sex === 0 ? 'girl' : 'boy'} born in year ${d.year}`
      + `${b.parents.length ? ` to ${b.parents.join(' and ')}` : ''}, into ${b.fifth}: ${kids(b.siblings)}, a home of ${b.n_hh}.`), p);
  }

  /* ---------------- the adoption and the race ---------------- */
  async function adopt(pick) {
    if (busy) return;
    busy = true;
    const mine = asked, q = question;
    try {
      const r = await shell.api(`${url}/reveal`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ year: d.year, draw: d.draw, question: q, pick }) });
      if (mine !== asked || q !== question) return;
      start(r);
    } catch (e) { ask.textContent = e.message; } finally { busy = false; }
  }
  const play = el('button', 'pill', 'Pause'), yIn = el('input'), yLab = el('label'), ySay = el('span', 'readout');
  yIn.type = 'range'; yIn.min = 0; yIn.step = 1; yIn.setAttribute('aria-label', 'Year of the race');
  yLab.append(yIn);
  toy.rider(yIn, 4);
  const pbar = el('div', 'barrow'), result = el('div');
  pbar.append(play, yLab, ySay);
  play.onclick = () => { if (!race) return; if (!playing && t >= race.n - 1) t = 0; playing = !playing; play.textContent = playing ? 'Pause' : 'Play'; };
  yIn.oninput = () => { t = +yIn.value; playing = false; play.textContent = 'Play'; };

  function start(r) {
    const all = r.babies.flatMap(b => b.path).filter(v => v != null).concat(r.line == null ? [] : [r.line]);
    let lo = r.question === 'happy' ? Math.min(...all) : 0, hi = r.question === 'rich' ? 1 : Math.max(...all, r.question === 'lineage' ? 1 : 0);
    if (hi - lo < 1e-6) hi = lo + 1;
    // the last height of a life is kept on its post
    for (const b of r.babies) { let last = null; b.height = b.path.map(v => (last = v ?? last)); }
    const fresh = record.add(r.question, `${run}:${r.year}:${r.draw}`, r.won, r.luck);
    race = { ...r, lo, hi, n: r.years.length, done: false, fresh };
    t = 0; playing = true; play.textContent = 'Pause';
    yIn.max = race.n - 1; yIn.value = 0;
    const legend = `Each post carries one of the eight; its height is the ${Q().measure}${r.question === 'happy' ? ' (from the lowest to the highest seen here)' : ''}. `
      + `The peg's colour is its happiness that year (blue under ${toy.happyCuts()[0]}, coral from ${toy.happyCuts()[3]}); a grave replaces it at its death. Yours has the ring and the coral flag; a gold flag marks the winners. `
      + (r.question === 'rich' ? 'The dashed line is the richest fifth of people their age; the race stops at 50.'
        : r.question === 'happy' ? 'The dashed line is the middle of all the babies born that year, over whole lives.' : 'A post keeps growing after a death: the family goes on.');
    result.replaceChildren();
    right.replaceChildren(pbar, result, el('p', 'note', legend));
    below.replaceChildren();
    ask.textContent = `${Q().ask} You adopted ${race.babies.find(b => b.id === r.pick).name}.`;
  }
  function finish() {
    race.done = true;
    const again = el('button', 'pill on', 'Other babies'), p = el('p');
    again.onclick = () => deal(d.year, d.draw + 1); p.append(again);
    result.replaceChildren(el('div', 'title', race.won ? 'You won!' : 'You lost.'), el('p', 'claim', race.say.replace(/^You (won!|lost\.) /, '')),
      el('p', null, record.say(race.question) + (race.fresh ? '' : ' (These eight were already played: this time does not count.)')), p);
    const life = b => { const a = el('button', 'mini', 'Their life'); a.onclick = () => shell.go('people', { open: 'person:' + b.id, year: String(Math.min(d.last, race.year + 1)) }); return a; };
    const order = [...race.babies].sort((a, b) => (b.won - a.won) || ((b.value ?? -1) - (a.value ?? -1)));
    below.replaceChildren(el('div', 'section-title', 'The eight lives'),
      table(['Baby', 'Result', '', 'How it went', ''], order.map(b => [b.name + (b.id === race.pick ? ' (yours)' : ''), b.won ? 'wins' : '', b.says, b.life, life(b)])),
      el('div', 'section-title', 'Could a simple rule have known?'),
      table(['Strategy', 'Wins'], race.strategies.map(x => [x.label, pct(x.score)])), el('p', 'note', race.note));
  }

  /* ---------------- the canvas: the nursery, then the race ---------------- */
  const spot = i => ({ x: 39 + (i % 4) * 54, y: i < 4 ? 62 : 108 });
  toy.stage(cv, { w: W, h: H,
    onClick() { if (!race && over != null) { chosen = over; } },
    onFrame(s, dt) {
      const c = s.ctx, k = toy.tokens();
      c.clearRect(0, 0, W, H);
      if (!d) { toy.label(c, ask.textContent, W / 2, H / 2, { align: 'center', color: k.inkMuted }); return; }
      if (race) return drawRace(s, c, k, dt);
      /* the floor, a wall, eight cradles; the one under the hand rocks and rises */
      c.fillStyle = k.wall; c.fillRect(0, 0, W, 34); c.fillStyle = k.wallShade; c.fillRect(0, 34, W, H - 34); c.fillStyle = k.wood; c.fillRect(0, 33, W, 1.2);
      toy.label(c, `The nursery, year ${d.year}`, 8, 14, { size: 6, weight: 600, color: k.ink });
      const m = s.mouse; let hit = null;
      d.babies.forEach((b, i) => { const p = spot(i); if (m && Math.abs(m.x - p.x) < 24 && m.y > p.y - 24 && m.y < p.y + 13) hit = i; });
      if (hit !== over) over = hit;
      cv.style.cursor = over != null ? 'pointer' : '';
      d.babies.forEach((b, i) => {
        const p = spot(i), hot = i === now();
        if (hot) toy.ring(c, p.x, p.y + 1, 19, { ry: 6, selected: i === chosen });
        toy.cradle(c, p.x, p.y, { k: 2.2, rock: s.reduced ? 0 : Math.sin(s.t * (hot ? 4 : 1.3) + i) * (hot ? 0.13 : 0.05), lift: hot && !s.reduced ? 1.5 : 0 });
        toy.label(c, b.name, p.x, p.y + 11, { size: 4.2, weight: hot ? 600 : 500, color: hot ? k.ink : k.inkSoft, align: 'center' });
      });
      meet();
    } });

  function drawRace(s, c, k, dt) {
    const base = 112, tall = 70;
    if (playing) {
      t = s.reduced ? race.n - 1 : Math.min(race.n - 1, t + dt * d.years_per_second);
      yIn.value = Math.round(t);
      if (t >= race.n - 1) { playing = false; play.textContent = 'Play again'; }
    }
    if (t >= race.n - 1 && !race.done) finish();
    const i0 = Math.floor(t), i1 = Math.min(race.n - 1, i0 + 1), f = t - i0, end = t >= race.n - 1;
    const Y = v => 6 + tall * (v - race.lo) / (race.hi - race.lo);
    toy.ellipse(c, W / 2, base + 4, W * 0.5, 15, k.grass);
    toy.label(c, `Year ${race.years[i0]}`, 8, 12, { size: 6, weight: 600, color: k.ink });
    if (race.line != null) {
      const y = base - Y(race.line);
      c.strokeStyle = k.coral; c.lineWidth = 0.6; c.setLineDash([2.5, 2]); c.beginPath(); c.moveTo(8, y); c.lineTo(W - 8, y); c.stroke(); c.setLineDash([]);
      toy.label(c, race.question === 'rich' ? '- - the richest fifth of their age' : '- - half the babies of their year', W - 8, 8, { size: 4.2, color: k.inkSoft, align: 'right' });
    }
    race.babies.forEach((b, j) => {
      const x = 26 + j * 27, v0 = b.height[i0], v1 = b.height[i1] ?? v0, v = v0 == null ? race.lo : v0 + (v1 - v0) * f, h = Y(v), mine = b.id === race.pick;
      toy.post(c, x, base, h, { w: 9 });
      const top = base - h, age = b.age[i0], alive = age != null, K = 3;
      if (alive) toy.peg(c, x, top, { k: K, color: toy.happyColor(b.H[i0] ?? 0.5), slump: Math.max(0, Math.min(1, (0.55 - (b.H[i0] ?? 0.55)) / 0.35)),
        child: age < 18, old: age >= 60, sex: d.babies[j].sex === 0 ? 1 : 0, lift: s.reduced ? 0 : end && b.won ? toy.hop(s.t * 0.6, j, 2) : toy.bob(s.t, j, 0.3) });
      else toy.grave(c, x, top, 1.7);
      if (mine) toy.followMark(c, x, top, { t: s.t });
      if (end && b.won) toy.flag(c, x - 4, top, k.money, { k: 1.5, t: s.reduced ? null : s.t });
      toy.label(c, first(b.name), x, base + 7, { size: 4.4, weight: mine ? 600 : 500, color: mine ? k.ink : k.inkSoft, align: 'center' });
      const raw = b.path[i0];
      if (raw != null) toy.label(c, race.question === 'lineage' ? String(raw) : raw.toFixed(2), x, base + 12, { size: 3.8, color: k.inkSoft, align: 'center' });
    });
    const said = `${race.years[i0] - race.year} years after their birth`;
    if (ySay.textContent !== said) ySay.textContent = said;
  }

  await deal(shell.year, 0);
}
