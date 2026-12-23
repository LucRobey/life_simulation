// The Keeper: one card every ten years, one bet, two islands. All numbers come from play/keeper.py (rules: play/KEEPER.md).
import { connect } from '../engine.js';
import * as toy from '../kit/lib/toy.js';
import { createStage, art } from './isle.js';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const wait = ms => new Promise(r => setTimeout(r, ms));
const show = (...ids) => { for (const s of ['cover', 'mission', 'stock', 'deal', 'bet', 'years', 'verdict', 'end']) $(s).classList.toggle('hide', !ids.includes(s)); $('app').dataset.at = ids[0]; };
const fmt = (v, dec = 0) => Number(v).toLocaleString('en', { minimumFractionDigits: dec, maximumFractionDigits: dec });
const GOAL_ART = { full: 'nursery', fed: 'soup', equal: 'same', glad: 'songs' };
const ARROW = { '-1': '<path d="M12 3v14M5 11l7 7 7-7"/>', 0: '<path d="M3 7h18M3 15h18"/>', 1: '<path d="M12 19V5M5 11l7-7 7 7"/>' };
const STAR = '<path d="M12 1.8l3.1 6.6 7.1.9-5.2 5 1.3 7.1L12 17.9l-6.3 3.5L7 14.3l-5.2-5 7.1-.9z"/>';
/* each number: the question, its three answers, and how a difference is said */
const ASK = {
  people: ['will there be more people', 'Fewer people', 'More people', d => `${d} ${d === '1' ? 'person' : 'people'}`, ['fewer', 'more']],
  births: ['will more babies have been born', 'Fewer babies', 'More babies', d => `${d} ${d === '1' ? 'baby' : 'babies'}`, ['fewer', 'more']],
  starved: ['will more people have died of hunger', 'Fewer die of hunger', 'More die of hunger', d => `${d} ${d === '1' ? 'death' : 'deaths'} from hunger`, ['fewer', 'more']],
  bread: ['will bread be dearer', 'Cheaper bread', 'Dearer bread', d => `bread ${d} coins`, ['cheaper', 'dearer'], true],
  work: ['will people work harder', 'They work less', 'They work harder', d => `effort ${d} points`, ['lower', 'higher'], true],
  happy: ['will the average day be happier', 'Less happy', 'Happier', d => `happiness ${d} points`, ['lower', 'higher'], true],
  purse: ['will the middle home have more bread saved', 'Less saved', 'More saved', d => `${d} days of bread saved`, ['fewer', 'more']],
  top: ['will the richest fifth own a bigger share', 'A smaller share', 'A bigger share', d => `the richest fifth's share ${d} points`, ['smaller', 'bigger'], true],
};

/* ---------------- soft sounds, off until asked for ---------------- */
let audio = null, loud = false;
const TUNE = { card: [[330, 0, .12, .1], [440, .06, .16, .07]], born: [[880, 0, .14, .035], [1175, .07, .18, .03]], wed: [[659, 0, .3, .04], [784, .1, .4, .04]], died: [[196, 0, .5, .05]], hunger: [[147, 0, .7, .09], [110, .12, .9, .07]],
  right: [[523, 0, .2, .07], [659, .1, .2, .07], [784, .2, .4, .07]], wrong: [[330, 0, .25, .06], [277, .14, .4, .06]], star: [[784, 0, .2, .07], [1047, .12, .6, .07]] };
function sound(name) {
  if (!loud || !audio) return;
  for (const [f, at, long, vol] of TUNE[name] || []) {
    const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + at; o.type = 'triangle'; o.frequency.value = f;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + .01); g.gain.exponentialRampToValueAtTime(.0001, t + long); o.connect(g).connect(audio.destination); o.start(t); o.stop(t + long + .05);
  }
}
$('sound').onclick = () => { loud = !loud; if (loud) { audio = audio || new AudioContext(); audio.resume(); sound('card'); } $('sound').textContent = loud ? 'Sound on' : 'Sound off'; $('sound').setAttribute('aria-pressed', loud); };

