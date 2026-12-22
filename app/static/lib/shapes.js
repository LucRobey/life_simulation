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
 * band: {lo, hi}, lines: [{x | y, label}], ylog, stack, colors} and a hiker peg on the first
 * curve, following the mouse (or resting at o.rest() = an x value; o.waiting = the words, or a function
 * giving them, while there is no data). role: "main" (the first),
 * "also" (dashed), "poor" / "rich" (thin lines of the poorest and richest fifth), "group" (group k
 * of `of` ordered groups: a thin line in the ramp of the topic colour, DESIGN.md §2.4c; one key
 * "first → last" at the top), "seed" (one seed of the world: faint; `world: "other"` = a seed of
 * the compared world, faint and dashed), "other" (the compared world's mean: dashed, ink).
 * A series may carry error bars: lo / hi (one value per x) are drawn as whiskers with a dot; `dots`
 * = no line between them; its own `x` (a compared world's bins), drawn on the board's axis.
 * band = a shaded strip around the first curve (the middle 80 %); seed_band = the world's seed band
 * (mean ± sd over its seeds, B8), a second strip in stone. ylog = a logarithmic y axis. stack = the series
 * are shares of a whole, drawn as stacked bars (colors = one token name per layer, default the
 * topic's colour then wood and sky); the hiker stands on the first layer and reads every share.
 * o.mark() = {x, label} puts a real person on the curve.
 * o.topic = the rule's topic (its colour), or o.color = a token name; o.bandColor = a token name for
 * the band (default: the curve's colour). Returns the stage.
 * Canvas: canvas.board (160 x 100).
 */
export function curveBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 16, x1 = 152, yb = 80, yt = 22;
  let cur = null;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.ylabel : '' });
    if (!d || !d.x || !d.x.length) { toy.label(c, (typeof o.waiting === 'function' ? o.waiting() : o.waiting) || 'reading the model…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const xs = d.x, n = xs.length, lx = v => d.xlog ? Math.log(v) : v, xf = v => d.xint ? String(Math.round(v)) : fmt(v);
    const xa = lx(xs[0]), xz = lx(xs[n - 1]);
    /* stacked layers: the running sums (a missing share counts as 0) */
    const cum = d.stack ? d.series.reduce((acc, se, k) => [...acc, se.y.map((v, i) => (v ?? 0) + (k ? acc[k - 1][i] : 0))], []) : null;
    const all = [...(cum ? cum[cum.length - 1] : d.series.flatMap(se => se.y)), ...(d.band ? [...d.band.lo, ...d.band.hi] : [])]
      .filter(v => v != null && (!d.ylog || v > 0));
    let ymax = d.ylog ? -Infinity : d.ymax ?? 0, ymin = d.ylog ? Infinity : d.ymin ?? 0;
    for (const v of all) { if (v > ymax) ymax = v; if (v < ymin) ymin = v; }
    if (d.ylog && !(ymax > 0)) { ymin = 0.1; ymax = 1; }
    for (const l of d.lines || []) if (l.y != null && l.y > ymax) ymax = l.y * 1.05;
    if (ymax === ymin) ymax = d.ylog ? ymin * 10 : ymin + 1;
    const ly = v => d.ylog ? Math.log(v) : v;
    const X = v => x0 + (lx(v) - xa) / ((xz - xa) || 1) * (x1 - x0);
    const Y = v => yb - Math.max(0, Math.min(1.08, (ly(v) - ly(ymin)) / (ly(ymax) - ly(ymin)))) * (yb - yt);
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
      const left = l.y != null || X(l.x) > x1 - 32;          // an upright line near the right edge has its words on its left
      toy.label(c, l.label, l.y != null ? x1 : X(l.x) + (left ? -1 : 1), l.y != null ? Y(l.y) - 1.5 : yt, { size: 3.8, color: t.inkMuted, align: left ? 'right' : 'left' });
    }
    const col = o.topic ? toy.topicColor(o.topic) : t[o.color] || t.coral;
    if (d.band) {                                          // the middle of the people: a shaded strip
      c.save(); c.globalAlpha = 0.2; c.fillStyle = o.bandColor ? t[o.bandColor] : col; c.beginPath(); let started = false;
      d.band.hi.forEach((v, i) => { if (v == null) return; started ? c.lineTo(X(xs[i]), Y(v)) : c.moveTo(X(xs[i]), Y(v)); started = true; });
      for (let i = n - 1; i >= 0; i--) if (d.band.lo[i] != null) c.lineTo(X(xs[i]), Y(d.band.lo[i]));
      c.closePath(); c.fill(); c.restore();
    }
    const sb = d.seed_band || d.seedBand;
    if (sb) {                                              // the seeds' band (B8): mean ± sd of the world's seeds
      c.save(); c.globalAlpha = 0.28; c.fillStyle = t.stoneShade; c.beginPath(); let started = false;
      sb.hi.forEach((v, i) => { if (v == null) return; started ? c.lineTo(X(xs[i]), Y(v)) : c.moveTo(X(xs[i]), Y(v)); started = true; });
      for (let i = n - 1; i >= 0; i--) if (sb.lo[i] != null) c.lineTo(X(xs[i]), Y(sb.lo[i]));
      c.closePath(); c.fill(); c.restore();
    }
    const ROLE = { also: [t.inkMuted, 0.8, [2, 1.5]], poor: [t.school, 0.7, []], rich: [t.coral, 0.7, []], other: [t.inkSoft, 1, [2.4, 1.6]] };
    let legend = 0;
    const groups = d.series.filter(se => se.role === 'group');
    if (cum) {                                             // stacked shares: one bar per x, one layer per series
      const fills = d.series.map((se, k) => (d.colors && t[d.colors[k]]) || [col, t.wood, t.sky][k % 3]);
      const bw = Math.max(0.6, (x1 - x0) / n * 0.8);
      cum.forEach((top, k) => top.forEach((v, i) => {
        const lo = k ? cum[k - 1][i] : ymin;
        if (v > lo) { c.fillStyle = fills[k]; c.fillRect(X(xs[i]) - bw / 2, Y(v), bw, Y(lo) - Y(v)); }
      }));
      d.series.forEach((se, k) => {                        // the legend, a swatch before each name
        const w = (c.font = `500 3.8px ${t.font}`, c.measureText(se.label).width), lx0 = x1 - w;
        const yy = yt - 6 - 4.5 * (d.series.length - 1 - k);
        c.fillStyle = fills[k]; c.fillRect(lx0 - 3.6, yy - 2.6, 2.6, 2.6);
        toy.label(c, se.label, x1, yy, { size: 3.8, color: t.inkSoft, align: 'right' });
      });
    }
    else {
      /* faint things first (seeds), then the groups, then the main line and the compared world on top */
      const order = d.series.map((se, k) => [se, k]).sort(([a], [b]) => (a.role === 'seed' ? 0 : a.role === 'group' ? 1 : 2) - (b.role === 'seed' ? 0 : b.role === 'group' ? 1 : 2));
      for (const [se, k] of order) {
        const role = se.role || (k ? 'also' : 'main');
        let [stroke, lw, dash] = role === 'main' ? [col, 1.3, []] : ROLE[role] || ROLE.also, a = 1;
        if (role === 'group') [stroke, lw, dash] = [toy.rampColor(col, se.k || 1, se.of || 1), 0.75, []];
        if (role === 'seed') { [stroke, lw, dash] = [se.world === 'other' ? t.inkSoft : col, 0.45, se.world === 'other' ? [1.6, 1.2] : []]; a = 0.4; }
        const sx = se.x || xs; c.save(); c.globalAlpha = a; c.beginPath(); c.rect(x0 - 1, yt - 9, x1 - x0 + 2, yb - yt + 10); c.clip();
        c.strokeStyle = stroke; c.fillStyle = col; c.lineWidth = lw; c.lineJoin = 'round'; c.setLineDash(dash);
        if (d.bars && !k) { const bw = Math.max(0.6, (x1 - x0) / n * 0.7); se.y.forEach((v, i) => { if (v == null) return; c.fillRect(X(xs[i]) - bw / 2, Y(v), bw, yb - Y(v)); }); }
        else if (!se.dots) { c.beginPath(); let pen = false; se.y.forEach((v, i) => { if (v == null) { pen = false; return; } pen ? c.lineTo(X(sx[i]), Y(v)) : c.moveTo(X(sx[i]), Y(v)); pen = true; }); c.stroke(); }
        c.setLineDash([]);
        if (se.lo && se.hi) {                              // error bars: a whisker and a dot at each point
          c.lineWidth = 0.5;
          se.y.forEach((v, i) => { if (v == null || se.lo[i] == null || se.hi[i] == null) return;
            const xx = X(sx[i]); c.beginPath(); c.moveTo(xx, Y(se.lo[i])); c.lineTo(xx, Y(se.hi[i]));
            c.moveTo(xx - 0.8, Y(se.lo[i])); c.lineTo(xx + 0.8, Y(se.lo[i])); c.moveTo(xx - 0.8, Y(se.hi[i])); c.lineTo(xx + 0.8, Y(se.hi[i])); c.stroke();
            toy.ellipse(c, xx, Y(v), 1, 1, stroke); });
        }
        c.restore();
        if (k && role !== 'group' && role !== 'seed') toy.label(c, se.label, x1, yt - 6 - 4.5 * legend++, { size: 3.8, color: stroke, align: 'right' });
      }
      const seeds = d.series.filter(se => se.role === 'seed');
      if (seeds.length) toy.label(c, `faint: ${seeds.length} seeds`, x1, yt - 6 - 4.5 * legend++, { size: 3.6, color: t.inkMuted, align: 'right' });
      if (groups.length) {                                 // one key for the ordered groups: first → last, light → dark
        const a0 = groups[0].short || groups[0].label, a1 = groups[groups.length - 1].short || groups[groups.length - 1].label;
        const yy = yt - 6 - 4.5 * legend++, txt = `${a0} → ${a1}`;
        c.font = `500 3.6px ${t.font}`; const w = c.measureText(txt).width;
        toy.label(c, txt, x1, yy, { size: 3.6, color: t.inkSoft, align: 'right' });
        groups.forEach((g, j) => { c.fillStyle = toy.rampColor(col, g.k || j + 1, g.of || groups.length); c.fillRect(x1 - w - 2 - 3 * (groups.length - j), yy - 2.5, 2.6, 2.6); });
      }
    }
    /* the value of the first curve at x (between its points: straight line, as drawn) */
    const at = v => { const y = cum ? cum[0] : d.series[0].y; let i = 1; while (i < n - 1 && lx(xs[i]) < lx(v)) i++;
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
    const near = () => { let i = 0; for (let k = 1; k < n; k++) if (Math.abs(lx(xs[k]) - lx(cur)) < Math.abs(lx(xs[i]) - lx(cur))) i = k; return i; };
    const read = cum ? d.series.map(se => `${se.label} ${Math.round(100 * (se.y[near()] ?? 0))} %`).join(', ') : fmt(yv);
    toy.hiker(c, X(cur), Y(yv), { fam: 0, moving: moving && !s.reduced, t: s.t,
      text: `${d.xlabel.split(' (')[0]} ${xf(cur)}: ${read}`, x0: 4, x1: W - 4 });
  } });
}

/**
 * A series board (The years, B1 / B2 / B4 / B8): a curve board over the run's years. data() = a board of
 * /api/series/<id> (median line, its band; the groups of a split, role "group"; the seeds, role
 * "seed"; the compared world, role "other"; the seeds' band seed_band). The peg
 * stands at the shared year o.year() and follows the mouse while it is on the board.
 * o.topic = the series' topic (default: data().topic). Returns the stage. Canvas: canvas.board.
 */
export function seriesBoard(canvas, data, o = {}) {
  return curveBoard(canvas, () => { const d = data(); return d && { ...d, xint: true }; },
    { get topic() { const d = data(); return o.topic || (d && d.topic); }, rest: o.year, waiting: o.waiting || 'reading the run…' });
}

