// One life: the page. The engine (play/life.py) decides everything; this file shows it and asks you.
import * as toy from '../kit/lib/toy.js';
import { connect } from '../keeper/engine.js';
import { createIsland } from './island.js';

const $ = id => document.getElementById(id), app = $('app');
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const add = (p, ...kids) => { for (const k of kids) if (k) p.append(k); return p; };
const f1 = v => (Math.round(v * 10) / 10).toFixed(1), pc = v => Math.round(v * 100), wait = ms => new Promise(r => setTimeout(r, ms));
const narrow = () => innerWidth <= 760, T = toy.tokens();
const NEEDS = [['h', 'Food', 'food'], ['F', 'Rest', 'sea-deep'], ['c', 'Comfort', 'wood'], ['s', 'Savings', 'money'], ['fam', 'Family', 'love']];
const YEAR_MS = 3300;

let raw, S = {}, folkNames = new Map(), island;
island = createIsland($('world'), { nameOf: id => folkNames.get(id) || '', onHover: hover });

/* One call at a time, the most urgent first: what you wait for, then your next year, then the twin and the nursery.
   A guess (the year after the choice you will probably make) that is no longer wanted and has not started is dropped. */
const line = []; let working = false;
function engine(method, args = {}, rank = 0) {
  const job = { method, args, rank }; job.promise = new Promise((yes, no) => { job.yes = yes; job.no = no; }); job.promise.job = job; job.promise.catch(() => {});
  line.push(job); run(); return job.promise;
}
async function run() {
  if (working) return; working = true;
  while (line.length) { const job = line.reduce((a, b) => b.rank < a.rank ? b : a); line.splice(line.indexOf(job), 1);
    try { job.yes(await raw(job.method, job.args)); } catch (e) { job.no(e); } }
  working = false;
}
function drop(promise) { const i = promise ? line.indexOf(promise.job) : -1; if (i >= 0) { line.splice(i, 1); promise.job.no(new Error('dropped')); } }

/* ---------------------------------------------------------------- small things */
const tip = add(document.body, el('div', 'tip hide')).lastElementChild;
let hovered = null;
function hover(p, mouse) {
  if (!p || !mouse || app.classList.contains('at-cover')) { if (hovered) tip.classList.add('hide'); hovered = null; return; }
  if (hovered !== p.id) { hovered = p.id; tip.textContent = ''; add(tip, el('b', '', folkNames.get(p.id)), document.createTextNode(`${p.rel === 'you' ? ', you' : p.rel ? `, your ${p.rel}` : ''}, ${Math.floor(p.age)} · happiness ${pc(p.H)}`)); tip.classList.remove('hide'); }
  tip.style.left = Math.min(mouse.cx + 16, innerWidth - 230) + 'px'; tip.style.top = mouse.cy + 12 + 'px';
}
let ac = null, loud = false;
function note(step, long = 0.5, gain = 0.05) {                       // soft wooden notes on a five-note scale; off until asked for
  if (!loud) return; const f = 220 * 2 ** ([0, 2, 4, 7, 9][((step % 5) + 5) % 5] / 12 + Math.floor(step / 5)), t = ac.currentTime, o = ac.createOscillator(), g = ac.createGain();
  o.type = 'triangle'; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(gain, t + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t + long); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + long);
}
const chord = steps => steps.forEach((s, i) => setTimeout(() => note(s, 1.1), i * 110));
const queue = []; let telling = false;
async function said(text, urgent) {                                  // on Faster only the newest is told: a toast never talks about years long gone
  if (S.fast && !urgent) queue.length = 0;
  queue.push({ text, at: performance.now() }); if (queue.length > 2) queue.shift(); if (telling) return; telling = true;
  while (queue.length) { const q = queue.shift(); if (performance.now() - q.at > (S.fast ? 1400 : 3300)) continue;
    $('said').textContent = q.text; $('said').classList.add('on'); await wait(S.fast ? 1000 : 2100); $('said').classList.remove('on'); await wait(S.fast ? 80 : 200); }
  telling = false;
}
function fail(err) { console.error(err); $('said').textContent = 'Something broke: ' + err.message; $('said').classList.add('on'); }
const learn = scene => { for (const p of scene.folk) folkNames.set(p[0], p[7]); };
function room() {                                                    // the part of the screen the island may use
  const asking = app.classList.contains('asking'), n = narrow(), H = innerHeight;
  if (app.classList.contains('at-cover')) return island.setView({ side: 0, top: 0, bottom: 0 });
  if (app.classList.contains('at-end')) return island.setView(n ? { side: 0, top: 0, bottom: H * 0.66 } : { side: innerWidth * 0.62, top: 0, bottom: 0 });
  island.setView(n ? { side: 0, top: asking ? 64 : 150, bottom: asking ? Math.min(H * 0.64, $('panel').offsetHeight) : 150 } : { side: asking ? 400 : 0, top: 84, bottom: 140 });
}
addEventListener('resize', () => { room(); drawHills(); });

/* ---------------------------------------------------------------- the cover: three lives */
let dealt = Math.floor(Math.random() * 1e6);
let nursery = [];
async function nurse(c, rank) {                                      // the three childhoods are lived while you read the cards
  const key = c.seed + '-' + c.me; try { while (nursery.includes(key) && app.classList.contains('at-cover') && !(await engine('nurse', { seed: c.seed, me: c.me }, rank)).ready); } catch { /* the real start says what is wrong */ }
}
async function cover() {
  app.className = 'at-cover'; for (const id of ['me', 'race', 'dock', 'ending']) $(id).classList.add('hide'); $('cover').classList.remove('hide');
  island.clear(); island.mode('cover'); room();
  const box = $('cards'); box.textContent = ''; for (let i = 0; i < 3; i++) box.append(el('div', 'born ghost'));
  $('others').disabled = true;
  const { cards } = await engine('deal', { deal: dealt }); box.textContent = '';
  for (const c of cards) {
    const b = el('button', 'born'), cv = el('canvas'), ul = el('ul');
    for (const w of c.words) { const li = el('li', '', w.text[0].toUpperCase() + w.text.slice(1)); li.title = w.why; ul.append(li); }
    add(b, cv, el('b', '', c.name), el('small', '', `${c.sex ? 'A boy' : 'A girl'} of ${Math.floor(c.age)}, ${c.family}`), ul, el('span', 'go', `Live ${c.first}'s life`));
    b.addEventListener('click', () => begin(c)); box.append(b);
    portrait(cv, c); b.addEventListener('pointerenter', () => nurse(c, 3));
  }
  $('others').disabled = false; nursery = cards.map(c => c.seed + '-' + c.me); for (const c of cards) nurse(c, 5);
}
function portrait(cv, c) {
  const s = toy.stage(cv, { w: narrow() ? 27 : 60, h: 30, onFrame(s) {
    const x = s.ctx, W = cv.clientWidth / s.at.k, H = cv.clientHeight / s.at.k; x.clearRect(0, 0, 60, 200);
    const by = Math.min(H - 5, 25); toy.ellipse(x, W / 2, by + 1, Math.min(26, W * 0.46), 5.5, T.sand); toy.ellipse(x, W / 2, by, Math.min(24, W * 0.42), 4.6, T.grass);
    if (W > 40) { toy.tree(x, W / 2 - 17, by - 0.5, 1.5, toy.bob(s.t, c.me, 0.3, 5)); toy.house(x, W / 2 + 15, by + 0.6, 1); }
    toy.peg(x, W / 2, by + 1.5, { fam: c.fam, sex: c.sex ? 0 : 1, k: 2.4, lift: s.mouse && !s.reduced ? toy.hop(s.t, 0, 2) : 0 });
  } });
  return s;
}
$('others').addEventListener('click', () => { dealt++; cover().catch(fail); });

