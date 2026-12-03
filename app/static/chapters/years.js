/* The years (LAYOUT.md §4.3, APP.md §8.3 B1 B2, M4): the village in the year of the time bar.
 * Every mark comes from the scene's timeline (one row per year, computed by the server like the
 * cover): houses by wealth fifth (count and size), pegs by fifth coloured by its happiness,
 * graves of the last years, trees for mean happiness. The seven places and the notice board stand
 * at fixed spots; houses take the free spots of a sunflower spiral, the richest fifth in the
 * middle, so a growing village grows outwards.
 * God's hand: pegs turn toward the mouse (F); a pointed place rises a little; the clicked place
 * keeps its ring while its sheet is open (A). */
import * as toy from '../lib/toy.js';
import { hash } from './cover.js';

const CX = 162, CY = 106, IR = 140, HOUSE_K = 1.6, PEG_K = 1.2, TREE_K = 1.5;
const PLACES = {
  square: { x: CX - 76, y: CY + 4 }, board: { x: CX - 62, y: CY + 27 }, bakery: { x: CX - 50, y: CY - 30 },
  school: { x: CX + 46, y: CY - 34 }, market: { x: CX - 24, y: CY + 38 }, nursery: { x: CX + 22, y: CY + 40 },
  graveyard: { x: CX + 72, y: CY + 18 },
};
const SIGN = { bakery: 'body', school: 'learning', market: 'money', nursery: 'family', manor: 'money' };
const far = (p, list, d) => list.every(q => Math.hypot(p.x - q.x, (p.y - q.y) * 1.4) > d);

