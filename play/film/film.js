/* The film's page: film.render(t) paints the frame of second t, always the same way (no clock, no Math.random).
 * world.json = the run (world.py), script.json = the scenes (script.py). Everything is drawn with the app's kit.
 * Opened by hand it plays by itself; make.py steps it frame by frame. */
import * as toy from '/kit/lib/toy.js';
import * as vill from '/kit/chapters/village.js';
import { ISLAND, route } from '/kit/lib/streets.js';

const W = 1920, H = 1080, TAU = Math.PI * 2;
const { sin, cos, min, max, abs, floor, round, hypot, PI } = Math;
const cv = document.getElementById('film'), main = cv.getContext('2d');
const [D, S] = await Promise.all(['data/world.json', 'data/script.json'].map(async u => (await fetch(u)).json()));
await document.fonts.load('600 40px Fredoka'); await document.fonts.load('500 40px Fredoka'); await document.fonts.load('700 40px Fredoka');
const T = toy.tokens();
const clamp = (v, a = 0, b = 1) => max(a, min(b, v)), lerp = toy.lerp;
const smooth = f => { f = clamp(f); return f * f * (3 - 2 * f); };
const back = f => { f = clamp(f); return 1 + 2.5 * (f - 1) ** 3 + 1.5 * (f - 1) ** 2; };
const rnd = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; };
let c = main;                                            // the canvas being painted (scenes cross-fade through a second one)

/* ---------- words ---------- */
function text(s, x, y, size, o = {}) {
  c.save(); c.globalAlpha *= o.a ?? 1; c.font = `${o.w || 600} ${size}px ${T.font}`; c.textAlign = o.align || 'center'; c.textBaseline = 'alphabetic';
  if (o.halo) { c.lineJoin = 'round'; c.strokeStyle = o.halo; c.lineWidth = size * 0.22; c.strokeText(s, x, y); }
  c.fillStyle = o.color || T.ink; c.fillText(s, x, y); c.restore();
}
const wide = (s, size, w = 600) => { c.font = `${w} ${size}px ${T.font}`; return c.measureText(s).width; };
function caption(C, t) {                                 // one or two lines on a paper card, at the foot of the picture
  const a = smooth((t - C.at) / 0.35) * (1 - smooth((t - C.to + 0.3) / 0.3)); if (a <= 0) return;
  const lines = C.text.split('\n'), size = C.size || 50, lh = size * 1.28, w = max(...lines.map(s => wide(s, size))) + 96, h = lines.length * lh + 46;
  const x = (W - w) / 2, y = H - 70 - h + (1 - a) * 18;
  c.save(); c.globalAlpha = a; toy.card(c, x, y, w, h, { r: 30, lipH: 9 });
  lines.forEach((s, i) => text(s, W / 2, y + 23 + lh * (i + 0.76), size)); c.restore();
}
function tag(s, x, y, size = 34, o = {}) {              // a small paper tag centred on x, standing on y
  const w = wide(s, size) + size * 1.1; c.save(); c.globalAlpha *= o.a ?? 1;
  toy.card(c, x - w / 2, y - size * 1.5, w, size * 1.5, { r: size * 0.5, lipH: size * 0.14 }); text(s, x, y - size * 0.42, size, { color: o.color }); c.restore();
}
function stat(big, small, a = 1, side = 'left') {        // the number that is counting, in a top corner
  if (a <= 0) return; const w = max(wide(big, 76), wide(small, 32, 500)) + 76, x = side === 'left' ? 80 : W - 80 - w;
  c.save(); c.globalAlpha *= a; toy.card(c, x, 64, w, 158, { r: 28, lipH: 8 }); text(big, x + w / 2, 64 + 84, 76, { w: 600 }); text(small, x + w / 2, 64 + 132, 32, { w: 500, color: T.inkSoft }); c.restore();
}

/* ---------- time inside a scene ---------- */
function keyed(keys, t, ease = smooth) {                 // [[t, v], ...] -> the value at t (numbers or arrays of numbers)
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) {
    const [t0, a] = keys[i - 1], [t1, b] = keys[i], f = ease((t - t0) / (t1 - t0));
    return Array.isArray(a) ? a.map((v, j) => lerp(v, b[j], f)) : lerp(a, b, f);
  }
  return keys[keys.length - 1][1];
}
const line = f => clamp(f);
const pop = yr => { const i = clamp(yr * D.perYear, 0, D.pop.length - 1), a = floor(i); return lerp(D.pop[a], D.pop[min(D.pop.length - 1, a + 1)], i - a); };
const price = yr => (pop(yr) / D.nref);                  // p0 = 1 and eta = 1: the script checks it against the run's own price