/* ---------------------------------------------------------------- one life, from childhood to the grave */
async function begin(card) {
  $('cover').classList.add('hide'); app.className = ''; $('ending').classList.add('hide'); $('ending').textContent = ''; queue.length = 0;
  S = { card, tick: 0, hand: { purse: 'model', child: false, love: true }, years: [], twin: [], twinAt: {}, mine: {}, rows: 0, twinAge: 18, twinDead: false, fast: S.fast, paused: false, run: (S.run || 0) + 1 };
  const run = S.run;
  folkNames = new Map(); island.clear(); shut(); $('r-you').textContent = $('r-twin').textContent = '0.0'; $('r-edge').textContent = ''; $('racesay').textContent = 'Happy years so far. Your twin starts today, like you.';
  $('pause').textContent = 'Pause'; $('pause').classList.remove('on'); $('change').textContent = 'Change how I live';
  const born = await engine('new', { seed: card.seed, me: card.me }); S.game = born.game; S.first = born.first; S.card = { ...card, sex: born.sex };
  learn(born.scene); island.set(born.scene, {}, false); island.mode('life'); room();
  $('me').classList.remove('hide'); $('name').textContent = born.name; $('age').textContent = Math.floor(born.age); $('status').textContent = 'Childhood. Your parents decide.';
  said(`This is ${born.first}. This is you.`);
  for (;;) {
    const g = await engine('grow', { game: S.game }); if (S.run !== run) return;
    learn(g.scene); const ms = 1100; island.set(g.scene, lateness(g.news, g.scene.day - 365, 365, ms)); island.pass(g.scene.day, ms);
    for (const e of g.news) if (e.mine) said(e.text);
    $('age').textContent = Math.floor(g.age + 1e-6); S.me = g.me; await wait(ms); if (g.ready) break;
  }
  $('race').classList.remove('hide'); $('dock').classList.remove('hide'); jars(S.me.needs); drawHills();
  await live(run);
}
function lateness(news, day0, span, ms) { const late = {}; for (const e of news) late[e.who] = Math.max(0, Math.min(ms, ms * (e.day - day0) / span)); return late; }

let ahead = null;                                                    // the next stretch, computed while this one plays, or while you choose
const wish = (args = {}) => JSON.stringify([S.tick, S.hand, args]);
function guess(args = {}, rank = 1) {                                 // compute what will probably be asked for
  const key = wish(args); if (ahead && ahead.key === key) return; if (ahead) drop(ahead.promise);
  ahead = { key, promise: engine('go', { game: S.game, tick: S.tick, hand: { ...S.hand }, ...args }, rank) };
}
function ask(args = {}) {
  const key = wish(args); if (ahead && ahead.key === key) { const p = ahead.promise; ahead = null; p.job.rank = 0; return p; }
  if (ahead) { drop(ahead.promise); ahead = null; } return engine('go', { game: S.game, tick: S.tick, hand: { ...S.hand }, ...args });
}
async function pump(age) {                                           // the twin's years, in small steps so that yours never wait long
  S.goal = Math.max(S.goal || 0, age); if (S.pumping) return S.pumping; const run = S.run;
  S.pumping = (async () => { while (S.run === run && !S.twinDead && S.twinAge < S.goal) {
    const r = await engine('twin', { game: S.game, i: S.rows, days: S.over ? 365 : 92 }, 2); if (S.run !== run) return; if (r.part) continue;
    S.rows++; S.twinAge = r.age; S.twinDead = r.dead; if (r.H != null) S.twin.push([r.age, r.H]); S.twinAt[Math.round(r.age)] = r; if (S.beat) S.beat(r); else race(); } })();
  try { await S.pumping; } finally { if (S.run === run) S.pumping = null; }
}
async function live(run) {
  let args = {};
  for (;;) {
    const seg = await ask(args); if (S.run !== run) return;
    args = {}; S.tick = seg.tick;
    if (!seg.ask && !seg.dead) guess();
    pump(seg.age1 + (seg.ask ? 8 : 0.2)).catch(fail);                 // while you think, the twin lives on ahead
    await play(seg); if (S.run !== run) return;
    S.me = seg.me.alive ? seg.me : S.me; S.years = seg.years; S.happy = seg.me.happy; S.age = seg.age1; if (seg.me.alive && Math.abs(S.age - Math.round(S.age)) < 0.01) S.mine[Math.round(S.age)] = S.happy; race();
    if (seg.dead) break;
    status(seg.me);
    if (seg.ask) args = await question(seg.ask);
    else if (S.want) { const board = await engine('board', { game: S.game, tick: S.tick }); if (S.run !== run) return; args = await path({ title: 'A new way to live', why: 'You decide.', about: 'twin', board }); }
    if (S.run !== run) return;
  }
  await ending(run);
}

/* a stretch of life on the island: the clock stops with Pause or an open sheet */
const still = () => S.paused || $('sheet').classList.contains('open');
function play(seg) {
  learn(seg.scene);
  const span = Math.max(1, seg.day1 - seg.day0), ms = Math.max(260, YEAR_MS * (S.fast ? 0.42 : 1) * (S.me && S.me.retired ? 0.75 : 1) * span / 365);
  island.mode('life'); room(); island.set(seg.scene, lateness(seg.news, seg.day0, span, ms)); island.pass(seg.day1, ms);
  const todo = [...seg.news.map(e => [e.day, () => happen(e)]), ...seg.samples.map(q => [q.day, () => { S.live = q; fill(q); }])].sort((a, b) => a[0] - b[0]);
  return new Promise(done => {
    let t = 0, last = performance.now(), held = false; const run = S.run;
    const beat = now => {
      const dt = now - last; last = now; if (S.run !== run) return done();
      if (still()) { if (!held) { island.hold(); held = true; } } else {
        t += dt; if (held) { island.resume(Math.max(1, ms - t)); held = false; }
        const day = seg.day0 + span * Math.min(1, t / ms); $('age').textContent = Math.floor(seg.age0 + (seg.age1 - seg.age0) * Math.min(1, t / ms) + 1e-6);
        while (todo.length && todo[0][0] <= day + 1) todo.shift()[1]();
        if (t >= ms) { if (seg.me.alive) jars(seg.me.needs); note(Math.round((seg.me.alive ? seg.me.needs.H : 0) * 12), 0.4, 0.03); return done(); }
      }
      requestAnimationFrame(beat);
    };
    requestAnimationFrame(beat);
  });
}
function happen(e) {
  if (e.mine) {
    said(e.text); if (e.rel !== 'you' && e.kind === 'birth') { island.say(e.who, folkNames.get(e.who) || '', 'heart'); chord([5, 7, 9]); }
    else if (e.kind === 'pair') chord([5, 7, 9, 10]); else if (e.kind === 'death') chord([4, 2, 0]);
  } else if (e.kind === 'birth') island.say(e.who, '', 'heart'); else if (e.kind === 'death' && /hunger/.test(e.text)) island.say(e.who, `${folkNames.get(e.who)} starved`);
}

