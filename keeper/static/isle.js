// The keeper's islands, drawn with the app's kit. Who lives where, moods, homes' conditions, births, weddings and
// deaths come from the engine, on the day of the year they happen; walks, trees and the time of year are decoration.
import * as toy from '../kit/lib/toy.js';
import { village, route, ISLAND } from '../kit/lib/streets.js';

const { sin, cos, min, max, hypot, floor, abs, PI } = Math;
const clamp = (v, a = 0, b = 1) => max(a, min(b, v)), lerp = toy.lerp;
const rnd = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; };
const back = f => { f = clamp(f); return 1 + 2.5 * (f - 1) ** 3 + 1.5 * (f - 1) ** 2; };
const K = 1.3;
export const V = village(100);
const door = (h, k) => [h.x + (-5 + (k % 4) * 3.4) * K * 0.8, h.y + (3.2 + (k % 2) * 1.4 + (k > 3 ? 3 : 0)) * K * 0.8];

/** One village: homes, people, graves. set(scene) = as it is; live(year, seconds) = play what happened, then as it is. */
export class Village {
  constructor() { this.homes = new Map(); this.folk = new Map(); this.graves = []; this.tags = []; this.todo = []; this.hungry = 0; this.sounds = null; this.quiet = false; }

  /** The same village, standing still: the start of a twin. */
  copy() {
    const v = new Village();
    for (const [id, h] of this.homes) if (!h.gone) v.homes.set(id, { ...h, g: 1, sq: 0 });
    for (const [id, p] of this.folk) if (!p.soul) v.folk.set(id, { ...p, path: [], g: 1, hop: 0 });
    v.graves = this.graves.map(g => ({ ...g })); v.quiet = true;
    return v;
  }
  home(id, cond, live) {
    let h = this.homes.get(id);
    if (!h) {
      const used = new Set([...this.homes.values()].map(x => x.slot)); let i = 0; while (used.has(i)) i++;
      const s = V.spots[i % V.spots.length];
      h = { id, slot: i, x: s.x, y: s.y, g: live ? 0 : 1, sq: 0, cond }; this.homes.set(id, h);
    }
    if (h.cond !== cond) { h.cond = cond; if (live) h.sq = 1; }
    h.gone = false;
    return h;
  }
  tag(x, y, text, kind) { if (!this.quiet && this.tags.length < 9) this.tags.push({ x, y, text, kind, t: 0 }); }

