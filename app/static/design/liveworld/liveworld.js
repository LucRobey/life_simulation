/* The "live world" mockup: a playable proposal for the app's layout and motion.
 * Homes, people, births, deaths, moves, curves, rules and findings come from one real run (data.json,
 * written by analysis/export_liveworld_mockup.py). Exploration code: look at it, never import it. */
import * as toy from '../../lib/toy.js';

const D = self.LIVEWORLD || await (await fetch('data.json')).json();
const SHOTS = self.LIVEWORLD_SHOTS || {};
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const T = toy.tokens(), css = n => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim();
const NIGHT = css('sky-night'), AUTUMN = css('leaf-autumn');
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const TAU = Math.PI * 2, { sin, cos, min, max, abs, hypot, sqrt, floor, round, PI } = Math;
const clamp = (v, a = 0, b = 1) => max(a, min(b, v)), lerp = toy.lerp;
const rnd = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; };
const back = f => { f = clamp(f); const c = 1.5; return 1 + (c + 1) * (f - 1) ** 3 + c * (f - 1) ** 2; };
const smooth = f => { f = clamp(f); return f * f * (3 - 2 * f); };
const hex = h => { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
const mix = (a, b, f) => { const A = hex(a), B = hex(b); return '#' + A.map((v, i) => round(lerp(v, B[i], clamp(f))).toString(16).padStart(2, '0')).join(''); };
/* the same five happiness colours, spread over the range people really have (0.4 to 0.95) instead of 0 to 1 */
const HLO = 0.4, HHI = 0.95;
const happy = h => T.happy[min(4, floor(clamp((h - HLO) / (HHI - HLO)) * 5))];

/* ================= the map: a square, three streets around it, homes along the streets ================= */
const RX = 150, RY = 82, STREETS = [[36, 19], [66, 35.5], [96, 52], [121, 65.5]], RADIALS = [0.45, 1.57, 2.55, 3.6, 4.71, 5.75];
const at = (a, s) => [cos(a) * s[0], sin(a) * s[1]];
const PLACES = {
  square: { a: 0, x: 0, y: 1 }, board: { x: -15, y: 6 }, bakery: { x: -31, y: -9 }, manor: { x: 0, y: -21 }, school: { x: 32, y: -9 },
  market: { x: -27, y: 17 }, nursery: { x: 27, y: 17 }, graveyard: { x: 109, y: 14 },
};
const FIELD = { x: -110, y: 10 }, PIER = { x: 6, y: 76 };
const TOPIC = { bakery: 'body', school: 'learning', market: 'money', nursery: 'family', manor: 'money' };
const angd = (a, b) => abs(((a - b) % TAU + TAU * 1.5) % TAU - PI);
const SPOTS = [];
STREETS.slice(1).forEach((s, i) => {
  const n = [20, 29, 37][i];
  for (let j = 0; j < n; j++) {
    const a = (j + 0.5 * i) / n * TAU - 1.2, [x, y] = at(a, s);
    const gap = 6.4 / hypot(s[0] * sin(a), s[1] * cos(a));
    if (RADIALS.some(r => angd(a, r) < gap)) continue;
    if (hypot((x - 109) / 25, (y - 12) / 16) < 1 || hypot((x - FIELD.x) / 25, (y - FIELD.y) / 19) < 1) continue;
    SPOTS.push({ x: x + (rnd('x' + i + j) - 0.5) * 2, y: y - 2 + (rnd('y' + i + j) - 0.5) * 1.6, a, ring: i + 1 });
  }
});
const spot = i => SPOTS[i % SPOTS.length];
const TREES = []; for (let i = 0; TREES.length < 24 && i < 300; i++) {
  const a = i * 2.39996, [x, y] = at(a, [134 - (i % 3) * 3, 72.5 - (i % 3) * 1.8]);
  if (abs(x - PIER.x) > 12 && !TREES.some(t => hypot(t.x - x, (t.y - y) * 1.5) < 13)) TREES.push({ x, y, ph: rnd('t' + i) * 6, k: 1.25 + rnd('k' + i) * 0.5, g: 0, shake: 0 });
}
/* a walk along the streets: out of the door, round the ring, down a radial, round again */
function route(x0, y0, x1, y1) {
  const ring = (x, y) => { const r = hypot(x / RX, y / RY); let b = 0; STREETS.forEach((s, i) => { if (abs(s[0] / RX - r) < abs(STREETS[b][0] / RX - r)) b = i; }); return b; };
  const lane = i => [STREETS[i][0] + 1, STREETS[i][1] + 4.5];
  const pol = (x, y, s) => Math.atan2(y / s[1], x / s[0]), out = [];
  const r0 = ring(x0, y0), r1 = ring(x1, y1), a0 = pol(x0, y0, lane(r0)), a1 = pol(x1, y1, lane(r1));
  const arc = (a, b, s) => { let d = ((b - a) % TAU + TAU * 1.5) % TAU - PI; const n = max(1, Math.ceil(abs(d) / 0.16)); for (let i = 1; i <= n; i++) out.push(at(a + d * i / n, s)); };
  if (r0 === r1) arc(a0, a1, lane(r0));
  else { const m = RADIALS.reduce((b, r) => angd(r, a0) + angd(r, a1) < angd(b, a0) + angd(b, a1) ? r : b);
    arc(a0, m, lane(r0)); out.push(at(m, lane(r1))); arc(m, a1, lane(r1)); }
  out.push([x1, y1]); return out;
}

/* ================= chapters ================= */
const CH = [
  { id: 'cover', sign: 'Cover', title: 'The story so far', q: 'Tonight in the village', next: 'Start with the rules', why: [['Evening on the island.', 'Windows are lit where the household ate this year. It is the only page with night.'], ['The nine subjects have a home.', 'They stand at the foot of the cover. The subjects thread fills them.'], ['Nothing below the world.', 'Today the page is a picture with paragraphs and a bar under it.']] },
  { id: 'rules', sign: 'Chapter 1', title: 'The rules', q: 'What does each rule do alone?', next: 'Put people under these rules', why: [['Every hut says its name.', 'Today you must point at 17 identical huts to know what they are.'], ['Paths appear when you point.', 'Today 82 lines are always drawn. Now you see only what feeds this rule, and what it feeds.'], ['The village folds into the ground', 'and the huts rise in its place, so it stays the same island.']] },
  { id: 'worlds', sign: 'Chapter 2', title: 'A new world', q: 'Which world do you put under these rules?', next: 'Let the years pass', why: [['You step back instead of changing page.', 'The camera rises until your island is one among the others, with its village still alive on it.']] },
  { id: 'years', sign: 'Chapter 3', title: 'The years', q: 'What did the whole society do?', next: 'Who lived through it?', why: [['The peg hikes the curve.', 'The year slider carries the curve itself. Click a number to change the hill it walks on.'], ['"Live it" plays one year in four seconds.', 'Seasons turn, a baby hops out with a heart, someone who dies rises and leaves a grave, movers walk to their new home. All of it is this run.'], ['A village with streets.', 'Homes line three streets around a square, so they no longer overlap and people have somewhere to walk.'], ['Happiness you can see.', 'The five colours are spread over the range people really have. Today almost everyone is the same orange.'], ['Try Money.', 'The island pulls apart into three and each home goes to its class.']] },
  { id: 'people', sign: 'Chapter 4', title: 'The people', q: 'What happened to this family, this life?', next: 'One life is a story. Is it a pattern?', why: [['The camera goes to them.', 'Click someone: the view flies in, follows them as they walk, and a thread ties them to their paper.'], ['Their whole life as one curve', 'with the shared year marked on it.']] },
  { id: 'findings', sign: 'Chapter 5', title: 'The findings', q: 'What emerged, and is it real?', next: 'Bet on a different rule', why: [['Flags come first.', 'The village pales, so the flags read at a glance. They are planted one after the other around the square, topic by topic, and no longer hide each other.']] },
  { id: 'bets', sign: 'Chapter 6', title: 'The next bet', q: 'Guess first, then change a rule', next: 'Back to the rules', why: [['The empty island has a purpose.', 'Easels stand in a half circle around the square, instead of an empty lawn. The three questions here are placeholders.']] },
];
const MODE = { cover: { vill: 1, night: 1 }, rules: { huts: 1 }, worlds: { vill: 1, far: 1 }, years: { vill: 1 }, people: { vill: 1 }, findings: { vill: 1, flags: 1 }, bets: { easels: 1 } };
const SUBJECTS = [['Food', 'loaf'], ['Money', 'coin'], ['Work', 'tool'], ['School', 'book'], ['Love', 'heart'], ['Children', 'child'], ['Happiness', 'sun'], ['Ageing and death', 'grave'], ['Genes', 'gene']];
let ch = CH[3], lens = 'village', sel = null, hot = null, mode = {}, amt = { vill: 0, huts: 0, flags: 0, easels: 0, night: 0, far: 0, split: 0 };

/* ================= the years: who is where, and what happened ================= */
const N = D.years.length;
let yi = N - 1, playing = false, speed = 'slow', phase = 0.35, acc = 0, time = 0, hillKey = 'pop';
const homes = new Map(), folk = new Map(), puffs = [];
const HK = 1.42;
const door = (h, i) => [h.hx - 4 + i * 3.3 - (i > 3 ? 13 : 0), h.hy + 3.4 + (i > 3 ? 3 : 0)];
const say = (x, y, text, kind) => { if (puffs.length < 14) puffs.push({ x, y, text, kind, t: 0 }); };
function setYear(i, live = false) {
  i = clamp(round(i), 0, N - 1); const fwd = i === yi + 1 && live; yi = i;
  const here = new Set(), seen = new Set(), ev = { born: 0, died: 0, moved: 0 };
  for (const [id, cond, ate, slot, cls, ms] of D.homes[i]) {
    here.add(id); let h = homes.get(id);
    if (!h) { const s = spot(slot); h = { id, x: s.x, y: s.y, hx: s.x, hy: s.y, g: fwd ? 0 : 1, cond, sq: 0, lift: 0 }; homes.set(id, h); if (fwd) say(s.x, s.y - 10, 'a new home', 'dust'); }
    if (fwd && h.cond !== cond) { h.sq = 1; if (cond > h.cond) say(h.hx, h.hy - 11, '', 'coin'); }
    Object.assign(h, { cond, ate, slot, cls, ms, gone: false });
    ms.forEach(([pid, H, slump, need], k) => {
      seen.add(pid); let p = folk.get(pid); const P = D.people[pid];
      if (!p) {
        const [dx, dy] = door(h, k); p = { id: pid, x: dx, y: dy, g: 1, H, hh: id, path: [], wait: 2 + rnd(pid) * 16, ph: rnd('p' + pid) * TAU, lift: 0, out: false };
        if (fwd && P[1] >= D.years[i].year - 1) { p.g = 0; ev.born++; p.joy = 2.2; say(dx, dy - 9, 'born', 'heart'); }
        else if (fwd) { p.x = PIER.x; p.y = PIER.y; p.path = route(PIER.x, PIER.y, dx, dy); }
        folk.set(pid, p);
      } else if (p.hh !== id) { p.hh = id; if (fwd) { ev.moved++; p.path = route(p.x, p.y, ...door(h, k)); p.out = false; say(p.x, p.y - 9, 'moves house', 'dust'); } }
      Object.assign(p, { H, slump, need, k, age: D.years[i].year - P[1], sex: P[0] });
    });
  }
  for (const h of homes.values()) if (!here.has(h.id)) { if (fwd) h.gone = true; else homes.delete(h.id); }
  for (const [pid, p] of folk) if (!seen.has(pid) && !p.leaving) {
    if (!fwd) { folk.delete(pid); continue; }
    const P = D.people[pid], dead = P[2] >= 0 && P[2] <= D.years[i].year + 1;
    p.leaving = dead ? 'soul' : 'walk'; p.t = 0;
    if (dead) { ev.died++; say(p.x, p.y - 9, `${P[3].split(' ')[0]} dies at ${P[2] - P[1]}`, 'soul'); } else p.path = route(p.x, p.y, PIER.x, PIER.y);
  }
  if (!fwd) for (const p of folk.values()) if (!p.path.length && !p.out) { const h = homes.get(p.hh); if (h) [p.x, p.y] = door(h, p.k); }
  const w = [ev.born && `${ev.born} born`, ev.died && `${ev.died} died`, ev.moved && `${ev.moved} moved house`].filter(Boolean);
  $('news').textContent = fwd && w.length ? w.join(' · ') : `1 home in ${D.every} is shown`;
  showYear(); if (sel && sel.redraw) sel.redraw();
}

/* ================= the camera ================= */
const cv = $('world'), cx = cv.getContext('2d'), cam = { x: 0, y: 0, z: 3 }, want = { x: 0, y: 0, z: 3 };
let W = 0, H = 0, dpr = 1, user = null, mouse = null;
function resize() { dpr = min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; if (!cam.set) { aim(); Object.assign(cam, want, { set: 1 }); } }
function free() { const narrow = W <= 900, sh = $('sheet').classList.contains('open');
  return narrow ? { l: 4, r: W - 4, t: 150, b: sh ? H * 0.46 : H - 230 } : { l: 200, r: W - (sh ? 392 : 14), t: ch.id === 'years' ? 128 : 92, b: H - (mode.night ? 136 : mode.huts || mode.easels || mode.far ? 24 : 200) }; }
function aim() {
  const f = free(), mx = (f.l + f.r) / 2, my = (f.t + f.b) / 2, fit = max(min((f.r - f.l) / 316, (f.b - f.t) / 184), W <= 900 ? 1.15 : 2.1);
  let z = fit, x = 0, y = 2;
  if (mode.far) z = fit * 0.34;
  if (sel && sel.at && !mode.far) { const p = sel.at(); z = max(fit * (sel.zoom || 1.7), fit); if (!sel.still) { x = p[0]; y = p[1] - 5; } }
  if (user) { z = fit * user.z; x = user.x; y = user.y; }
  want.z = z; want.x = x - (mx - W / 2) / z; want.y = y - (my - H / 2) / z;
}
const toWorld = (px, py) => [(px - W / 2) / cam.z + cam.x, (py - H / 2) / cam.z + cam.y];
const toScreen = (x, y) => [(x - cam.x) * cam.z + W / 2, (y - cam.y) * cam.z + H / 2];

/* ================= drawing the ground ================= */
const wob = (a, s = 0) => 1 + 0.02 * sin(3 * a + 1 + s) + 0.015 * sin(5 * a + 2.2 - s) + 0.009 * sin(8 * a + s * 2);
function blob(x, y, rx, ry, fill, s = 0, stroke) {
  cx.beginPath(); for (let i = 0; i <= 72; i++) { const a = i / 72 * TAU, k = wob(a, s); cx.lineTo(x + cos(a) * rx * k, y + sin(a) * ry * k); } cx.closePath();
  if (fill) { cx.fillStyle = fill; cx.fill(); } if (stroke) { cx.strokeStyle = stroke; cx.stroke(); }
}
function season() {                                   // four colours of the same grass, only while a year is lived
  if (!(playing && speed === 'slow')) return { grass: T.grass, deep: T.grass2, leaf: null, snow: 0, bloom: 0 };
  const p = phase, fall = clamp(1 - abs(p - 0.68) / 0.16), snow = clamp(1 - abs(p - 0.93) / 0.12) + (p < 0.06 ? 1 - p / 0.06 : 0);
  return { grass: mix(T.grass, T.sand, fall * 0.45), deep: mix(T.grass2, AUTUMN, fall * 0.35), leaf: fall, snow: clamp(snow), bloom: clamp(1 - abs(p - 0.2) / 0.14) };
}
function land(x, y, k, S, seed = 0, main = true) {
  const rx = RX * k, ry = RY * k; if (k < 0.03) return;
  blob(x + 3, y + 13 * k, rx * 1.03, ry * 1.05, toy.alpha(T.seaShadowRgb, 0.16), seed);
  const f = (time * 0.12) % 1; cx.lineWidth = 0.7;
  for (const o of [0, 0.5]) { const g = (f + o) % 1; blob(x, y + 6 * k, rx * (1.03 + g * 0.09), ry * (1.05 + g * 0.12), null, seed, toy.alpha(T.highlightRgb, 0.55 * sin(g * PI))); }
  blob(x, y + 6 * k, rx * 1.035, ry * 1.06, toy.alpha(T.highlightRgb, 0.28), seed);
  blob(x, y + 9 * k, rx, ry, T.earthDark, seed); blob(x, y + 6.5 * k, rx, ry, T.earth, seed); blob(x, y + 2 * k, rx, ry, mix(T.sand, T.earth, 0.35), seed);
  blob(x, y, rx, ry, T.sand, seed);
  blob(x, y + 0.9 * k, rx * 0.93, ry * 0.915, S.deep, seed); blob(x, y, rx * 0.925, ry * 0.905, S.grass, seed);
  if (!main) return;
  cx.globalAlpha = 0.4; for (const [a, r, b, c] of [[-84, -40, 30, 12], [70, -46, 26, 9], [84, 44, 24, 9], [-62, 50, 26, 8]]) toy.ellipse(cx, x + a * k, y + r * k, b * k, c * k, S.deep); cx.globalAlpha = 1;
}
function streets(k) {
  if (k < 0.02) return;
  cx.save(); cx.globalAlpha = k; cx.lineCap = 'round'; cx.lineJoin = 'round';
  const nets = () => { for (const s of STREETS.slice(0, 3)) { cx.beginPath(); cx.ellipse(1, 5, s[0] + 1, s[1] + 1, 0, 0, TAU); cx.stroke(); }
    for (const a of RADIALS) { cx.beginPath(); cx.moveTo(...at(a, [14, 8])); cx.lineTo(...at(a, [118, 64])); cx.stroke(); }
    cx.beginPath(); cx.moveTo(1, 60); cx.lineTo(PIER.x, PIER.y - 2); cx.stroke(); };
  cx.strokeStyle = mix(T.grass2, T.sand, 0.45); cx.lineWidth = 5.6; nets(); cx.strokeStyle = T.sand; cx.lineWidth = 4.2; nets();
  toy.ellipse(cx, 0, 2.6, 21, 11, mix(T.sand, T.earth, 0.25)); toy.ellipse(cx, 0, 2, 20.6, 10.6, T.sand);
  cx.restore();
}
function pier(k) {
  if (k < 0.05) return; const y0 = PIER.y - 1, n = floor(11 * k), b = toy.bob(time, 1, 0.7, 4);
  for (let i = 0; i < n; i++) { cx.fillStyle = i % 2 ? T.wood : T.woodLight; cx.fillRect(PIER.x - 4, y0 + i * 2.1, 8, 2.1); }
  cx.fillStyle = T.woodDark; for (const i of [3, 10]) if (i < n) { cx.fillRect(PIER.x - 4.6, y0 + i * 2.1 - 2, 1.1, 5); cx.fillRect(PIER.x + 3.5, y0 + i * 2.1 - 2, 1.1, 5); }
  if (k > 0.9) { const x = PIER.x + 15, y = y0 + 19 + b; toy.ellipse(cx, x + 1, y + 2.4, 9, 2.6, toy.alpha(T.seaShadowRgb, 0.25));
    cx.fillStyle = T.wood; cx.beginPath(); cx.moveTo(x - 8, y - 2); cx.quadraticCurveTo(x, y + 6, x + 8, y - 2); cx.fill(); toy.ellipse(cx, x, y - 2, 8, 1.9, T.woodDark);
    cx.fillStyle = T.woodDark; cx.fillRect(x - 0.4, y - 16, 0.8, 14); cx.fillStyle = T.card; cx.beginPath(); cx.moveTo(x + 1, y - 15.5); cx.quadraticCurveTo(x + 9, y - 9, x + 1, y - 4.5); cx.fill(); }
}
function field(k, S) {
  if (k < 0.05) return; const p = playing && speed === 'slow' ? phase : 0.55, grow = clamp(p / 0.6) * (p > 0.72 ? 0.15 : 1), col = mix(T.leafLight, T.money, clamp((p - 0.3) / 0.3));
  cx.save(); cx.translate(FIELD.x, FIELD.y); toy.ellipse(cx, 0, 0, 19 * k, 14 * k, mix(T.earth, T.sand, 0.35));
  for (let r = -3; r <= 3; r++) { const w = sqrt(1 - (r / 3.9) ** 2) * 17 * k; for (let x = -w; x <= w; x += 2.4) { const s = sin(time * 1.4 + x * 0.3 + r) * 0.4, h = (0.8 + 2.4 * grow) * k; cx.strokeStyle = col; cx.lineWidth = 0.8; cx.beginPath(); cx.moveTo(x, r * 3.4 * k); cx.lineTo(x + s, r * 3.4 * k - h); cx.stroke(); if (p > 0.3 && p < 0.72) toy.ellipse(cx, x + s, r * 3.4 * k - h, 0.6, 0.9, T.money); } }
  cx.restore();
}
/* draw something standing at (x, y) that grows out of the ground: g 0..1, sq = a squash after a change */
function stand(x, y, g, fn, sq = 0, k = 1) { if (g < 0.02) return; cx.save(); cx.translate(x, y); const q = sin(sq * PI * 3) * 0.16 * sq; cx.scale(k * (1 + q) * (0.6 + 0.4 * g), k * (1 - q) * g); fn(); cx.restore(); }
const rise = (a, x, y) => { const d = hypot(x / RX, y / RY); return a >= 0.999 ? 1 : a <= 0.001 ? 0 : back(a * 1.7 - d * 0.7); };   // a wave from the square outwards

/* ================= the three islets of the money lens ================= */
const ISL = [0, 1, 2].map(() => ({ x: 0, r: 40 }));
function islets() {
  const Y = D.money.years[yi], r = Y.share.map(s => 18 + 47 * sqrt(s / 100)), gap = 20; let x = -(r[0] + r[1] + r[2] + gap);
  r.forEach((v, i) => { ISL[i].tx = x + v; ISL[i].tr = v; x += 2 * v + gap; });
  for (const I of ISL) { I.x = lerp(I.x || I.tx, I.tx, 0.12); I.r = lerp(I.r, I.tr, 0.12); }
}
function islSpot(cls, slot) { const I = ISL[cls], n = max(4, D.money.used[yi][cls]), a = slot * 2.39996, d = sqrt((slot + 0.5) / n); return [I.x + cos(a) * d * I.r * 0.76, sin(a) * d * I.r * 0.4 + 1]; }

/* ================= huts, flags, easels ================= */
const GROUPS = { money: [-72, -36], body: [66, -36], mind: [100, 14], family: [44, 44], learning: [-48, 44], genes: [-108, 6] };
const HUTS = []; for (const [t, [gx, gy]] of Object.entries(GROUPS)) { const rs = D.rules.filter(r => r.topic === t);
  rs.forEach((r, i) => { const o = rs.length === 1 ? [0, 0] : rs.length === 2 ? [[0, -13], [2, 15]][i] : rs.length === 3 ? [[-30, -8], [10, -8], [-10, 13]][i] : [[-22, -13], [22, -13], [-22, 11], [22, 11]][i];
    HUTS.push({ ...r, x: gx + o[0], y: gy + o[1], lift: 0 }); }); }
const SHORT = { spending: 'Spending', wage: 'Wage', security: 'Security', mobility: 'Mobility', hunger: 'Hunger', fatigue: 'Fatigue', mortality: 'Mortality', food_price: 'Food price', happiness: 'Happiness', comfort: 'Comfort', love: 'Love market', children: 'Children', gifts: 'Gifts', effort: 'Work effort', skill: 'Skill', school: 'School', genes: 'Genome' };
const FLAGS = [...D.flags].sort((a, b) => a.topic < b.topic ? -1 : a.topic > b.topic ? 1 : 0).map((f, i) => { const a = i / D.flags.length * TAU - 1.9, r = i % 2 ? [80, 43] : [50, 26], [x, y] = at(a, r); return { ...f, x, y: y + 6, i, lift: 0 }; });
const EASELS = [['What if food were free?', -58, 4], ['What if nobody inherited?', 0, -18], ['What if school cost nothing?', 58, 4]].map(([q, x, y], i) => ({ q, x, y, i, lift: 0 }));

/* ================= one frame ================= */
function label(text, x, y, o = {}) {                 // text the same size on screen at any zoom, on a paper tag
  const s = (o.size || 13) / cam.z; cx.font = `${o.weight || 600} ${s}px ${T.font}`; const w = cx.measureText(text).width;
  if (o.tag !== false) toy.card(cx, x - w / 2 - s * 0.55, y - s * 1.05, w + s * 1.1, s * 1.5, { r: s * 0.5, lipH: s * 0.14, fill: o.fill });
  cx.fillStyle = o.color || T.ink; cx.textAlign = 'center'; cx.fillText(text, x, y); cx.textAlign = 'left';
}
function people(items, hits, dt, split) {
  const v = amt.vill, wander = v > 0.95 && !reduced && split < 0.02;
  for (const p of folk.values()) {
    const h = homes.get(p.hh), picked = sel && sel.pid === p.id;
    p.joy = max(0, (p.joy || 0) - dt); p.g = min(1, p.g + dt * 2.2);
    if (p.leaving) { p.t += dt; if (p.leaving === 'soul' ? p.t > 2.6 : !p.path.length || p.t > 14) { folk.delete(p.id); continue; } }
    else if (h && !p.path.length) {
      const [dx, dy] = door(h, p.k);
      if (split > 0.02 || !p.out) { const f = min(1, dt * 7); p.x += (dx - p.x) * f; p.y += (dy - p.y) * f; if (split > 0.02) p.out = false; }
      if (wander) { p.wait -= dt; if (p.wait < 0) {
        if (p.out) { p.path = route(p.x, p.y, dx, dy); p.out = false; p.wait = 8 + rnd(p.id + time) * 26; }
        else { const a = p.age, to = a < 6 ? null : a < 16 ? PLACES.school : a > 60 ? PLACES.square : [FIELD, PLACES.market, PLACES.bakery, FIELD][floor(rnd(p.id + 'd' + floor(time)) * 4)];
          if (to) { p.path = route(p.x, p.y, to.x + (rnd(p.id) - 0.5) * 20, to.y + 7 + rnd(p.id + 'y') * 4); p.out = true; p.wait = 3 + rnd(p.id + 'w') * 5; } else p.wait = 9; } } }
    }
    let walk = false;
    if (p.path.length && split < 0.02) { const [tx, ty] = p.path[0], d = hypot(tx - p.x, ty - p.y), st = dt * (playing ? 26 : 13); walk = true;
      if (d <= st) { [p.x, p.y] = p.path.shift(); } else { p.x += (tx - p.x) / d * st; p.y += (ty - p.y) / d * st; } }
    else if (split >= 0.02) p.path = [];
    const hov = hot && hot.pid === p.id, near = mouse && h && hot && hot.hh === p.hh && !p.out;     // point at a home: whoever is in waves
    p.lift = lerp(p.lift, picked ? 2.2 : hov ? 1.6 : 0, 0.18);
    const hop = reduced ? 0 : walk ? toy.hop(time * 0.9, p.ph, 0.9) : near || p.joy ? toy.hop(time * 0.8, p.ph, 1.6) : 0;
    const g = rise(v, p.x, p.y) * back(p.g), soul = p.leaving === 'soul' ? p.t / 2.6 : 0; if (g < 0.03) continue;
    if (!p.leaving) hits.push({ pid: p.id, x: p.x, y: p.y - 3, r: 3.2, pri: 2 });
    items.push({ y: p.y, d() {
      cx.save(); if (soul) cx.globalAlpha = 1 - soul; else if (mode.flags) cx.globalAlpha = 0.45;
      if (picked) toy.ring(cx, p.x, p.y, 3.4, { selected: true });
      toy.peg(cx, p.x + (soul ? sin(p.t * 3) * 1.4 : 0), p.y, { color: soul ? T.card : happy(p.H / 100), sex: p.sex === 0 ? 1 : 0, child: p.age < 16, old: p.age >= 60, k: 1.12 * g, slump: (p.slump || 0) / 100, need: p.need, t: time + p.ph, lift: p.lift + hop + soul * 26 });
      cx.restore(); } });
  }
}
function frame(dt) {
  time += reduced ? 0 : dt;
  if (playing) { acc += dt * (speed === 'slow' ? 1 / 4 : 9); phase = acc % 1; if (acc >= 1) { const n = floor(acc); acc -= n; if (yi + n >= N - 1) { setYear(N - 1, speed === 'slow'); stop(); } else setYear(yi + n, speed === 'slow'); } }
  /* chapters blend: every amount eases to its goal, what leaves goes down first */
  for (const k of Object.keys(amt)) { const goal = k === 'split' ? +(ch.id === 'years' && lens === 'money') : mode[k] || 0, leaving = goal === 0;
    const busy = goal && ['vill', 'huts', 'easels'].includes(k) && ['vill', 'huts', 'easels'].some(o => o !== k && amt[o] > 0.35);
    if (!busy) amt[k] = reduced ? goal : clamp(amt[k] + dt * (leaving ? -2.2 : k === 'night' ? 0.9 : 1.15), 0, 1) * (goal || leaving ? 1 : 0); }
  aim(); const e = reduced ? 1 : 1 - Math.exp(-dt * (user && user.drag ? 30 : 4.2)); for (const k of ['x', 'y', 'z']) cam[k] += (want[k] - cam[k]) * e;

  const S = season(), split = smooth(amt.split), base = 1 - smooth((amt.split - 0.35) / 0.65), items = [], hits = [], v = amt.vill;
  cx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const g = cx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, T.seaTop); g.addColorStop(1, T.seaBottom); cx.fillStyle = g; cx.fillRect(0, 0, W, H);
  cx.setTransform(dpr * cam.z, 0, 0, dpr * cam.z, dpr * (W / 2 - cam.x * cam.z), dpr * (H / 2 - cam.y * cam.z));
  const [x0, y0] = toWorld(0, 0), [x1, y1] = toWorld(W, H), st = 15 / min(1, cam.z / 3);
  cx.strokeStyle = toy.alpha(T.highlightRgb, 0.5); cx.lineWidth = 0.55; cx.lineCap = 'round';
  for (let j = floor(y0 / st); j < y1 / st; j++) for (let i = floor(x0 / (st * 2.6)) - 1; i < x1 / (st * 2.6) + 1; i++) { const r = rnd(i + ':' + j), x = i * st * 2.6 + r * 22 + sin(time * 0.25 + r * 9) * 5, y = j * st + r * 9; cx.beginPath(); cx.arc(x, y, 2.4 + r * 1.6, PI * 1.18, PI * 1.82); cx.stroke(); }

  if (amt.far > 0.01) others(amt.far, S, hits);
  land(0, 0, base, S);
  streets(smooth(v) * base ** 3); field(smooth(v) * base ** 2, S); pier(smooth(max(v, 0.6)) * base);
  if (split > 0.01) {
    islets(); const Y = D.money.years[yi];
    ISL.forEach((I, i) => land(I.x * lerp(0.55, 1, split), 0, I.r / RX * smooth(amt.split / 0.6), { ...S, grass: i === 0 ? mix(T.grass, T.sand, 0.55) : i === 2 ? T.grass2 : S.grass, deep: i === 0 ? mix(T.grass2, T.sand, 0.5) : i === 2 ? T.grass3 : S.deep }, i + 1, false));
    if (split > 0.9) for (let j = 0; j < 2; j++) { const a = ISL[j].x + ISL[j].r * 0.94, b = ISL[j + 1].x - ISL[j + 1].r * 0.94; toy.bridge(cx, a, b, 0); }
  }
  /* places */
  const place = (id, r, draw) => { const p = PLACES[id], gr = rise(v, p.x, p.y) * base; if (gr < 0.03) return; hits.push({ id, x: p.x, y: p.y - 6, r, pri: 1 });
    p.lift = lerp(p.lift || 0, hot && hot.id === id ? 1.6 : 0, 0.2);
    items.push({ y: p.y, d() { if (hot && hot.id === id || sel && sel.id === id) toy.ring(cx, p.x, p.y, r, { selected: !!(sel && sel.id === id) }); stand(p.x, p.y - p.lift, gr, draw); } }); };
  if (v > 0.01) {
    place('square', 7, () => toy.well(cx, 0, 0, 1.15)); place('board', 7, () => toy.noticeBoard(cx, 0, 0, 0.95, 5));
    for (const id of ['bakery', 'school', 'market', 'nursery', 'manor']) place(id, 9, () => building(id));
    const G = PLACES.graveyard, gr = rise(v, G.x, G.y) * base; if (gr > 0.05) { hits.push({ id: 'graveyard', x: G.x, y: G.y - 2, r: 15, pri: 0 }); toy.ellipse(cx, G.x, G.y, 19 * gr, 11 * gr, mix(T.grass3, T.sand, 0.35));
      if (hot && hot.id === 'graveyard') toy.ring(cx, G.x, G.y, 20); const n = D.years[yi].graves; for (let i = 0; i < min(n, 28); i++) { const x = G.x - 12 + (i % 6) * 4.8 + (floor(i / 6) % 2) * 2, y = G.y - 5 + floor(i / 6) * 4; if (hypot((x - G.x) / 19, (y - G.y) / 11) < 1) items.push({ y, d: () => stand(x, y, gr, () => toy.grave(cx, 0, 0, 0.95)) }); } }
  }
  /* homes */
  for (const h of homes.values()) {
    const s = spot(h.slot), [ix, iy] = split > 0.01 ? islSpot(h.cls[0], h.cls[1]) : [s.x, s.y], tx = lerp(s.x, ix, split), ty = lerp(s.y, iy, split), f = reduced ? 1 : min(1, dt * 6);
    h.hx += (tx - h.hx) * f; h.hy += (ty - h.hy) * f; h.g = clamp(h.g + dt * (h.gone ? -1.4 : 1.6)); h.sq = max(0, h.sq - dt * 1.3);
    if (h.gone && h.g <= 0) { homes.delete(h.id); continue; }
    const hov = hot && hot.hh === h.id || sel && sel.hh === h.id; h.lift = lerp(h.lift, hov ? 1.6 : 0, 0.2);
    const gr = rise(v, h.hx, h.hy) * back(h.g), arch = sin(split * PI) * 14; if (gr < 0.03) continue;
    hits.push({ hh: h.id, x: h.hx, y: h.hy - 5, r: 6.2, pri: 1 });
    items.push({ y: h.hy, d() { cx.save(); if (mode.flags) cx.globalAlpha = 0.45; if (hov) toy.ring(cx, h.hx, h.hy, 7.5, { selected: !!(sel && sel.hh === h.id) });
      stand(h.hx, h.hy - h.lift - (reduced ? 0 : arch), gr, () => toy.home(cx, 0, 0, h.cond, { smoke: h.ate && !mode.flags && cam.z > 1.6, t: time + rnd(h.id) * 9 }), h.sq, HK); cx.restore(); } });
  }
  if (v > 0.01 || folk.size) people(items, hits, dt, split);
  /* trees: as many as the village is happy */
  TREES.forEach((t, i) => { t.g = lerp(t.g, i < D.years[yi].trees ? 1 : 0, 0.05); const near = mouse && !reduced && hypot(mouse[0] - t.x, mouse[1] - t.y + 8) < 7; t.shake = lerp(t.shake, near ? 1 : 0, 0.1); const k = base * t.g; if (k < 0.03) return;
    hits.push({ id: 'trees', x: t.x, y: t.y - 7, r: 5, pri: 0 }); items.push({ y: t.y, d: () => stand(t.x, t.y, k, () => leafy(t.k, toy.bob(time, t.ph, 0.35, 5) + t.shake * sin(time * 22) * 0.7, S)) }); });
  if (amt.huts > 0.01) rulesWorld(items, hits);
  if (amt.easels > 0.01) for (const E of EASELS) { const gr = rise(amt.easels, E.x, E.y); E.lift = lerp(E.lift, hot && hot.easel === E ? 2 : 0, 0.2); hits.push({ easel: E, x: E.x, y: E.y - 14, r: 14, pri: 1 });
    items.push({ y: E.y, d() { stand(E.x, E.y - E.lift, gr, () => toy.easel(cx, 0, 0, { k: 1.7, t: time })); stand(E.x - 13, E.y + 3, gr, () => toy.peg(cx, 0, 0, { fam: E.i * 3, k: 2, sex: E.i % 2 })); if (gr > 0.9) label(E.q, E.x, E.y + 11, { size: 14 }); } }); }
  items.sort((a, b) => a.y - b.y); for (const it of items) it.d();
  if (amt.flags > 0.01) for (const F of [...FLAGS].sort((a, b) => a.y - b.y)) { const gr = back(amt.flags * 2.6 - F.i * 0.11), no = F.verdict === 'refuted'; if (gr < 0.03 || amt.flags * 2.6 - F.i * 0.11 <= 0) continue;
    F.lift = lerp(F.lift, hot && hot.flag === F || sel && sel.flag === F ? 1 : 0, 0.2); hits.push({ flag: F, x: F.x + 6, y: F.y - 15, r: 9, pri: 3 });
    stand(F.x, F.y, gr, () => toy.flag(cx, 0, 0, no ? T.roofShade : T.leaf, { k: 2 + F.lift * 0.3, t: time, phase: F.i, mark: no ? 'no' : 'ok' })); }
  if (split > 0.9) { const Y = D.money.years[yi]; ISL.forEach((I, i) => label(`${D.money.names[i]} · ${Y.share[i]} %`, I.x, -I.r * 0.55 - 12, { size: 14 }));
    for (let j = 0; j < 2; j++) label(`→ ${Y.bridges[j][0]}  ← ${Y.bridges[j][1]}`, (ISL[j].x + ISL[j].r + ISL[j + 1].x - ISL[j + 1].r) / 2, 14, { size: 12 }); }
  if (S.snow > 0.01 && base > 0.5) { cx.save(); cx.globalAlpha = S.snow * 0.3; blob(0, 0, RX * 0.95, RY * 0.93, T.card); cx.globalAlpha = S.snow; for (let i = 0; i < 90; i++) toy.ellipse(cx, (rnd('sx' + i) - 0.5) * 300 + sin(time + i) * 3, ((rnd('sy' + i) * 190 + time * 26) % 190) - 105, 0.8, 0.8, T.card); cx.restore(); }
  /* little words that rise and fade: what just happened, to whom */
  for (let i = puffs.length; i--;) { const p = puffs[i]; p.t += dt; const f = p.t / 2.4; if (f > 1 || v < 0.5 || split > 0.1) { puffs.splice(i, 1); continue; }
    cx.save(); cx.globalAlpha = min(1, (1 - f) * 2.5, f * 9); const y = p.y - 2 - smooth(f) * 10;
    if (p.kind === 'heart') toy.heart(cx, p.x, y - 5.5, 1.5); if (p.kind === 'coin') { toy.ellipse(cx, p.x, y - 5, 1.6, 1.6, T.woodDark); toy.ellipse(cx, p.x, y - 5.3, 1.6, 1.6, T.money); }
    if (p.text) label(p.text, p.x, y, { size: 12 }); cx.restore(); }
  if (amt.night > 0.01) night(smooth(amt.night), v);
  thread(); view.hits = hits;
}
const view = { hits: [] };
function building(id) {
  const c = toy.topicColor(TOPIC[id]), big = id === 'manor' ? 2 : 1; cx.save(); cx.scale(1.75, 1.75); toy.house(cx, 0, 0, big); cx.restore();
  const w = [0, 5.25, 6.65][big];                    // an awning in the topic's colour and a hanging sign with its picture
  if (id === 'bakery' || id === 'market') { cx.beginPath(); cx.moveTo(-w, -w / 2 - 2.6); cx.lineTo(0, -2.6); cx.lineTo(-1, 0); cx.lineTo(-w - 1, -w / 2); cx.closePath(); cx.fillStyle = c; cx.fill(); }
  cx.fillStyle = T.woodDark; cx.fillRect(w + 1.6, -11, 0.7, 11); toy.card(cx, w - 0.8, -13.6, 7, 6.4, { r: 1.4, lipH: 0.7, fill: T.card });
  cx.save(); cx.translate(w + 2.7, -10.2); cx.scale(0.26, 0.26); icon({ bakery: 'loaf', school: 'book', market: 'coin', nursery: 'child', manor: 'crown' }[id]); cx.restore();
}
function leafy(k, sway, S) {
  toy.shadow(cx, 1, 0, 3.2 * k, 1.3 * k, 0.16); cx.fillStyle = T.trunk; cx.fillRect(-0.55 * k, -3.4 * k, 1.1 * k, 3.4 * k);
  const a = S.leaf ? mix(T.leaf, AUTUMN, S.leaf) : T.leaf, b = S.leaf ? mix(T.leafLight, T.sun, S.leaf * 0.7) : T.leafLight;
  toy.ellipse(cx, sway * 0.6 - 1.5 * k, -4.4 * k, 1.9 * k, 1.7 * k, toy.shade(a, 0.9)); toy.ellipse(cx, sway * 0.6 + 1.5 * k, -4.5 * k, 1.9 * k, 1.7 * k, toy.shade(a, 0.84)); toy.ellipse(cx, sway, -6 * k, 2.4 * k, 2.3 * k, a); toy.ellipse(cx, sway - 0.7 * k, -6.7 * k, 1.3 * k, 1.1 * k, b);
  if (S.bloom) for (let i = 0; i < 7; i++) toy.ellipse(cx, sway + cos(i * 2.4) * 1.9 * k, (-5.7 + sin(i * 2.4) * 1.7) * k, 0.5 * k * S.bloom, 0.5 * k * S.bloom, T.fam[5]);
}
function rulesWorld(items, hits) {
  const a = amt.huts, H0 = hot && hot.rule || sel && sel.rule, near = new Set(H0 ? [H0.id] : []);
  if (H0 && a > 0.9) for (const [f, t] of D.edges) if (f === H0.id || t === H0.id) { const A = HUTS.find(h => h.id === f), B = HUTS.find(h => h.id === t), out = f === H0.id; near.add(f); near.add(t);
    const mx = (A.x + B.x) / 2 * 0.7, my = (A.y + B.y) / 2 * 0.7 + 3, q = u => [(1 - u) ** 2 * A.x + 2 * u * (1 - u) * mx + u * u * B.x, (1 - u) ** 2 * A.y + 2 * u * (1 - u) * my + u * u * B.y];
    cx.save(); cx.lineCap = 'round'; cx.strokeStyle = out ? toy.topicColor(H0.topic) : T.card; cx.globalAlpha = 0.9; cx.lineWidth = 1.5; cx.beginPath(); cx.moveTo(A.x, A.y); cx.quadraticCurveTo(mx, my, B.x, B.y); cx.stroke();
    for (let i = 0; i < 3; i++) { const [x, y] = q((time * 0.35 + i / 3) % 1); toy.ellipse(cx, x, y, 1.5, 1.2, T.woodDark); toy.ellipse(cx, x, y - 0.4, 1.3, 1.1, T.woodLight); } cx.restore(); }   // beads run from cause to effect
  for (const h of HUTS) { const gr = rise(a, h.x, h.y); if (gr < 0.03) continue; h.lift = lerp(h.lift, h === H0 ? 2 : 0, 0.2); hits.push({ rule: h, x: h.x, y: h.y - 3, r: 11, pri: 1 });
    items.push({ y: h.y, d() { const c = toy.topicColor(h.topic); cx.save(); if (H0 && !near.has(h.id)) cx.globalAlpha = 0.35; if (h === H0) toy.ring(cx, h.x, h.y, 10, { selected: true });
      stand(h.x, h.y - h.lift, gr, () => { toy.house(cx, 0, 0, 1); cx.fillStyle = c; cx.beginPath(); cx.moveTo(-3, -4.5); cx.lineTo(0, -3); cx.lineTo(0, -7.2); cx.fill(); cx.fillStyle = toy.shade(c, 0.82); cx.beginPath(); cx.moveTo(3, -4.5); cx.lineTo(0, -3); cx.lineTo(0, -7.2); cx.fill(); }, 0, 2);   // the roof has the topic's colour
      if (gr > 0.85) label(SHORT[h.id], h.x, h.y + 6, { size: 13 }); cx.restore(); } }); }
}
function others(f, S, hits) {                         // chapter 2: the neighbours, seen from high up (placeholders)
  for (const [x, y, r, text] of [[-300, -90, 70, 'Same rules, seed 7'], [320, -60, 52, 'An empty plot'], [255, 190, 40, 'The shore']]) { const k = back(f) * r / RX; if (k < 0.03) continue; land(x, y, k, S, r, false);
    if (r === 70) for (let i = 0; i < 14; i++) { const a = i * 2.4, d = sqrt(i / 14); cx.save(); cx.translate(x + cos(a) * d * 48, y + sin(a) * d * 24); cx.scale(1.5, 1.5); toy.house(cx, 0, 0, i % 5 ? 1 : 2); cx.restore(); }
    if (r === 52) toy.emptyPlot(cx, x, y + 4, 3, { t: time }); if (r === 40) toy.fisher(cx, x, y, time, { k: 3 });
    if (f > 0.8) label(text, x, y + r * 0.62 + 24, { size: 14 }); }
  if (f > 0.8) label('Your world', 0, 118, { size: 14, fill: T.sun });
}
function night(f, v) {
  cx.save(); cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.globalCompositeOperation = 'multiply'; cx.globalAlpha = 0.74 * f; cx.fillStyle = mix(NIGHT, T.seaDeep, 0.22); cx.fillRect(0, 0, W, H); cx.restore();
  cx.save(); const lit = hex(T.windowLit).join(','), glow = (x, y, r, a) => { const g = cx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, toy.alpha(lit, a)); g.addColorStop(1, toy.alpha(lit, 0)); cx.fillStyle = g; cx.fillRect(x - r, y - r, 2 * r, 2 * r); };
  cx.globalAlpha = f * v;
  for (const h of homes.values()) if (h.ate) { const x = h.hx + 2.1, y = h.hy - 3.4; glow(x + 1, y + 2, 10, 0.4 + 0.04 * sin(time * 2 + h.id)); cx.fillStyle = T.windowLit; cx.fillRect(x - 0.7, y - 0.8, 1.5, 1.6); }
  for (const a of RADIALS) for (const s of [STREETS[0], STREETS[2]]) { const [x, y] = at(a + 0.07, s); cx.fillStyle = T.woodDark; cx.fillRect(x - 0.3, y - 8, 0.6, 9); toy.ellipse(cx, x, y - 8.4, 1.1, 1.3, T.fireflyC || T.windowLit); glow(x, y - 4, 17, 0.42); }
  for (let i = 0; i < 26; i++) { const x = (rnd('f' + i) - 0.5) * 250 + sin(time * 0.4 + i) * 7, y = (rnd('g' + i) - 0.5) * 120 + cos(time * 0.5 + i * 2) * 4; cx.globalAlpha = f * clamp(sin(time * 1.3 + i * 1.7)); toy.ellipse(cx, x, y, 0.55, 0.55, T.windowLit); }
  cx.restore();
}
function thread() {                                   // a dotted thread ties the object to its sheet
  if (!sel || !sel.at || W <= 900 || !$('sheet').classList.contains('open')) return; const [px, py] = toScreen(...sel.at()), ex = W - 382, ey = 116; cx.save(); cx.setTransform(dpr, 0, 0, dpr, 0, 0);
  cx.strokeStyle = T.coral; cx.lineWidth = 2.5; cx.lineCap = 'round'; cx.setLineDash([1, 8]); cx.lineDashOffset = -time * 14; cx.beginPath(); cx.moveTo(px, py - 30); cx.bezierCurveTo(px, py - 110, ex - 90, ey, ex, ey); cx.stroke(); cx.restore();
}