/* ---------------------------------------------------------------- the five jars */
let jarEls = null;
function jars(n) {
  if (!n) return; const box = $('jars');
  if (!jarEls) {
    box.textContent = ''; jarEls = {}; const sb = el('div', 'sunbox'), sun = el('div', 'sun'); add(sb, sun, el('span', '', 'Happiness')); box.append(sb); jarEls.sun = sun;
    for (const [k, name, color] of NEEDS) { const j = el('div', 'jar'), gl = el('div', 'glass'), i = el('i'); i.style.setProperty('--c', `var(--${color})`); add(j, add(gl, i), el('span', '', name)); box.append(j); jarEls[k] = { j, i }; }
  }
  for (const [k] of NEEDS) { jarEls[k].j.style.flexGrow = (n.om[k] * 100).toFixed(1); jarEls[k].j.title = `${pc(n.s[k])} % full. It is ${pc(n.om[k])} % of what matters to you.`; }
  fill({ H: n.H, s: n.s });
  const worst = NEEDS.reduce((a, b) => n.part[b[0]] < n.part[a[0]] ? b : a)[0];
  for (const [k] of NEEDS) jarEls[k].j.classList.toggle('worst', k === worst && n.part[k] < 0.93);
  $('jars').setAttribute('aria-label', `Happiness ${pc(n.H)}. ` + NEEDS.map(([k, name]) => `${name} ${pc(n.s[k])} percent`).join(', '));
}
function fill(q) { if (!jarEls) return; for (const [k] of NEEDS) jarEls[k].i.style.height = pc(q.s[k]) + '%'; jarEls.sun.textContent = pc(q.H); jarEls.sun.style.background = toy.happyColor(q.H); }

/** What the coins mean: how long they alone would feed this home. */
const span_ = d => d >= 700 ? `${Math.round(d / 365)} years` : d >= 60 ? `${Math.round(d / 30.4)} months` : `${Math.floor(d)} day${Math.floor(d) === 1 ? '' : 's'}`;
const coins_ = m => `${Math.round(m)} coin${Math.round(m) === 1 ? '' : 's'}`;
const years_ = v => { const n = Math.max(0, Math.round(v)); return n < 1 ? 'less than a year' : `${n} year${n > 1 ? 's' : ''}`; }, more_ = v => { const t = years_(v); return Math.round(v) < 1 ? t + ' more' : t.replace(' ', ' more '); };
const worth = t => t.money < 1 ? 'no coins put aside' : `${coins_(t.money)} = ${span_(t.lasts)} of food`;
function status(m) {
  const kids = m.kids.filter(k => k.alive), home = kids.filter(k => k.home).length, bits = [];
  bits.push(m.home ? (m.school === 2 ? 'At university, still at your parents\' home' : m.school ? 'At school, at your parents\' home' : 'At your parents\' home') : m.mate ? `Lives with ${m.mate.name}` : 'Lives alone');
  if (kids.length) bits.push(`${kids.length} ${kids.length > 1 ? 'children' : 'child'}${home && home < kids.length ? `, ${home} at home` : ''}`);
  if (m.works) bits.push(`works ${m.e} out of 10`); else if (m.retired) bits.push('retired');
  bits.push(m.table ? worth(m.table) : `${Math.round(m.money)} coins at home`); $('status').textContent = bits.join(' · '); $('race').style.setProperty('--under', $('me').offsetHeight + 14 + 'px');
}

/* ---------------------------------------------------------------- the race with the twin */
function race() {                                                    // both counted up to the last birthday the two of you have lived
  drawHills(); let a = Math.floor((S.age || 18) + 1e-6); while (a > 18 && (S.mine[a] == null || !S.twinAt[a])) a--;
  const t = S.twinAt[a]; if (!t || S.mine[a] == null) return;
  const d = (Math.round(S.mine[a] * 10) - Math.round(t.happy * 10)) / 10; $('r-you').textContent = f1(S.mine[a]); $('r-twin').textContent = f1(t.happy);
  $('r-edge').textContent = Math.abs(d) < 0.05 ? 'side by side' : d > 0 ? `${f1(d)} ahead` : `${f1(-d)} behind`;
  $('racesay').textContent = `Happy years so far. Your twin ${t.mate ? 'has a partner' : 'lives alone'}${t.kids ? `, ${t.kids} ${t.kids > 1 ? 'children' : 'child'}` : ''}${t.work > 0.05 ? `, works ${Math.round(t.work)}` : ''}.`;
}
function curve(cv, you, twin, o = {}) {
  const w = cv.clientWidth, h = cv.clientHeight, d = devicePixelRatio || 1; if (!w) return; cv.width = w * d; cv.height = h * d; const c = cv.getContext('2d'); c.scale(d, d);
  const pad = o.axis ? 22 : 4, last = Math.max(o.min || 45, ...you.map(p => p[0]), ...twin.map(p => p[0])) + 1, X = a => pad + (a - 18) / (last - 18) * (w - pad - 8), lo = o.axis ? 0 : 0.3, Y = v => (h - (o.axis ? 18 : 3)) - Math.max(0, v - lo) / (1 - lo) * (h - (o.axis ? 26 : 8));
  if (o.axis) { c.font = `12px ${T.font}`; c.fillStyle = T.inkMuted; c.strokeStyle = T.lip; for (const v of [0, 0.5, 1]) { c.beginPath(); c.moveTo(pad, Y(v)); c.lineTo(w - 6, Y(v)); c.stroke(); c.fillText(v * 100, 0, Y(v) + 4); } c.textAlign = 'center'; for (let a = 20; a < last; a += 10) c.fillText(a, X(a), h - 3); }
  if (you.length) { c.beginPath(); c.moveTo(X(you[0][0]), Y(0)); for (const [a, v] of you) c.lineTo(X(a), Y(v)); c.lineTo(X(you.at(-1)[0]), Y(0)); c.closePath(); c.fillStyle = toy.mix(T.coral, T.card, 0.75); c.fill(); }
  const line = (pts, col, dash, lw) => { if (!pts.length) return; c.beginPath(); c.setLineDash(dash); c.lineWidth = lw; c.lineJoin = 'round'; c.strokeStyle = col; pts.forEach(([a, v], i) => i ? c.lineTo(X(a), Y(v)) : c.moveTo(X(a), Y(v))); c.stroke(); c.setLineDash([]); };
  line(you, T.coral, [], 2.5); line(twin, T.inkSoft, [5, 4], 2);
  if (!o.axis && you.length) { const [a, v] = you.at(-1); c.save(); c.translate(X(a), Y(v)); c.scale(2.1, 2.1); toy.peg(c, 0, 0.5, { color: toy.happyColor(v), sex: S.card.sex ? 0 : 1, k: 0.95 }); c.restore(); }
}
function drawHills() { if (!S.years || $('race').classList.contains('hide')) return; const age = S.age || 18; curve($('hills'), S.years, S.twin.filter(p => p[0] <= Math.max(age, 18) + 0.01)); }