/* ---------- the village ---------- */
const V = vill.make(D.slots), HK = vill.HOME_K * V.k, PK = vill.PEG_K * HK, RINGS = V.streets.slice();
const HOMES = Object.entries(D.homes).map(([id, h]) => ({ id: +id, ...h, end: h.y + h.c.length }));
for (const h of HOMES) { const o = HOMES.find(q => q.s === h.s && q.end === h.y && q.x); h.from = o && o.x > h.y ? o.x + 0.12 : h.y + 0.35; }      // a new home waits until the old one on its spot has closed
const HOME = new Map(HOMES.map(h => [h.id, h]));
const PEOPLE = Object.entries(D.people).map(([id, p]) => ({ id: +id, ...p, end: p.y + p.h.length, ph: rnd('p' + id) * TAU }));
const WHO = new Map(PEOPLE.map(p => [p.id, p]));
const DEAD = D.deaths.map(d => d[0]).sort((a, b) => a - b);
const STARVED = D.deaths.filter(d => d[1]).map(d => d[0]).sort((a, b) => a - b);
const deadBy = yr => { let a = 0, b = DEAD.length; while (a < b) { const m = (a + b) >> 1; if (DEAD[m] <= yr) a = m + 1; else b = m; } return a; };
const spot = h => V.spots[h.s];
function door(h, j, n) { const p = spot(h), b = j > 3, m = b ? n - 4 : min(4, n); return [p.x + ((b ? j - 4 : j) - (m - 1) / 2) * 2.35 * HK + 0.4 * HK, p.y + (2.5 + (b ? 2.2 : 0)) * HK]; }
/* where a person's door is at year yr: snapshot i is the end of year i, so it sits at time i + 1 */
function place(p, yr) {
  const k = clamp(yr - 1 - p.y, 0, p.h.length - 1), i = floor(k), f = k - i, at = q => { const h = HOME.get(p.h[q]); return door(h, p.j[q], h.n[p.y + q - h.y]); };
  const a = at(i);
  if (p.late && yr > p.late[0]) { const h = HOME.get(p.late[1]), n = h.n[clamp(floor(yr) - h.y, 0, h.n.length - 1)], b = door(h, n - 1, n).map((v, q) => v + (q ? 0 : 2.35 * HK)), g = smooth((yr - p.late[0]) / 0.12); return { x: lerp(a[0], b[0], g), y: lerp(a[1], b[1], g), i, walk: g < 1 ? 1 : 0 }; }
  if (f < 0.001 || i + 1 >= p.h.length) return { x: a[0], y: a[1], i, walk: 0 };
  const m = p.mv && p.mv[i + 1], b = at(i + 1), g = m ? smooth((yr - m) / 0.12) : smooth((f - 0.15) / 0.7), d = hypot(b[0] - a[0], b[1] - a[1]);
  return { x: lerp(a[0], b[0], g), y: lerp(a[1], b[1], g), i, walk: d > 3 && g > 0 && g < 1 ? 1 : 0, home: d < 3 };
}
const dayHunger = (L, yr) => { const i = round((yr - S.hungerFrom) * 365), h = i >= 0 && i < L.length ? L[i] : 0; return h >= 0.7 ? 2 : h >= 0.2 ? 1 : 0; };      // from the replay's daily hunger
const roads = new Map();
function stroll(p, base, t, yr) {                        // decoration: when time is slow, people walk to the field, the school or the square, and back
  const age = yr - p.b; if (age < 6) return null;
  const P = 17 + rnd('P' + p.id) * 16, u = (t + rnd('u' + p.id) * P) / P, n = floor(u), f = (u - n) * P; if (rnd('go' + p.id + n) > 0.62) return null;
  const goal = age < 16 ? V.places.school : age > 62 ? V.places.square : [V.field, V.places.market, V.places.bakery, V.field][floor(rnd('d' + p.id + n) * 4)];
  const key = p.id + ':' + n; let r = roads.get(key);
  if (!r) { const g = [goal.x + (rnd(p.id) - 0.5) * 20 * V.k, goal.y + (7 + rnd(p.id + 'y') * 4) * V.k]; r = [[base.x, base.y], ...route(V, base.x, base.y, ...g)]; r.len = r.slice(1).reduce((s, q, i) => s + hypot(q[0] - r[i][0], q[1] - r[i][1]), 0); roads.set(key, r); if (roads.size > 6000) roads.clear(); }
  const sp = max(6, r.len / (P * 0.36)), d = f * sp < r.len ? f * sp : (P - f) * sp < r.len ? (P - f) * sp : r.len;
  let left = d; for (let i = 1; i < r.length; i++) { const s = hypot(r[i][0] - r[i - 1][0], r[i][1] - r[i - 1][1]); if (left <= s || i === r.length - 1) { const g = s ? min(1, left / s) : 1; return { x: lerp(r[i - 1][0], r[i][0], g), y: lerp(r[i - 1][1], r[i][1], g), walk: d < r.len ? 1 : 0 }; } left -= s; }
  return null;
}
const seasonAt = (yr, on) => vill.season(on ? ((yr % 1) + 1) % 1 : null);
const lineOf = id => S.lines[id] || null;
function view(cam) { return { x0: cam[0] - W / 2 / cam[2], x1: cam[0] + W / 2 / cam[2], y0: cam[1] - H / 2 / cam[2], y1: cam[1] + H / 2 / cam[2] }; }
function camera(s, t, yr) {
  const at = k => { if (typeof k[0] !== 'string') return k; const p = WHO.get(+k[0]), q = place(p, yr); return [q.x + (k[2] || 0), q.y - 3 + (k[3] || 0), k[1]]; };
  const keys = s.cam; let i = 0; while (i < keys.length - 1 && t > keys[i + 1][0]) i++;
  const a = at(keys[i].slice(1)), b = at((keys[i + 1] || keys[i]).slice(1)), f = keys[i + 1] ? smooth((t - keys[i][0]) / (keys[i + 1][0] - keys[i][0])) : 0;
  const z = Math.exp(lerp(Math.log(a[2]), Math.log(b[2]), f)), g = abs(a[2] - b[2]) < 0.01 ? f : (1 / a[2] - 1 / z) / (1 / a[2] - 1 / b[2]);      // zoom evenly, and keep the target still
  return [lerp(a[0], b[0], g), lerp(a[1], b[1], g), z];
}
function village(s, t, abst) {
  const yr = keyed(s.years, t, line), rate = abs(keyed(s.years, t + 0.1, line) - keyed(s.years, t - 0.1, line)) / 0.2, slow = rate < 0.6;
  const cam = camera(s, t, yr), v = view(cam), night = s.night ? keyed(s.night, t) : 0, snow = s.snow ? keyed(s.snow, t) : 0;
  const clear = s.clear ? keyed(s.clear, t) : 0, mix = s.seasonMix ? keyed(s.seasonMix, t) : s.seasons && rate < 1.2 ? 1 : 0, Q0 = seasonAt(0, false), Q1 = seasonAt(s.season ? keyed(s.season, t, line) : yr, true);
  const Q = Object.fromEntries(Object.keys(Q0).map(k => [k, lerp(Q0[k], Q1[k], mix)])); if (snow) Q.snow = max(Q.snow, snow);
  c.save(); c.setTransform(cam[2], 0, 0, cam[2], W / 2 - cam[0] * cam[2], H / 2 - cam[1] * cam[2]);
  toy.sea(c, 320, 200, abst, v);
  /* as many streets as there are homes to live on them */
  const homes = [], lit = [];
  let far = 1;
  for (const h of HOMES) { const g = clamp((yr - h.from) / 0.5) * (h.y === 0 ? 1e9 : 1), out = (h.x ? clamp((h.x + 0.12 - yr) / 0.06) : clamp((h.end + 0.75 - yr) / 0.5)) + (h.end >= D.years ? 1 : 0), k = min(1, g) * min(1, out); if (h.y === 0 ? out <= 0 : k <= 0) continue; homes.push([h, h.y === 0 ? min(1, out) : k]); far = max(far, spot(h).ring - 1 + min(1, k * 1.5)); }
  const n = floor(far), fr = far - n; V.streets = RINGS.slice(0, n + 1); if (fr > 0.02 && RINGS[n + 1]) V.streets.push(RINGS[n].map((a, i) => lerp(a, RINGS[n + 1][i], fr)));
  const g = V.ground(c, { t: abst }, { S: Q });
  if (Q.snow > 0.02) { c.save(); c.globalAlpha = Q.snow * 0.5; toy.grass(c, ISLAND.x, ISLAND.y, ISLAND.rx, ISLAND.ry, T.card); c.restore(); }
  const items = [], row = { graves: round(deadBy(yr) / D.deaths.length * 28), trees: round(24 * clamp((D.happy[clamp(floor(yr), 0, D.years - 1)] - 0.4) / 0.4)) };
  V.items(c, { t: abst, reduced: true }, items, { row, S: Q, place: (id, x, y, r, draw) => items.push({ y, shop: [x, y], d: () => draw(0) }) });
  const inView = (x, y, m = 14) => x > v.x0 - m && x < v.x1 + m && y > v.y0 - m && y < v.y1 + m;
  for (const [h, k] of homes) {
    const p = spot(h), i = clamp(floor(yr - 1 + 0.5) - h.y, 0, h.c.length - 1); if (!inView(p.x, p.y)) continue;
    let sq = 0; const ii = clamp(floor(yr - 0.5) - h.y, 0, h.c.length - 1), ff = yr - 0.5 - floor(yr - 0.5); if (ii > 0 && h.c[ii] !== h.c[ii - 1]) sq = max(0, 1 - ff * 2.5);
    const ate = h.fed ? h.fed[i] : true;
    if (ate && k > 0.9) lit.push({ x: p.x, y: p.y, k: HK });
    items.push({ y: p.y, home: [p.x, p.y], hid: h.id, glass: () => vill.stand(c, p.x, p.y, back(k), HK, () => toy.home(c, 0, 0, h.c[i], {})), d: () => {
      const draw = q => vill.stand(c, p.x, p.y, back(k), HK, () => toy.home(c, 0, 0, q, { smoke: ate && cam[2] > 5 && s.smoke !== false, t: abst + rnd(h.id) * 9 }), slow ? 0 : sq), melt = slow && !s.asBefore && sq > 0, part = (q, a) => { if (a < 0.01) return; c.save(); c.globalAlpha *= a; draw(q); c.restore(); };
      if (melt) { part(h.c[i], smooth(ff / 0.18)); part(h.c[ii - 1], 1 - smooth((ff - 0.12) / 0.2)); } else draw(h.c[i]); } });      // when time is slow, a home that grew poorer or richer melts into the next
  }
  const marks = [], stars = s.home && s.follow ? s.follow.map(id => WHO.get(id)).filter(p => p && yr >= p.b && (yr < (p.d ?? 1e9) + 0.02 || held(s, p.id))).map(p => ({ ...place(p, yr), home: homeAt(p, yr) })) : [], own = new Set(stars.map(q => q.home));
  if (stars.length) for (const it of items) {              // a roof in front of someone we follow turns to glass; `clear` empties the neighbourhood around them
    const front = ([x, y], w, h) => stars.some(q => y > q.y + 0.2 && y - q.y < h * HK && abs(x - q.x) < w * HK), a = it.home ? (front(it.home, 5.2, 9.5) ? 0.22 * (1 - clear) : own.has(it.hid) ? 1 : 1 - (stars.some(q => abs(it.home[0] - q.x) < 13 * HK && abs(it.home[1] - q.y) < 17 * HK) ? 1 : 0.75) * clear) : it.shop && !s.asBefore ? (front(it.shop, 9, 17) ? 0.22 * (1 - clear) : 1 - 0.72 * clear) : 1;
    if (a < 1) { const d = it.glass && a <= 0.22 ? it.glass : it.d; it.d = () => { if (a < 0.02) return; c.save(); c.globalAlpha = a; d(); c.restore(); }; }
  }
  for (const p of PEOPLE) {
    if (yr < p.b) continue;
    if (yr > (p.d ?? 1e9) && held(s, p.id)) { const q = place(p, yr); items.push({ y: q.y - 0.01, d: () => ringAt(q.x, q.y, p.d - p.b, s) }); }      // the ring stays, empty
    if (yr > (p.d ?? 1e9) + 1.2) continue;
    const base = place(p, yr); if (!inView(base.x, base.y, 60)) continue;
    const L = lineOf(p.id) || (s.line && s.line.includes(p.id)), gone = p.d != null && yr > p.d ? (yr - p.d) / (s.fadeYears || (slow ? 0.5 : 1.2)) : 0; if (gone >= 1) continue;
    let q = base; if (slow && !(gone && s.asBefore) && clear < 1 && !(s.home && L)) { const w = stroll(p, base, t, yr); if (w) q = { ...w, out: true }; }
    let seen = 1;                                          // passers-by never stand in front of the people we follow
    if (stars.length && !L && !s.asBefore) { if (own.has(homeAt(p, yr)) && !q.out) seen = 1 - 0.5 * clear; else { seen = 1 - clear; for (const o of stars) { const dy = q.y - o.y, f = max(abs(q.x - o.x) / (6.5 * PK), dy > 0 ? dy / (10 * PK) : -dy / (3 * PK)); seen = min(seen, smooth((f - 0.75) / 0.35)); } } if (seen < 0.02) continue; }
    const born = clamp((yr - p.b) / (slow ? 0.12 : 0.6)), age = yr - p.b, k = PK * back(born) * (L ? (s.big || 1) : 1);
    const hop = q.walk ? toy.hop(abst * 0.9, p.ph, 0.9 * PK) : (yr - p.b < (slow ? 0.35 : 0)) ? toy.hop(abst * 0.8, p.ph, 1.6 * PK) : 0;
    const u = s.hunger ? (S.hunger && S.hunger[p.id] ? dayHunger(S.hunger[p.id], yr) : p.u[base.i]) : 0, H0 = p.m[base.i] / 100;
    const col = s.color === 'happy' ? toy.happyColor(H0) : s.color === 'line' ? (L ? T.coral : T.stone) : L && s.showLine ? T.coral : toy.famColor(p.f);
    items.push({ y: q.y, d() { c.save(); c.globalAlpha = (1 - gone) * seen; toy.peg(c, q.x, q.y, { color: gone ? T.card : col, sex: p.s === 0 ? 1 : 0, child: age < 16, old: age >= 60, k, slump: H0 < 0.55 ? clamp((0.62 - H0) / 0.3) : 0, need: gone ? 0 : u, t: abst + p.ph, lift: hop + gone * (s.home ? 7 : 16) }); c.restore(); } });
    if (s.follow && s.follow.includes(p.id) && gone < 0.5 && !held(s, p.id, gone)) { marks.push([p, q, k, age, gone]); items.push({ y: q.y - 0.01, d: () => ringAt(q.x, q.y, age, s) }); }
    if (s.glow && L && p.d == null && night) lit.push({ x: q.x - 1.5 * 0.35, y: q.y, k: 0.35 });
  }
  items.sort((a, b) => a.y - b.y); for (const it of items) it.d();
  if (Q.snow > 0.01 && !snow) flakes(v, Q.snow, abst);
  if (night > 0.01) toy.night(c, v, night, { windows: s.glow ? [] : lit, lamps: [] }, abst);
  if (s.glow && night > 0.01) lanterns(lit, night, abst);
  if (night > 0.3 && s.follow) for (const [p, q, k, age] of marks) { const x = q.x, y = q.y - 2.5 * k, r = 9 * k, G = c.createRadialGradient(x, y, 0, x, y, r); G.addColorStop(0, toy.alpha('255,217,138', 0.4 * night)); G.addColorStop(1, toy.alpha('255,217,138', 0)); c.fillStyle = G; c.fillRect(x - r, y - r, 2 * r, 2 * r);
    c.save(); c.globalAlpha = 0.8; toy.ring(c, x + 0.15 * k, q.y, 2.5 * k, { ry: 1.15 * k, selected: true, width: 0.32 * k }); toy.peg(c, x, q.y, { color: T.coral, sex: p.s === 0 ? 1 : 0, child: age < 16, k }); c.restore(); }      // the one to watch carries a little light
  if (snow > 0.01) flakes(v, snow, abst);
  c.restore();
  const row2 = new Map(); let px = -1e9, up = 0;            // two rows of tags when people stand close; the dead keep their row, so nobody else's tag jumps
  const close = (s.follow || []).map(id => WHO.get(id)).filter(p => p && yr >= p.b).map(p => [p.id, (place(p, yr).x - cam[0]) * cam[2]]).sort((a, b) => a[1] - b[1]);
  close.forEach(([id, x], i) => { up = x - px < 210 ? 1 - up : s.hunger && close[i + 1] ? smooth((260 - close[i + 1][1] + x) / 50) : 0; px = x; row2.set(id, up); });
  for (const [p, q, k, age, gone] of marks) if (s.tags !== false) { const X = W / 2 + (q.x - cam[0]) * cam[2], Y = H / 2 + (q.y - cam[1]) * cam[2], w = `${lineOf(p.id)}, ${floor(age)}`; const up = row2.get(p.id); tag(w, X, Y - 6.6 * PK * cam[2] - (p.u && s.hunger ? 40 : 12) - up * 62, 34, { a: smooth((t - 0.6) / 0.5) * (1 - gone * 2) }); }
  if (s.clock) stat(`Year ${floor(min(yr, D.years))}`, `${round(pop(yr))} people`, smooth((t - (s.clock === true ? 0.4 : s.clock)) / 0.5));
}
const held = (s, id, gone = 1) => gone > 0 && !!s.hold && s.hold.includes(id);
const homeAt = (p, yr) => p.late && yr > p.late[0] ? p.late[1] : p.h[clamp(floor(yr - 1 - p.y) + ((p.mv && p.mv[floor(yr) - p.y] ? p.mv[floor(yr) - p.y] <= yr : yr % 1 > 0.5) ? 1 : 0), 0, p.h.length - 1)];
function ringAt(x, y, age, s) { if (s.asBefore) { const k = PK * (s.big || 1); return toy.ring(c, x + 0.15 * k, y, 2.5 * k, { ry: 1.15 * k, selected: true, width: 0.32 * k }); }
  const k = PK * (age < 16 ? 0.72 : 1); toy.ring(c, x, y, 2.5 * k, { ry: 1.15 * k, selected: true, width: 0.32 * PK }); }      // centred under the feet, a child's is smaller