/* ================= little pictures (subjects, building signs) in a 24 x 20 box around 0,0 ================= */
function icon(k, c = cx) {
  const e = (x, y, a, b, f) => toy.ellipse(c, x, y, a, b, f);
  if (k === 'loaf') { e(0, 2, 9, 6, T.woodDark); e(0, 0.6, 9, 5.6, T.food); c.strokeStyle = T.woodLight; c.lineWidth = 1.5; for (const x of [-4, 0, 4]) { c.beginPath(); c.moveTo(x - 1, -2.6); c.lineTo(x + 1, 2); c.stroke(); } }
  if (k === 'coin') { e(0, 1.6, 7.5, 7.5, T.woodDark); e(0, 0, 7.5, 7.5, T.money); e(0, 0, 5, 5, T.sun); }
  if (k === 'crown') { c.fillStyle = T.money; c.beginPath(); c.moveTo(-8, 6); c.lineTo(-9, -5); c.lineTo(-4, 0); c.lineTo(0, -8); c.lineTo(4, 0); c.lineTo(9, -5); c.lineTo(8, 6); c.fill(); }
  if (k === 'tool') { c.save(); c.rotate(0.7); c.fillStyle = T.wood; c.fillRect(-1.2, -5, 2.4, 14); c.fillStyle = T.stoneShade; c.fillRect(-6, -8.5, 12, 5); c.restore(); }
  if (k === 'book') { c.fillStyle = T.school; c.fillRect(-9, -5, 18, 12); c.fillStyle = T.card; c.fillRect(-8, -6.5, 7.4, 11.5); c.fillRect(0.6, -6.5, 7.4, 11.5); }
  if (k === 'heart') toy.heart(c, 0, -1, 4.6);
  if (k === 'child') toy.peg(c, 0, 8, { fam: 1, k: 3.6, child: true, sex: 1 });
  if (k === 'sun') { c.strokeStyle = T.happy[3]; c.lineWidth = 1.8; c.lineCap = 'round'; for (let i = 0; i < 8; i++) { const a = i * PI / 4; c.beginPath(); c.moveTo(cos(a) * 7.4, sin(a) * 7.4); c.lineTo(cos(a) * 9.6, sin(a) * 9.6); c.stroke(); } e(0, 0, 5.4, 5.4, T.happy[3]); }
  if (k === 'grave') toy.grave(c, 0, 7.5, 3.4);
  if (k === 'gene') for (let i = -8; i <= 8; i += 2) { const s = sin(i * 0.42) * 5; c.strokeStyle = T.lip; c.lineWidth = 0.9; c.beginPath(); c.moveTo(i, s); c.lineTo(i, -s); c.stroke(); e(i, s, 1.5, 1.5, T.gene); e(i, -s, 1.5, 1.5, T.love); }
}
function mini(w, h, draw) { const c = el('canvas'), d = 3; c.width = w * d; c.height = h * d; const g = c.getContext('2d'); g.scale(d, d); g.translate(w / 2, h / 2); draw(g); return c; }