  /** like = the other island of a comparison: a home that stands on both is drawn on the same spot. */
  set(scene, live = false, like = null) {
    if (like) this.settle(scene, like);
    const here = new Set(scene.homes.map(h => h[0])), seen = new Set(), n = new Map();
    for (const [id, cond] of scene.homes) this.home(id, cond, live).hungry = false;
    for (const h of this.homes.values()) if (!here.has(h.id)) live ? h.gone = true : this.homes.delete(h.id);
    for (const [id, hid, sex, age, H, need, school] of scene.people) {
      seen.add(id);
      const h = this.homes.get(hid), k = n.get(hid) || 0; n.set(hid, k + 1); if (need) h.hungry = true;
      const [dx, dy] = door(h, k); let p = this.folk.get(id);
      if (!p) { p = this.person(id, dx, dy); this.folk.set(id, p); }
      else if (p.hh !== hid && live) this.walk(p, dx, dy);
      if (!live) { p.x = dx; p.y = dy; p.path = []; p.out = false; }
      Object.assign(p, { hh: hid, k, sex, age, H, need, school });
    }
    for (const [id, p] of this.folk) if (!seen.has(id) && !p.soul) this.folk.delete(id);
  }
  settle(scene, like) {
    const here = scene.homes.map(h => h[0]), taken = new Set(), at = new Map();
    const take = (id, slot) => { at.set(id, slot); taken.add(slot); };
    for (const id of here) { const h = like.homes.get(id); if (h && !h.gone) take(id, h.slot); }
    for (const id of here) { const h = this.homes.get(id); if (!at.has(id) && h && !taken.has(h.slot)) take(id, h.slot); }
    let i = 0; for (const id of here) if (!at.has(id)) { while (taken.has(i)) i++; take(id, i); }
    this.homes.clear();
    for (const [id, cond] of scene.homes) { const slot = at.get(id), s = V.spots[slot % V.spots.length]; this.homes.set(id, { id, slot, x: s.x, y: s.y, g: 1, sq: 0, cond }); }
  }
  person(id, x, y) { return { id, x, y, g: 1, path: [], ph: rnd('p' + id) * 7, wait: 1 + rnd(id) * 12, hop: 0, H: 0.7, age: 30, sex: 0 }; }
  walk(p, x, y) { p.path = route(V, p.x, p.y, x, y); p.out = false; }
  bury(hungry) {
    const i = this.graves.length, r = i % 42, G = V.places.graveyard;
    if (i >= 42) this.graves[r] = null;
    const g = { x: G.x - 13 + (r % 7) * 4.3 + (floor(r / 7) % 2) * 2, y: G.y - 7 + floor(r / 7) * 3.1, g: this.quiet ? 1 : 0, hungry };
    if (i >= 42) this.graves[r] = g; this.graves.push(g);
    if (hungry) this.hungry++;
  }
  /** The year: each thing on its day, then the island as the engine left it. */
  live(year, seconds) {
    this.flush();
    const next = new Map(year.people.map(p => [p[0], p])), cond = new Map(year.homes);
    const at = (t, fn) => this.todo.push({ t: t * seconds * 0.92, fn });
    const goHome = id => { const p = this.folk.get(id), q = next.get(id); if (!p || !q) return; const h = this.home(q[1], cond.get(q[1]) ?? 2, true); p.hh = q[1]; this.walk(p, ...door(h, p.k || 0)); };
    for (const e of year.news) at(e.t, () => {
      const p = this.folk.get(e.id);
      if (e.k === 'born') {
        const m = this.folk.get(e.of), q = next.get(e.id); if (!m || !q) return;
        const h = this.homes.get(m.hh) || m, c = this.person(e.id, h.x + 5, h.y + 5); Object.assign(c, { g: 0, age: 0, H: q[4], sex: q[2], hh: m.hh, k: 3, hop: 2 }); this.folk.set(e.id, c);
        this.tag(c.x, c.y - 7, e.n, 'heart'); this.sound('born');
      } else if (e.k === 'died') {
        if (p) { p.soul = 0.001; p.path = []; this.tag(p.x, p.y - 8, e.hungry ? `${e.n}, ${e.age}: hunger` : `${e.n}, ${e.age}`, e.hungry ? 'hunger' : ''); }
        this.bury(e.hungry); this.sound(e.hungry ? 'hunger' : 'died');
      } else if (e.k === 'wed' && p) {
        const o = this.folk.get(e.to); p.hop = 1.6; if (o) o.hop = 1.6;
        this.tag(p.x, p.y - 8, `${e.n} and ${e.m}`, 'heart'); goHome(e.id); goHome(e.to); this.sound('wed');
      } else if (e.k === 'leaves') goHome(e.id);
    });
    at(1.02, () => this.set(year, true));
  }
  flush() { const all = this.todo.sort((a, b) => a.t - b.t); this.todo = []; for (const x of all) x.fn(); }
  sound(name) { if (this.sounds && !this.quiet) this.sounds(name); }

