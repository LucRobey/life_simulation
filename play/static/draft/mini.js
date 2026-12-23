// Small living pictures: one loop for all of them, and a picture that has left the page is forgotten.
const all = new Set(), reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
let last = performance.now(), time = 0, going = false;
function loop(now) {
  if (!all.size) { going = false; return; }
  requestAnimationFrame(loop); time += reduced ? 0 : Math.min(0.05, (now - last) / 1000); last = now;
  for (const m of all) {
    if (!m.cv.isConnected) { if (m.met) all.delete(m); continue; }
    m.met = true; const w = m.cv.clientWidth, h = m.cv.clientHeight; if (!w || !h) continue;
    const d = devicePixelRatio || 1, W = Math.round(w * d), H = Math.round(h * d); if (m.cv.width !== W || m.cv.height !== H) { m.cv.width = W; m.cv.height = H; }
    const c = m.cv.getContext('2d'), k = Math.min(W / m.w, H / m.h); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, W, H); c.setTransform(k, 0, 0, k, (W - k * m.w) / 2, H - k * m.h);
    m.draw(c, time, reduced);
  }
}
/** mini(canvas, w, h, (ctx, time, reduced) => ...): draws in a w x h frame, standing on the bottom of the canvas. */
export function mini(cv, w, h, draw) { all.add({ cv, w, h, draw, met: false }); if (!going) { going = true; last = performance.now(); requestAnimationFrame(loop); } return cv; }
