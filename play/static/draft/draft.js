// The Dynasty Race: the flow of a round (draft, race, two stops, result). Every life comes from data/races.json.
import * as toy from '../kit/lib/toy.js';
import { world, statistician } from './race.js';
import { mini } from './mini.js';
import * as sound from './sound.js';
import { GOALS, FACTS, BADGES, LEVEL, TRAIT_NAMES, character, count, cry, nth, pick, said, share, swing, swingTag, together, turning } from './words.js';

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
const alive = (i, s) => X(i).cards[s].alive;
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
/** The place is rounded: at the two ends 0 and 100 would claim to beat everyone, oneself included. */
const poorer = p => p >= 50 ? `Richer than ${min(p, 99)} of 100` : `Poorer than ${100 - max(p, 1)} of 100`;
function facts0(r) {
  const c = r.cards[0], out = [r.sibs ? count(r.sibs, 'older sibling') : 'First child'];
  out.push(r.paredu ? `parents: ${count(r.paredu, 'diploma')}` : 'parents: no diploma'); return [`Home: ${poorer(c.pct).toLowerCase()}`, out.join(' · ')];
}
/** The children; in the grandchildren race also the age at the last one, because at equal counts the first there is ahead. */
function childrenOf(r, c, s) {
  const last = R.goal === 'line' && r.ev.filter(e => e[1] === 'child' && e[0] <= [0, 18, 30][s]).pop();
  return last ? `${nth(c.kids)} child at\u00a0${floor(last[0])}` : count(c.kids, 'child', 'children');
}
function factsNow(r, s) {
  const c = r.cards[s]; if (!c.alive) return ['Dead'];
  const school = c.school ? `studying (${LEVEL[c.school]})` : c.edu ? `${LEVEL[c.edu]} done` : 'no diploma';
  const gone = c.par < 2 ? (c.par ? 'one parent left' : 'no parents left') : '';
  const couple = c.couple ? 'married' : 'single';
  if (s === 1) return [poorer(c.pct), [c.kids ? `${couple}, ${childrenOf(r, c, s)}` : couple, school, gone].filter(Boolean).join(' · ')];
  return [poorer(c.pct), `${couple}, ${childrenOf(r, c, s)}`, c.wage ? `earns ${c.wage} a day · ${school}` : school];
}

/** A card of a runner. stop 0 = at birth, 1 = at 18, 2 = at 30. */
function card(i, stop, o = {}) {
  const r = X(i), b = el(o.tag || 'button', `runner card ${o.cls || ''}`); b.style.setProperty('--fam', `var(--fam-${i + 1})`); b.dataset.i = i;
  const words = el('span', 'who'); words.append(el('b', '', r.n), el('small', '', stop ? family(r.s) : `${r.girl ? 'girl' : 'boy'}, ${family(r.s)}`));
  b.append(picture(i, stop), words);
  const [first, ...rest] = stop ? factsNow(r, stop) : facts0(r);
  b.append(el('span', 'money', first));
  for (const f of rest) if (f) b.append(el('span', 'fact', f));
  const chips = el('span', 'chips'); for (const [w, mild] of character(r.traits, o.chips || 6, r.guess[0].why, stop > 0, GOALS[R.goal].trait)) chips.append(el('em', mild ? 'mild' : '', w)); b.append(chips);
  return b;
}