/**
 * The sentence under a board that compares two worlds (B8): diff = {d, n_a, n_b} | {too_few} from
 * /api/series. d is Welch's statistic in "seed spreads" (docs/ANALYSIS.md B8); flag = z_flag (3).
 * Returns a plain sentence (or '' when nothing is compared).
 */
export function compareSay(diff, flag = 3) {
  if (!diff) return '';
  if (diff.too_few) return `${diff.too_few} each: too few to tell a difference from luck (the band and d need at least 3 seeds per world).`;
  if (diff.d == null) return 'The two worlds cannot be compared on this board.';
  const big = Math.abs(diff.d) >= flag;
  return `d = ${diff.d >= 0 ? '+' : '−'}${Math.abs(diff.d).toFixed(1)} seed spreads (${diff.n_a} and ${diff.n_b} seeds): `
    + (big ? `a real difference (|d| ≥ ${flag}), this world ${diff.d > 0 ? 'above' : 'below'} the other.` : `no more than luck between seeds (|d| < ${flag}).`);
}

/**
 * Distributions moving (B3): one thin strip per year stacked from the first year (top) to the last
 * (bottom), x = the column's value (bins equal in ln c when log), darkness = the share of the people
 * in each bin that year; a "0" cell on the left for the exact zeros. The shown year's strip is ringed
 * and drawn again above as a histogram with a peg at its median. data() = {all: a body of
 * /api/dist/<column>, women?, men? (the same for group=sex_0, sex_1), mirror: bool}. With mirror the
 * histogram shows women above and men below the line (age gives the pyramid; heights are people when
 * the body has n per year, else shares). The year is o.year(), or the strip under the mouse.
 * o.topic = the colour. Canvas: canvas.board.tall (160 x 130).
 */
export function distBoard(canvas, data, o = {}) {
  const W = 160, H = 130, x0 = 24, x1 = 152, zx = 9, zw = 10, yt = 21, yh = 56, ys0 = 64, ys1 = 112;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const D = data(), d = D && D.all, c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    if (!d || !d.shares || !d.years.length) {
      toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
      toy.label(c, (D && D.say) || o.waiting || 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return;
    }
    const col = toy.topicColor(o.topic || d.topic), B = d.shares[0].length, bw = (x1 - x0) / B, ny = d.years.length;
    const m = s.mouse, rowH = (ys1 - ys0) / ny;
    const hoverRow = m && m.y >= ys0 && m.y < ys1 && m.x > zx - 2 && m.x < x1 + 2 ? Math.floor((m.y - ys0) / rowH) : null;
    const want = o.year ? o.year() : null;
    let yi = hoverRow != null ? hoverRow : want == null ? ny - 1 : d.years.reduce((b, y, i) => Math.abs(y - want) < Math.abs(d.years[b] - want) ? i : b, 0);
    yi = Math.max(0, Math.min(ny - 1, yi));
    toy.board(c, 2, 1, W - 4, H - 5, { title: `${d.title} · year ${d.years[yi]}` });
    let top = 1e-9; for (const r of d.shares) for (const v of r) if (v > top) top = v;
    /* the strips: one per year, darkness = share (the zero cell on the same scale, capped) */
    c.fillStyle = t.card2; c.fillRect(x0, ys0, x1 - x0, ys1 - ys0); c.fillRect(zx, ys0, zw, ys1 - ys0);
    c.fillStyle = col;
    for (let i = 0; i < ny; i++) {
      const y = ys0 + i * rowH, h = Math.max(rowH, 0.25), r = d.shares[i];
      for (let b = 0; b < B; b++) { if (!r[b]) continue; c.globalAlpha = Math.min(1, r[b] / top); c.fillRect(x0 + b * bw, y, bw + 0.05, h); }
      if (d.zero && d.zero[i]) { c.globalAlpha = Math.min(1, d.zero[i] / top); c.fillRect(zx, y, zw, h); }
    }
    c.globalAlpha = 1;
    c.strokeStyle = t.ink; c.lineWidth = 0.5; c.strokeRect(zx - 0.6, ys0 + yi * rowH - 0.6, x1 - zx + 1.2, Math.max(rowH, 0.25) + 1.2);
    toy.label(c, `year ${d.years[0]}`, x1, ys0 - 1.5, { size: 3.2, color: t.inkMuted, align: 'right' });
    toy.label(c, `year ${d.years[ny - 1]}`, x1, ys1 + 3.6, { size: 3.2, color: t.inkMuted, align: 'right' });
    /* the x axis: the bins' edges (or one value per bin) */
    if (d.values) { const every = Math.ceil(B / 8); d.values.forEach((v, b) => { if (b % every === 0) toy.label(c, fmt(v), x0 + (b + 0.5) * bw, ys1 + 3.6, { size: 3.2, color: t.inkMuted, align: 'center' }); }); }
    else { toy.label(c, fmt(d.edges[0]), x0, ys1 + 3.6, { size: 3.2, color: t.inkMuted }); toy.label(c, fmt(d.edges[Math.floor(B / 2)]), x0 + (x1 - x0) / 2, ys1 + 3.6, { size: 3.2, color: t.inkMuted, align: 'center' }); }
    if (!d.values) toy.label(c, '0', zx + zw / 2, ys1 + 3.6, { size: 3.2, color: t.inkMuted, align: 'center' });
    toy.label(c, `${d.unit || d.title}${d.log ? ' (log axis)' : ''} · darker = more people that year`, (x0 + x1) / 2, ys1 + 9, { size: 3.6, color: t.inkSoft, align: 'center' });
    /* the shown year as a histogram (mirrored: women above, men below) */
    const mir = D.mirror && D.women && D.men && D.women.shares && D.men.shares;
    const parts = mir ? [[D.women, -1, 1], [D.men, 1, 2]] : [[d, -1, 0]];
    const mid = mir ? (yt + yh) / 2 : yh, room = mir ? (yh - yt) / 2 : yh - yt;
    const val = (g, i, b) => { const sh = b < 0 ? g.zero && g.zero[i] : g.shares[i][b]; return (sh || 0) * (mir && g.n ? g.n[i] : 1); };
    let hmax = 1e-9;
    for (const [g] of parts) for (let i = 0; i < g.shares.length; i++) for (let b = d.values ? 0 : -1; b < B; b++) { const v = val(g, i, b); if (v > hmax) hmax = v; }
    c.strokeStyle = t.wallShade; c.lineWidth = 0.4; c.beginPath(); c.moveTo(zx, mid); c.lineTo(x1, mid); c.stroke();
    let hot = null;
    for (const [g, dir, k] of parts) {
      const gi = Math.min(yi, g.shares.length - 1);
      c.fillStyle = k ? toy.rampColor(col, k, 2) : col;
      for (let b = d.values ? 0 : -1; b < B; b++) {
        const v = val(g, gi, b), h = v / hmax * room * 0.95, x = b < 0 ? zx : x0 + b * bw, w = b < 0 ? zw : bw;
        if (h > 0) c.fillRect(x + 0.15, dir < 0 ? mid - h : mid, w - 0.3, h);
        if (m && m.y > yt && m.y < yh + 2 && m.x >= x && m.x < x + w && (!mir || (dir < 0) === (m.y < mid))) hot = { b, x: x + w / 2, y: dir < 0 ? mid - h : mid + h, g, gi, k };
      }
    }
    if (mir) { toy.label(c, 'women', x1, yt + 3, { size: 3.4, color: t.inkSoft, align: 'right' }); toy.label(c, 'men', x1, yh - 1, { size: 3.4, color: t.inkSoft, align: 'right' }); }
    /* the peg at the median of the shown year (everyone) */
    const q = d.q50 && d.q50[yi];
    if (q != null) {
      let px;
      if (q === 0 && !d.values) px = zx + zw / 2;
      else if (d.values) { const b = d.values.findIndex(v => v >= q); px = x0 + ((b < 0 ? B - 1 : b) + 0.5) * bw; }
      else {
        const L = v => d.log ? Math.log(Math.max(v, 1e-12)) : v, e0 = L(d.edges[0]), e1 = L(d.edges[B]);
        px = x0 + Math.max(0, Math.min(1, (L(q) - e0) / ((e1 - e0) || 1))) * (x1 - x0);
      }
      toy.peg(c, px, mid, { fam: 0, k: 0.9 });
      if (!hot) tag(c, `median ${fmt(q)}${d.unit ? ' ' + d.unit : ''}`, px, mid - 8, W);
    }
    if (hot) {
      const who = hot.k === 1 ? 'women, ' : hot.k === 2 ? 'men, ' : '';
      const range = hot.b < 0 ? 'exactly 0' : d.values ? `${fmt(d.values[hot.b])}` : `${fmt(d.edges[hot.b])} to ${fmt(d.edges[hot.b + 1])}`;
      const sh = (hot.b < 0 ? hot.g.zero[hot.gi] : hot.g.shares[hot.gi][hot.b]) || 0;
      tag(c, `${who}${range}: ${Math.round(100 * sh)} %${mir && hot.g.n ? ` (${Math.round(sh * hot.g.n[hot.gi])} people)` : ''}`, hot.x, Math.max(yt + 8, hot.y), W);
    }
  } });
}

/**
 * One custom over the generations (P7, a small board): data() = a custom of /api/customs: {title,
 * unit, topic, windows: [{from, to, n, value, se}], slope, se, z}. One dot per window of years at its
 * middle with ±1.96 se, and the trend: the weighted least-squares line the server fitted (its slope
 * per generation, drawn through the weighted mean of the windows, where a WLS line passes).
 * The line is in the topic colour when |z| ≥ o.flag (3), grey and dashed otherwise. Canvas: canvas.board.
 */
export function customsBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 20, x1 = 152, yt = 20, yb = 80;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    const ws = d && d.windows ? d.windows.filter(w => w.value != null) : [];
    if (!ws.length) { toy.label(c, (d && d.say) || 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const mids = ws.map(w => (w.from + w.to) / 2), gen = ws[0].to - ws[0].from || 30;
    let lo = Infinity, hi = -Infinity;
    for (const w of ws) { lo = Math.min(lo, w.value - 1.96 * (w.se || 0)); hi = Math.max(hi, w.value + 1.96 * (w.se || 0)); }
    const pad = (hi - lo) * 0.1 || Math.abs(hi) * 0.1 || 1; lo -= pad; hi += pad;
    const xa = ws[0].from, xz = ws[ws.length - 1].to;
    const X = v => x0 + (v - xa) / ((xz - xa) || 1) * (x1 - x0), Y = v => yb - (v - lo) / ((hi - lo) || 1) * (yb - yt);
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt - 3); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    toy.label(c, fmt(hi), x0 - 1.5, yt + 1, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, fmt(lo), x0 - 1.5, yb + 1, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, `year ${xa}`, x0, yb + 5, { size: 3.6, color: t.inkMuted });
    toy.label(c, `year ${xz}`, x1, yb + 5, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, `${d.unit}, one dot per ${gen} years (± 1.96 se)`, (x0 + x1) / 2, yb + 10, { size: 3.8, color: t.inkSoft, align: 'center' });
    const col = toy.topicColor(o.topic || d.topic), big = Math.abs(d.z || 0) >= (o.flag || 3);
    if (d.slope != null) {                                 // the server's trend, through the weighted mean of the windows
      let sw = 0, sx = 0, sy = 0;
      ws.forEach((w, i) => { const wt = w.se ? 1 / (w.se * w.se) : 1; sw += wt; sx += wt * mids[i]; sy += wt * w.value; });
      const mx = sx / sw, my = sy / sw, k = d.slope / gen;
      c.strokeStyle = big ? col : t.stoneShade; c.lineWidth = 0.8; c.setLineDash(big ? [] : [2, 1.5]);
      c.beginPath(); c.moveTo(X(xa), Y(my + k * (xa - mx))); c.lineTo(X(xz), Y(my + k * (xz - mx))); c.stroke(); c.setLineDash([]);
    }
    const m = s.mouse; let hot = null;
    ws.forEach((w, i) => {
      const x = X(mids[i]);
      c.strokeStyle = t.inkSoft; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x, Y(w.value - 1.96 * w.se)); c.lineTo(x, Y(w.value + 1.96 * w.se)); c.stroke();
      toy.ellipse(c, x, Y(w.value), 1.3, 1.3, t.ink);
      if (m && Math.abs(m.x - x) < (x1 - x0) / ws.length / 2 && m.y > yt - 6 && m.y < yb) hot = { w, x };
    });
    if (hot) { toy.peg(c, hot.x, Y(hot.w.value) - 1, { fam: 0, k: 0.8 }); tag(c, `${hot.w.from}–${hot.w.to}: ${fmt(hot.w.value)} ± ${fmt(1.96 * hot.w.se)} (${hot.w.n} units)`, hot.x, Y(hot.w.value) - 6, W); }
    else if (d.z != null) toy.label(c, `z = ${d.z >= 0 ? '+' : '−'}${Math.abs(d.z).toFixed(1)}`, x1, yt - 3, { size: 3.8, weight: 600, color: big ? t.ink : t.inkMuted, align: 'right' });
  } });
}