/* ---------------- the game ---------------- */
const stage = createStage($('world'));
let engine, game = 0, id, table, village, card = null, scene, twin = null, need = {}, ready = {}, dead = { ghost: [], wild: [] }, waiting = [], busy = false, fast = false, wildLeft = 0, seedNow, last = null, starvedNow = 0;

function trouble(e) { console.error(e); $('oops').textContent = `The island stopped: ${e.message}. Reload the page to start again.`; $('oops').classList.remove('hide'); }

/** The engine lives the years while the page plays: first your island, then its twin, then the untouched one. */
async function pump() {
  if (busy) return;
  busy = true; const g = game;
  try {
    while (g === game) {
      const who = need.now > 0 ? 'now' : need.ghost > 0 ? 'ghost' : need.wild > 0 ? 'wild' : null;
      if (!who) break;
      const y = await engine('year', { id, who }); if (g !== game) break;
      need[who]--;
      if (who === 'now') ready.now.push(y); else { ready[who] = y; for (const e of y.news) if (e.k === 'died') dead[who].push(e.hungry); }
      waiting = waiting.filter(w => !w.test() || (w.go(), false));
    }
  } catch (e) { trouble(e); }
  busy = false;
}
const until = test => test() ? Promise.resolve() : new Promise(go => { waiting.push({ test, go }); pump(); });

async function land(seed) {
  game++; const g = game; seedNow = seed; card = null; $('wait').textContent = 'The settlers are landing…'; $('missions').replaceChildren();
  while (busy) await wait(40);
  const o = await engine('new', { seed, mission: 'full' }); if (g !== game) return;
  id = o.id; table = o.table; scene = o.scene; last = scene; twin = null; wildLeft = table.of * 10 - 10; need = {}; starvedNow = 0; dead = { ghost: [], wild: [] };
  village = stage.restart(); village.sounds = sound; village.set(scene); stage.signs(null);
}
async function cover(seed) {
  show('cover'); stage.compare(null); layout();
  await land(seed);
  const { missions } = await engine('missions');
  $('wait').textContent = 'Choose what you wish for them';
  missions.forEach((m, i) => {
    const b = el('button', 'goal'), c = el('canvas'); b.style.animationDelay = i * 90 + 'ms';
    b.append(c, el('b', '', m.name), el('span', '', m.text)); art(c, GOAL_ART[m.id]); b.onclick = () => begin(m.id); $('missions').append(b);
  });
  layout();
}
async function begin(mission) {
  sound('card'); table = await engine('mission', { id, mission });
  season();
}

