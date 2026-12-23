// The Mayor: a budget, ten years, a vote. All numbers come from mayor/game.py (rules: mayor/RULES.md).
import { connect } from '../isle/engine.js';
import * as toy from '../kit/lib/toy.js';
import { openSaves } from '../isle/saves.js';
import { createStage } from '../isle/isle.js';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const wait = ms => new Promise(r => setTimeout(r, ms));
const fmt = (v, dec = 0) => Number(v).toLocaleString('en', { minimumFractionDigits: dec, maximumFractionDigits: dec });
const many = (n, one, more) => `${fmt(n)} ${n === 1 ? one : more}`;
const PANELS = ['cover', 'budget', 'years', 'vote', 'end'];
function show(at) {
  for (const p of PANELS) $(p).classList.toggle('hide', p !== at);
  for (const p of ['hall', 'date']) $(p).classList.toggle('hide', at === 'cover');
  $('leave').classList.toggle('hide', at === 'cover' || at === 'end'); $('app').dataset.at = at; layout();
}
function trouble(e) { console.error(e); $('oops').textContent = `The village stopped: ${e.message}. Reload the page to go on.`; $('oops').classList.remove('hide'); }

/* ---------------- one game ---------------- */
const stage = createStage($('world'));
let engine, saves, saved = null, game = 0, id, seed, table, village, last, twin = null;
let budget = [10, 5, 5], now = [], rival = [], polls = [], goal = 0, waiting = [], busy = false, living = false, fast = false, starved = 0, told = 0;               // told: years of this term already shown
const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7), anySeed = () => 1 + Math.floor(Math.random() * 99999);
const KEY = 'mayor-open';
function keep() { if (saved) saves.put(saved); try { saved ? sessionStorage.setItem(KEY, saved.key) : sessionStorage.removeItem(KEY); } catch { /* private window: a reload shows the cover */ } }
function kept() { try { const k = sessionStorage.getItem(KEY); return saves.all.find(s => s.key === k && !s.done) || null; } catch { return null; } }

/** What the engine should live next: your village, at most one year ahead of the page (the budget can still change), then the rival's while you read or think. */
function job() {
  if (now.length < goal && now.length <= told + 1 && !now.at(-1)?.over) return { what: 'year', ask: { budget, n: now.length } };
  if (rival.length < table.years && !table.over) return { what: 'shadow', ask: { n: rival.length } };
  return null;
}
async function pump() {
  if (busy) return;
  busy = true; const g = game;
  try {
    for (let j; g === game && (j = job());) {
      living = j.what === 'year'; const y = await engine(j.what, { id, ...j.ask }); living = false; if (g !== game) break;
      if (j.what === 'year') { now.push(y); saved.budgets.push(y.budget); keep(); } else rival.push(y);
      waiting = waiting.filter(w => !w.test() || (w.go(), false));
    }
  } catch (e) { trouble(e); }
  busy = false;
}
const until = test => test() ? Promise.resolve() : new Promise(go => { waiting.push({ test, go }); pump(); });
async function halt() { game++; goal = 0; waiting = []; while (busy) await wait(40); return game; }

/** Show a village as the engine left it. */
function put(o) {
  table = o.table; last = o.scene; now = o.now || []; rival = o.rival || []; polls = []; goal = now.length; twin = null;
  starved = now.reduce((a, y) => a + y.numbers.starved, 0); if (table.budget) budget = [...table.budget];
  village = stage.restart(); village.set(last); (o.graves || []).forEach(h => village.bury(h)); stage.compare(null); stage.signs(null); land();
}
const land = () => { village.cleared = Math.max(0, Math.min(.85, (last.hall.feeds - 110) / 110)); };

