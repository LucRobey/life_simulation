// Wooden World drawing kit: the only place where pegs, houses, islands and boards are drawn.
// Rules: app/DESIGN.md §4-7. Colors come from tokens.css through tokens(), never as literals here.
// Every function draws in LOGICAL units (stage is 320 x 200); stage() handles real pixels.

const NAMES = ['paper', 'paper-2', 'card', 'card-2', 'lip', 'ink', 'ink-soft', 'ink-muted', 'label',
  'coral', 'coral-lip', 'sky', 'sky-wash', 'danger', 'danger-wash', 'on-accent',
  'sea-top', 'sea-bottom', 'sea', 'sea-deep', 'foam', 'grass', 'grass-2', 'grass-3', 'sand',
  'earth', 'earth-dark', 'leaf', 'leaf-light', 'trunk', 'wood-light', 'wood', 'wood-dark',
  'wall', 'wall-shade', 'roof', 'roof-shade', 'stone', 'stone-shade', 'hair-old',
  'money', 'food', 'love', 'school', 'work', 'gene', 'sun', 'window-lit', 'shadow-rgb', 'sea-shadow-rgb', 'highlight-rgb', 'font'];
let T = null;

/** All design tokens as a plain object: tokens().coral, tokens().fam[0..7], tokens().happy[0..4]. */
export function tokens() {
  if (T) return T;
  const cs = getComputedStyle(document.documentElement);
  const get = n => cs.getPropertyValue('--' + n).trim();
  T = {};
  for (const n of NAMES) T[n.replace(/-(\w)/g, (_, c) => c.toUpperCase())] = get(n);
  T.fam = [1, 2, 3, 4, 5, 6, 7, 8].map(i => get('fam-' + i));
  T.happy = [1, 2, 3, 4, 5].map(i => get('happy-' + i));
  return T;
}