function lanterns(l, a, t) {                             // the people of the line, each carrying a light
  c.save(); c.globalAlpha = a;
  l.filter(w => w.k < HK * 0.9 || HK < 0.4).forEach((w, i) => { if (w.k !== 0.35) return; const x = w.x + 0.5, y = w.y - 2.2, r = 4.6 + 0.4 * sin(t * 2 + i), g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, toy.alpha('255,217,138', 0.75)); g.addColorStop(1, toy.alpha('255,217,138', 0)); c.fillStyle = g; c.fillRect(x - r, y - r, 2 * r, 2 * r); toy.ellipse(c, x, y, 0.62, 0.62, T.firefly); });
  c.restore();
}

function flakes(v, a, t) {                               // snow in the air (decoration), over the night too
  c.save(); c.globalAlpha = 0.9 * a; c.fillStyle = T.card; c.beginPath(); const w = v.x1 - v.x0, h = v.y1 - v.y0, u = w / 320;
  for (let i = 0; i < 150; i++) { const r = (0.45 + rnd('fr' + i) * 0.75) * u, x = v.x0 + (((rnd('fx' + i) + 0.012 * sin(t * 0.8 + i) + t * 0.006) % 1) + 1) % 1 * w, y = v.y0 + (rnd('fy' + i) + t * (0.05 + 0.05 * rnd('fs' + i))) % 1 * h; c.moveTo(x + r, y); c.arc(x, y, r, 0, TAU); }
  c.fill(); c.restore();
}