async function cover(s) {
  const g = await halt(); saved = null; keep(); seed = s; id = newId();
  $('begin').classList.add('hide'); $('goon').classList.add('hide'); $('mine').classList.add('hide'); $('wait').textContent = 'The settlers are landing…'; stage.compare(null); show('cover');
  const open = saves.all.find(x => !x.done);
  if (open) { $('goon').textContent = `Go on: year ${open.budgets.length + 1}`; $('goon').onclick = () => goOn(open).catch(trouble); $('goon').classList.remove('hide'); }
  if (saves.all.length) { $('mine').textContent = `Your villages (${saves.all.length})`; $('mine').classList.remove('hide'); }
  const o = await engine('new', { id, seed }); if (g !== game) return;
  put(o); $('wait').textContent = ''; $('begin').classList.remove('hide'); layout();
}
$('begin').onclick = () => { saved = { v: 1, key: newId(), id, seed, budgets: [], hist: [] }; budget = [10, 5, 5]; keep(); office(); };
/** Go on with a kept game: the server may still have it; otherwise its years are lived again with the same budgets. */
async function goOn(s) {
  const g = await halt(); closeSheet(); saved = s; keep(); seed = s.seed; id = s.id;
  for (const b of ['begin', 'goon', 'mine']) $(b).classList.add('hide'); $('wait').textContent = 'Walking back to your village…'; show('cover');
  let o = await engine('resume', { id });
  if (!o || o.table.office !== s.budgets.length || o.table.hist.length !== s.hist.length) {
    id = s.id = newId(); await engine('new', { id, seed });
    for (const [i, b] of s.budgets.entries()) {
      $('wait').textContent = `Living your years again… ${i + 1} of ${s.budgets.length}`;
      await engine('year', { id, budget: b }); if (g !== game) return;
      if (i % 10 === 9 && s.hist[(i - 9) / 10]) await engine('known', { id, result: s.hist[(i - 9) / 10] });
    }
    o = await engine('resume', { id }); keep();
  }
  if (g !== game) return;
  put(o); if (table.over) return finish();
  if (now.length === table.years) { show('years'); return ballot().catch(trouble); }
  for (let n = 0; n < now.length; n++) { await until(() => rival.length > n); if (g !== game) return; polls.push((await engine('poll', { id, n })).share); }
  office();
}

/* ---------------- the hall, the date ---------------- */
const debt = h => -h.coins / Math.max(h.wages, 1);
function top() {
  const h = last.hall, d = debt(h), owe = h.coins < -.5;
  $('h-name').textContent = owe ? 'Debt' : 'Grain store'; $('h-coins').textContent = `${fmt(Math.abs(h.coins))} coins`;
  const f = Math.min(1, owe ? d / table.limit : -d / table.limit) / 2 * 100, bar = $('g-fill'); bar.className = owe ? 'debt' : ''; bar.style.width = f + '%'; bar.style.left = owe ? 50 - f + '%' : '50%';
  const cost = last.people.length * last.bread * .384;                  // what a bad year adds to a day's bread, for everyone
  $('h-text').textContent = owe ? `${fmt(100 * d)}% of a year of wages. At ${fmt(100 * table.limit)}% you are bankrupt.` : h.coins < 1 ? 'Empty. A bad harvest would hit every home.' : h.bad ? 'A bad year: the store is paying for part of the bread.' : `Enough to keep bread cheap through ${fmt(h.coins / (cost * 365), 1)} bad years.`;
  $('gauge').setAttribute('aria-label', $('h-text').textContent);
  $('yearno').textContent = 'Year ' + last.year; const left = table.years - now.length; $('termno').textContent = left ? `election in ${many(left, 'year', 'years')}` : 'election day';
  $('terms').replaceChildren(...Array.from({ length: table.of }, (_, i) => { const r = table.hist[i], li = el('li', r ? r.won ? 'won' : 'lost' : i === table.term - 1 ? 'now' : ''); li.title = r ? `Election ${i + 1}: ${fmt(r.share, 1)}%` : `Election ${i + 1}`; return li; }));
}
function places(y) {
  const n = y.numbers;
  stage.signs([['bakery', `bread ${fmt(n.bread, 2)}${y.hall.bad ? ', bad year' : ''}`, 7], ['manor', `richest fifth: ${fmt(n.top)}%`, -19], ['square', `${n.people} people, happiness ${fmt(n.happy, 1)}`, 14],
    ['graveyard', starved ? `${starved} died of hunger` : 'no hunger graves', 17], ['field', `feeds ${fmt(y.hall.feeds)}, effort ${fmt(n.work)}`, 18]]);
}