/* ---------------- a season ---------------- */
function top() {
  const m = table.mission; $('m-name').textContent = m.name; rail(m);
  $('yearno').textContent = 'Year ' + last.year; $('seasonno').textContent = `season ${table.season} of ${table.of}`;
  $('purse').textContent = table.purse; $('points').textContent = table.points;
}
function season() {
  const more = table.season > 1 ? Math.min(10, wildLeft) : 0; wildLeft -= more; need = { now: 0, ghost: 10, wild: (need.wild || 0) + more };
  ready = { now: [], ghost: null, wild: null }; if (table.season === 1) dead.wild = []; if (table.season === 2) dead.wild = dead.ghost; dead.ghost = []; twin = village.copy(); pump();
  show('mission', 'stock', 'deal'); top(); places(last);
  deal();
}
function deal() {
  const g = game; $('hand').replaceChildren(); $('pass').classList.add('hide'); $('others').classList.add('hide'); $('dealsay').textContent = 'A messenger is coming…'; layout();
  stage.messenger(() => {
    if (g !== game) return;
    $('dealsay').textContent = table.season === 1 ? 'Play one card. Its rule holds from now on.' : 'One card for the next ten years.';
    $('hand').replaceChildren(...table.cards.map(c => { const b = face(c); b.onclick = () => bet(c); return b; }));
    $('pass').textContent = `Let them be (+${table.pass})`; $('pass').classList.remove('hide');
    $('others').textContent = `Three other cards (−${table.others})`; $('others').classList.toggle('hide', !table.others); $('pass').title = 'You get a favour'; $('others').title = 'Costs favours'; layout(); sound('card');
  });
}
function face(c) {
  const b = el('button', 'play'), pic = el('canvas'), inn = el('span', 'in'), set = el('span', 'set'), cost = el('span', 'cost' + (c.cost < 0 ? ' gift' : ''));
  art(pic, c.id); set.append(`${c.set[0]}${c.set[1]} → `, el('em', '', c.set[2]), c.set[3]);
  inn.append(el('b', '', c.title), el('span', 'what', c.what), set);
  cost.append(c.cost < 0 ? `gives ${-c.cost} ` : `${c.cost} `, el('i', 'disc')); cost.title = 'favours';
  b.append(pic, inn, cost); b.disabled = !c.can; if (!c.can) b.title = 'Not enough favours';
  return b;
}
function bet(c) {
  card = c; sound('card'); show('mission', 'stock', 'bet');
  const q = c.ask, A = ASK[q.key], f = face(c); f.tabIndex = -1; f.disabled = false; $('betcard').replaceChildren(f);
  $('betq').textContent = `In ten years, ${A[0]} than on a twin island without this card?`;
  const now = q.before == null ? '' : q.flow ? `In the last ten years: ${fmt(q.before, q.dec)}. ` : `Today, ${q.words}: ${fmt(q.before, q.dec)}${q.unit === '%' ? '%' : q.unit ? ' ' + q.unit : ''}. `;
  $('betnow').textContent = `${now}“About the same” means less than ${fmt(q.band, q.band < 1 ? (q.band < .1 ? 2 : 1) : q.band % 1 ? 1 : 0)} apart. A right bet is worth 10 points.`;
  $('answers').replaceChildren(...[[-1, A[1]], [0, 'About the same'], [1, A[2]]].map(([v, text]) => {
    const b = el('button', 'answer'); b.innerHTML = `<svg viewBox="0 0 24 22" aria-hidden="true">${ARROW[v]}</svg>`; b.append(text); b.onclick = () => go(v); return b; }));
  layout();
}
$('back').onclick = () => { show('mission', 'stock', 'deal'); layout(); };
$('others').onclick = async () => { $('others').classList.add('hide'); try { table = await engine('others', { id }); top(); deal(); } catch (e) { trouble(e); } };
$('pass').onclick = () => { card = null; go(0); };

async function go(guess) {
  if ($('app').dataset.busy) return; $('app').dataset.busy = 1;
  try {
    sound('card'); stage.dismiss();
    const r = await engine('play', { id, card: card && card.id, guess });
    table.purse = r.purse; top(); $('purse').parentElement.classList.remove('bump'); void $('purse').offsetWidth; $('purse').parentElement.classList.add('bump');
    need.now = 10; pump(); await years(); await verdict();
  } catch (e) { trouble(e); } finally { delete $('app').dataset.busy; }
}