/**
 * By generation (P7's room): data() = /api/generations: {column, title?, unit?, rows: [{g, mean, se, n}]}.
 * One dot per generation (0 = the founders) with ±1.96 se, joined by a thin line; the hiker reads it.
 * A curve board with error bars. o.title = the column's name when the body has none. Canvas: canvas.board.
 */
export function generationBoard(canvas, data, o = {}) {
  return curveBoard(canvas, () => {
    const d = data(); if (!d || !d.rows) return null;
    const r = d.rows.filter(x => x.mean != null), name = d.title || (o.title && o.title()) || d.column;
    return { x: r.map(x => x.g), xint: true, xlabel: 'generation (0 = the founders)', ylabel: `${name}${d.unit ? ', ' + d.unit : ''}: mean of a lifetime`,
      series: [{ label: 'mean', y: r.map(x => x.mean), lo: r.map(x => x.mean - 1.96 * x.se), hi: r.map(x => x.mean + 1.96 * x.se), role: 'main' }] };
  }, { topic: o.topic, rest: o.rest, waiting: 'reading the run…' });
}

/**
 * One column against another (P4, the workbench's "Draw a new chart"): data() = /api/relation:
 * {xlabel, ylabel, xlog, x, y, lo, hi, other?: {x, y}}. The mean of y in each bin of x, its band
 * ± 1.96 clustered se (lo, hi), and the compared world's means dashed (o.otherLabel names it).
 * A curve board. Canvas: canvas.board.
 */
export function relationBoard(canvas, data, o = {}) {
  return curveBoard(canvas, () => {
    const d = data(); if (!d || !d.x) return null;
    const ys = [{ label: 'mean in each bin', y: d.y, role: 'main' }];
    if (d.other && d.other.x) ys.push({ label: (o.otherLabel && o.otherLabel()) || 'the other world', x: d.other.x, y: d.other.y, role: 'other' });
    return { x: d.x, xlog: d.xlog, xlabel: d.xlabel, ylabel: d.ylabel, band: d.lo && d.hi ? { lo: d.lo, hi: d.hi } : null, series: ys,
      ymin: Math.min(0, ...[...d.lo || d.y].filter(v => v != null)) };
  }, { topic: o.topic, color: o.color || 'sky', waiting: o.waiting || 'reading the run…' });
}

/**
 * The fitness landscape (P2): data() = /api/landscape: {trait, bins: [{lo, hi, w, se, n}]}. Relative
 * fitness ω̄ per bin of the trait (± 1.96 se), at each bin's middle; the dashed line at 1 is "no
 * selection". o.name() = the trait's name. A curve board with error bars. Canvas: canvas.board.
 */
export function landscapeBoard(canvas, data, o = {}) {
  return curveBoard(canvas, () => {
    const d = data(); if (!d || !d.bins || !d.bins.length) return null;
    const b = d.bins, w = b.map(x => x.w);
    return { x: b.map(x => (x.lo + x.hi) / 2), xlabel: (o.name && o.name()) || d.trait, ylabel: 'relative fitness ω (children who reached 18 ÷ their cohort\'s mean)',
      ymin: Math.min(0.8, ...b.map(x => x.w - 2 * x.se)), ymax: Math.max(1.2, ...b.map(x => x.w + 2 * x.se)), lines: [{ y: 1, label: 'no selection' }],
      series: [{ label: 'ω̄', y: w, lo: b.map(x => x.w - 1.96 * x.se), hi: b.map(x => x.w + 1.96 * x.se), role: 'main' }] };
  }, { topic: o.topic || 'genes', waiting: 'reading the run…' });
}

const ORD = ['1st', '2nd', '3rd', '4th', '5th'];
/**
 * A matrix board (the mobility room, B5): data() = {P (q x q, rows sum to 1), counts, rows, cols
 * (axis names), side: {x, y, xlabel, ylabel, at} (a small curve beside the matrix: one point per
 * era, null = not enough data; `at` = the index of the era shown)}. Cell colour intensity = P_qr
 * (the topic's colour), its value in the cell, the diagonal ringed. A peg stands on the cell under
 * the mouse (else on o.rest() = [q, r]) and says "parents in the 2nd fifth -> 31 % of children in
 * the 1st". o.topic = the colour. Returns the stage. Canvas: canvas.board (160 x 100).
 */
export function matrixBoard(canvas, data, o = {}) {
  const W = 160, H = 100, mx = 24, my = 20, cell = 12;
  let cur = null;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title || '' : '' });
    if (!d || !d.P) { toy.label(c, (d && d.say) || o.waiting || 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const q = d.P.length, col = o.topic ? toy.topicColor(o.topic) : t.coral, top = Math.max(0.5, ...d.P.flat());
    toy.label(c, d.cols, mx + q * cell / 2, my - 2, { size: 3.6, color: t.inkSoft, align: 'center' });
    c.save(); c.translate(mx - 15, my + q * cell / 2); c.rotate(-Math.PI / 2);
    toy.label(c, d.rows, 0, 0, { size: 3.6, color: t.inkSoft, align: 'center' }); c.restore();
    for (let i = 0; i < q; i++) {
      toy.label(c, ORD[i] || i + 1, mx - 1.5, my + i * cell + cell / 2 + 1.3, { size: 3.4, color: t.inkMuted, align: 'right' });
      toy.label(c, ORD[i] || i + 1, mx + i * cell + cell / 2, my + q * cell + 4.2, { size: 3.4, color: t.inkMuted, align: 'center' });
      for (let j = 0; j < q; j++) {
        const v = d.P[i][j], x = mx + j * cell, y = my + i * cell;
        c.fillStyle = t.card2; c.fillRect(x + 0.4, y + 0.4, cell - 0.8, cell - 0.8);
        c.save(); c.globalAlpha = Math.min(1, v / top); c.fillStyle = col; c.fillRect(x + 0.4, y + 0.4, cell - 0.8, cell - 0.8); c.restore();
        if (i === j) { c.strokeStyle = t.ink; c.lineWidth = 0.5; c.strokeRect(x + 0.9, y + 0.9, cell - 1.8, cell - 1.8); }
        toy.label(c, `${Math.round(100 * v)}`, x + cell / 2, y + cell / 2 + 1.4, { size: 3.6, weight: 600, color: v / top > 0.6 ? t.onAccent : t.ink, align: 'center' });
      }
    }
    toy.label(c, 'in % of each row', mx + q * cell / 2, my + q * cell + 9, { size: 3.4, color: t.inkMuted, align: 'center' });
    /* the side curve: one point per era */
    const sd = d.side;
    if (sd && sd.x && sd.x.length) {
      const sx0 = mx + q * cell + 18, sx1 = W - 8, sy0 = my + 6, sy1 = my + q * cell - 4;
      const ys = sd.y.filter(v => v != null), smax = Math.max(1, ...ys) * 1.1, n = sd.x.length;
      const SX = k => n > 1 ? sx0 + k / (n - 1) * (sx1 - sx0) : (sx0 + sx1) / 2, SY = v => sy1 - v / smax * (sy1 - sy0);
      toy.label(c, sd.ylabel, sx0 - 4, my - 2, { size: 3.6, color: t.inkSoft });
      c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(sx0 - 3, sy0 - 2); c.lineTo(sx0 - 3, sy1); c.lineTo(sx1 + 2, sy1); c.stroke();
      toy.label(c, fmt(smax), sx0 - 4, sy0 + 1, { size: 3.2, color: t.inkMuted, align: 'right' });
      toy.label(c, '0', sx0 - 4, sy1 + 1, { size: 3.2, color: t.inkMuted, align: 'right' });
      c.strokeStyle = col; c.lineWidth = 1; c.beginPath(); let pen = false;
      sd.y.forEach((v, k) => { if (v == null) { pen = false; return; } pen ? c.lineTo(SX(k), SY(v)) : c.moveTo(SX(k), SY(v)); pen = true; }); c.stroke();
      sd.y.forEach((v, k) => {
        if (v != null) { c.fillStyle = k === sd.at ? t.ink : col; c.beginPath(); c.arc(SX(k), SY(v), k === sd.at ? 1.4 : 0.9, 0, 7); c.fill(); }
        toy.label(c, String(sd.x[k]), SX(k), sy1 + 4.2, { size: 3, color: k === sd.at ? t.ink : t.inkMuted, align: 'center' });
      });
      toy.label(c, sd.xlabel, (sx0 + sx1) / 2, sy1 + 9, { size: 3.4, color: t.inkMuted, align: 'center' });
    }
    /* the peg on the cell under the mouse (else at rest) */
    const m = s.mouse, hit = m && m.x > mx && m.x < mx + q * cell && m.y > my && m.y < my + q * cell
      ? [Math.floor((m.y - my) / cell), Math.floor((m.x - mx) / cell)] : (o.rest ? o.rest() : null) || [0, 0];
    const tx = mx + hit[1] * cell + cell / 2, ty = my + hit[0] * cell + cell * 0.8;
    const moving = cur && (Math.abs(cur.x - tx) > 0.1 || Math.abs(cur.y - ty) > 0.1);
    cur = !cur || s.reduced ? { x: tx, y: ty } : { x: toy.lerp(cur.x, tx, 0.2), y: toy.lerp(cur.y, ty, 0.2) };
    toy.ring(c, tx, my + hit[0] * cell + cell / 2, cell * 0.62, { selected: true });
    toy.hiker(c, cur.x, cur.y, { fam: 4, moving: moving && !s.reduced, t: s.t, x0: 4, x1: W - 4,
      text: `parents in the ${ORD[hit[0]]} fifth → ${Math.round(100 * d.P[hit[0]][hit[1]])} % of children in the ${ORD[hit[1]]}` });
  } });
}

/* ---------------- the findings (M5) ---------------- */
/** The readout tag of a hovered mark: a sky card with one line, kept inside the board. */
function tag(c, text, x, y, W) {
  const t = toy.tokens(), size = 3.8; c.font = `500 ${size}px ${t.font}`;
  const w = c.measureText(text).width + 6, bx = Math.max(3, Math.min(W - 3 - w, x - w / 2)), by = Math.max(1, y - 10);
  toy.card(c, bx, by, w, 7, { r: 2.5, lipH: 0.8, fill: t.skyWash });
  toy.label(c, text, bx + 3, by + 5, { size, color: t.ink });
}

/**
 * A gene's fate (P1): the mean of each generation inside its drift funnel. data() = the `funnel`
 * part of /api/genes/fate/<gene>: {x (middle birth year of each generation), series: [{label, y}],
 * band: {lo, hi} (the founders' mean ± 2σ_k), lines: [{y: founders' mean}], xlabel, ylabel}.
 * The peg stands at o.at() (an x value: the shared year's generation) and follows the mouse.
 * The funnel is grey (stone), the mean is in the Genes colour. Canvas: canvas.board.
 */
export function funnelBoard(canvas, data, o = {}) {
  return curveBoard(canvas, () => { const d = data(); return d && { ...d, xint: true }; },
    { topic: o.topic || 'genes', bandColor: 'stoneShade', rest: o.at, waiting: 'reading the run…' });
}