/* ================= the time bar: the peg hikes the curve ================= */
const BAR = { pop: { t: 'People alive', y: D.years.map(r => r.pop), f: v => round(v).toLocaleString('en').replace(',', ' ') },
  happy: { t: 'Happiness', y: D.bar.happy.y, f: v => v.toFixed(2) }, gini: { t: 'Wealth gap (Gini)', y: D.bar.gini.y, f: v => v.toFixed(2) }, food: { t: 'Food, coins a day', y: D.bar.food.y, f: v => v.toFixed(2) } };
const COL = { pop: 'leafLight', happy: null, gini: 'money', food: 'food' };
let hill = null, hillY = yi, hopT = 0;
function curve(c, w, h, ys, f, col, pad = 12) {       // ys as a hill; returns the height at any index
  const v = ys.filter(x => x != null), lo = min(...v), hi = max(...v), n = ys.length - 1, X = i => pad + i / n * (w - 2 * pad), Y = i => { const a = floor(i), b = min(n, a + 1), p = lerp(ys[a] ?? lo, ys[b] ?? lo, i - a); return h - 5 - (p - lo) / (hi - lo || 1) * (h - 30); };
  c.fillStyle = col; const area = to => { c.beginPath(); c.moveTo(X(0), h); for (let i = 0; i <= floor(to); i++) c.lineTo(X(i), Y(i)); c.lineTo(X(to), Y(to)); c.lineTo(X(to), h); c.fill(); };
  c.globalAlpha = 0.3; area(n); c.globalAlpha = 1; area(f); return [X, Y];
}
function hills(dt) {
  const c = $('hills'), w = c.clientWidth, h = c.clientHeight; if (!w) return; if (c.width !== round(w * dpr)) { c.width = w * dpr; c.height = h * dpr; }
  const g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
  const goal = yi + (playing && speed === 'slow' ? phase : 0), was = hillY; hillY = reduced ? goal : lerp(hillY, min(N - 1, goal), min(1, dt * 12)); hopT = abs(hillY - was) > 0.02 ? 1 : max(0, hopT - dt * 3);
  const goalYs = BAR[hillKey].y; if (!hill) hill = goalYs.slice();
  const nz = y => { const v = y.filter(a => a != null), lo = min(...v), hi = max(...v); return y.map(a => ((a ?? lo) - lo) / (hi - lo)); }, G = nz(goalYs); hill = hill.map((v, i) => reduced ? G[i] : lerp(v > 1 ? G[i] : v, G[i], min(1, dt * 7)));
  const [X, Y] = curve(g, w, h, hill, hillY, hillKey === 'happy' ? T.happy[3] : T[COL[hillKey]]);
  g.save(); g.translate(X(hillY), Y(hillY) + 1); g.scale(3.4, 3.4); toy.peg(g, 0, 0, { fam: 2, k: 1, lift: hopT && !reduced ? toy.hop(time, 0, 1) * hopT : 0 }); g.restore();
}
function showYear() {
  $('year').textContent = `Year ${D.years[yi].year}`; $('range').value = yi;
  for (const [k, b] of Object.entries(BAR)) { const n = $('n-' + k); if (n) n.textContent = b.y[yi] == null ? '–' : b.f(b.y[yi]); }
  $('where').textContent = `${D.ctx.world.split(' · ')[0]} world · seed ${D.ctx.seed} · year ${D.years[yi].year}`;
}
function stop() { playing = false; $('play').textContent = '▶ Play'; }
$('play').onclick = () => { if (playing) return stop(); if (yi >= N - 1) setYear(0); playing = true; acc = 0; phase = 0; $('play').textContent = '❚❚ Pause'; };
$('speed').onclick = e => { const v = e.target.dataset.v; if (!v) return; speed = v; acc = 0; for (const b of $('speed').children) b.classList.toggle('on', b === e.target); };
$('range').min = 0; $('range').max = N - 1; $('range').oninput = e => { stop(); setYear(+e.target.value); };
for (const [k, b] of Object.entries(BAR)) { const x = el('button', k === hillKey ? 'on' : null); x.append(el('small', null, b.t)); const n = el('b'); n.id = 'n-' + k; x.append(n); x.setAttribute('aria-pressed', k === hillKey);
  x.onclick = () => { hillKey = k; for (const o of $('nums').children) { o.classList.toggle('on', o === x); o.setAttribute('aria-pressed', o === x); } }; $('nums').append(x); }