/* ---------------- the budget ---------------- */
const DIALS = [
  ['Tax', b => b ? `About ${fmt(b / 100 * last.hall.wages / 365)} coins a day. A worker keeps ${100 - b} of every 100.` : 'Nobody pays anything.'],
  ['Clear land', b => b ? `Feeds ${fmt(b / 100 * last.hall.wages / table.c_land, 1)} more people each year. Bread gets cheaper for all.` : `No new fields. The next person fed costs ${fmt(table.c_land)} coins.`],
  ['Help the poorest', b => b ? `About ${fmt(b / 100 * last.hall.wages / 365)} coins a day raise the poorest homes.` : 'The poorest manage alone.'],
];
function office() {
  $('dials').replaceChildren(...DIALS.map(([name, say], i) => {
    const d = el('label', 'dial'), l = el('span', 'line'), out = el('output'), r = el('input'), s = el('small');
    r.type = 'range'; r.min = 0; r.max = table.most; r.value = budget[i]; r.setAttribute('aria-label', name);
    const tell = () => { budget[i] = +r.value; out.textContent = r.value; s.textContent = say(budget[i]); sum(); }; r.oninput = tell; l.append(el('b', '', name), out); d.append(l, r, s); setTimeout(tell); return d;
  }));
  const left = table.years - now.length; $('many').textContent = left === 1 ? 'To the election' : `Live ${left} years, to the election`; $('one').classList.toggle('hide', left === 1);
  top(); places(last); show('budget'); pump();
}
/** Years until nobody lends, if wages stay as they are (MODEL A16). */
function doom([tau, a, b]) {
  const gap = (a + b - tau) / 100, r = table.interest; let d = debt(last.hall), t = 0;
  if (gap <= 0 && (d <= 0 || gap + r * d <= 0)) return null;
  if (d < 0) { t = -d / gap; d = 0; }
  return t + Math.log((table.limit + gap / r) / (d + gap / r)) / r;
}
function sum() {
  const [tau, a, b] = budget, rest = tau - a - b, h = last.hall, day = Math.abs(rest) / 100 * h.wages / 365, p = $('b-sum'), t = doom(budget), owe = h.coins < -.5; p.replaceChildren();
  if (rest > 0) p.append('Left over: ', el('b', '', `${rest} in 100`), `, about ${fmt(day)} coins a day ${owe ? 'to pay back the debt' : 'into the grain store, to keep bread cheap in bad years'}.`);
  else if (rest < 0) p.append('Overspent: ', el('b', '', `${-rest} in 100`), `, about ${fmt(day)} coins a day ${owe ? 'borrowed' : h.coins > 1 ? 'out of the store, then borrowed' : 'borrowed'}.`);
  else p.append(owe ? 'You spend what you collect: the debt grows by its interest.' : 'You spend exactly what you collect.');
  if (owe) p.append(` Interest: ${fmt(-h.coins * table.interest / 365)} coins a day.`);
  if (t != null) p.append(` Like this, you are bankrupt in about ${many(Math.max(1, Math.round(t)), 'year', 'years')}.`);
  p.classList.toggle('warn', t != null && t < 11);
}
$('one').onclick = () => live(now.length + 1);
$('many').onclick = () => live(table.years);
$('stop').onclick = () => { goal = Math.min(goal, now.length + (living ? 1 : 0)); $('stop').disabled = true; $('stop').textContent = 'At the end of this year…'; };
$('fast').onclick = () => { fast = !fast; $('fast').setAttribute('aria-pressed', fast); $('fast').classList.toggle('on', fast); };

