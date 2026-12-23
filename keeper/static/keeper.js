// The Keeper: one card every ten years, one bet, two islands. All numbers come from keeper/game.py (rules: keeper/RULES.md).
import { connect } from './engine.js';
import * as toy from '../kit/lib/toy.js';
import { openSaves } from './saves.js';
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
  old: ['will more people be over 65', 'Fewer old people', 'More old people', d => `${d} ${d === '1' ? 'person' : 'people'} over 65`, ['fewer', 'more']],
  scholars: ['will more diplomas have been earned', 'Fewer diplomas', 'More diplomas', d => `${d} ${d === '1' ? 'diploma' : 'diplomas'}`, ['fewer', 'more']],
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
let engine, game = 0, id, table, village, card = null, scene, twin = null, seedNow, last = null, starvedNow = 0, fast = false, stake = 1;
/* what the engine has lived this season: ready.now and ready.ghost are lists of years, ahead keeps the years of a card being thought about */
let ready = { now: [], ghost: [] }, ahead = {}, playing = false, thinking = false, wildLeft = 0, waiting = [], busy = false, rate = 400;

function trouble(e) { console.error(e); $('oops').textContent = `The island stopped: ${e.message}. Reload the page to go on.`; $('oops').classList.remove('hide'); }

/* every game is kept (saves.js): the seed and the choices are enough to live it again. A reload goes on with the game of this tab. */
const KEY = 'keeper-open';
let saves, saved = null;
function keep() { if (saved) saves.put(saved); try { saved ? sessionStorage.setItem(KEY, saved.key) : sessionStorage.removeItem(KEY); } catch { /* private window: a reload shows the cover */ } }
function kept() { try { const k = sessionStorage.getItem(KEY); return saves.all.find(s => s.key === k) || null; } catch { return null; } }

/** The next year the page will need. The twin first: it is needed whatever you play. A card is lived ahead once you look at its bet. */
function job() {
  const now = ready.now, ghost = ready.ghost;
  if (playing && now !== ghost && now.length < 10 && now.length <= ghost.length) return { who: 'now', card: card.id, n: now.length, to: now };
  if (ghost.length < 10) return { who: 'ghost', n: ghost.length, to: ghost };
  if (playing && now !== ghost && now.length < 10) return { who: 'now', card: card.id, n: now.length, to: now };
  if (thinking && (ahead[card.id] ||= []).length < 10) return { who: 'now', card: card.id, n: ahead[card.id].length, to: ahead[card.id] };
  return wildLeft > 0 ? { who: 'wild' } : null;
}
async function pump() {
  if (busy) return;
  busy = true; const g = game;
  try {
    for (let j; g === game && (j = job());) {
      const { to, ...ask } = j, t0 = performance.now(), y = await engine('year', { id, ...ask }); if (g !== game) break;
      rate += (performance.now() - t0 - rate) * .3;
      if (to) to.push(y); else wildLeft = y.left;
      waiting = waiting.filter(w => !w.test() || (w.go(), false));
    }
  } catch (e) { trouble(e); }
  busy = false;
}
const until = test => test() ? Promise.resolve() : new Promise(go => { waiting.push({ test, go }); pump(); });
const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

/** Show an island as the engine left it. */
function put(o) {
  scene = last = o.scene; table = o.table; wildLeft = table.wild_left; twin = null; card = null; playing = thinking = false; ready = { now: [], ghost: [] }; ahead = {}; starvedNow = 0;
  village = stage.restart(); village.sounds = sound; village.set(scene); (o.graves || []).forEach(h => village.bury(h)); stage.signs(null); stage.compare(null);
}
async function halt() { game++; playing = thinking = false; waiting = []; while (busy) await wait(40); return game; }
async function land(seed) {
  $('wait').textContent = 'The settlers are landing…'; $('missions').replaceChildren(); const g = await halt(); seedNow = seed; id = newId();
  const o = await engine('new', { seed, id, mission: 'full' }); if (g !== game) return;
  put(o); pump();
}
/** Go on where the page was closed. The local server still has the island; otherwise it lives its years again, with the same choices. */
async function goOn() {
  show('cover'); $('shelf').replaceChildren(); $('missions').replaceChildren(); $('leave').classList.add('hide'); $('wait').textContent = 'Rowing back to your island…'; layout(); keep();
  const g = await halt(); id = saved.id; seedNow = saved.seed;
  let s = await engine('resume', { id });
  if (!s) {
    id = saved.id = newId(); put(await engine('new', { seed: saved.seed, id, mission: saved.mission }));
    let year = 1; const back = async who => { for (let n = 0; n < 10; n++) { await engine('year', { id, who, n }); if (who === 'now') $('wait').textContent = `Living your island's years again… year ${++year}`; } };
    for (const [i, m] of saved.moves.entries()) {
      if (m.others) await engine('others', { id });
      await engine('play', { id, card: m.card, guess: m.guess, stake: m.stake });
      if (i === saved.moves.length - 1 && !m.twin) break;
      await back('now'); if (!m.twin && m.card) await back('ghost');
      await engine('result', { id, twin: m.twin });
    }
    if (saved.others) await engine('others', { id });
    s = await engine('resume', { id }); keep();
  }
  if (g !== game) return;
  put(s);
  if (s.over) return finish();
  ready.ghost = s.ghost;
  if (s.card === null) return season();
  card = table.cards.find(c => c.id === s.card) || null; stake = s.stake; ready.now = card ? s.now : ready.ghost; twin = village.copy(); playing = true; pump(); top();
  await years(s.guess); await verdict();
}
async function cover(seed) {
  show('cover'); $('leave').classList.add('hide'); saved = null; keep(); stage.compare(null); shelf(); layout();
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
  sound('card'); table = await engine('mission', { id, mission }); saved = { v: 3, key: newId(), id, seed: seedNow, mission, name: table.mission.name, season: 1, moves: [] }; keep();
  season();
}

