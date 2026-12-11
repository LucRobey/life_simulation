/* Where things stand on the sea of worlds (A new world): pure functions, no drawing, so tests can run them alone.
 * Logical units 320 x 200. The caption covers the top left; the shore and the empty plot hold the bottom corners. */

const HIGH = 282, CAPTION = { y: 92, low: 118 }, LOW = 60, WIDE = 5;

/** The rows, top to bottom: an experiment's islets stay together, in order; short groups share a row of at most
 * five; the longest rows are at the bottom, where the sea is widest. worlds = [{id}], experiments = [{worlds: [id]}]. */
export function rowsOf(worlds, experiments) {
  const here = new Set(worlds.map(w => w.id)), seen = new Set(), rows = [];
  const add = ids => { if (!ids.length) return; ids.forEach(id => seen.add(id));
    const row = rows.find(r => r.length + ids.length <= WIDE); if (row) row.push(...ids); else rows.push(ids); };
  const groups = experiments.map(e => e.worlds.filter(id => here.has(id) && !seen.has(id) && seen.add(id)));
  for (const g of groups.sort((a, b) => b.length - a.length)) add(g);
  for (const w of worlds) if (!seen.has(w.id)) add([w.id]);
  return rows.sort((a, b) => a.length - b.length);
}

/** {id: {x, y, r}}: the centre and half-width of every islet. */
export function islets(worlds, experiments) {
  const rows = rowsOf(worlds, experiments), n = rows.length, out = {};
  const y0 = n === 1 ? 108 : n === 2 ? 60 : 42, y1 = n === 1 ? 108 : 111, step = n > 1 ? (y1 - y0) / (n - 1) : 999;
  const room = y => [y < CAPTION.y ? CAPTION.low : LOW, HIGH];
  let r = Math.min(n === 1 ? 24 : 21, (step - 18) / 1.3);
  rows.forEach((row, i) => { const [a, b] = room(y0 + i * step); if (row.length > 1) r = Math.min(r, (b - a) / (row.length - 1) / 2.3); });
  r = Math.max(8, r);
  rows.forEach((row, i) => {
    const y = y0 + (n > 1 ? i * step : 0), [a, b] = room(y), gap = row.length > 1 ? Math.min((b - a) / (row.length - 1), Math.max(2.6 * r, 56)) : 0;
    row.forEach((id, j) => { out[id] = { x: (a + b) / 2 + (j - (row.length - 1) / 2) * gap, y: y - (j % 2 && n <= 2 ? 4 : 0), r }; });
  });
  return out;
}

const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** The signs below the islets: {id: {x (left), y, w, h, lines}}. places = islets(); items = [{id, lines, always}], the most important
 * first; width(text, size, weight) measures a text. A sign that would cover another sign, another islet or one of
 * `keep` (rectangles) is cut to its first line; if that still covers something it is left out, unless `always` (the islet under the hand). */
export function signs(places, items, width, keep = []) {
  const out = {}, body = Object.fromEntries(Object.entries(places).map(([id, p]) => [id, { x: p.x - p.r * 0.9, y: p.y - p.r * 0.5 - 2, w: p.r * 1.8, h: p.r + 5 }]));
  for (const { id, lines, always } of items) {
    const p = places[id]; if (!p) continue;
    for (const ln of lines.length > 1 ? [lines, lines.slice(0, 1)] : [lines]) {
      const w = 6 + Math.max(...ln.map((s, i) => width(s, i ? 3.2 : 4, i ? 500 : 600))), h = 4.6 + ln.length * 4;
      const box = { x: p.x - w / 2, y: p.y + p.r * 0.55 + Math.max(3, p.r * 0.15) + 3, w, h }, wide = { x: box.x - 1, y: box.y - 0.5, w: w + 2, h: h + 2 };
      const others = [...Object.entries(body).filter(([k]) => k !== id).map(([, b]) => b), ...Object.values(out), ...keep];
      if (!always && others.some(b => hit(wide, b))) continue;
      out[id] = { ...box, lines: ln }; break;
    }
  }
  return out;
}