  move(dt, reduced) {
    if (this.todo.length) { const due = this.todo.filter(x => (x.t -= dt) <= 0); this.todo = this.todo.filter(x => x.t > 0); due.sort((a, b) => a.t - b.t).forEach(x => x.fn()); }
    for (const h of this.homes.values()) { h.g = clamp(h.g + dt * (h.gone ? -1.6 : 1.8)); h.sq = max(0, h.sq - dt * 1.4); if (h.gone && h.g <= 0) this.homes.delete(h.id); }
    for (const g of this.graves) if (g) g.g = min(1, g.g + dt * 1.5);
    this.tags = this.tags.filter(t => (t.t += dt / 1.9) < 1);
    for (const p of this.folk.values()) {
      p.g = min(1, p.g + dt * 2); p.hop = max(0, p.hop - dt);
      if (p.soul) { p.soul += dt / 2.2; if (p.soul > 1) this.folk.delete(p.id); continue; }
      const h = this.homes.get(p.hh); p.walks = false;
      if (reduced) { if (h) [p.x, p.y] = door(h, p.k || 0); p.path = []; continue; }
      if (p.path.length) {
        const [tx, ty] = p.path[0], d = hypot(tx - p.x, ty - p.y), st = dt * (p.fast || 24); p.walks = true;
        if (d <= st) [p.x, p.y] = p.path.shift(); else { p.x += (tx - p.x) / d * st; p.y += (ty - p.y) / d * st; }
      } else if (h && !this.quiet && (p.wait -= dt) < 0) {
        if (p.out) { this.walk(p, ...door(h, p.k || 0)); p.wait = 6 + rnd(p.id + p.x) * 20; }
        else {
          const P = V.places, to = p.age < 6 ? null : p.school || p.age < 15 ? P.school : p.age > 64 ? P.square : [V.field, P.market, P.bakery, V.field][floor(rnd(p.id + 'd' + p.x) * 4)];
          if (to) { this.walk(p, to.x + (rnd(p.id) - 0.5) * 22, to.y + 5 + rnd(p.id + 'y') * 5); p.out = true; }
          p.wait = 4 + rnd(p.id + 'w' + p.y) * 7;
        }
      }
    }
  }