/* ---------------- color helpers ---------------- */
function rgbOf(hex) { const n = parseInt(hex.replace('#', ''), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
/** Darken (k < 1) or lighten (k > 1) a token color. Light from the top-left: left face 0.86, right face 0.74. */
export function shade(hex, k) { const [r, g, b] = rgbOf(hex).map(v => Math.min(255, Math.round(v * k))); return `rgb(${r},${g},${b})`; }
/** A "r,g,b" token (shadow-rgb...) at a given alpha. */
export function alpha(triplet, a) { return `rgba(${triplet},${a})`; }
/** Happiness 0..1 -> one of the five happiness tokens. */
export function happyColor(h) { const t = tokens(); return t.happy[Math.max(0, Math.min(4, Math.floor(h * 5)))]; }
export function famColor(i) { const t = tokens(); return t.fam[((i % 8) + 8) % 8]; }
/** The six topics of the notions (DESIGN.md §2.4b): each colours its sign posts, sheet edges and chips. */
export const TOPICS = { money: 'money', body: 'food', mind: 'happy-4', family: 'love', learning: 'school', genes: 'gene' };
/** Colour of a topic ('money', 'body', 'mind', 'family', 'learning', 'genes'). */
export function topicColor(topic) {
  const t = tokens(), tok = TOPICS[topic];
  if (!tok) return t.label;
  return tok.startsWith('happy-') ? t.happy[+tok.slice(6) - 1] : t[tok];
}

/* ---------------- motion ---------------- */
export const lerp = (a, b, t) => a + (b - a) * t;
/** Idle bob: +-amp logical px, period in seconds, phase per object. */
export function bob(t, phase = 0, amp = 0.8, period = 4) { return Math.sin((t / period) * 2 * Math.PI + phase) * amp; }
/** Wake hop (pattern B): 0..amp, a quick bounce. */
export function hop(t, phase = 0, amp = 1.6) { return Math.abs(Math.sin(t * 9 + phase)) * amp; }
/** A wooden spring: set .target, call .step(dt), read .v. Overshoots a little, like wood. */
export function spring(v = 0, stiffness = 170, damping = 14) {
  return { v, vel: 0, target: v, step(dt) { const a = stiffness * (this.target - this.v) - damping * this.vel; this.vel += a * dt; this.v += this.vel * dt; return this.v; } };
}

/* ---------------- the stage ---------------- */
/**
 * stage(canvas, {w, h, onFrame(s, dt), onClick(s)}) -> s
 * s.ctx is already scaled to logical units. s.mouse = {x, y, cx, cy} in logical units (cx, cy = client px) or null.
 * s.t = seconds of idle time (frozen when the user prefers reduced motion), s.reduced, s.W, s.H.
 * The backing store follows the canvas's layout size (not its on-screen size, which a zoom
 * transform changes for a moment), and is measured again whenever an animation or transition of
 * an ancestor ends (a room zooming in). s.remeasure() forces it.
 * One requestAnimationFrame loop, paused when off-screen or the tab is hidden.
 */
export function stage(canvas, opts = {}) {
  const W = opts.w || 320, H = opts.h || 200, ctx = canvas.getContext('2d');
  const s = { ctx, W, H, mouse: null, t: 0, f: 0, scale: 1, visible: true,
    reduced: matchMedia('(prefers-reduced-motion: reduce)').matches };
  const resize = () => { const d = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;                                   // hidden: keep the last size
    const cw = Math.round(w * d), ch = Math.round(h * d);
    if (cw !== canvas.width || ch !== canvas.height) { canvas.width = cw; canvas.height = ch; }
    s.scale = canvas.width / W; };
  s.remeasure = resize;
  new ResizeObserver(resize).observe(canvas); resize();
  const after = e => { if (e.target.contains && e.target.contains(canvas)) resize(); };
  document.addEventListener('animationend', after); document.addEventListener('transitionend', after);
  canvas.addEventListener('pointermove', e => { const r = canvas.getBoundingClientRect();
    s.mouse = { x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H, cx: e.clientX, cy: e.clientY }; });
  canvas.addEventListener('pointerleave', () => { s.mouse = null; });
  canvas.addEventListener('click', () => opts.onClick && opts.onClick(s));
  new IntersectionObserver(es => { s.visible = es[0].isIntersecting; }).observe(canvas);
  let last = performance.now();
  const loop = now => {
    requestAnimationFrame(loop);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!s.visible || document.hidden) return;
    if (!s.reduced) s.t += dt;
    s.f++;
    ctx.setTransform(s.scale, 0, 0, s.scale, 0, 0);
    opts.onFrame && opts.onFrame(s, dt);
  };
  requestAnimationFrame(loop);
  return s;
}

/* ---------------- primitives ---------------- */
export function ellipse(ctx, x, y, rx, ry, fill) { ctx.fillStyle = fill; ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, 7); ctx.fill(); }
export function shadow(ctx, x, y, rx, ry, a = 0.18) { ellipse(ctx, x, y, rx, ry, alpha(tokens().shadowRgb, a)); }
function poly(ctx, pts, fill) { ctx.fillStyle = fill; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (const p of pts.slice(1)) ctx.lineTo(p[0], p[1]); ctx.closePath(); ctx.fill(); }

/** Text on a canvas, in Fredoka. size in logical px (4 logical = 12 real px on a 960-wide stage). */
export function label(ctx, text, x, y, o = {}) {
  const t = tokens();
  ctx.font = `${o.weight || 500} ${o.size || 4}px ${t.font}`; ctx.fillStyle = o.color || t.inkSoft;
  ctx.textAlign = o.align || 'left'; ctx.fillText(text, x, y); ctx.textAlign = 'left';
}

/** A raised wooden card or board (with its lip). Charts live on boards (DESIGN.md §5). */
export function card(ctx, x, y, w, h, o = {}) {
  const t = tokens(), r = o.r ?? 4;
  ctx.fillStyle = o.lip || t.lip; ctx.beginPath(); ctx.roundRect(x, y + (o.lipH ?? 1.4), w, h, r); ctx.fill();
  ctx.fillStyle = o.fill || t.card; ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill();
}
export function board(ctx, x, y, w, h, o = {}) {
  card(ctx, x, y, w, h, Object.assign({ r: 8, lipH: 2 }, o));
  if (o.title) label(ctx, o.title, x + 6, y + 8, { size: 4, weight: 600, color: tokens().inkSoft });
}

/**
 * A person: a wooden peg. o = {fam, sex (0 man, 1 woman), child, old, k (scale), lift, dim}.
 * x, y = where the peg stands (its feet).
 */