/**
 * z-scores as bars (P1): data() = {labels, z, flag, grey, ylabel, names?}. A bar is grey when
 * |z| < grey (chance alone), in the Genes colour otherwise; dashes at ±flag (the flag for selection).
 * The peg stands on the bar under the mouse, or on bar o.at() (an index). Canvas: canvas.board.
 */
export function zBars(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 16, x1 = 154, yt = 18, yb = 82;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.ylabel || 'z-score' : '' });
    if (!d || !d.z || !d.z.length) { toy.label(c, 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const n = d.z.length, top = Math.max(d.flag * 1.25, ...d.z.filter(v => v != null).map(v => Math.abs(v) * 1.1));
    const Y = v => (yt + yb) / 2 - v / top * (yb - yt) / 2, bw = (x1 - x0) / n, mid = Y(0);
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt - 2); c.lineTo(x0, yb); c.moveTo(x0, mid); c.lineTo(x1, mid); c.stroke();
    c.strokeStyle = t.inkMuted; c.lineWidth = 0.4; c.setLineDash([1.5, 1.2]);
    for (const v of [d.flag, -d.flag]) { c.beginPath(); c.moveTo(x0, Y(v)); c.lineTo(x1, Y(v)); c.stroke(); }
    c.setLineDash([]);
    toy.label(c, `+${d.flag}`, x0 - 1.5, Y(d.flag) + 1.3, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, `−${d.flag}`, x0 - 1.5, Y(-d.flag) + 1.3, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, '0', x0 - 1.5, mid + 1.3, { size: 3.6, color: t.inkMuted, align: 'right' });
    const m = s.mouse, hot = m && m.x > x0 && m.x < x1 && m.y > yt - 8 ? Math.floor((m.x - x0) / bw) : o.at ? o.at() : null;
    const col = toy.topicColor(o.topic || 'genes'), every = Math.ceil(n / 12);
    d.z.forEach((v, i) => {
      const x = x0 + i * bw + bw * 0.15, w = bw * 0.7;
      if (i % every === 0) toy.label(c, d.labels[i], x + w / 2, yb + 5, { size: 3.2, color: t.inkMuted, align: 'center' });
      if (v == null) return;
      c.fillStyle = Math.abs(v) < d.grey ? t.stone : col;
      c.fillRect(x, Math.min(mid, Y(v)), w, Math.abs(Y(v) - mid));
    });
    if (hot != null && hot >= 0 && hot < n && d.z[hot] != null) {
      const v = d.z[hot], x = x0 + hot * bw + bw / 2, yv = v >= 0 ? Y(v) : mid;
      toy.peg(c, x, yv, { fam: 0, k: 1 });
      tag(c, `${(d.names || d.labels)[hot]}: z = ${fmt(v)}`, x, yv - 7, W);
    }
  } });
}

/**
 * Winners' character (P3): one row per trait, a dot at the winners' shift in standard deviations
 * (data().rows = [{label, value, se}]) with a bar of ±2 se; a dot outside its bar is in the Genes
 * colour, inside it is grey. data().title is written on the board. The hovered row gets a peg and
 * its numbers (o.unit after the value, default " SD"). Canvas: canvas.board.
 */
export function dotWhisker(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 40, x1 = 152, yt = 16, yb = 82;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d || !d.rows || !d.rows.length) { toy.label(c, 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const k = d.k || 2, rows = d.rows, n = rows.length;
    const span = Math.max(o.span || 0.5, ...rows.filter(r => r.value != null).map(r => Math.abs(r.value) + k * (r.se || 0))) * 1.08;
    const X = v => (x0 + x1) / 2 + v / span * (x1 - x0) / 2, dy = (yb - yt) / n, col = toy.topicColor(o.topic || 'genes');
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(X(0), yt - 3); c.lineTo(X(0), yb); c.stroke();
    toy.label(c, fmt(-span), x0, yb + 5, { size: 3.4, color: t.inkMuted });
    toy.label(c, '0', X(0), yb + 5, { size: 3.4, color: t.inkMuted, align: 'center' });
    toy.label(c, '+' + fmt(span), x1, yb + 5, { size: 3.4, color: t.inkMuted, align: 'right' });
    toy.label(c, d.xlabel || 'standard deviations from everyone', (x0 + x1) / 2, yb + 10, { size: 3.6, color: t.inkSoft, align: 'center' });
    const m = s.mouse, hot = m && m.y > yt && m.y < yb ? Math.floor((m.y - yt) / dy) : null;
    rows.forEach((r, i) => {
      const y = yt + (i + 0.5) * dy;
      toy.label(c, r.label, x0 - 3, y + 1.3, { size: 3.6, color: i === hot ? t.ink : t.inkSoft, align: 'right' });
      if (r.value == null) return;
      const big = Math.abs(r.value) > k * (r.se || 0);
      c.strokeStyle = big ? col : t.stoneShade; c.lineWidth = 0.6; c.beginPath();
      c.moveTo(X(r.value - k * r.se), y); c.lineTo(X(r.value + k * r.se), y); c.stroke();
      toy.ellipse(c, X(r.value), y, 1.5, 1.5, big ? col : t.stone);
    });
    if (hot != null && hot >= 0 && hot < n && rows[hot].value != null) {
      const r = rows[hot], y = yt + (hot + 0.5) * dy;
      toy.peg(c, X(r.value), y - 1.5, { fam: 0, k: 0.9 });
      tag(c, `${r.label}: ${r.value >= 0 ? '+' : ''}${fmt(r.value)}${o.unit ?? ' SD'} (± ${fmt(k * r.se)})`, X(r.value), y - 6, W);
    }
  } });
}

/**
 * One gene on the breeding bench (Z2): the children's histogram (data() = {name, lo, hi, counts,
 * mother, father, q10, q50, q90}) with the mother's peg (fam 0) and the father's peg (fam 2) at
 * their values, and small ticks at the children's 10th, 50th and 90th percentiles (the median
 * longer). The name is written on the left. Canvas: canvas.strip (160 x 18).
 */
export function stripHist(canvas, data, o = {}) {
  const W = 160, H = 18, x0 = 50, x1 = 152, yb = 13, yt = 3;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.card(c, 1, 0.5, W - 2, H - 2, { r: 3, lipH: 0.8 });
    if (!d) return;
    const X = v => x0 + (v - d.lo) / ((d.hi - d.lo) || 1) * (x1 - x0), most = Math.max(1, ...d.counts), bw = (x1 - x0) / d.counts.length;
    toy.label(c, d.name, 4, 9.5, { size: 3.6, weight: 600, color: t.ink });
    toy.label(c, fmt(d.lo), x0, yb + 3, { size: 2.6, color: t.inkMuted, align: 'center' });
    toy.label(c, fmt(d.hi), x1, yb + 3, { size: 2.6, color: t.inkMuted, align: 'center' });
    c.fillStyle = toy.topicColor(o.topic || 'genes');
    d.counts.forEach((k, i) => { const h = k / most * (yb - yt); c.fillRect(x0 + i * bw + 0.15, yb - h, bw - 0.3, h); });
    c.fillStyle = t.ink;
    for (const q of [d.q10, d.q50, d.q90]) c.fillRect(X(q) - 0.2, yb, 0.4, q === d.q50 ? 1.8 : 1);
    toy.peg(c, X(d.mother), yb, { fam: 0, k: 0.75, sex: 1 });
    toy.peg(c, X(d.father), yb, { fam: 2, k: 0.75 });
  } });
}

/**
 * A heat table (P1 joint gradients): rows x columns of numbers. data() = {title, rows (labels), cols
 * (labels), value[row][col], strength[row][col], foot: [one number per column] | null, footLabel}.
 * A cell is warm (coral) for a positive value and cool (sky) for a negative one; its opacity grows
 * with |strength| and stays pale below o.pale (2). The hovered cell is ringed and shows its numbers
 * (o.valueName, o.strengthName). Canvas: canvas.board.tall (160 x 130).
 */
export function heatTable(canvas, data, o = {}) {
  const W = 160, H = 130, x0 = 40, x1 = 154, yt = 18;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title || '' : '' });
    if (!d || !d.rows || !d.rows.length) { toy.label(c, 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const nr = d.rows.length + (d.foot ? 1 : 0), nc = d.cols.length, cw = (x1 - x0) / nc, ch = Math.min(7, (H - 10 - yt) / nr);
    const pale = o.pale ?? 2, every = Math.ceil(nc / 9);
    d.cols.forEach((lab, j) => { if (j % every === 0) toy.label(c, lab, x0 + (j + 0.5) * cw, yt - 2, { size: 2.8, color: t.inkMuted, align: 'center' }); });
    const m = s.mouse, hr = m ? Math.floor((m.y - yt) / ch) : -1, hc = m ? Math.floor((m.x - x0) / cw) : -1;
    d.rows.forEach((lab, i) => {
      const y = yt + i * ch;
      toy.label(c, lab, x0 - 2, y + ch * 0.72, { size: 3.3, color: i === hr ? t.ink : t.inkSoft, align: 'right' });
      d.cols.forEach((_, j) => {
        const v = d.value[i][j], st = d.strength[i][j];
        c.fillStyle = t.card2; c.fillRect(x0 + j * cw + 0.2, y + 0.2, cw - 0.4, ch - 0.4);
        if (v == null) return;
        c.save(); c.globalAlpha = Math.abs(st ?? 0) < pale ? 0.15 : Math.min(1, 0.3 + Math.abs(st) / 8);
        c.fillStyle = v >= 0 ? t.coral : t.sky; c.fillRect(x0 + j * cw + 0.2, y + 0.2, cw - 0.4, ch - 0.4); c.restore();
      });
    });
    if (d.foot) {
      const y = yt + d.rows.length * ch + 1;
      toy.label(c, d.footLabel || '', x0 - 2, y + ch * 0.72, { size: 3.3, color: t.inkSoft, align: 'right' });
      d.foot.forEach((v, j) => toy.label(c, v == null ? '–' : fmt(v), x0 + (j + 0.5) * cw, y + ch * 0.72, { size: 2.8, color: t.inkMuted, align: 'center' }));
    }
    if (hr >= 0 && hr < d.rows.length && hc >= 0 && hc < nc && d.value[hr][hc] != null) {
      const x = x0 + (hc + 0.5) * cw, y = yt + hr * ch;
      toy.ring(c, x, y + ch / 2, cw / 2, { ry: ch / 2, selected: true });
      tag(c, `${d.rows[hr]}, ${d.cols[hc]}: ${o.valueName || 'value'} ${fmt(d.value[hr][hc])}, ${o.strengthName || 'strength'} ${fmt(d.strength[hr][hc])}`, x, y, W);
    }
  } });
}

/**
 * The family river (Z3, APP.md 9.3): one strand per person of a family. data() = {title, years: [y0, y1],
 * pid, strands: [{id, full, years, rank, died, name?, H?, partners?: [{year, id, name, surname}]}]}.
 * x = year, height = wealth rank (0 at the bottom, 1 at the top). A full strand is coloured by
 * happiness H year by year (toy.happyColor), the person in focus thicker; the others are thin and
 * grey. A dot at a death, a small ring where a partner joins. The peg stands on the strand of
 * o.focus() (default data().pid) at o.year(). Pointing at a full strand (or a ring) says who and
 * when; a click calls o.onPick(strand id) or o.onPartner(partner). Canvas: canvas.board.wide (240 x 130).
 */
