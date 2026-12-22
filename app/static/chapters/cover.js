/* The cover: the current world's village at night, in one year (LAYOUT.md §4.0, LIVING_ISLAND.md §3.6).
 * The homes are the followed households, each where it stands in The years. A window is lit when everyone in it ate enough
 * that year (the server's `night`), so a dark window means someone went short. People are indoors. Graves are the deaths of
 * the last years, trees the mean happiness. The dark, the lamps and the fireflies are drawn by the shell (view.night).
 * God's hand: a pointed home gets a ring and rises (A), a click walks into it in The people; trees shake when pointed at. */
import * as toy from '../lib/toy.js';
import * as village from './village.js';
import { ISLAND } from '../lib/streets.js';

/** A stable number in [0, 1) from a string (the same id always lands on the same spot). */
export function hash(str) { let h = 2166136261; for (const c of str) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return ((h >>> 0) % 10007) / 10007; }
const CONDS = ['A ruin', 'A shack', 'A house', 'A nice house', 'A manor'];

export function make(scene, shell = {}) {
  const obj = id => scene.objects.find(o => o.id === id), N = scene.night || { homes: [], at: [], slots: 6 };
  const land = village.make(N.slots), G = land.places.graveyard, K = village.HOME_K * land.k, S = { ...village.season(null) };
  const slot = new Map(N.at.map(([hh, , i]) => [hh, i]));
  const homes = N.homes.map(h => ({ id: h[0], cond: h[1], lit: !!h[2], n: h[3].length, lift: 0, ...land.spots[slot.get(h[0])] })).sort((a, b) => a.y - b.y);
  const row = { graves: (obj('graveyard') || { count: 0 }).count, trees: (obj('trees') || { count: 0 }).count };
  /* the lights of the night: the windows of the homes where everyone ate, and the lamps of the streets (decoration) */
  const lamps = land.radials.flatMap(a => [land.streets[0], land.streets[land.streets.length - 1]].map(([rx, ry]) => ({ x: ISLAND.x + Math.cos(a + 0.07) * rx, y: ISLAND.y + Math.sin(a + 0.07) * ry + 2 })))
    .filter(p => [...homes, ...Object.values(land.places)].every(h => Math.hypot(p.x - h.x, p.y - h.y) > 9 * land.k));
  const view = { selected: null, hits: [], world: 'village', night: { windows: homes.filter(h => h.lit).map(h => ({ x: h.x, y: h.y, k: K })), lamps } };
  let hover = null;

  view.frame = s => {
    const c = s.ctx, hits = [], items = [], rise = s.rise || (() => 1);
    toy.sea(c, s.W, s.H, s.t, s.view);
    land.ground(c, s, { S });
    const place = (id, x, y, r, draw) => {
      if (id !== 'board') { items.push({ y, d: () => draw(0) }); return; }
      const on = hover && hover.id === id;
      hits.push({ id, x, y: y - 6 * land.k, r });
      items.push({ y, d() { if (on || view.selected === id) toy.ring(c, x, y, r, { selected: view.selected === id }); draw(on && !s.reduced ? 1.4 : 0); } });
    };
    if (view.selected === 'graveyard' || (hover && hover.id === 'graveyard')) toy.ring(c, G.x, G.y, 20 * land.k, { ry: 12 * land.k, selected: view.selected === 'graveyard' });
    hits.push({ id: 'graveyard', x: G.x, y: G.y - 2, r: 15 * land.k });
    land.trees.slice(0, row.trees).forEach(t => hits.push({ id: 'trees', x: t.x, y: t.y - 6, r: 6 }));
    land.items(c, s, items, { row, S, place, signs: false });
    for (const h of homes) {
      const on = hover && hover.home === h;
      h.lift = toy.lerp(h.lift, on && !s.reduced ? 1.2 : 0, 0.2);
      items.push({ y: h.y, d() { if (on) toy.ring(c, h.x, h.y, 6 * K);
        village.stand(c, h.x, h.y - h.lift, rise(h.x, h.y), K, () => toy.home(c, 0, 0, h.cond, { smoke: h.lit, t: s.t + h.id * 0.37 })); } });
      hits.push({ id: 'home:' + h.id, home: h, x: h.x, y: h.y - 3.5 * K, r: 5 * K });
    }
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    view.hits = hits;
  };

  view.hover = s => {
    const m = s.mouse; hover = null;
    if (!m) return null;
    let best = Infinity;
    for (const h of view.hits) { const d = Math.hypot(m.x - h.x, m.y - h.y); if (d < h.r && d < best) { best = d; hover = h; } }
    if (!hover) return null;
    if (!hover.home) return obj(hover.id);
    const h = hover.home;
    return { id: hover.id, label: CONDS[h.cond], tip: `${h.n} ${h.n === 1 ? 'person lives' : 'people live'} here<br>${h.lit ? 'lit: everyone ate enough this year' : 'dark: someone went short of food this year'}<br><i>click to walk in</i>` };
  };
  view.click = () => { if (hover && hover.home && shell.go) shell.go('people', { open: 'house:' + hover.home.id }); };
  /** Where an object stands, as fractions of the stage (rooms zoom in from there). */
  view.where = id => { const h = view.hits.find(x => x.id === id); return h ? { x: h.x / 320, y: h.y / 200 } : null; };
  return view;
}
