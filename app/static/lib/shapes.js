/* Shapes: the only drawing code for data, on top of toy.js (docs/APP.md 8.5).
 * A panel or a room gets its numbers from the server and draws them with one of these.
 * Nothing here computes the model: it only maps numbers to the board. */
import * as toy from './toy.js';

const fmt = v => v == null ? '–' : Math.abs(v) >= 100 ? Math.round(v).toLocaleString('en').replace(/,/g, ' ')
  : Math.abs(v) >= 1 ? v.toFixed(2) : Math.abs(v) >= 0.01 ? v.toFixed(3) : v.toPrecision(2);
export { fmt as number };

/**
 * A curve board (the schoolroom's board, T3): a wooden board with its axes, the curves of
 * `data()` = {x, series: [{label, y, role}], xlabel, ylabel, xlog, xint, ymax, ymin, bars,
 * band: {lo, hi}, lines: [{x | y, label}]} and a hiker peg on the first curve, following the
 * mouse (or resting at o.rest() = an x value). role: "main" (the first), "also" (dashed),
 * "poor" / "rich" (thin lines of the poorest and richest fifth). band = a shaded strip around
 * the first curve (the middle 80 %). o.mark() = {x, label} puts a real person on the curve.
 * o.topic = the rule's topic (its colour), or o.color = a token name. Returns the stage.
 * Canvas: canvas.board (160 x 100).
 */
