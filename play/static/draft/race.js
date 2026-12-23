// The island of the race: eight lives hike along their own data. x = age, y = what the race counts, from the recorded run.
import * as toy from '../kit/lib/toy.js';
import { tag } from './words.js';

const { min, max, abs, floor, log, sqrt, sin, cos, PI, hypot } = Math;
const clamp = (v, a = 0, b = 1) => max(a, min(b, v)), lerp = toy.lerp;
const ROOM = 60;                                   // logical units kept right of the finish for the names

/** The Statistician: an old peg with his board, where a rising line is drawn. */
export function statistician(c, x, y, k, time = 0, busy = false) {
  const t = toy.tokens(), up = busy ? toy.hop(time, 0, 0.8 * k) : 0;
  c.fillStyle = t.woodDark; c.fillRect(x + 4.6 * k, y - 9 * k, 0.6 * k, 9 * k); c.fillRect(x + 10.4 * k, y - 9 * k, 0.6 * k, 9 * k);
  toy.card(c, x + 3.4 * k, y - 12.4 * k, 9 * k, 7.6 * k, { r: 1 * k, lipH: 0.6 * k, fill: t.card, lip: t.wood });
  c.strokeStyle = t.sky; c.lineWidth = 0.6 * k; c.lineCap = 'round'; c.beginPath();
  const f = busy ? (time * 0.9) % 1 : 1, P = [[4.6, -6.6], [6.4, -8], [8, -7.6], [9.6, -9.6], [11.2, -11]];
  P.forEach(([dx, dy], i) => { if (i / 4 <= f + 0.01) c[i ? 'lineTo' : 'moveTo'](x + dx * k, y + dy * k); }); c.stroke();
  toy.peg(c, x, y, { color: t.sky, k: 1.7 * k, old: true, lift: up });
  c.strokeStyle = t.woodDark; c.lineWidth = 0.4 * k; c.beginPath(); c.moveTo(x + 1.7 * k, y - 5.4 * k - up); c.lineTo(x + 4.6 * k, y - (7 + 2 * f) * k); c.stroke();
}

/** A crown over the leader's head. */
function crown(c, x, y, k) { toy.icon(c, 'crown', x, y, 0.2 * k); }