/* ---------------- ten years ---------------- */
$('fast').onclick = () => { fast = !fast; $('fast').setAttribute('aria-pressed', fast); $('fast').classList.toggle('on', fast); };
async function years() {
  show('mission', 'stock', 'years'); layout(); starvedNow = 0; const y0 = last.year;
  $('p-year').textContent = `The Island Paper · year ${y0}`; $('p-head').className = ''; $('p-head').textContent = card ? `The keeper has decided: “${card.title}”` : 'The keeper lets everyone be';
  steps(0); await wait(stage.reduced ? 300 : 1100);
  for (let i = 0; i < 10; i++) {
    await until(() => ready.now.length > i);
    const y = ready.now[i], sec = fast ? .8 : 2.3; starvedNow += y.numbers.starved;
    village.live(y, sec); stage.year(sec); last = y; places(y); $('yearno').textContent = 'Year ' + y.year; paper(y, ready.now[i - 1]); steps(i + 1, sec);
    await wait(sec * 1000);
  }
  stage.year(null); village.flush();
  if (!(need.ghost === 0 && ready.ghost)) { $('p-head').className = ''; $('p-head').textContent = 'Rowing over to the twin island…'; await until(() => need.ghost === 0 && ready.ghost); }
}
let lastHead = '';
function paper(y, before) {
  const n = y.numbers, ev = y.news, hungry = ev.filter(e => e.k === 'died' && e.hungry), wed = ev.filter(e => e.k === 'wed'), old = ev.filter(e => e.k === 'died' && e.age >= 92), born = ev.filter(e => e.k === 'born'), dip = ev.filter(e => e.k === 'diploma');
  const d = before ? n.bread / before.numbers.bread - 1 : 0, L = [];
  if (hungry.length > 1) L.push([9, `${hungry.length} people die of hunger`, 1]);
  if (hungry.length === 1) L.push([8, `${hungry[0].n}, ${hungry[0].age}, dies of hunger`, 1]);
  if (before && n.people < before.numbers.people * .94) L.push([7, `A hard year: ${n.deaths} graves`, 1]);
  if (born.length >= 4) L.push([6, `${born.length} babies in one year!`]);
  if (d > .035) L.push([5, `Bread goes up to ${fmt(n.bread, 2)} coins`]);
  if (d < -.05) L.push([5, `Bread falls to ${fmt(n.bread, 2)} coins`]);
  if (old.length) L.push([5, `${old[0].n} dies at ${old[0].age}, after a long life`]);
  if (wed.length > 1) L.push([4, `${wed.length} weddings: ${wed[0].n} and ${wed[0].m} dance first`]);
  if (wed.length === 1) L.push([3.5, `${wed[0].n} marries ${wed[0].m}`]);
  if (dip.length) L.push([3, `${dip[0].n} brings home a diploma`]);
  if (born.length) L.push([3, `Welcome, ${born.slice(0, 3).map(b => b.n).join(', ')}`]);
  L.push([0, 'A quiet year. The boats come and go']);
  const kind = t => t.replace(/[A-Z]\w+|[\d.,]+/g, ''); L.forEach(l => { if (kind(l[1]) === lastHead) l[0] -= 2.5; }); L.sort((a, b) => b[0] - a[0]); lastHead = kind(L[0][1]);
  $('p-year').textContent = `The Island Paper · year ${y.year}`; $('p-head').textContent = L[0][1]; $('p-head').className = L[0][2] ? 'sad' : '';
}
/* The numbers hang on the places they belong to */
function places(y) {
  const n = y.numbers, kids = y.people.filter(p => p[6]).length;
  stage.signs([['bakery', `bread ${fmt(n.bread, 2)}`, 7], ['manor', `richest fifth: ${fmt(n.top)}%`, -19], ['square', `${n.people} people, happiness ${fmt(n.happy)}`, 14], ['school', `${kids} ${kids === 1 ? 'student' : 'students'}`, 7],
    ['graveyard', starvedNow ? `${starvedNow} died of hunger` : 'no hunger graves', 17], ['field', `effort ${fmt(n.work)}`, 18]]);
}
function steps(n, sec = 0) {
  const c = $('steps'), w = c.clientWidth || 400, d = Math.min(2, devicePixelRatio || 1); c.width = w * d; c.height = 36 * d; const x = c.getContext('2d'), T = toy.tokens(), t0 = performance.now(), from = Math.max(0, n - 1), g = game;
  const at = i => 14 + (w - 28) * i / 10;
  const draw = () => {
    if (g !== game || $('years').classList.contains('hide') || c.dataset.n != n) return;
    const f = sec ? Math.min(1, (performance.now() - t0) / (sec * 1000)) : 1, p = from + (n - from) * f;
    x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, w, 36);
    x.lineCap = 'round'; x.lineWidth = 9; x.strokeStyle = T.sand; x.beginPath(); x.moveTo(at(0), 26); x.lineTo(at(10), 26); x.stroke();
    for (let i = 0; i <= 10; i++) toy.ellipse(x, at(i), 26, 3.2, 2.6, i <= p ? T.coral : T.earth);
    toy.peg(x, at(p), 26, { k: 3, color: T.coral, lift: f < 1 && !stage.reduced ? toy.hop(performance.now() / 1000, 0, 3) : 0 });
    if (f < 1) requestAnimationFrame(draw);
  };
  c.dataset.n = n; draw();
}

