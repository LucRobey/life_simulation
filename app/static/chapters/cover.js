/* The cover: the current world's village in one year (LAYOUT.md §4.0, APP.md §8.6).
 * Every mark comes from the scene: houses by wealth fifth (count and size), pegs by fifth
 * (coloured by its mean happiness), graves (deaths of the last years), trees (mean happiness).
 * Positions are computed here from stable ids, so the same run always looks the same.
 * God's hand: pegs turn toward the mouse (F), trees shake when pointed at, a clicked peg is
 * lifted while its sheet is open (A). */
import * as toy from '../lib/toy.js';

export const CX = 162, CY = 106, IR = 140;
const HOUSE_K = 1.6, PEG_K = 1.2, TREE_K = 1.5;
const GRAVES = { x: CX + 66, y: CY + 30 }, BOARD = { x: CX - 84, y: CY + 20 };

/** A stable number in [0, 1) from a string (the same id always lands on the same spot). */
export function hash(str) { let h = 2166136261; for (const c of str) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return ((h >>> 0) % 10007) / 10007; }
const far = (p, list, d) => list.every(q => Math.hypot(p.x - q.x, (p.y - q.y) * 1.4) > d);

export function make(scene) {
  const obj = id => scene.objects.find(o => o.id === id);
  const byKind = k => scene.objects.filter(o => o.kind === k);
  /* houses: a sunflower spiral from the middle of the island, the richest fifth in the centre */
  const houses = [], fifths = byKind('houses').sort((a, b) => b.group - a.group);
  const total = fifths.reduce((n, o) => n + o.count, 0);
  const avoid = [GRAVES, BOARD];
  for (let i = 0, k = 0; houses.length < total && i < total * 4; i++) {
    const r = Math.sqrt((i + 0.5) / (total * 1.35)), a = i * 2.39996;
    const p = { x: CX - 8 + r * 92 * Math.cos(a), y: CY - 4 + r * 44 * Math.sin(a) };
    if (!far(p, avoid, 22)) continue;
    let left = k; const f = fifths.find(o => (left -= o.count) < 0); k++;
    p.x += (hash(f.id + k) - 0.5) * 3; p.y += (hash(k + f.id) - 0.5) * 2;
    houses.push({ ...p, id: f.id, size: f.value, group: f.group });
  }
  /* pegs: each lives near a house of its own fifth and wanders around it */
  const pegs = [];
  for (const o of byKind('people')) {
    const home = houses.filter(h => h.group === o.group);
    for (let j = 0; j < o.count; j++) {
      const h = home[j % Math.max(1, home.length)] || { x: CX, y: CY };
      pegs.push({ id: o.id, hx: h.x, hy: h.y + 5, x: h.x, y: h.y + 5, ph: hash(o.id + j) * 6.28, sp: 0.15 + hash(j + o.id) * 0.2,
        color: toy.happyColor(o.value), lift: 0 });
    }
  }
  /* graves: rows in the graveyard, the oldest at the back */
  const gy = obj('graveyard'), graves = [], cols = 7;
  for (let i = 0; i < (gy ? gy.count : 0); i++) graves.push({ x: GRAVES.x - 15 + (i % cols) * 5 + (Math.floor(i / cols) % 2) * 2.5, y: GRAVES.y - 8 + Math.floor(i / cols) * 4.5 });
  /* trees: on the rim of the island, where nothing else stands */
  const tr = obj('trees'), trees = [];
  for (let i = 0; trees.length < (tr ? tr.count : 0) && i < 60; i++) {
    const a = hash('tree' + i) * 6.283, p = { x: CX + 104 * Math.cos(a), y: CY - 2 + 52 * Math.sin(a) };
    if (far(p, [...houses, ...avoid, ...trees], 12)) trees.push({ ...p, ph: hash('ph' + i) * 6, shake: 0 });
  }

  const view = { selected: null, sheetOpen: 0, shift: 0, hits: [], hot: null };
  let hover = null;

  view.frame = (s, dt) => {
    const c = s.ctx, t = toy.tokens(), m = s.mouse;
    view.shift = toy.lerp(view.shift, -view.sheetOpen * 320 * 0.45, 0.12);
    toy.sea(c, s.W, s.H, s.t);
    c.save(); c.translate(view.shift, 0);
    const mm = m ? { x: m.x - view.shift, y: m.y } : null;
    const bob = toy.bob(s.t, 0, 0.5), at = (x, y, k, fn) => { c.save(); c.translate(x, y + bob); c.scale(k, k); fn(); c.restore(); };
    toy.island(c, CX, CY + bob, IR, { side: 10 });
    toy.ellipse(c, GRAVES.x, GRAVES.y - 2 + bob, 22, 10, t.sand);
    const hits = [], items = [], ring = (id, x, y, rx) => {
      if (view.selected === id) toy.ring(c, x, y + bob, rx, { selected: true });
      else if (hover && hover.id === id) toy.ring(c, x, y + bob, rx); };
    for (const h of houses) {
      hits.push({ id: h.id, x: h.x, y: h.y - 6, r: 7 + h.size * 1.5 });
      items.push({ y: h.y, d() { ring(h.id, h.x, h.y, 7 + h.size * 1.5); at(h.x, h.y, HOUSE_K, () => toy.house(c, 0, 0, h.size)); } });
    }
    for (const p of pegs) {
      const held = view.selected === p.id && view.held === p;
      if (!s.reduced && !held) { p.x = p.hx + Math.sin(s.t * p.sp + p.ph) * 7; p.y = p.hy + Math.sin(s.t * p.sp * 0.7 + p.ph * 2) * 2.5; toy.attend(p, mm, 26, 3); }
      p.lift = toy.lerp(p.lift, held ? 8 + toy.hop(s.t * 0.4, p.ph, 1) : hover && hover.peg === p ? 2 : 0, 0.2);
      hits.push({ id: p.id, peg: p, x: p.x, y: p.y - 5, r: 4.5 });
      items.push({ y: p.y, d() { ring(p.id, p.x, p.y, 3.5); toy.peg(c, p.x, p.y + bob, { color: p.color, k: PEG_K, lift: p.lift }); } });
    }
    if (gy) {
      hits.push({ id: 'graveyard', x: GRAVES.x, y: GRAVES.y - 3, r: 20 });
      items.push({ y: GRAVES.y - 12, d() { ring('graveyard', GRAVES.x, GRAVES.y - 1, 24); } });
      for (const g of graves) items.push({ y: g.y, d() { toy.grave(c, g.x, g.y + bob, 1); } });
    }
    for (const tr_ of trees) {
      const near = mm && Math.hypot(mm.x - tr_.x, mm.y - tr_.y + 7) < 8;
      tr_.shake = toy.lerp(tr_.shake, near && !s.reduced ? 1 : 0, 0.1);
      hits.push({ id: 'trees', x: tr_.x, y: tr_.y - 7, r: 6 });
      items.push({ y: tr_.y, d() { ring('trees', tr_.x, tr_.y, 5); toy.tree(c, tr_.x, tr_.y + bob, TREE_K, toy.bob(s.t, tr_.ph, 0.3, 5) + tr_.shake * Math.sin(s.t * 22) * 0.6); } });
    }
    if (obj('board')) {
      hits.push({ id: 'board', x: BOARD.x, y: BOARD.y - 10, r: 9 });
      items.push({ y: BOARD.y, d() { ring('board', BOARD.x, BOARD.y, 9); toy.noticeBoard(c, BOARD.x, BOARD.y + bob, 1.3, 5); } });
    }
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    c.restore();
    view.hits = hits; view.mm = mm;
  };

  view.hover = s => {
    const mm = s.mouse ? { x: s.mouse.x - view.shift, y: s.mouse.y } : null; hover = null;
    if (!mm) return null;
    let best = Infinity;
    for (const h of view.hits) { const d = Math.hypot(mm.x - h.x, (mm.y - h.y) * 1.3); if (d < h.r && d < best) { best = d; hover = h; } }
    return hover ? obj(hover.id) : null;
  };
  view.click = () => { view.held = hover && hover.peg ? hover.peg : null; };
  /** Where an object stands, as fractions of the stage (rooms zoom in from there). */
  view.where = id => { const h = view.hits.find(x => x.id === id); return h ? { x: (h.x + view.shift) / 320, y: h.y / 200 } : null; };
  return view;
}
