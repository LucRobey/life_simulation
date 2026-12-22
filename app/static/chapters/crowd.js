/* The people of the followed homes, alive on the island (LIVING_ISLAND.md §2-3), shared by The years and The people.
 * Homes keep one spot for life; people stand in front of their door. The events of a lived year are played (births, deaths,
 * moves by the streets, arrivals and departures by the pier, homes that open, close or change); between them people walk to
 * the school, the field and the square, which is decoration. A lens may pull the island into three islets (The years).
 * The server gives who lives where, the events and the classes: this module only moves and draws them. */
import * as toy from '../lib/toy.js';
import { hash } from './cover.js';
import * as village from './village.js';
import { ISLAND, route, long } from '../lib/streets.js';

const CX = ISLAND.x;
export const LCY = 106;                                  // the middle of the islets
const SLOW = 48, LENS_S = 1, WORD_S = 2.4, FADE_S = 2.4;            // seconds: a lens pulls the island apart; a word floats; a soul rises
const WOMAN = 0;                                         // sex 0 = woman (src/lifesim/state.py); toy.peg wants 1 for a woman
export const pegSex = sex => (sex === WOMAN ? 1 : 0);
const DIM = 0.4;                                          // how much of a home or a person is left when the others are the ones you asked for
const clamp = v => Math.max(0, Math.min(1, v));
export const smooth = f => { f = clamp(f); return f * f * (3 - 2 * f); };
const back = f => { f = clamp(f); return 1 + 2.5 * (f - 1) ** 3 + 1.5 * (f - 1) ** 2; };      // grows a little too far, then settles, like wood
const sun = (i, N) => { const a = i * 2.39996, d = Math.sqrt((i + 0.5) / N); return [d * Math.cos(a), d * Math.sin(a)]; };

/**
 * scene = {homes, events}, land = village.make(...), lens = the first lens block ({id, at, used, person, years}),
 * people = {id: [sex, birth year, last year alive or -1]}, name = id -> first name.
 * Returns C: C.show(lens, yi, row, how) says what to show, C.tick then C.step move it, C.draw draws it.
 * C.keep = the person who must stay at their door (the one you hold).
 */
