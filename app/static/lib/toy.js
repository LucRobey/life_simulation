// Wooden World drawing kit: the only place where pegs, houses, islands and boards are drawn.
// Rules: app/DESIGN.md §4-7. Colors come from tokens.css through tokens(), never as literals here.
// Every function draws in LOGICAL units (stage is 320 x 200); stage() handles real pixels.

const NAMES = ['paper', 'paper-2', 'card', 'card-2', 'lip', 'ink', 'ink-soft', 'ink-muted', 'label',
  'coral', 'coral-lip', 'sky', 'sky-wash', 'danger', 'danger-wash', 'on-accent',
  'sea-top', 'sea-bottom', 'sea', 'sea-deep', 'foam', 'grass', 'grass-2', 'grass-3', 'sand',
  'earth', 'earth-dark', 'leaf', 'leaf-light', 'trunk', 'wood-light', 'wood', 'wood-dark',
  'leaf-autumn', 'wall', 'wall-shade', 'roof', 'roof-shade', 'stone', 'stone-shade', 'hair-old',
  'money', 'food', 'love', 'school', 'work', 'gene', 'sun', 'smoke', 'window-lit', 'sky-night', 'firefly', 'shadow-rgb', 'sea-shadow-rgb', 'highlight-rgb', 'font', 'ramp-light', 'ramp-dark'];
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
/** Two token colours mixed: f = 0 the first, 1 the second. */
export function mix(a, b, f) { const A = rgbOf(a), B = rgbOf(b), g = Math.max(0, Math.min(1, f)); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * g).toString(16).padStart(2, '0')).join(''); }
/** A "r,g,b" token (shadow-rgb...) at a given alpha. */
export function alpha(triplet, a) { return `rgba(${triplet},${a})`; }
/* the range of H the five happiness colours share: config/app.yaml `look.happiness`, given by the server
   (setHappyRange); the same numbers here, for the pages without a server (tests/test_app_kit.py compares them) */
let HAPPY = [0.4, 0.95];
export function setHappyRange(range) { if (range && range[1] > range[0]) HAPPY = range; }
/** The four values of H where the colour changes (for a legend). */
export function happyCuts() { return [1, 2, 3, 4].map(k => +(HAPPY[0] + (HAPPY[1] - HAPPY[0]) * k / 5).toFixed(2)); }
/** Happiness H -> one of the five happiness tokens, equal steps over the range (below it the first, above it the last). */
export function happyColor(h) { const t = tokens(); return t.happy[Math.max(0, Math.min(4, Math.floor((h - HAPPY[0]) / (HAPPY[1] - HAPPY[0]) * 5 + 1e-9)))]; }
export function famColor(i) { const t = tokens(); return t.fam[((i % 8) + 8) % 8]; }
/** The six topics of the notions (DESIGN.md §2.4b): each colours its sign posts, sheet edges and chips. */
export const TOPICS = { money: 'money', body: 'food', mind: 'happy-4', family: 'love', learning: 'school', genes: 'gene' };
/** Colour of a topic ('money', 'body', 'mind', 'family', 'learning', 'genes'). */
export function topicColor(topic) {
  const t = tokens(), tok = TOPICS[topic];
  if (!tok) return t.label;
  return tok.startsWith('happy-') ? t.happy[+tok.slice(6) - 1] : t[tok];
}

/** Ordered group k of n (k = 1 the lowest) as a ramp of one colour, light -> dark (DESIGN.md §2.4c).
 *  color = a token value ('#…') or a topic name. Light end: the colour over --card at --ramp-light;
 *  dark end: the colour mixed toward --ink by --ramp-dark. */