/* ---------------------------------------------------------------- questions */
function open(build) { const p = $('panel'); p.textContent = ''; build(p); p.scrollTop = 0; p.classList.add('open'); app.classList.add('asking'); $('said').classList.remove('on'); room(); setTimeout(room, 450); more(p); const f = p.querySelector('button,input'); if (f && !narrow()) f.focus({ preventScroll: true }); }
function shut() { $('panel').classList.remove('open'); app.classList.remove('asking'); island.mode('life'); room(); }
const question = q => q.kind === 'path' ? path(q) : q.kind === 'gift' ? gift(q) : q.kind === 'love' || q.kind === 'asked' ? love(q) : school(q);
const title = (p, t, text) => { const h = el('h2', '', t); h.id = 'ptitle'; add(p, h, el('p', '', text)); };
function gauge(name, color) { const g = el('div', 'gauge'), b = el('div', 'bar'), i = el('i'), v = el('b'); i.style.setProperty('--c', `var(--${color})`); add(g, el('span', '', name), add(b, i), v); return { g, b, set(f, text) { i.style.width = Math.max(0, Math.min(100, f * 100)) + '%'; v.textContent = text; } }; }

/** A cue that the card goes on under its lower edge. */
function more(p) { const foot = p.querySelector('.foot'), say = el('span', 'more', 'More below'); if (!foot) return; foot.prepend(say); const look = () => say.classList.toggle('hide', p.scrollHeight - p.clientHeight - p.scrollTop < 24); p.onscroll = look; new ResizeObserver(look).observe(p); setTimeout(look, 60); say.addEventListener('click', () => p.scrollBy({ top: 220, behavior: 'smooth' })); }

/** What to say on a quiet birthday: who leads, and the one thing that makes the biggest difference today. */
async function news(p) {                                             // at once with what both have lived, then again when the twin is as old as you
  const late = pump(S.age); await tell(p); if (S.twinAge < Math.round(S.age) && !S.twinDead) { await late; await tell(p); }
}
async function tell(p) {
  const run = S.run, tick = S.tick; if (S.run !== run || S.tick !== tick) return; const c = await engine('compare', { game: S.game, tick }); if (S.run !== run || S.tick !== tick || !c.age) return;
  const d = (Math.round(c.you * 10) - Math.round(c.twin * 10)) / 10, at = c.age === Math.round(S.age) ? '' : `At ${c.age}: `; let t = d ? `${at}your twin is ${f1(Math.abs(d))} happy years ${d < 0 ? 'ahead of' : 'behind'} you. ` : `${at}you and your twin are side by side. `;
  if (c.same) t += 'Your days feel almost the same.'; else { t += `Biggest difference today: ${c.need}${c.full ? `, ${pc(c.full[0])} % for you, ${pc(c.full[1])} % for your twin` : `, better for ${c.better ? 'you' : 'your twin'}`}`;
    const n = k => k ? `${k} child${k > 1 ? 'ren' : ''}` : 'no child'; t += c.key === 'fam' ? ` (you had ${n(c.kids[0])}, your twin ${n(c.kids[1])}).` : ['F', 'joy', 'c', 's'].includes(c.key) && S.me.works && c.work[0] != null ? ` (you work ${c.work[0]}, your twin about ${Math.round(c.work[1])}).` : '.'; }
  p.textContent = t[0].toUpperCase() + t.slice(1);
}

/** Somebody of your family is hungry, in another home. */
function gift(q) {
  return new Promise(done => open(p => {
    title(p, `Your ${q.rel} ${q.name} is hungry`, `${q.n > 1 ? `${q.n} people live there` : `${q.name} lives alone`}, with ${Math.round(q.their)} coins left. You have ${Math.round(q.money)} coins: ${span_(q.lasts)} of food for your home.`);
    const row = el('div', 'choices'), end = v => { shut(); done(v); };
    for (const o of q.offers) { const b = el('button', 'opt', `Send ${Math.round(o.coins)} coins`); b.append(el('small', '', `fills the gap for ${span_(o.days)}`)); b.addEventListener('click', () => { said(`You send ${Math.round(o.coins)} coins to ${q.name}`, true); end({ gift: { to: q.who, coins: o.coins } }); }); row.append(b); }
    const no = el('button', 'pill', 'Not now'); no.addEventListener('click', () => end({})); p.append(row, el('p', 'hint', 'Your twin cannot do this: helping a grown relative is a choice only you have.'), add(el('div', 'foot'), no)); guess({});
  }));
}

