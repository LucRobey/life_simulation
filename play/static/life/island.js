// The island of One life: homes and people of the run, drawn with the app's kit. The walks, the seasons and
// the places are decoration; who lives where, moods, births, deaths and homes' conditions come from the engine.
import * as toy from '../kit/lib/toy.js';
import { village, route, ISLAND } from '../kit/lib/streets.js';

const { sin, cos, min, max, hypot, PI } = Math;
const clamp = (v, a = 0, b = 1) => max(a, min(b, v)), lerp = toy.lerp;
const rnd = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; };
const back = f => { f = clamp(f); return 1 + 2.5 * (f - 1) ** 3 + 1.5 * (f - 1) ** 2; };
const K = 1.45;                                   // homes and people are a little bigger than in the app: there are few of them

export function createIsland(canvas, o = {}) {
  const V = village(38), T = toy.tokens(), kin = new Set(['wife', 'husband', 'son', 'daughter']);
  const homes = new Map(), folk = new Map(), tags = [], graves = [];
  let me = null, day = 0, dayGoal = 0, dayRate = 0, mode = 'cover', dance = null, hot = null, myGrave = null, bloom = 0, dusk = 0, fair = [];
  let view = { side: 0, top: 0, bottom: 0 };
  const cam = { x: ISLAND.x, y: ISLAND.y, z: 0 };

  const door = (h, k) => [h.x + (-4.6 + k * 3.6) * K * 0.8, h.y + (3.2 + (k % 2) * 1.6) * K * 0.8];
  const freeSlot = () => { const used = new Set([...homes.values()].map(h => h.slot)); let i = 0; while (used.has(i)) i++; return i % V.spots.length; };
  const tag = (x, y, text, kind) => tags.push({ x, y, text, kind, t: 0 });

  /** The island as it is now. late = {person id: ms} : when what happens to them shows. */
  function set(scene, late = {}, live = true) {
    const here = new Set(scene.homes.map(h => h[0])), seen = new Set();
    /* a home whose people moved away goes; new homes find a free place */
    for (const h of homes.values()) if (!here.has(h.id)) live ? h.gone = true : homes.delete(h.id);
    for (const [id, cond, ate] of scene.homes) {
      let h = homes.get(id);
      if (!h) { const slot = freeSlot(), s = V.spots[slot]; h = { id, slot, x: s.x, y: s.y, g: live ? 0 : 1, sq: 0, cond, n: 0 }; homes.set(id, h); }
      if (live && h.cond !== cond) { h.sq = 1; if (h.mine) tag(h.x, h.y - 13, cond > h.cond ? 'a better home' : 'a poorer home', cond > h.cond ? 'coin' : ''); }
      Object.assign(h, { cond, ate, gone: false, n: 0, mine: false });
    }
    for (const [id, hid, sex, age, H, need, rel] of scene.folk) {
      seen.add(id);
      const h = homes.get(hid), k = h.n++, wait = (late[id] || 0) / 1000; let p = folk.get(id);
      const [dx, dy] = door(h, k);
      if (rel === 'you') { me = id; h.mine = true; }
      if (!p) { p = { id, x: dx, y: dy, g: live ? 0 : 1, grow: wait, path: [], ph: rnd('p' + id) * 7, wait: 2 + rnd(id) * 14, hop: 0, out: false }; folk.set(id, p); }
      else if (p.hh !== hid && live) p.move = { t: wait, to: [dx, dy] };
      if (!live && !p.path.length) { p.x = dx; p.y = dy; }
      Object.assign(p, { hh: hid, k, sex, age, H, need, rel, leaving: null });
    }
    for (const [id, p] of folk) if (!seen.has(id) && !p.leaving) { if (live) p.leaving = { wait: (late[id] || 0) / 1000, t: 0 }; else folk.delete(id); }
    while (graves.length < scene.dead) { const i = graves.length, r = i % 40; graves.push({ x: V.places.graveyard.x - 14 + (r % 7) * 4.6 + (Math.floor(r / 7) % 2) * 2, y: V.places.graveyard.y - 7 + Math.floor(r / 7) * 3.7, g: live ? 0 : 1 }); }
    if (!live) { day = dayGoal = scene.day; }
  }

  /* the camera keeps the island (or what matters now) in the part of the screen left free */
  function frame(s, dt) {
    const W = canvas.clientWidth, H = canvas.clientHeight, l = 0, r = W - view.side, t = view.top, b = H - view.bottom;
    const fit = max(min((r - l) / 318, (b - t) / 186), 1.02);
    let z = fit, x = ISLAND.x, y = ISLAND.y + 3;
    const p = me != null && folk.get(me), h = p && homes.get(p.hh);
    if (mode === 'life' && h) { z = max(fit * 1.75, W < 760 ? 3.3 : 2.7); x = lerp(h.x, ISLAND.x, 0.2); y = lerp(h.y - 3, ISLAND.y, 0.2); }
    if (mode === 'dance') { z = max(fit * 2.1, min(4, (r - l) / 96)); x = V.places.square.x; y = V.places.square.y + 7; }
    if (mode === 'grave' && myGrave) { z = max(fit * 4.6, 7); x = myGrave.x; y = myGrave.y - 6; }
    if (mode === 'cover') { z = max(fit * 1.12, (W / H < 1 ? 2.6 : 0)); }
    const e = s.reduced || !cam.z ? 1 : 1 - Math.exp(-dt * 2.6);
    cam.x = lerp(cam.x, x, e); cam.y = lerp(cam.y, y, e); cam.z = lerp(cam.z || z, z, e);
    const mx = (l + r) / 2, my = (t + b) / 2;
    cam.ox = lerp(cam.ox ?? mx, mx, e); cam.oy = lerp(cam.oy ?? my, my, e);
    return { x: cam.ox - cam.x * cam.z, y: cam.oy - cam.y * cam.z, k: cam.z };
  }

  function walkTo(p, x, y) { p.path = route(V, p.x, p.y, x, y); }
  function move(p, dt, reduced) {
    const h = homes.get(p.hh);
    if (p.leaving) { if (p.leaving.wait > 0) p.leaving.wait -= dt; else p.leaving.t += dt; if (p.leaving.t > 2.6) folk.delete(p.id); return false; }
    if (p.grow > 0) { p.grow -= dt; return false; }
    if (p.g < 1) { if (p.g === 0 && p.age < 2) { p.hop = 2; } p.g = min(1, p.g + dt * 1.8); }
    if (p.move) { p.move.t -= dt; if (p.move.t <= 0) { walkTo(p, ...p.move.to); p.move = null; p.out = false; } }
    const guest = dance && dance.at.get(p.id);
    if (guest && !guest.sent) { guest.sent = true; walkTo(p, guest.x, guest.y); let d = 0, [a, b] = [p.x, p.y]; for (const [c, e] of p.path) { d += hypot(c - a, e - b); a = c; b = e; } p.fast = max(40, d / 1.3); }
    if (!h) return false;
    if (reduced) { [p.x, p.y] = guest ? [guest.x, guest.y] : door(h, p.k); p.path = []; return false; }
    if (!p.path.length && !guest && !p.move) {
      p.wait -= dt;
      if (p.wait < 0) {
        const [dx, dy] = door(h, p.k), P = V.places;
        if (p.out) { walkTo(p, dx, dy); p.out = false; p.wait = 5 + rnd(p.id + day) * 16; }
        else {
          const to = p.age < 6 ? null : p.age < 16 ? P.school : p.age > 62 ? P.square : [V.field, P.market, P.bakery, V.field][Math.floor(rnd(p.id + 'd' + Math.floor(day)) * 4)];
          if (to) { walkTo(p, to.x + (rnd(p.id) - 0.5) * 20, to.y + 7 + rnd(p.id + 'y') * 4); p.out = true; p.wait = 2 + rnd(p.id + 'w') * 4; } else p.wait = 8;
        }
      } else if (!p.out) { p.x += (dx0(h, p) - p.x) * min(1, dt * 5); p.y += (dy0(h, p) - p.y) * min(1, dt * 5); }
    }
    let go = dt * (p.fast ? p.fast : dayRate ? 26 : 13), walking = false;
    while (p.path.length && go > 0) { const [tx, ty] = p.path[0], d = hypot(tx - p.x, ty - p.y); walking = true; if (d <= go) { [p.x, p.y] = p.path.shift(); go -= d; } else { p.x += (tx - p.x) / d * go; p.y += (ty - p.y) / d * go; go = 0; } }
    if (!p.path.length) p.fast = false;
    return walking;
  }
  const dx0 = (h, p) => door(h, p.k)[0], dy0 = (h, p) => door(h, p.k)[1];

  const stand = (c, x, y, g, sq, k, fn) => { if (g < 0.02) return; const q = sin(sq * PI * 3) * 0.16 * sq; c.save(); c.translate(x, y); c.scale(k * (1 + q) * (0.6 + 0.4 * g), k * (1 - q) * g); fn(); c.restore(); };

  function draw(s, dt) {
    const c = s.ctx, t = s.t, still = s.reduced;
    if (dayRate) { day = min(dayGoal, day + dayRate * dt); if (day >= dayGoal) dayRate = 0; }
    const y = (day / 365) % 1, fall = clamp(1 - Math.abs(y - 0.68) / 0.16), snow = clamp(max(1 - Math.abs(y - 0.95) / 0.13, y < 0.08 ? 1 - y / 0.08 : 0)), spring = clamp(1 - Math.abs(y - 0.24) / 0.15);
    toy.sea(c, 320, 200, t, s.view);
    const g = toy.land(c, ISLAND.x, ISLAND.y, ISLAND.rx, ISLAND.ry, { t, fall, snow });
    toy.streets(c, ISLAND.x, ISLAND.y, V.streets, V.radials, { k: V.k, to: [V.pier.x, V.pier.y] });
    toy.pier(c, V.pier.x, V.pier.y - 2, { t });
    toy.field(c, V.field.x, V.field.y, { t, k: V.k, grow: y > 0.72 ? 0.15 : clamp(0.15 + y / 0.6), ripe: clamp((y - 0.3) / 0.3) });
    const G = V.places.graveyard; toy.ellipse(c, G.x, G.y, 20 * V.k, 12.5 * V.k, toy.mix(T.grass3, T.sand, 0.35));
    const items = [], put = (yy, d) => items.push({ y: yy, d });
    put(V.places.square.y, () => toy.well(c, V.places.square.x, V.places.square.y, 1.05));
    for (const id of ['bakery', 'school', 'market']) put(V.places[id].y, () => toy.place(c, id, V.places[id].x, V.places[id].y, toy.topicColor({ bakery: 'body', school: 'learning', market: 'money' }[id]), 1.1));
    for (const q of V.trees) { const near = s.mouse && hypot(s.mouse.x - q.x, s.mouse.y - q.y + 6) < 7; q.shake = lerp(q.shake || 0, near ? 1 : 0, 0.1); put(q.y, () => toy.tree(c, q.x, q.y, q.k, toy.bob(t, q.ph, 0.35, 5) + q.shake * sin(t * 22) * 0.6, { fall, bloom: spring })); }
    for (const q of graves) { q.g = min(1, q.g + dt * 0.7); const mine = q === myGrave; put(q.y, () => { if (mine) toy.ring(c, q.x, q.y + 0.4, 5, { selected: true }); stand(c, q.x, q.y, back(q.g), 0, 1, () => toy.grave(c, 0, 0, mine ? 1.35 : 0.8, { bloom: mine ? bloom : 0 })); }); }
    for (const h of homes.values()) {
      h.g = clamp(h.g + dt * (h.gone ? -1.2 : 1.5)); h.sq = max(0, h.sq - dt * 1.2); if (h.gone && h.g <= 0) { homes.delete(h.id); continue; }
      put(h.y, () => { if (h.mine) toy.ellipse(c, h.x, h.y - 1.5, 10.5, 5.4, toy.alpha(T.highlightRgb, 0.5)); stand(c, h.x, h.y, back(h.g), h.sq, K, () => toy.home(c, 0, 0, h.cond, { smoke: h.ate, t: t + h.id })); });
    }
    let over = null; const names = [];
    for (const p of folk.values()) {
      const walking = move(p, dt, still); if (p.grow > 0) continue;
      const mine = p.id === me, guest = dance && dance.at.get(p.id), close = s.mouse && hypot(s.mouse.x - p.x, s.mouse.y - p.y + 4) < 5;
      if (close && (!over || p.id === me)) over = p;
      const soul = p.leaving ? clamp(p.leaving.t / 2.6) : 0; p.hop = max(0, p.hop - dt);
      const lift = still ? 0 : soul * 30 + (walking ? toy.hop(t, p.ph, 0.9) : p.hop || (guest && !p.path.length) || (hot === p.id) ? toy.hop(t * 0.7, p.ph, 1.7) : close ? 1.3 : 0);
      const k = (mine ? 1.95 : guest ? 1.7 : 1.15) * back(p.g);
      put(p.y + (mine ? 0.1 : 0), () => {
        c.save(); if (soul) c.globalAlpha *= 1 - soul;
        if (mine && !soul) { toy.ring(c, p.x, p.y + 0.5, 5.4, { ry: 2.5, selected: true, width: 1 }); toy.flag(c, p.x + 3.1, p.y - 1.5 - lift, T.coral, { k: 1.2, t }); }
        toy.peg(c, p.x + soul * sin(soul * 9) * 1.5, p.y, { color: soul ? T.card : toy.happyColor(p.H), sex: p.sex === 0 ? 1 : 0, child: p.age < 16, old: p.age >= 60, k, slump: clamp((0.55 - p.H) / 0.3), need: p.need, t: t + p.ph, lift });
        c.restore();
      });
      if (guest && !p.path.length) names.push([o.nameOf(p.id), p.x, p.y + 6.2]);
      else if (mode === 'life' && kin.has(p.rel) && !soul && cam.z > 2) names.push([o.nameOf(p.id), p.x, p.y + 4.6, 2.7]);
    }
    items.sort((a, b) => a.y - b.y); for (const it of items) it.d();
    toy.snow(c, g, snow, t);
    dusk = lerp(dusk, mode === 'dance' ? 0.45 : 0, 1 - Math.exp(-dt * 2.2));
    if (dusk > 0.02) toy.night(c, s.view, dusk, { windows: [...homes.values()].filter(h => h.ate).map(h => ({ x: h.x, y: h.y, k: K })), lamps: [-19, -9, 9, 19].map(q => ({ x: V.places.square.x + q, y: V.places.square.y + (Math.abs(q) > 12 ? 1 : -7) })) }, t);
    for (const [n, x, yy, size] of names) if (n) toy.nameTag(c, n, x, yy, size || 3.2);
    for (let i = tags.length; i--;) { const q = tags[i]; q.t += dt; if (q.t > 2.6) { tags.splice(i, 1); continue; } c.save(); c.translate(q.x, q.y); const f = 2.7 / max(1, cam.z); c.scale(f, f); toy.wordTag(c, 0, 0, q.text, q.t / 2.6, q.kind); c.restore(); }
    canvas.style.cursor = over && dance && dance.at.has(over.id) ? 'pointer' : 'default';
    over_ = over;
    if (o.onHover) o.onHover(over && !over.leaving ? over : null, s.mouse);
  }
  let over_ = null;
  const st = toy.stage(canvas, { w: 320, h: 200, frame, onFrame: draw });
  canvas.addEventListener('pointerdown', e => { const r = canvas.getBoundingClientRect(), x = (e.clientX - r.left - st.at.x) / st.at.k, y = (e.clientY - r.top - st.at.y) / st.at.k;
    if (!dance) return; for (const id of dance.at.keys()) { const p = folk.get(id); if (p && hypot(p.x - x, p.y - y + 3) < 6.5) { dance.pick(id); return; } } });

  return {
    set, folk, reduced: st.reduced,
    setView(v) { Object.assign(view, v); },
    mode(m) { mode = m; if (m !== 'dance') dance = null; },
    /** Days pass on the island: from here to `to` in ms. */
    pass(to, ms) { dayGoal = to; dayRate = max(1, (to - day)) / (ms / 1000); },
    hold() { dayRate = 0; },
    resume(ms) { if (day < dayGoal) dayRate = (dayGoal - day) / (ms / 1000); },
    /** The dance: these people come to the square, in front of you. */
    dance(ids, pick) {
      const at = new Map(), S = V.places.square, n = ids.length;
      ids.forEach((id, i) => at.set(id, n === 1 ? { x: S.x - 9, y: S.y + 19 } : { x: S.x + (i - (n - 1) / 2) * min(17, 62 / n), y: S.y + 11 + (i % 2) * 6 }));
      if (me != null) at.set(me, n === 1 ? { x: S.x + 9, y: S.y + 19 } : { x: S.x, y: S.y + 33 });
      dance = { at, pick }; mode = 'dance';
    },
    heart(id) { const p = folk.get(id); if (p) { tag(p.x, p.y - 12, 'Yes!', 'heart'); p.hop = 2; } },
    no(id) { const p = folk.get(id); if (p) { tag(p.x, p.y - 12, 'No, thank you'); if (dance) dance.at.delete(id); const h = homes.get(p.hh); if (h && !st.reduced) walkTo(p, ...door(h, p.k)); } },
    hot(id) { hot = id; },
    say(id, text, kind) { const p = folk.get(id); if (p) tag(p.x, p.y - 11, text, kind); },
    joy(id) { const p = folk.get(id); if (p) p.hop = 2; },
    bury() { myGrave = graves[graves.length - 1] || null; mode = 'grave'; },
    bloom(v) { bloom = v; },
    clear() { homes.clear(); folk.clear(); graves.length = 0; tags.length = 0; me = null; myGrave = null; bloom = 0; dance = null; },
    screen(id) { const p = folk.get(id); return p ? [st.at.x + p.x * st.at.k, st.at.y + p.y * st.at.k] : null; },
  };
}