/* ---------------- the years ---------------- */
async function live(to) {
  if ($('app').dataset.busy) return; $('app').dataset.busy = 1; const g = game;
  try {
    let i = now.length; const first = i; goal = to; told = i; budget = [...budget]; $('stop').disabled = false; $('stop').textContent = 'Stop and change the budget'; $('stop').classList.toggle('hide', to - i < 2);
    $('p-year').textContent = `The Village Paper · year ${last.year}`; $('p-head').className = ''; $('p-head').textContent = `The budget: tax ${budget[0]}, land ${budget[1]}, help ${budget[2]}`; show('years'); chart(); pump();
    await wait(500);
    for (; i < goal; i++) {
      await until(() => now.length > i || i >= goal); if (g !== game) return; if (i >= now.length) break;
      told = i; pump(); const y = now[i], before = last, sec = fast ? .45 : 1.5; starved += y.numbers.starved; last = y;
      village.live(y, sec); stage.year(sec); land(); top(); places(y); paper(y, before);
      await wait(sec * 1000); if (g !== game) return;
      if (y.over) { stage.year(null); village.flush(); table.over = y.over; await wait(900); return finish(); }
      await until(() => rival.length > i); if (g !== game) return;
      polls[i] = (await engine('poll', { id, n: i })).share; if (g !== game) return; chart();
    }
    stage.year(null); village.flush(); table = (await engine('resume', { id })).table; if (g !== game) return;
    if (now.length >= table.years) await ballot(); else { if (now.length - first === 1) await wait(500); office(); }
  } catch (e) { trouble(e); } finally { if (g === game) delete $('app').dataset.busy; }
}
function paper(y, before) {
  const n = y.numbers, ev = y.news, h = y.hall, hungry = ev.filter(e => e.k === 'died' && e.hungry), wed = ev.filter(e => e.k === 'wed'), born = ev.filter(e => e.k === 'born'), L = [], d = debt(h), rise = n.bread / Math.max(before.numbers.bread, 1e-9) - 1;
  if (y.over === 'bankrupt') L.push([20, 'Nobody lends to the village any more', 1]);
  if (h.bad) L.push(h.bread > 5 && h.coins > 0 ? [9.5, 'The harvest fails, and the grain store opens its doors'] : [9.5, h.bread > 5 ? 'The harvest fails, and the grain store runs dry' : 'The harvest fails, and there is no grain in store', 1]);
  if (hungry.length > 1) L.push([9, `${hungry.length} people die of hunger`, 1]);
  if (hungry.length === 1) L.push([8, `${hungry[0].n}, ${hungry[0].age}, dies of hunger`, 1]);
  if (d > .6) L.push([7.5, `The lenders are worried: the debt is ${fmt(100 * d)}% of a year of wages`, 1]);
  if (rise < -.05) L.push([5, `Bread falls to ${fmt(n.bread, 2)} coins`]); if (rise > .05 && !h.bad) L.push([5, `Bread goes up to ${fmt(n.bread, 2)} coins`]);
  if (born.length >= 4) L.push([6, `${born.length} babies in one year!`]);
  if (h.interest > .3 * h.tax && h.tax) L.push([6.5, `${fmt(100 * h.interest / h.tax)} coins of every 100 in tax go to the lenders`, 1]);
  if (wed.length) L.push([4, `${wed[0].n} marries ${wed[0].m}`]); if (born.length) L.push([3, `Welcome, ${born.slice(0, 3).map(b => b.n).join(', ')}`]);
  L.push([0, 'A quiet year. The boats come and go']); const [, text, sad] = L.sort((a, b) => b[0] - a[0])[0];
  $('p-year').textContent = `The Village Paper · year ${y.year}`; $('p-head').textContent = text; $('p-head').className = sad ? 'sad' : '';
}
function pen(c) { const d = Math.min(2, devicePixelRatio || 1), w = c.clientWidth || 600, h = c.clientHeight || 110, x = c.getContext('2d'); c.width = w * d; c.height = h * d; x.setTransform(d, 0, 0, d, 0, 0); return [x, w, h]; }
/** The polls of this term: how many would keep you, year after year; none in the last years. */
function chart() {
  const [x, w, h] = pen($('poll')), T = toy.tokens(), N = table.years, X = i => 42 + (w - 70) * i / (N - 1), seen = polls.filter(p => p != null), far = Math.max(12, ...seen.map(p => Math.abs(p - 50))) + 3, Y = v => (h - 18) / 2 + 2 - (v - 50) / far * (h - 34) / 2;
  x.fillStyle = T.card2 || T.paper; x.fillRect(X(N - table.silent) - 14, 0, w, h - 16); toy.label(x, 'no polls', (X(N - table.silent) + X(N - 1)) / 2, 14, { size: 12, align: 'center', color: T.inkSoft });
  x.strokeStyle = T.ink; x.lineWidth = 1.5; x.setLineDash([5, 5]); x.beginPath(); x.moveTo(40, Y(50)); x.lineTo(w - 8, Y(50)); x.stroke(); x.setLineDash([]); toy.label(x, '50%', 34, Y(50) + 4, { size: 12, align: 'right', color: T.inkSoft });
  for (let i = 0; i < N; i++) toy.label(x, String(i + 1), X(i), h - 2, { size: 11, align: 'center', color: T.inkSoft });
  x.strokeStyle = T.coral; x.lineWidth = 3; x.lineJoin = 'round'; x.beginPath(); let k = 0; polls.forEach((p, i) => { if (p != null) k++ ? x.lineTo(X(i), Y(p)) : x.moveTo(X(i), Y(p)); }); x.stroke();
  polls.forEach((p, i) => { if (p != null) toy.ellipse(x, X(i), Y(p), 4.5, 4.5, p > 50 ? T.work : T.danger); });
  const s = $('pollsay'); s.replaceChildren(); const p = polls.at(-1);
  if (p != null) s.append('If they voted today, ', el('b', '', `${fmt(p, 1)}%`), ' would keep you. You need more than 50%.'); else s.append(seen.length ? 'No polls this close to the election.' : 'The first poll comes at the end of the year.');
  $('poll').setAttribute('aria-label', s.textContent);
}

