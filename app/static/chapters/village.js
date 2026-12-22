/* The village on the island (LIVING_ISLAND.md §2), shared by The years, The people and The findings: the land, the streets,
 * the public places, the graves, the trees, the field and the pier. Where things stand comes from lib/streets.js, how they
 * are drawn from lib/toy.js; the homes and the people on them belong to each chapter. */
import * as toy from '../lib/toy.js';
import { ISLAND, village as layout } from '../lib/streets.js';

export const HOME_K = 1.42, PEG_K = 0.79, GRAVES_MAX = 28;                    // a home at scale 1, its people against it; the graveyard holds this many graves
export const HOUSES = ['bakery', 'school', 'market', 'nursery', 'manor'];
const SIGN = { bakery: 'body', school: 'learning', market: 'money', nursery: 'family', manor: 'money' };
const clamp = v => Math.max(0, Math.min(1, v));

/** The seasons of a lived year, all decoration: phase 0..1 through the year, or null = no season (the land at rest). */
export function season(p) {
  if (p == null) return { fall: 0, snow: 0, bloom: 0, grow: 1, ripe: 0.7 };
  return { bloom: clamp(1 - Math.abs(p - 0.2) / 0.14), fall: clamp(1 - Math.abs(p - 0.68) / 0.16), snow: clamp(1 - Math.abs(p - 0.93) / 0.12) + (p < 0.06 ? 1 - p / 0.06 : 0),
    grow: clamp(p / 0.6) * (p > 0.72 ? 0.15 : 1), ripe: clamp((p - 0.3) / 0.3) };
}

/** Draw something that stands at (x, y) and grows out of the ground: g 0..1; sq 0..1 = the bounce after a change. */
export function stand(c, x, y, g, k, draw, sq = 0) {
  if (g < 0.02) return;
  const q = Math.sin(sq * Math.PI * 3) * 0.16 * sq;
  c.save(); c.translate(x, y); c.scale(k * (1 + q) * (0.6 + 0.4 * g), k * (1 - q) * g); draw(); c.restore();
}

/**
 * The village for at most `most` homes: {k, spots, places, pier, ground(...), items(...)}.
 * o = {row (the year's marks: graves, trees), S (season()), a (1 = the whole island; toward 0 it shrinks away, when a lens pulls it apart)}.
 */
export function make(most) {
  const v = layout(most), C = ISLAND, k = v.k, G = v.places.graveyard;
  const grow = new Array(v.trees.length).fill(null);                         // trees come and go with the years
  /* flat on the ground: the land, the streets, the field, the pier. Returns the grass {cx, cy, rx, ry} */
  v.ground = (c, s, { S, a = 1, roads = s.roads ?? 1, light = false, pier = true }) => {
    if (a < 0.03) return null;
    const g = toy.land(c, C.x, C.y, C.rx * a, C.ry * a, { t: s.t, fall: S.fall, snow: S.snow, light });
    c.save(); c.globalAlpha = a ** 3 * roads; c.translate(C.x, C.y); c.scale(a, a); c.translate(-C.x, -C.y);      // everything on it shrinks with it
    if (a > 0.5) {
      toy.streets(c, C.x, C.y, v.streets, v.radials, { k, to: pier ? [v.pier.x, v.pier.y - 1] : null });
      toy.field(c, v.field.x, v.field.y, { t: s.t, k, grow: S.grow, ripe: S.ripe });
      if (pier) toy.pier(c, v.pier.x, v.pier.y, { t: s.t });
      toy.ellipse(c, G.x, G.y, 19 * k, 11 * k, toy.mix(toy.tokens().grass3, toy.tokens().sand, 0.35));
    }
    c.restore();
    return g;
  };
  /* standing on it, back to front with the homes: pushed on `items` as {y, d()}. o.place(id, x, y, r, draw(lift)) may take a place
     over (its ring, its hit); without it the places are only drawn. o.signs = false: no picture signs */
  v.items = (c, s, items, { row, S, a = 1, place, signs = true }) => {
    if (a < 0.03) return;
    const rise = s.rise || (() => 1);                                       // a change of chapter: 0 = in the ground, 1 = standing
    const X = x => C.x + (x - C.x) * a, Y = y => C.y + (y - C.y) * a;
    const one = place || ((id, x, y, r, draw) => items.push({ y, d: () => draw(0) }));
    const up = (id, r, draw) => { const p = v.places[id]; one(id, X(p.x), Y(p.y), r * k, lift => stand(c, X(p.x), Y(p.y) - lift, a * rise(p.x, p.y), k, draw)); };
    for (const id of HOUSES) up(id, 9, () => toy.place(c, id, 0, 0, toy.topicColor(SIGN[id]), 1, { sign: signs }));
    up('square', 7, () => toy.well(c, 0, 0, 1.15));
    up('board', 7, () => toy.noticeBoard(c, 0, 0, 0.95, 5));
    if (row.papers != null) up('stand', 7, () => toy.newsStand(c, 0, 0, 0.9, row.papers));
    for (let i = 0; i < Math.min(row.graves, GRAVES_MAX); i++) {              // more than that: the count is in the graveyard's sheet
      const x = X(G.x + (-12 + (i % 6) * 4.8 + (Math.floor(i / 6) % 2) * 2) * k), y = Y(G.y + (-5 + Math.floor(i / 6) * 3.6) * k);
      items.push({ y, d: () => stand(c, x, y, a * rise(x, y), k, () => toy.grave(c, 0, 0, 0.95)) });
    }
    v.trees.forEach((t, i) => {
      const want = i < row.trees ? 1 : 0; grow[i] = grow[i] == null || s.reduced ? want : toy.lerp(grow[i], want, 0.05);
      if (grow[i] * a > 0.03) items.push({ y: Y(t.y), d: () => stand(c, X(t.x), Y(t.y), a * grow[i] * rise(t.x, t.y), 1, () => toy.tree(c, 0, 0, t.k, toy.bob(s.t, t.ph, 0.35, 5), S)) });
    });
  };
  return v;
}