/* ================= sheets ================= */
const COND = ['A ruin', 'A shack', 'A house', 'A nice house', 'A manor'];
const ageOf = pid => D.years[yi].year - D.people[pid][1];
const kind = pid => { const a = ageOf(pid), s = D.people[pid][0]; return `${a < 16 ? s ? 'boy' : 'girl' : s ? 'man' : 'woman'}, ${a}`; };
function sheet(s, title, small, topic) {
  sel = s; user = null; const b = $('sheet'); b.className = 'sheetbox open' + (topic ? ' topic-' + topic : ''); b.replaceChildren(); document.body.classList.add('sheet'); shut();
  const x = el('button', 'mini x', 'Close'); x.onclick = close; const h = el('div', 'title', title); h.id = 'sheettitle'; b.append(x, h); if (small) b.append(el('p', null, small)); return b;
}
function close() { sel = null; $('sheet').classList.remove('open'); document.body.classList.remove('sheet'); }
function board(box, ys, x0, col, fmt, cap) {
  const c = el('canvas', 'board'), p = el('p'); box.append(c, p);
  const draw = () => { const w = c.clientWidth || 330, h = w * 0.55; c.style.aspectRatio = '100/55'; c.width = w * dpr; c.height = h * dpr; const g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); toy.card(g, 0, 0, w, h - 5, { r: 14, lipH: 5, fill: T.card2 });
    const i = clamp(yi - x0, 0, ys.length - 1); g.save(); g.beginPath(); g.roundRect(0, 0, w, h - 5, 14); g.clip(); g.translate(0, 14); const [X, Y] = curve(g, w, h - 33, ys, i, col, 20);
    g.save(); g.translate(X(i), Y(i)); g.scale(4, 4); toy.peg(g, 0, 0, { fam: 2 }); g.restore(); g.restore();
    toy.label(g, `year ${D.years[x0].year}`, 14, h - 10, { size: 12, color: T.inkSoft }); toy.label(g, `year ${D.years[x0 + ys.length - 1].year}`, w - 14, h - 10, { size: 12, align: 'right', color: T.inkSoft });
    const v = ys[i]; p.textContent = `${cap}: ${v == null ? 'not known' : fmt(v)} in year ${D.years[x0 + i].year}.`; };
  draw(); return draw;
}
function openPerson(pid) {
  const P = D.people[pid], find = i => { for (const h of D.homes[i]) for (const m of h[5]) if (m[0] === +pid) return [h, m]; }, idx = []; for (let i = 0; i < N; i++) if (find(i)) idx.push(i);
  if (!idx.length) return; const a = idx[0], b = idx[idx.length - 1], ys = [], cs = []; for (let i = a; i <= b; i++) { const f = find(i); ys.push(f ? f[1][1] / 100 : null); cs.push(f ? f[0][1] : null); }
  const s = { pid: +pid, zoom: 2.3, at: () => { const p = folk.get(+pid); if (p) s.last = [p.x, p.y]; return s.last || [0, 0]; } }, box = sheet(s, P[3], `A ${kind(pid)}, born in year ${P[1]}${P[2] >= 0 && P[2] <= D.years[yi].year ? `, died in year ${P[2]}` : ''}.`);
  box.append(el('div', 'section-title', 'Happiness, in the years we followed them')); const d1 = board(box, ys, a, T.happy[3], v => v.toFixed(2), 'Happiness');
  box.append(el('div', 'section-title', 'The home they lived in')); const st = el('canvas', 'stripes'), say = el('p'); box.append(st, say);
  const d2 = () => { const w = st.clientWidth, h = 64; st.width = w * dpr; st.height = h * dpr; const g = st.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); let from = 0;
    for (let i = 1; i <= cs.length; i++) if (i === cs.length || cs[i] !== cs[from]) { const x0 = from / cs.length * w, x1 = i / cs.length * w; if (cs[from] != null) { g.fillStyle = toy.rampColor('money', cs[from] + 1, 5); g.beginPath(); g.roundRect(x0 + 1, 44, max(2, x1 - x0 - 2), 14, 5); g.fill(); if (x1 - x0 > 26) { g.save(); g.translate((x0 + x1) / 2, 40); g.scale(3.1, 3.1); toy.home(g, 0, 0, cs[from]); g.restore(); } } from = i; }
    const i = clamp(yi - a, 0, cs.length - 1); g.fillStyle = T.coral; g.fillRect((i + 0.5) / cs.length * w - 1, 42, 2, 18); say.textContent = cs[i] == null ? '' : `${COND[cs[i]]} in year ${D.years[a + i].year}, against that year's median wealth.`; };
  d2(); s.redraw = () => { d1(); d2(); };
}
function openHome(id) {
  const h = homes.get(id); if (!h) return; const at0 = [h.hx, h.hy], s = { hh: id, zoom: 1.9, at: () => { const q = homes.get(id); return q ? [q.hx, q.hy] : at0; } };
  const box = sheet(s, COND[h.cond], h.ate ? 'Smoke from the chimney: everyone ate enough this year.' : 'No smoke: someone went short of food this year.', 'money');
  box.append(el('div', 'section-title', 'Who lives here')); for (const [pid, H] of h.ms) { const b = el('button', 'who'), t = el('span', null, D.people[pid][3]); t.append(el('small', null, `${kind(pid)} · happiness ${(H / 100).toFixed(2)}`));
    b.append(mini(26, 34, g => toy.peg(g, 0, 15, { color: happy(H / 100), k: 4.2, sex: D.people[pid][0] ? 0 : 1, child: ageOf(pid) < 16, old: ageOf(pid) >= 60 })), t); b.onclick = () => openPerson(pid); box.append(b); }
  box.append(el('p', 'note', 'In the app, "Walk in" opens the household\'s year from here, as today.'));
}
function openPlace(id) {
  if (id === 'board') return openList(); const P = D.places[id]; if (!P) return; const s = { id, zoom: 1.35, at: () => [PLACES[id].x, PLACES[id].y] }, box = sheet(s, P.title, P.claim, TOPIC[id] || (id === 'square' ? 'mind' : ''));
  const S = P.series, col = TOPIC[id] ? toy.topicColor(TOPIC[id]) : id === 'square' ? T.happy[3] : T.stoneShade; const y = D.years.map(r => { const i = S.x.indexOf(r.year); return i < 0 ? null : S.y[i]; });
  s.redraw = board(box, y, 0, col, v => (abs(v) >= 20 ? round(v) : v.toFixed(2)) + (S.unit ? ` ${S.unit}` : ''), S.title);
}
function openRule(r) {
  const s = { rule: r, zoom: 1, still: 1, at: () => [r.x, r.y] }, box = sheet(s, r.label, r.say, r.topic); for (const [t, a, b] of [['Fed by', 1, 0], ['Feeds', 0, 1]]) { const es = D.edges.filter(e => e[a] === r.id); if (!es.length) continue; box.append(el('div', 'section-title', t)); const c = el('div', 'chips');
    for (const e of es) { const o = HUTS.find(h => h.id === e[b]), x = el('button', 'chip topic-' + o.topic); x.append(el('i'), SHORT[o.id]); x.title = e[2]; x.onclick = () => openRule(o); c.append(x); } box.append(c); }
  box.append(el('p', 'note', 'In the app, "Walk in" opens the schoolroom from here, as today.'));
}
function openFlag(F) { const s = { flag: F, zoom: 1, still: 1, at: () => [F.x, F.y] }, box = sheet(s, F.claim, null, F.topic); box.children[1].style.fontSize = 'var(--fs-lg)'; box.append(el('span', 'verdict ' + (F.verdict === 'refuted' ? 'no' : 'ok'), F.word)); box.append(el('p', 'note', 'The evidence card opens here, as today.')); }

