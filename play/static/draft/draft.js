// The Dynasty Race: the flow of a round (draft, race, two stops, result). Every life comes from data/races.json.
import * as toy from '../kit/lib/toy.js';
import { world, statistician } from './race.js';
import { mini } from './mini.js';
import * as sound from './sound.js';
import { GOALS, FACTS, BADGES, LEVEL, TRAIT_NAMES, character, count, cry, nth, pick, said, share, turning } from './words.js';

const $ = id => document.getElementById(id), { min, max, abs, floor, round, ceil } = Math;
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const Q = new URLSearchParams(location.search), SPEED = +(Q.get('fast') || 1);
const D = self.DRAFT_DATA || await (await fetch('data/races.json')).json();
const T = toy.tokens(), W = world($('world'));

/* ---------------- what is kept between visits (this browser only) ---------------- */
const KEEP = 'dynasty-race';
let me = { played: 0, won: 0, streak: 0, best: 0, eye: 0, badges: [], seen: [], top: 0 };
try { me = { ...me, ...JSON.parse(localStorage.getItem(KEEP) || '{}') }; } catch { /* a private window: nothing is kept */ }
const save = () => { try { localStorage.setItem(KEEP, JSON.stringify(me)); } catch { /* idem */ } };

const wait = ms => new Promise(r => setTimeout(r, ms / SPEED));
let R = null;                                      // the round being played

/* ---------------- small helpers ---------------- */
const game = document.querySelector('.game');
function screen(name) {
  game.dataset.screen = name;
  for (const id of ['title', 'draft', 'stop', 'result']) $(id).hidden = id !== name;
  $('hud').hidden = $('crier').hidden = !(name === 'race' || name === 'stop');
}
const taken = i => R.you.includes(i) || R.stat.includes(i);
const free = () => R.runners.map((_, i) => i).filter(i => !taken(i));
const guess = (i, s) => R.runners[i].guess[s];
const X = i => R.runners[i];
const family = s => s.replace(/ [IVX]+$/, '');
const placeAt = (i, s) => [...R.runners.keys()].sort((a, b) => guess(b, s).p - guess(a, s).p).indexOf(i) + 1;      // the Statistician's forecast

/** A little picture on a card: the home (its look = its place in the village) and the runner. */
function picture(i, stop) {
  const cv = el('canvas', 'pic'), r = X(i), card = r.cards[stop], alive = card.alive;
  mini(cv, 34, 20, (c, t, still) => {
    const y = 16; toy.ellipse(c, 17, y + 0.4, 16.6, 3.4, T.grass2); toy.ellipse(c, 17, y, 16.6, 3.2, T.grass);
    c.save(); c.translate(10, y); c.scale(1.25, 1.25); toy.home(c, 0, 0, min(4, floor(card.pct / 20)), { smoke: alive, t: t + i }); c.restore();
    if (!alive) toy.grave(c, 24, y + 1, 1.5);
    else if (stop === 0) { toy.cradle(c, 24.5, y + 1, { k: 1, rock: toy.bob(t, i, 0.08, 2.4) }); toy.ellipse(c, 25.6, y - 2.6, 1.5, 1.4, toy.famColor(i)); }
    else { toy.peg(c, 22, y + 1, { fam: i, sex: r.girl ? 1 : 0, k: 1.9, lift: still ? 0 : toy.hop(t * 0.4, i, 0.7) }); for (let j = 0; j < min(3, card.kids); j++) toy.peg(c, 26 + j * 2.5, y + 1.6, { fam: i, k: 1.1, child: true, sex: j % 2 }); }
  });
  return cv;
}
const poorer = p => p >= 50 ? `Richer than ${p} of 100` : `Poorer than ${100 - p} of 100`;
function facts0(r) {
  const c = r.cards[0], out = [r.sibs ? count(r.sibs, 'older sibling') : 'First child'];
  out.push(r.paredu ? `parents: ${count(r.paredu, 'diploma')}` : 'parents: no diploma'); return [`Home: ${poorer(c.pct).toLowerCase()}`, out.join(' · ')];
}
function factsNow(r, s) {
  const c = r.cards[s]; if (!c.alive) return ['Dead'];
  const school = c.school ? `studying (${LEVEL[c.school]})` : c.edu ? `${LEVEL[c.edu]} done` : 'no diploma';
  const gone = c.par < 2 ? (c.par ? 'one parent left' : 'no parents left') : '';
  if (s === 1) return [poorer(c.pct), [school, gone].filter(Boolean).join(' · ')];
  return [poorer(c.pct), `${c.couple ? 'married' : 'single'}, ${count(c.kids, 'child', 'children')}`, c.wage ? `earns ${c.wage} a day · ${school}` : school];
}