/* ---------------- election day ---------------- */
function voice(v) {
  const li = el('li', v.for > 55 ? 'yes' : v.for < 45 ? 'no' : ''), a = v.here, b = v.there, days = d => `${fmt(d)} ${Math.round(d) === 1 ? 'day' : 'days'} of bread`;
  li.append(el('b', '', a ? `${v.n}, ${v.age}` : `${v.n} would be ${v.age}`));
  if (!a) li.append('Dead in your village, alive without you. This empty chair counts against you.');
  else if (!b) li.append('Alive here, dead without you. This vote is yours.');
  else {
    const why = []; if (Math.abs(a.days - b.days) >= 1) why.push(`${days(a.days)} saved, ${fmt(b.days)} without you`); if (Math.abs(a.work - b.work) >= 3) why.push(`effort at work ${fmt(a.work)}, ${fmt(b.work)} without you`);
    li.append(`Happiness ${fmt(a.H, 1)}, ${fmt(b.H, 1)} without you${why.length ? '. ' + why.map(w => w[0].toUpperCase() + w.slice(1)).join('. ') : ''}. Votes for you: ${v.for} chances in 100.`);
  }
  return li;
}
let result = null;
async function ballot() {
  const g = game; $('p-year').textContent = `The Village Paper · year ${last.year}`; $('p-head').className = ''; $('p-head').textContent = 'Election day. The boxes are being counted…'; $('stop').classList.add('hide');
  await until(() => rival.length >= table.years); if (g !== game) return;
  twin = village.copy(); const r = result = await engine('vote', { id }); if (g !== game) return;
  saved.hist = r.table.hist; if (r.over) { saved.done = { over: r.over, office: r.table.office }; } keep();
  twin.set(r.rival_scene, false, village); twin.cleared = Math.max(0, Math.min(.85, (r.rival_scene.hall.feeds - 110) / 110)); stage.signs(null); stage.compare(twin, stage.tall() ? ['With you', 'Without you'] : ['Your village', 'The village without you']);
  const past = table; table = r.table; now = Array(past.years); top(); now = []; rival = []; polls = []; goal = 0;
  $('v-title').textContent = 'Counting…'; for (const i of ['v-text', 'voices', 'v-both']) $(i).style.visibility = 'hidden'; $('next').disabled = true;
  $('voices').replaceChildren(...r.voices.map(voice));
  $('v-text').textContent = `${fmt(r.better)} of ${fmt(r.voters + r.lost)} are happier with you, ${fmt(r.worse)} would be happier without you${r.saved ? `, ${r.saved} ${r.saved === 1 ? 'is' : 'are'} alive only thanks to you` : ''}${r.lost ? `, ${r.lost} ${r.lost === 1 ? 'is' : 'are'} missing` : ''}.`;
  const pair = (words, a, b, dec = 0) => { const s = el('span', '', words); s.append(el('b', '', `${fmt(a, dec)}, without you ${fmt(b, dec)}`)); return s; };
  $('v-both').replaceChildren(pair('died of hunger in ten years', r.starved, r.starved_rival), pair('happiness', r.happy, r.happy_rival, 1), pair('price of bread', r.bread, r.bread_rival, 2), pair('effort at work', r.work, r.work_rival), pair('people', r.people, r.people_rival));
  $('next').textContent = r.over ? 'What you leave behind' : 'Next term'; $('c-fill').style.width = 0; $('c-share').textContent = ''; show('vote'); $('vote').scrollTop = 0;
  const t0 = performance.now(), long = stage.reduced ? 0 : 2600;
  for (let f = 0; f < 1;) { f = long ? Math.min(1, (performance.now() - t0) / long) : 1; const v = r.share * (1 - (1 - f) ** 3); $('c-fill').style.width = v + '%'; $('c-share').textContent = fmt(v, 1) + '%'; await wait(30); if (g !== game) return; }
  $('v-title').textContent = r.won ? r.share > 60 ? 'They carry you through the streets' : r.share > 52 ? 'Elected again' : 'Elected again, just' : r.share === 50 ? 'Exactly half. That is not enough' : r.share > 48 ? 'Voted out, just' : 'Voted out';
  for (const i of ['v-text', 'voices', 'v-both']) $(i).style.visibility = ''; $('next').disabled = false; layout();
}
$('next').onclick = () => { closeSheet(); stage.compare(null); delete $('app').dataset.busy; if (table.over) finish(); else { starved = 0; office(); } };