/* ---------- the hill of the price of bread ---------- */
const PX = 0.6, YW = 9;                                  // px per person (so 1 coin = 0.6 x N_ref px), px per year, at zoom 1
const EACH = 50, PITCH = EACH * PX, COL = 21;             // one peg of the hidden crowd = 50 people
let crowd = null;
function crowdPicture() {                                // the whole hill as stacked pegs, painted once, at twice the size
  const k = 2, hh = max(...D.pop) * PX + 40, o = document.createElement('canvas'); o.width = (D.years * YW + 20) * k; o.height = hh * k; const keep = c; c = o.getContext('2d'); c.scale(k, k); c.translate(10, hh - 6);
  for (let x = COL / 2; x < D.years * YW + COL; x += COL) { const n = Math.ceil(pop(min(D.years, x / YW)) / EACH) + 1; for (let j = n - 1; j >= 0; j--) { const r = rnd(round(x) + 'c' + j); toy.peg(c, x + (r - 0.5) * 3, -j * PITCH, { fam: floor(r * 97) % 8, sex: floor(r * 31) % 2, k: 6.1 }); } }
  c = keep; return { o, k, hh };
}
function hill(s, t, abst) {
  const yr = keyed(s.years, t, line), rev = s.reveal ? keyed(s.reveal, t) : 0, cam = keyed(s.cam, t), z = cam[2];         // cam = [year at the middle, coins at the middle, zoom]
  const X = q => W / 2 + (q - cam[0]) * YW * z, Y = p => H / 2 - (p - cam[1]) * D.nref * PX * z, h = q => q < 0 ? price(0) * smooth(1 + q / 7) : q > D.years ? price(D.years) * smooth(1 - (q - D.years) / 7) : price(q);      // its two ends run down to the sea: only years 0 to the last are data
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, T.seaTop); g.addColorStop(1, T.paper); c.fillStyle = g; c.fillRect(0, 0, W, H);
  c.fillStyle = toy.alpha(T.highlightRgb, 0.6); for (let i = 0; i < 9; i++) { const x = ((rnd('cl' + i) * 2600 + abst * (6 + i) - cam[0] * 3 * z) % 2600 + 2600) % 2600 - 300, y = 90 + rnd('cy' + i) * 330; for (const [dx, r] of [[0, 34], [42, 46], [92, 30]]) { c.beginPath(); c.ellipse(x + dx, y, r * 1.5, r * 0.62, 0, 0, TAU); c.fill(); } }
  const q0 = cam[0] - W / 2 / YW / z - 2, q1 = cam[0] + W / 2 / YW / z + 2, base = Y(0), step = max(0.2, 3 / z / YW);
  const path = off => { c.beginPath(); c.moveTo(X(max(-7, q0)), base + 4); for (let q = max(-7, q0); q <= min(D.years + 7, q1); q += step) c.lineTo(X(q), Y(h(q)) + off); c.lineTo(X(min(D.years + 7, q1)), base + 4); c.closePath(); };
  if (s.trees !== false) for (let i = 0; i < 34; i++) { const q = (i + rnd('hq' + i)) / 34 * D.years; if (q < q0 || q > q1 || rev > 0.5 && false) continue; toy.tree(c, X(q), Y(h(q)) + 10 * z, (4.5 + rnd('hk' + i) * 3) * z ** 0.7, toy.bob(abst, i, 1.4, 5)); }
  if (rev > 0.01) { crowd = crowd || crowdPicture(); c.save(); path(-14 * z); c.clip(); c.drawImage(crowd.o, X(0) - 10 * z, base - (crowd.hh - 6) * z, crowd.o.width / crowd.k * z, crowd.o.height / crowd.k * z); c.restore(); }
  c.save(); c.globalAlpha = 1 - rev; path(0); const e = c.createLinearGradient(0, Y(1.4), 0, base); e.addColorStop(0, T.earth); e.addColorStop(1, T.earthDark); c.fillStyle = e; c.fill();
  c.save(); path(0); c.clip(); c.lineJoin = 'round'; for (const [w, col] of [[86, T.grass3], [52, T.grass2]]) { c.strokeStyle = col; c.lineWidth = w * z ** 0.8; c.beginPath(); for (let q = max(-7, q0); q <= min(D.years + 7, q1); q += step) c.lineTo(X(q), Y(h(q))); c.stroke(); } c.restore();
  c.save(); path(0); c.clip(); for (let i = 0; i < 260; i++) { const q = rnd('st' + i) * D.years; if (q < q0 || q > q1) continue; const y = lerp(base, Y(h(q)), rnd('sy' + i) * 0.66); toy.ellipse(c, X(q), y, (3 + rnd('sr' + i) * 5) * z * 0.7, (2 + rnd('sr' + i) * 3) * z * 0.7, i % 2 ? T.earthDark : toy.mix(T.earth, T.sand, 0.35)); } c.restore(); c.restore();
  c.save(); c.lineWidth = 13 * z ** 0.6; c.strokeStyle = T.grass; c.lineJoin = 'round'; c.beginPath(); for (let q = max(-7, q0); q <= min(D.years + 7, q1); q += step) c.lineTo(X(q), Y(h(q)) + 3); c.stroke(); c.restore();
  if (s.graves) { const a = keyed(s.graves, t); STARVED.forEach((q, i) => { if (q > yr + 0.01 || q < q0 || q > q1) return; const u = back((yr - q) / 1.2 + (yr >= D.years - 0.01 ? 1 : 0)); c.save(); c.globalAlpha = a; toy.grave(c, X(q) + (rnd('gx' + i) - 0.5) * 8 * z, Y(h(q)) + (rnd('gy' + i) * 26 + 4) * z, 5 * z ** 0.75 * u); c.restore(); }); }
  /* the rope: the price at which N = N_ref */
  if (s.rope) { const a = keyed(s.rope, t); if (a > 0) { c.save(); c.globalAlpha = a; c.setLineDash([18, 12]); c.lineWidth = 5; c.strokeStyle = T.coral; c.beginPath(); c.moveTo(0, Y(1)); c.lineTo(W, Y(1)); c.stroke(); c.setLineDash([]); tag(s.ropeText, 330, Y(1) - 14, 34); c.restore(); } }
  /* the sea in front */
  const sg = c.createLinearGradient(0, base, 0, H); sg.addColorStop(0, T.sea); sg.addColorStop(1, T.seaBottom); c.fillStyle = sg; c.fillRect(0, base, W, max(0, H - base)); c.strokeStyle = toy.alpha(T.highlightRgb, 0.6); c.lineWidth = 3; for (let i = 0; i < 70; i++) { const x = rnd('wx' + i) * W + sin(abst * 0.5 + i) * 12, y = base + 14 + rnd('wy' + i) * 200; c.beginPath(); c.arc(x, y, 14, PI * 1.18, PI * 1.82); c.stroke(); }
  /* the climbers: one peg = ten people, strung out behind the year that is passing */
  const walkers = s.walkers === false ? 0 : 1 - smooth(rev * 3), n = round(pop(yr) / 10);
  if (walkers > 0) { c.save(); c.globalAlpha = walkers; const moving = abs(keyed(s.years, t + 0.05, line) - keyed(s.years, t - 0.05, line)) > 1e-4, L = [];
    for (let i = 0; i < n; i++) { const q = yr - 0.4 - (i / 60) * 15 - rnd('wq' + i) * 0.6; if (q > 0) L.push([q, i]); }
    L.sort((a, b) => rnd('wz' + a[1]) - rnd('wz' + b[1]));
    for (const [q, i] of L) { const dp = rnd('wz' + i) * 10 * z; toy.peg(c, X(q), Y(h(q)) + dp, { fam: i % 8, sex: i % 2, child: i % 5 === 3, k: 7.2 * z ** 0.8, lift: moving ? toy.hop(abst * 0.75, i * 1.7, 8) : 0, slump: smooth((h(q) - 1) / 0.35) * 0.8 }); }
    /* the leader carries the price */
    const lx = X(yr + 0.6), ly = Y(h(yr)) + 4, up = moving ? toy.hop(abst * 0.75, 0, 6) : 0, k = 10 * z ** 0.8; toy.peg(c, lx, ly, { fam: 2, k, lift: up }); const ty = ly - up - 60 * z ** 0.8;
    c.fillStyle = T.woodDark; c.fillRect(lx + 14, ty - 60, 7, 62 + 44 * z ** 0.8); const cx = min(lx, W - 175); toy.card(c, cx - 105, ty - 190, 250, 134, { r: 24, lipH: 8 }); toy.icon(c, 'loaf', cx - 48, ty - 124, 3.6); text(price(yr).toFixed(2), cx + 62, ty - 106, 58); c.restore(); }
  if (s.clock) stat(`Year ${floor(yr + 0.01)}`, `${round(pop(yr))} people`, smooth((t - 0.4) / 0.5) * (s.clockOff ? 1 - smooth((t - s.clockOff) / 0.5) : 1));
  if (s.equation) {                                        // the rule with its numbers: the first year, then the last, the loaf rolling along the crest
    const E = s.equation, a = smooth((t - E.at) / 0.6) * (1 - smooth((t - E.to) / 0.4)); if (a <= 0) return;
    const q = keyed(E.years, t), N = round(pop(q)), x0 = W / 2 - 790, y0 = 40 - (1 - a) * 20; c.save(); c.globalAlpha = a;
    const mx = X(q), my = Y(h(q)); c.strokeStyle = T.ink; c.lineWidth = 6; c.setLineDash([4, 16]); c.lineCap = 'round'; c.beginPath(); c.moveTo(mx, base); c.lineTo(mx, my); c.stroke(); c.setLineDash([]); toy.ellipse(c, mx, my - 44, 46, 46, T.card); toy.icon(c, 'loaf', mx, my - 44, 3.6); tag(`Year ${floor(q + 0.01)}`, clamp(mx, 120, W - 120), base + 62, 38);
    toy.card(c, x0, y0, 1580, 236, { r: 34, lipH: 10 }); for (let i = 0; i < 5; i++) toy.peg(c, x0 + 90 + i * 40, y0 + 122, { fam: i, sex: i % 2, k: 14, child: i === 3 });
    text(String(N), x0 + 400, y0 + 118, 96, { color: T.coralLip }); text('people', x0 + 600, y0 + 116, 56, { w: 500 }); text(`÷  ${D.nref}`, x0 + 870, y0 + 118, 90); text('=', x0 + 1070, y0 + 116, 84); toy.icon(c, 'loaf', x0 + 1190, y0 + 86, 6); text((N / D.nref).toFixed(2), x0 + 1400, y0 + 118, 96, { color: T.coralLip });
    text(`${D.nref} = the people this land feeds at one coin a day.  One peg = ${EACH} people.`, W / 2, y0 + 198, 42, { w: 500 }); c.restore();
  }
}