export function world(canvas) {
  const T = toy.tokens();
  let mode = 'title', R = null, ground = null, key = '', cam = 0, bits = [], tags = [], inset = 0, front = { you: [], stat: [] };
  const s = toy.stage(canvas, { w: 320, h: 200,
    frame: st => { const w = canvas.clientWidth, h = canvas.clientHeight; return { x: 0, y: 0, k: w < 760 ? 2.3 : clamp(min(w / 420, h / 235), 1.75, 4.4) }; },
    onFrame: (st, dt) => draw(st, dt) });

  /* ---------------- the ground, drawn once ---------------- */
  /** A long island: straight sides, round ends, a coast that is not quite even. */
  function coast(c, x0, y0, x1, y1, grow, seed) {
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, rx = (x1 - x0) / 2 + grow, ry = (y1 - y0) / 2 + grow, n = 180, p = 0.42;
    c.beginPath();
    for (let i = 0; i <= n; i++) {
      const a = i / n * 2 * PI, w = 1 + 0.008 * sin(5 * a + seed) + 0.006 * sin(11 * a + 2 * seed);
      const q = (rx / ry > 1 ? rx / ry : 1), ex = p / sqrt(q);
      c.lineTo(cx + Math.sign(cos(a)) * abs(cos(a)) ** ex * rx * w, cy + Math.sign(sin(a)) * abs(sin(a)) ** p * ry * w);
    }
    c.closePath();
  }
  const seeded = n => { const v = sin((n + 1) * 12.9898) * 43758.5453; return v - floor(v); };

  function layout() {
    const v = s.view, W = v.x1, H = v.y1, k = s.at.k, narrow = canvas.clientWidth < 760;
    const top = (narrow ? 104 : 92) / k, bottom = H - max(narrow ? 118 : 96, narrow ? 0 : inset) / k, left = narrow ? 8 : 20, right = W - (narrow ? 4 : 14);
    const span = narrow ? (right - left) * 2.3 : right - left;                                     // on a phone the island is longer than the screen
    return { W, H, narrow, x0: left, x1: left + span, y0: top, y1: bottom, px0: left + 24, px1: left + span - ROOM, py0: top + 22, py1: bottom - 24, wide: right - left };
  }

  function buildGround(L) {
    const d = s.scale, cv = document.createElement('canvas'), w = L.x1 + 24, h = L.H + 10; cv.width = Math.ceil(w * d); cv.height = Math.ceil(h * d);
    const c = cv.getContext('2d'); c.scale(d, d);
    const fill = (dy, grow, f) => { coast(c, L.x0, L.y0 + dy, L.x1, L.y1 + dy, grow, 1.3); c.fillStyle = f; c.fill(); };
    fill(11, 2, toy.alpha(T.seaShadowRgb, 0.18)); fill(3, 5, toy.alpha(T.highlightRgb, 0.35)); fill(7, 0, T.earthDark); fill(4.8, 0, T.earth); fill(1.4, 0, toy.mix(T.sand, T.earth, 0.3)); fill(0, 0, T.sand);
    fill(0.6, -4.6, T.grass2); fill(0, -5, T.grass);
    c.save(); coast(c, L.x0, L.y0, L.x1, L.y1, -5, 1.3); c.clip();
    for (let i = 0; i < 120; i++) {                                                                // tufts of grass (decoration)
      const x = lerp(L.x0, L.x1, seeded(i)), y = lerp(L.y0, L.y1, seeded(i + 300)); c.strokeStyle = toy.alpha(T.highlightRgb, 0.35); c.lineWidth = 0.4; c.beginPath(); c.moveTo(x - 1, y - 1.2); c.lineTo(x, y); c.lineTo(x + 1.1, y - 1.4); c.stroke();
    }
    if (R) {
      for (const [v] of marks(L)) {                                                           // contour lines: the scale of what is counted
        const y = yOf(v, L); c.strokeStyle = toy.mix(T.grass, T.grass3, R.zero === v ? 1 : 0.55); c.lineWidth = R.zero === v ? 1.5 : 0.6; c.setLineDash(R.zero === v ? [] : [2.4, 2.4]);
        c.beginPath(); c.moveTo(L.px0 - 4, y); c.lineTo(L.px1 + 3, y); c.stroke(); c.setLineDash([]);
      }
      for (const a of [18, 30]) { const x = xOf(a, L); c.strokeStyle = toy.mix(T.grass, T.sand, 0.85); c.lineWidth = 3.4; c.beginPath(); c.moveTo(x, L.py0 - 8); c.lineTo(x, L.py1 + 8); c.stroke(); }
      const x = xOf(R.end, L), n = max(1, Math.round((L.py1 - L.py0 + 16) / 4));                    // the finish: a chequered plank
      for (let i = 0; i < n; i++) for (const j of [0, 1]) { c.fillStyle = (i + j) % 2 ? T.card : T.woodDark; c.fillRect(x - 2 + j * 2, L.py0 - 8 + i * 4, 2, 4); }
    }
    c.restore();
    if (R) for (let a = 10; a <= R.end; a += 10) {                                                 // the ages, on posts along the south beach
      const x = xOf(a, L), y = L.y1 - 7; c.fillStyle = T.woodDark; c.fillRect(x - 0.4, y - 3, 0.8, 5); toy.card(c, x - 5, y - 8, 10, 6, { r: 1.4, lipH: 0.7, fill: T.woodLight, lip: T.wood }); toy.label(c, String(a), x, y - 3.6, { size: 4.2, weight: 600, color: T.ink, align: 'center' });
    }
    const span = L.x1 - L.x0;
    ground = { cv, w, h, trees: Array.from({ length: Math.round(span / 24) }, (_, i) => ({ x: L.x0 + 18 + (span - 36) * (i + 0.5 * seeded(i)) / Math.round(span / 24), y: L.y0 + 9 + 3 * seeded(i + 40), k: 0.95 + 0.5 * seeded(i + 9), shake: 0 })) };
  }

  /** The marks of the scale that fit: on a low island (the stops) some are left out rather than printed over each other. Zero first. */
  function marks(L) {
    const kept = []; for (const q of [...R.ticks].sort((a, b) => abs(a[0]) - abs(b[0]))) if (kept.every(k => abs(yOf(k[0], L) - yOf(q[0], L)) >= 6.8)) kept.push(q);
    return kept;
  }

  /* ---------------- where a life is ---------------- */
  const xOf = (t, L) => lerp(L.px0, L.px1, t / R.end);
  const yOf = (v, L) => lerp(L.py1, L.py0, clamp((R.lift(v) - R.lo) / (R.hi - R.lo), -0.02, 1.02));
  /** The race measure of runner i at age t (between two yearly snapshots: a straight line). */
  function value(i, t) {
    const m = R.show[i], last = m.length - 1, u = min(t, last), a = floor(u), b = min(last, a + 1);
    return lerp(m[a], m[b], u - a);
  }
  const deathOf = i => { const e = R.runners[i].ev.find(q => q[1] === 'die'); return e ? e[0] : Infinity; };
  const outAt = i => R.goal === 'line' ? Infinity : deathOf(i);                                    // a death ends the walk, except where the family walks on

  function prepare(round) {
    const g = round.goal, m = round.runners.map(r => r.m.map(v => v / round.scale)), end = round.end;
    R = { ...round, end };
    if (g === 'joy') {                                                                             // against the average of those still walking: the race is in the differences
      const dead = round.runners.map(r => (r.ev.find(e => e[1] === 'die') || [Infinity])[0]);
      const mean = Array.from({ length: end + 1 }, (_, k) => { const on = m.filter((_, i) => dead[i] > k); return on.reduce((a, r) => a + r[k], 0) / on.length; });
      R.show = m.map(r => r.map((v, k) => v - mean[k]));
    } else R.show = m;
    R.lift = g === 'gold' ? v => log(max(v, 5)) : g === 'line' ? v => sqrt(max(0, v)) : v => v;
    const all = R.show.flatMap((r, i) => r.filter((_, k) => k <= outAt(i)).map(R.lift)); R.lo = min(...all); R.hi = max(...all);
    if (g === 'climb') { R.zero = 0; }
    if (g === 'joy') R.zero = 0;
    const T0 = { gold: [25, 50, 100, 200, 400, 800, 1600].map(v => [v, `${v}`]), climb: [-60, -40, -20, 0, 20, 40, 60, 80].map(v => [v, v > 0 ? `+${v}` : `${v}`]),
      line: [1, 2, 4, 6, 9, 12, 16].map(v => [v, `${v}`]), joy: [-20, -10, -6, -4, -3, -2, -1, 0, 1, 2, 3, 4, 6, 10].map(v => [v, v > 0 ? `+${v}` : `${v}`]) }[g];
    R.ticks = T0.filter(([v]) => R.lift(v) >= R.lo - 0.02 * (R.hi - R.lo) && R.lift(v) <= R.hi + 0.02 * (R.hi - R.lo));
    R.deaths = round.runners.map((_, i) => deathOf(i));
    R.lane = i => g === 'line' ? (i - 3.5) * 1.5 : 0;                                               // equal families would stand on each other
    R.t = 0; ground = null; tags = []; bits = []; cam = 0;
  }

  /* ---------------- the frame ---------------- */
  function draw(st, dt) {
    const c = st.ctx, v = st.view; toy.sea(c, 0, 0, st.t, v);
    const L = layout(), now = `${mode === 'race' ? 'r' : 'i'}|${v.x1.toFixed(1)}|${v.y1.toFixed(1)}|${s.scale.toFixed(2)}|${inset}|${R && mode === 'race' ? R.key : ''}`;
    if (mode === 'race' && R) {
      if (now !== key || !ground) { buildGround(L); key = now; }
      race(c, st, dt, L);
    } else idle(c, st, v);
    for (const b of bits) { b.t += dt; b.x += b.vx * dt; b.y += b.vy * dt; b.vy += 60 * dt; c.save(); c.translate(b.x, b.y); c.rotate(b.t * b.spin); c.fillStyle = b.color; c.globalAlpha = clamp(3 - b.t); c.fillRect(-1, -0.6, 2, 1.2); c.restore(); }
    bits = bits.filter(b => b.t < 3);
  }

  /** The cover, the draft and the podium: a round island where the race will be. */
  function idle(c, st, v) {
    const W = v.x1, H = v.y1, tall = H > W, cx = W / 2, rx = min(W * 0.44, 170), ry = min(rx * 0.56, H * 0.36), cy = mode === 'podium' ? (tall ? H * 0.2 : H * 0.6) : H * (tall ? 0.76 : 0.72);
    if (mode === 'podium') return podium(c, st, v, tall);
    const g = toy.land(c, cx, cy, rx, ry, { t: st.t });
    const pts = Array.from({ length: 41 }, (_, i) => { const f = i / 40; return [cx - g.rx * 0.78 + f * g.rx * 1.5, cy + g.ry * (0.42 - 0.62 * f - 0.2 * sin(f * 7 + 0.5))]; });
    c.save(); c.lineCap = c.lineJoin = 'round'; c.strokeStyle = toy.mix(T.grass, T.sand, 0.9); c.lineWidth = 6; c.beginPath(); pts.forEach((p, i) => c[i ? 'lineTo' : 'moveTo'](...p)); c.stroke(); c.restore();
    const [fx, fy] = pts[40]; toy.flag(c, fx + 3, fy + 1, T.coral, { k: 1.8, t: st.t });
    toy.home(c, cx - g.rx * 0.3, cy - g.ry * 0.42, 1, { smoke: true, t: st.t }); toy.home(c, cx + g.rx * 0.18, cy + g.ry * 0.6, 3, { smoke: true, t: st.t + 1 }); toy.home(c, cx + g.rx * 0.42, cy - g.ry * 0.62, 4, { smoke: true, t: st.t + 2 });
    [[-.72, -.3], [-.55, .62], [-.1, -.76], [.62, .5], [.84, .02], [-.86, .12], [-.12, .84]].forEach(([a, b], i) => toy.tree(c, cx + a * g.rx, cy + b * g.ry, 1.4 + (i % 3) * 0.25, toy.bob(st.t, i, 0.4, 5)));
    for (let i = 0; i < 8; i++) {                                                                  // eight hikers on the trail, growing up as they walk
      const f = (max(0, st.t) * 0.028 + i / 8) % 1, u = f * 40, a = floor(u), p = [lerp(pts[a][0], pts[min(40, a + 1)][0], u - a), lerp(pts[a][1], pts[min(40, a + 1)][1], u - a)];
      toy.peg(c, p[0], p[1] + 1, { fam: i, sex: i % 2, k: 1.1 + 0.7 * min(1, f * 3), old: f > 0.85, lift: st.reduced ? 0 : toy.hop(st.t * 0.7, i, 1.1) });
    }
  }

  function podium(c, st, v, tall) {
    const P = R.podium, W = tall ? v.x1 : v.x1 - (P.panel / s.at.k), y = tall ? (P.head / s.at.k) : v.y1 * 0.6, rx = min(W * 0.47, 185), k = tall ? rx / 78 : min(1.25, rx / 120);
    const g = toy.land(c, W / 2, y, rx, min(rx * 0.5, v.y1 * 0.3), { t: st.t, seed: 2.1 });
    [[-.8, -.4], [.8, -.42], [-.93, .1], [.93, .1], [-.4, -.82], [.42, -.82]].forEach(([a, b], i) => toy.tree(c, g.cx + a * g.rx, g.cy + b * g.ry, 1.2 * k + (i % 3) * 0.2, toy.bob(st.t, i, 0.4, 5)));
    P.t += st.reduced ? 9 : dtOf(st);
    const step = g.rx * 1.7 / 8;
    for (let p = 7; p >= 0; p--) {                                                                 // the last comes first, the winner at the end
      const i = R.order[p], at = clamp((P.t - (7 - p) * 0.32) / 0.45), pts = R.points[R.place[i]], h = (6 + pts * (tall ? 2.4 : 4)) * k * at, x = g.cx - g.rx * 0.85 + step * (p + 0.5), yy = g.cy + g.ry * 0.3;
      if (at <= 0) continue;
      const side = front.you.includes(i) ? T.coral : front.stat.includes(i) ? T.sky : null;
      toy.post(c, x, yy, h, { w: min(13 * k, step * 0.86) });
      const gone = R.deaths[i] <= R.end, hop = at < 1 ? 6 * sin(at * PI) : (R.place[i] === 0 && !st.reduced ? toy.hop(st.t * 0.5, 0, 2) : 0);
      if (gone) toy.grave(c, x, yy - h, 1.5 * k, { bloom: R.runners[i].ev.some(e => e[1] === 'child') ? 1 : 0 });
      else toy.peg(c, x, yy - h, { fam: i, sex: R.runners[i].girl ? 1 : 0, k: 1.75 * k, old: R.end > 60, lift: hop });
      if (side) toy.flag(c, x + 2.2 * k, yy - h - (gone ? 1 : 3) * k - hop, side, { k: 0.85 * k, t: st.t, phase: i });
      const n = R.runners[i].n; toy.nameTag(c, n, x, yy + (tall ? 5 : 6.4) * k + (p % 2 && step < 26 ? 5.6 : 0), tall ? 4 : 3.7 * k);
      if (at >= 1) toy.label(c, `${pts * (R.doubles[i] || 1)}`, x, yy - h + 6.4 * k, { size: (h < 8 * k ? 3.6 : 5) * k, weight: 600, color: T.ink, align: 'center' });
      if (R.doubles[i] && at >= 1) toy.label(c, '×2', x, yy - h - 15 * k, { size: 4.4 * k, weight: 600, color: T.coralLip, align: 'center' });
    }
    if (!P.burst && P.t > 2.8) { P.burst = true; if (P.won) burst(g.cx - g.rx * 0.75, g.cy - 30); }
  }
  let lastT = performance.now(); const dtOf = () => { const n = performance.now(), d = min(0.05, (n - lastT) / 1000); lastT = n; return d; };

  function burst(x, y, n = 60) { if (s.reduced) return; for (let i = 0; i < n; i++) bits.push({ x, y, vx: (Math.random() - 0.5) * 120, vy: -50 - Math.random() * 60, t: 0, spin: 4 + Math.random() * 6, color: T.fam[i % 8] }); }

  function race(c, st, dt, L) {
    const t = R.t, moving = R.moving && !st.reduced, want = L.narrow ? clamp(xOf(t, L) - L.wide * 0.52, 0, L.x1 - L.W + 4) : 0;
    cam = st.reduced ? want : lerp(cam, want, min(1, dt * 5));
    c.save(); c.translate(-cam, 0); c.drawImage(ground.cv, 0, 0, ground.w, ground.h);
    for (const tr of ground.trees) {                                                               // trees shake when the hand passes
      const m = st.mouse; if (m && hypot(m.x + cam - tr.x, (m.y - tr.y + 4) * 1.2) < 6) tr.shake = 1; tr.shake = max(0, tr.shake - dt * 1.4);
      toy.tree(c, tr.x, tr.y, tr.k, toy.bob(st.t, tr.x, 0.35, 5) + sin(st.t * 26) * tr.shake * 1.2);
    }
    const pts = R.show.map((m, i) => {
      const u = min(t, outAt(i)), a = [];
      for (let k = 0; k <= floor(u); k++) a.push([xOf(k, L), yOf(m[min(k, m.length - 1)], L) + R.lane(i)]);
      a.push([xOf(u, L), yOf(value(i, u), L) + R.lane(i)]); return a;
    });
    const team = i => front.you.includes(i) ? 2 : front.stat.includes(i) ? 1 : 0;
    const byTeam = [...pts.keys()].sort((a, b) => team(a) - team(b));
    c.lineCap = c.lineJoin = 'round';
    const line = p => { c.beginPath(); p.forEach((q, j) => c[j ? 'lineTo' : 'moveTo'](q[0], q[1])); c.stroke(); };
    c.strokeStyle = toy.mix(T.grass, T.sand, 0.8); c.lineWidth = 4.2; for (const i of byTeam) line(pts[i]);                // the paths worn into the grass
    for (const i of byTeam) { c.save(); const q = team(i); c.globalAlpha = q ? 1 : 0.55; c.strokeStyle = toy.shade(T.fam[i], 0.88); c.lineWidth = q === 2 ? 2 : q ? 1.4 : 0.9; if (q < 2) c.setLineDash(q ? [3, 2] : [1, 2]); line(pts[i]); c.restore(); }
    for (const [v, text] of marks(L)) { const y = yOf(v, L), x = L.narrow ? cam + 13 : L.px0 - 10; c.font = `600 3.8px ${T.font}`; const w = c.measureText(text).width + 4; toy.card(c, x - w / 2, y - 3, w, 5.6, { r: 1.2, lipH: 0.6, fill: T.woodLight, lip: T.wood }); toy.label(c, text, x, y + 1.2, { size: 3.8, weight: 600, color: T.ink, align: 'center' }); }

    { const x = L.narrow ? cam + 7 : L.px0 - 15, y = L.py0 - 8; c.font = `500 3.7px ${T.font}`; const w = c.measureText(R.unit).width + 4; toy.card(c, x, y - 4, w, 5.8, { r: 1.2, lipH: 0.6, fill: T.woodLight, lip: T.wood }); toy.label(c, R.unit, x + 2, y + 0.1, { size: 3.7, color: T.ink }); }

    const heads = byTeam.map(i => { const p = pts[i][pts[i].length - 1]; return { i, x: p[0], y: p[1] }; }).sort((a, b) => a.y - b.y);
    const lead = R.leader;
    for (const h of heads) {
      const { i } = h, r = R.runners[i], q = team(i), dead = t >= R.deaths[i], grown = min(1, t / 18), k = (0.95 + 0.65 * grown) * (q ? 1.12 : 0.92);
      if (dead) { const u = R.deaths[i], gx = xOf(u, L), gy = yOf(value(i, u), L) + R.lane(i); toy.grave(c, gx, gy + 1, 1.15, { bloom: r.ev.some(e => e[1] === 'child') ? 1 : 0 }); if (R.goal !== 'line') continue; }
      if (q) r.ev.filter(e => e[1] === 'child' && t > e[0] && t - e[0] < 18).slice(-3).forEach((e, j) => {        // their children walk behind, on the same path
        const u = max(0, t - (4.4 + 3.2 * j) / (L.px1 - L.px0) * R.end); toy.peg(c, xOf(u, L), yOf(value(i, u), L) + R.lane(i) + 1.6, { fam: i, k: 0.75 + 0.5 * (t - e[0]) / 18, child: true, sex: j % 2, lift: moving ? toy.hop(st.t, j + i, 0.8) : 0 }); });
      const lift = moving ? toy.hop(st.t * 0.9, i * 1.7, 1.3) : 0;
      if (q === 2) toy.ring(c, h.x, h.y + 0.4, 4.2, { ry: 1.8, selected: true, width: 0.7 });
      toy.peg(c, h.x, h.y + 1, { fam: i, sex: r.girl ? 1 : 0, k: dead ? 1 : k, child: dead, old: !dead && t >= 60, lift });    // after a death, the children carry the line on
      if (q) toy.flag(c, h.x + 1.6 * k, h.y - 2.6 * k - lift, q === 2 ? T.coral : T.sky, { k: 0.72, t: st.t, phase: i });
      if (i === lead && t > 1) crown(c, h.x, h.y - 9.6 * k * (dead ? 0.7 : 1) - lift, 1.1);
    }
    /* names, pushed apart so that all can be read */
    let y0 = -1e9; const size = L.narrow ? 4.4 : 4, floorY = L.y1 - 18, gap = clamp((floorY - L.y0 - 14) / 7, size + 2.1, size + 2.6);      // above the posts of the ages
    const live = heads.filter(h => !(t >= outAt(h.i))).map(h => ({ ...h, ly: h.y - 1 }));
    if (R.goal === 'line') live.sort((a, b) => (R.rank[a.i] < 0) - (R.rank[b.i] < 0) || R.rank[a.i] - R.rank[b.i]);
    for (const h of live) { h.ly = max(h.ly, y0 + gap); y0 = h.ly; }
    if (y0 > floorY) for (let j = live.length - 1, lim = floorY; j >= 0 && live[j].ly > lim; j--) { live[j].ly = lim; lim -= gap; }
    for (const h of live) {
      const q = team(h.i), text = `${R.rank[h.i] < 0 ? '' : `${R.rank[h.i] + 1} `}${R.runners[h.i].n}${R.doubles[h.i] ? ' ×2' : ''}`, pts = R.rank[h.i] < 0 ? 0 : (R.points[R.rank[h.i]] || 0) * (R.doubles[h.i] || 1); c.font = `600 ${size}px ${T.font}`; const w = c.measureText(text).width + 4, pay = pts ? `${pts} pt${pts > 1 ? 's' : ''}` : '', x = h.x + 7;
      c.save(); c.globalAlpha = q ? 1 : 0.75; toy.card(c, x, h.ly - size + 0.4, w, size + 1.9, { r: 1.5, lipH: 0.8, lip: q === 2 ? T.coral : q ? T.sky : T.lip }); toy.label(c, text, x + 2, h.ly + 0.9, { size, weight: 600, color: q ? T.ink : T.inkSoft });
      if (pay) { c.font = `600 ${size * 0.86}px ${T.font}`; const pw = c.measureText(pay).width + 3; toy.card(c, x + w + 0.8, h.ly - size + 0.7, pw, size + 1.2, { r: 1.5, lipH: 0.7, fill: T.woodLight, lip: T.wood }); toy.label(c, pay, x + w + 2.3, h.ly + 0.7, { size: size * 0.86, weight: 600, color: T.ink }); }      // what this rank pays
      c.restore();
    }
    tags.forEach(g => { g.f += dt / 1.7; }); tags = tags.filter(g => g.f < 1);
    const put = [];                                                                                // left of the names, right of the scale, never two on each other
    for (const g of tags) {
      c.font = `600 3.4px ${T.font}`; const w = (g.text ? c.measureText(g.text).width : 0) + 4, x = max((L.narrow ? cam + 20 : L.px0 - 2) + w / 2, min(xOf(g.at, L), xOf(t, L) + 5 - w / 2));
      let y = max(L.y0 + 24, yOf(value(g.i, g.at), L) - 9);
      for (let n = 0; n < 4; n++) { const hit = put.find(q => abs(q.x - x) < (q.w + w) / 2 && abs(q.y - y) < 10); if (!hit) break; y = hit.y - 10 >= L.y0 + 14 ? hit.y - 10 : hit.y + 10; }
      put.push({ x, y, w }); toy.wordTag(c, x, y, g.text, g.f, g.kind);
    }
    c.restore();
  }

  /* ---------------- what the game asks of it ---------------- */
  return {
    stage: s,
    show(m) { mode = m; key = ''; lastT = performance.now(); },
    start(round) { prepare(round); },
    set(o) { Object.assign(R, o); },
    /** At a stop the words over the path go: the cards say it all. */
    clearTags() { tags = []; },
    teams(you, stat) { front = { you, stat }; },
    get t() { return R.t; }, set t(v) { R.t = v; },
    reduced: s.reduced,
    pop(i, e) { const text = tag(e); if (tags.length > 2) tags.shift(); if (text || e[1] === 'child') tags.push({ i, at: min(e[0], R.end), text, f: 0, kind: { wed: 'heart', child: 'heart', grand: 'heart', inherit: 'coin' }[e[1]] }); },
    /** A word over a runner's path at age `at`: a jump or a crash. */
    note(i, at, text) { if (tags.length > 2) tags.shift(); tags.push({ i, at: min(at, R.end), text, f: 0, kind: 'coin' }); },
    /** Pixels of the window covered from below: the island moves up into what is left. */
    inset(px) { inset = Math.round(px); },
    podium(o) { R.podium = { t: 0, ...o }; mode = 'podium'; lastT = performance.now(); },
    podiumDone: () => R.podium.t > 2.8, hurry() { R.podium.t = 9; },
    cheer(i) { const L = layout(); burst(xOf(R.t, L) - cam, yOf(value(i, R.t), L), 70); },
  };
}