/** A card of a runner. stop 0 = at birth, 1 = at 18, 2 = at 30. */
function card(i, stop, o = {}) {
  const r = X(i), b = el(o.tag || 'button', `runner card ${o.cls || ''}`); b.style.setProperty('--fam', `var(--fam-${i + 1})`); b.dataset.i = i;
  const words = el('span', 'who'); words.append(el('b', '', r.n), el('small', '', stop ? family(r.s) : `${r.girl ? 'girl' : 'boy'}, ${family(r.s)}`));
  b.append(picture(i, stop), words);
  const [first, ...rest] = stop ? factsNow(r, stop) : facts0(r);
  b.append(el('span', 'money', first));
  for (const f of rest) if (f) b.append(el('span', 'fact', f));
  const chips = el('span', 'chips'); for (const w of character(r.traits, o.chips || 4)) chips.append(el('em', '', w)); b.append(chips);
  return b;
}

/* ---------------- the characters who speak ---------------- */
let busy = false;
mini($('rival'), 40, 34, (c, t, still) => statistician(c, 8, 32, 2, t, busy && !still));
mini($('crierpeg'), 24, 26, (c, t, still) => toy.paperBoy(c, 10, 24, { k: 3.1, fam: 1, t, run: R && R.running && !still }));
const say = (id, text) => { const p = $(id); if (p.textContent === text) return; p.textContent = text; p.classList.remove('in'); void p.offsetWidth; p.classList.add('in'); };
let voice = { until: 0, weight: 0 };
function shout(weight, text, tune, now = performance.now()) {
  if (!text || (now < voice.until && weight <= voice.weight)) return;
  voice = { until: now + (1300 + 350 * weight) / SPEED, weight }; say('cry', text); if (tune) sound.play(tune);
}

/* ---------------- the title ---------------- */
function title() {
  screen('title'); W.show('title');
  $('record').textContent = me.played ? `${me.won} won of ${me.played} · best streak ${me.best} · your eye ${round(me.eye / me.played)}/100 · ${me.badges.length} of ${BADGES.length} badges` : 'Against the Statistician, who has studied thousands of other lives.';
}

/* ---------------- the draft ---------------- */
function nextRound() {
  if (Q.has('round') && !nextRound.used) { nextRound.used = true; return +Q.get('round') % D.rounds.length; }
  const goals = Object.keys(GOALS), goal = goals[me.played % goals.length];                                  // the four goals take turns
  let left = D.rounds.map((r, i) => i).filter(i => D.rounds[i].goal === goal && !me.seen.includes(i));
  if (!left.length) { me.seen = me.seen.filter(i => D.rounds[i].goal !== goal); left = D.rounds.map((r, i) => i).filter(i => D.rounds[i].goal === goal); }
  return pick(left);
}
async function newRound() {
  const n = nextRound(), d = D.rounds[n];
  R = { ...d, n, you: [], stat: [], dbl: { you: null, stat: null }, doubleAt: null, swaps: [], notes: [], order: d.order };
  R.hope = null;
  const G = GOALS[d.goal]; screen('draft'); W.show('title');
  $('goalname').textContent = G.name; $('goaltext').textContent = G.text;
  const crop = $('crop'); crop.replaceChildren(); $('draft').scrollTop = 0;
  d.runners.forEach((_, i) => { const c = card(i, 0); c.style.animationDelay = `${i * 60}ms`; crop.append(c); });
  const years = [...new Set(d.runners.map(r => r.year))], when = years.length > 1 ? `years ${years[0]} to ${years[years.length - 1]}` : `year ${years[0]}`;
  const bread = d.bread >= 1.12 ? 'Bread is dear' : d.bread <= 0.95 ? 'Bread is cheap' : 'Bread costs its usual price';
  say('rivalsays', `Born in ${when}. ${bread} (${d.bread.toFixed(2)} coins a day). I never saw this world. I studied ${D.about.worlds - 1} others.`);
  const youFirst = me.played % 2 === 0; R.youFirst = youFirst;
  for (const [turn, side] of [...D.order].entries()) {
    const mine = (side === 'A') === youFirst;
    if (mine) await youPick(turn); else await statPick(turn);
  }
  R.hope = [R.you, R.stat].map(t => t.reduce((a, i) => a + guess(i, 0).e, 0));
  R.drafted = { you: [...R.you], stat: [...R.stat] };
  $('turn').textContent = 'Teams are ready. Let them live!'; await wait(1100); start();
}
function stamp(i, side) {
  const c = document.querySelector(`#crop [data-i="${i}"]`); c.classList.add('taken', side); c.disabled = true;
  c.append(el('span', 'stamp', side === 'you' ? 'Yours' : 'Statistician')); sound.play(side === 'you' ? 'pick' : 'rival');
}
function youPick() {
  const left = 3 - R.you.length; $('turn').textContent = left === 3 ? 'Tap a child to draft them. Three picks.' : left === 1 ? 'Your last pick.' : 'Your turn: two more picks.';
  $('crop').classList.add('open');
  return new Promise(done => { const on = e => { const c = e.target.closest('.runner'); if (!c || c.disabled) return; $('crop').removeEventListener('click', on); $('crop').classList.remove('open'); R.you.push(+c.dataset.i); stamp(+c.dataset.i, 'you'); done(); }; $('crop').addEventListener('click', on); });
}
async function statPick() {
  $('turn').textContent = 'The Statistician is thinking…'; busy = true; await wait(1000); busy = false;
  const i = free().sort((a, b) => guess(b, 0).p - guess(a, 0).p)[0]; R.stat.push(i); stamp(i, 'stat');
  const why = guess(i, 0).why.filter(w => w[1] > 0).slice(0, 2).map(said);
  say('rivalsays', why.length ? `I take ${X(i).n}: ${why.join(', ')}.` : `I take ${X(i).n}. The least bad number left.`); $('turn').textContent = `The Statistician takes ${X(i).n}.`; await wait(900);
}