export function curveBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 16, x1 = 152, yb = 80, yt = 22;
  let cur = null;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.ylabel : '' });
    if (!d || !d.x || !d.x.length) { toy.label(c, o.waiting || 'reading the model…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const xs = d.x, n = xs.length, lx = v => d.xlog ? Math.log(v) : v, xf = v => d.xint ? String(Math.round(v)) : fmt(v);
    const xa = lx(xs[0]), xz = lx(xs[n - 1]);
    const all = [...d.series.flatMap(se => se.y), ...(d.band ? [...d.band.lo, ...d.band.hi] : [])].filter(v => v != null);
    let ymax = d.ymax ?? 0, ymin = d.ymin ?? 0;
    for (const v of all) { if (v > ymax) ymax = v; if (v < ymin) ymin = v; }
    for (const l of d.lines || []) if (l.y != null && l.y > ymax) ymax = l.y * 1.05;
    if (ymax === ymin) ymax = ymin + 1;
    const X = v => x0 + (lx(v) - xa) / ((xz - xa) || 1) * (x1 - x0);
    const Y = v => yb - Math.max(0, Math.min(1.08, (v - ymin) / (ymax - ymin))) * (yb - yt);
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt - 4); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    if (ymin < 0 && ymax > 0) { c.beginPath(); c.moveTo(x0, Y(0)); c.lineTo(x1, Y(0)); c.stroke(); }
    toy.label(c, fmt(ymax), x0 - 1.5, yt + 1, { size: 4, color: t.inkMuted, align: 'right' });
    toy.label(c, ymin ? fmt(ymin) : '0', x0 - 1.5, yb + 1, { size: 4, color: t.inkMuted, align: 'right' });
    toy.label(c, xf(xs[0]), x0, yb + 5.5, { size: 4, color: t.inkMuted });
    toy.label(c, xf(xs[n - 1]), x1, yb + 5.5, { size: 4, color: t.inkMuted, align: 'right' });
    toy.label(c, d.xlabel, (x0 + x1) / 2, yb + 11, { size: 4.4, color: t.inkSoft, align: 'center' });
    for (const l of d.lines || []) {                       // reference lines, dashed
      c.strokeStyle = t.inkMuted; c.lineWidth = 0.4; c.setLineDash([1.5, 1.2]); c.beginPath();
      if (l.y != null) { c.moveTo(x0, Y(l.y)); c.lineTo(x1, Y(l.y)); } else { c.moveTo(X(l.x), yt - 2); c.lineTo(X(l.x), yb); }
      c.stroke(); c.setLineDash([]);
      toy.label(c, l.label, l.y != null ? x1 : X(l.x) + 1, l.y != null ? Y(l.y) - 1.5 : yt, { size: 3.8, color: t.inkMuted, align: l.y != null ? 'right' : 'left' });
    }
    const col = o.topic ? toy.topicColor(o.topic) : t[o.color] || t.coral;
    if (d.band) {                                          // the middle of the people: a shaded strip
      c.save(); c.globalAlpha = 0.2; c.fillStyle = col; c.beginPath(); let started = false;
      d.band.hi.forEach((v, i) => { if (v == null) return; started ? c.lineTo(X(xs[i]), Y(v)) : c.moveTo(X(xs[i]), Y(v)); started = true; });
      for (let i = n - 1; i >= 0; i--) if (d.band.lo[i] != null) c.lineTo(X(xs[i]), Y(d.band.lo[i]));
      c.closePath(); c.fill(); c.restore();
    }
    const ROLE = { also: [t.inkMuted, 0.8, [2, 1.5]], poor: [t.school, 0.7, []], rich: [t.coral, 0.7, []] };
    let legend = 0;
    d.series.forEach((se, k) => {
      const role = se.role || (k ? 'also' : 'main'), [stroke, lw, dash] = role === 'main' ? [col, 1.3, []] : ROLE[role] || ROLE.also;
      c.strokeStyle = stroke; c.fillStyle = col; c.lineWidth = lw; c.lineJoin = 'round'; c.setLineDash(dash);
      if (d.bars && !k) { const bw = Math.max(0.6, (x1 - x0) / n * 0.7); se.y.forEach((v, i) => { if (v == null) return; c.fillRect(X(xs[i]) - bw / 2, Y(v), bw, yb - Y(v)); }); }
      else { c.beginPath(); let pen = false; se.y.forEach((v, i) => { if (v == null) { pen = false; return; } pen ? c.lineTo(X(xs[i]), Y(v)) : c.moveTo(X(xs[i]), Y(v)); pen = true; }); c.stroke(); }
      c.setLineDash([]);
      if (k) toy.label(c, se.label, x1, yt - 6 - 4.5 * legend++, { size: 3.8, color: stroke, align: 'right' });
    });
    /* the value of the first curve at x (between its points: straight line, as drawn) */
    const at = v => { const y = d.series[0].y; let i = 1; while (i < n - 1 && lx(xs[i]) < lx(v)) i++;
      const a = lx(xs[i - 1]), b = lx(xs[i]), f = Math.max(0, Math.min(1, (lx(v) - a) / ((b - a) || 1)));
      return y[i - 1] == null || y[i] == null ? (y[i] ?? y[i - 1]) : y[i - 1] + f * (y[i] - y[i - 1]); };
    const inv = px => { const f = (px - x0) / (x1 - x0), v = xa + f * (xz - xa); return d.xlog ? Math.exp(v) : v; };
    const mk = o.mark && o.mark();
    if (mk && mk.x != null && at(mk.x) != null) {
      const mx = Math.max(x0, Math.min(x1, X(mk.x))), my = Y(at(mk.x));
      toy.ring(c, mx, my, 3.2, { selected: true });
      toy.peg(c, mx, my, { fam: 4, k: 1.1 });
      toy.label(c, mk.label, mx, my - 8, { size: 4.2, weight: 600, color: t.ink, align: 'center' });
    }
    const m = s.mouse, inside = m && m.x > x0 - 4 && m.x < x1 + 4 && m.y > yt - 10;
    const rest = o.rest ? o.rest() : null, target = inside ? inv(Math.max(x0, Math.min(x1, m.x))) : rest ?? xs[Math.floor(n * 0.6)];
    const prev = cur; cur = cur == null || s.reduced ? target : (d.xlog ? Math.exp(toy.lerp(Math.log(cur), Math.log(target), 0.18)) : toy.lerp(cur, target, 0.18));
    const moving = prev != null && Math.abs(X(cur) - X(prev)) > 0.05, yv = at(cur);
    if (yv == null) return;
    toy.hiker(c, X(cur), Y(yv), { fam: 0, moving: moving && !s.reduced, t: s.t,
      text: `${d.xlabel.split(' (')[0]} ${xf(cur)}: ${fmt(yv)}`, x0: 4, x1: W - 4 });
  } });
}

/**
 * A series board (The years, B1 / B2): a curve board over the run's years. data() = a board of
 * /api/series/<id> (median line, its band, the poorest and richest fifth when split). The peg
 * stands at the shared year o.year() and follows the mouse while it is on the board.
 * o.topic = the series' topic (default: data().topic). Returns the stage. Canvas: canvas.board.
 */
export function seriesBoard(canvas, data, o = {}) {
  return curveBoard(canvas, () => { const d = data(); return d && { ...d, xint: true }; },
    { get topic() { const d = data(); return o.topic || (d && d.topic); }, rest: o.year, waiting: 'reading the run…' });
}