/* ---------------- the characters who speak ---------------- */
let busy = false;
mini($('rival'), 40, 34, (c, t, still) => statistician(c, 8, 32, 2, t, busy && !still));
mini($('crierpeg'), 24, 26, (c, t, still) => toy.paperBoy(c, 10, 24, { k: 3.1, fam: 1, t, run: R && R.running && !still }));
const say = (id, text) => { const p = $(id); if (p.textContent === text) return; p.textContent = text; p.classList.remove('in'); void p.offsetWidth; p.classList.add('in'); };
let voice = { until: 0, weight: 0 };
/** The crier: a stronger line interrupts, a weaker one is lost; a death always interrupts, and two close deaths are read together. True if it was said. */
function shout(weight, text, tune, now = performance.now(), kind = '', who = null) {
  const die = kind === 'die', both = die && voice.kind === 'die' && now < voice.from + 1500 / SPEED;
  const waits = voice.kind === 'die' && weight >= 5 ? voice.from + 1500 / SPEED : voice.until;      // the decisive lead waits for a death only as long as it takes to read
  if (!text || (!die && now < waits && weight <= voice.weight)) return false;
  voice = { from: now, until: now + min(2600, 1300 + 350 * weight + (both ? 700 : 0)) / SPEED, weight, kind, who, text: both ? `${voice.text} ${text}` : text };
  $('cry').classList.remove('quiet'); say('cry', voice.text); if (tune) sound.play(tune); return true;
}
/** Silence once a line is over; a lead line that is no longer true goes at once. */
function hush(now) {
  if (voice.kind === 'lead' && voice.who !== R.leader) voice.until = min(voice.until, voice.from + 500 / SPEED);
  if (now > voice.until + (voice.kind === 'lead' && voice.who !== R.leader ? 0 : 1500 / SPEED)) $('cry').classList.add('quiet');
}
/** Let the news of a death be read before the page changes. */
const mourn = () => voice.kind === 'die' ? wait(max(0, (voice.from + 1700 / SPEED - performance.now()) * SPEED)) : null;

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
  R = { ...d, n, you: [], stat: [], dbl: { you: null, stat: null }, doubleAt: null, swaps: [], moves: {}, order: d.order };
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
  const why = guess(i, 0).why.filter(w => w[1] > 0).slice(0, 2).map(w => said(w, X(i).traits));
  say('rivalsays', why.length ? `I take ${X(i).n}: ${why.join(', ')}.` : `I take ${X(i).n}. The least bad number left.`); $('turn').textContent = `The Statistician takes ${X(i).n}.`; await wait(900);
}

/* ---------------- the race ---------------- */
/** Years of life per second: childhood takes three seconds, the choices of youth slowly, the last three years in suspense. */
function pace(t) { const e = R.end, late = e === 40 ? 0.75 : e === 60 ? 1.6 : 2; return t < 18 ? 6 : t < 30 ? (e === 40 ? 0.95 : 1.15) : t < e - 3 ? late : 0.55; }
let faster = false;
/** Jumps and crashes: wealth doubled or halved (at least 60 coins), or 25 places moved, within one or two years; with the nearest event in time (15 months at most). */
function swings(i) {
  const r = X(i), g = R.goal, out = []; if (g !== 'gold' && g !== 'climb') return out;
  for (let k = 17; k < min(r.m.length, R.end); k++) for (const d of [1, 2]) {
    const a = r.m[k - d], b = r.m[k], by = round(abs(b - a) / D.scale[g]);
    if (g === 'gold' ? by < 60 || (b < 2 * a && 2 * b > a) : by < 25) continue;
    const mid = (d === 1 || abs(b - r.m[k - 1]) >= abs(r.m[k - 1] - a) ? k : k - 1) - 0.5, far = e => abs(e[0] - mid);
    const near = r.ev.filter(e => turning[e[1]] && e[1] !== 'grand' && far(e) <= 1.25).sort((p, q) => far(p) - far(q))[0];
    out.push({ i, goal: g, at: k, up: b > a, by, near }); k += 2; break;
  }
  return out;
}
function start() {
  R.key = `${R.n}`; W.start({ ...R, scale: D.scale[R.goal] }); W.teams(R.you, R.stat); W.show('race'); screen('race');
  R.queue = R.runners.flatMap((r, i) => r.ev.map(e => ({ i, e }))).sort((a, b) => a.e[0] - b.e[0]); R.next = 0; R.leader = null; R.stopAt = 1; R.weds = new Set();
  R.lead = null; R.lastLead = lastLead();
  R.jumps = R.runners.flatMap((_, i) => swings(i)).sort((a, b) => a.at - b.at); R.jump = 0;
  W.set({ doubles: {}, rank: standing(0).rank, leader: null, points: D.points, place: R.place, unit: GOALS[R.goal].unit });
  $('hudgoal').textContent = GOALS[R.goal].short; hud(0); voice = { until: 0, weight: 0 };
  shout(1, `And they are off! ${GOALS[R.goal].name}: who will it be?`, 'stop'); run();
}
/** Whom i had lost before event e, if his last news of love was a death: then a wedding is a second one. */
const lost = (i, e) => { const p = X(i).ev.filter(q => q[0] < e[0] && (q[1] === 'wed' || q[1] === 'widow')).pop(); return p && p[1] === 'widow' ? p[2] : null; };
const mates = (i, j) => X(i).ev.some(e => e[1] === 'wed' && e[3] === j);
/** Who is where at age t: the higher count first; equal: who got there first; dead in a race to 40: last.
    Still equal (a couple with one purse, or the same grandchildren): the same place. rank[i] = that place, 0 = first. */