/* ---------------- the race ---------------- */
/** Years of life per second: childhood goes fast, the choices of youth slowly, the last three years in suspense. */
function pace(t) { const e = R.end, late = e === 40 ? 0.75 : e === 60 ? 1.6 : 2; return t < 18 ? (e === 75 ? 3 : 2.3) : t < 30 ? (e === 40 ? 0.95 : 1.15) : t < e - 3 ? late : 0.55; }
let faster = false;
function start() {
  R.key = `${R.n}`; W.start({ ...R, scale: D.scale[R.goal] }); W.teams(R.you, R.stat); W.show('race'); screen('race');
  R.queue = R.runners.flatMap((r, i) => r.ev.map(e => ({ i, e }))).sort((a, b) => a.e[0] - b.e[0]); R.next = 0; R.leader = null; R.stopAt = 1;
  W.set({ doubles: {}, rank: standing(0).rank, leader: null, points: D.points, unit: GOALS[R.goal].unit });
  $('hudgoal').textContent = GOALS[R.goal].short; hud(0); voice = { until: 0, weight: 0 };
  shout(3, `And they are off! ${GOALS[R.goal].name}: who will it be?`, 'stop'); run();
}
/** Who is where at age t: the higher count first; equal: who got there first; dead in a race to 40: last. */
function standing(t) {
  const sc = D.scale[R.goal], k = min(R.end, t), N = R.runners.length, keeps = R.goal === 'joy' || R.goal === 'line', dead = i => { const e = X(i).ev.find(q => q[1] === 'die'); return e ? e[0] : Infinity; };
  if (t >= R.end) { const rank = []; R.order.forEach((i, p) => { rank[i] = p; }); return { order: R.order, rank }; }
  const v = R.runners.map((r, i) => { const m = r.m, u = min(k, m.length - 1), f = min(floor(u), m.length - 1), g = min(m.length - 1, f + 1), gone = !keeps && k >= dead(i);
    const now = R.goal === 'line' ? m[f] : m[f] + (m[g] - m[f]) * (u - f); let since = f; if (R.goal === 'line') while (since > 0 && m[since - 1] >= m[f]) since--;
    return { i, now: gone ? -1e9 + dead(i) : now / sc, since }; });
  const order = v.sort((p, q) => q.now - p.now || p.since - q.since || p.i - q.i).map(o => o.i), rank = Array(N); order.forEach((i, p) => { rank[i] = v[p].now === 0 && R.goal === 'line' ? -1 : p; });      // no child yet: nobody has a place
  return { order, rank };
}
const total = (side, rank) => R[side].reduce((s, i) => s + (D.points[rank[i]] || 0) * (R.dbl[side] === i ? D.double : 1), 0);
function hud(t) {
  const { rank } = standing(t), a = total('you', rank), b = total('stat', rank);
  $('hudage').textContent = `Age ${floor(t)}`; if ($('ptsyou').textContent !== `${a}`) bump($('ptsyou'), a); if ($('ptsstat').textContent !== `${b}`) bump($('ptsstat'), b);
  $('rope').style.left = `${50 - 42 * (a - b) / max(12, a + b)}%`;
}
function bump(e, v) { e.textContent = v; e.classList.remove('bump'); void e.offsetWidth; e.classList.add('bump'); }
function run() {
  R.running = true; W.set({ moving: true }); let last = performance.now(), told = 0;
  const loop = now => {
    if (!R.running) return; requestAnimationFrame(loop);
    const dt = min(0.05, (now - last) / 1000); last = now;
    R.clock = (R.clock || 0) + dt * pace(W.t) * SPEED * (faster ? 2.2 : 1);
    const stopAge = [0, 18, 30][R.stopAt] ?? R.end, t = min(R.clock, stopAge); R.clock = t;
    W.t = W.reduced ? floor(t) : t;
    while (R.next < R.queue.length && R.queue[R.next].e[0] <= t) {
      const { i, e } = R.queue[R.next++], team = taken(i), [w, text, tune] = cry(X(i).n, e);
      const idle = e[1] === 'grand' && R.goal !== 'line';                                       // grandchildren are news only when they count
      if (e[1] === 'die' || (team && !idle && e[1] !== 'orphan')) W.pop(i, e);
      shout(idle ? 0.2 : team ? w : w - 1.5, text, team && !idle ? tune : null, now);
    }
    const st = standing(t); W.set({ rank: st.rank, leader: st.order[0] });
    if (t > 2 && st.order[0] !== R.leader) {
      if (R.leader != null && now - told > 900) { const n = X(st.order[0]).n, o = X(R.leader).n; told = now; shout(R.you.includes(st.order[0]) || R.stat.includes(st.order[0]) ? 2.6 : 2.2, pick([`${n} takes the lead!`, `${n} passes ${o}!`, `New leader: ${n}!`, `${o} slips, ${n} is in front!`]), 'lead', now); }
      R.leader = st.order[0];
    }
    hud(t);
    if (t >= stopAge) { R.running = false; W.set({ moving: false }); if (stopAge === R.end) finish(); else stop(R.stopAt); }
  };
  requestAnimationFrame(loop);
}