/* ================= popovers ================= */
let popOf = null;
function shut() { if (popOf) popOf.setAttribute('aria-expanded', 'false'); popOf = null; $('pop').className = 'pop hide'; }
function pop(btn, cls, fill) { const same = popOf === btn; shut(); if (same) return; popOf = btn; btn.setAttribute('aria-expanded', 'true'); const p = $('pop'); p.className = 'pop ' + cls; p.replaceChildren(); fill(p); }
$('readb').onclick = e => pop(e.currentTarget, '', p => {
  p.append(el('h2', null, 'How to read the island')); const k = el('div', 'key'); p.append(k); const row = (d, t) => k.append(mini(52, 44, d), el('span', null, t)), z = (g, s, f) => { g.scale(s, s); f(); };
  if (mode.huts) { row(g => z(g, 2.4, () => { toy.house(g, 0, 6, 1); }), 'A hut is a rule. Its roof has the colour of its topic.'); row(g => { g.strokeStyle = T.money; g.lineWidth = 4; g.beginPath(); g.moveTo(-20, 8); g.quadraticCurveTo(0, -14, 20, 8); g.stroke(); toy.ellipse(g, 4, -3, 4, 3.4, T.woodDark); }, 'A coloured path is what this rule feeds. A white path feeds it. Beads run from cause to effect.'); return; }
  row(g => z(g, 2.3, () => { toy.home(g, -4.5, 7, 0); toy.home(g, 5, 7, 4); }), 'A home is a real household. Its look is its wealth, from a ruin to a manor.');
  row(g => z(g, 3, () => toy.home(g, 0, 6, 2, { smoke: 1, t: 1.4 })), 'Smoke means everyone in it ate enough this year.');
  row(g => [0.45, 0.68, 0.92].forEach((h, i) => toy.peg(g, -15 + i * 15, 14, { color: happy(h), k: 3.6, sex: i % 2 })), 'Blue people are unhappy, red ones are happy. A leaning peg is very unhappy.');
  row(g => z(g, 3.2, () => { toy.peg(g, -4, 5, { fam: 1, child: 1 }); toy.peg(g, 3, 5, { fam: 1, old: 1 }); }), 'Small means under 16. White hair means over 60.');
  row(g => z(g, 3, () => toy.peg(g, -1, 6, { fam: 1, need: 1 })), 'A bread bubble: short of food.');
  row(g => z(g, 3, () => { toy.tree(g, -3, 6, 1.3); toy.grave(g, 5, 6, 1); }), 'More trees when people are happier. One grave for ten deaths in the last ten years.');
  p.append(el('p', 'note', 'Walks to school, the field and the square are only there to make the village alive.')); });