/** The crossroads: how hard to work, save or enjoy, a child, love. */
function path(q) {
  S.want = false; $('change').textContent = 'Change how I live';
  const m = S.me, B = q.board || {}; if (!B.purse) return Promise.resolve({});
  return new Promise(done => open(p => {
    title(p, q.title, q.why); let live = null, timer = 0, redraw = () => {}, careLine = null; const about = p.lastElementChild; if (q.about === 'twin') { const say = el('p', 'twinsay', 'Looking at your twin…'); p.append(say); news(say).catch(() => say.remove()); }
    const chosen = () => { clearTimeout(timer); timer = setTimeout(() => guess({ crossroads: true }), 500); };      // the year after this choice is computed while you still look
    if (B.effort) {
      const top = Math.max(...B.effort.filter(r => r.ok).map(r => r.e)); if (S.hand.effort == null) S.hand.effort = Math.max(5, B.least ?? top); S.hand.effort = Math.min(S.hand.effort, top);
      const b = el('div', 'block'), h = el('h3', '', 'How hard do you work?'), n = el('b'), r = el('input'); Object.assign(r, { type: 'range', min: 0, max: 10, step: 1, value: S.hand.effort }); r.setAttribute('aria-label', 'How hard you work, 0 to 10'); h.append(n);
      const pay = gauge('Pays for', 'food'), rest = gauge('Rest left', 'sea-deep'), five = gauge('Pay in 5 years', 'money'), joy = gauge('Joy of work', 'happy-4'), hint = el('p', 'hint');
      const mark = el('u'), baby = el('u', 'soft'), max = Math.max(B.meals * 1.4, ...B.effort.map(x => x.feeds)); mark.style.left = B.meals / max * 100 + '%'; mark.title = 'what this home needs'; pay.b.append(mark); rest.b.append(baby); baby.title = 'with one more baby';
      const feeds = el('div', 'feeds', B.least == null ? `No level feeds everyone here: ${B.effort.reduce((a, r) => r.ok && r.feeds > a.feeds ? r : a).e} comes closest` : B.least === 0 ? 'Every level feeds everyone' : B.meals < 1.01 ? 'feeds you' : 'feeds everyone'); if (B.least) { feeds.classList.add('at'); feeds.dataset.e = B.least; feeds.style.left = `calc(12px + ${B.least / 10} * (100% - 24px))`; if (B.least > 7) feeds.classList.add('end'); }
      const show = () => { let v = +r.value; if (v > top) { v = top; r.value = v; hint.textContent = `Your body cannot hold more than ${top}${m.care ? ' while small children need you' : ''}.`; } else hint.textContent = ''; S.hand.effort = v; const x = B.effort[v]; n.textContent = v;
        pay.set(x.feeds / max, `${f1(x.feeds)} meals`); rest.set(x.rest, pc(x.rest) + ' %'); redraw(v); const mx = B.effort[top].pay5 * 1.05; five.set(x.pay5 / mx, `${f1(x.pay5)} coins`); joy.set(x.joy / 0.2, `+${pc(x.joy)} %`);
        baby.classList.toggle('hide', !(B.child && S.hand.child)); baby.style.left = x.babyrest * 100 + '%'; pay.g.classList.toggle('bad', x.left != null);
        if (x.work < v - 0.2) hint.textContent += ` On days when the children fall to you, your body stops you sooner: about ${f1(x.work)} on average.`;
        const t = m.table; if (x.left != null) hint.textContent += ` You need ${f1(B.meals)} meals a day${f1(x.feeds) === f1(B.meals) ? ', a little more than this' : ''}. ${x.left < 1 ? 'There are no coins to cover the rest.' : `${Math.round(t.money) === 1 ? 'Your last coin covers' : `Your ${coins_(t.money)} cover`} the rest for ${span_(x.left)}. Then hunger.`}`; else if (B.least != null && x.e < B.least) hint.textContent += ` ${f1(B.meals)} meals a day is just what this home needs, with nothing for a bad day.`; else if (!hint.textContent) hint.textContent += `${f1(x.pay)} coins a day for you now. A meal costs ${f1(m.food)}. You have ${worth(t)}.`;
        hint.classList.toggle('warn', x.left != null && x.left < 90 || B.least != null && x.e < B.least && t.lasts < 30); live && (live.textContent = x.left != null && x.left < 90 ? x.left < 1 ? 'Live on, hungry' : `Live on, with food for ${span_(x.left)}` : 'Live on'); if (B.child && S.hand.child && !hint.classList.contains('warn')) hint.textContent += ` With one more baby, ${pc(x.babyrest) < pc(x.rest) ? `rest falls to ${pc(x.babyrest)} %` : `your rest stays at ${pc(x.babyrest)} %`}.`; };
      r.addEventListener('input', () => { show(); chosen(); note(+r.value, 0.15, 0.03); }); S.show = show; add(b, h, r, feeds, pay.g, rest.g, five.g, joy.g, hint); p.append(b); toy.rider(r, 0);
    }
    const pb = el('div', 'block'), row = el('div', 'choices'); add(pb, el('h3', '', 'And the money?'), row);
    const money = new Map();
    for (const [k, name] of [['save', 'Save'], ['model', 'A bit of both'], ['enjoy', 'Enjoy']]) { const c = el('button', 'opt' + (S.hand.purse === k ? ' on' : ''), name), one = el('small'), two = el('small'); add(c, one, two); money.set(k, [one, two]);
      c.setAttribute('aria-pressed', S.hand.purse === k); c.addEventListener('click', () => { S.hand.purse = k; chosen(); for (const o of row.children) { o.classList.toggle('on', o === c); o.setAttribute('aria-pressed', o === c); } }); row.append(c); }
    redraw = v => {                                                  // one day of this home's money, at the effort on the slider
      const P = B.purse[Math.min(v, B.purse.length - 1)], close = (a, b) => Math.abs(P[a].comfort - P[b].comfort) < 0.05;
      for (const [k, [one, two]] of money) { const x = P[k], as = k === 'model' && ['enjoy', 'save'].find(o => close(o, k));
        one.textContent = as ? (close('enjoy', 'save') ? 'today all three are the same: food comes first' : `today the same as ${as === 'enjoy' ? 'Enjoy' : 'Save'}`) : `today: ${f1(x.comfort)} on comfort`;
        two.textContent = as ? 'later, in between' : x.saved >= 0.05 ? `${f1(x.saved)} put aside` : x.saved <= -0.05 ? `${f1(-x.saved)} from savings` : 'nothing put aside'; }
      if (careLine) { const x = B.effort[v]; careLine.textContent = `Care for ${B.child.care_years} years. You two share it by who loses least: at this effort ${pc(x.babyshare) >= 98 ? 'all' : pc(x.babyshare) < 1 ? 'none' : `about ${pc(x.babyshare)} %`} of the home's care is yours, and your rest ${pc(x.babyrest) === pc(x.rest) ? 'stays at' : `goes from ${pc(x.rest)} to`} ${pc(x.babyrest)} %`; } };
    redraw(B.effort ? S.hand.effort : 0);
    p.append(pb);
    const two = (head, key, yes, no, facts) => { const b = el('div', 'block'), ro = el('div', 'choices'), ul = el('ul', 'facts');
      for (const [v, t] of [[true, yes], [false, no]]) { const c = el('button', 'opt' + (S.hand[key] === v ? ' on' : ''), t); c.setAttribute('aria-pressed', S.hand[key] === v); c.addEventListener('click', () => { S.hand[key] = v; chosen(); if (S.show && B.effort) S.show(); [...ro.children].forEach(o => { o.classList.toggle('on', o === c); o.setAttribute('aria-pressed', o === c); }); }); ro.append(c); }
      for (const [t, col] of facts) { const li = el('li', '', t); li.style.setProperty('--c', `var(--${col})`); ul.append(li); } p.append(add(b, el('h3', '', head), ro, ul)); };
    if (B.child) { const c = B.child; two(c.n ? 'Another child?' : 'A child?', 'child', 'We try', 'Not now', [[`Family jar: from ${pc(c.s0)} to ${pc(c.s1)} % full, for life`, 'love'], [`Care for ${c.care_years} years, shared between you two`, 'sea-deep'], [`One more mouth: ${f1(c.food)} coins a day for ${c.years} years`, 'food'], ...(B.effort && c.feeds < 1.2 * (B.meals + 1) ? [[`With a baby you can work up to ${f1(c.top)}: ${f1(c.feeds)} meals a day, for a home that needs ${f1(B.meals + 1)}. ${c.feeds < B.meals + 1 ? 'Somebody goes hungry' : 'Little to spare'}`, 'coral']] : []), [`Possible for ${more_(c.until)}`, 'lip']]); }
    if (B.child && B.effort) { careLine = [...p.querySelectorAll('.facts li')].find(x => x.textContent.startsWith('Care for')); redraw(S.hand.effort); }
    if (!B.child && !m.mate) two('And love?', 'love', 'Open to it', 'Leave me alone', [['You go looking about once a year. The others go looking too, so somebody may ask you at any time. Whoever you turn down stays away for some years.', 'love']]);
    if (q.about === 'table' || q.about === 'child') p.append(pb);         // with an empty table, one more mouth is the question; food comes first anyway
    const go = live = el('button', 'pill on big', 'Live on'); if (B.effort) S.show(); guess({ crossroads: true }); go.addEventListener('click', () => { clearTimeout(timer); shut(); done({ crossroads: true }); }); p.append(add(el('div', 'foot'), go));
  }));
}