export function peg(ctx, x, y, o = {}) {
  const t = tokens(), k = (o.child ? 0.62 : 1) * (o.k || 1), col = o.color || famColor(o.fam || 0);
  ctx.save(); if (o.dim) ctx.globalAlpha = 0.35;
  shadow(ctx, x + 0.3, y, 1.8 * k, 0.8 * k, 0.2 - (o.lift || 0) * 0.02);
  y -= o.lift || 0;
  const bw = (o.sex ? 1.6 : 1.2) * k, tw = 1 * k, bh = 3.8 * k;
  poly(ctx, [[x - bw, y], [x - tw, y - bh], [x + tw, y - bh], [x + bw, y]], col);
  poly(ctx, [[x + 0.15, y], [x + 0.15, y - bh], [x + tw, y - bh], [x + bw, y]], shade(col, 0.82));
  ellipse(ctx, x, y - bh - 1.3 * k, 1.4 * k, 1.4 * k, o.old ? t.hairOld : t.woodLight);
  ellipse(ctx, x - 0.45 * k, y - bh - 1.8 * k, 0.45 * k, 0.45 * k, alpha(t.highlightRgb, 0.6));
  ctx.restore();
}

/** A house: size 0 hut, 1 house, 2 manor. (x, y) = front-bottom corner. */
export function house(ctx, x, y, size = 1) {
  const t = tokens(), w = [2.2, 3, 3.8][size], h = [2.2, 3, 3.6][size];
  shadow(ctx, x + 1, y - 0.6, w * 1.4, w * 0.6, 0.15);
  const fB = [x, y], lB = [x - w, y - w / 2], rB = [x + w, y - w / 2], fT = [x, y - h], lT = [x - w, y - w / 2 - h], rT = [x + w, y - w / 2 - h], ap = [x, y - w / 2 - h - w * 0.9];
  poly(ctx, [lB, fB, fT, lT], t.wall); poly(ctx, [fB, rB, rT, fT], t.wallShade);
  poly(ctx, [lT, fT, ap], t.roof); poly(ctx, [fT, rT, ap], t.roofShade);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - w * 0.6, y - w * 0.5 - h * 0.15, w * 0.3, h * 0.5);
}

/** A round tree. sway (radians-ish) comes from bob() for idle motion. */
export function tree(ctx, x, y, k = 1, sway = 0) {
  const t = tokens();
  shadow(ctx, x + 0.8, y, 2.6 * k, 1.1 * k, 0.16);
  ctx.fillStyle = t.trunk; ctx.fillRect(x - 0.5, y - 3 * k, 1, 3 * k);
  ellipse(ctx, x + sway, y - 4.6 * k, 2.4 * k, 2.4 * k, t.leaf);
  ellipse(ctx, x - 0.6 + sway, y - 5.2 * k, 1.4 * k, 1.4 * k, t.leafLight);
}

/** A grave (a death). Graves stack: pass the stack index as `n` to pile them up. */
export function grave(ctx, x, y, k = 1) {
  const t = tokens();
  ctx.fillStyle = t.stone; ctx.beginPath(); ctx.roundRect(x - 1.6 * k, y - 3.8 * k, 3.2 * k, 3.8 * k, [1.6 * k, 1.6 * k, 0, 0]); ctx.fill();
  ctx.fillStyle = t.stoneShade; ctx.fillRect(x - 1.6 * k, y - 0.6 * k, 3.2 * k, 0.6 * k);
}

/** A heart (love, a birth). */
export function heart(ctx, x, y, k = 1, color) {
  ctx.fillStyle = color || tokens().love; ctx.beginPath();
  ctx.moveTo(x, y + 1.6 * k); ctx.bezierCurveTo(x - 2.4 * k, y, x - 1.4 * k, y - 1.8 * k, x, y - 0.6 * k);
  ctx.bezierCurveTo(x + 1.4 * k, y - 1.8 * k, x + 2.4 * k, y, x, y + 1.6 * k); ctx.fill();
}