  /** Draw the island round ISLAND.x, ISLAND.y. o = {t, fall, snow, grow, signs, z, hot} */
  draw(c, o = {}) {
    const T = toy.tokens(), t = o.t || 0, S = ISLAND, P = V.places, items = [], add = (y, d) => items.push([y, d]);
    toy.land(c, S.x, S.y, S.rx, S.ry, { t, fall: o.fall, snow: o.snow, light: this.quiet });
    toy.streets(c, S.x, S.y, V.streets.slice(0, 4), V.radials, { k: V.k, to: [V.pier.x, V.pier.y - 1] });
    toy.pier(c, V.pier.x, V.pier.y, { t });
    toy.field(c, V.field.x, V.field.y, { t, k: V.k, grow: o.grow ?? 0.9, ripe: o.ripe ?? 0.6 });
    toy.ellipse(c, P.graveyard.x, P.graveyard.y, 19, 12, toy.mix(T.grass3, T.sand, 0.35));
    add(P.square.y, () => toy.well(c, P.square.x, P.square.y, 1.05));
    for (const [id, col] of [['bakery', T.food], ['school', T.school], ['market', T.money], ['nursery', T.love], ['manor', T.money]]) add(P[id].y, () => toy.place(c, id, P[id].x, P[id].y, col, V.k * 1.05));
    for (const g of this.graves) if (g) add(g.y, () => { if (g.g < 0.05) return; c.save(); c.translate(g.x, g.y); c.scale(1, back(g.g)); toy.grave(c, 0, 0, 0.8); if (g.hungry) toy.icon(c, 'loaf', 0, -2, 0.13); c.restore(); });
    for (const h of this.homes.values()) add(h.y, () => {
      const g = back(h.g), q = sin(h.sq * PI * 3) * 0.16 * h.sq; if (g < 0.03) return;
      c.save(); c.translate(h.x, h.y); c.scale(K * (1 + q) * (0.6 + 0.4 * g), K * (1 - q) * g); toy.home(c, 0, 0, h.cond, { smoke: !this.quiet && !h.hungry, light: this.homes.size > 60, t: t + h.slot }); c.restore();
    });
    for (const p of this.folk.values()) add(p.y, () => {
      const g = back(p.g), s = p.soul || 0; if (g < 0.05) return;
      c.save(); if (s) c.globalAlpha *= 1 - s;
      const lift = s ? s * 24 : p.walks ? toy.hop(t * 0.9, p.ph, 0.9) : p.hop > 0 ? toy.hop(t, p.ph, 2.2) : 0;
      toy.peg(c, p.x + (s ? sin(s * 9) * 1.3 : 0), p.y, { color: s ? T.card : toy.happyColor(p.H), sex: p.sex, child: p.age < 16, old: p.age >= 65, k: 1.12 * g, lift, slump: clamp((0.6 - p.H) * 3), need: p.need ? 2 : 0, t: t + p.ph });
      c.restore();
    });
    V.trees.forEach((r, i) => add(r.y, () => (i * 7 % V.trees.length) / V.trees.length < (this.cleared || 0) ? toy.ellipse(c, r.x, r.y, 1.5, 0.8, T.trunk) : toy.tree(c, r.x, r.y, r.k * 0.95, toy.bob(t, r.ph, 0.35, 5), { fall: o.fall, bloom: o.bloom })));
    if (this.extra) add(this.extra.y, () => this.extra.draw(c, t));
    items.sort((a, b) => a[0] - b[0]); for (const i of items) i[1]();
    /* signs stay readable: always inside the screen (an arrow when their place is outside), and names keep off them */
    const z = o.size, signs = (o.signs || []).map(([id, words, dy]) => {
      const p = id === 'field' ? V.field : P[id], wide = s => { c.font = `600 ${z}px ${T.font}`; return c.measureText(s).width / 2 + 2; };
      let text = words, w = wide(text), x = p.x; const [l, r] = o.see || [-1e9, 1e9];
      if (p.x < l) { text = '‹ ' + words; w = wide(text); } else if (p.x > r) { text = words + ' ›'; w = wide(text); }
      x = max(l + w, min(r - w, x)); return { text, x, y: p.y + dy, x0: x - w, x1: x + w, y0: p.y + dy - z, y1: p.y + dy + 2.2 };
    });
    for (const g of this.tags) {
      if (!g.box) this.park(c, g, signs, o.tag || 1, o.see);
      c.save(); c.translate(g.x, g.y); c.scale(o.tag || 1, o.tag || 1);              // readable on a phone too
      toy.wordTag(c, 0, 0, g.text, g.t, g.kind === 'heart' ? 'heart' : '');
      if (g.kind === 'hunger') { c.globalAlpha = clamp((1 - g.t) * 2.5); toy.icon(c, 'loaf', 0, -9 - g.t * 8, 0.24); }
      c.restore();
    }
    for (const s of signs) toy.nameTag(c, s.text, s.x, s.y, z);
  }
  /** Where a name rises: the nearest spot whose way up crosses no sign and no other name. */
  park(c, g, signs, k, see) {
    c.font = `600 3.4px ${toy.tokens().font}`; const w = (c.measureText(g.text).width / 2 + 2) * k, high = (g.kind ? 21 : 17) * k, x = g.x, y = g.y, [l, r] = see || [-1e9, 1e9];
    const boxAt = (dx, dy) => { const X = max(l + w, min(r - w, x + dx)); return { x: X, x0: X - w, x1: X + w, y0: y + dy - high, y1: y + dy }; };
    const over = (a, b) => max(0, min(a.x1, b.x1) - max(a.x0, b.x0)) * max(0, min(a.y1, b.y1) - max(a.y0, b.y0));
    let best = null, least = Infinity;
    for (const dy of [0, -9, 9, -18, 18, -30]) for (const dx of [0, -14, 14, -28, 28]) {
      const b = boxAt(dx, dy); let cost = abs(dx) * 1.5 + abs(dy);
      for (const s of signs) cost += 4 * over(b, s);
      for (const t of this.tags) if (t !== g && t.box) cost += over(b, t.box);
      if (cost < least) { least = cost; best = b; }
    }
    g.box = best; g.x = best.x; g.y = best.y1;
  }
}