/* ---------- the parade: everyone from the poorest to the richest, each on a post as high as what they own ---------- */
const PQ = 100, X0 = 150, XW = W - 300, FLOOR = 800;
const wealthAt = (yr, r) => { const i = clamp(yr - 1, 0, D.years - 1), a = floor(i), f = i - a, q = z => { const u = clamp((r - 0.005) / 0.99) * (PQ - 1), b = floor(u); return lerp(D.parade[z][b], D.parade[z][min(PQ - 1, b + 1)], u - b); }; return lerp(q(a), q(min(D.years - 1, a + 1)), f); };
const rankOf = (p, yr) => { const k = clamp(yr - 1 - p.y, 0, p.r.length - 1), i = floor(k); return lerp(p.r[i], p.r[min(p.r.length - 1, i + 1)], smooth(k - i)); };
function parade(s, t, abst) {
  const yr = keyed(s.years, t, line), top = s.top || (s.top = 1.06 * max(...D.parade.slice(max(0, floor(s.years[0][1]) - 1), Math.ceil(s.years[s.years.length - 1][1])).map(q => q[PQ - 1]))), hh = v => clamp(v / top, 0, 1.06) * 520 + 14, x = r => X0 + r * XW;
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, T.seaTop); g.addColorStop(1, T.seaBottom); c.fillStyle = g; c.fillRect(0, 0, W, H);
  c.strokeStyle = toy.alpha(T.highlightRgb, 0.5); c.lineWidth = 3; for (let i = 0; i < 90; i++) { const a = rnd('px' + i) * W + sin(abst * 0.4 + i) * 14, b = rnd('py' + i) * H; c.beginPath(); c.arc(a, b, 15, PI * 1.18, PI * 1.82); c.stroke(); }
  const near = s.zoom ? keyed(s.zoom, t) : 1; c.save(); if (near > 1) { const q = WHO.get(s.hero), r = rankOf(q, yr), a = x(r), b = FLOOR - hh(wealthAt(yr, r)) - 40, f = (near - 1) / (s.zoom[s.zoom.length - 1][1] - 1); c.translate(lerp(a, W / 2, f), lerp(b, 520, f)); c.scale(near, near); c.translate(-a, -b); }
  toy.land(c, W / 2, FLOOR + 42, W * 0.53, 118, { t: abst, seed: 3 });
  const grow = i => back((t - 0.2 - i * 0.006) / 0.5), rise = s.still ? () => 1 : grow;
  const HP = s.hero && WHO.get(s.hero), left = s.dies ? smooth((t - s.dies) / 1.6) : 0, his = HP ? min(PQ - 1, floor(rankOf(HP, yr) * PQ)) : -1;
  for (let i = 0; i < PQ; i++) {
    const r = (i + 0.5) / PQ, v = hh(wealthAt(yr, r)) * rise(i), a = x(r), w = XW / PQ;
    c.fillStyle = T.wood; c.fillRect(a - w * 0.42, FLOOR - v, w * 0.84, v + 16); c.fillStyle = T.woodDark; c.fillRect(a + w * 0.12, FLOOR - v, w * 0.3, v + 16); c.fillStyle = T.woodLight; c.fillRect(a - w * 0.42, FLOOR - v - 3, w * 0.84, 5);
    if (s.dies && i === his) { if (left > 0) { c.save(); c.globalAlpha = left; c.fillStyle = T.card; c.fillRect(a - w * 0.42, FLOOR - v, w * 0.84, v + 16); toy.ring(c, a, FLOOR - v - 2, 21, { ry: 8, selected: true, width: 5 }); c.restore(); } continue; }      // when he dies his post stays, empty
    toy.peg(c, a, FLOOR - v - 2, { color: toy.mix(toy.famColor(floor(rnd('pc' + i) * 8)), T.card, s.people ? 0.62 : 0.4), sex: i % 2, k: 6.2 * min(1, rise(i)) });
  }
  text('the poorest', X0 - 10, FLOOR + 72, 34, { align: 'left', color: T.ink }); text('the richest', W - X0 + 10, FLOOR + 72, 34, { align: 'right', color: T.ink });
  if (s.hero) {
    const p = WHO.get(s.hero), r = rankOf(p, yr), a = x(r), b = FLOOR - hh(wealthAt(yr, r)) * rise(floor(r * PQ)) - 2, age = yr - p.b, k = 11 * (age < 16 ? 1.15 : 1), mv = abs(rankOf(p, yr + 0.2) - rankOf(p, yr - 0.2)) > 0.004;
    const M = s.mate, on = M ? smooth((yr - M.from) / 0.5) * (1 - smooth((yr - M.to) / 0.35)) : 0, lift = mv ? toy.hop(abst * 0.8, 0, 9) : 0;
    if (on > 0.01) { const up = yr > M.to ? (1 - on) * 90 : 0; c.save(); c.globalAlpha = on; toy.peg(c, a - 34, b, { color: up ? T.card : toy.famColor(6), sex: M.woman ? 1 : 0, old: true, k, lift: lift + up }); c.restore(); }      // the person who shares the home shares the post: the same wealth each
    c.save(); c.globalAlpha = 1 - left; toy.peg(c, a, b, { color: left ? toy.mix(T.coral, T.card, 1 - left) : T.coral, sex: p.s === 0 ? 1 : 0, child: age < 16, old: age >= 60, k, lift: lift + left * 110 });
    tag(on > 0.5 && yr < M.to ? `${M.name} and ${lineOf(p.id)}` : `${lineOf(p.id)}, ${floor(age)}`, clamp(a, 200, W - 200), b - (age < 16 ? 42 : 66) - 22, 38, { a: 1 - smooth(left * 2) }); c.restore();
  }
  for (const G of s.people || []) {                      // whole generations, each at the rank it lived at (ages 35 to 45)
    const f = (t - G.at) / 0.7; if (f <= 0) continue; const dim = G.off ? 1 - 0.85 * smooth((t - G.off) / 0.6) : 1;
    G.ranks.forEach((r, i) => { const d = clamp(f - i * (G.spread ?? 0.05) / G.ranks.length * 14); if (d <= 0) return; const a = x(r), b = FLOOR - hh(wealthAt(yr, r)) - 2, lift = (1 - smooth(d)) * 260 + (d >= 1 ? toy.hop(abst * 0.25, i, 2) : 0); c.save(); c.globalAlpha = smooth(d * 2) * dim; toy.peg(c, a, b, { color: T.coral, sex: G.sex[i] === 0 ? 1 : 0, k: G.k || 9, lift }); c.restore(); });
    if (G.label && dim > 0.5) { const w = smooth(f); c.save(); c.globalAlpha = w * (G.off ? 1 - smooth((t - G.off) / 0.4) : 1); toy.card(c, 80, 64, wide(G.label, 46) + 80, 92, { r: 26, lipH: 8 }); text(G.label, 120, 126, 46, { align: 'left' }); c.restore(); }
  }
  c.restore();
  if (s.clock) stat(`Year ${floor(yr)}`, s.clockText || 'everyone in line', smooth((t - 0.4) / 0.5));
}