/** The dance at the square: ask one after the other, or answer somebody who asks. */
function love(q) {
  return new Promise(done => open(p => {
    const asked = q.kind === 'asked', c0 = q.cands[0]; q.cands.forEach(c => folkNames.set(c.id, c.name));
    title(p, asked ? `${c0.name} asks you` : 'A dance at the square', asked ? `A yes means one home and one purse${c0.fertile > 1 ? ', and perhaps a family' : ''}.` : q.cands.length > 1 ? 'Ask somebody. They have their own taste, and may say no.' : 'One person to ask tonight.');
    const rows = new Map(), finish = v => { setTimeout(() => { shut(); done({ answers: { [q.key]: v } }); }, v == null || v === false ? 250 : 1300); };
    let busy = false;
    const pick = id => {
      const c = q.cands.find(x => x.id === id), b = rows.get(id); if (busy || !c || b.disabled) return;
      if (asked) return;
      if (c.yes) { busy = true; b.querySelector('em').textContent = 'Yes!'; island.heart(id); chord([5, 7, 9, 10]); for (const x of rows.values()) x.disabled = x !== b; leave.disabled = true; finish(id); }
      else { b.disabled = true; b.querySelector('em').textContent = 'No, thank you'; island.no(id); note(1, 0.5); if ([...rows.values()].every(x => x.disabled)) leave.textContent = 'Walk home alone'; }
    };
    for (const c of q.cands) {
      const b = el(asked ? 'div' : 'button', 'cand'), like = c.similar > 0.7 ? 'Very much like you' : c.similar > -0.2 ? 'A bit like you' : c.similar > -1 ? 'Not much like you' : 'Your opposite';
      add(b, el('b', '', `${c.name}, ${Math.floor(c.age)}`), el('em', '', asked ? '' : 'Ask'), el('small', '', `Happiness ${pc(c.H)} · earns ${f1(c.wage)} a day · brings ${coins_(c.coins)}${c.things >= 1 ? ` and things worth ${Math.round(c.things)}` : ''}${c.kids ? ` · ${c.kids} ${c.kids > 1 ? 'children' : 'child'} at home, who would come too` : ''}. ${like}. ${c.fertile > 1 ? `Children possible for ${years_(c.fertile)}.` : 'Too late for children together.'}`));
      b.addEventListener('click', () => pick(c.id)); b.addEventListener('pointerenter', () => island.hot(c.id)); b.addEventListener('pointerleave', () => island.hot(null)); rows.set(c.id, b); p.append(b);
    }
    const foot = el('div', 'foot'), leave = el('button', 'pill', asked ? 'No, thank you' : 'Go home alone'); leave.addEventListener('click', () => { if (busy) return; busy = true; if (asked) island.no(c0.id); finish(asked ? false : null); });
    if (asked) { const yes = el('button', 'pill on big', 'Yes'); yes.addEventListener('click', () => { if (busy) return; busy = true; island.heart(c0.id); chord([5, 7, 9, 10]); finish(true); }); foot.append(yes); }
    foot.append(leave); p.append(foot);
    if (S.me && !S.me.home) { const no = el('button', 'mini', 'Stop looking for love'); no.addEventListener('click', () => { if (busy) return; busy = true; S.hand.love = false; finish(asked ? false : null); }); foot.append(no); }
    island.dance(q.cands.map(c => c.id), id => pick(id)); room(); const kind = q.cands.filter(c => c.yes); if (asked || kind.length === 1) guess({ answers: { [q.key]: asked ? true : kind[0].id } }); else if (!kind.length) guess({ answers: { [q.key]: null } });
  }));
}

function school(q) {
  return new Promise(done => open(p => {
    const me = q.kind === 'study', where = q.level === 1 ? 'school' : 'university';
    title(p, me ? 'Study a little longer?' : `${q.name} is ${q.level === 1 ? 15 : 18}`, me ? 'You could go to university. You would live with your parents, and earn nothing until you finish.' : `Do you pay for ${where}?`);
    const ul = el('ul', 'facts'), days = Math.floor(q.purse / q.fee);
    for (const [t, col] of [[`${q.years} years, ${f1(q.fee)} coins a day, paid by ${me ? 'your parents' : 'your home'}`, 'money'], [`The home has ${Math.round(q.purse)} coins: ${days > 365 * q.years ? 'enough for all of it' : `${days} days of fees out of ${365 * q.years}, the rest must be earned`}`, 'money'], [`Chance to pass every year: ${pc(q.pass)} %`, 'school'], [`A first job pays about ${f1(q.pay1)} a day instead of ${f1(q.pay0)}`, 'work'], me ? ['No love and no children before you leave home', 'love'] : [`The gain is ${q.name}'s, not yours`, 'lip']]) { const li = el('li', '', t); li.style.setProperty('--c', `var(--${col})`); ul.append(li); }
    const foot = el('div', 'foot'), yes = el('button', 'pill on big', me ? 'I study' : 'We pay'), no = el('button', 'pill', me ? 'I start working' : 'No school');
    for (const [b, v] of [[yes, true], [no, false]]) b.addEventListener('click', () => { shut(); done({ answers: { [q.key]: v } }); });
    p.append(ul, add(foot, yes, no)); guess({ answers: { [q.key]: true } });
  }));
}