export function rampColor(color, k, n) {
  const t = tokens(), base = color && color[0] === '#' ? color : topicColor(color);
  const mix = (a, b, f) => { const A = rgbOf(a), B = rgbOf(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * f)).join(',')})`; };
  const f = n > 1 ? (k - 1) / (n - 1) : 0.5, light = parseFloat(t.rampLight) || 0.45, dark = parseFloat(t.rampDark) || 0.45;
  if (f <= 0.5) return mix(t.card, base, light + (1 - light) * f * 2);
  return mix(base, t.ink, dark * (f - 0.5) * 2);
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
 * opts.frame(s, dt) -> {x, y, k} puts the W x H frame somewhere in a larger canvas: its corner at
 * (x, y) CSS px, k CSS px per logical unit (the full window, M19). s.view = {x0, y0, x1, y1}: what the
 * canvas shows, in logical units (the frame itself without opts.frame). opts.still() = true keeps the
 * last picture (a room is open over the stage).
 */
export function stage(canvas, opts = {}) {
  const W = opts.w || 320, H = opts.h || 200, ctx = canvas.getContext('2d');
  const s = { ctx, W, H, mouse: null, t: 0, f: 0, scale: 1, visible: true,
    at: { x: 0, y: 0, k: 1 }, view: { x0: 0, y0: 0, x1: W, y1: H }, fresh: false,
    reduced: matchMedia('(prefers-reduced-motion: reduce)').matches };
  const resize = () => { const d = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;                                   // hidden: keep the last size
    const cw = Math.round(w * d), ch = Math.round(h * d);
    if (cw !== canvas.width || ch !== canvas.height) { canvas.width = cw; canvas.height = ch; s.fresh = true; }
    s.scale = canvas.width / W; s.at.k = w / W; };
  s.remeasure = resize;
  new ResizeObserver(resize).observe(canvas); resize();
  const after = e => { if (e.target.contains && e.target.contains(canvas)) resize(); };
  document.addEventListener('animationend', after); document.addEventListener('transitionend', after);
  /* px, py = the pointer in the canvas's CSS px; the logical point is computed again when the frame moves under it */
  const aim = m => { m.x = (m.px - s.at.x) / s.at.k; m.y = (m.py - s.at.y) / s.at.k; };
  canvas.addEventListener('pointermove', e => { const r = canvas.getBoundingClientRect(), zoom = canvas.clientWidth / r.width;
    s.mouse = { px: (e.clientX - r.left) * zoom, py: (e.clientY - r.top) * zoom, cx: e.clientX, cy: e.clientY }; aim(s.mouse); });
  canvas.addEventListener('pointerleave', () => { s.mouse = null; });
  /* o.onDrag(dx, dy) in CSS px while the pointer drags (then the release is no click); o.onWheel(deltaY) with the pointer at s.mouse */
  let grab = null; s.dragging = false;
  if (opts.onDrag) {
    canvas.addEventListener('pointerdown', e => { if (e.button === 0) grab = { id: e.pointerId, x: e.clientX, y: e.clientY, far: false }; });
    canvas.addEventListener('pointermove', e => {
      if (!grab || e.pointerId !== grab.id) return;
      const dx = e.clientX - grab.x, dy = e.clientY - grab.y;
      if (!grab.far && Math.hypot(dx, dy) < 5) return;
      if (!grab.far) { grab.far = true; canvas.setPointerCapture(e.pointerId); }
      s.dragging = true; grab.x = e.clientX; grab.y = e.clientY; opts.onDrag(dx, dy);
    });
    const drop = () => { if (grab && !grab.far) grab = null; s.dragging = false; };          // kept until the click that follows a drag
    canvas.addEventListener('pointerup', drop); canvas.addEventListener('pointercancel', () => { grab = null; s.dragging = false; });
  }
  if (opts.onWheel) canvas.addEventListener('wheel', e => { e.preventDefault(); opts.onWheel(e.deltaY * (e.deltaMode === 1 ? 16 : 1)); }, { passive: false });
  canvas.addEventListener('click', () => { const dragged = grab && grab.far; grab = null; if (!dragged && opts.onClick) opts.onClick(s); });
  new IntersectionObserver(es => { s.visible = es[0].isIntersecting; }).observe(canvas);
  let last = performance.now();
  const loop = now => {
    requestAnimationFrame(loop);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!s.visible || document.hidden) return;
    if (opts.still && !s.fresh && opts.still()) return;
    if (!s.reduced) s.t += dt;
    s.f++; s.fresh = false;
    let ox = 0, oy = 0;
    if (opts.frame && canvas.clientWidth) {
      const d = canvas.width / canvas.clientWidth, a = s.at = opts.frame(s, dt);
      s.scale = a.k * d; ox = a.x * d; oy = a.y * d;
      s.view = { x0: -a.x / a.k, y0: -a.y / a.k, x1: (canvas.clientWidth - a.x) / a.k, y1: (canvas.clientHeight - a.y) / a.k };
      if (s.mouse) aim(s.mouse);
    }
    ctx.setTransform(s.scale, 0, 0, s.scale, ox, oy);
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
 * A person: a wooden peg. o = {fam, sex (0 man, 1 woman), child, old, k (scale), lift, dim,
 * slump (0..1: an unhappy peg leans and its head drops), need (1 = short of food: a bread bubble;
 * 2 = hungry: the bubble pulses and the body turns pale), tired (a moon bubble: worn out; the bread
 * bubble wins when both), t (time, for the pulse)}.
 * x, y = where the peg stands (its feet). No faces: mood is posture and colour (DESIGN.md §5).
 */
export function peg(ctx, x, y, o = {}) {
  const t = tokens(), k = (o.child ? 0.62 : 1) * (o.k || 1), col = o.color || famColor(o.fam || 0);
  ctx.save(); if (o.dim) ctx.globalAlpha = 0.35;
  shadow(ctx, x + 0.3, y, 1.8 * k, 0.8 * k, 0.2 - (o.lift || 0) * 0.02);
  y -= o.lift || 0;
  const sl = Math.max(0, Math.min(1, o.slump || 0));
  if (sl) { ctx.translate(x, y); ctx.rotate(sl * 0.22); ctx.translate(-x, -y); }    // leaning, from the feet
  const bw = (o.sex ? 1.6 : 1.2) * k, tw = 1 * k, bh = (3.8 - sl * 0.5) * k;
  poly(ctx, [[x - bw, y], [x - tw, y - bh], [x + tw, y - bh], [x + bw, y]], col);
  poly(ctx, [[x + 0.15, y], [x + 0.15, y - bh], [x + tw, y - bh], [x + bw, y]], shade(col, 0.82));
  if (o.need >= 2) {                                                        // hungry: the body goes pale
    ctx.save(); ctx.globalAlpha = 0.55;
    poly(ctx, [[x - bw, y], [x - tw, y - bh], [x + tw, y - bh], [x + bw, y]], t.stone); ctx.restore();
  }
  const hx = x + sl * 0.9 * k, hy = y - bh - (1.3 - sl * 0.6) * k;           // the head drops forward
  ellipse(ctx, hx, hy, 1.4 * k, 1.4 * k, o.old ? t.hairOld : t.woodLight);
  ellipse(ctx, hx - 0.45 * k, hy - 0.5 * k, 0.45 * k, 0.45 * k, alpha(t.highlightRgb, 0.6));
  ctx.restore();
  if (o.tired && !(o.need >= 1)) {                                          // the moon bubble: tired (one bubble at a time)
    const bx = hx + 2.6 * k, by = hy - 3.4 * k, r = 1.8 * k;
    ellipse(ctx, hx + 1.2 * k, hy - 1.6 * k, 0.4 * k, 0.4 * k, t.card);
    ellipse(ctx, bx, by + 0.5 * k, r, r, t.lip); ellipse(ctx, bx, by, r, r, t.card);
    ctx.save(); ctx.beginPath(); ctx.arc(bx, by, 1.1 * k, 0, 7); ctx.clip();
    ellipse(ctx, bx, by, 1.1 * k, 1.1 * k, t.sun); ellipse(ctx, bx + 0.55 * k, by - 0.35 * k, 0.95 * k, 0.95 * k, t.card);
    ctx.restore();
  }
  if (o.need >= 1) {                                                        // the bread bubble
    const pulse = o.need >= 2 && o.t != null ? 1 + 0.15 * Math.sin(o.t * 5) : 1;
    const bx = hx + 2.6 * k, by = hy - 3.4 * k, r = 1.8 * k * pulse;
    ellipse(ctx, hx + 1.2 * k, hy - 1.6 * k, 0.4 * k, 0.4 * k, t.card);
    ellipse(ctx, bx, by + 0.5 * k, r, r, t.lip); ellipse(ctx, bx, by, r, r, t.card);
    ellipse(ctx, bx, by + 0.15 * k, 1.1 * k * pulse, 0.7 * k * pulse, t.food);
    ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.18 * k; ctx.beginPath();
    for (const d of [-0.4, 0.15]) { ctx.moveTo(bx + d * k, by - 0.25 * k); ctx.lineTo(bx + (d + 0.3) * k, by + 0.45 * k); }
    ctx.stroke();
  }
}

/** A house: size 0 hut, 1 house, 2 manor. (x, y) = front-bottom corner. */
export function house(ctx, x, y, size = 1, roof = null) {      // roof: another colour than the usual coral
  const t = tokens(), w = [2.2, 3, 3.8][size], h = [2.2, 3, 3.6][size];
  shadow(ctx, x + 1, y - 0.6, w * 1.4, w * 0.6, 0.15);
  const fB = [x, y], lB = [x - w, y - w / 2], rB = [x + w, y - w / 2], fT = [x, y - h], lT = [x - w, y - w / 2 - h], rT = [x + w, y - w / 2 - h], ap = [x, y - w / 2 - h - w * 0.9];
  poly(ctx, [lB, fB, fT, lT], t.wall); poly(ctx, [fB, rB, rT, fT], t.wallShade);
  poly(ctx, [lT, fT, ap], roof || t.roof); poly(ctx, [fT, rT, ap], roof ? shade(roof, 0.82) : t.roofShade);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - w * 0.6, y - w * 0.5 - h * 0.15, w * 0.3, h * 0.5);
}

/**
 * A household's home by its wealth (DESIGN.md §5): cond 0 ruin (stone walls, a crack, a roof with
 * a hole, a boarded window, a crooked door), 1 shack (dull walls, a plank roof with a patch),
 * 2 house, 3 nice house (a flower box, a little fence), 4 manor (two storeys, a garden, a
 * pennant). (x, y) = front-bottom corner, as house(). o = {smoke: the household ate (smoke
 * rises from the chimney), t: time, for the smoke, light: one still puff instead (a slow computer)}.
 */
export function home(ctx, x, y, cond = 2, o = {}) {
  const t = tokens(), c = Math.max(0, Math.min(4, Math.round(cond)));
  const w = [2.4, 2.5, 3, 3.3, 3.9][c], h = [2.1, 2.3, 3, 3.2, 5][c];
  ctx.save();
  if (c === 0) { ctx.translate(x, y); ctx.rotate(-0.07); ctx.translate(-x, -y); }   // a ruin leans
  const lerp2 = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  if (c === 4) {                                                             // the garden, with flowers
    ellipse(ctx, x + 0.6, y + 0.6, w * 2.1, w * 0.85, t.grass3);
    [[-4.6, 1], [-3, 2], [4.4, 0.4], [5.6, 1.4]].forEach(([dx, dy], i) => ellipse(ctx, x + dx, y + dy, 0.45, 0.45, i % 2 ? t.love : t.money));
  }
  shadow(ctx, x + 1, y - 0.6, w * 1.4, w * 0.6, 0.15);
  const fB = [x, y], lB = [x - w, y - w / 2], rB = [x + w, y - w / 2], fT = [x, y - h], lT = [x - w, y - w / 2 - h], rT = [x + w, y - w / 2 - h], ap = [x, y - w / 2 - h - w * 0.9];
  const wall = c === 0 ? t.stone : c === 1 ? t.wallShade : t.wall;
  const wallS = c === 0 ? t.stoneShade : c === 1 ? shade(t.wallShade, 0.88) : t.wallShade;
  poly(ctx, [lB, fB, fT, lT], wall); poly(ctx, [fB, rB, rT, fT], wallS);
  /* the chimney first, so the roof covers its foot */
  const cb = lerp2(rT, ap, 0.42);
  ctx.fillStyle = c === 0 ? t.stoneShade : t.woodDark; ctx.fillRect(cb[0] - 0.35, cb[1] - 1.7, 0.75, 1.9);
  if (c <= 1) {                                                              // plank roof (shack) or a broken one (ruin)
    const r1 = c === 0 ? shade(t.roofShade, 0.78) : t.wood, r2 = c === 0 ? shade(t.roofShade, 0.65) : t.woodDark;
    poly(ctx, [lT, fT, ap], r1);
    if (c === 0) {
      poly(ctx, [fT, rT, lerp2(rT, ap, 0.5), lerp2(fT, ap, 0.35)], r2);       // the top of this side is gone
      ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.25; ctx.beginPath();
      ctx.moveTo(...lerp2(fT, ap, 0.35)); ctx.lineTo(...ap); ctx.moveTo(...lerp2(rT, ap, 0.5)); ctx.lineTo(...ap); ctx.stroke();
    } else {
      poly(ctx, [fT, rT, ap], r2);
      const pc = lerp2(lT, ap, 0.45); ctx.fillStyle = t.woodLight; ctx.fillRect(pc[0] - 0.2, pc[1] + 0.1, 1.1, 0.8);   // a patch
    }
  } else {
    poly(ctx, [lT, fT, ap], t.roof); poly(ctx, [fT, rT, ap], t.roofShade);
  }
  /* the door, on the left face */
  ctx.save(); ctx.translate(x - w * 0.6, y - w * 0.5 - h * 0.15 + (c === 4 ? h * 0.08 : 0));
  if (c === 0) ctx.rotate(0.22);
  ctx.fillStyle = t.woodDark; ctx.fillRect(0, 0, w * 0.3, Math.min(h * 0.5, 1.6)); ctx.restore();
  /* windows, on the right face */
  const win = (f, fy) => { const p = lerp2(fB, rB, f); return [p[0] - 0.45, p[1] - h * fy - 0.5]; };
  if (c === 0) {
    const [wx, wy] = win(0.5, 0.55); ctx.fillStyle = t.woodDark; ctx.fillRect(wx, wy, 1, 0.9);
    ctx.strokeStyle = t.wood; ctx.lineWidth = 0.3; ctx.beginPath(); ctx.moveTo(wx - 0.2, wy + 0.1); ctx.lineTo(wx + 1.2, wy + 0.8);
    ctx.moveTo(wx - 0.2, wy + 0.8); ctx.lineTo(wx + 1.2, wy + 0.1); ctx.stroke();
    ctx.strokeStyle = t.stoneShade; ctx.lineWidth = 0.22; ctx.beginPath();             // the crack
    ctx.moveTo(x - w * 0.25, y - h * 0.95); ctx.lineTo(x - w * 0.4, y - h * 0.65); ctx.lineTo(x - w * 0.22, y - h * 0.45); ctx.lineTo(x - w * 0.35, y - h * 0.2); ctx.stroke();
  } else if (c >= 2) {
    for (const fy of c === 4 ? [0.3, 0.68] : [0.55]) {
      const [wx, wy] = win(0.5, fy); ctx.fillStyle = t.windowLit; ctx.fillRect(wx, wy, 0.9, 0.9);
      if (c === 3) { ctx.fillStyle = t.wood; ctx.fillRect(wx - 0.15, wy + 0.95, 1.2, 0.35);
        ellipse(ctx, wx + 0.1, wy + 0.95, 0.38, 0.38, t.love); ellipse(ctx, wx + 0.8, wy + 0.95, 0.38, 0.38, t.money); }
    }
  }
  if (c === 3) {                                                             // the little fence, in front
    ctx.fillStyle = t.wood;
    for (let i = 0; i < 5; i++) { const p = lerp2([x - w - 0.6, y - w / 2 + 1.1], [x + 0.2, y + 1.5], i / 4); ctx.fillRect(p[0], p[1] - 1, 0.35, 1); }
    ctx.fillRect(x - w - 0.6, y - w / 2 + 0.6, w + 0.9, 0.22);
  }
  if (c === 4) {                                                             // the pennant on the ridge
    ctx.fillStyle = t.woodDark; ctx.fillRect(ap[0] - 0.12, ap[1] - 2.6, 0.25, 2.6);
    poly(ctx, [[ap[0] + 0.13, ap[1] - 2.6], [ap[0] + 1.9, ap[1] - 2.1], [ap[0] + 0.13, ap[1] - 1.6]], t.coral);
  }
  ctx.restore();
  if (o.smoke) {                                                             // the household ate: smoke rises
    const tt = o.t || 0;
    if (o.light) { ellipse(ctx, cb[0] + 0.7, cb[1] - 4, 1.2, 0.9, t.smoke); return; }      // a slow computer: one still puff says the same
    for (let i = 0; i < 3; i++) {
      const f = ((tt * 0.45 + i / 3) % 1);
      ctx.save(); ctx.globalAlpha = 0.75 * (1 - f);
      const sx = cb[0] + Math.sin(tt * 1.3 + i * 2) * 0.5 + f * 1.4, sy = cb[1] - 2.3 - f * 5;
      ellipse(ctx, sx, sy + 0.25, 0.6 + f * 1.1, 0.5 + f * 0.9, t.stone); ellipse(ctx, sx, sy, 0.55 + f * 1, 0.45 + f * 0.8, t.smoke);
      ctx.restore();
    }
  }
}

/** A round tree. sway (radians-ish) comes from bob() for idle motion. o = {fall, bloom} (0..1): the season of a lived year. */
export function tree(ctx, x, y, k = 1, sway = 0, o = {}) {
  const t = tokens(), leaf = o.fall ? mix(t.leaf, t.leafAutumn, o.fall) : t.leaf, light = o.fall ? mix(t.leafLight, t.sun, o.fall * 0.7) : t.leafLight;
  shadow(ctx, x + 0.8, y, 2.6 * k, 1.1 * k, 0.16);
  ctx.fillStyle = t.trunk; ctx.fillRect(x - 0.5, y - 3 * k, 1, 3 * k);
  ellipse(ctx, x + sway, y - 4.6 * k, 2.4 * k, 2.4 * k, leaf);
  ellipse(ctx, x - 0.6 + sway, y - 5.2 * k, 1.4 * k, 1.4 * k, light);
  if (o.bloom > 0) for (let i = 0; i < 7; i++) ellipse(ctx, x + sway + Math.cos(i * 2.4) * 1.7 * k, y - (4.7 - Math.sin(i * 2.4) * 1.5) * k, 0.45 * k * o.bloom, 0.45 * k * o.bloom, t.fam[5]);
}

/**
 * A grave (a death). o.bloom (0..1): flowers grow at its foot when the dead person's line still
 * lives on (graves that bloom, IDEAS.md tier A). The caller says what bloom means in its legend.
 */
export function grave(ctx, x, y, k = 1, o = {}) {
  const t = tokens();
  shadow(ctx, x + 0.8 * k, y, 2 * k, 0.7 * k, 0.12);
  ctx.fillStyle = t.stone; ctx.beginPath(); ctx.roundRect(x - 1.6 * k, y - 3.8 * k, 3.2 * k, 3.8 * k, [1.6 * k, 1.6 * k, 0, 0]); ctx.fill();
  ctx.fillStyle = t.stoneShade; ctx.fillRect(x - 1.6 * k, y - 0.6 * k, 3.2 * k, 0.6 * k);
  ctx.fillRect(x + 0.6 * k, y - 3.4 * k, 0.5 * k, 2.6 * k);                     // right face, light from the top-left
  const b = Math.max(0, Math.min(1, o.bloom || 0));
  if (b > 0) {                                                                  // up to three flowers, growing in turn
    [[-2.3, 0.2, t.love], [2.4, 0.4, t.sun], [-1.2, 0.9, t.happy[3]]].forEach(([dx, dy, col], i) => {
      const g = Math.max(0, Math.min(1, b * 3 - i)); if (!g) return;
      ctx.strokeStyle = t.leaf; ctx.lineWidth = 0.3 * k; ctx.beginPath(); ctx.moveTo(x + dx * k, y + dy * k); ctx.lineTo(x + dx * k, y + (dy - 1.4 * g) * k); ctx.stroke();
      ellipse(ctx, x + dx * k, y + (dy - 1.5 * g) * k, 0.75 * k * g, 0.75 * k * g, col);
      ellipse(ctx, x + dx * k, y + (dy - 1.5 * g) * k, 0.28 * k * g, 0.28 * k * g, t.card);
    });
  }
}

/** A heart (love, a birth). */
export function heart(ctx, x, y, k = 1, color) {
  ctx.fillStyle = color || tokens().love; ctx.beginPath();
  ctx.moveTo(x, y + 1.6 * k); ctx.bezierCurveTo(x - 2.4 * k, y, x - 1.4 * k, y - 1.8 * k, x, y - 0.6 * k);
  ctx.bezierCurveTo(x + 1.4 * k, y - 1.8 * k, x + 2.4 * k, y, x, y + 1.6 * k); ctx.fill();
}

/** The sea background with drifting wave marks (idle motion). */
export function sea(ctx, W, H, time = 0, view = null) {
  const v = view || { x0: 0, y0: 0, x1: W, y1: H }, w = v.x1 - v.x0, h = v.y1 - v.y0;
  const t = tokens(), g = ctx.createLinearGradient(0, v.y0, 0, v.y1);
  g.addColorStop(0, t.seaTop); g.addColorStop(1, t.seaBottom); ctx.fillStyle = g; ctx.fillRect(v.x0, v.y0, w, h);
  ctx.strokeStyle = alpha(t.highlightRgb, 0.55); ctx.lineWidth = 0.5; ctx.lineCap = 'round';
  for (let j = 0; j < Math.ceil(h / 14); j++) for (let i = 0; i < Math.ceil(w / 36); i++) {
    const x = v.x0 + ((i * 38 + j * 17 + time * 3) % (w + 20)) - 10, y = v.y0 + 8 + j * 14 + Math.sin(i + j) * 3;
    ctx.beginPath(); ctx.arc(x, y, 3, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke();
  }
}

/**
 * A world as a floating island token. o = {lift, ring: null | 'hover' | 'select', side}.
 * Returns {cx, cy, rx, ry}: the grass top, to place houses, trees and pegs on it.
 */
export function island(ctx, cx, cy, r, o = {}) {
  const t = tokens(), lift = o.lift || 0, ry = r * 0.55, y = cy - lift;
  if (lift) ellipse(ctx, cx + 1, cy + r * 0.12, r, ry, alpha(t.seaShadowRgb, 0.1 + lift * 0.015));
  land(ctx, cx, y, r, ry, { light: true, seed: o.seed });
  if (o.ring) {
    ctx.strokeStyle = o.ring === 'select' ? t.card : t.wallShade; ctx.lineWidth = 0.9;
    ctx.setLineDash(o.ring === 'select' ? [] : [2, 1.5]); ctx.beginPath(); ctx.ellipse(cx, y, r + 2.5, ry + 2, 0, 0, 7); ctx.stroke(); ctx.setLineDash([]);
  }
  return { cx, cy: y, rx: r * 0.86, ry: ry * 0.84 };
}

/* ---------------- the living island (LIVING_ISLAND.md §2): land, streets, places, pier, field ---------------- */
const TAU = Math.PI * 2;
function shore(ctx, x, y, rx, ry, seed) {                                       // a coast that is not quite round
  ctx.beginPath();
  for (let i = 0; i <= 72; i++) {
    const a = i / 72 * TAU, w = 1 + 0.02 * Math.sin(3 * a + 1 + seed) + 0.015 * Math.sin(5 * a + 2.2 - seed) + 0.009 * Math.sin(8 * a + seed * 2);
    ctx.lineTo(x + Math.cos(a) * rx * w, y + Math.sin(a) * ry * w);
  }
  ctx.closePath();
}
/**
 * The land the village stands on: a beach, a cut of earth, foam that breathes, grass. (x, y) = its middle, rx and ry
 * its half-width and half-height. o = {t (idle time: the foam), seed (another coast), fall, snow (0..1, the season
 * of a lived year), light (no foam: a slow computer)}. Returns {cx, cy, rx, ry}: the grass, as island() does.
 */
export function land(ctx, x, y, rx, ry, o = {}) {
  const t = tokens(), k = Math.min(1, rx / 120), seed = o.seed || 0, fall = o.fall || 0;
  const fillShore = (dy, fx, fy, fill) => { shore(ctx, x, y + dy * k, rx * fx, ry * fy, seed); ctx.fillStyle = fill; ctx.fill(); };
  shore(ctx, x + 3 * k, y + 13 * k, rx * 1.03, ry * 1.05, seed); ctx.fillStyle = alpha(t.seaShadowRgb, 0.16); ctx.fill();
  ctx.lineWidth = 0.7;
  if (!o.light) for (const off of [0, 0.5]) {
    const g = ((o.t || 0) * 0.12 + off) % 1;
    shore(ctx, x, y + 6 * k, rx * (1.03 + g * 0.07), ry * (1.05 + g * 0.1), seed); ctx.strokeStyle = alpha(t.highlightRgb, 0.55 * Math.sin(g * Math.PI)); ctx.stroke();
  }
  fillShore(6, 1.03, 1.055, alpha(t.highlightRgb, 0.28));
  fillShore(9, 1, 1, t.earthDark); fillShore(6.5, 1, 1, t.earth); fillShore(2, 1, 1, mix(t.sand, t.earth, 0.35)); fillShore(0, 1, 1, t.sand);
  fillShore(0.9, 0.93, 0.915, mix(t.grass2, t.leafAutumn, fall * 0.35)); fillShore(0, 0.925, 0.905, mix(t.grass, t.sand, fall * 0.45));
  if (o.snow > 0) { ctx.save(); ctx.globalAlpha = o.snow * 0.45; fillShore(0, 0.925, 0.905, t.card); ctx.restore(); }
  return { cx: x, cy: y, rx: rx * 0.925, ry: ry * 0.905 };
}

/** The grass of land(), filled again: a veil (a paler village under the flags) or snow. */
export function grass(ctx, x, y, rx, ry, fill, seed = 0) { shore(ctx, x, y, rx * 0.925, ry * 0.905, seed); ctx.fillStyle = fill; ctx.fill(); }

/**
 * The village's streets: rings = [[rx, ry], ...] round (x, y), the first round the square, joined by straight streets at the
 * angles `radials`. o = {k (scale), to: [x, y] (the street to the pier)}.
 */
export function streets(ctx, x, y, rings, radials, o = {}) {
  const t = tokens(), k = o.k || 1, first = rings[0], last = rings[rings.length - 1];
  const net = () => {
    ctx.beginPath();
    for (const [rx, ry] of rings) { ctx.moveTo(x + rx + 2 * k, y + 4 * k); ctx.ellipse(x + k, y + 4 * k, rx + k, ry + k, 0, 0, TAU); }
    for (const a of radials) { ctx.moveTo(x + Math.cos(a) * first[0] * 0.4, y + Math.sin(a) * first[1] * 0.4); ctx.lineTo(x + Math.cos(a) * last[0], y + 4 * k + Math.sin(a) * last[1]); }
    if (o.to) { ctx.moveTo(x + k, y + last[1]); ctx.lineTo(...o.to); }
    ctx.stroke();
  };
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.strokeStyle = mix(t.grass2, t.sand, 0.45); ctx.lineWidth = 5.4 * k; net();
  ctx.strokeStyle = t.sand; ctx.lineWidth = 4 * k; net();
  ellipse(ctx, x, y + 2.6 * k, 21 * k, 11 * k, mix(t.sand, t.earth, 0.25)); ellipse(ctx, x, y + 2 * k, 20.6 * k, 10.6 * k, t.sand);       // the square
  ctx.restore();
}

/** The pier and its boat: where people come from, or leave to, a home that is not followed. (x, y) = its start on the beach. */
export function pier(ctx, x, y, o = {}) {
  const t = tokens(), n = 8, b = bob(o.t || 0, 1, 0.6, 4);
  for (let i = 0; i < n; i++) { ctx.fillStyle = i % 2 ? t.wood : t.woodLight; ctx.fillRect(x - 3.6, y + i * 2, 7.2, 2); }
  ctx.fillStyle = t.woodDark; for (const i of [2, 7]) for (const dx of [-4.2, 3.2]) ctx.fillRect(x + dx, y + i * 2 - 2, 1, 4.6);
  const bx = x + 14, by = y + 12 + b;
  ellipse(ctx, bx + 1, by + 2.4, 8.4, 2.4, alpha(t.seaShadowRgb, 0.25));
  ctx.fillStyle = t.wood; ctx.beginPath(); ctx.moveTo(bx - 7.4, by - 2); ctx.quadraticCurveTo(bx, by + 5.4, bx + 7.4, by - 2); ctx.fill(); ellipse(ctx, bx, by - 2, 7.4, 1.7, t.woodDark);
  ctx.fillStyle = t.woodDark; ctx.fillRect(bx - 0.4, by - 14, 0.8, 12);
  ctx.fillStyle = t.card; ctx.beginPath(); ctx.moveTo(bx + 1, by - 13.6); ctx.quadraticCurveTo(bx + 8, by - 8, bx + 1, by - 4.2); ctx.fill();
}

/** The field (decoration): rows of wheat. o = {t (idle time), k (scale), grow (0..1: from sprouts to ripe), ripe (0..1: gold)}. */
export function field(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, grow = o.grow ?? 1, ripe = o.ripe ?? 0.7, col = mix(t.leafLight, t.money, ripe);
  ellipse(ctx, x, y, 19 * k, 14 * k, mix(t.earth, t.sand, 0.35));
  ctx.strokeStyle = col; ctx.lineWidth = 0.8 * k; ctx.beginPath();
  for (let r = -3; r <= 3; r++) {
    const w = Math.sqrt(1 - (r / 3.9) ** 2) * 17;
    for (let u = -w; u <= w; u += 2.4) { const X = x + u * k, Y = y + r * 3.4 * k; ctx.moveTo(X, Y); ctx.lineTo(X + Math.sin((o.t || 0) * 1.4 + u * 0.3 + r) * 0.4 * k, Y - (0.8 + 2.6 * grow) * k); }
  }
  ctx.stroke();
}

/** A picture instead of a word: 'loaf', 'book', 'coin', 'child', 'crown'. About 18 units wide at k = 1; (x, y) = its middle. */
export function icon(ctx, name, x, y, k = 1) {
  const t = tokens(), e = (dx, dy, a, b, f) => ellipse(ctx, dx, dy, a, b, f);
  ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
  if (name === 'loaf') { e(0, 2, 9, 6, t.woodDark); e(0, 0.6, 9, 5.6, t.food); ctx.strokeStyle = t.woodLight; ctx.lineWidth = 1.5; ctx.beginPath(); for (const u of [-4, 0, 4]) { ctx.moveTo(u - 1, -2.6); ctx.lineTo(u + 1, 2); } ctx.stroke(); }
  else if (name === 'coin') { e(0, 1.6, 7.5, 7.5, t.woodDark); e(0, 0, 7.5, 7.5, t.money); e(0, 0, 5, 5, t.sun); }
  else if (name === 'crown') poly(ctx, [[-8, 6], [-9, -5], [-4, 0], [0, -8], [4, 0], [9, -5], [8, 6]], t.money);
  else if (name === 'book') { ctx.fillStyle = t.school; ctx.fillRect(-9, -5, 18, 12); ctx.fillStyle = t.card; ctx.fillRect(-8, -6.5, 7.4, 11.5); ctx.fillRect(0.6, -6.5, 7.4, 11.5); }
  else if (name === 'child') peg(ctx, 0, 8, { fam: 1, k: 3.6, child: true, sex: 1 });
  ctx.restore();
}

/**
 * A public place of the village: a house with a hanging picture sign, 'bakery' (a loaf), 'school' (a book), 'market' (a
 * coin), 'nursery' (a child), 'manor', the richest house (a crown). (x, y) = its front-bottom corner. color = its topic's
 * colour, on the awning of the two shops. o.sign = false: the house alone.
 */
const PICTURES = { bakery: 'loaf', school: 'book', market: 'coin', nursery: 'child', manor: 'crown' };
export function place(ctx, id, x, y, color, k = 1, o = {}) {
  const t = tokens(), size = id === 'manor' ? 2 : 1, w = [0, 5.25, 6.65][size];
  ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
  ctx.save(); ctx.scale(1.75, 1.75); house(ctx, 0, 0, size); ctx.restore();
  if (id === 'bakery' || id === 'market') poly(ctx, [[-w, -w / 2 - 2.6], [0, -2.6], [-1, 0], [-w - 1, -w / 2]], color);
  if (o.sign !== false) {
    ctx.fillStyle = t.woodDark; ctx.fillRect(w + 1.6, -11, 0.7, 11);
    card(ctx, w - 0.8, -13.6, 7, 6.4, { r: 1.4, lipH: 0.7 }); icon(ctx, PICTURES[id], w + 2.7, -10.4, 0.26);
  }
  ctx.restore();
}

/**
 * A few words on a paper tag that rises and fades: what just happened, to whom (a lived year). f = 0..1, its life;
 * kind 'heart' (a birth) or 'coin' (a home's condition changed) adds a picture above. (x, y) = where it happened.
 */
export function wordTag(ctx, x, y, text, f, kind) {
  const t = tokens(), size = 3.4, up = y - 2 - f * f * (3 - 2 * f) * 10;
  ctx.save(); ctx.globalAlpha *= Math.max(0, Math.min(1, (1 - f) * 2.5, f * 9));
  if (kind === 'heart') heart(ctx, x, up - 6.5, 1.5);
  if (kind === 'coin') { ellipse(ctx, x, up - 5, 1.6, 1.6, t.woodDark); ellipse(ctx, x, up - 5.3, 1.6, 1.6, t.money); }
  if (text) {
    ctx.font = `600 ${size}px ${t.font}`; const w = ctx.measureText(text).width + 3.6;
    card(ctx, x - w / 2, up - size, w, size + 1.8, { r: 1.6, lipH: 0.5 }); label(ctx, text, x, up + 0.1, { size, weight: 600, color: t.ink, align: 'center' });
  }
  ctx.restore();
}

/** A name on a small paper card, centred on x, its text on the line y: readable over grass, houses and earth. */
export function nameTag(ctx, text, x, y, size = 3.6) {
  const t = tokens(); ctx.font = `600 ${size}px ${t.font}`; const w = ctx.measureText(text).width + 3.4;
  card(ctx, x - w / 2, y - size, w, size + 1.7, { r: 1.5, lipH: 0.5 }); label(ctx, text, x, y, { size, weight: 600, color: t.ink, align: 'center' });
}

/**
 * Night over the island (the cover only): everything darkens, then the lights are drawn on top. a = 0..1, how dark; v = the
 * visible part of the frame (s.view); l = {windows: [{x, y, k}] (homes, at scale k, whose window is lit), lamps: [{x, y}]};
 * time = for the flicker and the fireflies (decoration).
 */
export function night(ctx, v, a, l, time = 0) {
  if (a < 0.01) return;
  const t = tokens(), lit = rgbOf(t.windowLit).join(',');
  const glow = (x, y, r, f) => { const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, alpha(lit, f)); g.addColorStop(1, alpha(lit, 0)); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r); };
  ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.globalAlpha = 0.74 * a; ctx.fillStyle = mix(t.skyNight, t.seaDeep, 0.22);
  ctx.fillRect(v.x0, v.y0, v.x1 - v.x0, v.y1 - v.y0); ctx.restore();
  ctx.save(); ctx.globalAlpha = a;
  l.windows.forEach((w, i) => { const x = w.x + 1.5 * w.k, y = w.y - 2.4 * w.k; glow(x, y + 1.4 * w.k, 7 * w.k, 0.4 + 0.04 * Math.sin(time * 2 + i)); ctx.fillStyle = t.windowLit; ctx.fillRect(x - 0.5 * w.k, y - 0.6 * w.k, 1.1 * w.k, 1.2 * w.k); });
  for (const p of l.lamps || []) { ctx.fillStyle = t.woodDark; ctx.fillRect(p.x - 0.3, p.y - 8, 0.6, 8); ellipse(ctx, p.x, p.y - 8.4, 1.1, 1.3, t.firefly); glow(p.x, p.y - 4, 17, 0.42); }
  for (let i = 0; i < 26; i++) {
    const r = n => { const q = Math.sin((i + 1) * n) * 43758.5453; return q - Math.floor(q) - 0.5; };
    const x = 162 + r(12.9898) * 250 + Math.sin(time * 0.4 + i) * 7, y = 100 + r(78.233) * 120 + Math.cos(time * 0.5 + i * 2) * 4;
    ctx.globalAlpha = a * Math.max(0, Math.sin(time * 1.3 + i * 1.7)); ellipse(ctx, x, y, 0.55, 0.55, t.firefly);
  }
  ctx.restore();
}

/** Snow falling over the land g (land()'s return): a = 0..1, how much; t = time. */
export function snow(ctx, g, a, time) {
  if (a <= 0.01) return;
  const t = tokens(), frac = v => v - Math.floor(v);
  ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = t.card; ctx.beginPath();
  for (let i = 0; i < 80; i++) {
    const u = frac(i * 0.618034) * 2 - 1, X = g.cx + u * g.rx + Math.sin(time + i) * 2, tall = Math.sqrt(1 - u * u) * g.ry;
    const Y = g.cy - tall + frac(i * 0.381 + time * 0.16) * 2 * tall; ctx.moveTo(X + 0.7, Y); ctx.arc(X, Y, 0.7, 0, TAU);
  }
  ctx.fill(); ctx.restore();
}

/**
 * A little flag: marks a selected thing (color is never the only code). (x, y) = the foot of the pole.
 * o = {k (scale), lift, t (idle time: the cloth flutters), phase, mark, word}: a finding's flag
 * carries its verdict twice besides the colour: mark 'ok' (a tick), 'no' (a cross) or 'wait'
 * (a dot) on the cloth, and word = a paper tag at the foot of the pole ("supported").
 * With no o it is the plain marker of the cover.
 */
export function flag(ctx, x, y, color, o = {}) {
  const t = tokens(), k = o.k || 1, l = o.lift || 0, top = y - (10 + l) * k;
  const fl = o.t != null ? Math.sin(o.t * 2.2 + (o.phase || 0)) * 0.7 * k : 0;
  if (o.k || o.mark || o.word) shadow(ctx, x + 1.2 * k, y, 2.2 * k, 0.8 * k, 0.15);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x, top, 0.6 * k, (10 + l) * k);
  poly(ctx, [[x + 0.6 * k, top], [x + 6 * k, top + 2 * k + fl], [x + 0.6 * k, top + 4 * k]], color || t.coral);
  if (o.mark) {
    const cx = x + 2.6 * k, cy = top + 2 * k + fl * 0.4, r = 0.85 * k;
    ctx.strokeStyle = t.card; ctx.fillStyle = t.card; ctx.lineWidth = 0.45 * k; ctx.lineCap = 'round'; ctx.beginPath();
    if (o.mark === 'ok') { ctx.moveTo(cx - r, cy); ctx.lineTo(cx - r * 0.2, cy + r * 0.8); ctx.lineTo(cx + r, cy - r * 0.8); ctx.stroke(); }
    else if (o.mark === 'no') { ctx.moveTo(cx - r, cy - r); ctx.lineTo(cx + r, cy + r); ctx.moveTo(cx + r, cy - r); ctx.lineTo(cx - r, cy + r); ctx.stroke(); }
    else ellipse(ctx, cx, cy, r * 0.55, r * 0.55, t.card);
    ctx.lineCap = 'butt';
  }
  if (o.word) {
    const size = 3; ctx.font = `600 ${size}px ${t.font}`;
    const w = ctx.measureText(o.word).width + 3;
    card(ctx, x - w / 2 + 0.3, y + 1, w, 4.6, { r: 1.2, lipH: 0.6 });
    label(ctx, o.word, x + 0.3, y + 4.4, { size, weight: 600, color: t.ink, align: 'center' });
  }
}

/* ---------------- lenses: islets, bridges, a followed person (LAYOUT.md §4.3, DESIGN.md §5) ---------------- */
/**
 * A plank bridge with rope rails between two islets, from x0 to x1 at height y (the deck sags a
 * little in the middle). People walk across it when their class changes.
 */
export function bridge(ctx, x0, x1, y, o = {}) {
  if (x1 - x0 < 1) return;                                   // islets touching: no room for a bridge
  const t = tokens(), sag = o.sag ?? 1.6, n = Math.max(3, Math.floor((x1 - x0) / 1.7));
  const at = f => y + Math.sin(Math.PI * f) * sag;
  shadow(ctx, (x0 + x1) / 2 + 1, y + sag + 3, (x1 - x0) / 2, 1, 0.12);
  for (let i = 0; i <= n; i++) {
    const f = i / n, x = x0 + (x1 - x0) * f;
    ctx.fillStyle = i % 2 ? t.woodLight : t.wood; ctx.fillRect(x - 0.6, at(f) - 1.3, 1.2, 2.6);
  }
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.3;
  for (const dy of [-2.8, 1.6]) { ctx.beginPath(); ctx.moveTo(x0, y + dy - 1.2); ctx.quadraticCurveTo((x0 + x1) / 2, y + dy + sag * 2, x1, y + dy - 1.2); ctx.stroke(); }
  ctx.fillStyle = t.woodDark; for (const x of [x0, x1]) { ctx.fillRect(x - 0.3, y - 4.2, 0.6, 4.2); ctx.fillRect(x - 0.3, y + 0.4, 0.6, 2.6); }
}

/** A dry tree: trunk, bare branches, two last leaves (a dry islet). */
function bareTree(ctx, x, y, k, t) {
  shadow(ctx, x + 0.6, y, 2 * k, 0.8 * k, 0.14);
  ctx.strokeStyle = t.trunk; ctx.lineCap = 'round'; ctx.lineWidth = 0.9 * k; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - 4 * k); ctx.stroke();
  ctx.lineWidth = 0.45 * k; ctx.beginPath();
  ctx.moveTo(x, y - 2.6 * k); ctx.lineTo(x - 1.8 * k, y - 4.4 * k); ctx.moveTo(x, y - 3.3 * k); ctx.lineTo(x + 1.6 * k, y - 5 * k); ctx.moveTo(x, y - 4 * k); ctx.lineTo(x - 0.3 * k, y - 5.6 * k); ctx.stroke();
  ctx.lineCap = 'butt';
  [[-1.8, -4.4], [1.6, -5]].forEach(([dx, dy]) => ellipse(ctx, x + dx * k, y + dy * k, 0.55 * k, 0.4 * k, t.wood));
}

/**
 * An islet's character, drawn on the grass top g = island()'s return {cx, cy, rx, ry}.
 * mood 'dry' (sand patches, cracks, bare trees, stones: the bad side of a living condition),
 * 'lush' (deep grass, trees, flowers: the good side) or 'plain' (two trees). o = {t (idle time,
 * the trees sway), phase}. The caller says in its legend which islet is which.
 */
export function isletMood(ctx, g, mood = 'plain', o = {}) {
  const t = tokens(), tt = o.t || 0, ph = o.phase || 0;
  const rim = (a, f = 0.93) => [g.cx + Math.cos(a) * g.rx * f, g.cy + Math.sin(a) * g.ry * f];
  if (mood === 'dry') {
    ctx.save(); ctx.globalAlpha = 0.55;
    [[-0.45, -0.3, 0.42], [0.35, 0.25, 0.36], [0.1, -0.5, 0.25]].forEach(([u, v, r]) => ellipse(ctx, g.cx + u * g.rx, g.cy + v * g.ry, g.rx * r, g.ry * r * 0.8, t.sand));
    ctx.restore();
    ctx.strokeStyle = t.earthDark; ctx.lineWidth = 0.25;                                       // cracks in the earth
    [[-0.5, -0.2], [0.4, 0.3]].forEach(([u, v]) => { const x = g.cx + u * g.rx, y = g.cy + v * g.ry; ctx.beginPath(); ctx.moveTo(x - 2, y); ctx.lineTo(x, y + 0.6); ctx.lineTo(x + 1.6, y - 0.3); ctx.moveTo(x, y + 0.6); ctx.lineTo(x + 0.4, y + 1.6); ctx.stroke(); });
    [3.6, 5.6].forEach((a, i) => { const [x, y] = rim(a); bareTree(ctx, x, y, 1 + i * 0.15, t); });
    [2.4, 0.5, 4.4].forEach(a => { const [x, y] = rim(a, 0.88); ellipse(ctx, x, y, 1.6, 1, t.stoneShade); ellipse(ctx, x - 0.2, y - 0.3, 1.4, 0.8, t.stone); });
  } else if (mood === 'lush') {
    [[-0.4, -0.3, 0.38], [0.4, 0.3, 0.3]].forEach(([u, v, r]) => ellipse(ctx, g.cx + u * g.rx, g.cy + v * g.ry, g.rx * r, g.ry * r * 0.8, t.grass3));
    [3.4, 4.3, 5.2, 6.0].forEach((a, i) => { const [x, y] = rim(a); tree(ctx, x, y, 1.05 + (i % 2) * 0.2, bob(tt, i + ph, 0.35, 5)); });
    for (let i = 0; i < 9; i++) { const [x, y] = rim(0.3 + i * 0.33, 0.82 + (i % 3) * 0.05); ellipse(ctx, x, y, 0.5, 0.5, [t.love, t.money, t.sun][i % 3]); }
  } else {
    [3.7, 5.5].forEach((a, i) => { const [x, y] = rim(a); tree(ctx, x, y, 1.05, bob(tt, i + ph, 0.35, 5)); });
  }
}

/** The dotted coral trail of a followed person: pts = [[x, y], ...], oldest first. */
export function trail(ctx, pts, o = {}) {
  if (pts.length < 2) return;
  const t = tokens();
  ctx.save(); ctx.strokeStyle = o.color || t.coral; ctx.globalAlpha = 0.9; ctx.lineWidth = o.width ?? 1;
  ctx.setLineDash([1.8, 1.2]); ctx.lineCap = 'round'; ctx.beginPath();
  pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y + 0.6) : ctx.moveTo(x, y + 0.6)); ctx.stroke(); ctx.restore();
}

/** The marker of a followed person standing at (x, y): a solid ring at their feet and a small coral flag. o = {t, k}. */
export function followMark(ctx, x, y, o = {}) {
  const k = o.k || 1;
  ring(ctx, x, y + 0.6, 5.5 * k, { ry: 2.4 * k, selected: true, width: 0.8 });
  flag(ctx, x + 3 * k, y - 9 * k, tokens().coral, { k: 0.8 * k, t: o.t || 0 });
}

/* ---------------- objects on the island (LAYOUT.md §7) ---------------- */
/**
 * A house being built (launching a run = building a house): the walls rise with progress p (0..1),
 * scaffolding and a pile of logs until the roof goes on at p = 1, then it is a plain house().
 * size 0 hut, 1 house, 2 manor; (x, y) = front-bottom corner, like house().
 */
export function buildingHouse(ctx, x, y, size = 1, p = 0) {
  if (p >= 1) return house(ctx, x, y, size);
  const t = tokens(), w = [2.2, 3, 3.8][size], H = [2.2, 3, 3.6][size], h = H * Math.max(0.1, Math.min(1, p));
  shadow(ctx, x + 1, y - 0.6, w * 1.5, w * 0.6, 0.15);
  ellipse(ctx, x, y - w / 2, w * 1.25, w * 0.62, t.sand);                       // the plot
  const fB = [x, y], lB = [x - w, y - w / 2], rB = [x + w, y - w / 2];
  poly(ctx, [lB, fB, [x, y - h], [x - w, y - w / 2 - h]], t.wall);
  poly(ctx, [fB, rB, [x + w, y - w / 2 - h], [x, y - h]], t.wallShade);
  poly(ctx, [[x - w, y - w / 2 - h], [x, y - h], [x + w, y - w / 2 - h], [x, y - w - h]], t.woodLight);  // the top course
  ctx.fillStyle = t.woodDark;                                                   // scaffolding: two poles and a plank
  const top = y - w / 2 - H - 1.6;
  ctx.fillRect(x - w - 0.8, top, 0.4, y - w / 2 - top + 0.4); ctx.fillRect(x + w + 0.4, top, 0.4, y - w / 2 - top + 0.4);
  ctx.fillRect(x - w - 0.8, top + 1.4, 2 * w + 1.6, 0.35);
  ctx.fillStyle = t.wood; for (let i = 0; i < 3; i++) ctx.fillRect(x + w + 1.2, y - 0.9 - i * 0.7, 2.6 - i * 0.4, 0.6);  // logs
}

/**
 * A run's house by the state of its job (A new world, docs/APP.md §9.1). (x, y) = front-bottom
 * corner, like house(). o = {size (0 hut, 1 house, 2 manor), p (0..1: year / years), roof (0..1)}.
 *  'queued'    a staked-out plot with a pause sign: it waits for a free builder;
 *  'running'   buildingHouse(p): the walls rise with the years done, scaffolding and logs;
 *  'digesting' the walls are up and the roof goes on (roof = share of it laid, rafters above);
 *  'done'      a finished house();
 *  'failed'    the walls stop where the run stopped, grey stone with a crack, no scaffolding.
 */
export function runHouse(ctx, x, y, state = 'done', o = {}) {
  const size = o.size ?? 1, p = Math.max(0, Math.min(1, o.p ?? 0));
  if (state === 'done') return house(ctx, x, y, size);
  if (state === 'running') return buildingHouse(ctx, x, y, size, Math.min(0.999, p));
  const t = tokens(), w = [2.2, 3, 3.8][size], H = [2.2, 3, 3.6][size];
  const fB = [x, y], lB = [x - w, y - w / 2], rB = [x + w, y - w / 2], bB = [x, y - w];
  const mix = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  if (state === 'queued') {
    ellipse(ctx, x, y - w / 2, w * 1.25, w * 0.62, t.sand);                       // the plot, staked out
    ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.18; ctx.beginPath();
    ctx.moveTo(...fB); ctx.lineTo(...rB); ctx.lineTo(...bB); ctx.lineTo(...lB); ctx.closePath(); ctx.stroke();
    ctx.fillStyle = t.woodDark; for (const [sx, sy] of [fB, rB, bB, lB]) ctx.fillRect(sx - 0.18, sy - 1, 0.36, 1.1);
    const px = x + w + 1.4, py = y - 0.4;                                          // the pause sign on its post
    shadow(ctx, px + 0.4, py, 1.2, 0.5, 0.15);
    ctx.fillRect(px - 0.2, py - 4.4, 0.4, 4.4);
    ellipse(ctx, px, py - 4.6, 1.5, 1.5, t.lip); ellipse(ctx, px, py - 4.9, 1.5, 1.5, t.card);
    ctx.fillStyle = t.inkSoft; ctx.fillRect(px - 0.65, py - 5.6, 0.4, 1.4); ctx.fillRect(px + 0.25, py - 5.6, 0.4, 1.4);
    return;
  }
  if (state === 'digesting') {
    buildingHouse(ctx, x, y, size, 0.999);
    const r = Math.max(0, Math.min(1, o.roof ?? 0.5));
    const fT = [x, y - H], lT = [x - w, y - w / 2 - H], rT = [x + w, y - w / 2 - H], ap = [x, y - w / 2 - H - w * 0.9];
    ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.2; ctx.beginPath();             // the rafters, waiting for tiles
    ctx.moveTo(...lT); ctx.lineTo(...ap); ctx.lineTo(...rT); ctx.moveTo(...fT); ctx.lineTo(...ap); ctx.stroke();
    poly(ctx, [lT, fT, mix(fT, ap, r), mix(lT, ap, r)], t.roof);                   // the tiles laid from the eaves up
    poly(ctx, [fT, rT, mix(rT, ap, r), mix(fT, ap, r)], t.roofShade);
    return;
  }
  /* failed: the walls stopped at p; grey stone, a crack, no scaffolding */
  const h = H * Math.max(0.3, p);
  shadow(ctx, x + 1, y - 0.6, w * 1.4, w * 0.6, 0.15);
  ellipse(ctx, x, y - w / 2, w * 1.25, w * 0.62, t.sand);
  const fT = [x, y - h], lT = [x - w, y - w / 2 - h], rT = [x + w, y - w / 2 - h];
  poly(ctx, [lB, fB, fT, lT], t.stone); poly(ctx, [fB, rB, rT, fT], t.stoneShade);
  poly(ctx, [lT, fT, rT, [x, y - w - h]], shade(t.stone, 1.06));
  ctx.strokeStyle = t.ink; ctx.lineWidth = 0.22; ctx.lineCap = 'round'; ctx.beginPath();   // the crack
  ctx.moveTo(x - w * 0.35, y - w * 0.17 - h); ctx.lineTo(x - w * 0.5, y - w * 0.25 - h * 0.62);
  ctx.lineTo(x - w * 0.32, y - w * 0.16 - h * 0.4); ctx.lineTo(x - w * 0.48, y - w * 0.24 - h * 0.1); ctx.stroke(); ctx.lineCap = 'butt';
  ctx.fillStyle = t.wood; ctx.save(); ctx.translate(x + w + 1.6, y - 0.4); ctx.rotate(0.5); ctx.fillRect(-1.3, -0.3, 2.6, 0.6); ctx.restore();  // a dropped log
}

/**
 * The empty plot of A new world (it opens the launch form): four stakes, a string and a round
 * sign with a "+" in the middle of an islet. (x, y) = the centre of the plot; o = {k, lift}.
 */
export function emptyPlot(ctx, x, y, k = 1, o = {}) {
  const t = tokens(), l = o.lift || 0, rx = 9 * k, ry = 4.5 * k;
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.3 * k; ctx.setLineDash([1.2 * k, 0.8 * k]);
  ctx.beginPath(); ctx.moveTo(x - rx, y); ctx.lineTo(x, y - ry); ctx.lineTo(x + rx, y); ctx.lineTo(x, y + ry); ctx.closePath(); ctx.stroke(); ctx.setLineDash([]);
  ctx.fillStyle = t.woodDark; for (const [sx, sy] of [[x - rx, y], [x, y - ry], [x + rx, y], [x, y + ry]]) ctx.fillRect(sx - 0.25 * k, sy - 1.6 * k, 0.5 * k, 1.7 * k);
  shadow(ctx, x + 0.8 * k, y + 0.6 * k, 3 * k, 1.1 * k, 0.15);
  ctx.fillRect(x - 0.3 * k, y - 5 * k - l, 0.6 * k, 5 * k + l);
  ellipse(ctx, x, y - 7 * k - l, 3.2 * k, 3.2 * k, t.lip); ellipse(ctx, x, y - 7.5 * k - l, 3.2 * k, 3.2 * k, t.card);
  ctx.fillStyle = t.inkSoft; ctx.fillRect(x - 1.7 * k, y - 7.85 * k - l, 3.4 * k, 0.7 * k); ctx.fillRect(x - 0.35 * k, y - 9.2 * k - l, 0.7 * k, 3.4 * k);
}

/**
 * The trash crate on the shore of A new world: a wooden crate; n > 0 puts papers (trashed runs)
 * in it, up to three. (x, y) = front-bottom corner; o = {k, n, lift}.
 */
export function crate(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, w = 3 * k, h = 2.6 * k, l = o.lift || 0;
  shadow(ctx, x + 1 * k, y - 0.4 * k, w * 1.5, w * 0.6, 0.16);
  y -= l;
  const fB = [x, y], lB = [x - w, y - w / 2], rB = [x + w, y - w / 2], fT = [x, y - h], lT = [x - w, y - w / 2 - h], rT = [x + w, y - w / 2 - h], bT = [x, y - w - h];
  poly(ctx, [lT, fT, rT, bT], t.woodDark);                                         // the open top
  const n = Math.max(0, Math.min(3, o.n || 0));
  for (let i = 0; i < n; i++) {                                                     // papers sticking out
    const px = x - w * 0.5 + i * w * 0.45, py = y - w / 2 - h + 0.3 * k;
    ctx.save(); ctx.translate(px, py); ctx.rotate(-0.25 + i * 0.25);
    ctx.fillStyle = t.card; ctx.fillRect(-0.8 * k, -2.2 * k, 1.6 * k, 2.2 * k);
    ctx.fillStyle = t.wallShade; ctx.fillRect(-0.5 * k, -1.7 * k, 1 * k, 0.2 * k); ctx.restore();
  }
  poly(ctx, [lB, fB, fT, lT], t.wood); poly(ctx, [fB, rB, rT, fT], shade(t.wood, 0.86));
  ctx.fillStyle = t.woodDark;                                                       // the slats
  for (const f of [0.35, 0.7]) {
    ctx.beginPath(); ctx.moveTo(lB[0], lB[1] - h * f); ctx.lineTo(x, y - h * f); ctx.lineTo(rB[0], rB[1] - h * f);
    ctx.lineTo(rB[0], rB[1] - h * f - 0.3 * k); ctx.lineTo(x, y - h * f - 0.3 * k); ctx.lineTo(lB[0], lB[1] - h * f - 0.3 * k); ctx.closePath(); ctx.fill();
  }
}

/** A rule's hut (the meadow of The rules): a small house whose roof has its topic's colour.
 * o = {k (scale), built (false: under scaffolding), lift}. (x, y) = its front corner. */
export function hut(ctx, x, y, color, o = {}) {
  const k = o.k || 2.2;
  ctx.save(); ctx.translate(x, y - (o.lift || 0)); ctx.scale(k, k);
  if (o.built === false) buildingHouse(ctx, 0, 0, 0, 0.55); else house(ctx, 0, 0, 1, color);
  ctx.restore();
}

/* the middle point of a path's curve: it sags a little, or bends toward o.to (the island's middle), so paths part from each other */
const bend = (x0, y0, x1, y1, o) => o.to ? [pull(x0, x1, o.to.x), pull(y0, y1, o.to.y)] : [(x0 + x1) / 2, (y0 + y1) / 2 + 4];
const pull = (a, b, c) => c + ((a + b) / 2 - c) * 0.7;

/**
 * A path worn into the grass between two places (what feeds what). o = {on (lit: the hand points at one end), dim (faded:
 * the hand points elsewhere), w, alpha (the resting opacity, 0.55 by default), color, to (a point it bends toward)}.
 */
export function path(ctx, x0, y0, x1, y1, o = {}) {
  const t = tokens(), w = o.w || 1.1;
  ctx.save(); ctx.lineCap = 'round';
  ctx.globalAlpha *= o.dim ? 0.15 : o.on ? 1 : o.alpha ?? 0.55;
  ctx.strokeStyle = o.color || (o.on ? t.card : t.sand); ctx.lineWidth = o.on ? w * 1.5 : w;
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(...bend(x0, y0, x1, y1, o), x1, y1); ctx.stroke();
  ctx.restore();
}

/** A sign post of a topic (the meadow of The rules): a wooden post with a round plate in the topic colour. */
export function signPost(ctx, x, y, color, k = 1) {
  const t = tokens();
  shadow(ctx, x + 0.6 * k, y, 1.4 * k, 0.6 * k, 0.15);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - 0.4 * k, y - 9 * k, 0.8 * k, 9 * k);
  ellipse(ctx, x, y - 9.6 * k, 2.8 * k, 2.8 * k, t.lip);
  ellipse(ctx, x, y - 10 * k, 2.8 * k, 2.8 * k, t.card);
  ellipse(ctx, x, y - 10 * k, 1.9 * k, 1.9 * k, color || t.label);
  ellipse(ctx, x - 0.6 * k, y - 10.6 * k, 0.6 * k, 0.6 * k, alpha(t.highlightRgb, 0.5));
}

/** The well at the village square. */
export function well(ctx, x, y, k = 1) {
  const t = tokens();
  shadow(ctx, x + 1 * k, y + 1 * k, 6 * k, 2.6 * k);
  ellipse(ctx, x, y, 5 * k, 2.6 * k, t.stoneShade);
  ctx.fillStyle = t.stoneShade; ctx.fillRect(x - 5 * k, y - 1.6 * k, 10 * k, 1.6 * k);
  ellipse(ctx, x, y - 1.6 * k, 5 * k, 2.6 * k, t.stone);
  ellipse(ctx, x, y - 1.6 * k, 3.4 * k, 1.6 * k, t.seaDeep);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - 4 * k, y - 7.5 * k, 0.6 * k, 6 * k); ctx.fillRect(x + 3.4 * k, y - 7.5 * k, 0.6 * k, 6 * k);
  poly(ctx, [[x - 5.2 * k, y - 7 * k], [x, y - 10 * k], [x + 5.2 * k, y - 7 * k]], t.roof);
  poly(ctx, [[x, y - 10 * k], [x + 5.2 * k, y - 7 * k], [x + 1.5 * k, y - 7 * k]], t.roofShade);
}

/**
 * The notice board of a chapter (its plain list, LAYOUT.md rule 5): two posts, a board, n paper notes.
 * Papers are pinned in a stable order, so the same number always looks the same.
 */
export function noticeBoard(ctx, x, y, k = 1, papers = 4) {
  const t = tokens();
  shadow(ctx, x + 1 * k, y, 6 * k, 1.4 * k, 0.15);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - 4.2 * k, y - 8 * k, 0.8 * k, 8 * k); ctx.fillRect(x + 3.4 * k, y - 8 * k, 0.8 * k, 8 * k);
  card(ctx, x - 5.6 * k, y - 13 * k, 11.2 * k, 7.4 * k, { r: 1.2 * k, lipH: 0.9 * k, fill: t.woodLight, lip: t.wood });
  ctx.fillStyle = t.wood; ctx.fillRect(x - 6.2 * k, y - 13.6 * k, 12.4 * k, 0.9 * k);       // a little roof plank
  const slots = [[-4.6, -12, 3, 3.4], [-1.2, -12.2, 2.8, 2.4], [1.9, -12, 2.8, 3.2], [-0.9, -9.4, 2.4, 2.6], [-4.4, -8.3, 2.6, 1.6], [2.2, -8.4, 2.4, 1.8]];
  slots.slice(0, Math.max(0, Math.min(slots.length, papers))).forEach(([dx, dy, w, h], i) => {
    ctx.fillStyle = t.card; ctx.fillRect(x + dx * k, y + dy * k, w * k, h * k);
    ctx.fillStyle = t.wallShade; ctx.fillRect(x + (dx + 0.4) * k, y + (dy + 0.8) * k, (w - 0.8) * k, 0.25 * k);
    ellipse(ctx, x + (dx + w / 2) * k, y + (dy + 0.2) * k, 0.3 * k, 0.3 * k, i % 2 ? t.coral : t.sky);   // the pin
  });
}

/** The dashed cream ring that marks what the hand points at (or a solid ring when selected). */
export function ring(ctx, x, y, rx, o = {}) {
  const t = tokens(), ry = o.ry ?? rx * 0.5;
  ctx.strokeStyle = t.card; ctx.lineWidth = o.width ?? 0.9;
  ctx.setLineDash(o.selected ? [] : [2, 1.5]); ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, 7); ctx.stroke(); ctx.setLineDash([]);
}

/** A dotted thread from something on the island to its sheet, drawn in CSS px: (x0, y0) the object, (x1, y1) the sheet's edge. */
export function thread(ctx, x0, y0, x1, y1, time = 0, k = 1) {      // k: smaller in a picture
  const top = Math.min(y0 - 60 * k, y1);
  ctx.save(); ctx.strokeStyle = tokens().coral; ctx.lineWidth = 2.5 * k; ctx.lineCap = 'round'; ctx.setLineDash([0.1, 8 * k]); ctx.lineDashOffset = -time * 14;
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.bezierCurveTo(x0, top, x1 - 90 * k, y1, x1, y1);
  ctx.save(); ctx.strokeStyle = tokens().card; ctx.lineWidth = 5 * k; ctx.stroke(); ctx.restore(); ctx.stroke(); ctx.restore();      // a cream edge, to be seen over the houses
}

/**
 * Need bubbles over a person (what people need, IDEAS.md tier A): one small pie per need,
 * items = [{value 0..1, color}], filled clockwise from noon. The caller names the needs in its legend.
 * (x, y) = the point above the head; o.big for a person in hand.
 */
export function bubbles(ctx, x, y, items, o = {}) {
  const t = tokens(), n = items.length, gap = o.big ? 8 : 5, r = o.big ? 3.4 : 2;
  items.forEach((it, j) => {
    const bx = x + (j - (n - 1) / 2) * gap, by = y - (n === 3 && j === 1 ? 2.5 : 0) - (o.lift || 0);
    ellipse(ctx, bx, by + 0.6, r, r, t.lip); ellipse(ctx, bx, by, r, r, t.card);
    const v = Math.max(0, Math.min(1, it.value));
    if (v > 0) { ctx.fillStyle = it.color; ctx.beginPath(); ctx.moveTo(bx, by); ctx.arc(bx, by, r - 0.6, -Math.PI / 2, -Math.PI / 2 + v * 2 * Math.PI); ctx.closePath(); ctx.fill(); }
  });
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

/* ---------------- the branch menu (LAYOUT.md §3.1) ---------------- */
/** The branch the chapter signs hang from: trunk, branch and leaves that sway a little. canvas.branch, 100 x 42. */
export function branch(canvas) {
  return stage(canvas, { w: 100, h: 42, onFrame(s) {
    const c = s.ctx, t = tokens(); c.clearRect(0, 0, 100, 42); c.lineCap = 'round';
    c.strokeStyle = t.woodDark; c.lineWidth = 7.4; c.beginPath(); c.moveTo(3.6, 44); c.quadraticCurveTo(3, 26, 12, 20); c.stroke();
    c.strokeStyle = t.trunk; c.lineWidth = 6.5; c.beginPath(); c.moveTo(3.2, 44); c.quadraticCurveTo(3, 26, 12, 20); c.stroke();
    c.lineWidth = 3.4; c.beginPath(); c.moveTo(8, 23); c.quadraticCurveTo(50, 27, 96, 21); c.stroke();
    c.strokeStyle = t.woodDark; c.lineWidth = 0.8; c.beginPath(); c.moveTo(20, 24.6); c.quadraticCurveTo(55, 28.6, 94, 22.6); c.stroke();
    [[14, 11, 9], [30, 8, 8], [5, 6, 7], [48, 15, 6], [92, 15, 5], [72, 17, 5]].forEach(([x, y, r], i) => {
      const sw = bob(s.t, i, 0.5, 5);
      ellipse(c, x + sw, y, r, r * 0.8, t.leaf); ellipse(c, x - r * 0.25 + sw, y - r * 0.25, r * 0.55, r * 0.45, t.leafLight); });
  } });
}

/**
 * The climber: a peg that sits on the active sign (.sign.on) of a .signs list and climbs the rope
 * to the next one when the page changes; the farther, the longer the climb (at most 1.6 s).
 * Returns the canvas. Watches the class attribute of the signs, so the page only sets .on.
 */
export function climber(signsEl, fam = 6) {
  const cv = document.createElement('canvas'); cv.className = 'climber'; cv.setAttribute('aria-hidden', 'true'); signsEl.append(cv);
  let seat = null, climbing = 0;
  const s = stage(cv, { w: 13, h: 20, onFrame(s, dt) {
    const c = s.ctx, t = tokens(); c.clearRect(0, 0, 13, 20); climbing = Math.max(0, climbing - dt);
    const sway = climbing ? Math.sin(s.t * 14) * 1.1 : 0, l = climbing ? hop(s.t * 1.3, 0, 1.6) : bob(s.t, 0, 0.35, 3);
    if (climbing) { c.strokeStyle = t.woodDark; c.lineWidth = 0.6; c.beginPath(); c.moveTo(6.5 + sway, 7 - l); c.lineTo(6.5, 0); c.stroke(); }
    peg(c, 6.5 + sway, 19.4, { fam, k: 1.9, lift: l });
  } });
  const place = () => {
    const on = signsEl.querySelector('.sign.on'); if (!on) { cv.style.display = 'none'; return; }
    cv.style.display = ''; const top = on.offsetTop - 42; if (top === seat) return;
    const dur = seat == null || s.reduced ? 0 : Math.min(1.6, 0.35 + Math.abs(top - seat) / 260);
    seat = top; climbing = dur; cv.style.transitionDuration = dur + 's'; cv.style.top = top + 'px';
  };
  new MutationObserver(place).observe(signsEl, { subtree: true, attributes: true, attributeFilter: ['class'] });
  new ResizeObserver(place).observe(signsEl); place();
  return cv;
}

/* ---------------- characters with a job (IDEAS.md: what the owner likes most) ---------------- */
/** A peg carrying a log on its head (loading, a job running, a builder). o = peg options + {lift}. */
export function pegWithLog(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, l = o.lift || 0;
  peg(ctx, x, y, o);
  const top = y - l - 6.6 * k;
  ctx.fillStyle = t.wood; ctx.beginPath(); ctx.roundRect(x - 3.4 * k, top - 1.7 * k, 6.8 * k, 1.7 * k, 0.8 * k); ctx.fill();
  ctx.fillStyle = t.woodDark; ctx.fillRect(x + 2.4 * k, top - 1.7 * k, 0.9 * k, 1.7 * k);
  ellipse(ctx, x - 3.4 * k, top - 0.85 * k, 0.5 * k, 0.85 * k, t.woodLight);
}

/** The job indicator: a peg carrying a log, pacing on the spot (canvas 22 x 13). Stands still with reduced motion. */
export function carrier(canvas, fam = 4) {
  return stage(canvas, { w: 22, h: 13, onFrame(s) {
    const c = s.ctx; c.clearRect(0, 0, 22, 13);
    pegWithLog(c, 11 + Math.sin(s.t * 1.4) * 5, 12, { fam, k: 1.1, lift: s.reduced ? 0 : hop(s.t * 0.6, 0, 0.8) });
  } });
}

/**
 * The slider rider: a peg standing on a normal range input, hopping while it moves (the control
 * stays a standard slider). Inserts canvas.rider before the input and returns it.
 */
export function rider(input, fam = 0) {
  const cv = document.createElement('canvas'); cv.className = 'rider'; cv.setAttribute('aria-hidden', 'true'); input.before(cv);
  let last = +input.value, move = 0;
  stage(cv, { w: 100, h: 9, onFrame(s, dt) {
    s.ctx.clearRect(0, 0, 100, 9);
    const f = (input.value - input.min) / ((input.max - input.min) || 1);
    move = Math.max(0, move - dt * 2.5); if (+input.value !== last) { last = +input.value; move = 1; }
    peg(s.ctx, 3.5 + f * 93, 8.6, { fam, k: 0.95, lift: move && !s.reduced ? hop(s.t, 0, 1.2) * move : 0 });
  } });
  return cv;
}

/**
 * The hill of the year bar (M19): the curve of one number over the whole run, and a peg hiking on it above
 * its slider. hill(input, data) puts a canvas before the range input; data() -> {y: [one value per step of
 * the slider, null = none], color, lines: [{y, dash}]} or null. The hill is solid up to the year shown and pale
 * after it. A new y (another number) melts into the next hill; lines are other worlds and seeds, on the
 * same scale. PAD px on each side = half the slider's knob, so the peg stands over it.
 */
export function hill(input, data, fam = 0) {
  const cv = document.createElement('canvas'), PAD = 12, TOP = 38, K = 3.2;
  cv.className = 'hill'; cv.setAttribute('aria-hidden', 'true'); input.before(cv);
  let cur = null, at = null, move = 0;
  stage(cv, { w: 1, h: 1, frame: () => ({ x: 0, y: 0, k: 1 }), onFrame(s, dt) {      // logical unit = 1 CSS px
    const c = s.ctx, t = tokens(), w = s.view.x1, h = s.view.y1, d = data(); c.clearRect(0, 0, w, h);
    if (!d || !d.y.length) return;
    const seen = [d.y, ...(d.lines || []).map(l => l.y)].flat().filter(v => v != null);
    const lo = Math.min(...seen), span = Math.max(...seen) - lo || 1, unit = v => v == null ? null : (v - lo) / span;
    const goal = d.y.map(unit), n = goal.length - 1, ease = s.reduced ? 1 : Math.min(1, dt * 7);
    if (!cur || cur.length !== goal.length) cur = goal.slice();
    cur = goal.map((g, i) => g == null || cur[i] == null ? g : lerp(cur[i], g, ease));
    const to = +input.value - +input.min, was = at;
    at = at == null || s.reduced ? to : lerp(at, to, Math.min(1, dt * 12)); at = Math.max(0, Math.min(n, at));
    move = was != null && Math.abs(at - was) > 0.02 ? 1 : Math.max(0, move - dt * 2.5);
    const X = i => PAD + i / (n || 1) * (w - 2 * PAD), Yv = v => h - 4 - v * (h - TOP);
    const Y = i => { const a = Math.floor(i), b = Math.min(n, a + 1), va = cur[a] ?? 0; return Yv(lerp(va, cur[b] ?? va, i - a)); };
    const area = end => { c.beginPath(); c.moveTo(X(0), h); for (let i = 0; i <= Math.floor(end); i++) c.lineTo(X(i), Y(i));
      c.lineTo(X(end), Y(end)); c.lineTo(X(end), h); c.fill(); };
    c.fillStyle = d.color; c.globalAlpha = 0.3; area(n); c.globalAlpha = 1; area(at);
    c.lineJoin = 'round';
    for (const l of d.lines || []) {
      c.strokeStyle = t.inkSoft; c.lineWidth = l.dash ? 2 : 1; c.globalAlpha = l.dash ? 0.9 : 0.45; c.setLineDash(l.dash ? [6, 4] : []);
      c.beginPath(); let pen = false; l.y.forEach((v, i) => { if (v == null) { pen = false; return; } pen ? c.lineTo(X(i), Yv(unit(v))) : c.moveTo(X(i), Yv(unit(v))); pen = true; }); c.stroke();
    }
    c.setLineDash([]); c.globalAlpha = 1;
    c.save(); c.translate(X(at), Y(at) + 1); c.scale(K, K); peg(c, 0, 0, { fam, k: 1, lift: move && !s.reduced ? hop(s.t, 0, 1) * move : 0 }); c.restore();
  } });
  return cv;
}

/**
 * A peg carrying a parameter sign ("g = 0.085") above its slider (the schoolroom's parameters).
 * (x, y) = the peg's feet; o = {fam, k, lift}. Returns the sign's width, to space several.
 */
export function signCarrier(ctx, x, y, text, o = {}) {
  const t = tokens(), k = o.k || 2.6, l = o.lift || 0;
  peg(ctx, x, y, { fam: o.fam ?? 1, k });
  ctx.fillStyle = t.woodDark; ctx.fillRect(x + 1.3 * k, y - 12.4 * k - l, 0.35 * k, 8.6 * k);   // the pole in its hand
  const size = 2.5 * k; ctx.font = `600 ${size}px ${t.font}`; const w = ctx.measureText(text).width + 4 * k, cx = x + 1.45 * k;
  card(ctx, cx - w / 2, y - 16.6 * k - l, w, 4.6 * k, { r: 1.2 * k, lipH: 0.55 * k, fill: t.woodLight, lip: t.wood });
  label(ctx, text, cx, y - 13.4 * k - l, { size, weight: 600, color: t.ink, align: 'center' });
  return w;
}

/**
 * The teacher at the blackboard: an old peg with a pointer. o.point = {x, y} the term it points at
 * (null = it rests, pointer up); o.walking = true while it walks to the term.
 */
export function teacher(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 2, l = o.walking ? hop(o.t || 0, 0, 1) : 0;
  peg(ctx, x, y, { fam: o.fam ?? 4, k, old: true, lift: l });
  ctx.strokeStyle = t.woodLight; ctx.lineWidth = 0.35 * k; ctx.lineCap = 'round'; ctx.beginPath();
  ctx.moveTo(x + 1 * k, y - 4 * k - l);
  if (o.point) ctx.lineTo(o.point.x, o.point.y); else ctx.lineTo(x + 3.5 * k, y - 7.5 * k + bob(o.t || 0, 0, 0.3));
  ctx.stroke();
}

/**
 * Wire a teacher to a .bb blackboard: it walks under the .term the mouse points at and points to it.
 * onTerm(termEl | null) lets the page write the term's sentence. Returns the stage.
 */
export function blackboardTeacher(bb, onTerm = () => {}) {
  const cv = document.createElement('canvas'); cv.className = 'teacher'; cv.setAttribute('aria-hidden', 'true'); bb.append(cv);
  let hot = null, px = 14; const H = bb.clientWidth ? 100 * bb.clientHeight / bb.clientWidth : 50;   // hidden: assume 2:1
  bb.querySelectorAll('.term').forEach(e => {
    e.addEventListener('mouseenter', () => { hot = e; e.classList.add('hot'); onTerm(e); });
    e.addEventListener('mouseleave', () => { e.classList.remove('hot'); if (hot === e) { hot = null; onTerm(null); } });
  });
  return stage(cv, { w: 100, h: H, onFrame(s) {
    const c = s.ctx; c.clearRect(0, 0, 100, H);
    let tx = null, ty = 0;
    if (hot) { const a = hot.getBoundingClientRect(), b = bb.getBoundingClientRect(); tx = (a.left + a.width / 2 - b.left) / b.width * 100; ty = (a.bottom - b.top) / b.width * 100 + 1.5; }
    const goal = tx == null ? 14 : Math.max(6, Math.min(90, tx - 7)), walking = Math.abs(goal - px) > 0.4;
    px = s.reduced ? goal : lerp(px, goal, 0.1);
    const k = Math.min(1.6, H / 22);                         // a wide, low board gets a smaller teacher
    teacher(c, px, H - 2.5 * k, { k, point: tx == null ? null : { x: tx, y: ty }, walking: walking && !s.reduced, t: s.t });
  } });
}

/** A fisherman on the shore (builders with nothing to do fish, A new world). t = idle time. */
export function fisher(ctx, x, y, time = 0, o = {}) {
  const t = tokens(), b = bob(time, x, 0.6, 2.5);
  peg(ctx, x, y, { fam: o.fam ?? 2, k: o.k || 1.2 });
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x + 1, y - 4); ctx.lineTo(x + 10, y - 10); ctx.stroke();
  ctx.strokeStyle = t.inkMuted; ctx.lineWidth = 0.25; ctx.beginPath(); ctx.moveTo(x + 10, y - 10); ctx.lineTo(x + 10, y + 7 + b); ctx.stroke();
  ellipse(ctx, x + 10, y + 7 + b, 0.9, 0.9, t.coral);
}

/**
 * The hiker: the peg that stands on the curve of every board (at the shared year, or at the mouse).
 * o = {fam, k, moving, t, text}: text = the readout in a sky tag above it, kept inside [x0, x1].
 */
export function hiker(ctx, x, y, o = {}) {
  const t = tokens();
  peg(ctx, x, y, { fam: o.fam ?? 0, k: o.k || 1.1, lift: o.moving ? hop(o.t || 0, 0, 1) : 0 });
  if (!o.text) return;
  const size = 3.8; ctx.font = `500 ${size}px ${t.font}`;
  const w = ctx.measureText(o.text).width + 6, lo = o.x0 ?? -Infinity, hi = (o.x1 ?? Infinity) - w;
  const bx = Math.max(lo, Math.min(hi, x - w / 2)), by = y - 18;
  card(ctx, bx, by, w, 7, { r: 2.5, lipH: 0.8, fill: t.skyWash });
  label(ctx, o.text, bx + 3, by + 5, { size, color: t.ink });
}

/* ---------------- the family roots under the lifted island (LAYOUT.md §4, The people) ---------------- */
/** Half the width of the block of earth at the height y: as wide as the island at the top, widest a third of the way down. */
export function earthHalf(y, top, bottom, o = {}) {
  const f = Math.max(0, Math.min(1, (y - top) / Math.max(1, bottom - top))), ht = o.halfTop ?? 74, hb = o.halfBottom ?? 52;
  return ht + (hb - ht) * f * f + (o.bulge ?? 14) * Math.sin(Math.PI * f ** 0.8);
}

/**
 * The block of earth that hangs under the lifted island: tapered from halfTop (at top) to
 * halfBottom (at bottom), centred on cx. o.lines = [{y, text}] soil lines (one every 50 years);
 * o.a = opacity while it grows in. The server lays out the family; this only draws the soil.
 */
export function earthBlock(ctx, cx, top, bottom, o = {}) {
  const t = tokens(), a = o.a ?? 1, half = y => earthHalf(y, top, bottom, o), h = bottom - top, STEPS = 90;
  const edge = f => half(top + f * h) * Math.sqrt(Math.max(0, 1 - (Math.max(0, f - 0.8) / 0.2) ** 3));          // the bottom is rounded
  const side = (from, to) => { for (let i = 0; i <= STEPS; i++) { const f = from + (to - from) * i / STEPS; ctx.lineTo(cx + (from < to ? 1 : -1) * edge(f), top + f * h); } };
  ctx.save(); ctx.globalAlpha = a;
  ellipse(ctx, cx + 4, bottom + 4, half(bottom), 5, alpha(t.seaShadowRgb, 0.16));
  ctx.fillStyle = t.earth; ctx.beginPath(); side(0, 1); side(1, 0); ctx.closePath(); ctx.fill();
  ctx.fillStyle = alpha(t.shadowRgb, 0.12); ctx.beginPath(); side(0, 1); ctx.quadraticCurveTo(cx + half(top + h * 0.5) * 0.8, top + h * 0.6, cx + half(top) * 0.7, top); ctx.closePath(); ctx.fill();   // right side in shade
  for (const l of o.lines || []) {
    if (l.y <= top || l.y >= bottom - 2) continue; const w = half(l.y) - 6;
    ctx.strokeStyle = t.earthDark; ctx.lineWidth = 0.4; ctx.setLineDash([1.6, 1.2]); ctx.beginPath(); ctx.moveTo(cx - w, l.y); ctx.lineTo(cx + w, l.y); ctx.stroke(); ctx.setLineDash([]);
    if (l.text) label(ctx, l.text, cx - w + 1, l.y - 1, { size: 3.2, color: t.wallShade });
  }
  ctx.restore();
}

/**
 * One root: from a child (x0, y0) down to a parent (x1, y1), in the parent's family colour, so a
 * marriage shows as another colour joining. o = {width, grow 0..1 (drawn part), a}.
 */
export function root(ctx, x0, y0, x1, y1, color, o = {}) {
  const g = Math.max(0, Math.min(1, o.grow ?? 1)); if (!g) return;
  const ex = lerp(x0, x1, g), ey = lerp(y0, y1, g);
  ctx.save(); ctx.globalAlpha = o.a ?? 1; ctx.strokeStyle = color; ctx.lineWidth = o.width ?? 1.2; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(lerp(x0, x1, 0.85), y0 + (y1 - y0) * 0.25, ex, ey); ctx.stroke();
  ctx.restore();
}

/** A person in the roots: a medallion in the family colour with a wooden face (pale when dead). */
export function medal(ctx, x, y, r, color, o = {}) {
  const t = tokens();
  ellipse(ctx, x, y + 0.5, r + 0.9, r + 0.9, t.earthDark);
  ellipse(ctx, x, y, r + 0.7, r + 0.7, color);
  ellipse(ctx, x, y, r * 0.62, r * 0.62, o.dead ? t.hairOld : t.woodLight);
  ellipse(ctx, x - r * 0.2, y - r * 0.22, r * 0.2, r * 0.2, alpha(t.highlightRgb, 0.55));
}

/** A founder came from outside the story: a seed under the medallion instead of roots. */
export function founderSeed(ctx, x, y, k = 1) {
  const t = tokens();
  ctx.strokeStyle = t.leaf; ctx.lineWidth = 0.5 * k; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 3.4 * k); ctx.stroke();
  ellipse(ctx, x, y + 4.6 * k, 1.5 * k, 1.1 * k, t.wood); ellipse(ctx, x - 0.4 * k, y + 4.2 * k, 0.5 * k, 0.35 * k, t.woodLight);
  ellipse(ctx, x + 1.2 * k, y + 1.4 * k, 0.9 * k, 0.45 * k, t.leafLight);
}

/** Where a gene copy mutated on its way down: a small knot on the thread. */
export function knot(ctx, x, y, k = 1) {
  const t = tokens(); ellipse(ctx, x, y, 1.6 * k, 1.6 * k, t.card); ellipse(ctx, x, y, 0.9 * k, 0.9 * k, t.gene);
}

/** A gene copy's way down the roots: a stitched thread (gene colour, dashed cream centre), unlike any family root. */
export function geneThread(ctx, x0, y0, x1, y1, o = {}) {
  const t = tokens(), w = o.width ?? 1.6;
  root(ctx, x0, y0, x1, y1, t.gene, { width: w + 1.2, grow: o.grow });
  ctx.save(); ctx.setLineDash([1.4, 1.2]); root(ctx, x0, y0, x1, y1, t.card, { width: Math.max(0.4, w * 0.35), grow: o.grow }); ctx.restore();
}

/**
 * A hair-root bundle: everyone behind one great-great-grandparent, too many to draw one by one.
 * (x, y) = where it hangs (that ancestor's birth year); bottom = the y of the oldest birth in it.
 * Its thickness grows like √n (n = people in it), as an islet's area grows like its head count.
 * o = {grow 0..1, t (idle time: the hairs sway), a, hot (pointed at), phase}. Returns its half width.
 */
export function hairBundle(ctx, x, y, bottom, n, color, o = {}) {
  const t = tokens(), g = Math.max(0, Math.min(1, o.grow ?? 1)); if (!g) return 0;
  const sq = Math.sqrt(Math.max(1, n)), w = Math.min(7, 0.45 * sq + 0.8), strands = Math.max(3, Math.min(11, Math.round(sq)));
  const len = Math.max(6, bottom - y) * g, ph = o.phase || 0;
  ctx.save(); ctx.globalAlpha = (o.a ?? 1) * (o.hot ? 1 : 0.8); ctx.lineCap = 'round';
  for (let j = 0; j < strands; j++) {
    const u = j / (strands - 1), r = Math.sin(j * 12.9898 + ph) * 0.5 + 0.5;
    const sway = o.t != null ? Math.sin(o.t * 0.8 + j * 0.7 + ph) * 0.5 : 0;
    const x0 = x + (u - 0.5) * w * 0.5, x1 = x + (u - 0.5) * w * 2.2 + sway, y1 = y + len * (0.62 + 0.38 * r);
    ctx.strokeStyle = j % 3 === 1 ? shade(color, 0.8) : color; ctx.lineWidth = o.hot ? 0.5 : 0.32;
    ctx.beginPath(); ctx.moveTo(x0, y); ctx.bezierCurveTo(x0, y + len * 0.3, x1 - (u - 0.5) * 2, y1 - len * 0.3, x1, y1); ctx.stroke();
  }
  ellipse(ctx, x, y + 0.4, w * 0.42 + 0.5, 1.2, t.earthDark);
  ellipse(ctx, x, y, w * 0.42 + 0.3, 1, color);
  if (o.hot) { ctx.strokeStyle = t.card; ctx.lineWidth = 0.5; ctx.setLineDash([1.4, 1]); ctx.beginPath(); ctx.ellipse(x, y + len * 0.45, w * 1.2 + 2, len * 0.55 + 2, 0, 0, 7); ctx.stroke(); ctx.setLineDash([]); }
  ctx.restore();
  return w;
}

/** "+n" on a small wooden tag: the children who do not fit on the island's edge. */
export function moreTag(ctx, x, y, n, o = {}) {
  const t = tokens(), text = `+${n}`, size = o.size || 3.6;
  ctx.font = `600 ${size}px ${t.font}`; const w = ctx.measureText(text).width + 3.2;
  card(ctx, x - w / 2, y - size - 1.2, w, size + 2.4, { r: 1.4, lipH: 0.6, fill: t.woodLight, lip: t.wood });
  label(ctx, text, x, y - 0.4, { size, weight: 600, color: t.ink, align: 'center' });
}

/* ---------------- the Gazette (B7, M11): the newspaper stand, the paper boy, the paper sign ---------------- */
/**
 * The newspaper stand at the square: a small wooden kiosk with a striped awning and a rack of
 * papers, and beside it on the ground a pile of `papers` papers (one per issue printed so far;
 * drawn up to o.max, 40). (x, y) = the front-bottom middle of the counter; k = scale.
 */
export function newsStand(ctx, x, y, k = 1, papers = 0, o = {}) {
  const t = tokens(), n = Math.max(0, Math.min(o.max || 40, Math.round(papers)));
  shadow(ctx, x + 1.5 * k, y, 7.5 * k, 2 * k, 0.16);
  ctx.fillStyle = t.woodDark;                                                      // two posts
  ctx.fillRect(x - 4.2 * k, y - 11 * k, 0.7 * k, 11 * k); ctx.fillRect(x + 3.5 * k, y - 11 * k, 0.7 * k, 11 * k);
  ctx.fillStyle = t.wood; ctx.fillRect(x - 3.6 * k, y - 10.4 * k, 7.2 * k, 5.4 * k);   // the back board
  for (let i = 0; i < 3; i++) {                                                     // the rack: three papers on show
    const px = x - 3 * k + i * 2.2 * k, py = y - 9.6 * k + (i % 2) * 0.4 * k;
    ctx.fillStyle = t.card; ctx.fillRect(px, py, 1.8 * k, 2.4 * k);
    ctx.fillStyle = t.inkSoft; ctx.fillRect(px + 0.25 * k, py + 0.35 * k, 1.3 * k, 0.3 * k);
    ctx.fillStyle = t.wallShade; ctx.fillRect(px + 0.25 * k, py + 1 * k, 1.3 * k, 0.2 * k); ctx.fillRect(px + 0.25 * k, py + 1.5 * k, 1.3 * k, 0.2 * k);
  }
  poly(ctx, [[x - 4.8 * k, y - 4.6 * k], [x + 4.8 * k, y - 4.6 * k], [x + 4.8 * k, y], [x - 4.8 * k, y]], t.woodLight);   // the counter
  poly(ctx, [[x + 1.2 * k, y - 4.6 * k], [x + 4.8 * k, y - 4.6 * k], [x + 4.8 * k, y], [x + 1.2 * k, y]], shade(t.woodLight, 0.9));
  ctx.fillStyle = t.wood; ctx.fillRect(x - 5.2 * k, y - 5.1 * k, 10.4 * k, 0.8 * k);       // the counter's top plank
  for (let i = 0; i < 6; i++) {                                                     // the striped awning
    const x0 = x - 5.4 * k + i * 1.8 * k;
    poly(ctx, [[x0, y - 12.4 * k], [x0 + 1.8 * k, y - 12.4 * k], [x0 + 2 * k, y - 10.6 * k], [x0 + 0.2 * k, y - 10.6 * k]], i % 2 ? t.card : t.coral);
  }
  for (let i = 0; i < 6; i++) ellipse(ctx, x - 4.3 * k + i * 1.8 * k, y - 10.6 * k, 0.9 * k, 0.45 * k, i % 2 ? t.card : t.coral);   // the scalloped edge
  const px = x + 7.6 * k;                                                           // the pile, on the ground beside it
  if (n) shadow(ctx, px + 0.6 * k, y + 0.2 * k, 2.6 * k, 0.8 * k, 0.15);
  for (let i = 0; i < n; i++) {
    const py = y - i * 0.26 * k, dx = ((i * 7) % 5 - 2) * 0.12 * k;
    ctx.fillStyle = i % 5 === 4 ? t.wallShade : t.card; ctx.fillRect(px - 2.2 * k + dx, py - 0.26 * k, 4.4 * k, 0.24 * k);
    ctx.fillStyle = t.lip; ctx.fillRect(px - 2.2 * k + dx, py - 0.04 * k, 4.4 * k, 0.04 * k);
  }
}

/**
 * The paper boy: a child peg running with a satchel, one arm up waving a newspaper.
 * o = {fam, k, t (time: the wave and the hop), run (true: he hops), dir (1 right, -1 left)}. (x, y) = his feet.
 */
export function paperBoy(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, time = o.t || 0, dir = o.dir || 1, lift = o.run ? hop(time, 0, 0.9 * k) : 0;
  peg(ctx, x, y, { fam: o.fam ?? 2, child: true, k, lift });
  const yy = y - lift, sx = x + 0.6 * dir * k, sy = yy - 2.3 * k;                       // shoulder
  ellipse(ctx, x - 0.9 * dir * k, yy - 1.2 * k, 0.9 * k, 0.7 * k, t.wood);                // the satchel
  const a = -1.2 + 0.35 * Math.sin(time * 7);                                           // the waving arm
  const hx = sx + Math.cos(a) * 2.6 * k * dir, hy = sy + Math.sin(a) * 2.6 * k;
  ctx.strokeStyle = t.woodLight; ctx.lineWidth = 0.5 * k; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(hx, hy); ctx.stroke();
  ctx.save(); ctx.translate(hx, hy); ctx.rotate(0.25 * Math.sin(time * 7) * dir);        // the paper in his hand
  ctx.fillStyle = t.lip; ctx.fillRect(-1.1 * k, -2.5 * k + 0.25 * k, 2.2 * k, 2.6 * k);
  ctx.fillStyle = t.card; ctx.fillRect(-1.1 * k, -2.5 * k, 2.2 * k, 2.6 * k);
  ctx.fillStyle = t.inkSoft; ctx.fillRect(-0.8 * k, -2.2 * k, 1.6 * k, 0.35 * k);
  ctx.fillStyle = t.wallShade; ctx.fillRect(-0.8 * k, -1.5 * k, 1.6 * k, 0.2 * k); ctx.fillRect(-0.8 * k, -1 * k, 1.6 * k, 0.2 * k);
  ctx.restore();
}

/**
 * A small paper sign with a headline: the text wrapped to o.maxW (60) logical units, at most o.lines (2)
 * lines (an ellipsis when it is longer), size o.size (3). (x, y) = the bottom middle of the sign.
 * Returns {x, y, w, h} (the middle and size), for the hand.
 */
export function paperSign(ctx, x, y, text, o = {}) {
  const t = tokens(), size = o.size || 3, maxW = o.maxW || 60, most = o.lines || 2;
  ctx.font = `600 ${size}px ${t.font}`;
  const words = String(text).split(/\s+/), lines = [];
  let cur = '';
  for (const w of words) {
    const tryL = cur ? cur + ' ' + w : w;
    if (ctx.measureText(tryL).width <= maxW || !cur) cur = tryL; else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  if (lines.length > most) { lines.length = most; let l = lines[most - 1]; while (l && ctx.measureText(l + '…').width > maxW) l = l.slice(0, -1); lines[most - 1] = l.trimEnd() + '…'; }
  const w = Math.min(maxW, Math.max(...lines.map(l => ctx.measureText(l).width))) + 4, h = lines.length * (size + 1) + 2.4;
  const x0 = x - w / 2, y0 = y - h;
  card(ctx, x0, y0, w, h, { r: 0.8, lipH: 0.6 });
  poly(ctx, [[x0 + w - 2, y0], [x0 + w, y0], [x0 + w, y0 + 2]], t.wallShade);          // a folded corner
  lines.forEach((l, i) => label(ctx, l, x, y0 + 1.2 + size * 0.85 + i * (size + 1), { size, weight: 600, color: t.ink, align: 'center' }));
  return { x, y: y0 + h / 2, w, h };
}

/* ---------------- the rules, part 2 (M12): the ripple and the test tube ---------------- */
/**
 * The ripple's bead (T5): a small bright bead at fraction f (0..1) along a meadow path drawn by
 * path() between the same two points (the same sagging curve). o = {k (size), a (opacity)}.
 */
export function pathBead(ctx, x0, y0, x1, y1, f, o = {}) {
  const t = tokens(), k = o.k || 1, [cx, cy] = bend(x0, y0, x1, y1, o), g = 1 - f;
  const x = g * g * x0 + 2 * g * f * cx + f * f * x1, y = g * g * y0 + 2 * g * f * cy + f * f * y1;
  ctx.save(); ctx.globalAlpha = o.a ?? 1;
  ellipse(ctx, x, y, 1.6 * k, 1.1 * k, alpha(t.highlightRgb, 0.45));
  ellipse(ctx, x, y, 1.1 * k, 0.9 * k, t.woodDark); ellipse(ctx, x, y - 0.3 * k, 0.95 * k, 0.8 * k, t.woodLight);
  ctx.restore();
}

/**
 * The ripple's sign over a hut (T5): a small round plate with an arrow, up (green: the rule's
 * measure rose) or down (coral: it fell). (x, y) = the plate's middle; o = {k, a (opacity), lift}.
 */
export function rippleSign(ctx, x, y, dir, o = {}) {
  const t = tokens(), k = o.k || 1, r = 2 * k, up = dir === 'up' || dir > 0, col = up ? t.work : t.coral;
  y -= o.lift || 0;
  ctx.save(); ctx.globalAlpha = o.a ?? 1;
  ellipse(ctx, x, y + 0.5 * k, r, r, t.lip); ellipse(ctx, x, y, r, r, t.card);
  const s = up ? -1 : 1;                                     // the arrow's tip: up or down
  poly(ctx, [[x, y + s * 1.3 * k], [x - 1.1 * k, y + s * 0.1 * k], [x + 1.1 * k, y + s * 0.1 * k]], col);
  ctx.fillStyle = col; ctx.fillRect(x - 0.35 * k, up ? y : y - 1.2 * k, 0.7 * k, 1.2 * k);
  ctx.restore();
}

/**
 * The test tube on the meadow (T6): a small house under a glass bell, on a wooden base.
 * (x, y) = the base's middle; o = {k (scale), lift (hover)}.
 */
export function tubeHouse(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, l = o.lift || 0;
  shadow(ctx, x + 0.8 * k, y + 0.4 * k, 5.4 * k, 1.8 * k, 0.16);
  ellipse(ctx, x, y + 0.6 * k, 5 * k, 1.7 * k, t.woodDark);                       // the wooden base
  ellipse(ctx, x, y, 5 * k, 1.7 * k, t.wood);
  ctx.save(); ctx.translate(x, y - 0.3 * k - l); ctx.scale(k * 1.1, k * 1.1); house(ctx, 0, 0, 0); ctx.restore();
  ctx.save();                                                                    // the glass bell
  ctx.beginPath(); ctx.moveTo(x - 4.6 * k, y);
  ctx.bezierCurveTo(x - 4.8 * k, y - 9.5 * k - l, x + 4.8 * k, y - 9.5 * k - l, x + 4.6 * k, y);
  ctx.fillStyle = alpha(t.highlightRgb, 0.22); ctx.fill();
  ctx.strokeStyle = alpha(t.highlightRgb, 0.9); ctx.lineWidth = 0.35 * k; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x - 3.2 * k, y - 2 * k); ctx.quadraticCurveTo(x - 3.4 * k, y - 6 * k - l, x - 1.4 * k, y - 7.3 * k - l);
  ctx.strokeStyle = alpha(t.highlightRgb, 0.8); ctx.lineWidth = 0.5 * k; ctx.lineCap = 'round'; ctx.stroke();   // its shine
  ellipse(ctx, x, y - 7.6 * k - l, 0.7 * k, 0.45 * k, t.woodDark);                // the knob
  ctx.restore();
}

/**
 * A stack of logs (the test tube's work: a worker of the day carries one). (x, y) = the front
 * middle of the stack on the ground; n logs (1..10) piled in rows; k = scale.
 */
export function woodpile(ctx, x, y, n = 6, k = 1) {
  const t = tokens();
  shadow(ctx, x + 0.6 * k, y + 0.2 * k, 4.6 * k, 1.2 * k, 0.16);
  let i = 0;
  for (let row = 0; i < n; row++) {
    const inRow = Math.max(1, 4 - row);
    for (let j = 0; j < inRow && i < n; j++, i++) {
      const lx = x + (j - (inRow - 1) / 2) * 2.1 * k, ly = y - 0.9 * k - row * 1.7 * k;
      ctx.fillStyle = t.wood; ctx.fillRect(lx, ly - 0.85 * k, 2.2 * k, 1.7 * k);               // the log's side, going back
      ellipse(ctx, lx, ly, 0.95 * k, 0.85 * k, t.woodLight);                                  // its cut end
      ellipse(ctx, lx, ly, 0.45 * k, 0.4 * k, t.wood);
    }
  }
}

/**
 * The inside of a house seen from the front, its front wall taken away (the test tube's room):
 * a floor, the back and left walls with a window, a table (with o.bread loaves on it, 0..3), a
 * door on the right that opens to the yard, and the gable above. (x, y) = the front-left corner
 * of the floor; w, h = width and wall height in logical units. Returns {spot(u, v) -> [x, y]: a
 * point of the floor (u 0 left .. 1 right, v 0 front .. 1 back), door: [x, y]}.
 */
export function dollhouse(ctx, x, y, w, h, o = {}) {
  const t = tokens(), d = h * 0.9, dx = d * 0.6;
  const spot = (u, v) => [x + u * w + v * dx, y - v * d];
  const up = ([px, py], z) => [px, py - z];
  shadow(ctx, x + w / 2 + dx / 2, y + 0.8, w * 0.62, 2.2, 0.16);
  poly(ctx, [spot(0, 0), spot(1, 0), spot(1, 1), spot(0, 1)], t.woodLight);                               // the floor
  ctx.strokeStyle = alpha(t.shadowRgb, 0.12); ctx.lineWidth = 0.25;
  for (let j = 1; j < 6; j++) { const [ax, ay] = spot(j / 6, 0), [bx, by] = spot(j / 6, 1); ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke(); }
  poly(ctx, [spot(0, 1), spot(1, 1), up(spot(1, 1), h), up(spot(0, 1), h)], t.wallShade);                // the back wall, indoors
  poly(ctx, [spot(0, 0), spot(0, 1), up(spot(0, 1), h), up(spot(0, 0), h)], t.wall);                     // the left wall
  ctx.fillStyle = t.wood; ctx.fillRect(spot(0, 1)[0], spot(0, 1)[1] - 0.8, w, 0.8);                    // the skirting board
  const ridge = up(spot(0.5, 1), h + h * 0.55);                                                          // the gable over the back wall
  poly(ctx, [[up(spot(0, 1), h)[0] - 1.5, up(spot(0, 1), h)[1]], [up(spot(1, 1), h)[0] + 1.5, up(spot(1, 1), h)[1]], ridge], t.roof);
  poly(ctx, [ridge, [up(spot(1, 1), h)[0] + 1.5, up(spot(1, 1), h)[1]], up(spot(0.62, 1), h)], t.roofShade);
  const [wx, wy] = up(spot(0.2, 1), h * 0.75);                                                           // the window
  ctx.fillStyle = t.woodDark; ctx.fillRect(wx - 0.5, wy - 0.5, w * 0.16 + 1, h * 0.32 + 1);
  ctx.fillStyle = t.seaTop; ctx.fillRect(wx, wy, w * 0.16, h * 0.32);
  ctx.fillStyle = t.woodDark; ctx.fillRect(wx + w * 0.08 - 0.2, wy, 0.4, h * 0.32);
  /* the right wall with an open door to the yard */
  const a = spot(1, 0), b = spot(1, 1), d0 = spot(1, 0.3), d1 = spot(1, 0.7), dh = h * 0.7;
  poly(ctx, [a, d0, up(d0, dh), up(d1, dh), d1, b, up(b, h), up(a, h)], t.wallShade);
  poly(ctx, [d0, d1, up(d1, dh), up(d0, dh)], t.grass3);                                                // the yard seen through it
  poly(ctx, [d0, [d0[0] + 3, d0[1] + 1], [d0[0] + 3, d0[1] + 1 - dh], up(d0, dh)], t.wood);             // the door leaf, open
  const door = spot(1, 0.5);
  const [tx, ty] = spot(0.42, 0.62);                                                                       // the table
  ctx.fillStyle = t.woodDark; ctx.fillRect(tx - 3.4, ty - 2.6, 0.5, 2.6); ctx.fillRect(tx + 2.9, ty - 2.6, 0.5, 2.6);
  poly(ctx, [[tx - 4, ty - 2.6], [tx + 4, ty - 2.6], [tx + 4.8, ty - 3.8], [tx - 3.2, ty - 3.8]], t.wood);
  for (let i = 0; i < Math.min(3, Math.round(o.bread || 0)); i++) {                                       // bread on the table
    ellipse(ctx, tx - 1.6 + i * 1.9, ty - 3.6, 0.9, 0.55, t.food);
    ellipse(ctx, tx - 1.8 + i * 1.9, ty - 3.85, 0.35, 0.18, alpha(t.highlightRgb, 0.5));
  }
  return { spot, door };
}

/**
 * A cradle with a newborn in it (Adopt a newborn, G2). (x, y) = the middle of its rockers on the
 * ground; o = {k, rock (radians: how far it leans now), lift}. All alike: a cradle says nothing of its baby.
 */
export function cradle(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1;
  shadow(ctx, x + 0.6 * k, y + 0.2 * k, 6 * k, 1.6 * k, 0.16);
  ctx.save(); ctx.translate(x, y - (o.lift || 0)); ctx.rotate(o.rock || 0);
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.7 * k; ctx.lineCap = 'round';                 // the rocker
  ctx.beginPath(); ctx.moveTo(-5.4 * k, -1.2 * k); ctx.quadraticCurveTo(0, 1.2 * k, 5.4 * k, -1.2 * k); ctx.stroke();
  poly(ctx, [[-4.8 * k, -6.2 * k], [-3.6 * k, -7.6 * k], [5.6 * k, -7.6 * k], [4.8 * k, -6.2 * k]], t.wallShade);   // inside
  ellipse(ctx, -2.6 * k, -6.7 * k, 1.7 * k, 0.9 * k, t.card);                                  // the pillow
  ellipse(ctx, -2.5 * k, -7.2 * k, 1.15 * k, 1.15 * k, t.woodLight);                           // the head
  ellipse(ctx, -2.9 * k, -7.6 * k, 0.35 * k, 0.35 * k, alpha(t.highlightRgb, 0.6));
  poly(ctx, [[-1.1 * k, -6.2 * k], [-0.6 * k, -7.8 * k], [5 * k, -7.7 * k], [4.7 * k, -6.2 * k]], t.love);           // the blanket
  poly(ctx, [[-4.8 * k, -6.2 * k], [4.8 * k, -6.2 * k], [3.8 * k, -1 * k], [-3.8 * k, -1 * k]], t.wood);
  poly(ctx, [[0.8 * k, -6.2 * k], [4.8 * k, -6.2 * k], [3.8 * k, -1 * k], [0.8 * k, -1 * k]], shade(t.wood, 0.9));   // light from the top-left
  poly(ctx, [[-4.8 * k, -1 * k], [-4.8 * k, -10 * k], [-3.9 * k, -10 * k], [-3.6 * k, -1 * k]], t.woodDark);          // the head board
  ctx.restore();
}

/** A wooden post to stand on (the race of the newborns): its height h is a value. (x, y) = the middle of its foot; o = {w}. */
export function post(ctx, x, y, h, o = {}) {
  const t = tokens(), w = o.w || 8, ry = w * 0.2;
  shadow(ctx, x + w * 0.15, y, w * 0.75, ry * 1.2, 0.16);
  ctx.fillStyle = t.wood; ctx.fillRect(x - w / 2, y - h, w, h); ellipse(ctx, x, y, w / 2, ry, t.wood);
  ctx.save(); ctx.beginPath(); ctx.rect(x + w * 0.12, y - h, w * 0.38, h + ry); ctx.clip();
  ctx.fillStyle = shade(t.wood, 0.86); ctx.fillRect(x - w / 2, y - h, w, h); ellipse(ctx, x, y, w / 2, ry, shade(t.wood, 0.86)); ctx.restore();
  ellipse(ctx, x, y - h, w / 2, ry, t.woodLight);
}

/**
 * An easel with a paper (The next bet, G1). (x, y) = the ground between its feet; o = {k, curve: [0..1 heights
 * of the drawn guess] (none = a blank paper), flag (ready to reveal: a coral flag), t, lift}.
 */
export function easel(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, Y = y - (o.lift || 0);
  shadow(ctx, x + 0.8 * k, y, 6 * k, 1.5 * k, 0.16);
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.9 * k; ctx.lineCap = 'round';
  for (const [a, b] of [[0, -0.4], [-1.2, -4.6], [1.2, 4.6]]) { ctx.beginPath(); ctx.moveTo(x + a * k, Y - 16 * k); ctx.lineTo(x + b * k, Y - (b === -0.4 ? 1.4 * k : 0)); ctx.stroke(); }
  card(ctx, x - 6 * k, Y - 14.5 * k, 12 * k, 9 * k, { r: 1 * k, lipH: 0.6 * k, lip: t.wood });
  ctx.fillStyle = t.wood; ctx.fillRect(x - 6.6 * k, Y - 5 * k, 13.2 * k, 1.1 * k);                    // the shelf
  const pts = o.curve;
  if (pts && pts.length > 1) {
    ctx.strokeStyle = t.coral; ctx.lineWidth = 0.8 * k; ctx.lineJoin = 'round'; ctx.beginPath();
    pts.forEach((v, i) => { const px = x + (-4.6 + 9.2 * i / (pts.length - 1)) * k, py = Y - (6.8 + 6 * Math.max(0, Math.min(1, v))) * k; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
    ctx.stroke();
  }
  if (o.flag) flag(ctx, x + 5 * k, Y - 13 * k, t.coral, { k: 0.9 * k, t: o.t });
}

/**
 * A standing mirror with a peg looking into it (twin worlds, G3). (x, y) = the ground under its middle;
 * o = {k, t, lift, fam}. The reflection sways against the peg: the same person, not quite the same life.
 */
export function mirror(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, Y = y - (o.lift || 0), sw = o.t != null ? bob(o.t, 0, 0.5) * k : 0;
  shadow(ctx, x + 0.8 * k, y, 7 * k, 1.6 * k, 0.16);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - 5 * k, Y - 1.2 * k, 10 * k, 1.2 * k);
  ellipse(ctx, x, Y - 10 * k, 6.2 * k, 9.2 * k, t.woodDark); ellipse(ctx, x - 0.3 * k, Y - 10.2 * k, 5.8 * k, 8.8 * k, t.wood);
  ellipse(ctx, x, Y - 10 * k, 4.6 * k, 7.6 * k, t.skyWash);
  ctx.save(); ctx.beginPath(); ctx.ellipse(x, Y - 10 * k, 4.6 * k, 7.6 * k, 0, 0, 7); ctx.clip();
  ctx.fillStyle = alpha(t.highlightRgb, 0.45); ctx.beginPath(); ctx.moveTo(x - 5 * k, Y - 8 * k); ctx.lineTo(x + 1 * k, Y - 18 * k); ctx.lineTo(x + 3.4 * k, Y - 18 * k); ctx.lineTo(x - 5 * k, Y - 4 * k); ctx.fill();
  ctx.globalAlpha = 0.75; peg(ctx, x + 1 * k + sw, Y - 6 * k, { fam: o.fam ?? 0, k: 1.1 * k }); ctx.restore();
  peg(ctx, x - 5.5 * k - sw, y + 2.4 * k, { fam: o.fam ?? 0, k: 1.2 * k });
}

/**
 * A rack of levers (which knobs matter, T9): a wooden beam on two posts, four levers through it at different tilts,
 * one of them rocking slowly. (x, y) = the ground under its middle; o = {k, t (the rocking), lift}.
 */
export function leverRack(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, Y = y - (o.lift || 0), knobs = ["money", "body", "mind", "family"].map(topicColor);
  shadow(ctx, x, y, 8 * k, 1.6 * k, 0.16);
  ctx.fillStyle = t.woodDark; ctx.fillRect(x - 7 * k, Y - 5 * k, 1.2 * k, 5 * k); ctx.fillRect(x + 5.8 * k, Y - 5 * k, 1.2 * k, 5 * k);
  ctx.lineCap = 'round';
  [-0.5, 0.25, -0.15, 0.55].forEach((a, i) => {
    const bx = x + (-4.5 + i * 3) * k, by = Y - 5 * k, tilt = a + (i === 1 && o.t != null ? bob(o.t, 0, 0.35, 5) : 0);
    const ex = bx + Math.sin(tilt) * 6 * k, ey = by - Math.cos(tilt) * 6 * k;
    ctx.strokeStyle = t.woodLight; ctx.lineWidth = 0.7 * k; ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(ex, ey); ctx.stroke();
    ellipse(ctx, ex, ey, 1 * k, 1 * k, knobs[i] || t.wood);
  });
  ctx.fillStyle = t.wood; ctx.fillRect(x - 7.6 * k, Y - 6 * k, 15.2 * k, 2 * k);
  ctx.fillStyle = shade(t.wood, 0.86); ctx.fillRect(x - 7.6 * k, Y - 4.6 * k, 15.2 * k, 0.6 * k);
}

/**
 * A telescope on its three legs (the atlas, B9), looking up to the right. (x, y) = the ground under its middle;
 * o = {k, t (it sweeps slowly), lift}.
 */
export function telescope(ctx, x, y, o = {}) {
  const t = tokens(), k = o.k || 1, Y = y - (o.lift || 0), px = x, py = Y - 8 * k;
  shadow(ctx, x + 0.8 * k, y, 4.6 * k, 1.3 * k, 0.16);
  ctx.strokeStyle = t.woodDark; ctx.lineWidth = 0.8 * k; ctx.lineCap = 'round';
  for (const [dx, dy] of [[-3.4, 0], [3.4, 0], [0.3, 1.2]]) { ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(x + dx * k, Y + dy * k); ctx.stroke(); }
  ctx.save(); ctx.translate(px, py); ctx.rotate(-0.38 + (o.t != null ? bob(o.t, 0, 0.07, 6) : 0));
  ctx.fillStyle = t.woodLight; ctx.fillRect(-5 * k, -1 * k, 4 * k, 2 * k);
  ctx.fillStyle = t.wood; ctx.fillRect(-1.6 * k, -1.4 * k, 5 * k, 2.8 * k); ctx.fillStyle = shade(t.wood, 0.86); ctx.fillRect(-1.6 * k, 0.5 * k, 5 * k, 0.9 * k);
  ctx.fillStyle = t.woodDark; ctx.fillRect(-5.6 * k, -1.2 * k, 0.8 * k, 2.4 * k); ctx.fillRect(3.2 * k, -1.9 * k, 1.4 * k, 3.8 * k);
  ellipse(ctx, 4.6 * k, 0, 0.8 * k, 1.9 * k, t.skyWash); ctx.restore();
}
