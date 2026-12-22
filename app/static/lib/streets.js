/* Where the village stands (LIVING_ISLAND.md §2): pure functions, no drawing, so tests can run them alone.
 * The island is seen at an angle: a circle on the ground is an ellipse, about 0.54 times as high as it is wide.
 * Everything is measured from the middle of the square, then scaled by `k` and moved to the island's middle:
 * the more homes a run has, the more streets, and the smaller everything on them. */

export const ISLAND = { x: 162, y: 103, rx: 146, ry: 80 };        // the land, in the stage's 320 x 200 frame
const TAU = Math.PI * 2, FLAT = 0.54;
const SQUARE = [36, 19], FIRST = 63, GAP = 24.5;                  // the square's own street, the first ring street, the way to the next one
const HOMES = 17.5;                                               // ground between two homes of a street
const MOST = 121;                                                 // the widest street the island holds at k = 1
const RADIALS = [0.45, 1.57, 2.55, 3.6, 4.71, 5.75];              // the six straight streets
/* the public places round the square, from its middle */
const ROUND = { square: [0, 1], board: [-14, 7], stand: [12, 8], bakery: [-32, -9], manor: [0, -21], school: [33, -9], market: [-28, 18], nursery: [28, 18] };
const GRAVES = [25, 16], FIELD = [25, 19];                        // the ground kept free of homes, half-width and half-height

const rnd = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; };
const on = (a, s) => [Math.cos(a) * s[0], Math.sin(a) * s[1]];
const turn = (a, b) => ((b - a) % TAU + TAU * 1.5) % TAU - Math.PI;          // from a to b, the short way round

function build(rings) {
  const streets = [SQUARE, ...Array.from({ length: rings }, (_, i) => [FIRST + i * GAP, (FIRST + i * GAP) * FLAT])], wide = streets[rings][0];
  const graves = { x: Math.max(109, wide - 12), y: 14 }, field = { x: -Math.max(110, wide - 11), y: 10 };
  const free = (x, y, c, r) => Math.hypot((x - c.x) / r[0], (y - c.y) / r[1]) >= 1;
  const spots = [];
  streets.slice(1).forEach((s, i) => {
    const n = Math.floor(TAU * s[0] / HOMES), row = [];
    for (let j = 0; j < n; j++) {
      const a = (j + 0.5 * i) / n * TAU - 1.2, [x, y] = on(a, s);
      if (RADIALS.some(r => Math.abs(turn(a, r)) < 6.2 / Math.hypot(s[0] * Math.sin(a), s[1] * Math.cos(a)))) continue;       // a straight street passes here
      if (!free(x, y, graves, GRAVES) || !free(x, y, field, FIELD)) continue;
      row.push({ x: x + (rnd('x' + i + j) - 0.5) * 2, y: y - 2 + (rnd('y' + i + j) - 0.5) * 1.6, ring: i + 1, a, o: (j * 0.618034) % 1 });
    }
    spots.push(...row.sort((p, q) => p.o - q.o));                 // the street fills evenly, not from one end
  });
  return { streets, wide, graves, field, spots };
}

/**
 * The village for at most `most` homes at once: {k, streets, spots, places, field, trees, pier}, in the stage's units.
 * spots[slot] = where the household of that slot lives. The same `most` always gives the same village.
 */
export function village(most) {
  let rings = 3, b = build(rings);
  while (b.spots.length < most) b = build(++rings);
  const k = Math.min(1, MOST / b.wide), C = ISLAND, put = ([x, y]) => ({ x: C.x + x * k, y: C.y + y * k });
  const places = Object.fromEntries(Object.entries(ROUND).map(([id, p]) => [id, put(p)]));
  places.graveyard = put([b.graves.x, b.graves.y]);
  const field = put([b.field.x, b.field.y]), free = (p, c, r) => Math.hypot((p.x - c.x) / (r[0] * k), (p.y - c.y) / (r[1] * k)) >= 1.1;
  const pier = { x: C.x + 6, y: C.y + 74 }, trees = [];
  for (let i = 0; trees.length < 24 && i < 300; i++) {            // round the rim, not on the way to the pier
    const [x, y] = on(i * 2.39996, [131 - (i % 3) * 2.5, 70 - (i % 3) * 1.6]), p = { x: C.x + x, y: C.y + y };
    if (!free(p, places.graveyard, GRAVES) || !free(p, field, FIELD)) continue;
    if (Math.abs(p.x - pier.x) > 12 && !trees.some(t => Math.hypot(t.x - p.x, (t.y - p.y) * 1.5) < 13)) trees.push({ ...p, ph: rnd('t' + i) * 6, k: 1.25 + rnd('k' + i) * 0.5 });
  }
  return { k, streets: b.streets.map(s => [s[0] * k, s[1] * k]), radials: RADIALS, places, field, trees, pier,
    spots: b.spots.map(p => ({ ...put([p.x, p.y]), ring: p.ring })) };
}

/** A walk by the streets from one point to another: round the ring, along a straight street, round again. [[x, y], ...] */
export function route(v, x0, y0, x1, y1) {
  const C = ISLAND, r = (x, y) => Math.hypot((x - C.x), (y - C.y) / FLAT);
  const near = d => v.streets.reduce((b, s, i) => Math.abs(s[0] - d) < Math.abs(v.streets[b][0] - d) ? i : b, 0);
  const lane = i => [v.streets[i][0] + v.k, v.streets[i][1] + 4.5 * v.k], out = [];
  const angle = (x, y, s) => Math.atan2((y - C.y) / s[1], (x - C.x) / s[0]);
  const to = (a, s) => { const [x, y] = on(a, s); out.push([C.x + x, C.y + y]); };
  const round = (a, b, s) => { const d = turn(a, b), n = Math.max(1, Math.ceil(Math.abs(d) / 0.16)); for (let i = 1; i <= n; i++) to(a + d * i / n, s); };
  const i0 = near(r(x0, y0)), i1 = near(r(x1, y1)), a0 = angle(x0, y0, lane(i0)), a1 = angle(x1, y1, lane(i1));
  if (i0 === i1) round(a0, a1, lane(i0));
  else {
    const cost = m => Math.abs(turn(m, a0)) + Math.abs(turn(m, a1)), m = v.radials.reduce((b, q) => cost(q) < cost(b) ? q : b);
    round(a0, m, lane(i0)); to(m, lane(i1)); round(m, a1, lane(i1));
  }
  out.push([x1, y1]);
  return out;
}
export const long = (x, y, path) => path.reduce(([d, px, py], [qx, qy]) => [d + Math.hypot(qx - px, qy - py), qx, qy], [0, x, y])[0];