function standing(t) {
  const sc = D.scale[R.goal], k = min(R.end, t), N = R.runners.length, keeps = R.goal === 'joy' || R.goal === 'line', dead = i => { const e = X(i).ev.find(q => q[1] === 'die'); return e ? e[0] : Infinity; };
  if (t >= R.end) return { order: R.order, rank: R.place };
  const v = R.runners.map((r, i) => { const m = r.m, u = min(k, m.length - 1), f = min(floor(u), m.length - 1), g = min(m.length - 1, f + 1), gone = !keeps && k >= dead(i);
    const now = R.goal === 'line' ? m[f] : m[f] + (m[g] - m[f]) * (u - f); let since = f; if (R.goal === 'line') while (since > 0 && m[since - 1] >= m[f]) since--;
    return { i, now: gone ? -1e9 + dead(i) : now / sc, since }; });
  const order = v.sort((p, q) => q.now - p.now || p.since - q.since || p.i - q.i).map(o => o.i), rank = Array(N), even = (p, q) => p.now === q.now && p.since === q.since && (R.goal === 'line' || mates(p.i, q.i));
  order.forEach((i, p) => { rank[i] = v[p].now === 0 && R.goal === 'line' ? -1 : p && even(v[p - 1], v[p]) ? rank[order[p - 1]] : p; });      // no child yet: nobody has a place
  return { order, rank };
}
const leaderAt = (st, was) => st.rank[st.order[0]] < 0 ? null : st.rank[was] === 0 ? was : st.order[0];      // a leader stays until someone does strictly better
/** The age of the last change of leader: the one line of the race the crier must not lose. */
function lastLead() { let who = null, at = 0; for (let t = 0; t < R.end; t += 0.05) { const top = leaderAt(standing(t), who); if (top !== who) { who = top; at = t; } } return at; }
const total = (side, rank) => R[side].reduce((s, i) => s + (D.points[rank[i]] || 0) * (R.dbl[side] === i ? D.double : 1), 0);
function hud(t) {
  const { rank } = standing(t), a = total('you', rank), b = total('stat', rank);
  $('hudage').textContent = `Age ${floor(t)}`; if ($('ptsyou').textContent !== `${a}`) bump($('ptsyou'), a); if ($('ptsstat').textContent !== `${b}`) bump($('ptsstat'), b);
  $('rope').style.left = `${50 - 42 * (a - b) / max(12, a + b)}%`;
}
function bump(e, v) { e.textContent = v; e.classList.remove('bump'); void e.offsetWidth; e.classList.add('bump'); }
function run() {
  R.running = true; W.set({ moving: true }); if (R.lead) R.lead.since = performance.now();      // a lead taken just before a stop is told after it
  let last = performance.now(), calm = last, ranks = '', gear = 1;
  const loop = now => {
    if (!R.running) return; requestAnimationFrame(loop);
    const dt = min(0.05, (now - last) / 1000); last = now;
    const quiet = now - calm > 3000 / SPEED && W.t < R.end - 3; gear += ((quiet ? 2.5 : 1) - gear) * min(1, 4 * dt * SPEED);      // nobody changes place: time runs faster
    const grief = voice.kind === 'die' && now < voice.from + 1000 / SPEED ? 0.4 : 1;                                                   // a death slows the walk for a second
    R.clock = (R.clock || 0) + dt * pace(W.t) * SPEED * (faster ? max(2.2, gear) : gear) * grief; $('hudage').classList.toggle('quick', quiet);
    const stopAge = [0, 18, 30][R.stopAt] ?? R.end, t = min(R.clock, stopAge); R.clock = t;
    W.t = W.reduced ? floor(t) : t;
    while (R.next < R.queue.length && R.queue[R.next].e[0] <= t) {
      const { i, e } = R.queue[R.next++], team = taken(i), [w, text, tune] = cry(X(i).n, e, lost(i, e));
      const idle = e[1] === 'grand' && R.goal !== 'line';                                       // grandchildren are news only when they count
      if (e[1] === 'die' || (team && !idle && e[1] !== 'orphan')) W.pop(i, e);
      if (e[1] === 'wed' && e[3] != null) { const pair = [i, e[3]].sort().join(); if (!R.weds.has(pair)) { R.weds.add(pair); shout(4, together(...[i, e[3]].map(q => X(q).n + (lost(q, e) ? ' (widowed)' : '')), R.goal), 'wed', now, 'pair'); } continue; }
      if (e[1] === 'die') shout(w, text, team ? tune : null, now, 'die'); else shout(idle ? 0.2 : team ? w : w - 1.5, text, team && !idle ? tune : null, now);
    }
    while (R.jump < R.jumps.length && R.jumps[R.jump].at <= t) {
      const j = R.jumps[R.jump++]; if (!taken(j.i) && j.i !== R.leader) continue;
      W.note(j.i, j.at, swingTag(j)); shout(2.1, swing(X(j.i).n, X(j.i).girl, j), null, now);
    }
    const st = standing(t), top = leaderAt(st, R.leader); W.set({ rank: st.rank, leader: top });
    if (st.rank.join() !== ranks) { ranks = st.rank.join(); calm = now; }
    if (t > 2 && top !== R.leader) { R.lead = R.leader == null && R.goal !== 'line' ? null : { since: now, from: R.leader, last: t > R.lastLead - 0.06 }; R.leader = top; }
    if (R.lead && now - R.lead.since > (R.lead.last ? 6000 : 2000) / SPEED) R.lead = null;                              // old news is no news
    if (R.lead && top != null && now - R.lead.since > 200 / SPEED) {                             // said only of whoever leads right now
      const n = X(top).n, o = R.lead.from, on = o != null && !X(o).ev.some(e => e[1] === 'die' && e[0] <= t);
      if (shout(R.lead.last ? 5 : taken(top) ? 2.6 : 2.2, pick([`${n} takes the lead!`, `New leader: ${n}!`, ...(on ? [`${n} passes ${X(o).n}!`, `${X(o).n} slips, ${n} is in front!`] : [])]), 'lead', now, 'lead', top)) R.lead = null;
    }
    hush(now);
    hud(t);
    if (t >= stopAge) { R.running = false; $('hudage').classList.remove('quick'); W.set({ moving: false }); if (stopAge === R.end) finish(); else stop(R.stopAt); }
  };
  requestAnimationFrame(loop);
}