/** The stage: your island, and beside it the twin while they are compared. */
export function createStage(canvas) {
  const T = toy.tokens(), cam = { z: 0 };
  let main = new Village(), twin = null, both = 0, bothGoal = 0, year = null, box = { t: 0, b: 0, l: 0, r: 0, clear: 0, panel: 0 }, signs = null, names = null, still = null;
  const tall = () => canvas.clientWidth < canvas.clientHeight * 0.9;
  const off = () => [336, 0];                                            // where the twin floats
  function frame(s, dt) {
    const W = canvas.clientWidth, H = canvas.clientHeight, w = W - box.l - box.r, h = H - box.t - box.b;
    both = s.reduced ? bothGoal : lerp(both, bothGoal, 1 - Math.exp(-dt * 3));
    if (Math.abs(both - bothGoal) < 0.002) both = bothGoal;
    const [ox, oy] = off(), b = bothGoal;
    const wide = 316 + Math.abs(ox) * b, high = 186 + Math.abs(oy) * b;
    let z = min(w / wide, h / high), x = ISLAND.x + ox * b / 2, y = ISLAND.y + 2 + oy * b / 2;
    if (!b && tall()) {                                                   // a phone: closer, drifting slowly over the island
      z = max(z, min(h / 200, 2.05)); const room = max(0, 306 - w / z) / 2; x += sin(s.t * 0.13) * room;
    }
    const e = s.reduced || !cam.z ? 1 : 1 - Math.exp(-dt * 3);
    cam.x = lerp(cam.x ?? x, x, e); cam.y = lerp(cam.y ?? y, y, e); cam.z = lerp(cam.z || z, z, e);
    const mx = box.l + w / 2, my = box.t + h / 2; cam.ox = lerp(cam.ox ?? mx, mx, e); cam.oy = lerp(cam.oy ?? my, my, e);
    return { x: cam.ox - cam.x * cam.z, y: cam.oy - cam.y * cam.z, k: cam.z };
  }
  /* the two names of a comparison: above the islands, but never under the papers at the top or the panel at the bottom */
  const nameY = at => min(max(ISLAND.y - 59, (box.clear + 20 - at.y) / at.k), (canvas.clientHeight - box.panel - 10 - at.y) / at.k);
  /* The twin hardly moves: it is painted once, and floats like a memory */
  function paint(k) {
    const c = document.createElement('canvas'), q = min(3, k); c.width = 340 * q; c.height = 212 * q;
    const x = c.getContext('2d'); x.setTransform(q, 0, 0, q, 8 * q, 6 * q); twin.draw(x, { t: 1 }); return c;
  }
  const st = toy.stage(canvas, { w: 320, h: 200, frame, onFrame(s, dt) {
    const c = s.ctx; toy.sea(c, 320, 200, s.t, s.view);
    main.move(dt, s.reduced);
    const o = { t: s.t, size: max(3.3, 12.5 / s.at.k), tag: max(1, 11 / (3.4 * s.at.k)), signs, see: [(4 - s.at.x) / s.at.k, (canvas.clientWidth - 4 - s.at.x) / s.at.k] };
    if (year) {
      year.t = min(1, year.t + dt / year.s); const f = year.t, fall = clamp(1 - Math.abs(f - 0.7) / 0.18), snow = clamp(1 - Math.abs(f - 0.95) / 0.12) + (f < 0.05 ? 1 - f / 0.05 : 0);
      if (!s.reduced) Object.assign(o, { fall: fall * 0.8, snow: clamp(snow) * 0.8, bloom: clamp(1 - Math.abs(f - 0.22) / 0.16), grow: clamp(f / 0.55), ripe: clamp((f - 0.3) / 0.3) });
    }
    if (twin && both > 0.01) {
      const [ox, oy] = off(); still = still || paint(st.scale);
      c.save(); c.globalAlpha = both * 0.78; c.drawImage(still, ox - 8, oy - 6 + toy.bob(s.t, 0, 0.8, 5) + (1 - both) * 14, 340, 212); c.restore();
      if (names && both > 0.6) { c.save(); c.globalAlpha = (both - 0.6) / 0.4; const z = 15 / s.at.k; toy.nameTag(c, names[1], ISLAND.x + ox, nameY(s.at), z); c.restore(); }
    }
    main.draw(c, o);
    if (names && both > 0.6) toy.nameTag(c, names[0], ISLAND.x, nameY(s.at), 15 / s.at.k);
  } });
  return {
    get main() { return main; }, reduced: st.reduced, tall,
    restart() { main = new Village(); twin = null; bothGoal = 0; year = null; return main; },
    box(v) { Object.assign(box, v); },
    signs(v) { signs = v; },
    year(s) { year = s ? { t: 0, s } : null; },
    compare(v, labels) { if (v) { twin = v; still = null; names = labels; } bothGoal = v ? 1 : 0; },
    /** The messenger: comes from the boat with the cards, waits at the square. */
    messenger(done) {
      const S = V.places.square, m = { x: V.pier.x, y: V.pier.y + 12, id: 'm' }; let sent = false;
      m.path = route(V, m.x, m.y, S.x + 12, S.y + 11);
      let prev = st.t;
      main.extra = { get y() { return m.y; }, leave() { m.path = route(V, m.x, m.y, V.pier.x, V.pier.y + 12); m.bye = true; }, draw(c, t) {
        const dt = min(0.05, t - prev); prev = t; let go = dt * 62;
        while (m.path.length && go > 0) { const [a, b] = m.path[0], d = hypot(a - m.x, b - m.y); if (d <= go) { [m.x, m.y] = m.path.shift(); go -= d; } else { m.x += (a - m.x) / d * go; m.y += (b - m.y) / d * go; go = 0; } }
        const lift = m.path.length ? toy.hop(t * 1.3, 0, 1.4) : toy.hop(t * 0.35, 0, 0.7);
        toy.peg(c, m.x, m.y, { color: T.coral, k: 1.7, lift });
        if (!m.bye) for (const i of [0, 1, 2]) { c.save(); c.translate(m.x, m.y - 12.5 - lift); c.rotate((i - 1) * 0.28); toy.card(c, -2.4, -7, 4.8, 6.6, { r: 0.9, lipH: 0.5 }); c.restore(); }
        if (!m.path.length && !sent) { sent = true; done && done(); }
        if (!m.path.length && m.bye) main.extra = null;
      } };
      if (st.reduced) { [m.x, m.y] = m.path.pop(); m.path = []; }
    },
    dismiss() { if (main.extra && main.extra.leave) main.extra.leave(); },
    screen(x, y) { return [st.at.x + x * st.at.k, st.at.y + y * st.at.k]; },
  };
}