/* ---------------- a season ---------------- */
function top() {
  const m = table.mission; $('m-name').textContent = m.name; rail(m);
  $('yearno').textContent = 'Year ' + last.year; $('seasonno').textContent = `season ${table.season} of ${table.of}`;
  $('purse').textContent = table.purse; $('points').textContent = table.points;
}
function season() {
  card = null; playing = thinking = false; twin = village.copy(); pump();
  show('mission', 'stock', 'deal'); $('leave').classList.remove('hide'); top(); places(last);
  deal();
}
function deal() {
  const g = game; $('hand').replaceChildren(); $('pass').classList.add('hide'); $('others').classList.add('hide'); $('dealsay').textContent = 'A messenger is coming…'; layout();
  stage.messenger(() => {
    if (g !== game) return;
    $('dealsay').textContent = table.mission.id === 'fed' && table.season === table.of / 2 + 1 ? 'The last 40 years begin: from now on, every hunger death counts.' : 'Play one card. What it changes stays changed.';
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
  card = c; thinking = true; pump(); sound('card'); show('mission', 'stock', 'bet');
  const q = c.ask, A = ASK[q.key], f = face(c), most = Math.max(0, Math.min(table.stake, table.purse - c.cost)); f.tabIndex = -1; f.disabled = false; $('betcard').replaceChildren(f);
  $('betname').textContent = `You play “${c.title}”`;
  $('betq').textContent = `In ten years, ${A[0]} than on a twin island without this card?`;
  const now = q.before == null ? '' : q.flow ? `In the last ten years: ${fmt(q.before, q.dec)}. ` : `Today, ${q.words}: ${fmt(q.before, q.dec)}${q.unit === '%' ? '%' : q.unit ? ' ' + q.unit : ''}. `;
  $('betnow').textContent = `${now}“About the same” means less than ${fmt(q.band, q.band < 1 ? (q.band < .1 ? 2 : 1) : q.band % 1 ? 1 : 0)} apart.`;
  const pick = n => {
    stake = Math.min(n, most);
    $('stake').replaceChildren(el('span', '', 'Your stake'), ...[0, 1, 2, 3].map(k => { const b = el('button', 'chip', k ? '' : 'none'); for (let i = 0; i < k; i++) b.append(el('i', 'disc')); b.setAttribute('aria-pressed', k === stake); b.setAttribute('aria-label', `${k} favours`); b.disabled = k > most; b.onclick = () => { pick(k); wish = k; }; return b; }),
      el('small', '', stake ? `Right: 10 points and ${2 * stake} favours back. Wrong: ${stake === 1 ? 'it is' : 'they are'} gone.` : 'Right: 10 points.'));
  };
  pick(wish);
  $('answers').replaceChildren(...[[-1, A[1]], [0, 'About the same'], [1, A[2]]].map(([v, text]) => {
    const b = el('button', 'answer'); b.innerHTML = `<svg viewBox="0 0 24 22" aria-hidden="true">${ARROW[v]}</svg>`; b.append(text); b.onclick = () => go(v); return b; }));
  layout();
}
let wish = 1;                                              // the stake the player likes: proposed again next time
$('back').onclick = () => { card = null; thinking = false; show('mission', 'stock', 'deal'); layout(); };
$('others').onclick = async () => { $('others').classList.add('hide'); const g = game; try { const t = await engine('others', { id }); if (g !== game) return; table = t; saved.others = true; keep(); top(); deal(); } catch (e) { trouble(e); } };
$('pass').onclick = () => { card = null; go(0); };

async function go(guess) {
  if ($('app').dataset.busy) return; $('app').dataset.busy = 1;
  try {
    sound('card'); stage.dismiss();
    const g = game, c = card; ready.now = c ? ahead[c.id] ||= [] : ready.ghost; stake = c ? stake : 0; thinking = false; playing = true;
    const r = await engine('play', { id, card: c && c.id, guess, stake }); if (g !== game) return;
    saved.moves.push({ card: c && c.id, guess, stake, others: saved.others }); delete saved.others; keep();
    table.purse = r.purse; top(); bump(); pump(); await years(guess); await verdict();
  } catch (e) { trouble(e); } finally { delete $('app').dataset.busy; }
}
function bump() { const p = $('purse').parentElement; p.classList.remove('bump'); void p.offsetWidth; p.classList.add('bump'); }

/* ---------------- ten years ---------------- */
$('fast').onclick = () => { fast = !fast; $('fast').setAttribute('aria-pressed', fast); $('fast').classList.toggle('on', fast); if (!fast) $('fast').textContent = 'Faster'; else if (slow) $('fast').textContent = BUSY; };
let slow = false; const BUSY = 'Working it out…';           // the engine, not the page, sets the pace
async function years(guess) {
  const g = game, start = last, mission = table.mission.id, q = card && card.ask;
  show('mission', 'stock', 'years'); $('leave').classList.remove('hide'); starvedNow = 0; news = null;
  $('p-year').textContent = `The Island Paper · year ${last.year}`; $('p-head').className = ''; $('p-head').textContent = card ? `The keeper has decided: “${card.title}”` : 'The keeper lets everyone be';
  $('race').classList.toggle('hide', !card); $('fast').classList.toggle('hide', !card);
  if (card) { const A = ASK[q.key]; $('raceline').replaceChildren(q.words + '. You bet: ', el('b', '', guess ? A[4][guess > 0 ? 1 : 0] : 'about the same')); if (stake) $('raceline').append(' ', ...Array.from({ length: stake }, () => el('i', 'disc'))); }
  else $('raceline').textContent = 'No card, no bet: the twin lives the very same years.';
  layout(); const run = card && race(q, start);
  await wait(card ? 700 : 350);
  for (let i = 0; i < 10; i++) {
    if (fast && !(ready.now.length > i && ready.ghost.length > i)) $('fast').textContent = BUSY;
    await until(() => ready.now.length > i && ready.ghost.length > i); if (g !== game) return;
    /* where the engine is slow (in a browser alone) the years take a little longer instead of stopping in the middle */
    const left = 10 - ready.now.length + (card ? 10 - ready.ghost.length : 0), least = !card ? .25 : fast ? .4 : .9, sec = Math.max(least, Math.min(3, left * rate / 1000 / (10 - i)));
    slow = left > 0 && sec > .5; $('fast').textContent = fast && slow ? BUSY : 'Faster'; $('fast').title = fast && slow ? 'The island is being worked out: this is as fast as it can go' : '';
    const y = ready.now[i], before = i ? ready.now[i - 1] : start; starvedNow += y.numbers.starved;
    village.live(y, sec); stage.year(sec); last = y; places(y); $('yearno').textContent = 'Year ' + y.year; rail(y.goal[mission]); paper(y, before, start, i === 9);
    if (run) run(y.numbers[q.key], ready.ghost[i].numbers[q.key], sec);
    await wait(sec * 1000); if (g !== game) return;
  }
  stage.year(null); village.flush(); if (card) await wait(stage.reduced ? 200 : 500);
}
let lastHead = '', news = null;
/** The front page changes at most every 1.7 seconds: it keeps the biggest news since the last one. */
function paper(y, before, start, end) {
  const t = performance.now(), top = headline(y, before, start);
  if (!news || !news.best || top[0] > news.best[0]) news = { at: news ? news.at : 0, best: [top[0], top[1], !!top[2], y.year] };
  if (t - news.at < 1700 && !end) return;
  const [, text, sad, year] = news.best; news = { at: t, best: null };
  lastHead = kind(text); $('p-year').textContent = `The Island Paper · year ${year}`; $('p-head').textContent = text; $('p-head').className = sad ? 'sad' : '';
}
const kind = t => t.replace(/[A-Z]\w+|[\d.,]+/g, '');
function headline(y, before, start) {
  const n = y.numbers, ev = y.news, hungry = ev.filter(e => e.k === 'died' && e.hungry), wed = ev.filter(e => e.k === 'wed'), old = ev.filter(e => e.k === 'died' && e.age >= 92), born = ev.filter(e => e.k === 'born'), dip = ev.filter(e => e.k === 'diploma');
  const b0 = before.numbers.bread, d = b0 ? n.bread / b0 - 1 : 0, L = [];
  if (hungry.length > 1) L.push([9, `${hungry.length} people die of hunger`, 1]);
  if (hungry.length === 1) L.push([8, `${hungry[0].n}, ${hungry[0].age}, dies of hunger`, 1]);
  if (n.people < before.numbers.people * .94) L.push([7, `A hard year: ${n.deaths} graves`, 1]);
  if (born.length >= 4) L.push([6, `${born.length} babies in one year!`]);
  if (d > .035) L.push([5, `Bread ${n.bread > start.numbers.bread ? 'goes up' : 'creeps back up'} from ${fmt(b0, 2)} to ${fmt(n.bread, 2)} coins`]);
  if (d < -.05) L.push([5, `Bread falls from ${fmt(b0, 2)} to ${fmt(n.bread, 2)} coins`]);
  if (old.length) L.push([5, `${old[0].n} dies at ${old[0].age}, after a long life`]);
  if (wed.length > 1) L.push([4, `${wed.length} weddings: ${wed[0].n} and ${wed[0].m} dance first`]);
  if (wed.length === 1) L.push([3.5, `${wed[0].n} marries ${wed[0].m}`]);
  if (dip.length) L.push([3, `${dip[0].n} brings home a diploma`]);
  if (born.length) L.push([3, `Welcome, ${born.slice(0, 3).map(b => b.n).join(', ')}`]);
  L.push([0, 'A quiet year. The boats come and go']);
  L.forEach(l => { if (kind(l[1]) === lastHead) l[0] -= 2.5; }); return L.sort((a, b) => b[0] - a[0])[0];
}
/* The numbers hang on the places they belong to */
function places(y) {
  const n = y.numbers, kids = y.people.filter(p => p[6]).length;
  stage.signs([['bakery', `bread ${fmt(n.bread, 2)}`, 7], ['manor', `richest fifth: ${fmt(n.top, 1)}%`, -19], ['square', `${n.people} people, happiness ${fmt(n.happy, 1)}`, 14], ['school', `${kids} ${kids === 1 ? 'student' : 'students'}`, 7],
    ['graveyard', starvedNow ? `${starvedNow} died of hunger` : 'no hunger graves', 17], ['field', `effort ${fmt(n.work)}`, 18]]);
}
/**
 * The race: two pegs hike the number you bet on, year by year, you in coral, the twin in pale blue. The twin's path is as wide as
 * "about the same" (the luck band): on the path is a tie. What adds up (births, hunger deaths) is counted from the first of the ten years.
 */
function race(q, start) {
  const c = $('race'), g = game, d = Math.min(2, devicePixelRatio || 1), x = c.getContext('2d'), T = toy.tokens(), v0 = q.flow ? 0 : start.numbers[q.key], you = [v0], twin = [v0], u = q.unit === '%' ? '%' : '';
  let from = 0, t0 = 0, sec = 0, lo = null, hi = null, W = 0, H = 0;
  const size = () => { W = c.clientWidth; H = c.clientHeight; c.width = W * d; c.height = H * d; };
  const val = (L, p) => { const i = Math.min(L.length - 1, Math.floor(p)), j = Math.min(L.length - 1, i + 1); return L[i] + (L[j] - L[i]) * (p - i); };
  const draw = () => {
    if (g !== game || $('years').classList.contains('hide')) return;
    if (c.clientWidth !== W || c.clientHeight !== H) size();
    const p = stage.reduced || !sec ? you.length - 1 : from + Math.min(1, (performance.now() - t0) / (sec * 1000)), xs = i => 30 + (W - 92) * i / 10;
    const seen = [...you.slice(0, Math.floor(p) + 1), ...twin.slice(0, Math.floor(p) + 1), val(you, p), val(twin, p)], mid = (Math.min(...seen) + Math.max(...seen)) / 2, half = Math.max(2.5 * q.band, (Math.max(...seen) - Math.min(...seen)) / 2 + q.band);
    const k = lo == null || stage.reduced ? 1 : .12; lo = lo == null ? mid - half : lo + (mid - half - lo) * k; hi = hi == null ? mid + half : hi + (mid + half - hi) * k;
    const ys = v => H - 34 - (H - 76) * (v - lo) / (hi - lo), pts = L => { const P = []; for (let i = 0; i <= Math.floor(p); i++) P.push([xs(i), ys(L[i])]); P.push([xs(p), ys(val(L, p))]); return P; };
    const A = pts(you), B = pts(twin), w = Math.max(4, (ys(0) - ys(q.band)) * 2), line = (P, width, color, dash) => { x.lineWidth = width; x.strokeStyle = color; x.setLineDash(dash || []); x.beginPath(); P.forEach(([a, b], i) => i ? x.lineTo(a, b) : x.moveTo(a, b)); x.stroke(); };
    x.setTransform(d, 0, 0, d, 0, 0); x.fillStyle = T.seaTop; x.fillRect(0, 0, W, H); x.lineJoin = x.lineCap = 'round';
    const hill = (P, color) => { x.fillStyle = color; x.beginPath(); x.moveTo(0, H); x.lineTo(0, P[0][1]); P.forEach(([a, b]) => x.lineTo(a, b)); x.lineTo(P.at(-1)[0] + 16, H); x.closePath(); x.fill(); };
    hill(B, toy.mix(T.grass2, T.seaTop, .5)); hill(A, T.grass2);
    for (let i = 0; i <= 10; i++) toy.ellipse(x, xs(i), H - 9, 3.4, 2.4, i <= p + 1e-6 ? T.coral : T.stone);
    x.globalAlpha = .8; line(B, w, T.sand); x.globalAlpha = 1; line(B, 2, T.stoneShade, [2, 6]); line(A, 5, T.wood); line(A, 1.6, T.woodLight, [1, 7]);
    const [ax, ay] = A.at(-1), [bx, by] = B.at(-1), hop = i => p < 10 && sec && !stage.reduced ? toy.hop(performance.now() / 1000, i, 3) : 0, n = Math.round(p), up = ay <= by;
    toy.peg(x, bx - 5, by, { k: 2.9, color: T.happy[0], sex: 1, lift: hop(1) }); toy.peg(x, ax + 5, ay, { k: 3.3, color: T.coral, lift: hop(0) });
    const tag = (name, L, X, Y, above) => { const text = `${name} ${fmt(L[n], q.dec)}${u}`; x.font = `600 14px ${T.font}`; const half = x.measureText(text).width / 2 + 6; toy.nameTag(x, text, Math.max(half, Math.min(W - half, X)), above ? Math.max(15, Y - 27) : Math.min(H - 18, Y + 20), 14); };
    tag('Twin', twin, bx, by, !up); tag('You', you, ax, ay, up);
    if (!stage.reduced) requestAnimationFrame(draw);
  };
  size(); draw();
  return (a, b, s) => { from = you.length - 1; you.push(q.flow ? you.at(-1) + a : a); twin.push(q.flow ? twin.at(-1) + b : b); t0 = performance.now(); sec = s; if (stage.reduced) draw(); };
}

/* ---------------- what came of it ---------------- */
function luck(t, key, truth) {
  if (!t) return '';
  const n = t[0] + t[1] + t[2], A = ASK[key], L = [[t[0], A[4][0]], [t[1], 'about the same'], [t[2], A[4][1]]].filter(x => x[0]).sort((a, b) => b[0] - a[0]), usual = t[truth + 1] === Math.max(...t);
  const told = L.length === 1 ? `“${L[0][1]}” every time` : L.map(x => `“${x[1]}” ${x[0]} ${x[0] === 1 ? 'time' : 'times'}`).join(', ');
  return `${!usual ? `This time it was luck${table.season > 1 ? ', or your earlier cards' : ''}` : L.length === 1 ? 'Not just luck' : 'Luck has a say'}: played alone on ${n} test islands, the same card gave ${told}.`;
}
const WISH = { people: v => `${fmt(v)} ${v === 1 ? 'person' : 'people'}`, starved: v => `${fmt(v)} died of hunger`, top: v => `the richest fifth own ${fmt(v, 1)}%`, happy: v => `happiness ${fmt(v, 1)}` };
async function verdict() {
  const g = game, r = await engine('result', { id }), key = r.ask.key, A = ASK[key]; if (g !== game) return;
  Object.assign(saved.moves.at(-1), { twin: r.sums }); saved.season = saved.moves.length + !r.last; keep(); playing = false;
  for (const y of ready.ghost) for (const e of y.news) if (e.k === 'died') twin.bury(e.hungry);
  twin.set(ready.ghost.at(-1), false, village); stage.signs(null);
  ahead = {}; ready = r.last ? { now: Array(10), ghost: Array(10) } : { now: [], ghost: [] }; pump();        // the next twin starts to live while you read
  const small = (v, u) => `${fmt(v, r.ask.dec)}${u === '%' ? '%' : ''}`, NAME = { people: 'people', births: 'babies born', starved: 'died of hunger', purse: 'days of bread saved', bread: 'coins for bread', old: 'people over 65', scholars: 'diplomas', work: 'effort', happy: 'happiness', top: 'owned by the richest fifth' }[key];
  const lab = v => key === 'top' ? `richest fifth: ${small(v, '%')}` : key === 'work' || key === 'happy' ? `${NAME} ${small(v)}` : `${small(v)} ${NAME}`;
  stage.compare(twin, stage.tall() ? [`You: ${small(r.mine, r.ask.unit)}`, `Twin: ${small(r.twin, r.ask.unit)}`] : [`Your island: ${lab(r.mine)}`, `Its twin: ${lab(r.twin)}`]);
  show('mission', 'stock', 'verdict'); $('verdict').scrollTop = 0;
  const size = Math.abs(r.delta), same = Object.values(r.all).every(v => v[0] === v[1]), amount = fmt(size, r.ask.dec), word = A[4][r.delta > 0 ? 1 : 0], zero = Math.abs(r.delta) < 1e-9;
  if (card) {
    $('v-title').textContent = r.right ? 'You saw it coming.' : r.truth === 0 ? 'It hardly mattered.' : 'Not what you expected.';
    const t = A[5] ? A[3](`${amount}`) + ` ${word}` : `${amount} ${word} ${A[3](amount).replace(/^\S+ /, '')}`;
    $('v-text').textContent = zero ? same ? `“${card.title}” changed nothing here: every number is the same on both islands.` : `“${card.title}” did not move this number: it is the same on both islands.` : `Because of “${card.title}”: ${t} than on the twin.${r.truth === 0 ? ' That counts as about the same.' : ''}`;
    $('v-luck').textContent = luck(r.tests, key, r.truth); $('v-won').textContent = r.right ? '+10 points' : '+0 points'; $('v-won').className = r.right ? 'yes' : '';
    if (r.stake) $('v-won').append(el('small', '', r.right ? `${r.back} favours back` : `${r.stake} ${r.stake === 1 ? 'favour' : 'favours'} lost`)); sound(r.right ? 'right' : 'wrong');
  } else {
    $('v-title').textContent = 'You let them be.'; $('v-text').textContent = 'The twin did the same, so the two islands are equal to the last crumb: same dice, same babies, same graves.';
    $('v-luck').textContent = 'That is why any difference you ever see here comes from your card.'; $('v-won').textContent = 'no bet'; $('v-won').className = '';
  }
  const W = WISH[r.wish[0]]; $('v-wish').replaceChildren('For your wish: ', el('b', '', W(r.wish[1])), `, twin ${W(r.wish[2]).match(/[\d.,]+%?/)[0]}`); if (!r.mission.kept) $('v-wish').append(`. But happiness is ${fmt(r.mission.happy, 1)}, and it must be ${r.mission.warm} or more`);
  const HELD = { yes: w => w, small: w => `Usually: “${w}” Here it was too small to count.`, no: w => `Usually: “${w}” But not here.` };
  $('chain').replaceChildren(...r.chain.map((c, i) => {
    const li = el('li', c.held, HELD[c.held](c.why)), n = el('span', 'nums'), u = c.unit === '%' ? '%' : ''; li.style.animationDelay = 500 + i * 450 + 'ms';
    n.append(c.words + ': '); n.append(el('b', '', fmt(c.mine, c.dec) + u), ` (twin ${fmt(c.twin, c.dec)}${u})`); li.append(n); return li; }));
  $('chain').classList.toggle('hide', !r.chain.length); $('why').classList.toggle('hide', !r.why); $('why').onclick = () => maths(r);
  $('next').textContent = r.last ? 'See what you leave behind' : 'The next ten years';
  table.points = r.points; table.mission = r.mission; table.purse = r.purse; top(); if (r.back) bump(); layout();
  $('next').onclick = () => { if (g !== game) return; closeSheet(); stage.compare(null); if (r.last) finish().catch(trouble); else { table = r.table; season(); } };
}
/** Letters after _ go below the line, what follows ^ goes above it. */
function formula(box, s) {
  s = s.replace(/κ([SE])/g, 'κ_$1');
  for (let i = 0, m; i < s.length;) {
    const rest = s.slice(i + 1);
    if (s[i] === '_' && (m = /^[A-Za-z]+/.exec(rest))) { box.append(el('sub', '', m[0])); i += 1 + m[0].length; }
    else if (s[i] === '^') {
      let n = 0, deep = 0;
      if (rest[0] === '(') do { deep += rest[n] === '(' ? 1 : rest[n] === ')' ? -1 : 0; n++; } while (deep && n < rest.length); else n = /^[^\s()]*/.exec(rest)[0].length;
      box.append(formula(el('sup'), rest[0] === '(' ? rest.slice(1, n - 1) : rest.slice(0, n))); i += 1 + n;
    } else { box.append(s[i]); i++; }
  }
  box.normalize(); return box;
}
function maths(r) {
  const b = $('sheetbody'); b.replaceChildren(el('h2', '', 'What the card changed'));
  b.append(el('p', '', 'Only a rule changed. The engine worked it out twice on the day you chose, with real people of your island.'));
  if (r.why.person) b.append(formula(el('p'), r.why.person));
  for (const l of r.why.lines) { const d = el('div', 'rule'), v = el('div', 'ba'); d.append(el('b', '', l.name), formula(el('code'), l.rule)); v.append(el('small', '', 'before '), l.before, el('small', '', '  after '), l.after); d.append(v); b.append(d); }
  b.append(el('h3', '', 'Card or luck?'), el('p', '', 'Effect of the card = your island − its twin. Everyone has the same dice on both islands, so a card that touches nobody gives exactly zero. But a small change can decide whether one baby is born, and that baby changes the next years. With about 110 people, the size of the difference is partly that kind of luck.'));
  b.append(el('h3', '', 'Everything, side by side'));
  const T = el('table', 'plain'); T.innerHTML = '<tr><th></th><th>you</th><th>twin</th></tr>';
  for (const [m, t, s, w, dec, u] of Object.values(r.all)) { const tr = el('tr'); tr.append(el('td', '', w)); for (const v of [m, t]) { const td = el('td', 'n', fmt(v, dec) + (u === '%' ? '%' : '')); if (s && v === m) td.style.fontWeight = 600; tr.append(td); } T.append(tr); }
  b.append(T, el('p', '', 'Bold: the difference is bigger than the luck band.')); openSheet();
}

/* ---------------- the end ---------------- */
async function finish() {
  const g = game; show('mission', 'stock', 'years'); $('leave').classList.add('hide'); $('race').classList.add('hide'); $('fast').classList.remove('hide'); $('raceline').textContent = ''; top(); layout(); stage.signs(null);
  ready.ghost = ready.now = Array(10); const all = wildLeft; pump();
  $('p-year').textContent = 'Far away'; $('p-head').className = '';
  let skip = false; const speed = $('fast').onclick; $('fast').textContent = 'Do not wait'; $('fast').classList.remove('on'); $('fast').onclick = () => { skip = true; };
  while (wildLeft > 0 && g === game && !skip) { $('p-head').textContent = `Rowing to the island no keeper ever touched… ${Math.round(100 * (1 - wildLeft / Math.max(1, all)))}%`; await wait(150); }
  wildLeft = 0; $('fast').onclick = speed; $('fast').textContent = 'Faster'; $('fast').classList.toggle('on', fast);
  if (g !== game) return;
  while (busy) await wait(30);
  const e = await engine('end', { id }), m = e.mission; let wild = null; if (g !== game) return;
  saved.done = { stars: m.stars, value: m.value, unit: m.unit, words: m.words, total: e.total, right: e.right, best: e.marks.best, worst: e.marks.worst, played: e.played.map(({ title, card, right, wish }) => ({ title, card, right, wish })) }; keep();
  if (e.scene) { wild = village.copy(); wild.homes.clear(); wild.folk.clear(); wild.graves = []; e.graves.forEach(h => wild.bury(h)); wild.set(e.scene, false, village); }
  if (wild) stage.compare(wild, stage.tall() ? ['Yours', 'Untouched'] : ['Your island', 'The island no keeper touched']);
  show('mission', 'stock', 'end');
  $('stars').innerHTML = [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < m.stars ? 'on' : ''}" aria-hidden="true">${STAR}</svg>`).join(''); $('stars').setAttribute('aria-label', `${m.stars} of 3 stars`);
  for (let i = 0; i < m.stars; i++) setTimeout(() => sound('star'), i * 260);
  const idle = e.played.every(p => !p.card), better = e.wild ? m.way * (m.value - e.wild.value) : null;
  $('e-title').textContent = idle ? 'You never touched a rule' : !m.kept ? m.value >= m.lines[0] ? 'Full, but not happy enough' : 'Not enough people, not enough joy' : [better == null ? 'No star this time' : better > 0 ? 'Better than no keeper, but no star' : better < 0 ? 'They managed, in spite of you' : 'No better, no worse than without you', 'A decent keeper', 'A wise keeper', 'They will sing about you'][m.stars];
  const u = m.unit === '%' ? '%' : '', dec = m.id === 'glad' || m.id === 'equal' ? 1 : 0, w = { full: 'people live here', fed: `${m.value === 1 ? 'person' : 'people'} died of hunger in your last 40 years`, equal: 'of everything belongs to the richest fifth', glad: 'is the average happiness' }[m.id];
  $('e-text').textContent = `${fmt(m.value, dec)}${u} ${w}.` + (e.wild ? ` On the island no keeper ever touched: ${fmt(e.wild.value, dec)}${u}.${idle ? ' The same, because you played no card.' : ''}` : '') + (m.kept ? '' : ` But happiness is ${fmt(m.happy, 1)}, below ${m.warm}.`);
  $('e-sum').innerHTML = `Mission <b>${m.points}</b> of 100, bets <b>${e.points}</b> of 80 (${e.right} right), favours left <b>${e.left}</b>: <b>${e.total} points</b>`;
  $('e-both').replaceChildren(...(e.both || []).map(([words, d, unit, a, b]) => { const s = el('span', '', words.replace('share of everything owned', 'owned').replace(', out of 100', '')), x = unit === '%' ? '%' : ''; s.append(el('b', '', `${fmt(a, d)}${x}, untouched ${fmt(b, d)}${x}`)); return s; }));
  marks(e, m.id);
  layout();
}
/** What each card did to the wish: its ten years on your island against its twin. */
const SIGNED = { full: [0, 'people', 'person'], fed: [0, 'hunger deaths', 'hunger death'], equal: [1, 'points', 'points'], glad: [1, 'happiness', 'happiness'] };
function marks(e, mission) {
  const k = e.marks, [dec, many, one] = SIGNED[mission], say = v => `${v > 0 ? '+' : v < 0 ? '−' : ''}${fmt(Math.abs(v), dec)} ${Math.abs(v) === 1 ? one : many}`, name = s => `“${e.played[s - 1].title}”`;
  const idle = e.played.every(p => !p.card), told = [];
  if (k.best) told.push(`${name(k.best)} helped your wish most (${say(e.played[k.best - 1].wish)})`);
  if (k.worst) told.push(`${name(k.worst)} hurt it most (${say(e.played[k.worst - 1].wish)})`);
  $('e-mark').textContent = idle ? '' : told.length ? told.join(', ') + '.' : 'No card moved your wish while it counted.';
  $('e-cards').replaceChildren(...e.played.map(p => {
    const good = Math.sign(p.wish * k.way), li = el('li', !p.counts || !good ? '' : good > 0 ? 'good' : 'bad'), n = el('b', '', !p.card ? 'no card' : p.wish ? say(p.wish) : 'no change');
    li.append(el('span', '', `${p.season}. ${p.title}`), n); const bits = [!p.counts && p.card && 'getting ready', p.card && (p.right ? 'bet right' : 'bet wrong')].filter(Boolean); n.append(el('small', '', bits.length ? ' ' + bits.join(', ') : '')); return li; }));
  $('e-cards').classList.toggle('hide', idle);
  $('e-add').textContent = idle ? '' : 'Each mark: your island minus its twin, ten years after the card.' + (k.gap == null || k.gap === k.added ? '' : ` They do not add up exactly (${say(k.added)}, against ${say(k.gap)} from the untouched island): cards keep working, and mix.`);
}
const anySeed = () => 1 + Math.floor(Math.random() * 99999);
$('leave').onclick = () => { delete $('app').dataset.busy; closeSheet(); cover(anySeed()).catch(trouble); };
$('fresh').onclick = () => cover(anySeed()).catch(trouble);
$('again').onclick = () => cover(seedNow).catch(trouble);

/* ---------------- your islands: every game kept, to go on or to play again ---------------- */
const starRow = n => { const s = el('span', 'stars'); s.innerHTML = [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < n ? 'on' : ''}" aria-hidden="true">${STAR}</svg>`).join(''); s.setAttribute('role', 'img'); s.setAttribute('aria-label', `${n} of 3 stars`); return s; };
const on = s => { closeSheet(); saved = s; goOn().catch(trouble); };
function shelf() {
  const open = saves.all.find(s => !s.done), L = [];
  if (open) { const b = el('button', 'pill on', `Go on: ${open.name}, season ${open.season} of 8`); b.onclick = () => on(open); L.push(b); }
  if (saves.all.length) { const b = el('button', 'pill', `Your islands (${saves.all.length})`); b.onclick = islands; L.push(b); }
  $('shelf').replaceChildren(...L);
}
function islands() {
  const b = $('sheetbody'); b.replaceChildren(el('h2', '', 'Your islands'));
  if (!saves.all.length) b.append(el('p', '', 'No game is kept yet.'));
  for (const s of saves.all) {
    const box = el('div', 'kept'), d = s.done, head = el('b', '', s.name), row = el('div', 'foot'), day = new Date(s.at).toLocaleDateString('en', { day: 'numeric', month: 'short' });
    if (d) head.append(starRow(d.stars));
    box.append(head, el('small', '', d ? `${d.total} points, ${d.right} of 8 bets right · island ${s.seed} · ${day}` : `season ${s.season} of 8 · island ${s.seed} · ${day}`));
    if (d) {
      const more = el('details'), L = el('ol'); more.append(el('summary', '', 'The cards you played'), L);
      d.played.forEach((p, i) => L.append(el('li', '', p.title + (p.card ? `, bet ${p.right ? 'right' : 'wrong'}` : '') + (i + 1 === d.best ? '. It helped your wish most' : i + 1 === d.worst ? '. It hurt your wish most' : '')))); box.append(more);
    } else { const go = el('button', 'pill on', 'Go on'); go.onclick = () => on(s); row.append(go); }
    const again = el('button', 'pill', 'Same island, other choices'), out = el('button', 'mini', 'Remove'); let sure = 0;
    again.onclick = () => { closeSheet(); cover(s.seed).catch(trouble); };
    out.onclick = () => { if (!sure) { out.textContent = 'Remove for good?'; sure = setTimeout(() => { sure = 0; out.textContent = 'Remove'; }, 3000); return; } clearTimeout(sure); saves.drop(s.key); islands(); shelf(); layout(); };
    row.append(again, out); box.append(row); b.append(box);
  }
  openSheet();
}

/* ---------------- the mission's path: a peg walks towards three stars ---------------- */
function rail(m) {
  const c = $('rail'), w = c.clientWidth || 270, d = Math.min(2, devicePixelRatio || 1); c.width = w * d; c.height = 44 * d; const x = c.getContext('2d'), T = toy.tokens(); x.setTransform(d, 0, 0, d, 0, 0);
  const lo = m.zero, hi = m.lines[2] + (m.lines[2] - lo) * .08, at = v => 12 + (w - 30) * Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
  x.lineCap = 'round'; x.lineWidth = 7; x.strokeStyle = T.sand; x.beginPath(); x.moveTo(12, 28); x.lineTo(w - 14, 28); x.stroke();
  const p = at(m.value); x.strokeStyle = T.money; x.beginPath(); x.moveTo(12, 28); x.lineTo(p, 28); x.stroke();
  m.lines.forEach((v, i) => { const X = at(v), on = m.counts && i < m.stars; x.save(); x.translate(X - 8.5, 19); x.scale(.72, .72); x.fillStyle = on ? T.money : T.stone; x.fill(new Path2D(STAR.match(/d="([^"]+)"/)[1])); x.restore(); toy.label(x, String(v), X, 43, { size: 11, align: 'center', color: T.inkSoft }); });
  toy.peg(x, p, 29, { k: 3, color: T.coral });
  const u = m.unit === '%' ? '%' : ''; $('m-now').textContent = m.id === 'fed' ? `${m.counts ? '' : 'getting ready: '}${fmt(m.value)} died of hunger` : m.id === 'full' ? `${fmt(m.value)} people` + (m.kept ? '' : `, happiness ${fmt(m.happy, 1)}`) : m.id === 'equal' ? `richest fifth: ${fmt(m.value, 1)}${u}` : `happiness ${fmt(m.value, 1)}`;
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
  b.append(el('h3', '', 'The race'), el('p', '', 'While the years go by, two pegs hike the number you bet on: you in coral, your twin in blue. The twin walks on a wide path, as wide as “about the same”: if you end on it, it is a tie.'),
    el('h3', '', 'Favours'), el('p', '', 'Cards cost favours. You get 1 every ten years, 1 more when you play no card. Stake up to 3 on a bet: right, they come back doubled; wrong, they are gone. At the end each favour left is a point.'));
  b.append(el('h3', '', 'What is real'), el('p', '', 'Every birth, wedding, death, price and coin comes from the Life Sim engine, whose equations are not changed by the game. A card changes a few numbers of those rules. One number is different from the lab for the whole game: bread gets dearer faster when the island is crowded (η = 2, not 1).'));
  b.append(el('h3', '', 'What the game invents'), el('p', '', 'The favours, the stakes, the points, the names, the messenger, the walks through the streets and the seasons of the year.'));
  openSheet();
};

/* the island keeps the part of the screen the papers leave free */
function layout() {
  requestAnimationFrame(() => {
    const phone = innerWidth <= 820, at = ['deal', 'bet', 'years', 'verdict', 'end'].find(i => !$(i).classList.contains('hide'));
    if (!at) return stage.box({ t: phone ? 56 : 84, b: Math.min(innerHeight - document.querySelector('.lead').getBoundingClientRect().top, innerHeight * .68), l: 0, r: 0 });
    const h = innerHeight - $(at).offsetTop, cap = innerHeight * (phone ? .68 : at === 'verdict' ? .62 : .56);
    const clear = Math.max($('mission').offsetTop + $('mission').offsetHeight, $('tools').offsetTop + $('tools').offsetHeight);
    more(); stage.box({ clear, panel: h, t: phone ? 142 : at === 'end' || at === 'verdict' ? 84 : 16, b: Math.min(at === 'deal' && !phone ? h * .82 : h, cap), l: 0, r: 0 });
  });
}
/* a small arrow while a panel has more to read below */
function more() { for (const i of ['verdict', 'end']) { const p = $(i); p.querySelector('.more').classList.toggle('hide', p.scrollHeight - p.scrollTop - p.clientHeight < 30); } }
for (const i of ['verdict', 'end']) { $(i).addEventListener('scroll', more, { passive: true }); $(i).querySelector('.more').onclick = () => $(i).scrollBy({ top: $(i).clientHeight * .6, behavior: stage.reduced ? 'auto' : 'smooth' }); }
new ResizeObserver(() => { layout(); if (table && !$('mission').classList.contains('hide')) rail(table.mission); }).observe($('app'));

const asked = Number(new URLSearchParams(location.search).get('seed'));
connect('keeper', note => { $('wait').textContent = note; }).then(async e => {
  engine = e; saves = await openSaves(); saved = kept();
  return saved && (!(asked > 0) || asked === saved.seed) ? goOn() : cover(asked > 0 ? asked : anySeed());
}).catch(trouble);