/* ---------------- the two stops ---------------- */
function bestSwap(team, open, s) {
  if (!team.length || !open.length) return null;
  const out = team.reduce((a, i) => guess(i, s).e < guess(a, s).e ? i : a), inn = open.reduce((a, i) => guess(i, s).e > guess(a, s).e ? i : a);
  return { out, inn, gain: guess(inn, s).e - guess(out, s).e };
}
/** The Statistician's move: the rule of play/draft_data.py (statistician_move). */
function rivalMove(team, open, dbl, s) {
  const b = bestSwap(team.filter(i => i !== dbl), open, s), can = team.filter(i => alive(i, s));
  if (dbl == null && can.length && !(s === 1 && b && b.gain > D.swap18)) return { what: 'double', i: can.reduce((a, q) => guess(q, s).e > guess(a, s).e ? q : a) };
  return b && b.gain >= D.swapmin ? { what: 'swap', ...b } : { what: 'pass' };
}
/** The points [you, Statistician] if your two moves had been these ({1: move, 2: move}); he answers by his rule. Null if a move would not have been allowed. */
function replay(moves) {
  const you = [...R.drafted.you], stat = [...R.drafted.stat], dbl = { you: null, stat: null }, open = s => R.runners.map((_, i) => i).filter(i => !you.includes(i) && !stat.includes(i) && alive(i, s));
  for (const s of [1, 2]) {
    const m = moves[s];
    if (m && m.what === 'double') { if (dbl.you != null || !you.includes(m.i) || !alive(m.i, s)) return null; dbl.you = m.i; }
    if (m && m.what === 'swap' && m.out !== m.inn) { if (dbl.you === m.out || !you.includes(m.out) || !open(s).includes(m.inn)) return null; you[you.indexOf(m.out)] = m.inn; }
    const q = rivalMove(stat, open(s), dbl.stat, s); if (q.what === 'double') dbl.stat = q.i; else if (q.what === 'swap') stat[stat.indexOf(q.out)] = q.inn;
  }
  const sum = (team, d) => team.reduce((a, i) => a + D.points[R.place[i]] * (d === i ? D.double : 1), 0); return [sum(you, dbl.you), sum(stat, dbl.stat), you];
}
async function stop(s) {
  const age = [0, 18, 30][s], st = standing(age), box = $('stopbox'), marks = () => { W.set({ doubles: { [R.dbl.you ?? -1]: 2, [R.dbl.stat ?? -1]: 2 } }); hud(age); };      // the island and the score follow every move at once
  R.at = R.at || {}; R.at[age] = st.rank; await mourn(); sound.play('stop');
  await wait(450); W.clearTags(); screen('stop'); box.replaceChildren();
  const told = share(D.r2[R.goal], age), head = el('div', 'stophead');
  head.append(el('h2', '', `They turn ${age}. One move.`), el('p', '', `At ${age}, a card like these tells ${told} % of how this race ends${s === 1 ? ` (at birth: ${share(D.r2[R.goal], 0)} %)` : ''}. ${R.dbl.you == null ? 'Double someone now, or keep it?' : 'Your double is already given.'}${R.goal === 'line' ? ' Same count? Whoever got there first is ahead.' : ''}`));
  const yours = el('div', 'group yours'), open = el('div', 'group open'), theirs = el('div', 'group theirs'), foot = el('div', 'stopfoot'), line = el('p', 'askline', 'Tap a button under one of your runners.');
  const byRank = (a, b) => (st.rank[a] < 0 ? 9 : st.rank[a]) - (st.rank[b] < 0 ? 9 : st.rank[b]);
  const rankOf = i => el('span', 'rank', st.rank[i] < 0 ? 'no child yet' : `${nth(st.rank[i] + 1)} · ${(D.points[st.rank[i]] || 0) * (R.dbl.you === i || R.dbl.stat === i ? D.double : 1)} pts`.replace(/ 1 pts$/, ' 1 pt')), living = () => free().filter(i => alive(i, s));
  await new Promise(done => {
    let leaving = null;
    const close = async (text, tune) => { yours.querySelectorAll('button').forEach(b => { b.disabled = true; }); keep.disabled = true; line.textContent = text; if (tune) sound.play(tune); draw(); marks(); await wait(700); done(); };
    const draw = (locked = keep.disabled) => {
      yours.replaceChildren(el('h3', '', 'Yours')); open.replaceChildren(el('h3', '', 'Free')); theirs.replaceChildren(el('h3', '', 'Statistician'));
      for (const i of [...R.you].sort(byRank)) {
        const c = card(i, s, { tag: 'div', cls: `you${leaving === i ? ' leaving' : ''}`, chips: 3 }); c.prepend(rankOf(i)); const act = el('div', 'acts');
        if (R.dbl.you === i) c.append(el('span', 'x2', '×2'));
        const two = el('button', 'pill two', '×2 Double'), sw = el('button', 'pill', leaving === i ? 'Cancel' : 'Swap'); two.disabled = locked || R.dbl.you != null || !alive(i, s); sw.disabled = locked || R.dbl.you === i || !living().length;
        two.onclick = () => { R.dbl.you = i; R.doubleAt = age; R.moves[s] = { what: 'double', i }; close(`${X(i).n}'s points now count twice.`, 'pick'); };
        sw.onclick = () => { leaving = leaving === i ? null : i; line.textContent = leaving == null ? 'Tap a button under one of your runners.' : `Who replaces ${X(i).n}? Tap a free runner.`; draw(); if (leaving != null) open.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); };
        act.append(two, sw); c.append(act); yours.append(c);
      }
      for (const i of living()) { const c = card(i, s, { cls: leaving != null ? 'call' : '', chips: 3 }); c.prepend(rankOf(i)); c.disabled = locked || leaving == null;
        c.onclick = () => { const o = leaving; R.you[R.you.indexOf(o)] = i; R.swaps.push([o, i, alive(o, s)]); R.moves[s] = { what: 'swap', out: o, inn: i }; leaving = null; W.teams(R.you, R.stat); close(`${X(i).n} joins you, ${X(o).n} goes free.`, 'pick'); }; open.append(c); }
      const dead = free().filter(i => !alive(i, s)); if (dead.length || !living().length) open.append(el('p', 'fact gone', `${dead.length ? `Dead: ${dead.map(i => X(i).n).join(', ')}.` : ''}${living().length ? '' : ' Nobody is left to take in.'}`));
      for (const i of [...R.stat].sort(byRank)) { const c = card(i, s, { tag: 'div', cls: 'stat', chips: 3 }); c.prepend(rankOf(i)); if (R.dbl.stat === i) c.append(el('span', 'x2', '×2')); theirs.append(c); }
    };
    const keep = el('button', 'pill keep', 'No move, go on'); keep.onclick = () => close('You keep your team.', null);
    foot.append(line, keep); box.append(head, yours, open, theirs, foot); draw(); box.scrollTop = 0; R.redraw = draw; W.inset(box.offsetHeight + 26);
  });
  /* the Statistician answers */
  const b = rivalMove(R.stat, free().filter(i => alive(i, s)), R.dbl.stat, s), foot2 = $('stopbox').querySelector('.askline'); let text;
  if (b.what === 'double') { const { i } = b; R.dbl.stat = i; text = `The Statistician doubles ${X(i).n}: ${guess(i, s).e.toFixed(1)} points expected, his best.`; }
  else if (b.what === 'swap') { R.stat[R.stat.indexOf(b.out)] = b.inn; text = `The Statistician swaps ${X(b.out).n} for ${X(b.inn).n}: he expects ${b.gain.toFixed(1)} points more.`; }
  else text = 'The Statistician keeps his team.';
  foot2.textContent = text; foot2.classList.add('rivalmove'); sound.play('rival'); R.redraw(true); W.teams(R.you, R.stat); marks();
  const go = $('stopbox').querySelector('.keep'); go.disabled = false; go.textContent = age === 18 ? 'On to 30' : 'To the finish'; go.className = 'go keep'; go.focus({ preventScroll: true });
  await new Promise(done => { go.onclick = done; });
  R.stopAt = s + 1; W.inset(0); screen('race'); hud(age);
  voice = { until: 0, weight: 0 }; if (!R.lead) shout(0.5, age === 18 ? pick(['Off they go, into the world!', 'School is out. Life begins.']) : pick(['Now it counts.', 'Thirty! The serious years.']), null); run();
}