/* ---------------- what came of it ---------------- */
function luck(t, key) {
  if (!t) return '';
  const n = t[0] + t[1] + t[2], A = ASK[key], L = [[t[0], A[4][0]], [t[1], 'about the same'], [t[2], A[4][1]]].filter(x => x[0]).sort((a, b) => b[0] - a[0]);
  return L.length === 1 ? `Not just luck: played alone on ${n} test islands, the same card gave “${L[0][1]}” every time.`
    : `Luck has a say: played alone on ${n} test islands, the same card gave ${L.map(x => `“${x[1]}” ${x[0]} ${x[0] === 1 ? 'time' : 'times'}`).join(', ')}.`;
}
async function verdict() {
  const r = await engine('result', { id }), key = r.ask.key, A = ASK[key], g = game;
  dead.ghost.forEach(h => twin.bury(h)); twin.set(ready.ghost); stage.signs(null);
  const small = (v, u) => `${fmt(v, r.ask.dec)}${u === '%' ? '%' : ''}`, NAME = { people: 'people', births: 'babies born', starved: 'died of hunger', purse: 'days of bread saved', bread: 'coins for bread', work: 'effort', happy: 'happiness', top: 'owned by the richest fifth' }[key];
  const lab = v => key === 'top' ? `richest fifth: ${small(v, '%')}` : key === 'work' || key === 'happy' ? `${NAME} ${small(v)}` : `${small(v)} ${NAME}`;
  stage.compare(twin, stage.tall() ? [`You: ${small(r.mine, r.ask.unit)}`, `Twin: ${small(r.twin, r.ask.unit)}`] : [`Your island: ${lab(r.mine)}`, `Its twin: ${lab(r.twin)}`]);
  show('mission', 'stock', 'verdict');
  const size = Math.abs(r.delta), near = size < r.ask.band && size > r.ask.band * .85 && r.ask.dec, amount = fmt(size, r.ask.unit === '%' ? 1 : key === 'work' ? 1 : r.ask.dec + (near ? 1 : 0)), word = A[4][r.delta > 0 ? 1 : 0], zero = Math.abs(r.delta) < 1e-9;
  if (card) {
    $('v-title').textContent = r.right ? 'You saw it coming.' : r.truth === 0 ? 'It hardly mattered.' : 'Not what you expected.';
    const t = A[5] ? A[3](`${amount}`) + ` ${word}` : `${amount} ${word} ${A[3](amount).replace(/^\S+ /, '')}`;
    $('v-text').textContent = zero ? `“${card.title}” changed nothing here: both islands end the same.` : `Because of “${card.title}”: ${t} than on the twin.${r.truth === 0 ? ' That counts as about the same.' : ''}`;
    $('v-luck').textContent = luck(r.tests, key); $('v-won').textContent = r.right ? '+10' : '+0'; $('v-won').className = r.right ? 'yes' : ''; sound(r.right ? 'right' : 'wrong');
  } else {
    $('v-title').textContent = 'You let them be.'; $('v-text').textContent = 'The twin did the same, so the two islands are equal to the last crumb: same dice, same babies, same graves.';
    $('v-luck').textContent = 'That is why any difference you ever see here comes from your card.'; $('v-won').textContent = 'no bet'; $('v-won').className = '';
  }
  const HELD = { yes: '', small: 'Too small to count this time', no: 'Not this time: it went another way' };
  $('chain').replaceChildren(...r.chain.map((c, i) => {
    const li = el('li', '', c.held === 'yes' ? c.why : c.why), n = el('span', 'nums'), u = c.unit === '%' ? '%' : ''; li.style.animationDelay = 500 + i * 450 + 'ms';
    n.append(c.words + ': '); n.append(el('b', '', fmt(c.mine, c.dec) + u), ` (twin ${fmt(c.twin, c.dec)}${u})`); li.append(n); if (HELD[c.held]) li.append(el('em', '', HELD[c.held])); return li; }));
  $('chain').classList.toggle('hide', !r.chain.length); $('why').classList.toggle('hide', !r.why); $('why').onclick = () => maths(r);
  $('next').textContent = r.last ? 'See what you leave behind' : 'The next ten years';
  table.points = r.points; table.mission = r.mission; top(); layout();
  $('next').onclick = () => { if (g !== game) return; closeSheet(); stage.compare(null); if (r.last) finish().catch(trouble); else { table = r.table; season(); } };
}
function maths(r) {
  const b = $('sheetbody'); b.replaceChildren(el('h2', '', 'What the card changed'));
  b.append(el('p', '', 'Only a rule changed. The engine worked it out twice on the day you chose, with real people of your island.'));
  if (r.why.person) b.append(el('p', '', r.why.person));
  for (const l of r.why.lines) { const d = el('div', 'rule'), v = el('div', 'ba'); d.append(el('b', '', l.name), el('code', '', l.rule)); v.append(el('small', '', 'before '), l.before, el('small', '', '  after '), l.after); d.append(v); b.append(d); }
  b.append(el('h3', '', 'Card or luck?'), el('p', '', 'Effect of the card = your island − its twin. Everyone has the same dice on both islands, so a card that touches nobody gives exactly zero. But a small change can decide whether one baby is born, and that baby changes the next years. With about 110 people, the size of the difference is partly that kind of luck.'));
  b.append(el('h3', '', 'Everything, side by side'));
  const T = el('table', 'plain'); T.innerHTML = '<tr><th></th><th>you</th><th>twin</th></tr>';
  for (const [m, t, s, w, dec, u] of Object.values(r.all)) { const tr = el('tr'); tr.append(el('td', '', w)); for (const v of [m, t]) { const td = el('td', 'n', fmt(v, dec) + (u === '%' ? '%' : '')); if (s && v === m) td.style.fontWeight = 600; tr.append(td); } T.append(tr); }
  b.append(T, el('p', '', 'Bold: the difference is bigger than the luck band.')); openSheet();
}