function openList() { close(); popOf = null; $('listb').click(); }
$('listb').onclick = e => pop(e.currentTarget, '', p => { p.append(el('h2', null, 'Everything here')); const add = (t, f) => { const b = el('button', 'row'); b.append(el('span', null, t)); b.onclick = f; p.append(b); };
  if (mode.huts) HUTS.forEach(h => add(h.label, () => openRule(h))); else if (mode.flags) FLAGS.forEach(F => add(`${F.word}: ${F.claim}`, () => openFlag(F))); else if (mode.easels) EASELS.forEach(E => add(E.q, () => {})); else Object.entries(D.places).forEach(([id, P]) => add(`${P.title}: ${P.series.title}`, () => openPlace(id))); });
$('why').onclick = e => pop(e.currentTarget, 'up', p => { p.append(el('h2', null, `What changed in ${ch.title}`)); const u = el('ul'); for (const [b, t] of ch.why) { const l = el('li'); l.append(el('b', null, b), ' ' + t); u.append(l); } p.append(u); });
const tok = ([name, ic]) => { const b = el('button', 'tok'); b.append(mini(40, 34, g => { g.scale(1.5, 1.5); icon(ic, g); }), name); b.onclick = () => { $('subject').textContent = `${name} ▾`; $('subject').title = 'The lesson itself is built in the subjects thread'; }; return b; };
$('subject').onclick = e => pop(e.currentTarget, 'subj', p => { p.append(el('h2', null, 'Choose a subject')); for (const n of ['All subjects', ...SUBJECTS.map(s => s[0])]) { const b = el('button', 'row'); b.append(el('span', null, n)); b.onclick = () => { $('subject').textContent = `${n} ▾`; shut(); }; p.append(b); } });