/* ---------------- the finish ---------------- */
function teamsBeaten() {                                        // among the 55 other teams of three, before doubling: ties count half
  const pts = i => D.points[R.place[i]], mine = R.you.reduce((a, i) => a + pts(i), 0); let below = 0, same = -1;
  for (let a = 0; a < 8; a++) for (let b = a + 1; b < 8; b++) for (let c = b + 1; c < 8; c++) { const v = pts(a) + pts(b) + pts(c); if (v < mine) below++; else if (v === mine) same++; }
  return { below, share: 100 * (below + same / 2) / 55 };
}
async function finish() {
  const { rank } = standing(R.end), a = total('you', rank), b = total('stat', rank), won = a > b, n = X(R.order[0]).n, first = R.order.filter(i => R.place[i] === 0).map(i => X(i).n);
  R.done = true; await mourn(); shout(9, first.length > 1 ? `${first.join(' and ')} win together!` : `${n} wins the race!`, 'lead'); W.cheer(R.order[0]); await wait(1900);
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
  box.append(judged(a, b), decided()); const nav = el('div', 'nav'), again = el('button', 'go', 'One more race'), home = el('button', 'pill', 'Home'); again.onclick = newRound; home.onclick = title; nav.append(again, home); box.append(nav);
  await wait(2700); sound.play(won ? 'win' : 'lose'); if (fresh.length) { await wait(700); sound.play('badge'); }
}