/** The sea background with drifting wave marks (idle motion). */
export function sea(ctx, W, H, time = 0) {
  const t = tokens(), g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, t.seaTop); g.addColorStop(1, t.seaBottom); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = alpha(t.highlightRgb, 0.55); ctx.lineWidth = 0.5; ctx.lineCap = 'round';
  for (let j = 0; j < Math.ceil(H / 14); j++) for (let i = 0; i < Math.ceil(W / 36); i++) {
    const x = ((i * 38 + j * 17 + time * 3) % (W + 20)) - 10, y = 8 + j * 14 + Math.sin(i + j) * 3;
    ctx.beginPath(); ctx.arc(x, y, 3, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke();
  }
}

/**
 * A world as a floating island token. o = {lift, ring: null | 'hover' | 'select', side}.
 * Returns {cx, cy, rx, ry}: the grass top, to place houses, trees and pegs on it.
 */
export function island(ctx, cx, cy, r, o = {}) {
  const t = tokens(), lift = o.lift || 0, side = o.side ?? 6, ry = r * 0.55, y = cy - lift;
  ellipse(ctx, cx + 2, cy + side + 5, r * 1.02, ry * 1.02, alpha(t.seaShadowRgb, 0.16 + lift * 0.015));
  ctx.fillStyle = t.earth; ctx.fillRect(cx - r, y, 2 * r, side); ellipse(ctx, cx, y + side, r, ry, t.earth);
  ctx.fillStyle = t.sand; ctx.fillRect(cx - r, y, 2 * r, side * 0.55); ellipse(ctx, cx, y + side * 0.55, r, ry, t.sand);
  ellipse(ctx, cx, y, r, ry, t.sand); ellipse(ctx, cx, y - 0.4, r * 0.86, ry * 0.84, t.grass);
  ellipse(ctx, cx - r * 0.2, y - ry * 0.25, r * 0.4, ry * 0.3, alpha(t.highlightRgb, 0.18));
  if (o.ring) {
    ctx.strokeStyle = o.ring === 'select' ? t.card : t.wallShade; ctx.lineWidth = 0.9;
    ctx.setLineDash(o.ring === 'select' ? [] : [2, 1.5]); ctx.beginPath(); ctx.ellipse(cx, y, r + 2.5, ry + 2, 0, 0, 7); ctx.stroke(); ctx.setLineDash([]);
  }
  return { cx, cy: y, rx: r * 0.86, ry: ry * 0.84 };
}

/** A little flag: marks a selected thing (color is never the only code). */
export function flag(ctx, x, y, color) {
  const t = tokens(); ctx.fillStyle = t.woodDark; ctx.fillRect(x, y - 10, 0.6, 10);
  poly(ctx, [[x + 0.6, y - 10], [x + 6, y - 8], [x + 0.6, y - 6]], color || t.coral);
}

/* ---------------- isometric ---------------- */
/** Project grid coords to logical screen coords. o = {ox, oy, tw, th}. */
export function iso(gx, gy, e = 0, o = { ox: 160, oy: 40, tw: 20, th: 10 }) {
  return [o.ox + (gx - gy) * o.tw / 2, o.oy + (gx + gy) * o.th / 2 - e];
}

/* ---------------- God's hand helpers (DESIGN.md §7) ---------------- */
/** Pattern F, attention: nudge a point (p.x, p.y) toward the mouse within radius. */
export function attend(p, mouse, radius = 130 / 3, strength = 0.25) {
  if (!mouse) return; const dx = mouse.x - p.x, dy = mouse.y - p.y, d = Math.hypot(dx, dy);
  if (d < radius && d > 2) { p.x += dx / d * strength * (1 - d / radius); p.y += dy / d * strength * (1 - d / radius); }
}
/** Is the mouse over an ellipse? */
export function inEllipse(m, cx, cy, rx, ry) { if (!m) return false; const dx = (m.x - cx) / rx, dy = (m.y - cy) / ry; return dx * dx + dy * dy <= 1; }
/** Pattern H: place a .tip element near the cursor, or hide it with html = null. */
export function tip(el, mouse, html) {
  if (!html || !mouse) { el.style.display = 'none'; return; }
  el.style.display = 'block'; el.style.left = mouse.cx + 16 + 'px'; el.style.top = mouse.cy + 12 + 'px';
  if (el.innerHTML !== html) el.innerHTML = html;
}