/* ---------------------------------------------------------------- why: the equations with your numbers */
const cell = (tr, text, cls) => tr.append(el('td', cls || '', text));
function table(head, rows) { const t = el('table', 'plain'), h = el('tr'); head.forEach(x => h.append(el('th', '', x))); t.append(h); for (const r of rows) { const tr = el('tr'); r.forEach((x, i) => cell(tr, x, i ? 'n' : '')); t.append(tr); } return t; }
async function why(finished) {
  const p = $('sheet'); p.textContent = ''; const x = el('button', 'mini x', 'Close'); x.addEventListener('click', () => p.classList.remove('open')); p.append(x);
  if (!finished && S.me && S.me.needs) {
    const n = S.me.needs; jars(n); add(p, el('h2', '', `Why ${pc(n.H)}?`), el('p', '', 'Happiness is a product, so one empty jar spoils the rest. Each jar counts as much as it matters to you.'),
      el('div', 'eqline', 'H = food^a × rest^b × comfort^c × savings^d × family^e × joy of work'),
      table(['', 'how full', 'power', 'factor'], [...NEEDS.map(([k, name]) => [name, n.s[k].toFixed(2), n.om[k].toFixed(2), '× ' + n.part[k].toFixed(3)]), ['Joy of work', '', '', '× ' + n.joy.toFixed(3)], ['Happiness', '', '', n.H.toFixed(3)]]),
      el('p', 'note', 'The powers are your character (they add up to 1). To the engine a jar is never quite empty: it adds 0.01 before taking the power.'));
  }
  add(p, el('h2', '', 'You and the mathematics'), el('p', '', 'What your twin\'s rules would have done, in your place, on the same day.'));
  p.classList.add('open'); const { journal } = await engine('journal', { game: S.game, tick: S.tick });
  if (!journal.length) p.append(el('p', '', 'No choice made yet.'));
  for (const j of [...journal].reverse()) p.append(entry(j));
}
function entry(j) {
  const d = el('details', 'entry'), s = el('summary'); let head = `At ${Math.floor(j.age)}: `, sub = '';
  if (j.kind === 'path') { head += [j.you != null && `you work ${j.you}`, j.child != null && (j.child ? 'you try for a child' : 'no child for now'), { save: 'you save', enjoy: 'you enjoy', model: j.you == null ? 'a bit of both' : null }[j.purse]].filter(Boolean).join(', ');
    sub = [j.model != null && (j.model === j.you ? 'The mathematics: the same effort' : `The mathematics: work ${j.model}`), j.why && `a child: ${pc(j.why.p)} % willing`].filter(Boolean).join(' · ') || 'The mathematics: a bit of both'; }
  else if (j.kind === 'love' || j.kind === 'asked') { head += j.you === 'nobody' ? 'you go home alone' : `you choose ${j.you}`; sub = j.model === j.you ? 'The mathematics: the same' : `The mathematics: ${j.model}`; }
  else { head += j.kind === 'study' ? (j.you === 'yes' ? 'you study' : 'you start working') : `${j.name}, ${j.level === 1 ? 'school' : 'university'}: ${j.you}`; sub = `The mathematics: ${j.model}, ${pc(j.model === 'yes' ? j.why.p : 1 - j.why.p)} % sure`; }
  add(s, document.createTextNode(head), el('small', '', sub)); d.append(s);
  const sg = v => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(3);
  if (j.kind === 'path') {
    if (j.U) { const y = Math.min(j.you ?? j.model, j.top), cv = el('canvas', 'ucurve'); add(d, el('p', '', `U(effort) = money + joy + rest. One more coin is worth λ = ${j.lam.toPrecision(2)} to your home: the poorer, the higher.`), cv, table(['', `you: ${y}`, `mathematics: ${j.model}`], [['money, now and later', sg(j.money[y]), sg(j.money[j.model])], ['joy of work', sg(j.joy[y]), sg(j.joy[j.model])], ['rest', sg(j.rest[y]), sg(j.rest[j.model])], ['total U', sg(j.U[y]), sg(j.U[j.model])]])); d.addEventListener('toggle', () => ucurve(cv, j, y)); }
    if (j.why) add(d, el('p', '', 'One more child, counted over the years to come:'), table(['', ''], [['joy of a bigger family', sg(j.why.joy)], ['food for 18 years', sg(-j.why.food)], ['care for 13 years', sg(j.why.care)], ['total ΔU', sg(j.why.dU)]]), el('p', '', `Odds = 1 / (1 + e^(−ΔU)) = ${pc(j.why.p)} %`));
  } else if (j.cands) add(d, el('p', '', `How much each one attracts you, by the taste you were born with. Yes when it is above ${j.theta.toFixed(2)}, if they agree.`), table(['', ...j.cands.map(c => c.name)], [...[['age', 'age'], ['gap', 'age gap'], ['wealth', 'wealth'], ['wage', 'wage'], ['happy', 'happiness'], ['similar', 'likeness'], ['spark', 'the spark (luck)']].map(([k, n]) => [n, ...j.cands.map(c => sg(c.terms[k]).slice(0, -1))]), ['attraction', ...j.cands.map(c => sg(c.a).slice(0, -1))], ['and them?', ...j.cands.map(c => c.yes ? 'yes' : 'no')]]));
  else d.append(el('p', '', `Extra pay for ${j.kind === 'study' ? 'you' : 'the child'}, minus the fees and the pay lost while studying: ΔU = ${sg(j.why.dU)}. Odds = 1 / (1 + e^(−ΔU / 0.5)) = ${pc(j.why.p)} %.`));
  return d;
}
function ucurve(cv, j, you) {
  const w = cv.clientWidth, h = cv.clientHeight, d = devicePixelRatio || 1; if (!w) return; cv.width = w * d; cv.height = h * d; const c = cv.getContext('2d'); c.scale(d, d);
  const v = j.U.filter(x => x != null), lo = Math.min(...v), hi = Math.max(...v), bw = w / 11; c.font = `12px ${T.font}`; c.textAlign = 'center';
  j.U.forEach((u, i) => { const x = i * bw + 3; c.fillStyle = T.inkMuted; c.fillText(i, x + bw / 2 - 3, h - 2); if (u == null) return; const y = 8 + (1 - (u - lo) / (hi - lo || 1)) * (h - 40); c.fillStyle = i === you ? T.coral : i === j.model ? T.inkSoft : T.lip; c.beginPath(); c.roundRect(x, y, bw - 6, h - 16 - y, 4); c.fill(); });
}