/** A small picture on a card, one per ladder: what the card touches. */
export function art(canvas, id) {
  const T = toy.tokens(), c = canvas.getContext('2d'), d = min(3, devicePixelRatio || 1) * 1.5; canvas.width = 160 * d; canvas.height = 84 * d;
  c.setTransform(d * 1.6, 0, 0, d * 1.6, 0, 0);                            // 100 x 52
  c.fillStyle = T.seaTop; c.fillRect(0, 0, 100, 53); toy.ellipse(c, 50, 58, 66, 26, T.grass2); toy.ellipse(c, 50, 60, 66, 26, T.grass);
  const peg = (x, y, o) => toy.peg(c, x, y, { k: 2.6, color: T.happy[3], ...o }), tree = (x, y, k = 2.2) => toy.tree(c, x, y, k, 0);
  const D = {
    land() { toy.field(c, 62, 42, { k: 0.95, grow: 1, ripe: 0.8 }); toy.ellipse(c, 20, 45, 3, 1.6, T.trunk); toy.ellipse(c, 32, 48, 3, 1.6, T.trunk); tree(11, 40); },
    wood() { for (const [x, y, k] of [[14, 40, 2.6], [30, 45, 3], [48, 41, 2.6], [64, 46, 3], [82, 42, 2.7]]) tree(x, y, k); },
    wages() { toy.pier(c, 34, 30, { t: 0 }); for (const [x, y] of [[74, 44], [80, 47], [77, 40]]) toy.icon(c, 'coin', x, y, 0.55); },
    slump() { toy.pier(c, 34, 30, { t: 2 }); toy.icon(c, 'coin', 78, 44, 0.4); },
    soup() { peg(34, 46, { old: true }); peg(66, 46, { old: true, sex: 1 }); toy.icon(c, 'loaf', 50, 40, 1.15); },
    thin() { peg(36, 46, { old: true, slump: 0.8, color: T.happy[0] }); toy.icon(c, 'loaf', 62, 44, 0.4); },
    nursery() { toy.place(c, 'nursery', 34, 46, T.love, 1.55); peg(64, 47, { child: true, color: T.fam[1] }); peg(76, 49, { child: true, color: T.fam[4], sex: 1 }); peg(87, 46, { child: true, color: T.fam[6] }); },
    healer() { for (let i = 0; i < 5; i++) peg(18 + i * 16, 46 + (i % 2) * 2, { old: true, sex: i % 2 }); },
    rest() { tree(66, 44, 4); peg(48, 47, { old: true, color: T.happy[4] }); toy.ellipse(c, 24, 20, 7, 7, T.sun); },
    toil() { toy.field(c, 66, 42, { k: 0.85, grow: 1, ripe: 1 }); peg(30, 47, { old: true }); peg(42, 49, { old: true, sex: 1 }); },
    craft() { peg(30, 47, { k: 3 }); for (let i = 0; i < 4; i++) toy.icon(c, 'coin', 60, 45 - i * 4.4, 0.62); toy.icon(c, 'coin', 78, 45, 0.62); },
    same() { for (let i = 0; i < 4; i++) { peg(17 + i * 21, 38, { sex: i % 2 }); toy.icon(c, 'coin', 17 + i * 21, 46, 0.42); } },
    tools() { peg(38, 47, { k: 3, color: T.happy[4] }); c.save(); c.translate(56, 46); c.rotate(0.35); c.fillStyle = T.trunk; c.fillRect(-1, -26, 2.2, 27); c.fillStyle = T.stoneShade; c.fillRect(-7, -28, 14, 4); c.restore(); toy.field(c, 84, 44, { k: 0.5 }); },
    songs() { for (let i = 0; i < 3; i++) peg(26 + i * 20, 47 - (i % 2) * 4, { k: 2.9, color: T.happy[4], sex: i % 2, lift: (i % 2) * 2 }); c.strokeStyle = c.fillStyle = T.coral; c.lineWidth = 1; for (const [x, y] of [[36, 16], [58, 12], [80, 19]]) { toy.ellipse(c, x, y, 2, 1.5, T.coral); c.beginPath(); c.moveTo(x + 1.8, y); c.lineTo(x + 1.8, y - 8); c.lineTo(x + 5, y - 6.4); c.stroke(); } },
    letters() { toy.icon(c, 'book', 36, 36, 1.3); toy.icon(c, 'coin', 64, 38, 0.8); toy.icon(c, 'coin', 74, 42, 0.8); toy.icon(c, 'coin', 70, 34, 0.8); },
    storks() { peg(26, 47, {}); peg(36, 47, { sex: 1 }); c.save(); c.translate(66, 44); c.scale(3.4, 3.4); toy.home(c, 0, 0, 2); c.restore(); for (const [x, y] of [[30, 16], [48, 20], [40, 9]]) bird(x, y); },
    wait() { bird(72, 12); c.save(); c.translate(40, 45); c.scale(3.4, 3.4); toy.home(c, 0, 0, 2); c.restore(); },
  };
  const bird = (x, y) => { c.strokeStyle = T.card; c.lineWidth = 2.2; c.lineCap = 'round'; c.beginPath(); c.moveTo(x - 7, y - 3); c.quadraticCurveTo(x - 2, y - 5, x, y); c.quadraticCurveTo(x + 2, y - 5, x + 7, y - 3); c.stroke(); toy.ellipse(c, x, y + 0.6, 2.2, 1.2, T.card); toy.ellipse(c, x + 1.2, y + 4.2, 1.8, 1.8, T.love); };
  (D[id] || (() => { peg(40, 47); peg(56, 47, { sex: 1 }); }))();
}