export function riverBoard(canvas, data, o = {}) {
  const W = 240, H = 130, x0 = 20, x1 = 232, yt = 16, yb = 110;
  let hot = null;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title || '' : '' });
    if (!d || !d.strands) { toy.label(c, 'reading the run…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); hot = null; return; }
    const [ya, yz] = d.years, X = v => x0 + (v - ya) / ((yz - ya) || 1) * (x1 - x0), Y = v => yb - v * (yb - yt);
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt - 3); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    toy.label(c, 'richest', x0 - 1.5, yt + 1, { size: 3.4, color: t.inkMuted, align: 'right' });
    toy.label(c, 'poorest', x0 - 1.5, yb + 1, { size: 3.4, color: t.inkMuted, align: 'right' });
    toy.label(c, `year ${ya}`, x0, yb + 5.5, { size: 3.6, color: t.inkMuted });
    toy.label(c, `year ${yz}`, x1, yb + 5.5, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, 'year · height = wealth rank · colour = happiness', (x0 + x1) / 2, yb + 10, { size: 3.8, color: t.inkSoft, align: 'center' });
    const focus = o.focus ? o.focus() : d.pid;
    c.lineCap = 'round'; c.lineJoin = 'round';
    c.save(); c.globalAlpha = 0.25; c.strokeStyle = t.inkMuted; c.lineWidth = 0.3;
    for (const sd of d.strands) {                          // thin and grey first
      if (sd.full) continue;
      c.beginPath(); let pen = false;
      sd.rank.forEach((r, i) => { if (r == null) { pen = false; return; } pen ? c.lineTo(X(sd.years[i]), Y(r)) : c.moveTo(X(sd.years[i]), Y(r)); pen = true; });
      c.stroke();
    }
    c.restore();
    const m = s.mouse, rings = [];
    let near = null, best = 4;
    for (const sd of d.strands) {
      if (!sd.full) continue;
      c.lineWidth = sd.id === focus ? 1.5 : hot && hot.id === sd.id ? 1.1 : 0.7;
      for (let i = 1; i < sd.years.length; i++) {
        const a = sd.rank[i - 1], b = sd.rank[i]; if (a == null || b == null) continue;
        c.strokeStyle = toy.happyColor(sd.H && sd.H[i] != null ? sd.H[i] : 0.5);
        c.beginPath(); c.moveTo(X(sd.years[i - 1]), Y(a)); c.lineTo(X(sd.years[i]), Y(b)); c.stroke();
      }
      const L = sd.years.length - 1;
      if (sd.died != null && sd.rank[L] != null) toy.ellipse(c, X(sd.years[L]), Y(sd.rank[L]), 1.2, 1.2, t.stoneShade);
      for (const p of sd.partners || []) {
        const i = sd.years.indexOf(p.year); if (i < 0 || sd.rank[i] == null) continue;
        const x = X(p.year), y = Y(sd.rank[i]); toy.ring(c, x, y, 1.6, { ry: 1.6, width: 0.5, selected: true });
        rings.push({ x, y, partner: p, sd });
      }
      if (m) sd.years.forEach((yr, i) => { if (sd.rank[i] == null) return; const dd = Math.hypot(m.x - X(yr), m.y - Y(sd.rank[i])); if (dd < best) { best = dd; near = { id: sd.id, sd, i }; } });
    }
    const ring = m ? rings.find(p => Math.hypot(m.x - p.x, m.y - p.y) < 2.4) : null;
    hot = ring ? { id: ring.sd.id, partner: ring.partner } : near;
    const f = d.strands.find(sd => sd.id === focus && sd.full), yr = o.year ? o.year() : null;
    if (f && yr != null) {
      const i = f.years.indexOf(Math.max(f.years[0], Math.min(f.years[f.years.length - 1], yr)));
      if (i >= 0 && f.rank[i] != null) toy.peg(c, X(f.years[i]), Y(f.rank[i]), { color: toy.happyColor(f.H && f.H[i] != null ? f.H[i] : 0.5), k: 1.1 });
    }
    if (ring) tag(c, `${ring.partner.name} joins ${ring.sd.name}, year ${ring.partner.year}`, ring.x, ring.y - 3, W);
    else if (near) tag(c, `${near.sd.name}, year ${near.sd.years[near.i]}: richer than ${Math.round(near.sd.rank[near.i] * 100)} %`, X(near.sd.years[near.i]), Y(near.sd.rank[near.i]) - 3, W);
    canvas.style.cursor = hot ? 'pointer' : '';
  }, onClick() {
    if (!hot) return;
    if (hot.partner && o.onPartner) o.onPartner(hot.partner); else if (o.onPick) o.onPick(hot.id);
  } });
}

/**
 * A few values from 0 to 1 as bars (a newborn's traits, G2): data() = {title, rows: [{label, value,
 * others: [values of the people they are compared with, as small marks]}]}. Canvas: canvas.board.
 */
export function traitBars(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 52, x1 = 138;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) return;
    const dy = 78 / d.rows.length, col = toy.topicColor(o.topic || 'genes');
    d.rows.forEach((r, i) => {
      const y = 15 + i * dy, h = dy * 0.6, X = v => x0 + (x1 - x0) * v;
      toy.label(c, r.label, x0 - 3, y + h * 0.75, { size: 4.4, align: 'right' });
      c.fillStyle = t.card2; c.beginPath(); c.roundRect(x0, y, x1 - x0, h, 1.5); c.fill();
      c.fillStyle = col; c.beginPath(); c.roundRect(x0, y, Math.max(1, X(r.value) - x0), h, 1.5); c.fill();
      c.fillStyle = t.inkMuted;
      for (const v of r.others || []) c.fillRect(X(v) - 0.25, y + h * 0.55, 0.5, h * 0.45);
      toy.label(c, r.value.toFixed(2), x1 + 3, y + h * 0.75, { size: 4.2, color: t.inkSoft });
    });
  } });
}

/**
 * The guess board (The next bet, G1): drag the knobs to draw a curve, lock it, then a peg hikes the real one.
 * data() = {xs: [x0 .. xK], start, guess: [K], lo, hi, xlabel, title, locked,
 * real: {mean: [K + 1], sd: [K + 1]} (after the reveal), p (0..1: how far the peg has hiked)}.
 * x0's value is known (start); the dashed line is the opponent, "nothing changes". Before the reveal the axis
 * is lo..hi; after it, it closes in on the curves. o = {topic, onDrag(k, value)}. Canvas: canvas.board.
 */
export function guessBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 18, x1 = 150, yb = 80, yt = 18;
  let held = null;
  const X = (d, v) => x0 + (v - d.xs[0]) / ((d.xs[d.xs.length - 1] - d.xs[0]) || 1) * (x1 - x0);
  const at = e => { const r = canvas.getBoundingClientRect(); return { x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H }; };
  const open = () => { const d = data(); return d && !d.locked ? d : null; };
  const near = (d, p) => { let k = 0; d.guess.forEach((_, i) => { if (Math.abs(X(d, d.xs[i + 1]) - p.x) < Math.abs(X(d, d.xs[k + 1]) - p.x)) k = i; }); return k; };
  const drag = p => { const d = open(); if (d && held != null) o.onDrag && o.onDrag(held, Math.max(d.lo, Math.min(d.hi, d.lo + (yb - p.y) / (yb - yt) * (d.hi - d.lo)))); };
  canvas.style.touchAction = 'none';
  canvas.addEventListener('pointerdown', e => { const d = open(); if (!d) return; const p = at(e); if (p.x < x0 + 4 || p.y < yt - 6 || p.y > yb + 6) return;
    held = near(d, p); try { canvas.setPointerCapture(e.pointerId); } catch { /* no capture: the drag ends at the board's edge */ } drag(p); });
  canvas.addEventListener('pointermove', e => { if (held != null) drag(at(e)); });
  for (const ev of ['pointerup', 'pointercancel']) canvas.addEventListener(ev, () => { held = null; });
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) return;
    const col = toy.topicColor(o.topic || d.topic || 'money');
    let lo = d.lo, hi = d.hi;
    if (d.real) {
      const all = [d.start, ...d.guess, ...d.real.mean.flatMap((m, i) => [m - (d.real.sd[i] || 0), m + (d.real.sd[i] || 0)])];
      const a = Math.min(...all), b = Math.max(...all), pad = (b - a || 1) * 0.12; lo = a - pad; hi = b + pad;
    }
    const Y = v => yb - (v - lo) / ((hi - lo) || 1) * (yb - yt), n = d.xs.length;
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    toy.label(c, fmt(hi), x0 - 1.5, yt + 1.5, { size: 4, color: t.inkMuted, align: 'right' });
    toy.label(c, fmt(lo), x0 - 1.5, yb + 1, { size: 4, color: t.inkMuted, align: 'right' });
    d.xs.forEach((v, i) => toy.label(c, String(+v.toPrecision(4)), X(d, v), yb + 5.5, { size: 4, color: t.inkMuted, align: i === n - 1 ? 'right' : 'center' }));
    toy.label(c, d.xlabel, (x0 + x1) / 2, yb + 11, { size: 4.4, color: t.inkSoft, align: 'center' });
    c.strokeStyle = t.inkMuted; c.lineWidth = 0.5; c.setLineDash([1.5, 1.2]); c.beginPath(); c.moveTo(x0, Y(d.start)); c.lineTo(x1, Y(d.start)); c.stroke(); c.setLineDash([]);
    toy.label(c, 'nothing changes', x1, Y(d.start) + 4.2, { size: 3.6, color: t.inkMuted, align: 'right' });
    const pts = [d.start, ...d.guess].map((v, i) => [X(d, d.xs[i]), Y(v)]);
    c.strokeStyle = t.coral; c.lineWidth = d.real ? 0.8 : 1.2; c.lineJoin = 'round'; c.beginPath(); pts.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.stroke();
    const m = s.mouse, hot = held != null ? held : m && !d.locked && m.x > x0 + 4 && m.y > yt - 6 && m.y < yb + 6 ? near(d, m) : null;
    canvas.style.cursor = d.locked ? '' : hot != null ? 'ns-resize' : '';
    pts.slice(1).forEach(([x, y], i) => {
      if (d.locked) { toy.ellipse(c, x, y, 1.1, 1.1, t.coral); return; }
      const r = hot === i ? 3 : 2.4;
      toy.ellipse(c, x, y + 0.8, r, r, t.woodDark); toy.ellipse(c, x, y, r, r, t.woodLight); toy.ellipse(c, x, y, r * 0.45, r * 0.45, t.coral);
      if (hot === i) toy.label(c, fmt(d.guess[i]), Math.min(x, x1 - 4), y - 5, { size: 4.4, weight: 600, color: t.ink, align: 'center' });
    });
    if (d.real) {
      const P = d.real.mean.map((v, i) => [X(d, d.xs[i]), Y(v)]), f = Math.max(0, Math.min(1, d.p ?? 1)) * (n - 1), i0 = Math.min(n - 2, Math.floor(f)), u = f - i0;
      const hx = P[i0][0] + (P[i0 + 1][0] - P[i0][0]) * u, hy = P[i0][1] + (P[i0 + 1][1] - P[i0][1]) * u;
      c.strokeStyle = col; c.lineWidth = 1.4; c.beginPath(); P.slice(0, i0 + 1).forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.lineTo(hx, hy); c.stroke();
      P.forEach(([x], i) => { const sd = d.real.sd[i]; if (i > f + 1e-6 || sd == null) return;   // mean ± one sd of its seeds
        c.strokeStyle = t.inkSoft; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x, Y(d.real.mean[i] - sd)); c.lineTo(x, Y(d.real.mean[i] + sd)); c.stroke(); toy.ellipse(c, x, P[i][1], 1.2, 1.2, col); });
      toy.hiker(c, hx, hy, { fam: 0, t: s.t, moving: f < n - 1 && !s.reduced, text: fmt(d.real.mean[Math.round(f)]), x0: 4, x1: W - 4 });
    } else {
      toy.peg(c, pts[0][0], pts[0][1], { fam: 0, k: 1.1 });
      toy.label(c, fmt(d.start), pts[0][0] + 4, pts[0][1] - 4, { size: 4, weight: 600, color: t.ink });
    }
  } });
}

/**
 * The mirror board (twin worlds, G3): one person's life in a world, above the line, and in its twin,
 * upside down below it. data() = {years, title, lives: [{label, t: [..], y: [..], events: [{t, kind (pair |
 * birth | death), text, alone}]} x 2], parts (the year the lives part, or null), p (0..1: how far the years have
 * passed)}. Heights share one scale. An event the other life has not (alone) is ringed. o.topic = the colour.
 * The peg and its reflection stand at the year under the mouse, else at the end. Canvas: canvas.board.wide (240 x 130).
 */
