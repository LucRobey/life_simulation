/* The test tube (T6, docs/MODEL.md C8, docs/APP.md §9.10): the room of the little house under its
 * glass bell at the meadow's edge. Left: you build the family (adults, children, traits, money) with
 * normal sliders. Right: the real engine's days, played one after the other: the pegs live in the
 * house (colour = happiness, leaning = unhappy, bread bubble = short of food, moon bubble = worn
 * out), a worker of the day carries logs at the woodpile, and four boards fill day by day.
 * Nothing here computes the model: the days come from POST /api/testtube. */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const fmt = shapes.number;
const W = 240, H = 130;

/** A normal range input over [lo, hi] (step for whole numbers), with a rider peg. */
function knob(label, value, lo, hi, step, onchange) {
  const lab = el('label', null, label), i = el('input');
  i.type = 'range'; i.min = lo; i.max = hi; i.step = step; i.value = value;
  const show = v => ` ${step >= 1 ? String(Math.round(v)) : fmt(v)}`;
  const out = el('b', null, show(+value));
  i.addEventListener('input', () => { out.textContent = show(+i.value); onchange(+i.value); });
  lab.append(out, i);
  return lab;
}

function names(members) {
  let kid = 0;
  return Object.fromEntries(members.map(m => [m.id, m.role === 'adult' ? (m.sex === 0 ? 'Mother' : 'Father')
    : m.role === 'born' ? `Baby ${++kid}` : `Child ${++kid}`]));
}