/* ---------- two walks at once: what one person owned, and how it felt ---------- */
function twin(s, t, abst) {
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, T.paper); g.addColorStop(1, T.paper2); c.fillStyle = g; c.fillRect(0, 0, W, H);
  const n = s.own.length, f = clamp((t - s.walk[0]) / (s.walk[1] - s.walk[0])), at = f * (n - 1), x = i => 520 + i / (n - 1) * 1240, val = (a, i) => { const j = clamp(floor(i), 0, n - 1); return lerp(a[j], a[min(n - 1, j + 1)], i - j); };
  const rows = [{ a: s.own, y: 480, h: 300, hi: max(...s.own) * 1.12, col: T.money, icon: 'coin', name: 'what she owned', fmt: v => `${round(v)}` }, { a: s.feel, y: 780, h: 180, hi: 1, col: T.love, icon: 'heart', name: 'how it felt', fmt: v => v.toFixed(2) }];
  if (s.he) rows[0].name = 'what he owned';
  const turn = s.crowd ? smooth((t - s.crowd.at) / 0.6) : 0;
  rows.forEach((R, k) => { if (k === 0 && turn > 0.99) return; c.save(); if (k === 0) c.globalAlpha = 1 - turn; const y = i => R.y - clamp(val(R.a, i) / R.hi) * R.h;
    toy.card(c, 90, R.y - R.h - 46, W - 180, R.h + 76, { r: 34, lipH: 10 });
    c.save(); c.beginPath(); c.roundRect(480, R.y - R.h - 46, W - 90 - 480, R.h + 66, 20); c.clip(); c.beginPath(); c.moveTo(x(0), R.y); for (let i = 0; i <= at + 1e-6; i += 0.25) c.lineTo(x(i), y(i)); c.lineTo(x(at), y(at)); c.lineTo(x(at), R.y); c.closePath(); c.fillStyle = toy.mix(R.col, T.card, 0.35); c.fill();
    c.beginPath(); for (let i = 0; i <= at + 1e-6; i += 0.25) c.lineTo(x(i), y(i)); c.lineTo(x(at), y(at)); c.strokeStyle = R.col; c.lineWidth = 10; c.lineJoin = c.lineCap = 'round'; c.stroke(); c.restore();
    c.fillStyle = T.lip; c.fillRect(x(0) - 20, R.y, 1280, 4);
    const up = f > 0 && f < 1 ? toy.hop(abst * 0.8, k, 9) : 0; toy.peg(c, x(at), y(at) - 3, { color: T.coral, sex: s.he ? 0 : 1, k: 11, old: s.age0 + at >= 60, lift: up }); if (k === 0) { for (const F of s.flags || []) flag(F, x(F.i), R.y, R.h, at); tag(`${s.name}, ${floor(s.age0 + at)}`, clamp(x(at), 240, W - 200), y(at) - 88 - up, 36, { a: smooth(t / 0.5) }); }
    if (R.icon === 'heart') toy.heart(c, 178, R.y - R.h / 2 - 48, 17); else toy.icon(c, R.icon, 178, R.y - R.h / 2 - 44, 4.2);
    text(R.fmt(val(R.a, at)), 330, R.y - R.h / 2 - 20, 84); text(R.name, 290, R.y - R.h / 2 + 46, 34, { w: 500, color: T.inkSoft }); if (R.icon === 'coin') { text('money and things,', 290, R.y - R.h / 2 + 92, 29, { w: 500, color: T.inkSoft }); text('per person at home', 290, R.y - R.h / 2 + 128, 29, { w: 500, color: T.inkSoft }); }
    c.restore(); });
  if (turn > 0.01) {                                       // every adult of that year, in 100 steps from the least happy to the happiest: he comes after the few who are sadder
    const L = s.crowd.levels, m = s.crowd.below, y0 = 470, w = 15.9, X = i => 134 + (i + (i >= m ? 2.2 : 0)) * w; c.save(); c.globalAlpha = turn; toy.card(c, 90, 134, W - 180, 376, { r: 34, lipH: 10 }); text('every adult, from the least happy to the happiest', W / 2, 194, 36, { w: 500, color: T.inkSoft });
    const col = (a, v, wd, cl) => { c.fillStyle = cl; c.fillRect(a - wd / 2, y0 - v * 190, wd, v * 190); };
    L.forEach((v, i) => { const f = back((t - s.crowd.at - 0.3 - i * 0.014) / 0.4); if (f <= 0) return; col(X(i), v * f, w * 0.8, toy.happyColor(v)); toy.peg(c, X(i), y0 - v * f * 190 - 1, { color: toy.happyColor(v), sex: i % 2, k: 5.2, lift: toy.hop(abst * 0.35, i * 0.35, 4) }); });
    const v = s.feel[n - 1], a = X(m - 1) + 1.6 * w; col(a, v, w * 1.3, T.coral); toy.peg(c, a, y0 - v * 190 - 1, { color: T.coral, sex: s.he ? 0 : 1, k: 9 }); tag(s.name, a, y0 - v * 190 - 66, 36); c.restore();
  }
}