/* ---------------- the two stops ---------------- */
function bestSwap(team, open, s) {
  if (!team.length || !open.length) return null;
  const out = team.reduce((a, i) => guess(i, s).e < guess(a, s).e ? i : a), inn = open.reduce((a, i) => guess(i, s).e > guess(a, s).e ? i : a);
  return { out, inn, gain: guess(inn, s).e - guess(out, s).e };
}
async function stop(s) {
  const age = [0, 18, 30][s], st = standing(age), box = $('stopbox'); R.at = R.at || {}; R.at[age] = st.rank; sound.play('stop');
  R.here = st; await wait(450); screen('stop'); box.replaceChildren();
  const told = share(D.r2[R.goal], age), head = el('div', 'stophead');
  head.append(el('h2', '', `They turn ${age}. One move.`), el('p', '', `At ${age}, a card like these tells ${told} % of how this race ends${s === 1 ? ` (at birth: ${share(D.r2[R.goal], 0)} %)` : ''}. ${R.dbl.you == null ? 'Double someone now, or keep it?' : 'Your double is already given.'}`));
  const yours = el('div', 'group yours'), open = el('div', 'group open'), theirs = el('div', 'group theirs'), foot = el('div', 'stopfoot'), line = el('p', 'askline', 'Tap a button under one of your runners.');
  const byRank = (a, b) => (st.rank[a] < 0 ? 9 : st.rank[a]) - (st.rank[b] < 0 ? 9 : st.rank[b]);
  const rankOf = i => el('span', 'rank', st.rank[i] < 0 ? 'no child yet' : nth(st.rank[i] + 1));
  await new Promise(done => {
    let leaving = null;
    const close = async (text, tune) => { yours.querySelectorAll('button').forEach(b => { b.disabled = true; }); keep.disabled = true; line.textContent = text; if (tune) sound.play(tune); draw(); await wait(700); done(); };
    const draw = (locked = keep.disabled) => {
      yours.replaceChildren(el('h3', '', 'Yours')); open.replaceChildren(el('h3', '', 'Free')); theirs.replaceChildren(el('h3', '', 'Statistician'));
      for (const i of [...R.you].sort(byRank)) {
        const c = card(i, s, { tag: 'div', cls: `you${leaving === i ? ' leaving' : ''}`, chips: 3 }); c.prepend(rankOf(i)); const act = el('div', 'acts');
        if (R.dbl.you === i) c.append(el('span', 'x2', '×2'));
        const two = el('button', 'pill two', '×2 Double'), sw = el('button', 'pill', leaving === i ? 'Cancel' : 'Swap'); two.disabled = locked || R.dbl.you != null; sw.disabled = locked || R.dbl.you === i;
        two.onclick = () => { R.dbl.you = i; R.doubleAt = age; close(`${X(i).n}'s points now count twice.`, 'pick'); };
        sw.onclick = () => { leaving = leaving === i ? null : i; line.textContent = leaving == null ? 'Tap a button under one of your runners.' : `Who replaces ${X(i).n}? Tap a free runner.`; draw(); if (leaving != null) open.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); };
        act.append(two, sw); c.append(act); yours.append(c);
      }
      for (const i of free()) { const c = card(i, s, { cls: leaving != null ? 'call' : '', chips: 3 }); c.prepend(rankOf(i)); c.disabled = locked || leaving == null;
        c.onclick = () => { const o = leaving; R.you[R.you.indexOf(o)] = i; R.swaps.push([o, i]); leaving = null; W.teams(R.you, R.stat); close(`${X(i).n} joins you, ${X(o).n} goes free.`, 'pick'); }; open.append(c); }
      for (const i of [...R.stat].sort(byRank)) { const c = card(i, s, { tag: 'div', cls: 'stat', chips: 3 }); c.prepend(rankOf(i)); if (R.dbl.stat === i) c.append(el('span', 'x2', '×2')); theirs.append(c); }
    };
    const keep = el('button', 'pill keep', 'No move, go on'); keep.onclick = () => close('You keep your team.', null);
    foot.append(line, keep); box.append(head, yours, open, theirs, foot); draw(); box.scrollTop = 0; R.redraw = draw;
  });
  /* the Statistician answers: the rule of play/draft_data.py (statistician_move) */
  const b = bestSwap(R.stat.filter(i => i !== R.dbl.stat), free(), s), foot2 = $('stopbox').querySelector('.askline'); let text;
  if (R.dbl.stat == null && !(s === 1 && b && b.gain > D.swap18)) { const i = R.stat.reduce((a, q) => guess(q, s).e > guess(a, s).e ? q : a); R.dbl.stat = i; text = `The Statistician doubles ${X(i).n}: ${guess(i, s).e.toFixed(1)} points expected, his best.`; }
  else if (b && b.gain > 0) { R.stat[R.stat.indexOf(b.out)] = b.inn; text = `The Statistician swaps ${X(b.out).n} for ${X(b.inn).n}: ${b.gain.toFixed(1)} points more expected.`; }
  else text = 'The Statistician keeps his team.';
  foot2.textContent = text; foot2.classList.add('rivalmove'); sound.play('rival'); R.redraw(true); W.teams(R.you, R.stat); hud(age);
  const go = $('stopbox').querySelector('.keep'); go.disabled = false; go.textContent = age === 18 ? 'On to 30' : 'To the finish'; go.className = 'go keep'; go.focus({ preventScroll: true });
  await new Promise(done => { go.onclick = done; });
  W.set({ doubles: { [R.dbl.you ?? -1]: 2, [R.dbl.stat ?? -1]: 2 } }); R.stopAt = s + 1; screen('race'); hud(age);
  shout(3, age === 18 ? pick(['Off they go, into the world!', 'School is out. Life begins.']) : pick(['Now it counts.', 'Thirty! The serious years.']), null); run();
}