/* ================= moving between chapters ================= */
CH.forEach(c => { const b = el('button', 'sign'); b.dataset.id = c.id; b.append(el('small', null, c.sign), el('b', null, c.title)); b.onclick = () => { location.hash = c.id; }; $('signs').append(b); });
{ const b = el('button', 'sign bench'); b.append(el('small', null, 'Outside the story'), el('b', null, 'My workbench')); b.onclick = () => pop(b, 'bench', p => p.append(el('h2', null, 'My workbench'), el('p', null, 'Not in this mockup. It stays the plain grid of charts it is today.'))); $('signs').append(b); }
toy.branch($('branch')); toy.climber($('signs'));
for (const [n, id] of [['Village', 'village'], ['Money', 'money'], ['Happiness'], ['Hunger'], ['Genes'], ['Education'], ['Age'], ['Family'], ['Wage']]) { const b = el('button', id === lens ? 'on' : null, n); if (!id) { b.disabled = true; b.title = 'Not in this mockup: works like Money'; } else b.onclick = () => { lens = id; user = null; close(); for (const o of $('lens').children) o.classList.toggle('on', o === b); }; $('lens').append(b); }
{ const s = $('subjects'), t = el('div', 'toks'); s.append(el('h2', null, 'Choose a subject'), t); SUBJECTS.forEach(x => t.append(tok(x))); }
function go() {
  ch = CH.find(c => c.id === location.hash.slice(1)) || CH[3]; mode = MODE[ch.id]; user = null; close(); shut(); stop();
  $('num').textContent = ch.sign === 'Cover' ? 'Life Sim' : `${ch.sign} of 6`; $('title').textContent = ch.title; $('question').textContent = ch.q; $('next').textContent = ch.next + ' →';
  document.querySelectorAll('.sign').forEach(b => b.classList.toggle('on', b.dataset.id === ch.id));
  const bar = ['years', 'people', 'findings'].includes(ch.id); $('bar').classList.toggle('hide', !bar); $('lens').classList.toggle('hide', ch.id !== 'years'); $('subjects').classList.toggle('hide', ch.id !== 'cover');
  $('corner').classList.toggle('hide', ch.id === 'worlds'); if (SHOTS[ch.id]) $('today').src = SHOTS[ch.id];
}
$('next').onclick = () => { const i = CH.indexOf(ch); location.hash = (CH[i + 1] || CH[1]).id; };
addEventListener('hashchange', go);
const today = on => { $('today').classList.toggle('hide', !on); $('b-today').classList.toggle('on', on); $('b-new').classList.toggle('on', !on); if (on) shut(); };
$('b-today').onclick = () => today(true); $('b-new').onclick = () => today(false); if (!Object.keys(SHOTS).length) $('b-today').disabled = true;