function flag(F, x, base, h, at) {                      // an event of that life, on the curve
  const a = smooth((at - F.i + 0.2) / 0.8); if (a <= 0) return; c.save(); c.globalAlpha *= a; c.strokeStyle = T.woodDark; c.lineWidth = 5; c.setLineDash([3, 13]); c.lineCap = 'round'; c.beginPath(); c.moveTo(x, base - 6); c.lineTo(x, base - h - 8); c.stroke(); c.setLineDash([]);
  text(F.text, x + (F.left ? -20 : 20), base - 46, 40, { align: F.left ? 'right' : 'left' }); c.restore();
}

/* ---------- a balance: what one has against what one is used to (MODEL A4, comfort) ---------- */
function scale(s, t, abst) {
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, T.paper); g.addColorStop(1, T.paper2); c.fillStyle = g; c.fillRect(0, 0, W, H);
  const i = keyed(s.index, t, line), n = s.have.length, val = a => { const j = clamp(floor(i), 0, n - 1); return lerp(a[j], a[min(n - 1, j + 1)], i - j); };
  const have = val(s.have), used = val(s.used), feel = (1 + have) / (2 + have + used), tilt = clamp((feel - 0.5) * 1.15, -0.22, 0.22), cx = W / 2, cy = 384, arm = 470;
  toy.ellipse(c, cx, 812, 330, 44, toy.alpha(T.shadowRgb, 0.16)); c.fillStyle = T.woodDark; c.beginPath(); c.moveTo(cx - 14, cy); c.lineTo(cx + 14, cy); c.lineTo(cx + 26, 790); c.lineTo(cx - 26, 790); c.fill(); c.fillStyle = T.wood; c.beginPath(); c.roundRect(cx - 210, 780, 420, 36, 18); c.fill();
  const ends = [[cx - arm * cos(tilt), cy + arm * sin(tilt)], [cx + arm * cos(tilt), cy - arm * sin(tilt)]];      // the heavier side goes down
  c.lineCap = 'round'; c.lineWidth = 26; c.strokeStyle = T.woodDark; c.beginPath(); c.moveTo(ends[0][0], ends[0][1] + 6); c.lineTo(ends[1][0], ends[1][1] + 6); c.stroke(); c.lineWidth = 22; c.strokeStyle = T.wood; c.beginPath(); c.moveTo(...ends[0]); c.lineTo(...ends[1]); c.stroke(); toy.ellipse(c, cx, cy, 26, 26, T.woodLight);
  [[have, 'what he has', T.money, T.sun], [used, 'what he is used to', T.stoneShade, T.stone]].forEach(([v, name, c1, c2], k) => { const [x, y] = ends[k], py = y + 262; if (s.she) name = name.replace('he ', 'she ');
    c.lineWidth = 4; c.strokeStyle = T.woodDark; c.beginPath(); c.moveTo(x, y); c.lineTo(x - 150, py); c.moveTo(x, y); c.lineTo(x + 150, py); c.stroke();
    const coins = v / 100, full = floor(coins), H1 = 12; for (let q = 0; q <= full; q++) { const part = q < full ? 1 : coins - full; if (part < 0.02) continue; const yy = py - 6 - q * H1; toy.ellipse(c, x, yy, 62 * (q < full ? 1 : 0.4 + 0.6 * part), 15 * (q < full ? 1 : 0.4 + 0.6 * part), toy.shade(c1, 0.8)); toy.ellipse(c, x, yy - 7, 62 * (q < full ? 1 : 0.4 + 0.6 * part), 15 * (q < full ? 1 : 0.4 + 0.6 * part), q % 2 ? c1 : c2); }
    c.fillStyle = T.woodDark; c.beginPath(); c.moveTo(x - 165, py); c.quadraticCurveTo(x, py + 74, x + 165, py); c.fill(); toy.ellipse(c, x, py, 165, 12, toy.alpha(T.shadowRgb, 0)); c.fillStyle = T.wood; c.fillRect(x - 168, py - 4, 336, 10);
    text(round(v).toLocaleString('en-US'), x, py + 112, 66); text(name, x, py + 152, 34, { w: 500, color: T.inkSoft }); });
  const a = smooth((t - s.eq) / 0.6); if (a > 0) { c.save(); c.globalAlpha = a; const X0 = cx - 700; toy.card(c, X0, 36, 1400, 142, { r: 30, lipH: 9 }); text('feeling rich  =', X0 + 200, 124, 50); text(s.she ? '1 + what she has' : '1 + what he has', X0 + 780, 92, 42, { w: 500 }); c.fillStyle = T.ink; c.fillRect(X0 + 395, 106, 770, 5); text(s.she ? '2 + what she has + what she is used to' : '2 + what he has + what he is used to', X0 + 780, 152, 42, { w: 500 }); text(`= ${feel.toFixed(2)}`, X0 + 1280, 126, 58, { color: T.coralLip }); c.restore(); }
  toy.peg(c, cx, cy - 22, { color: T.coral, sex: s.she ? 1 : 0, k: 13 }); tag(`${s.name}, ${floor(s.age0 + i)}`, cx, cy - 22 - 92, 36, { a: smooth(t / 0.5) });
}