/* ---------------- the finish ---------------- */
function teamsBeaten() {                                        // among the 55 other teams of three, before doubling: ties count half
  const pts = i => D.points[R.order.indexOf(i)], mine = R.you.reduce((a, i) => a + pts(i), 0); let below = 0, same = -1;
  for (let a = 0; a < 8; a++) for (let b = a + 1; b < 8; b++) for (let c = b + 1; c < 8; c++) { const v = pts(a) + pts(b) + pts(c); if (v < mine) below++; else if (v === mine) same++; }
  return { below, share: 100 * (below + same / 2) / 55 };
}
async function finish() {
  const { rank } = standing(R.end), a = total('you', rank), b = total('stat', rank), won = a > b, n = X(R.order[0]).n;
  R.done = true; shout(9, `${n} wins the race!`, 'lead'); W.cheer(R.order[0]); await wait(1900);
  const eye = teamsBeaten(); me.played++; me.eye += eye.share; me.won += won; me.streak = won ? me.streak + 1 : a === b ? me.streak : 0; me.best = max(me.best, me.streak); me.seen.push(R.n);
  const bonus = won ? 10 + min(10, 2 * (me.streak - 1)) : 0, record = a + bonus > me.top; me.top = max(me.top, a + bonus);
  const view = { goal: R.goal, team: R.you, won, streak: me.streak, double: R.dbl.you, doubleAt: R.doubleAt, swaps: R.swaps, hopeYou: R.hope[0], hopeStat: R.hope[1], at: i => rank[i] + 1, at30: i => R.at[30][i] < 0 ? 8 : R.at[30][i] + 1, x: X };
  const got = BADGES.filter(q => q.test(view)), fresh = got.filter(q => !me.badges.includes(q.id)); me.badges.push(...fresh.map(q => q.id)); save();
  screen('result'); const box = $('resultbox'), narrow = innerWidth < 760;
  W.podium({ won, panel: narrow ? 0 : box.parentElement.clientWidth ? box.offsetWidth + 24 : 440, head: innerHeight * 0.25 });
  box.replaceChildren(); box.scrollTop = 0;
  box.append(el('h2', won ? 'won' : '', won ? pick(['You beat the Statistician!', 'You win!']) : a === b ? 'A draw!' : pick(['The Statistician wins.', 'Not this time.'])));
  const duel = el('div', 'duel'); for (const [side, v, who] of [['you', a, 'You'], ['stat', b, 'Statistician']]) { const d = el('div', side); d.append(el('small', '', who), el('b', '', v), el('span', '', R[side].slice().sort((p, q) => rank[p] - rank[q]).map(i => `${X(i).n} ${D.points[rank[i]] * (R.dbl[side] === i ? D.double : 1)}${R.dbl[side] === i ? ' (×2)' : ''}`).join(' · '))); duel.append(d); } box.append(duel);
  box.append(el('p', 'score', `Score ${a + bonus}${bonus ? ` = ${a} + ${bonus} for the win${me.streak > 1 ? `, ${me.streak} in a row` : ''}` : ''}${record && me.played > 1 ? ' · your best' : ''}. Your three beat ${eye.below} of the 55 other possible teams.`));
  for (const q of fresh) { const d = el('div', 'badge new'); d.append(medal(q), el('p')); d.lastChild.append(el('b', '', `New badge: ${q.name}. `), document.createTextNode(q.fact(D.facts, D, R.goal))); box.append(d); }
  box.append(decided()); const nav = el('div', 'nav'), again = el('button', 'go', 'One more race'), home = el('button', 'pill', 'Home'); again.onclick = newRound; home.onclick = title; nav.append(again, home); box.append(nav);
  await wait(2700); sound.play(won ? 'win' : 'lose'); if (fresh.length) { await wait(700); sound.play('badge'); }
}