/* ---------------------------------------------------------------- the end */
async function ending(run) {
  $('dock').classList.add('hide'); $('race').classList.add('hide'); island.bury(); $('status').textContent = 'You are remembered.'; S.over = true;
  let E = await engine('end', { game: S.game }); if (S.run !== run) return; await wait(island.reduced ? 0 : 1800); if (S.run !== run) return;
  app.classList.add('at-end'); room(); $('me').classList.add('hide');
  const box = $('ending'), p = el('div', 'paper'), head = el('h1'), sub = el('p'), vs = el('div', 'versus'), cv = el('canvas', 'curve'), line = el('div'), cards = {}; box.textContent = ''; box.classList.remove('hide'); box.scrollTop = 0; line.id = 'line';
  for (const [k, name] of [['you', `You, ${S.first}`], ['twin', 'Your twin']]) { const b = el('div', 'life ' + k), c = cards[k] = { happy: el('strong'), years: el('p'), what: el('p') }; vs.append(add(b, el('span', '', name), c.happy, c.years, c.what)); }
  const plot = () => curve(cv, E.you.years, E.twin.years, { axis: true, min: 30 }), dies = L => `${Math.floor(L.age)}${/hunger/.test(L.cause) ? ' of hunger' : ''}`;
  const verdict = () => {                                             // the twin's happy years only grow: once it leads, it has won
    const won = E.over && E.edge > 0.5, lost = E.edge < -0.5; head.textContent = won ? 'You beat the mathematics' : lost ? 'Your twin was happier' : E.over ? 'As happy as the mathematics' : 'Your twin lives on';
    sub.textContent = E.over ? `${f1(E.you.happy)} happy years against ${f1(E.twin.happy)}. ${Math.abs(E.you.age - E.twin.age) < 0.1 ? `The same body and the same luck: you both died at ${Math.floor(E.you.age)}.` : `You died at ${dies(E.you)}, your twin at ${dies(E.twin)}.`}` : `You died at ${dies(E.you)}. Your twin, with the same body and the same luck, is ${Math.floor(E.twin.age)}.`;
    for (const k of ['you', 'twin']) { const L = E[k], c = cards[k]; c.happy.textContent = f1(L.happy); c.years.textContent = `happy years in ${f1(Math.max(0, L.age - 18))} adult years`;
      c.what.textContent = `${L.mates.length ? 'Loved ' + L.mates.join(', then ') + '. ' : 'Never shared a home. '}${L.kids.length ? `${L.kids.length} ${L.kids.length > 1 ? 'children' : 'child'}: ${L.kids.join(', ')}. ` : 'No children. '}${L.work == null ? '' : `Worked ${f1(L.work)} out of 10 on average. `}${['', 'Finished school.', 'Finished university.'][L.edu]}`; }
    plot(); return won;
  };
  const story = (name, rows, open) => { const st = el('details', 'story'); st.open = open; st.append(el('summary', 'section-title', name)); for (const e of tale(rows)) { const q = el('p'); add(q, el('span', '', e[0] + ' '), document.createTextNode(e[1])); st.append(q); } return st; };
  const mine = story('The story of your life', E.you.story, true), foot = el('div', 'foot'), again = el('button', 'pill on', 'Same dice, other choices'), other = el('button', 'pill', 'Another life'), w = el('button', 'pill', 'Why?');
  again.addEventListener('click', () => { closeSheet(); begin(S.card).catch(fail); }); other.addEventListener('click', () => { closeSheet(); S.run++; dealt++; cover().catch(fail); }); w.addEventListener('click', () => why(true).catch(fail));
  line.textContent = 'The island goes on…'; add(p, head, sub, vs, cv, el('p', 'hint', 'Happiness at every age, 0 to 100. Coral: you. Dashed: your twin.'), line, mine, add(foot, again, other, w)); box.append(p); verdict(); addEventListener('resize', plot);
  if (!E.over) {                                                      // the rest of the twin's life, as short headlines, while you read
    const said_ = []; S.beat = r => { for (const [a, t] of r.news) said_.push(`At ${Math.floor(a)}: ${ofTwin(t).replace(/^(Your|Its|An?) /, m => m.toLowerCase())}`);
      line.textContent = said_.slice(-2).join('. ') || `Your twin is ${Math.floor(r.age)}.`; engine('end', { game: S.game }, 1).then(e => { if (S.run === run) { E = e; verdict(); } }).catch(() => {}); };
    pump(200); while (S.run === run && !S.twinDead) { await pump(200); await wait(30); } S.beat = null; if (S.run !== run) return removeEventListener('resize', plot); E = await engine('end', { game: S.game });
  }
  chord(verdict() ? [5, 7, 9, 10, 12] : [7, 5, 4]); mine.after(story('The story of your twin', E.twin.story.map(e => ({ ...e, text: ofTwin(e.text) })), false)); const same = Math.abs(E.you.age - E.twin.age) < 0.1;
  for (let i = 0; i < 25 && S.run === run; i++) {
    const a = await engine('after', { game: S.game }, 2); if (S.run !== run) break; learn(a.scene); island.set(a.scene); island.pass(a.scene.day, 900); island.bloom(a.you.alive ? Math.min(1, (i + 1) / 6) : 0);
    const n = a.you.alive, names = a.you.names.slice(0, 6).join(', ');
    line.textContent = `${a.since} year${a.since > 1 ? 's' : ''} after you: ${n ? `${n} of your line ${n > 1 ? 'are' : 'is'} alive (${names}${n > 6 ? '…' : ''}), so your grave has flowers.` : 'nobody of your line is left. The island remembers you.'} ${same ? 'Your' : 'As long after its own death, your'} twin's line: ${a.twin.alive}.`;
    if (!document.hidden) await wait(island.reduced ? 50 : 500);
  }
  removeEventListener('resize', plot);
}
/* your twin's news, told of your twin: 'You and Ada say yes' -> 'Your twin and Ada say yes' */
const DOES = { die: 'dies', stop: 'stops', inherit: 'inherits', leave: 'leaves', start: 'starts', finish: 'finishes', fail: 'fails', are: 'is' };
const ofTwin = t => { const s = t.replace(/^you /i, 'your twin ').replace(/^your twin (\w+)/, (_, v) => `your twin ${DOES[v] || v}`).replace(/\band (live|leave)\b/, 'and $1s').replace(/\btakes you in\b/, 'takes your twin in').replace(/\b(to|with|give) you\b/, '$1 your twin').replace(/\byour (?!twin)/gi, 'its '); return s[0].toUpperCase() + s.slice(1); };
/* the story: your own events, one line an age */
function tale(story) {
  const by = new Map(); for (const e of story) { if (e.kind !== 'death' && (e.age < 17.9 || (e.kind === 'retire' && e.rel !== 'you'))) continue; const k = Math.floor(e.age); by.set(k, [...(by.get(k) || []), e.text]); }
  return [...by].map(([a, t]) => [a, t.join('. ') + '.']);
}

/* ---------------------------------------------------------------- how to read, and the game's own rules */
const HOW = [['You are the peg with the coral flag.', 'A peg\'s colour is its happiness, from blue (sad) to coral (happy). A bubble with bread: hungry. Your home has a pale ring around it; a better or poorer house is a richer or poorer home.'],
  ['The five jars', 'Width: how much a need matters to you. Level: how well it is met. The one that moves costs you the most.'],
  ['Your twin', 'The same island, the same luck, the same rules, and nobody\'s hand on it. You are apart from your 18th birthday on.'],
  ['The score', 'Happy years: your happiness of every adult day, added up. One year at 100 counts for one.'],
  ['Rules this game adds to the model', 'Close kin (parent, child, brother, sister, half ones too) never meet at the dance: for everyone, on your island and on your twin\'s. You may send coins to a hungry relative; your twin cannot. A no holds: somebody who asked you stays away for 5 years, those you left at a dance for 3, unless you have shared a home with somebody since.'],
  ['Only for the picture', 'Names, places of the homes, walks, seasons and the dance itself. Everything else is the simulation.']];
function how() { const p = $('sheet'); p.textContent = ''; const x = el('button', 'mini x', 'Close'); x.addEventListener('click', closeSheet); add(p, x, el('h2', '', 'How to read')); for (const [t, d] of HOW) add(p, el('h3', '', t), el('p', '', d)); p.scrollTop = 0; p.classList.add('open'); }
for (const id of ['how', 'how2']) $(id).addEventListener('click', how);

/* ---------------------------------------------------------------- buttons */
const closeSheet = () => $('sheet').classList.remove('open');
$('pause').addEventListener('click', () => { S.paused = !S.paused; $('pause').textContent = S.paused ? 'Go on' : 'Pause'; $('pause').classList.toggle('on', S.paused); });
$('speed').addEventListener('click', () => { S.fast = !S.fast; $('speed').classList.toggle('on', S.fast); $('speed').setAttribute('aria-pressed', S.fast); });
$('change').addEventListener('click', () => { S.want = !S.want; $('change').textContent = S.want ? 'On your next birthday' : 'Change how I live'; });
$('why').addEventListener('click', () => $('sheet').classList.contains('open') ? closeSheet() : why(false).catch(fail));
$('sound').addEventListener('click', () => { loud = !loud; if (loud) { ac = ac || new AudioContext(); ac.resume(); chord([5, 7]); } $('sound').textContent = 'Sound: ' + (loud ? 'on' : 'off'); $('sound').setAttribute('aria-pressed', loud); });
addEventListener('keydown', e => { if (e.key === 'Escape') closeSheet(); if (e.key === ' ' && e.target === document.body) { e.preventDefault(); $('pause').click(); } });

try { raw = await connect('life', note => { $('wait').textContent = note; $('wait').classList.remove('hide'); }); $('wait').classList.add('hide');
  const q = new URLSearchParams(location.search); if (q.has('seed') && q.has('me')) await begin({ seed: +q.get('seed'), me: +q.get('me'), sex: 0 }); else await cover(); } catch (e) { fail(e); }