export function make({ scene, shell = {}, land, lens, people, name }) {
  const look = shell.look || { words_max: 14, live_seconds: 4 }, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const PLACES = land.places, HOME = village.HOME_K * land.k, LIVE = scene.events || scene.homes.map(() => ({}));
  const isl = [0, 1, 2].map(() => ({ cx: CX, r: 30, tcx: CX, tr: 30 }));
  const homes = new Map(), folk = new Map(), words = [];   // the homes (household id) and the people (person id) on the island
  let beat = 1 / 60;
  const C = { isl, homes, folk, words, lens, yi: 0, row: null, keep: null,
    split: lens.id === 'village' ? 0 : 1, move: 1,         // 0 = one island, 1 = three islets; move = 0..1 through a change of lens
    S: village.season(null), light: false };               // light: under SLOW frames a second, smoke stands still, foam and walks stop (LIVING_ISLAND.md §3.8)
  const isPerson = () => C.lens.person, inVillage = () => C.lens.id === 'village';
  const paceNow = () => (shell.playing && shell.playing()) || false;               // false, 'live' or 'fast'

  /* ---------------- who is where this year ---------------- */
  function layoutIslets() {
    if (inVillage()) return;
    const Y = C.lens.years[C.yi], tot = Y.n.reduce((a, b) => a + b, 0) || 1;
    const r = Y.n.map(v => 16 + 44 * Math.sqrt(v / tot)), gap = 15, w = 2 * (r[0] + r[1] + r[2]) + 2 * gap;
    let x = 164 - w / 2;
    r.forEach((ri, c) => { isl[c].tr = ri; isl[c].tcx = x + ri; x += 2 * ri + gap; });
    if (!isl.drawn) for (const I of isl) { I.cx = I.tcx; I.r = I.tr; }   // first time: no slide in from nowhere
    isl.drawn = true;
  }
  /* the way over the bridges from one class to another */
  function crossing(from, to) {
    const up = to > from, path = [];
    for (let j = up ? from : from - 1; up ? j < to : j >= to; j += up ? 1 : -1) path.push({ j, up }, { j, up, end: true });
    return path;
  }
  /* the year or the lens changed. how = 'live' (the next year of "Live it": its events are played), 'jump' (any other
     year: everyone is simply where they belong; in a lens they still walk the bridges) or 'lens' (everyone travels) */
  function onYear(how) {
    const live = how === 'live' && !still, E = LIVE[C.yi], did = Object.fromEntries(Object.entries(E).map(([k, v]) => [k, new Set(v)]));
    layoutIslets();
    if (how === 'lens') { C.move = still ? 1 : 0; words.length = 0; }
    if (how !== 'live') for (const e of [...homes.values(), ...folk.values()]) { e.hold = 0; e.then = null; e.was = null; if (how === 'jump') { e.from = null; e.sq = 0; } }
    if (how === 'jump') words.length = 0;
    const at = new Map(C.lens.at[C.yi].map(([key, c, slot]) => [key, [c, slot]])), seenH = new Set(), seenP = new Set();
    const wait = id => live ? hash(id + ':' + C.row.year) * look.live_seconds * 0.4 : 0;            // events come one after the other, not all at once
    for (const h of scene.homes[C.yi]) {
      const id = h[0], [c, slot] = (!isPerson() && at.get(id)) || [0, 0]; seenH.add(id);
      let e = homes.get(id);
      if (!e) { e = { id, x: null, g: how === 'jump' ? 1 : 0, sq: 0, lift: 0, path: [], c }; homes.set(id, e); if (live && inVillage()) { e.hold = wait(id); e.then = () => say(e.x, e.y - 10, 'a new home'); } }
      else {
        if (!inVillage() && !isPerson() && how !== 'lens' && e.c !== c) e.path = crossing(e.c, c);
        if (live && did.richer.has(id) || live && did.poorer.has(id)) { const up = did.richer.has(id); e.hold = wait(id); e.was = e.h[1]; e.then = () => { e.was = null; e.sq = 1; if (up && inVillage()) say(e.x, e.y - 10, '', 'coin'); }; }
        else { e.was = null; }
      }
      Object.assign(e, { h, c, slot, gone: false });
      const n = h[3].length;
      h[3].forEach((m, j) => {
        const pid = m[0], [pc, pslot] = (isPerson() && at.get(pid)) || [null, 0]; seenP.add(pid);
        let p = folk.get(pid);
        if (!p) {
          p = { id: pid, x: null, g: how === 'jump' ? 1 : 0, path: [], lift: 0, joy: 0, rest: 2 + hash('r' + pid) * 16, c: pc }; folk.set(pid, p);
          if (live && inVillage()) {
            p.hold = wait(pid);
            if (did.born.has(pid)) p.then = () => { p.joy = 2.2; say(p.x, p.y - 8, `${name(pid)} is born`, 'heart'); };
            else { p.g = 1; p.x = land.pier.x; p.y = land.pier.y + 4; p.go = true; }
          }
        } else {
          if (live && inVillage() && p.hh !== id) { p.hold = wait(pid); p.go = true; p.then = () => say(p.x, p.y - 8, `${name(pid)} moves house`); }
          else if (isPerson() && how !== 'lens' && pc != null && p.c != null && p.c !== pc) p.path = crossing(p.c, pc);
          else if (how === 'jump' && !isPerson()) { p.x = null; p.path = []; p.out = false; }
        }
        Object.assign(p, { m, hh: id, j, n, c: pc, slot: pslot, leaving: null });
      });
    }
    for (const [id, e] of homes) if (!seenH.has(id)) { if (how === 'jump') homes.delete(id); else e.gone = true; }
    for (const [id, p] of folk) if (!seenP.has(id) && !p.leaving) {
      if (how === 'jump') { folk.delete(id); continue; }
      const dead = people[id][2] >= 0 && people[id][2] < C.row.year;
      p.leaving = live && dead ? 'soul' : live && inVillage() ? 'walk' : 'fade'; p.t = 0; p.path = []; p.hold = live ? wait(id) : 0;
      if (p.leaving === 'soul') p.then = () => { if (inVillage()) say(p.x, p.y - 8, `${name(id)} dies at ${people[id][2] - people[id][1]}`); };
      if (p.leaving === 'walk') p.go = true;
    }
    if (how === 'lens') for (const e of [...homes.values(), ...folk.values()]) { e.from = e.x == null ? null : [e.x, e.y]; e.path = []; e.out = false; e.hold = 0; e.go = false; e.was = null; }
  }
  const say = (x, y, text, kind) => { if (words.length < look.words_max && x != null) words.push({ x, y, text, kind, t: 0 }); };

  const bridgeEnds = j => [isl[j].cx + isl[j].r * 0.9, isl[j + 1].cx - isl[j + 1].r * 0.9];

  /* ---------------- moving ---------------- */
  const spotOf = e => { const p = land.spots[e.slot] || ISLAND; return [p.x, p.y]; };
  const onIslet = (c, slot) => {                         // a place on the islet of a class, spread like sunflower seeds; [x, y, scale]
    const I = isl[c], g = { cx: C.move < 1 ? I.tcx : I.cx, rx: (C.move < 1 ? I.tr : I.r) * 0.86, ry: (C.move < 1 ? I.tr : I.r) * 0.462 };
    const [u, v] = sun(slot, C.lens.used[C.yi][c]), room = Math.sqrt(Math.PI * g.rx * g.ry / Math.max(1, isl.counts[c]));
    return [g.cx + u * g.rx * 0.9, LCY + (v * 0.72 + 0.2) * g.ry, Math.max(0.7, Math.min(1.5, room / 10))];
  };
  const door = (p, e) => {                               // in front of the home: a row of four at most, then a second one
    const back = p.j > 3, n = back ? p.n - 4 : Math.min(4, p.n), k = e.k;
    return [e.x + ((back ? p.j - 4 : p.j) - (n - 1) / 2) * 2.35 * k + 0.4 * k, e.y + (2.5 + (back ? 2.2 : 0)) * k];
  };
  /* one step along a path: bridges ({j, up, end}) or points ([x, y]); true while walking */
  function walk(e, dt, speed) {
    if (!e.path.length) return false;
    let left = speed * dt;
    while (e.path.length && left > 0) {
      const g = e.path[0], [x0, x1] = g.up == null ? [] : bridgeEnds(g.j);
      const [tx, ty] = g.up == null ? g : [g.end ? (g.up ? x1 : x0) : (g.up ? x0 : x1), LCY - 1];
      const d = Math.hypot(tx - e.x, ty - e.y);
      if (d <= left) { e.x = tx; e.y = ty; e.path.shift(); left -= d; } else { e.x += (tx - e.x) / d * left; e.y += (ty - e.y) / d * left; left = 0; }
    }
    return true;
  }
  function toward(e, tx, ty, dt, s) {                    // to its place: at once the first time, through the change of lens, or walking
    if (e.x == null || s.reduced) { e.x = tx; e.y = ty; e.path = []; return; }
    if (C.move < 1 && e.from) { const f = smooth(C.move); e.x = toy.lerp(e.from[0], tx, f); e.y = toy.lerp(e.from[1], ty, f) - Math.sin(f * Math.PI) * 12; return; }
    if (walk(e, dt, 60)) return;
    const d = Math.hypot(tx - e.x, ty - e.y), st = Math.min(d, Math.max(50, d * 6) * dt);
    if (d > 0.01) { e.x += (tx - e.x) / d * st; e.y += (ty - e.y) / d * st; }
  }
  const held = (e, dt) => { if (!(e.hold > 0)) { if (e.then) { const f = e.then; e.then = null; f(); } return false; } e.hold -= dt; return true; };
  function step(s, dt) {
    const w = inVillage(), pace = paceNow();
    for (const e of homes.values()) {
      const wait = held(e, dt), hide = isPerson() || (e.gone && !wait);
      e.g = s.reduced ? +!hide : clamp(e.g + (hide ? -1.6 : wait ? 0 : 1.6) * dt); e.sq = Math.max(0, e.sq - dt * 1.3);
      if (e.gone && e.g <= 0) { homes.delete(e.id); continue; }
      const [tx, ty, k] = w ? [...spotOf(e), HOME] : isPerson() || e.gone ? [e.x ?? CX, e.y ?? LCY, e.k || 1] : onIslet(e.c, e.slot);
      e.k = e.k == null || s.reduced ? k : toy.lerp(e.k, k, Math.min(1, dt * 6));
      if (e.x == null || !w || C.move < 1) toward(e, tx, ty, dt, s); else { e.x = tx; e.y = ty; }
    }
    for (const p of folk.values()) {
      const e = homes.get(p.hh), hid = isPerson() && p.c == null, wait = held(p, dt);
      p.joy = Math.max(0, p.joy - dt); p.walking = false;
      const goal = p.leaving === 'fade' || hid ? 0 : 1;
      p.g = s.reduced ? goal : wait && !p.go && p.g < 1 && !p.leaving ? p.g : clamp(p.g + (goal ? 2.2 : -2.2) * dt);
      if (p.leaving) {
        if (!wait) p.t += dt;
        if (p.go && !wait) { p.go = false; if (p.x != null) { p.path = route(land, p.x, p.y, land.pier.x, land.pier.y + 12); p.v = pace_(p); } }
        if (p.leaving === 'walk') p.walking = !wait && walk(p, dt, p.v || 40);
        if (p.leaving === 'soul' ? p.t > FADE_S : p.leaving === 'walk' ? !wait && !p.path.length : p.g <= 0) { folk.delete(p.id); continue; }
        if (!w && p.leaving === 'walk') p.leaving = 'fade';
        continue;
      }
      if (isPerson()) {
        if (hid) { if (e && p.x == null) [p.x, p.y] = [CX, LCY]; continue; }
        const [tx, ty, k] = onIslet(p.c, p.slot); p.k = p.k == null || s.reduced ? Math.min(k, 1.1) : toy.lerp(p.k, Math.min(k, 1.1), Math.min(1, dt * 6));
        toward(p, tx, ty, dt, s); continue;
      }
      if (!e || e.x == null) continue;
      const [dx, dy] = door(p, e); p.k = e.k * village.PEG_K;
      if (p.x == null || s.reduced || C.move < 1 || !w) { p.x = dx; p.y = dy; p.path = []; p.out = false; p.go = false; continue; }     // in a lens they travel with their home
      if (p.go && !wait) { p.go = false; p.out = false; p.path = route(land, p.x, p.y, dx, dy); p.v = pace_(p); }
      if (p.go) continue;
      p.walking = walk(p, dt, p.v || 13);
      if (p.walking || p.out && (p.rest -= dt) > 0) continue;
      if (p.out) { p.out = false; p.v = 13; p.path = route(land, p.x, p.y, dx, dy); p.rest = 8 + hash(p.id + ':' + Math.floor(s.t)) * 26; continue; }
      if (Math.hypot(dx - p.x, dy - p.y) > 0.1) { const f = Math.min(1, dt * 7); p.x += (dx - p.x) * f; p.y += (dy - p.y) * f; }
      stroll(p, s, dt, pace);
    }
    for (let i = words.length; i--;) { words[i].t += dt; if (words[i].t > WORD_S) words.splice(i, 1); }
  }
  const pace_ = p => Math.max(22, long(p.x, p.y, p.path) / (look.live_seconds * 0.55));          // fast enough to arrive within the year
  /* decoration: a walk to the school, the field, the market, the bakery or the square, and back */
  function stroll(p, s, dt, pace) {
    if (C.light || pace === 'fast' || C.keep === p.id || (p.rest -= dt) > 0) return;
    const age = C.row.year - people[p.id][1], to = age < 6 ? null : age < 16 ? PLACES.school : age >= 60 ? PLACES.square
      : [land.field, PLACES.market, PLACES.bakery, land.field][Math.floor(hash(p.id + 'd' + Math.floor(s.t)) * 4)];
    p.rest = 3 + hash(p.id + 'w') * 5; if (!to) return;
    p.out = true; p.v = 13; p.path = route(land, p.x, p.y, to.x + (hash('x' + p.id) - 0.5) * 20 * land.k, to.y + (6 + hash('y' + p.id) * 4) * land.k);
  }

  C.show = (lens, yi, row, how) => { Object.assign(C, { lens, yi, row }); onYear(how); };
  C.step = step; C.bridgeEnds = bridgeEnds;
  /* the start of a frame: the speed of the machine, the change of lens, the season */
  C.tick = (s, dt) => {
    const goal = inVillage() ? 0 : 1;
    beat = toy.lerp(beat, dt, 0.02); C.light = C.light || beat > 1 / SLOW;
    C.move = s.reduced ? 1 : Math.min(1, C.move + dt / LENS_S);
    C.split = s.reduced ? goal : clamp(C.split + Math.sign(goal - C.split) * Math.min(Math.abs(goal - C.split), dt / LENS_S));
    const want = village.season(paceNow() === 'live' && !s.reduced ? shell.phase() : null);
    for (const k in C.S) C.S[k] = toy.lerp(C.S[k], want[k], s.reduced ? 1 : Math.min(1, dt * 5));
  };

  /* ---------------- drawing ---------------- */
  /** Push the homes and the people on `items`, back to front with the places. home(e) and person(p) say how one looks now:
   *  {ring: false | 'hover' | 'select', dim, up (how high it is lifted), hop, over(x, y) drawn above a person's head,
   *  hit: what the hand finds there, or null}. */
  C.draw = (c, s, items, hits, { home, person }) => {
    const rise = s.rise || (() => 1);
    const ring = (o, x, y, r) => { if (o.ring) toy.ring(c, x, y, r, { selected: o.ring === 'select' }); };
    for (const e of homes.values()) {
      if (e.x == null || e.g < 0.03) continue;
      const h = e.h, o = home(e); e.lift = toy.lerp(e.lift, s.reduced ? 0 : o.up || 0, 0.2);
      items.push({ y: e.y, d() {
        ring(o, e.x, e.y, 6 * e.k);
        c.save(); if (o.dim) c.globalAlpha = DIM;
        village.stand(c, e.x, e.y - e.lift, back(e.g) * rise(e.x, e.y), e.k, () => toy.home(c, 0, 0, e.was ?? h[1], { smoke: !!h[2] && !e.gone, t: s.t + h[0] * 0.37, light: C.light }), e.sq);
        c.restore();
      } });
      if (!e.gone && !isPerson() && o.hit) hits.push({ id: 'home:' + e.id, home: e.id, x: e.x, y: e.y - 3.5 * e.k, r: 5 * e.k, ...o.hit });
    }
    for (const p of folk.values()) {
      if (p.x == null || p.g < 0.03) continue;
      const soul = p.leaving === 'soul' && !(p.hold > 0) ? p.t / FADE_S : 0, k = (p.k || HOME * village.PEG_K) * back(p.g) * rise(p.x, p.y), o = person(p); if (k < 0.05) continue;
      p.lift = s.reduced ? o.up || 0 : toy.lerp(p.lift, o.up || 0, 0.2);
      items.push({ y: p.y + 0.01, d() {
        const x = p.x + (soul ? Math.sin(p.t * 3) * 1.4 : 0), y = p.y - soul * 24, m = p.m, q = people[p.id], age = C.row.year - q[1], H = m[1] / 100, ph = (p.id * 0.618) % 1 * 6.28;
        const hop = !s.reduced && (p.walking || p.joy > 0 || o.hop), glad = !hop && m[2] === 0 && H >= 0.75 && !s.reduced && Math.sin(s.t * 0.9 + ph) > 0.8;
        c.save(); if (soul) c.globalAlpha = 1 - soul; else if (o.dim) c.globalAlpha = DIM;
        ring(o, p.x, p.y, 2.6 * k);
        toy.peg(c, x, y, { color: toy.happyColor(H), sex: pegSex(q[0]), child: age < 16, old: age >= 60, k,
          slump: m[2] / 100, need: m[3], t: s.t + ph, lift: p.lift + (hop ? toy.hop(s.t * 0.9, ph, 1.4) : glad ? toy.hop(s.t, ph, 1.2) : 0) * k });
        c.restore();
        if (o.over) o.over(x, y - p.lift - 9 * k);
      } });
      if (!p.leaving && o.hit) hits.push({ id: 'person:' + p.id, person: p.id, x: p.x, y: p.y - 2.6 * k - p.lift, r: 2.6 * k, ...o.hit });
    }
  };
  /** The words of the year's events, over everything. */
  C.say = c => { for (const w of words) toy.wordTag(c, w.x, w.y, w.text, w.t / WORD_S, w.kind); };
  return C;
}