export async function tubeRoom(roomEl, o, shell) {
  const q = `run=${encodeURIComponent(shell.run || '')}&year=${encodeURIComponent(shell.year ?? '')}`;
  const def = await shell.api(`testtube?${q}`);
  roomEl.classList.add('topic-body');
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the meadow'), tt = el('div');
  back.onclick = shell.back;
  tt.append(el('small', null, 'The rules · one household alone'), el('div', 'title', 'The test tube'));
  head.append(back, tt); roomEl.append(head);
  roomEl.append(el('p', 'claim', 'Build a family. The real engine runs it alone, every rule of the model unchanged except the love market '
    + '(there is nobody to meet), at this world\'s food price. Then watch its days.'));

  const grid = el('div', 'roomgrid'), left = el('div'), right = el('div');
  grid.append(left, right); roomEl.append(grid);

  /* ---------------- the family builder ---------------- */
  const fresh = () => JSON.parse(JSON.stringify({ adults: def.adults, kids: def.kids, money: def.money, K: def.K, years: def.years,
    seed: def.seed, N_market: def.N_market }));
  let fam = fresh();
  const builder = el('div');
  left.append(builder);
  function build() {
    builder.replaceChildren();
    builder.append(el('div', 'section-title', 'The adults'));
    fam.adults.forEach((a, k) => {
      const card = el('div', 'card');
      card.append(el('div', 'title', fam.adults.length === 2 ? (a.sex === 0 ? 'Mother' : 'Father') : (a.sex === 0 ? 'A woman alone' : 'A man alone')));
      const row1 = el('div', 'knobs');
      row1.append(knob('age', a.age, def.adult_age, 90, 1, v => { a.age = v; }), knob('skill S', a.S, 0, 1, 0.01, v => { a.S = v; }),
        knob('diploma E', a.E, 0, 2, 1, v => { a.E = v; }));
      card.append(row1);
      for (let j = 0; j < def.traits.length; j += 4) {
        const row = el('div', 'knobs');
        for (const tr of def.traits.slice(j, j + 4)) row.append(knob(tr.label, a.traits[tr.key], 0, 1, 0.01, v => { a.traits[tr.key] = v; }));
        card.append(row);
      }
      if (fam.adults.length === 2) { const rm = el('button', 'mini', 'Take this adult out'); rm.onclick = () => { fam.adults.splice(k, 1); build(); }; card.append(rm); }
      builder.append(card);
    });
    if (fam.adults.length === 1) {
      const add = el('button', 'mini', 'Add a partner');
      add.onclick = () => { const a = fam.adults[0]; fam.adults.push({ ...JSON.parse(JSON.stringify(a)), sex: 1 - a.sex, age: a.age + 2 }); fam.adults.sort((x, y) => x.sex - y.sex); build(); };
      builder.append(el('p')).append(add);
    }
    builder.append(el('div', 'section-title', 'The children'));
    const kids = el('div', 'card');
    if (!fam.kids.length) kids.append(el('p', 'note', 'No child yet. A couple may decide to have one in the tube (the births rule, A12).'));
    fam.kids.forEach((c, k) => {
      const row = el('div', 'knobs');
      row.append(knob(`child ${k + 1}: age`, c.age, 0, def.adult_age - 1, 1, v => { c.age = v; }));
      const rm = el('button', 'mini', 'Take out'); rm.onclick = () => { fam.kids.splice(k, 1); build(); };
      row.append(rm); kids.append(row);
    });
    if (fam.kids.length < def.kids_max) {
      const add = el('button', 'mini', 'Add a child');
      add.onclick = () => { fam.kids.push({ sex: fam.kids.length % 2, age: 6 }); build(); };
      kids.append(add);
    }
    builder.append(kids);
    builder.append(el('div', 'section-title', 'The household and its world'));
    const hh = el('div', 'card'), r1 = el('div', 'knobs'), r2 = el('div', 'knobs');
    r1.append(knob('money', fam.money, 0, 2000, 1, v => { fam.money = v; }), knob('possessions', fam.K, 0, 10000, 10, v => { fam.K = v; }));
    r2.append(knob('years', fam.years, 0.5, def.years_max, 0.5, v => { fam.years = v; }),
      knob('people in the world (sets the food price)', fam.N_market, 1, Math.max(5000, def.N_market * 2), 1, v => { fam.N_market = v; }));
    hh.append(r1, r2, el('p', 'note', `Year ${def.year} of this run: ${def.N_market.toLocaleString('en')} people, food at ${fmt(def.p_food)} a day `
      + `(base price ${fmt(def.p0)}${def.eta ? `, η = ${fmt(def.eta)}` : ', fixed: η = 0'}). The tube freezes the market's population, so the price stays the same all along.`));
    builder.append(hh);
    const go = el('button', 'pill', 'Run the tube'), luck = el('button', 'mini', 'Another day of luck'), reset = el('button', 'mini', "Back to the run's household");
    go.onclick = () => run();
    luck.onclick = () => { fam.seed += 1; run(); };
    reset.onclick = () => { fam = fresh(); build(); run(); };
    const p = el('p'); p.append(go, ' ', luck, ' ', reset); builder.append(p);
    builder.append(el('p', 'note', `The defaults are the run's typical household in year ${def.year}: the median of each value over the people of working age (MODEL.md C7). Same family and seed, same days.`));
  }
  build();

  /* ---------------- the house, the play bar, the boards ---------------- */
  const stageCv = el('canvas', 'board wide'); right.append(stageCv);
  const bar = el('div', 'barrow'), play = el('button', 'pill', 'Pause'), dayIn = el('input'), sayDay = el('span', 'readout');
  dayIn.type = 'range'; dayIn.min = 0; dayIn.max = 1; dayIn.value = 0; dayIn.setAttribute('aria-label', 'Day');
  const dayLab = el('label'); dayLab.append(dayIn);
  bar.append(play, dayLab, sayDay); right.append(bar);
  toy.rider(dayIn, 4);
  const status = el('p', 'claim'), story = el('p', 'note');
  right.append(status);
  const boards = el('div', 'roomgrid'); right.append(boards);
  right.append(story, el('p', 'note', `How to read the house: each peg is a member, coloured by happiness H (blue under ${toy.happyCuts()[0]}, coral from ${toy.happyCuts()[3]}) `
    + 'and leaning when unhappy; a bread bubble means hunger after eating above 0.1 (pale and pulsing: starving); a moon bubble means '
    + 'fatigue above 0.8; a peg in the yard with a log worked that day. Bread on the table = food bought per member that day. '
    + 'A grave in the yard is someone who died. The boards: one line per member, from light (first) to dark (last); money is the household\'s.'));

  let days = null, day = 0, playing = true, who = {};
  const asking = { n: 0 };
  async function run() {
    const mine = ++asking.n;
    status.textContent = 'The tube is running…'; days = null;
    try {
      const d = await shell.api(`testtube?${q}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(fam) });
      if (mine !== asking.n) return;
      days = d; day = 0; playing = true; play.textContent = 'Pause'; who = names(d.members);
      dayIn.max = Math.max(1, d.days - 1); dayIn.value = 0;
      const price = d.price[0];
      status.textContent = `${d.days.toLocaleString('en')} days computed by the engine in ${fmt(d.runtime_s)} s (seed ${d.seed}), food at ${fmt(price)} a day.`
        + (d.stopped ? ` The tube stopped early: ${d.stopped}.` : '');
    } catch (e) { if (mine === asking.n) status.textContent = e.message; }
  }
  play.onclick = () => { playing = !playing; play.textContent = playing ? 'Pause' : 'Play'; };
  dayIn.addEventListener('input', () => { day = +dayIn.value; playing = false; play.textContent = 'Play'; });

  /* each board: one line per member (or the household), drawn up to today */
  const upto = (arr, n) => arr.map((v, i) => i <= n ? v : null);
  const BOARDS = [
    { key: 'h', ylabel: 'hunger after eating h', topic: 'body', ymax: 1 },
    { key: 'F', ylabel: 'fatigue F', topic: 'body', ymax: 1 },
    { key: 'm', ylabel: 'money of the household', topic: 'money', hh: true },
    { key: 'H', ylabel: 'happiness H', topic: 'mind', ymax: 1 },
  ];
  for (const b of BOARDS) {
    const cv = el('canvas', 'board'), box = el('div'); box.append(cv); boards.append(box);
    shapes.curveBoard(cv, () => {
      if (!days) return null;
      const x = Array.from({ length: days.days }, (_, i) => i), n = Math.floor(day);
      const series = b.hh ? [{ label: 'money', y: upto(days.hh.m, n) }]
        : days.members.map((m, k) => ({ label: who[m.id], y: upto(days.people[m.id][b.key], n), role: 'group', k: k + 1, of: days.members.length }));
      return { x, xlabel: 'day', ylabel: b.ylabel, xint: true, ymax: b.ymax, series };
    }, { topic: b.topic, rest: () => Math.floor(day), waiting: () => (status.textContent || 'press Run') });
  }

  /* the house, alive */
  const HX = 24, HY = 112, HW = 100, HH = 32;
  toy.stage(stageCv, { w: W, h: H, onFrame(s, dt) {
    const c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.ellipse(c, W / 2, H * 0.66, W * 0.62, H * 0.42, t.grass);
    toy.ellipse(c, W * 0.42, H * 0.58, W * 0.3, H * 0.16, toy.alpha(t.highlightRgb, 0.12));
    if (!days) { toy.label(c, status.textContent || 'press Run', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    if (playing && days.days > 1) {
      day = Math.min(days.days - 1, day + dt * (s.reduced ? def.days_per_second * 2 : def.days_per_second));
      dayIn.value = Math.floor(day);
      if (day >= days.days - 1) { playing = false; play.textContent = 'Play again'; }
    }
    const n = Math.floor(day);
    const here = days.members.filter(m => days.people[m.id].age[n] != null);
    const food = days.hh.food[n] || 0, perMember = here.length ? food / (days.price[n] * here.length) : 0;
    const room = toy.dollhouse(c, HX, HY, HW, HH, { bread: Math.round(perMember * 2) });
    const yardX = room.door[0] + 26, yardY = HY - 6;
    toy.woodpile(c, yardX + 34, yardY + 2, 6, 2.2);
    /* the dead: a grave each, behind the woodpile */
    const dead = days.events.filter(e => e.type === 'death' && e.day <= n);
    dead.forEach((e, k) => toy.grave(c, yardX + 58 + (k % 3) * 9, yardY - 18 + Math.floor(k / 3) * 7, 1.6));
    /* the pegs: inside at their spot, or in the yard with a log on a workday */
    const inside = here.filter(m => !(days.people[m.id].e[n] > 0));
    const workers = here.filter(m => days.people[m.id].e[n] > 0);
    const drawn = [];
    inside.forEach((m, k) => {
      const [x, y] = room.spot(0.18 + 0.66 * (k + 0.5) / Math.max(1, inside.length), 0.3 + 0.25 * (k % 2));
      drawn.push({ m, x, y, log: false });
    });
    workers.forEach((m, k) => {
      const pace = s.reduced ? 0.5 : (Math.sin(s.t * 1.1 + k * 2.1) + 1) / 2;
      drawn.push({ m, x: yardX - 10 + pace * 18 + k * 17, y: yardY + 4 + k * 6, log: true, k });
    });
    drawn.sort((a, b) => a.y - b.y);
    for (const p of drawn) {
      const r = days.people[p.m.id], H_ = r.H[n] ?? 0.5, age = r.age[n] ?? 30, h = r.h[n] ?? 0, F = r.F[n] ?? 0;
      const opt = { fam: 0, k: 2.6, color: toy.happyColor(H_), slump: Math.max(0, Math.min(1, (0.55 - H_) / 0.35)), child: age < def.adult_age,
        old: age >= 60, sex: p.m.sex === 0 ? 1 : 0, need: h >= def.h_starve ? 2 : h > 0.1 ? 1 : 0, tired: F > 0.8, t: s.t };
      if (p.log) toy.pegWithLog(c, p.x, p.y, { ...opt, lift: s.reduced ? 0 : toy.hop(s.t * 0.7, p.k, 0.7) });
      else toy.peg(c, p.x, p.y, { ...opt, lift: s.reduced ? 0 : toy.bob(s.t, p.x, 0.25) });
      toy.label(c, who[p.m.id], p.x, p.y + 5, { size: 3.6, color: t.inkSoft, align: 'center' });
    }
    const yr = Math.floor(n / 365) + 1;
    toy.label(c, `Day ${n + 1} · year ${yr} of the tube`, 6, 9, { size: 5, weight: 600, color: t.ink });
    const said = `day ${n + 1} of ${days.days}`;
    if (sayDay.textContent !== said) sayDay.textContent = said;
    const today = days.events.filter(e => e.day <= n).slice(-3).map(e => `day ${e.day + 1}: ${who[e.person] || 'someone'} ${e.say}`);
    const told = today.length ? `What happened: ${today.join(' · ')}.` : '';
    if (story.textContent !== told) story.textContent = told;
  } });
  run();
}