export function mirrorBoard(canvas, data, o = {}) {
  const W = 240, H = 130, x0 = 18, x1 = 230, mid = 66, top = 24, high = mid - top;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) { toy.label(c, 'opening the two worlds…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const col = toy.topicColor(o.topic || d.topic || 'money');
    let ymax = 0; for (const l of d.lives) for (const v of l.y) if (v > ymax) ymax = v;
    const X = v => x0 + v / d.years * (x1 - x0), h = v => v / (ymax || 1) * high;
    const at = (l, v) => { const n = l.t.length; if (!n) return 0; if (v <= l.t[0]) return l.y[0]; for (let i = 1; i < n; i++) if (v <= l.t[i]) return l.y[i - 1] + (l.y[i] - l.y[i - 1]) * (v - l.t[i - 1]) / (l.t[i] - l.t[i - 1]); return l.y[n - 1]; };
    const m = s.mouse, inside = m && m.x > x0 - 3 && m.x < x1 + 3 && m.y > 12 && m.y < 114;
    const past = (d.p ?? 1) * d.years, now = inside ? Math.max(0, Math.min(past, (m.x - x0) / (x1 - x0) * d.years)) : past;
    c.save(); c.globalAlpha = 0.5; c.fillStyle = t.skyWash; c.fillRect(x0, mid, x1 - x0, high + 2); c.restore();
    c.strokeStyle = t.wallShade; c.lineWidth = 0.6; c.beginPath(); c.moveTo(x0, mid); c.lineTo(x1, mid); c.stroke();
    for (let v = 0; v <= d.years; v += d.years > 60 ? 20 : 10) toy.label(c, String(v), X(v), 117.5, { size: 3.8, color: t.inkMuted, align: 'center' });
    toy.label(c, 'years', (x0 + x1) / 2, 122.5, { size: 4, color: t.inkSoft, align: 'center' });
    toy.label(c, fmt(ymax), x0 - 1.5, top + 1, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, fmt(ymax), x0 - 1.5, mid + high + 1, { size: 3.6, color: t.inkMuted, align: 'right' });
    toy.label(c, '0', x0 - 1.5, mid + 1, { size: 3.6, color: t.inkMuted, align: 'right' });
    if (d.parts != null && d.parts <= past) {
      c.strokeStyle = t.coral; c.lineWidth = 0.5; c.setLineDash([1.5, 1.2]); c.beginPath(); c.moveTo(X(d.parts), 20); c.lineTo(X(d.parts), mid + high); c.stroke(); c.setLineDash([]);
      toy.flag(c, X(d.parts), 24, t.coral, { k: 0.9, t: s.reduced ? 0 : s.t });
    }
    const spots = [];
    d.lives.forEach((l, k) => {
      c.save();
      if (k) { c.translate(0, 2 * mid); c.scale(1, -1); }                         // the reflection: everything upside down
      const path = [];
      l.t.forEach((v, i) => { if (v <= past) path.push([X(v), mid - h(l.y[i])]); });
      if (path.length > 1) {
        c.save(); c.globalAlpha = k ? 0.14 : 0.22; c.fillStyle = col; c.beginPath(); c.moveTo(path[0][0], mid); path.forEach(q => c.lineTo(...q)); c.lineTo(path[path.length - 1][0], mid); c.fill(); c.restore();
        c.strokeStyle = col; c.lineWidth = 1; c.lineJoin = 'round'; c.beginPath(); path.forEach((q, i) => i ? c.lineTo(...q) : c.moveTo(...q)); c.stroke();
      }
      for (const e of l.events) {
        if (e.t > past) continue;
        const x = X(e.t), y = mid - h(at(l, e.t)), ey = y - (e.kind === 'death' ? 2 : 3);
        if (e.alone) { c.strokeStyle = t.coral; c.lineWidth = 0.6; c.beginPath(); c.ellipse(x, ey, 4.4, 4.4, 0, 0, 7); c.stroke(); }
        if (e.kind === 'pair') toy.heart(c, x, ey, 1.4); else if (e.kind === 'birth') toy.cradle(c, x, y, { k: 0.55 }); else toy.grave(c, x, y, 1.2);
        spots.push({ x, y: k ? 2 * mid - ey : ey, e });
      }
      const end = l.events.find(e => e.kind === 'death');
      if (l.t.length && !(end && end.t <= now)) toy.peg(c, X(now), mid - h(at(l, now)), { fam: 0, k: 1.2, lift: s.reduced || inside || (d.p ?? 1) >= 1 ? 0 : toy.hop(s.t, 0, 1) });
      c.restore();
      toy.label(c, l.label, x1, k ? mid + high - 0.5 : top - 3, { size: 4.4, weight: 600, color: t.inkSoft, align: 'right' });
    });
    if (inside) {
      let best = null; for (const q of spots) { const r = Math.hypot(q.x - m.x, q.y - m.y); if (r < 6 && (!best || r < best.r)) best = { ...q, r }; }
      const text = best ? `year ${Math.floor(best.e.t)}: ${best.e.text}` : `year ${Math.floor(now)}: ${d.lives.map(l => { const dead = l.events.find(e => e.kind === 'death'); return dead && dead.t <= now ? 'dead' : fmt(at(l, now)); }).join(' above, ')} below`;
      c.font = `500 4.2px ${t.font}`; const w = c.measureText(text).width + 6, bx = Math.max(4, Math.min(W - 4 - w, m.x - w / 2)), by = Math.max(10, m.y - 14);
      toy.card(c, bx, by, w, 7, { r: 2.5, lipH: 0.8, fill: t.skyWash }); toy.label(c, text, bx + 3, by + 5, { size: 4.2, color: t.ink });
    }
  } });
}

/**
 * The atlas board (B9): one number along one knob, a world per value. data() = {title, xlabel, points: [{x, mean, sd,
 * few, sealed, seeds: [{y}], default}], selected (an index), tips: [[x, x]]}. The line joins the worlds' means (it breaks
 * at a world without a number), the band is mean ± one sd, a dot is a seed. A hatched mark: too few seeds to trust.
 * The hiker walks to the world under the mouse, else to the selected one. o = {topic, onPick(i)}. Canvas: canvas.board.
 */
export function atlasBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 20, x1 = 150, yb = 80, yt = 22;
  const X = (d, v) => { const a = d.points[0].x, z = d.points[d.points.length - 1].x; return x0 + 4 + (v - a) / ((z - a) || 1) * (x1 - x0 - 8); };
  const near = (d, p) => { let k = -1, best = 12; d.points.forEach((q, i) => { const g = Math.abs(X(d, q.x) - p.x); if (g < best) { best = g; k = i; } }); return k; };
  let hx = null, hy = null;
  canvas.addEventListener('click', e => { const d = data(); if (!d) return; const r = canvas.getBoundingClientRect();
    const k = near(d, { x: (e.clientX - r.left) / r.width * W }); if (k >= 0 && o.onPick) o.onPick(k); });
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) { toy.label(c, 'looking over the sea…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const P = d.points, col = toy.topicColor(d.topic || o.topic || 'money');
    const all = P.flatMap(p => [...p.seeds.map(q => q.y), ...(p.sd != null ? [p.mean - p.sd, p.mean + p.sd] : [])]);
    const a = all.length ? Math.min(...all) : 0, b = all.length ? Math.max(...all) : 1, pad = (b - a) * 0.12 || Math.abs(b) * 0.1 || 1;
    const lo = a >= 0 ? Math.max(0, a - pad) : a - pad, hi = b + pad, Y = v => yb - (v - lo) / (hi - lo) * (yb - yt);
    for (const [u, v] of d.tips || []) { c.save(); c.globalAlpha = 0.5; c.fillStyle = t.skyWash; c.fillRect(X(d, u), yt, X(d, v) - X(d, u), yb - yt); c.restore();
      toy.label(c, 'tipping', (X(d, u) + X(d, v)) / 2, yt + 4, { size: 3.6, color: t.inkMuted, align: 'center' }); }
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt - 4); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    toy.label(c, fmt(hi), x0 - 1.5, yt + 1, { size: 4, color: t.inkMuted, align: 'right' });
    toy.label(c, lo === 0 ? '0' : fmt(lo), x0 - 1.5, yb + 1, { size: 4, color: t.inkMuted, align: 'right' });
    toy.label(c, d.xlabel, (x0 + x1) / 2, yb + 11, { size: 4.4, color: t.inkSoft, align: 'center' });
    P.forEach(p => toy.label(c, String(+p.x.toPrecision(4)), X(d, p.x), yb + 5.5, { size: 4, weight: p.default ? 600 : 500, color: p.default ? t.ink : t.inkMuted, align: 'center' }));
    for (let i = 0; i + 1 < P.length; i++) {                // between two neighbours: their band, then their line
      const p = P[i], q = P[i + 1]; if (p.mean == null || q.mean == null) continue;
      const xa = X(d, p.x), xz = X(d, q.x);
      if (p.sd != null && q.sd != null) { c.save(); c.globalAlpha = 0.2; c.fillStyle = col; c.beginPath(); c.moveTo(xa, Y(p.mean + p.sd)); c.lineTo(xz, Y(q.mean + q.sd)); c.lineTo(xz, Y(q.mean - q.sd)); c.lineTo(xa, Y(p.mean - p.sd)); c.closePath(); c.fill(); c.restore(); }
      c.strokeStyle = col; c.lineWidth = 1.2; c.lineCap = 'round'; c.beginPath(); c.moveTo(xa, Y(p.mean)); c.lineTo(xz, Y(q.mean)); c.stroke();
    }
    P.forEach(p => {
      const x = X(d, p.x);
      if (p.mean == null) { toy.label(c, p.sealed ? 'sealed' : 'no seed yet', x, yb - 3, { size: 3.4, color: t.inkMuted, align: 'center' }); return; }
      for (const q of p.seeds) toy.ellipse(c, x, Y(q.y), 0.8, 0.8, t.inkMuted);
      if (!p.few) { toy.ellipse(c, x, Y(p.mean), 1.6, 1.6, col); return; }
      const y = Y(p.mean); toy.ellipse(c, x, y, 2.6, 2.6, t.card);
      c.save(); c.beginPath(); c.ellipse(x, y, 2.6, 2.6, 0, 0, 7); c.clip(); c.strokeStyle = t.inkMuted; c.lineWidth = 0.4; c.beginPath();
      for (let g = -5; g <= 5; g += 1.3) { c.moveTo(x + g - 3, y + 3); c.lineTo(x + g + 3, y - 3); } c.stroke(); c.restore();
      c.strokeStyle = col; c.lineWidth = 0.6; c.beginPath(); c.ellipse(x, y, 2.6, 2.6, 0, 0, 7); c.stroke();
    });
    const m = s.mouse, hot = m && m.y > 12 && m.y < 94 ? near(d, m) : -1;
    canvas.style.cursor = hot >= 0 ? 'pointer' : '';
    const on = P[hot >= 0 ? hot : d.selected ?? -1];
    if (!on || on.mean == null) return;
    const tx = X(d, on.x), ty = Y(on.mean), far = hx != null && Math.hypot(tx - hx, ty - hy) > 1;
    hx = hx == null || s.reduced ? tx : toy.lerp(hx, tx, 0.14); hy = hy == null || s.reduced ? ty : toy.lerp(hy, ty, 0.14);
    toy.hiker(c, hx, hy, { fam: 0, t: s.t, moving: far && !s.reduced, text: far ? null : fmt(on.mean), x0: 4, x1: W - 4 });
  } });
}

/**
 * The atlas's map (B9, APP.md 9.5, M16): two knobs, one cell per world. data() = {title, topic, xs, ys, xlabel, ylabel,
 * cells: [{x, y, mean, sd, few, sealed, missing, default}] row by row (ys from the bottom up), selected: cell index}.
 * A darker cell is a higher number (the topic's ramp); hatched = too few seeds; "+" = no such world yet; the
 * default values are bold. The peg stands on the pointed or the picked cell; a click calls o.onPick(cell index).
 * Canvas: canvas.board (160 x 100).
 */