/** The one card after each race. */
function decided() {
  const win = R.order[0], r = X(win), n = r.n, d = el('section', 'decided'), p = (...parts) => { const q = el('p'); q.append(...parts); d.append(q); return q; };
  d.append(el('h3', '', 'What actually decided it?'));
  let how = `${n} was in front from 18 on.`;
  if (R.turn != null) { const near = r.ev.filter(e => e[0] <= R.turn && e[0] > R.turn - 2 && turning[e[1]] && (R.goal === 'line' || !['grand', 'orphan'].includes(e[1]))).pop();
    how = R.turn >= R.end ? `${n} won at the very line.` : `${n} took the lead for good at ${R.turn}${near ? `, around the time ${r.girl ? 'she' : 'he'} ${turning[near[1]]}` : ''}.`; }
  const [a, b, c] = [0, 1, 2].map(s => placeAt(win, s)), path = `${nth(a)} of 8 at birth, ${nth(b)} at 18, ${nth(c)} at 30`;
  p(how, a + b + c <= 4 ? ` The Statistician saw it coming: ${path}.` : min(a, b, c) >= 5 ? ` The Statistician never saw it coming: ${path}.` : ` The Statistician's forecast for ${n}: ${path}.`);
  const cv = el('canvas', 'curve'), curve = D.r2[R.goal]; d.append(cv); drawCurve(cv, curve);
  const [q0, q1, q2] = [0, 18, 30].map(k => share(curve, k));
  p(`Over ${D.about.worlds} recorded worlds, the cards told ${q0} % of the final places at birth, ${q1} % at 18, ${q2} % at 30. The rest: choices, meetings and dice that no card shows.`);
  const f = FACTS[R.goal](D.facts); p(el('b', '', 'A true pattern. '), f[floor(me.played / 4) % f.length]);
  const why = el('button', 'mini', 'Why? The numbers'); why.onclick = () => numbers(win); d.append(why); return d;
}
/** R2 by age, with a peg hiking the curve. */
function drawCurve(cv, curve) {
  const end = R.end, from = performance.now(), top = 100;
  const who = R.order[0], girl = X(who).girl ? 1 : 0;
  mini(cv, 150, 62, (c, t, still) => {
    const x = k => 16 + 126 * k / end, y = v => 50 - 40 * max(0, v) * 100 / top; toy.card(c, 0, 0, 150, 59.5, { r: 4, fill: T.card2, lipH: 1.6 });
    for (const v of [0, 0.5, 1]) { c.strokeStyle = T.lip; c.lineWidth = 0.4; c.beginPath(); c.moveTo(16, y(v)); c.lineTo(142, y(v)); c.stroke(); toy.label(c, `${v * 100}%`, 14, y(v) + 1.3, { size: 4, align: 'right', color: T.inkMuted }); }
    const line = () => { c.beginPath(); curve.forEach(([k, v], i) => c[i ? 'lineTo' : 'moveTo'](x(k), y(v))); };
    line(); c.lineTo(x(curve[curve.length - 1][0]), y(0)); c.lineTo(x(0), y(0)); c.fillStyle = toy.mix(T.card2, T.grass, 0.6); c.fill(); line(); c.strokeStyle = T.grass3; c.lineWidth = 1.2; c.lineJoin = 'round'; c.stroke();
    for (const k of [0, 18, 30]) { const v = share(curve, k); c.fillStyle = T.coral; c.beginPath(); c.arc(x(k), y(v / 100), 1.4, 0, 7); c.fill(); toy.label(c, `${v}%`, x(k) + (k ? 0 : 3), y(v / 100) - 3.4, { size: 4.6, weight: 600, color: T.coralLip, align: 'center' }); toy.label(c, k ? `${k}` : 'birth', x(k), 56, { size: 4.2, align: 'center' }); }
    toy.label(c, `age ${end}`, 142, 56, { size: 4.2, align: 'right' }); toy.label(c, 'How much of the final place a card can tell', 79, 7.4, { size: 4.4, weight: 600, align: 'center' });
    const last = curve.length - 1, f = still ? 1 : min(1, max(0, (performance.now() - from - 1200) / 6000)), u = f * last, a = min(last - 1, floor(u)); toy.peg(c, toy.lerp(x(curve[a][0]), x(curve[a + 1][0]), u - a), toy.lerp(y(curve[a][1]), y(curve[a + 1][1]), u - a) + 0.4, { fam: who, sex: girl, k: 1.15, lift: f < 1 ? toy.hop(t, 0, 1) : 0 });
  });
  cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', `Share of the final places a card explains: ${[0, 18, 30].map(k => `${share(curve, k)} % at ${k || 'birth'}`).join(', ')}.`);
}