/* ================= the hand ================= */
let drag = null; const ptr = new Map();
function pick(px, py) { const [x, y] = toWorld(px, py), pad = 2 / cam.z; let b = null, bd = 1e9; for (const h of view.hits) { const d = hypot(x - h.x, y - h.y) - h.r - pad; if (d < 0 && d - h.pri * 3 < bd) { bd = d - h.pri * 3; b = h; } } return b; }
const TREE = () => `<b>${D.years[yi].trees} trees</b><br>more trees when people are happier`;
function tipOf(h) { if (h.pid) { const p = folk.get(h.pid); return `<b>${D.people[h.pid][3]}</b><br>${kind(h.pid)} · happiness ${(p.H / 100).toFixed(2)}`; } if (h.hh != null) { const q = homes.get(h.hh); return `<b>${COND[q.cond]}</b><br>${q.ms.length} living here${q.ate ? '' : ' · short of food'}`; }
  if (h.rule) return `<b>${h.rule.label}</b><br>${h.rule.say}`; if (h.flag) return `<b>${h.flag.word}</b><br>${h.flag.claim}`; if (h.easel) return `<b>${h.easel.q}</b><br>a placeholder question`; if (h.id === 'trees') return TREE(); if (h.id === 'board') return '<b>The notice board</b><br>everything in this chapter'; const P = D.places[h.id]; return `<b>${P.title}</b><br>${P.series.title}`; }
cv.onpointermove = e => {
  if (ptr.has(e.pointerId)) ptr.set(e.pointerId, e); mouse = toWorld(e.clientX, e.clientY);
  if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (hypot(dx, dy) > 5) drag.moved = true; if (drag.moved) { hot = null; user = { ...drag.u, x: clamp(drag.u.x - dx / cam.z, -150, 150), y: clamp(drag.u.y - dy / cam.z, -80, 80), drag: 1 }; } }
  else if (e.pointerType === 'mouse') hot = pick(e.clientX, e.clientY);
  cv.classList.toggle('point', !!hot); const t = $('tip'); t.classList.toggle('hide', !hot || !!drag); if (hot) { t.innerHTML = tipOf(hot); t.style.left = min(e.clientX + 16, W - 250) + 'px'; t.style.top = min(e.clientY + 14, H - 90) + 'px'; }
};
const now = () => { const f = free(), fit = max(min((f.r - f.l) / 316, (f.b - f.t) / 184), W <= 900 ? 1.15 : 2.1); return { z: cam.z / fit, x: cam.x + ((f.l + f.r) / 2 - W / 2) / cam.z, y: cam.y + ((f.t + f.b) / 2 - H / 2) / cam.z }; };
cv.onpointerdown = e => { ptr.set(e.pointerId, e); cv.setPointerCapture(e.pointerId); drag = { x: e.clientX, y: e.clientY, u: now() }; };
cv.onpointerup = cv.onpointercancel = e => { ptr.delete(e.pointerId); const d = drag; drag = null; if (user) user.drag = 0; if (!d || d.moved || e.type === 'pointercancel') return; const h = pick(e.clientX, e.clientY); $('tip').classList.add('hide');
  if (!h) { close(); shut(); return; } if (h.pid) openPerson(h.pid); else if (h.hh != null) openHome(h.hh); else if (h.rule) openRule(h.rule); else if (h.flag) openFlag(h.flag); else if (h.id && h.id !== 'trees') openPlace(h.id); };
cv.onpointerleave = () => { hot = null; mouse = null; $('tip').classList.add('hide'); };
cv.addEventListener('wheel', e => { e.preventDefault(); if (mode.far) return; const u = user || now(), z = clamp(u.z * Math.exp(-e.deltaY * 0.0012), 1, 4.5); if (z <= 1.001) { user = null; return; } const [mx, my] = toWorld(e.clientX, e.clientY), k = 1 - u.z / z; user = { z, x: clamp(u.x + (mx - u.x) * k, -140, 140), y: clamp(u.y + (my - u.y) * k, -75, 75) }; }, { passive: false });
addEventListener('keydown', e => { if (e.key === 'Escape') { close(); shut(); user = null; } });

addEventListener('resize', resize); setYear(110); for (const b of $('speed').children) b.classList.toggle('on', b.dataset.v === speed);
go(); resize(); let last = performance.now();
const step = dt => { frame(dt); hills(dt); };
self.liveworld = { step, play: () => $('play').click(), folk, homes, setYear, openPerson, openHome };
(function loop(t) { if (!self.LW_MANUAL) { const dt = min(0.05, max(0, (t - last) / 1000)); last = t; if (!document.hidden && $('today').classList.contains('hide')) step(dt); } requestAnimationFrame(loop); })(last);