export function mapBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 24, x1 = 153, yb = 82, yt = 13;
  const cw = d => (x1 - x0) / d.xs.length, ch = d => (yb - yt) / d.ys.length;
  const at = (d, p) => { const i = Math.floor((p.x - x0) / cw(d)), j = Math.floor((yb - p.y) / ch(d));
    return i >= 0 && i < d.xs.length && j >= 0 && j < d.ys.length ? j * d.xs.length + i : -1; };
  const spot = (d, k) => ({ x: x0 + (k % d.xs.length) * cw(d), y: yb - (Math.floor(k / d.xs.length) + 1) * ch(d) });
  let hx = null, hy = null;
  canvas.addEventListener('click', e => { const d = data(); if (!d) return; const r = canvas.getBoundingClientRect();
    const k = at(d, { x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H }); if (k >= 0 && o.onPick) o.onPick(k); });
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) { toy.label(c, 'looking over the sea…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const w = cw(d), h = ch(d), known = d.cells.map(p => p.mean).filter(v => v != null), lo = Math.min(...known), hi = Math.max(...known);
    const start = d.cells.find(p => p.default), size = Math.min(5, h * 0.3, w * 0.2), tick = v => String(+v.toPrecision(4));
    d.xs.forEach((v, i) => toy.label(c, tick(v), x0 + (i + 0.5) * w, yb + 5, { size: 4, align: 'center', weight: start && v === start.x ? 600 : 500, color: start && v === start.x ? t.ink : t.inkMuted }));
    d.ys.forEach((v, j) => toy.label(c, tick(v), x0 - 2, yb - (j + 0.5) * h + 1.4, { size: 4, align: 'right', weight: start && v === start.y ? 600 : 500, color: start && v === start.y ? t.ink : t.inkMuted }));
    toy.label(c, d.xlabel, (x0 + x1) / 2, yb + 10.5, { size: 4.2, color: t.inkSoft, align: 'center' });
    c.save(); c.translate(9, (yt + yb) / 2); c.rotate(-Math.PI / 2); toy.label(c, d.ylabel, 0, 0, { size: 4.2, color: t.inkSoft, align: 'center' }); c.restore();
    const m = s.mouse, hot = m ? at(d, m) : -1;
    canvas.style.cursor = hot >= 0 ? 'pointer' : '';
    d.cells.forEach((p, k) => {
      const q = spot(d, k), x = q.x + 0.8, y = q.y + 0.8, cx = q.x + w / 2, cy = q.y + h / 2;
      c.fillStyle = p.mean == null ? t.card2 : toy.rampColor(d.topic || o.topic || 'money', 1 + 20 * (hi > lo ? (p.mean - lo) / (hi - lo) : 0.5), 33);   // the light part of the ramp: dark ink stays readable
      c.beginPath(); c.roundRect(x, y, w - 1.6, h - 1.6, Math.min(2.5, h / 5)); c.fill();
      if (p.mean != null && p.few) { c.save(); c.clip(); c.strokeStyle = t.inkMuted; c.globalAlpha = 0.45; c.lineWidth = 0.3; c.beginPath();
        for (let g = -h; g < w; g += 2.4) { c.moveTo(q.x + g, q.y + h); c.lineTo(q.x + g + h, q.y); } c.stroke(); c.restore(); }
      if (k === (d.selected ?? -1) || k === hot) { c.strokeStyle = k === d.selected ? t.ink : t.inkMuted; c.lineWidth = 0.8; c.stroke(); }
      const word = p.missing ? '+' : p.sealed ? 'sealed' : p.mean == null ? 'no seed yet' : fmt(p.mean);
      toy.label(c, word, cx, cy + size * 0.35, { size: p.missing ? size * 1.5 : p.mean == null ? size * 0.75 : size, weight: 600, align: 'center', color: p.mean == null ? t.inkMuted : t.ink });
    });
    const on = hot >= 0 ? hot : d.selected ?? -1; if (on < 0) return;
    const q = spot(d, on), tx = q.x + w - Math.min(5, w * 0.16), ty = q.y + h - 2.2, far = hx != null && Math.hypot(tx - hx, ty - hy) > 1;
    hx = hx == null || s.reduced ? tx : toy.lerp(hx, tx, 0.14); hy = hy == null || s.reduced ? ty : toy.lerp(hy, ty, 0.14);
    toy.hiker(c, hx, hy, { fam: 0, t: s.t, moving: far && !s.reduced, k: Math.min(1.1, h / 14) });
  } });
}

/**
 * Which knobs matter (T9, APP.md 9.11, M17): one lever per knob, ranked. data() = {title, topic, k (the luck threshold),
 * rows: [{label, E, luck, beyond, bent, few, missing, placebo, range}], selected: row index}. A lever leans from the
 * middle to the knob's effect E (in seed spreads, half → double); the grey zone of its row is what luck alone reaches
 * (k · luck); a knob in the topic's colour is beyond luck, a stone one within it; a small arc after it = bent; hatched =
 * too few seeds; "+" = a world not run yet. The pointed row gets its numbers; a click calls o.onPick(row index).
 * Canvas: canvas.board.levers (160 x 200).
 */
export function leverBoard(canvas, data, o = {}) {
  const W = 160, H = 200, xl = 62, x0 = 66, x1 = 152, yt = 16, yb = 184;
  const rowH = d => (yb - yt) / Math.max(1, d.rows.length), at = (d, p) => { const i = Math.floor((p.y - yt) / rowH(d)); return p.x > 2 && i >= 0 && i < d.rows.length ? i : -1; };
  canvas.addEventListener('click', e => { const d = data(); if (!d) return; const r = canvas.getBoundingClientRect();
    const i = at(d, { x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H }); if (i >= 0 && o.onPick) o.onPick(i); });
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) { toy.label(c, 'oiling the levers…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const col = toy.topicColor(d.topic || o.topic || 'money'), h = rowH(d), xc = (x0 + x1) / 2;
    const top = Math.max(1, ...d.rows.map(r => Math.max(Math.abs(r.E ?? 0) * 1.05, (r.luck ?? 0) * d.k * 1.25)));
    const X = v => xc + v / top * (x1 - x0) / 2, size = Math.min(4, h * 0.62);
    const m = s.mouse, hot = m ? at(d, m) : -1;
    canvas.style.cursor = hot >= 0 ? 'pointer' : '';
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(xc, yt - 2); c.lineTo(xc, yb); c.stroke();
    d.rows.forEach((r, i) => {
      const y = yt + (i + 0.5) * h;
      if (i === hot || i === d.selected) { c.fillStyle = t.card2; c.fillRect(4, y - h / 2, W - 8, h); }
      toy.label(c, r.label, xl, y + size * 0.35, { size, align: 'right', weight: i === d.selected ? 600 : 500, color: r.placebo ? t.inkMuted : t.ink });
      if (r.luck != null) { c.fillStyle = t.stone; c.globalAlpha = 0.35; c.fillRect(X(-d.k * r.luck), y - h * 0.32, X(d.k * r.luck) - X(-d.k * r.luck), h * 0.64); c.globalAlpha = 1; }
      if (r.E == null) { toy.label(c, r.missing ? '+ not run yet' : 'no number', xc + 2, y + size * 0.3, { size: size * 0.85, color: t.inkMuted }); return; }
      const xe = X(r.E), knob = r.beyond ? col : t.stoneShade, rr = Math.min(1.7, h * 0.3);
      c.strokeStyle = t.wood; c.lineWidth = Math.min(1.2, h * 0.2); c.lineCap = 'round'; c.beginPath(); c.moveTo(xc, y); c.lineTo(xe, y); c.stroke();
      toy.ellipse(c, xc, y, rr * 0.6, rr * 0.6, t.woodDark);
      toy.ellipse(c, xe, y, rr, rr, r.few ? t.card : knob);
      if (r.few) { c.save(); c.beginPath(); c.ellipse(xe, y, rr, rr, 0, 0, 7); c.clip(); c.strokeStyle = t.inkMuted; c.lineWidth = 0.3; c.beginPath();
        for (let g = -4; g <= 4; g += 1) { c.moveTo(xe + g - 2, y + 2); c.lineTo(xe + g + 2, y - 2); } c.stroke(); c.restore();
        c.strokeStyle = knob; c.lineWidth = 0.4; c.beginPath(); c.ellipse(xe, y, rr, rr, 0, 0, 7); c.stroke(); }
      if (r.bent) { const sx = r.E >= 0 ? 1 : -1; c.strokeStyle = t.inkSoft; c.lineWidth = 0.4; c.beginPath(); c.arc(xe + sx * (rr + 1.6), y, 1.1, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); }
    });
    for (const v of [-top, 0, top]) toy.label(c, v === 0 ? '0' : (v > 0 ? '+' : '−') + fmt(Math.abs(top)), X(v * 0.97), yb + 5, { size: 3.6, color: t.inkMuted, align: 'center' });
    toy.label(c, 'moved by the knob, in seed spreads (half → double)', xc, yb + 10.5, { size: 3.8, color: t.inkSoft, align: 'center' });
    const on = d.rows[hot >= 0 ? hot : -1];
    if (on && on.E != null) tag(c, `${on.label} ${on.range || ''}: ${on.E >= 0 ? '+' : ''}${fmt(on.E)} spreads${on.beyond ? ', beyond luck' : ', within luck'}${on.bent ? ', bent' : ''}`, X(on.E), yt + (hot + 0.5) * h - 1, W);
  } });
}

/**
 * The pairs of an experiment (M20, ANALYSIS.md "The experiment room"): data() = {title, d: [one change per pair], mean, lo, hi,
 * m, guess, digits}. Left to right = the change, 0 in the middle line; one dot per pair, one row each; below them the
 * mean with its range I (coloured when 0 is outside); the stone band is -m to m, too small to notice; a coral flag is the
 * guess. o.topic = the number's topic. Canvas: canvas.board (160 x 100).
 */
export function pairBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 14, x1 = 146, yt = 24, yb = 82;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) return;
    const all = [0, d.m, -d.m, d.guess, d.lo, d.hi, ...d.d], a = Math.min(...all), b = Math.max(...all), pad = (b - a || 1) * 0.06;
    const X = v => x0 + (v - a + pad) / ((b - a + 2 * pad) || 1) * (x1 - x0), n = d.d.length, ym = yb - 7, dy = (ym - 6 - yt) / n;
    const say = v => (v > 0 ? '+' : v < 0 ? '−' : '') + (d.digits === 0 ? fmt(Math.round(Math.abs(v))).replace(/\.0+$/, '') : Math.abs(v).toFixed(d.digits));
    const col = d.lo > 0 || d.hi < 0 ? toy.topicColor(o.topic || 'money') : t.stoneShade;
    c.save(); c.globalAlpha = 0.35; c.fillStyle = t.stone; c.fillRect(X(-d.m), yt - 4, X(d.m) - X(-d.m), yb - yt + 4); c.restore();
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(X(0), yt - 4); c.lineTo(X(0), yb); c.moveTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    toy.label(c, '0', X(0), yb + 5, { size: 4, color: t.inkMuted, align: 'center' });
    for (const [v, align] of [[a, 'left'], [b, 'right']]) if (Math.abs(X(v) - X(0)) > 16) toy.label(c, say(v), align === 'left' ? x0 : x1, yb + 5, { size: 4, color: t.inkMuted, align });
    toy.label(c, 'grey: too small to notice · bar: what the runs still allow', (x0 + x1) / 2, yb + 10.5, { size: 3.8, color: t.inkSoft, align: 'center' });
    d.d.forEach((v, i) => toy.ellipse(c, X(v), yt + (i + 0.5) * dy, Math.min(1.5, dy * 0.45), Math.min(1.5, dy * 0.45), t.inkMuted));
    c.strokeStyle = col; c.lineWidth = 1.2; c.lineCap = 'round'; c.beginPath(); c.moveTo(X(d.lo), ym); c.lineTo(X(d.hi), ym); c.stroke(); c.lineCap = 'butt';
    toy.ellipse(c, X(d.mean), ym, 2.2, 2.2, col);
    toy.flag(c, X(d.guess), yb, t.coral, { k: 1.2, t: s.reduced ? undefined : s.t });
    const m = s.mouse; if (!m || m.y < yt - 6 || m.y > yb + 2) return;
    const marks = [...d.d.map((v, i) => [X(v), yt + (i + 0.5) * dy, `pair ${i + 1}: ${say(v)}`]), [X(d.mean), ym, `mean ${say(d.mean)}, from ${say(d.lo)} to ${say(d.hi)}`], [X(d.guess), yb - 8, `your guess: ${say(d.guess)}`]];
    let best = null, far = 14; for (const k of marks) { const g = Math.hypot(k[0] - m.x, k[1] - m.y); if (g < far) { far = g; best = k; } }
    if (best) tag(c, best[2], best[0], best[1] - 1, W);
  } });
}

