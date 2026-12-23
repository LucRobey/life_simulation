// The home of the games. Each islet plays a small picture of its game; the ferryman sails to the one you point at.
import * as toy from './kit/lib/toy.js';

const $ = id => document.getElementById(id), T = toy.tokens(), { sin, cos, min, max, PI, floor, hypot } = Math;
const canvas = $('world'), ZOOM = 2, R = 40;                         // the sea is drawn twice as large; an islet is R wide in its own units
const ease = f => { f = max(0, min(1, f)); return f * f * (3 - 2 * f); };

/* the film is only there when the copy has one */
if (self.PLAY_WEB ? !self.PLAY_WEB.film : !(await fetch('film/film.mp4', { method: 'HEAD' }).then(r => r.ok, () => false))) $('film').remove();

/* ---------------- the four pictures: (0, 0) = the middle of the grass, t = seconds, on = 0..1 pointed at ---------------- */
const DRAW = {
  /** Two lives walk from the same door to the same day: yours in front, your twin's behind. */
  life(c, t, on) {
    const a = (t / 15) % 1, at = (f, y) => [-19 + 38 * f, y + sin(f * PI * 2) * 2.4], walk = max(0, min(1, a / 0.86)), hop = f => a < 0.86 ? toy.hop(t, f, 0.7 + on) : 0;
    const who = (y, fam, dim, mate) => {
      const [x, Y] = at(walk, y), gone = a > 0.88;
      if (!dim) toy.trail(c, Array.from({ length: 24 }, (_, i) => at(walk * i / 23, y)), { width: 0.8 });
      if (gone) return toy.grave(c, x, Y, ease((a - 0.88) * 20) * 1.2 || 0.01, { bloom: dim ? 0 : ease((a - 0.92) * 14) });
      if (mate && a > 0.3) toy.peg(c, x - 4.4, Y - 1, { fam: 2, k: 1.9 * ease((a - 0.3) * 12), sex: 1, old: a > 0.66, lift: hop(2), dim });
      if (mate && a > 0.42) toy.peg(c, x - 8.4, Y + 1, { fam, k: 1.9 * ease((a - 0.42) * 12), child: a < 0.62, lift: hop(4), dim });
      toy.peg(c, x, Y, { fam, k: 2, child: a < 0.2, old: a > 0.66, lift: hop(0), dim });
    };
    toy.tree(c, 6, -11, 1.5, toy.bob(t, 1, 0.4, 5)); toy.tree(c, 24, -6, 1.3, toy.bob(t, 3, 0.4, 5));
    big(c, -23, -5, 1.5, () => toy.home(c, 0, 0, 2, { smoke: true, t }));
    who(-4, 0, true, false); who(8, 0, false, true);
  },
  /** A village and the card that comes down on it; behind, the twin island nobody touches. */
  keeper(c, t, on) {
    const f = (t % 7) / 7, down = f < 0.55 ? 0 : ease((f - 0.55) * 5), land = f > 0.75 ? 1 - (f - 0.75) * 4 : 0;
    toy.ellipse(c, 0, 0.5, 7, 3.4, T.sand);
    const homes = [[-10, -11, 2], [8, -12, 3], [-24, -4, 1], [23, -5, 2], [-17, 7, 3], [17, 7, 1], [0, 13, 2]];
    homes.forEach(([x, y, k], i) => { big(c, x, y, 1.35, () => toy.home(c, 0, 0, min(4, k + (land > 0 && i % 2 ? 1 : 0)), { smoke: true, t: t + i })); });
    [[-5, 2], [5, 3], [-1, 5], [10, 1], [-11, 0]].forEach(([x, y], i) => toy.peg(c, x + sin(t * 0.4 + i * 2) * 2, y, { fam: i, sex: i % 2, k: 1.5, lift: land * toy.hop(t, i, 2.2) + on * toy.hop(t, i, 1) }));
    c.save(); c.globalAlpha = 1 - ease((f - 0.72) * 12); c.translate(0, -24 + down * 18 + toy.bob(t, 0, 0.8)); c.rotate(sin(t * 0.9) * 0.05); c.scale(1 - down * 0.4, 1 - down * 0.4);
    toy.card(c, -6, -9, 12, 16, { r: 2, fill: T.woodLight, lip: T.wood }); toy.card(c, -4.6, -7.6, 9.2, 8.6, { r: 1.2, lipH: 0, fill: T.skyWash }); toy.heart(c, 0, -3.6, 1.7);
    c.fillStyle = T.wood; c.fillRect(-3.4, 2.6, 6.8, 0.9); c.fillRect(-2.2, 4.6, 4.4, 0.9); c.restore();
  },
  /** Three newborns grow up on posts: the height of a post is what they race for. */
  draft(c, t, on) {
    const lead = [0, 1, 2].map(i => 9 + 6 * sin(t * (0.32 + i * 0.07) + i * 2.1) + 3 * sin(t * 0.7 + i)), first = lead.indexOf(max(...lead));
    toy.tree(c, -28, -4, 1.4, toy.bob(t, 0, 0.4, 5)); toy.tree(c, 28, -5, 1.6, toy.bob(t, 2, 0.4, 5));
    [-15, 0, 15].forEach((x, i) => {
      const h = max(2, lead[i]), y = 1 + (i === 1 ? -4 : 0); toy.post(c, x, y, h, { w: 9 });
      if (i === first) toy.flag(c, x + 2.6, y - h, T.coral, { t });
      toy.peg(c, x - 0.6, y - h + 0.4, { fam: [0, 2, 4][i], sex: i === 1 ? 1 : 0, k: 2, lift: (i === first ? 0.6 : 0) * toy.hop(t, i, 1.4) + on * toy.hop(t, i, 1.6) });
    });
    [-17, 0, 17].forEach((x, i) => toy.cradle(c, x, 12 + (i === 1 ? 3 : 0), { k: 1, rock: sin(t * 1.6 + i * 2) * (0.08 + on * 0.06) }));
  },
  /** The open-air cinema: a hill of a life on the screen, and the village watching. */
  film(c, t, on) {
    const x0 = -21, w = 42, y0 = -28, h = 25, f = (t % 12) / 12, hill = q => y0 + h - 4 - 14 * ease(q * 2.1) * (1 - 0.75 * ease((q - 0.5) * 2.2));
    c.fillStyle = T.woodDark; c.fillRect(-18, y0 + h, 1.6, 9); c.fillRect(16.4, y0 + h, 1.6, 9);
    toy.card(c, x0 - 1.6, y0 - 1.6, w + 3.2, h + 3.2, { r: 3, fill: T.wood, lip: T.woodDark });
    c.save(); c.beginPath(); c.roundRect(x0, y0, w, h, 2); c.clip();
    c.fillStyle = T.skyNight; c.fillRect(x0, y0, w, h); toy.ellipse(c, 13, y0 + 6, 2.4, 2.4, T.sun);
    [[-16, 4], [-9, 8], [-3, 3], [6, 9], [18, 12]].forEach(([x, y], i) => toy.ellipse(c, x, y0 + y, 0.35 + 0.15 * sin(t * 2 + i), 0.35, T.firefly));
    c.fillStyle = T.grass3; c.beginPath(); c.moveTo(x0, y0 + h); for (let i = 0; i <= 40; i++) c.lineTo(x0 + w * i / 40, hill(i / 40)); c.lineTo(x0 + w, y0 + h); c.fill();
    toy.peg(c, x0 + 2 + (w - 4) * f, hill((2 + (w - 4) * f) / w) + 0.4, { fam: 0, k: 1.7, child: f < 0.2, old: f > 0.8, lift: toy.hop(t, 0, 0.7) }); c.restore();
    for (let i = 0; i < 11; i++) { const back = i < 5; toy.peg(c, (back ? -15 + i * 7.4 : -20 + (i - 5) * 8), back ? 7 : 12.5, { fam: i * 3, sex: i % 2, k: 1.7, child: i % 5 === 3, lift: on * toy.hop(t, i, 1.6) + (sin(t * 0.7 + i * 5) > 0.985 ? 0.6 : 0) }); }
  },
};
function big(c, x, y, k, draw) { c.save(); c.translate(x, y); c.scale(k, k); draw(); c.restore(); }