/* ---------------- the end ---------------- */
async function finish() {
  const g = game; show('mission', 'stock', 'years'); layout(); steps(10); stage.signs(null);
  need.wild = (need.wild || 0) + wildLeft; const all = need.wild; wildLeft = 0; pump();
  $('p-year').textContent = 'Far away'; $('p-head').className = '';
  let skip = false; const speed = $('fast').onclick; $('fast').textContent = 'Do not wait'; $('fast').classList.remove('on'); $('fast').onclick = () => { skip = true; };
  while (need.wild > 0 && g === game && !skip) { $('p-head').textContent = `Rowing to the island no keeper ever touched… ${Math.round(100 * (1 - need.wild / Math.max(1, all)))}%`; await wait(150); }
  need.wild = 0; $('fast').onclick = speed; $('fast').textContent = 'Faster'; $('fast').classList.toggle('on', fast);
  if (g !== game) return;
  while (busy) await wait(30);
  const e = await engine('end', { id }), m = e.mission; let wild = null;
  if (e.scene) { wild = village.copy(); wild.homes.clear(); wild.folk.clear(); wild.graves = []; dead.wild.forEach(h => wild.bury(h)); wild.set(e.scene); }
  if (wild) stage.compare(wild, stage.tall() ? ['Yours', 'Untouched'] : ['Your island', 'The island no keeper touched']);
  show('mission', 'stock', 'end');
  $('stars').innerHTML = [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < m.stars ? 'on' : ''}" aria-hidden="true">${STAR}</svg>`).join(''); $('stars').setAttribute('aria-label', `${m.stars} of 3 stars`);
  for (let i = 0; i < m.stars; i++) setTimeout(() => sound('star'), i * 260);
  $('e-title').textContent = !m.kept ? 'Full, but not happy enough' : ['They managed, in spite of you', 'A decent keeper', 'A wise keeper', 'They will sing about you'][m.stars];
  const u = m.unit === '%' ? '%' : '', dec = m.id === 'glad' ? 1 : 0, w = { full: 'people live here', fed: 'people died of hunger in your 80 years', equal: 'of everything belongs to the richest fifth', glad: 'is the average happiness' }[m.id];
  $('e-text').textContent = `${fmt(m.value, dec)}${u} ${w}.` + (e.wild ? ` On the island no keeper ever touched: ${fmt(e.wild.value, dec)}${u}.` : '') + (m.kept ? '' : ` But happiness is ${fmt(m.happy)}, below ${m.warm}.`);
  $('e-sum').innerHTML = `Mission <b>${m.points}</b> of 100, bets <b>${e.points}</b> of 80 (${e.right} right): <b>${e.total} points</b>`;
  $('e-both').replaceChildren(...(e.both || []).map(([words, d, unit, a, b]) => { const s = el('span', '', words), x = unit === '%' ? '%' : ''; s.append(el('b', '', `${fmt(a, d)}${x}, untouched ${fmt(b, d)}${x}`)); return s; }));
  $('e-cards').replaceChildren(...e.played.map(p => { const s = el('span', p.right ? '' : 'no', p.title); s.title = p.card ? (p.right ? 'right bet' : 'wrong bet') : 'no card'; if (p.right) s.append(' ✓'); return s; }));
  layout();
}
$('fresh').onclick = () => cover(1 + Math.floor(Math.random() * 99999)).catch(trouble);
$('again').onclick = () => cover(seedNow).catch(trouble);