/* ---------------- the end ---------------- */
function finish() {
  const h = table.hist, o = table.over, years = saved.budgets.length; stage.compare(null); stage.year(null); goal = 0; saved.done = { over: o, office: years }; keep(); table.hall = last.hall;
  const died = h.reduce((a, r) => a + r.starved, 0) + (o === 'bankrupt' || o === 'empty' ? starved : 0), would = h.reduce((a, r) => a + r.starved_rival, 0);
  now = Array(table.years); top(); $('termno').textContent = 'your time is over';
  $('e-title').textContent = { voted: 'The village chose life without you', bankrupt: 'The village is bankrupt', retired: 'Eighty years, and never voted out', empty: 'Nobody is left' }[o];
  $('e-text').textContent = `You were mayor for ${many(years, 'year', 'years')}${h.filter(r => r.won).length ? ` and won ${many(h.filter(r => r.won).length, 'election', 'elections')}` : ''}.` + (o === 'bankrupt' ? ` The debt passed a year of everyone's wages, and nobody lends any more.` : '');
  const box = (w, v) => { const s = el('span', '', w); s.append(el('b', '', v)); return s; };
  $('e-sum').replaceChildren(box('died of hunger with you', fmt(died)), ...(h.length ? [box(o === 'bankrupt' ? 'without you, in your full terms' : 'without you, term by term', fmt(would))] : []), box('people the land feeds', `${fmt(last.hall.feeds)}, at the start 110`), box(last.hall.coins < -.5 ? 'debt you leave' : 'coins you leave', fmt(Math.abs(last.hall.coins))));
  $('e-shares').classList.toggle('hide', !h.length);
  $('e-tip').textContent = o === 'bankrupt' ? 'A debt stops growing only when the tax covers the spending and the interest.' : o === 'voted' && died < would ? 'Fewer people starved because of you. That was not enough to win.' : o === 'voted' && died > would ? 'More people starved with you than without you.' : '';
  show('end'); $('end').scrollTop = 0; if (h.length) bars(h);
}
function bars(h) {
  const [x, w, H] = pen($('e-shares')), T = toy.tokens(), n = table.of, W = (w - 60) / n, Y = v => H - 18 - (H - 40) * Math.min(v, 90) / 90; $('e-shares').setAttribute('aria-label', 'Your elections: ' + h.map(r => fmt(r.share, 1) + '%').join(', '));
  h.forEach((r, i) => { const X = 46 + i * W; x.fillStyle = r.won ? T.work : T.danger; x.beginPath(); x.roundRect(X + 6, Y(r.share), W - 12, H - 18 - Y(r.share), 6); x.fill(); toy.label(x, fmt(r.share, 1) + '%', X + W / 2, Y(r.share) - 6, { size: 13, align: 'center', color: T.ink }); });
  for (let i = 0; i < n; i++) toy.label(x, `year ${10 * i + 11}`, 46 + (i + .5) * W, H - 3, { size: 11, align: 'center', color: T.inkSoft });
  x.strokeStyle = T.ink; x.setLineDash([5, 5]); x.lineWidth = 1.5; x.beginPath(); x.moveTo(44, Y(50)); x.lineTo(w - 6, Y(50)); x.stroke(); toy.label(x, '50%', 38, Y(50) + 4, { size: 12, align: 'right', color: T.inkSoft });
}
const leave = s => { delete $('app').dataset.busy; closeSheet(); cover(s).catch(trouble); };
$('leave').onclick = () => leave(anySeed()); $('fresh').onclick = () => leave(anySeed()); $('again').onclick = () => leave(seed);