/** Your moves, judged by the finish: each one is undone (or the double given to someone else), the Statistician answers by his rule, and the points are counted again. */
function judged(a, b) {
  const d = el('section', 'judged'), place = i => nth(R.place[i] + 1), rows = [], he = i => X(i).girl ? 'her' : 'him', age = [0, 18, 30], other = s => 3 - s;
  const instead = alt => { const then = Math.sign(alt[0] - alt[1]), now = Math.sign(a - b); const same = alt[0] === a && then === now; return same ? 'nothing changes for you' : `${alt[0]} points instead of ${a}${then === now ? '' : then > 0 ? ', and the win' : then < 0 ? ', and a defeat' : ', and a draw'}`; };
  for (const s of [1, 2]) {
    const m = R.moves[s]; if (!m) continue;
    if (m.what === 'swap') {
      const { out, inn } = m, q = R.moves[other(s)], later = q && s === 1 ? { ...q, ...(q.i === inn ? { i: out } : {}), ...(q.out === inn ? { out } : {}) } : q;
      const alt = replay({ [s]: null, [other(s)]: later }) || replay({ [s]: null, [other(s)]: null }); if (!alt) continue;
      const won = R.place[out] === 0, e = i => guess(i, s).e.toFixed(1);
      rows.push([a - alt[0], `At ${age[s]} you let ${X(out).n} go (${won ? 'who won' : place(out)}) for ${X(inn).n} (${place(inn)}). Keeping ${he(out)}: ${instead(alt)}.`, `The forecast at ${age[s]}: ${X(out).n} ${e(out)} points, ${X(inn).n} ${e(inn)}.`]);
    } else {
      const with2 = R.drafted.you.concat(R.swaps.map(q => q[1])).filter(i => i !== m.i).map(i => [i, replay({ ...R.moves, [s]: { what: 'double', i } })]).filter(q => q[1]).sort((p, q) => q[1][0] - p[1][0])[0], gain = D.points[R.place[m.i]];
      const better = with2 && with2[1][0] > a;
      rows.push([better ? a - with2[1][0] : gain, `At ${age[s]} you doubled ${X(m.i).n} (${place(m.i)}): ${gain ? `${count(gain, 'more point')}` : 'nothing gained'}. ${better ? `On ${X(with2[0]).n} (${place(with2[0])}): ${instead(with2[1])}.` : 'No other double would have paid more.'}`]);
    }
  }
  if (R.dbl.you == null) {
    const s = !R.moves[2] ? 2 : !R.moves[1] ? 1 : 0, best = s && R.you.map(i => [i, replay({ ...R.moves, [s]: { what: 'double', i } })]).filter(q => q[1]).sort((p, q) => q[1][0] - p[1][0])[0];
    if (best && best[1][0] > a) rows.push([a - best[1][0], `You never gave your double. On ${X(best[0]).n} (${place(best[0])}) at ${age[s]}: ${instead(best[1])}.`]);
    else rows.push([0, s ? 'You never gave your double. It would have brought nothing.' : 'Two swaps, no double: nobody of yours counted twice.']);
  }
  d.append(el('h3', '', 'Your moves, after the fact'));
  for (const [v, text, note] of rows) { const r = el('div', 'move'), p = el('p', '', text); if (note) p.append(el('small', '', note)); r.append(el('b', v > 0 ? 'good' : v < 0 ? 'bad' : '', v > 0 ? `+${v}` : v < 0 ? `−${-v}` : '0'), p); d.append(r); }
  return d;
}
/** Runners who share a place, and why. */
function sharing() {
  const out = [];
  for (let p = 0; p < 8; p++) {
    const who = R.order.filter(i => R.place[i] === p); if (who.length < 2 || !D.points[p]) continue;
    const names = who.map(i => X(i).n).join(' and '), wed = who.length === 2 && mates(...who);
    out.push(`${names} ${!wed ? 'have the same count, reached at the same age' : R.goal === 'line' ? 'married each other: same children, same grandchildren' : 'married each other: one home, one purse, the same wealth'}. So they share place ${p + 1}, and each brings ${count(D.points[p], 'point')}.`);
  }
  return out;
}
/** Grandchildren: equal counts set apart by the age at which they were reached (the best placed pair that brings points). */
function firstThere() {
  if (R.goal !== 'line') return null;
  const last = i => X(i).m[X(i).m.length - 1], reach = i => X(i).m.findIndex(v => v >= last(i)) - 1;
  for (let k = 1; k < 8; k++) {
    const [a, b] = [R.order[k - 1], R.order[k]], n = last(a); if (!n || n !== last(b) || R.place[a] === R.place[b] || !D.points[R.place[a]]) continue;
    return `${X(a).n} and ${X(b).n} both count ${count(floor(n / 10), 'grandchild', 'grandchildren')} and ${count(n % 10, 'child', 'children')}. ${X(a).n} got there first, at ${reach(a)} against ${reach(b)}, so ${X(a).n} is ahead.`;
  }
  return null;
}