/**
 * A link between two facts (M21, ANALYSIS.md "The pattern search"): data() = {title, x, y, lines: [{seed, y: [5 places], r}]}.
 * The people of one decade of birth are ranked by x and cut into five equal groups, fewest first; the height is the group's
 * mean place for y, 0 to 100 (50, the dashed line = the middle). A thin line per world, a thick one for their mean. The lines
 * slide when the data changes (the switch "alike in"). o.topic = the subject's. Canvas: canvas.board (160 x 100).
 */
export function fifthsBoard(canvas, data, o = {}) {
  const W = 160, H = 100, x0 = 22, x1 = 150, yt = 17, yb = 78, ends = ['lowest fifth', '2nd', 'middle', '4th', 'highest fifth'];
  let shown = null, half = 10;
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5, { title: d ? d.title : '' });
    if (!d) { toy.label(c, o.waiting || 'lining people up…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const n = d.lines[0].y.length, want = d.lines.map(l => l.y), reach = Math.ceil((Math.max(...want.flat().map(v => Math.abs(v - 50))) * 1.12) / 5) * 5;
    if (!shown || shown.length !== want.length) { shown = want.map(l => [...l]); half = Math.max(10, reach); }
    const f = s.reduced ? 1 : 0.16;
    half = toy.lerp(half, Math.max(10, reach), f);
    shown = shown.map((l, i) => l.map((v, k) => toy.lerp(v, want[i][k], f)));
    const X = k => x0 + 8 + k / (n - 1) * (x1 - x0 - 16), Y = v => (yt + yb) / 2 - (v - 50) / half * (yb - yt) / 2, col = toy.topicColor(o.topic || 'money');
    c.strokeStyle = t.wallShade; c.lineWidth = 0.5; c.beginPath(); c.moveTo(x0, yt); c.lineTo(x0, yb); c.lineTo(x1, yb); c.stroke();
    c.setLineDash([2, 2]); c.beginPath(); c.moveTo(x0, Y(50)); c.lineTo(x1, Y(50)); c.stroke(); c.setLineDash([]);
    for (const v of [50 - half, 50, 50 + half]) toy.label(c, String(Math.round(v)), x0 - 2, Y(v) + 1.3, { size: 4, color: t.inkMuted, align: 'right' });
    ends.slice(0, n).forEach((w, k) => toy.label(c, w, X(k), yb + 5, { size: 3.8, color: t.inkMuted, align: 'center' }));
    toy.label(c, `people in five equal groups, by ${d.x}`, (x0 + x1) / 2, yb + 11, { size: 4, color: t.inkSoft, align: 'center' });
    const line = (ys, color, w) => { c.strokeStyle = color; c.lineWidth = w; c.lineJoin = 'round'; c.beginPath(); ys.forEach((v, k) => k ? c.lineTo(X(k), Y(v)) : c.moveTo(X(k), Y(v))); c.stroke(); };
    c.save(); c.globalAlpha = 0.7; shown.forEach(l => line(l, t.stoneShade, 0.7)); c.restore();
    const mean = ends.slice(0, n).map((_, k) => shown.reduce((a, l) => a + l[k], 0) / shown.length);
    line(mean, col, 1.6); mean.forEach((v, k) => toy.ellipse(c, X(k), Y(v), 1.7, 1.7, col));
    const m = s.mouse; if (!m || m.x < x0 || m.x > x1 || m.y < yt - 4 || m.y > yb + 2) return;
    const k = Math.max(0, Math.min(n - 1, Math.round((m.x - x0 - 8) / (x1 - x0 - 16) * (n - 1)))), near = d.lines.map((l, i) => [Math.abs(Y(shown[i][k]) - m.y), `world ${l.seed}: place ${Math.round(want[i][k])}`, Y(shown[i][k])]);
    near.push([Math.abs(Y(mean[k]) - m.y) - 0.5, `all worlds: place ${Math.round(want.reduce((a, l) => a + l[k], 0) / want.length)}`, Y(mean[k])]);
    const best = near.reduce((a, b) => b[0] < a[0] ? b : a);
    tag(c, best[1], X(k), best[2] - 1, W);
  } });
}

/* the parts of a household's year (MODEL.md A9.1), one colour each, the same on both boards below */
function budgetColor(id) {
  const t = toy.tokens();
  return { start: t.stone, earned: t.money, inherited: t.woodDark, brought: t.love, food: t.food, food_minors: toy.rampColor(t.food, 1, 3),
    food_adults: t.food, comfort: t.leaf, tuition: t.school, given: t.love, left: t.stone }[id] || t.label;
}

/**
 * The money board (Z5, APP.md 9.3): a household's year as two bars on one scale, what came in above, where it went
 * below. data() = {title, came: [{id, label, value}], went: [...], closed}. The bars are equally long when `closed` (the
 * year balances, MODEL.md A9.1); else (a run that logged only part of it) the missing end of the lower bar is dashed.
 * A thin slice is drawn as thin as it is: every part has its swatch, name and coins under its bar. A pointed part
 * gives its share. Canvas: canvas.board.money (240 x 90).
 */
export function moneyBoard(canvas, data, o = {}) {
  const W = 240, H = 90, x0 = 12, x1 = 228, bh = 13, rows = [['came', 'What came in', 16], ['went', 'Where it went', 55]];
  const coins = v => v > 0 && v < 10 ? v.toFixed(1) : fmt(Math.round(v || 0)).replace(/\.0+$/, '');
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5);
    if (!d) { toy.label(c, o.waiting || 'counting the coins…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const sum = ps => ps.reduce((a, p) => a + p.value, 0), top = Math.max(1e-9, sum(d.came), sum(d.went)), m = s.mouse;
    let hot = null;
    for (const [key, name, y] of rows) {
      const parts = d[key], total = sum(parts), step = (x1 - x0) / Math.max(4, parts.length);
      toy.label(c, `${name}: ${coins(total)} coins`, x0, y - 2.5, { size: 4.6, weight: 600, color: t.inkSoft });
      let x = x0;
      parts.forEach((p, i) => {
        const w = p.value / top * (x1 - x0), kx = x0 + i * step, ky = y + bh + 6;
        const on = m && ((m.x >= x && m.x < x + w && m.y >= y && m.y <= y + bh) || (m.x >= kx && m.x < kx + step && m.y >= ky - 5 && m.y <= ky + 8));
        c.fillStyle = budgetColor(p.id); c.fillRect(x, y, w, bh);
        if (w > 1) { c.fillStyle = toy.alpha(t.shadowRgb, 0.14); c.fillRect(x, y + bh - 1.4, w, 1.4); }
        c.fillStyle = budgetColor(p.id); c.fillRect(kx, ky - 3, 3, 3);
        toy.label(c, p.label, kx + 4.2, ky, { size: 4, color: p.value > 0 ? t.ink : t.inkMuted });
        toy.label(c, coins(p.value), kx + 4.2, ky + 5.2, { size: 4.6, weight: 600, color: p.value > 0 ? t.ink : t.inkMuted });
        if (on) hot = { p, x, w, y, total };
        x += w;
      });
      if (!d.closed && key === 'went' && x < x1 - 1) {
        c.strokeStyle = t.inkMuted; c.lineWidth = 0.4; c.setLineDash([1.5, 1.2]); c.strokeRect(x, y, x1 - x, bh); c.setLineDash([]);
        if (x1 - x > 30) toy.label(c, 'not logged in this run', (x + x1) / 2, y + bh / 2 + 1.4, { size: 4, color: t.inkMuted, align: 'center' });
      }
    }
    if (hot) {
      c.strokeStyle = t.ink; c.lineWidth = 0.6; c.strokeRect(hot.x, hot.y, Math.max(0.6, hot.w), bh);
      tag(c, `${hot.p.label}: ${coins(hot.p.value)} coins, ${(100 * hot.p.value / Math.max(1e-9, hot.total)).toFixed(1)} %`, hot.x + hot.w / 2, hot.y + 6, W);
    }
  } });
}

/**
 * A house over the years (Z5): the lower bar of the money board once per year, as shares, side by side. data() =
 * {years, parts: [{id, label, share: [per year]}]}; o.year() = the shown year (ringed, a peg on top); a click or a drag
 * calls o.onPick(year). Colours: the money board's. Canvas: canvas.board.strip (240 x 70).
 */
export function budgetStrip(canvas, data, o = {}) {
  const W = 240, H = 70, x0 = 12, x1 = 228, yt = 18, yb = 56;
  const at = e => { const d = data(); if (!d || !d.years.length) return null; const r = canvas.getBoundingClientRect(), n = d.years.length;
    return d.years[Math.max(0, Math.min(n - 1, Math.floor(((e.clientX - r.left) / r.width * W - x0) / (x1 - x0) * n)))]; };
  let drag = false, last = null;
  const pick = e => { const y = at(e); if (y != null && y !== last && o.onPick) { last = y; o.onPick(y); } };
  canvas.addEventListener('pointerdown', e => { drag = true; last = null; canvas.setPointerCapture(e.pointerId); pick(e); });
  canvas.addEventListener('pointermove', e => { if (drag) pick(e); });
  for (const k of ['pointerup', 'pointercancel']) canvas.addEventListener(k, () => { drag = false; });
  canvas.style.cursor = 'pointer'; canvas.style.touchAction = 'none';
  return toy.stage(canvas, { w: W, h: H, onFrame(s) {
    const d = data(), c = s.ctx, t = toy.tokens();
    c.clearRect(0, 0, W, H);
    toy.board(c, 2, 1, W - 4, H - 5);
    if (!d || !d.years.length) { toy.label(c, 'counting the coins…', W / 2, H / 2, { align: 'center', color: t.inkMuted }); return; }
    const n = d.years.length, bw = (x1 - x0) / n, now = o.year ? d.years.indexOf(o.year()) : -1, m = s.mouse;
    const hot = m && m.x >= x0 && m.x < x1 && m.y > yt - 4 && m.y < yb + 4 ? Math.floor((m.x - x0) / bw) : -1;
    let hit = null;
    for (let i = 0; i < n; i++) {
      let y = yb;
      for (const p of d.parts) {
        const h = (p.share[i] || 0) * (yb - yt);
        c.fillStyle = budgetColor(p.id); c.fillRect(x0 + i * bw, y - h, Math.max(0.3, bw - (bw > 2 ? 0.4 : 0)), h);
        if (i === hot && m.y <= y && m.y > y - h) hit = p;
        y -= h;
      }
    }
    if (now >= 0) {
      const x = x0 + now * bw; c.strokeStyle = t.ink; c.lineWidth = 0.6; c.strokeRect(x - 0.3, yt - 0.3, bw + 0.2, yb - yt + 0.6);
      toy.peg(c, x + bw / 2, yt - 0.8, { fam: 0, k: 1.3 });
    }
    toy.label(c, `year ${d.years[0]}`, x0, yb + 6, { size: 4, color: t.inkMuted });
    if (n > 1) toy.label(c, `year ${d.years[n - 1]}`, x1, yb + 6, { size: 4, color: t.inkMuted, align: 'right' });
    if (hot >= 0) tag(c, `year ${d.years[hot]}${hit ? `: ${hit.label}, ${(100 * hit.share[hot]).toFixed(1)} %` : ''}`, x0 + (hot + 0.5) * bw, yt + 2, W);
  } });
}