/* ---------------- papers on the side ---------------- */
function openSheet() { $('sheet').classList.remove('hide'); $('sheet').scrollTop = 0; $('shut').focus(); }
function closeSheet() { $('sheet').classList.add('hide'); }
$('shut').onclick = closeSheet; addEventListener('keydown', e => { if (e.key === 'Escape') closeSheet(); });
const rule = (name, code, text) => { const d = el('div', 'rule'), c = el('code'); c.innerHTML = code; d.append(el('b', '', name), c, el('span', '', text)); return d; };
$('help').onclick = () => {
  const b = $('sheetbody'); b.replaceChildren(el('h2', '', 'How to play'),
    el('p', '', 'Set three numbers, let the years pass, change them when you like. After ten years the village votes. You lose when you are voted out, or when the debt passes a year of everyone\'s wages.'),
    el('h3', '', 'The vote'), el('p', '', 'The game also runs the village your rival promises: the same people and the same luck since the last election, but no tax, no spending, no store and no debt. Each adult compares the happiness of their last year in the two villages. If you do nothing, both are the same: 50%, and you lose.'),
    el('h3', '', 'Your money'), el('p', '', 'What you do not spend goes into the grain store. One harvest in five is bad and bread gets 38% dearer; the store pays the difference while it lasts. What you overspend is borrowed, at 5% a year.'),
    el('h3', '', 'Land'), el('p', '', 'More land makes bread cheaper, for ever. But the best fields are cleared first, so each one costs more than the last, and a village with cheap bread fills up again.'),
    el('h3', '', 'On the island'), el('p', '', 'A peg is a person: blue is unhappy, yellow in between, coral happy. A loaf in a bubble is someone hungry. A grave with a loaf is a hunger death.'),
    el('h3', '', 'What is real'), el('p', '', 'Every birth, death, price and coin comes from the Life Sim engine. The names, the paper and the walks are decoration.')); openSheet();
};
$('maths').onclick = () => {
  const b = $('sheetbody'), r = result, B = saved.budgets.at(-1) || budget; b.replaceChildren(el('h2', '', 'The maths of your term'));
  b.append(rule('A vote', 'P(for you) = 1 / (1 + e<sup>−(H − H′) / 0.01</sup>)', 'H is a person\'s happiness in your village, H′ in the other one, from 0 to 1. One point in 100 better gives 73 chances in 100.'),
    rule('The result', `V = sum of all P / (${r.voters} adults + ${r.lost} missing) = ${fmt(r.share, 1)}%`, 'Someone who died here but lives there counts as a vote against you.'),
    rule('Why a tax does not always make people lazy', '(1 − τ) × λ', `This is what one more earned coin is worth to a worker. The tax τ (${B[0]}% in your last year) makes it smaller. But a poorer home needs each coin more, so λ grows. If the money leaves the village, the two nearly cancel. If you give it back, λ stays low, and people ease off.`),
    rule('Your debt', 'd′ = 5% × d + (land + help − tax)', 'd is the debt in years of wages. It grows by its interest and by what you overspend. It stops only when the tax covers both.'),
    rule('Land', 'price of the next field = 5,000 × (1 + ℓ / 110)', `ℓ is how many more people your land already feeds: ${fmt(last.hall.feeds - 110, 1)}. The next one costs ${fmt(table.c_land)} coins.`)); openSheet();
};
const HOW = { voted: 'voted out', bankrupt: 'bankrupt', retired: 'never voted out', empty: 'nobody left' };
$('mine').onclick = villages;
function villages() {
  const b = $('sheetbody'); b.replaceChildren(el('h2', '', 'Your villages')); if (!saves.all.length) b.append(el('p', '', 'No game is kept yet.'));
  for (const s of saves.all) {
    const d = el('div', 'kept'), row = el('div', 'acts'), out = el('button', 'mini', 'Remove'), again = el('button', 'pill', 'Same village, other choices'); let sure = 0;
    d.append(el('b', '', s.done ? `${many(s.done.office, 'year', 'years')} in office, ${HOW[s.done.over]}` : `Year ${s.budgets.length + 1}, still in office`), el('small', '', `Village ${s.seed} · ${new Date(s.at).toLocaleDateString('en', { day: 'numeric', month: 'short' })}${s.hist.length ? ' · ' + s.hist.map(r => fmt(r.share) + '%').join(', ') : ''}`));
    if (!s.done) { const go = el('button', 'pill on', 'Go on'); go.onclick = () => goOn(s).catch(trouble); row.append(go); }
    again.onclick = () => leave(s.seed);
    out.onclick = () => { if (!sure) { out.textContent = 'Remove for good?'; sure = setTimeout(() => { sure = 0; out.textContent = 'Remove'; }, 3000); return; } clearTimeout(sure); saves.drop(s.key); villages(); if (!saves.all.length) $('mine').classList.add('hide'); if (!saves.all.some(x => !x.done)) $('goon').classList.add('hide'); };
    row.append(again, out); d.append(row); b.append(d);
  }
  openSheet();
}