/** The one card after each race. */
function decided() {
  const win = R.order[0], r = X(win), n = r.n, d = el('section', 'decided'), p = (...parts) => { const q = el('p'); q.append(...parts); d.append(q); return q; };
  d.append(el('h3', '', 'What actually decided it?'));
  const both = R.order.filter(i => R.place[i] === 0), lead = both.length > 1 ? both.map(i => X(i).n).join(' and ') : n;
  let how = `${lead} ${both.length > 1 ? 'were' : 'was'} in front from 18 on.`;
  if (R.turn != null) { const far = e => abs(e[0] - R.turn + 0.5), near = both.length > 1 ? null : r.ev.filter(e => turning[e[1]] && far(e) <= 1.5 && (R.goal === 'line' || e[1] !== 'grand')).sort((a, b) => far(a) - far(b))[0];
    how = R.turn >= R.end ? `${lead} won at the very line.` : `${lead} took the lead for good at ${R.turn}.${near ? R.goal === 'line' && near[1] === 'grand' ? '' : ` The nearest event on record: ${r.girl ? 'she' : 'he'} ${turning[near[1]]} at ${floor(near[0])}. That is timing, not proof of a cause.` : ''}`; }
  const [a, b, c] = [0, 1, 2].map(s => placeAt(win, s)), path = `${nth(a)} of 8 at birth, ${nth(b)} at 18, ${nth(c)} at 30`;
  p(how, a + b + c <= 4 ? ` The Statistician saw it coming: ${path}.` : min(a, b, c) >= 5 ? ` The Statistician never saw it coming: ${path}.` : ` The Statistician's forecast for ${n}: ${path}.`);
  for (const text of [...sharing(), firstThere()]) if (text) p(text);
  const cv = el('canvas', 'curve'), curve = D.r2[R.goal]; d.append(cv); drawCurve(cv, curve);
  const [q0, q1, q2] = [0, 18, 30].map(k => share(curve, k));
  p(`Over ${D.about.worlds} recorded worlds, the cards told ${q0} % of the final places at birth, ${q1} % at 18, ${q2} % at 30. The rest: choices, meetings and dice that no card shows.`);
  const [k9, v9] = curve[curve.length - 1]; p(`The curve stops at ${round(100 * v9)} %, not 100 %, because its last point is age ${k9}: places still change in the ${R.end - k9} years left, and a straight-line forecast misses part of the card.`);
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
    row('The average life', g.mean.toFixed(1)); for (const w of g.why) { row(said(w, r.traits), signed(w[1]), w[1]); sum += w[1]; } if (abs(g.p - sum) >= 0.5) row('everything else on the card', signed(g.p - sum), g.p - sum); row('Forecast: does better than', `${g.p} of 100`); parts.push(t);
    parts.push(el('p', '', `That made ${r.n} the Statistician's ${nth(placeAt(i, s))} choice of 8, worth ${g.e.toFixed(1)} points on average. Real finish: ${nth(R.place[i] + 1)}.`));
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
    `The race is counted once a year. Between two years the path is a straight line. When a fortune doubles or halves within two years, the label names the nearest event in time. That is a date, not a cause: the record does not say why.`,
    `Two runners with exactly the same result share the place and its points: mostly couples, who have one purse or the same children.`,
    `The rounds were chosen. Of all the crops of eight, we kept the quarter where the leader changes most often after 18, then drew ${D.rounds.length / 4} for each kind of race at random. The lives are untouched, but expect more overtakes here than in an ordinary crop. Every percentage quoted in the game is measured on every newborn whose life we could follow to the finish (up to ${D.facts.lives.toLocaleString('en')}), not on the chosen rounds.`,
    `The Statistician is a linear regression. For each race it was fitted on the other ${A.worlds - 1} worlds, never on the one you play. It reads the same cards as you, and it can be beaten: most of a life is not on the card.`,
    `Points: 10, 6, 4, 2, 1, then nothing. One runner per team counts double. A win adds 10 to your score, plus 2 for each win before it in the streak (10 at most). "Your eye" is the share of the other possible teams your three runners beat: guessing gives 50.`,
    `Colours tell the eight runners apart. A coral flag is yours, a blue flag is the Statistician's. Houses follow the place in the village: from ruin (poorest fifth) to manor (richest fifth). Trees, waves and walking are decoration.`];
  paper(el('h2', '', 'About the race'), ...ps.map(t => el('p', '', t)));
}

$('play').onclick = newRound; $('openalbum').onclick = album; $('openabout').onclick = about;
$('sound').onclick = () => { const on = sound.toggle(); $('sound').textContent = `Sound: ${on ? 'on' : 'off'}`; $('sound').setAttribute('aria-pressed', on); $('sound').classList.toggle('on', on); };
$('speed').onclick = () => { faster = !faster; $('speed').setAttribute('aria-pressed', faster); $('speed').textContent = faster ? 'Normal' : 'Faster'; };
self.RACE = { get round() { return R; }, D, replay: m => replay(m || R.moves), get voice() { return voice; } };       // for the tests
void ceil; title();