/* ---------------- the mission's path: a peg walks towards three stars ---------------- */
function rail(m) {
  const c = $('rail'), w = c.clientWidth || 270, d = Math.min(2, devicePixelRatio || 1); c.width = w * d; c.height = 44 * d; const x = c.getContext('2d'), T = toy.tokens(); x.setTransform(d, 0, 0, d, 0, 0);
  const lo = m.zero, hi = m.lines[2] + (m.lines[2] - lo) * .08, at = v => 12 + (w - 30) * Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
  x.lineCap = 'round'; x.lineWidth = 7; x.strokeStyle = T.sand; x.beginPath(); x.moveTo(12, 28); x.lineTo(w - 14, 28); x.stroke();
  const p = at(m.value); x.strokeStyle = T.money; x.beginPath(); x.moveTo(12, 28); x.lineTo(p, 28); x.stroke();
  m.lines.forEach((v, i) => { const X = at(v), on = i < m.stars; x.save(); x.translate(X - 8.5, 19); x.scale(.72, .72); x.fillStyle = on ? T.money : T.stone; x.fill(new Path2D(STAR.match(/d="([^"]+)"/)[1])); x.restore(); toy.label(x, String(v), X, 43, { size: 11, align: 'center', color: T.inkSoft }); });
  toy.peg(x, p, 29, { k: 3, color: T.coral });
  const u = m.unit === '%' ? '%' : ''; $('m-now').textContent = m.id === 'fed' ? `${fmt(m.value)} died of hunger` : m.id === 'full' ? `${fmt(m.value)} people` + (m.kept ? '' : `, happiness ${fmt(m.happy)}`) : m.id === 'equal' ? `richest fifth: ${fmt(m.value)}${u}` : `happiness ${fmt(m.value, 1)}`;
  c.setAttribute('role', 'img'); c.setAttribute('aria-label', `${m.text} Now ${fmt(m.value)}, stars at ${m.lines.join(', ')}`);
}

/* ---------------- how to read ---------------- */
function openSheet() { $('sheet').classList.remove('hide'); $('sheet').scrollTop = 0; $('shut').focus(); }
function closeSheet() { $('sheet').classList.add('hide'); }
$('shut').onclick = closeSheet; addEventListener('keydown', e => { if (e.key === 'Escape') closeSheet(); });
$('help').onclick = () => {
  const b = $('sheetbody'), T = toy.tokens(); b.replaceChildren(el('h2', '', 'How to read the island'));
  const key = (draw, text) => { const r = el('div', 'key'), c = el('canvas'); c.width = 192; c.height = 132; const x = c.getContext('2d'); x.setTransform(6, 0, 0, 6, 0, 0); draw(x); r.append(c, el('span', '', text)); b.append(r); };
  key(x => [0, 2, 4].forEach((h, i) => toy.peg(x, 7 + i * 9, 17, { k: 1.8, color: T.happy[h] })), 'A peg is a person. Blue is unhappy, yellow in between, coral happy. Small pegs are children, white heads are over 65.');
  key(x => { toy.home(x, 9, 17, 1); toy.home(x, 23, 17, 4); }, 'A home shows its wealth per person against the middle home of the day: ruin, shack, house, nice house, manor. Smoke: everybody there has eaten.');
  key(x => { toy.grave(x, 10, 17, 1.8); toy.grave(x, 23, 17, 1.8); toy.icon(x, 'loaf', 23, 12, .3); }, 'A grave is a death. With a loaf on it, that person died of hunger. The yard keeps the last 42.');
  key(x => { toy.heart(x, 10, 11, 2.4); toy.peg(x, 22, 17, { k: 1.8, need: 2, t: 0 }); }, 'A heart is a birth or a wedding. A loaf in a bubble is someone hungry today.');
  b.append(el('p', '', 'The signs on the island: a day of bread, in coins; how hard people work, out of 100; happiness, out of 100; how much of everything the richest fifth of the people owns; who died of hunger in these ten years.'));
  b.append(el('h3', '', 'What is real'), el('p', '', 'Every birth, wedding, death, price and coin comes from the Life Sim engine, whose equations are not changed by the game. A card changes a few numbers of those rules. One number is different from the lab for the whole game: bread gets dearer faster when the island is crowded (η = 2, not 1).'));
  b.append(el('h3', '', 'What the game invents'), el('p', '', 'The favours, the points, the names, the messenger, the walks through the streets and the seasons of the year.'));
  openSheet();
};

/* the island keeps the part of the screen the papers leave free */
function layout() {
  requestAnimationFrame(() => {
    const phone = innerWidth <= 820, at = ['deal', 'bet', 'years', 'verdict', 'end'].find(i => !$(i).classList.contains('hide'));
    if (!at) return stage.box({ t: phone ? 56 : 84, b: Math.min(innerHeight - document.querySelector('.lead').getBoundingClientRect().top, innerHeight * .68), l: 0, r: 0 });
    const h = innerHeight - $(at).getBoundingClientRect().top, cap = innerHeight * (phone ? .68 : at === 'verdict' ? .62 : .56);
    stage.box({ t: phone ? 142 : at === 'verdict' || at === 'end' ? 34 : 16, b: Math.min(at === 'deal' && !phone ? h * .82 : h, cap), l: 0, r: 0 });
  });
}
new ResizeObserver(() => { layout(); if (table && !$('mission').classList.contains('hide')) rail(table.mission); }).observe($('app'));

const asked = Number(new URLSearchParams(location.search).get('seed'));
connect('keeper', note => { $('wait').textContent = note; }).then(e => { engine = e; return cover(asked > 0 ? asked : 1 + Math.floor(Math.random() * 99999)); }).catch(trouble);