/** The ferryman: a small boat with a sail, and a peg in it. */
function boat(c, x, y, k, t, way) {
  c.save(); c.translate(x, y + toy.bob(t, 0, 0.6, 3)); c.scale(k * way, k); c.rotate(sin(t * 1.4) * 0.04);
  toy.ellipse(c, 0, 1.4, 8, 1.8, toy.alpha(T.seaShadowRgb, 0.2)); toy.peg(c, -3, -0.4, { fam: 6, k: 1.5 });
  c.fillStyle = T.woodDark; c.fillRect(0.6, -12, 0.7, 12); c.fillStyle = T.card; c.beginPath(); c.moveTo(1.6, -11.6); c.quadraticCurveTo(8.5, -6, 6.6, -2.4); c.lineTo(1.6, -2.4); c.fill();
  c.fillStyle = T.wood; c.beginPath(); c.moveTo(-7.4, -1.8); c.lineTo(8, -1.8); c.quadraticCurveTo(5.6, 1.8, 3.4, 1.8); c.lineTo(-4.6, 1.8); c.quadraticCurveTo(-6.8, 1.6, -7.4, -1.8); c.fill();
  c.fillStyle = T.woodDark; c.fillRect(-7.2, -1.9, 15, 0.7); c.restore();
}

const places = [...document.querySelectorAll('.place')].map((el, i) => {
  const p = { el, draw: DRAW[el.id], isle: el.querySelector('.isle'), over: false, lift: toy.spring(0), seed: i * 1.7 };
  for (const [name, on] of [['pointerenter', true], ['pointerleave', false], ['focus', true], ['blur', false]]) el.addEventListener(name, () => { p.over = on; if (on) goal = p; });
  return p;
});
let goal = null;
const ship = { x: null, y: 0, way: 1 };
toy.stage(canvas, {
  frame: () => ({ x: 0, y: 0, k: ZOOM }),
  onFrame(s, dt) {
    const c = s.ctx, t = s.t + 7.5, box = canvas.getBoundingClientRect();        // with reduced motion the clock stays there: the middle of a life
    toy.sea(c, s.W, s.H, s.t, s.view);
    for (const p of places) { const b = p.isle.getBoundingClientRect(); Object.assign(p, { x: (b.left - box.left + b.width / 2) / ZOOM, y: (b.top - box.top + b.height * 0.6) / ZOOM, k: b.width / ZOOM / (2 * R + 6) }); }
    /* the boat waits beside an islet: the one you point at, or each in turn */
    const to = goal || places[floor(max(0, s.t) / 9) % places.length], side = to.x * ZOOM > innerWidth * 0.62 || innerWidth <= 820 && to.x * ZOOM > innerWidth / 2 ? -1 : 1;
    const gx = to.x + side * to.k * (R + 5), gy = to.y + to.k * 13;
    if (ship.x == null || s.reduced) { ship.x = gx; ship.y = gy; }
    const dx = gx - ship.x, dy = gy - ship.y, d = hypot(dx, dy), go = min(d, dt * max(14, min(110, d * 1.6))); if (d > 0.3) { ship.x += dx / d * go; ship.y += dy / d * go; if (Math.abs(dx) > 2) ship.way = Math.sign(dx); }
    for (const p of places) {
      p.lift.target = p.over ? 1 : 0; const on = s.reduced ? +p.over : p.lift.step(dt);
      c.save(); c.translate(p.x, p.y + toy.bob(s.t, p.seed, 0.6)); c.scale(p.k, p.k);
      const g = toy.island(c, 0, 0, R, { lift: max(0, on * 3), seed: p.seed }); c.translate(g.cx, g.cy); p.draw(c, t + p.seed * 2, max(0, min(1, on))); c.restore();
    }
    boat(c, ship.x, ship.y, max(0.9, to.k * 0.9), s.t, ship.way);
  },
});

/* A place opens inside this page, under a thin bar that leads back to the sea: some hosts do not follow links between pages. */
const inside = document.createElement('div'); inside.id = 'inside'; inside.hidden = true;
inside.innerHTML = '<nav><button class="mini" type="button">Back to the sea</button><b></b></nav><iframe allow="autoplay; fullscreen" allowfullscreen></iframe>';
document.body.append(inside);
const frame = inside.querySelector('iframe'), sea = document.querySelector('main');
function go() {
  const link = document.querySelector(`a.place[id="${CSS.escape(location.hash.slice(1))}"]`);
  sea.hidden = !!link; inside.hidden = !link;
  inside.querySelector('b').textContent = frame.title = link ? link.querySelector('b').textContent : '';
  frame.contentWindow.location.replace(link ? link.href : 'about:blank');
}
for (const { el } of places) el.addEventListener('click', e => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); location.hash = el.id; });
inside.querySelector('button').addEventListener('click', () => { location.hash = ''; });
addEventListener('hashchange', go);
if (location.hash.length > 1) go();