/* the village keeps the part of the screen the papers leave free */
function layout() {
  requestAnimationFrame(() => {
    const phone = innerWidth <= 820, at = PANELS.find(p => !$(p).classList.contains('hide'));
    if (at === 'cover') return stage.box({ t: phone ? 60 : 84, b: Math.min(innerHeight - document.querySelector('.lead').getBoundingClientRect().top, innerHeight * .6), l: 0, r: 0 });
    const h = innerHeight - $(at).offsetTop, clear = Math.max($('hall').offsetTop + $('hall').offsetHeight, $('tools').offsetTop + $('tools').offsetHeight);
    stage.box({ clear, panel: h, t: phone ? 142 : at === 'vote' ? 96 : 24, b: Math.min(h, innerHeight * (phone ? .66 : .6)), l: 0, r: 0 });
  });
}
new ResizeObserver(() => { layout(); if (table && !$('years').classList.contains('hide')) chart(); if (table && !$('end').classList.contains('hide') && table.hist.length) bars(table.hist); }).observe($('app'));

const asked = Number(new URLSearchParams(location.search).get('seed'));
connect('mayor', note => { $('wait').textContent = note; }).then(async e => {
  engine = e; saves = await openSaves(); const open = kept();
  return open && !(asked > 0) ? goOn(open) : cover(asked > 0 ? asked : anySeed());
}).catch(trouble);