/* ---------------- papers: the numbers, the badges, about ---------------- */
function paper(...parts) { $('paperbody').replaceChildren(...parts); $('paper').showModal(); $('paper').scrollTop = 0; }
$('closepaper').onclick = () => $('paper').close(); $('paper').addEventListener('click', e => { if (e.target === $('paper')) $('paper').close(); });
const signed = v => `${v < 0 ? '−' : '+'}${abs(v).toFixed(1)}`;
function numbers(i, s = 0) {
  const r = X(i), g = guess(i, s), top = max(...g.why.map(w => abs(w[1])), 1), parts = [el('h2', '', `What the Statistician thought of ${r.n}`)];
  const who = el('div', 'tabs'); R.order.forEach(j => { const b = el('button', `chip${j === i ? ' on' : ''}`, X(j).n); b.onclick = () => numbers(j, s); who.append(b); });
  const when = el('div', 'tabs'); ['At birth', 'At 18', 'At 30'].forEach((w, j) => { const b = el('button', `chip${j === s ? ' on' : ''}`, w); b.onclick = () => numbers(i, j); when.append(b); }); parts.push(who, when);
  if (!r.cards[s].alive) parts.push(el('p', '', `${r.n} was dead by then: nothing left to guess.`));
  else {
    parts.push(el('p', 'eq', 'forecast = average + Σ weight × (this card − the average card)'));
    const t = el('table', 'terms'); let sum = g.mean; const row = (a, v, b) => { const q = el('tr'), bar = el('i'); if (b != null) { bar.style.width = `${46 * abs(b) / top}%`; bar.className = b < 0 ? 'less' : 'more'; } const cell = el('td', 'bar'); cell.append(bar); q.append(el('td', '', a), cell, el('td', 'n', v)); t.append(q); };
    row('The average life', g.mean.toFixed(1)); for (const w of g.why) { row(said(w), signed(w[1]), w[1]); sum += w[1]; } if (abs(g.p - sum) >= 0.5) row('everything else on the card', signed(g.p - sum), g.p - sum); row('Forecast: does better than', `${g.p} of 100`); parts.push(t);
    parts.push(el('p', '', `That made ${r.n} his ${nth(placeAt(i, s))} choice of 8, worth ${g.e.toFixed(1)} points on average. Real finish: ${nth(R.order.indexOf(i) + 1)}.`));
    if (s) parts.push(el('p', 'note', 'Weights are read together: skill, wage and diploma say nearly the same thing, so one can push up while another pulls back.'));
  }
  const tr = el('div', 'traits'); r.traits.forEach((v, j) => { const q = el('div'), m = el('meter'); m.min = 0; m.max = 100; m.value = v; q.append(el('span', '', TRAIT_NAMES[j]), m, el('small', '', v)); tr.append(q); }); parts.push(el('h3', '', `${r.n}'s character, from the genes`), tr); paper(...parts);
}
function medal(q, dim) {
  const cv = el('canvas', 'medal'); mini(cv, 24, 24, c => {
    toy.ellipse(c, 12, 13, 10.5, 10.5, dim ? T.stoneShade : T.woodDark); toy.ellipse(c, 12, 12, 10.5, 10.5, dim ? T.stone : T.woodLight); if (dim) { toy.label(c, '?', 12, 16, { size: 11, weight: 600, align: 'center', color: T.card }); return; }
    if (q.icon === 'heart') toy.heart(c, 12, 12, 3.2); else if (q.icon === 'grave') toy.grave(c, 12, 18, 2.6, { bloom: 1 }); else if (q.icon === 'swap') { toy.peg(c, 8, 17, { fam: 0, k: 1.7 }); toy.peg(c, 16, 17, { fam: 2, k: 1.7, sex: 1 }); }
    else if (q.icon === 'dice') { toy.card(c, 7, 7, 10, 10, { r: 2 }); for (const [a, b] of [[9.6, 9.6], [14.4, 9.6], [12, 12], [9.6, 14.4], [14.4, 14.4]]) toy.ellipse(c, a, b, 0.9, 0.9, T.ink); }
    else if (q.icon === 'star') { c.fillStyle = T.money; c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, d = i % 2 ? 3.2 : 7.4; c.lineTo(12 + Math.cos(a) * d, 12.4 + Math.sin(a) * d); } c.fill(); }
    else toy.icon(c, q.icon, 12, 12, 0.72);
  }); return cv;
}
function album() {
  const list = el('div', 'album'); for (const q of BADGES) { const has = me.badges.includes(q.id), d = el('div', `badge${has ? '' : ' locked'}`), p = el('p'); p.append(el('b', '', q.name), el('br'), document.createTextNode(q.how)); if (has && !/^At /.test(q.fact(D.facts, D, 'gold'))) p.append(el('i', '', q.fact(D.facts, D, 'gold'))); d.append(medal(q, !has), p); list.append(d); }
  paper(el('h2', '', `Badges: ${me.badges.length} of ${BADGES.length}`), list);
}
function about() {
  const A = D.about, ps = [
    `Nothing here is invented for the game. ${A.worlds} small worlds of ${A.founders} founders lived ${A.years} years each in the Life Sim engine, and every wage, wedding and death was written down. A race replays eight children born one after the other. Only the first and family names are made up.`,
    `The race is counted once a year. Between two years the path is a straight line.`,
    `The rounds were chosen. Of all the crops of eight, we kept the quarter where the leader changes most often after 18, then drew ${D.rounds.length / 4} for each kind of race at random. The lives are untouched, but expect more overtakes here than in an ordinary crop. Every percentage quoted in the game is measured on every newborn whose life we could follow to the finish (up to ${D.facts.lives.toLocaleString('en')}), not on the chosen rounds.`,
    `The Statistician is a linear regression. For each race it was fitted on the other ${A.worlds - 1} worlds, never on the one you play. It reads the same cards as you, and it can be beaten: most of a life is not on the card.`,
    `Points: 10, 6, 4, 2, 1, then nothing. One runner per team counts double. A win adds 10 to your score, plus 2 for each win before it in the streak (10 at most). "Your eye" is the share of the other possible teams your three runners beat: guessing gives 50.`,
    `Colours tell the eight runners apart. A coral flag is yours, a blue flag is the Statistician's. Houses follow the place in the village: from ruin (poorest fifth) to manor (richest fifth). Trees, waves and walking are decoration.`];
  paper(el('h2', '', 'About the race'), ...ps.map(t => el('p', '', t)));
}

$('play').onclick = newRound; $('openalbum').onclick = album; $('openabout').onclick = about;
$('sound').onclick = () => { const on = sound.toggle(); $('sound').textContent = `Sound: ${on ? 'on' : 'off'}`; $('sound').setAttribute('aria-pressed', on); $('sound').classList.toggle('on', on); };
$('speed').onclick = () => { faster = !faster; $('speed').setAttribute('aria-pressed', faster); $('speed').textContent = faster ? 'Normal' : 'Faster'; };
self.RACE = { get round() { return R; }, D };       // for the tests
void ceil; title();