export function make(scene) {
  const obj = id => scene.objects.find(o => o.id === id);
  const rows = scene.timeline, byYear = new Map(rows.map(r => [r.year, r]));
  /* the spots of the houses: as many as the biggest year needs, the first ones in the middle */
  const most = Math.max(...rows.map(r => r.houses.reduce((n, h) => n + h.count, 0)));
  const spots = [], avoid = Object.values(PLACES);
  for (let i = 0; spots.length < most && i < most * 6; i++) {
    const r = Math.sqrt((i + 0.5) / (most * 1.5)), a = i * 2.39996;
    const p = { x: CX - 6 + r * 96 * Math.cos(a), y: CY - 6 + r * 46 * Math.sin(a) };
    if (far(p, avoid, 19)) spots.push({ x: p.x + (hash('h' + i) - 0.5) * 3, y: p.y + (hash(i + 'h') - 0.5) * 2 });
  }
  const pegPool = new Map(), treeSpots = [];
  for (let i = 0; treeSpots.length < 24 && i < 120; i++) {
    const a = hash('tree' + i) * 6.283, p = { x: CX + 106 * Math.cos(a), y: CY - 2 + 53 * Math.sin(a) };
    if (far(p, [...avoid, ...treeSpots], 12)) treeSpots.push({ ...p, ph: hash('ph' + i) * 6 });
  }
  let row = rows[rows.length - 1], houses = [], pegs = [], manor = null;

  function layout(r) {
    row = r; houses = []; pegs = [];
    let k = 0;
    for (const h of [...r.houses].sort((a, b) => b.group - a.group))       // the richest fifth first, in the middle
      for (let j = 0; j < h.count && k < spots.length; j++, k++) houses.push({ ...spots[k], size: h.size, group: h.group });
    manor = houses[0] || null;
    for (const pg of r.pegs) {
      const home = houses.filter(h => h.group === pg.group);
      for (let j = 0; j < pg.count; j++) {
        const key = `${pg.group}:${j}`, h = home[j % Math.max(1, home.length)] || { x: CX, y: CY };
        let p = pegPool.get(key);
        if (!p) { p = { x: h.x, y: h.y + 5, ph: hash(key) * 6.28, sp: 0.15 + hash(key + 'sp') * 0.2 }; pegPool.set(key, p); }
        p.hx = h.x; p.hy = h.y + 5; p.color = toy.happyColor(pg.H);
        pegs.push(p);
      }
    }
  }
  layout(row);

  const view = { selected: null, sheetOpen: 0, shift: 0, hits: [], timeline: rows };
  let hover = null;
  view.setYear = y => {                                               // the year asked, or the nearest one logged
    const r = byYear.get(y) || rows.reduce((b, x) => Math.abs(x.year - y) < Math.abs(b.year - y) ? x : b);
    if (r !== row) layout(r); };
  view.row = () => row;

  view.frame = s => {
    const c = s.ctx, t = toy.tokens(), m = s.mouse;
    view.shift = toy.lerp(view.shift, -view.sheetOpen * 320 * 0.45, 0.12);
    toy.sea(c, s.W, s.H, s.t);
    c.save(); c.translate(view.shift, 0);
    const mm = m ? { x: m.x - view.shift, y: m.y } : null;
    const bob = toy.bob(s.t, 0, 0.5), at = (x, y, k, fn) => { c.save(); c.translate(x, y + bob); c.scale(k, k); fn(); c.restore(); };
    toy.island(c, CX, CY + bob, IR, { side: 10 });
    const G = PLACES.graveyard;
    toy.ellipse(c, G.x, G.y - 2 + bob, 20, 9, t.sand);
    const hits = [], items = [];
    const ring = (id, x, y, rx) => {
      if (view.selected === id) toy.ring(c, x, y + bob, rx, { selected: true });
      else if (hover && hover.id === id) toy.ring(c, x, y + bob, rx); };
    const lift = id => (hover && hover.id === id && !s.reduced ? 1.2 : 0);
    const place = (id, x, y, r, draw) => { hits.push({ id, x, y: y - 6, r }); items.push({ y, d() { ring(id, x, y, r); draw(); } }); };
    for (const h of houses) {
      if (h === manor) continue;
      items.push({ y: h.y, d() { at(h.x, h.y, HOUSE_K, () => toy.house(c, 0, 0, h.size)); } });
    }
    if (manor) place('manor', manor.x, manor.y, 9, () => { at(manor.x, manor.y - lift('manor'), HOUSE_K, () => toy.house(c, 0, 0, manor.size)); toy.signPost(c, manor.x + 8, manor.y + bob - 1, toy.topicColor('money'), 0.8); });
    for (const id of ['bakery', 'school', 'market', 'nursery']) {
      const p = PLACES[id];
      place(id, p.x, p.y, 9, () => { at(p.x, p.y - lift(id), HOUSE_K, () => toy.house(c, 0, 0, id === 'nursery' ? 0 : 1)); toy.signPost(c, p.x + 8, p.y + bob - 1, toy.topicColor(SIGN[id]), 0.8); });
    }
    place('square', PLACES.square.x, PLACES.square.y, 8, () => toy.well(c, PLACES.square.x, PLACES.square.y + bob - lift('square'), 1.2));
    place('board', PLACES.board.x, PLACES.board.y, 8, () => toy.noticeBoard(c, PLACES.board.x, PLACES.board.y + bob - lift('board'), 1.2, 5));
    hits.push({ id: 'graveyard', x: G.x, y: G.y - 3, r: 18 });
    items.push({ y: G.y - 12, d() { ring('graveyard', G.x, G.y - 1, 22); } });
    for (let i = 0, cols = 7; i < row.graves; i++) {
      const gx = G.x - 15 + (i % cols) * 5 + (Math.floor(i / cols) % 2) * 2.5, gy = G.y - 8 + Math.floor(i / cols) * 4.5;
      if (gy > G.y + 8) break;                                             // the graveyard is full: the count is in its sheet
      items.push({ y: gy, d() { toy.grave(c, gx, gy + bob, 1); } });
    }
    for (const p of pegs) {
      if (!s.reduced) { p.x = p.hx + Math.sin(s.t * p.sp + p.ph) * 7; p.y = p.hy + Math.sin(s.t * p.sp * 0.7 + p.ph * 2) * 2.5; toy.attend(p, mm, 26, 3); }
      items.push({ y: p.y, d() { toy.peg(c, p.x, p.y + bob, { color: p.color, k: PEG_K }); } });
    }
    for (const tr of treeSpots.slice(0, row.trees)) items.push({ y: tr.y, d() { toy.tree(c, tr.x, tr.y + bob, TREE_K, toy.bob(s.t, tr.ph, 0.3, 5)); } });
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    c.restore();
    view.hits = hits;
  };

  view.hover = s => {
    const mm = s.mouse ? { x: s.mouse.x - view.shift, y: s.mouse.y } : null; hover = null;
    if (!mm) return null;
    let best = Infinity;
    for (const h of view.hits) { const d = Math.hypot(mm.x - h.x, (mm.y - h.y) * 1.3); if (d < h.r && d < best) { best = d; hover = h; } }
    return hover ? obj(hover.id) : null;
  };
  view.where = id => { const h = view.hits.find(x => x.id === id); return h ? { x: (h.x + view.shift) / 320, y: h.y / 200 } : null; };
  return view;
}