/* ---------- the rules: five pegs, five signs ---------- */
function rules(s, t, abst) {
  village({ ...s, clock: false }, t, abst);
  c.save(); c.globalAlpha = 0.35 * smooth((t - s.first + 0.5) / 0.6); c.fillStyle = T.paper; c.fillRect(0, 0, W, H); c.restore();
  s.signs.forEach((G, i) => { const f = back((t - G.at) / 0.55); if (t < G.at) return; const x = W / 2 + (i - (s.signs.length - 1) / 2) * 366, y = 780 + (1 - f) * 420, hop = toy.hop(abst * 0.32, i * 1.3, 5);
    toy.peg(c, x, y, { fam: [1, 4, 0, 6, 2][i % 5], sex: i % 2, k: 21, lift: hop }); c.fillStyle = T.woodDark; c.fillRect(x + 40, y - hop - 210, 11, 170); toy.card(c, x - 172, y - hop - 500, 344, 312, { r: 30, lipH: 10 });
    const iy = y - hop - 420; if (G.icon === 'heart') toy.heart(c, x, iy, 24); else if (G.icon === 'grave') toy.grave(c, x, iy + 50, 22); else if (G.icon === 'tool') { c.save(); c.translate(x, iy); c.rotate(0.6); c.fillStyle = T.wood; c.fillRect(-7, -38, 14, 96); c.fillStyle = T.stoneShade; c.beginPath(); c.roundRect(-38, -56, 76, 34, 8); c.fill(); c.restore(); } else toy.icon(c, G.icon, x, iy, 6);
text(G.word, x, y - hop - 312, 46); G.eq.split('\n').forEach((q, j) => text(q, x, y - hop - 264 + j * 42, 37, { w: 500 })); });
}

/* ---------- a title, an end card ---------- */
function title(s, t, abst) {
  village(s, t, abst);
  s.lines.forEach((L, i) => { const a = smooth((t - L.at) / 0.6) * (L.to ? 1 - smooth((t - L.to) / 0.4) : 1); if (a <= 0) return; text(L.text, W / 2, L.y + (1 - a) * 24, L.size, { a, w: 600, color: L.dark ? T.ink : T.card, halo: L.dark ? toy.alpha('255,253,248', 0.75) : toy.alpha('74,59,49', 0.5) }); });
}

const KIND = { village, hill, parade, twin, scale, rules, title };
const other = document.createElement('canvas'); other.width = W; other.height = H; const oc = other.getContext('2d');
let start = 0; for (const s of S.scenes) { s.t0 = start; start += s.dur; }
const TOTAL = start;
function scene(s, t, abst) { c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; KIND[s.kind](s, t, abst); c.restore(); c.setLineDash([]); c.lineCap = 'butt'; c.lineJoin = 'miter'; for (const C of s.captions || []) caption(C, t); }
export function render(t) {
  const i = max(0, S.scenes.findLastIndex(s => t >= s.t0)), s = S.scenes[i], prev = S.scenes[i - 1], F = s.fade ?? 0.7;
  c = main; if (i === 0 || t - s.t0 >= F) scene(s, t - s.t0, t);
  else { scene(prev, t - prev.t0, t); c = oc; scene(s, t - s.t0, t); c = main; c.save(); c.globalAlpha = smooth((t - s.t0) / F); c.drawImage(other, 0, 0); c.restore(); }
  const b = max(1 - smooth(t / 0.5), smooth((t - TOTAL + 1.4) / 1.3)); if (b > 0) { c.save(); c.globalAlpha = b; c.fillStyle = T.ink; c.fillRect(0, 0, W, H); c.restore(); }
}
window.film = { render, total: TOTAL, scenes: S.scenes, frame(t, q = 0.93) { render(t); return cv.toDataURL('image/jpeg', q); } };
document.body.dataset.ready = '1';
const Q = new URLSearchParams(location.search);
if (Q.has('t')) render(+Q.get('t'));
else if (!Q.has('still')) { const z = performance.now(); const loop = n => { render(((n - z) / 1000) % TOTAL); requestAnimationFrame(loop); }; requestAnimationFrame(loop); }
