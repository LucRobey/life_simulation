/* A chapter that is not built yet (LAYOUT.md: never lie about the data): an empty island with a
 * house going up. Its walls stand at the share of milestones done so far (scene value); a
 * builder carries logs to it and another fishes from the shore. Point at the house, click it. */
import * as toy from '../lib/toy.js';

const CX = 165, CY = 112, IR = 96, K = 4.2;

export function make(scene) {
  const site = scene.objects.find(o => o.kind === 'site');
  const view = { selected: null, sheetOpen: 0, shift: 0 };
  let hover = false, mm = null;
  const over = p => !!(p && Math.hypot(p.x - (CX + 6), (p.y - (CY - 10)) * 1.2) < 24);
  view.frame = s => {
    const c = s.ctx;
    view.shift = toy.lerp(view.shift, -view.sheetOpen * 320 * 0.45, 0.12);
    toy.sea(c, s.W, s.H, s.t);
    c.save(); c.translate(view.shift, 0);
    mm = s.mouse ? { x: s.mouse.x - view.shift, y: s.mouse.y } : null;
    const bob = toy.bob(s.t, 0, 0.5);
    toy.island(c, CX, CY + bob, IR, { side: 9 });
    hover = over(mm);
    if (view.selected === 'site' || hover) toy.ring(c, CX + 6, CY + 4 + bob, 26, { selected: view.selected === 'site' });
    c.save(); c.translate(CX + 6, CY + 6 + bob); c.scale(K, K); toy.buildingHouse(c, 0, 0, 2, site ? site.value : 0.3); c.restore();
    // the builder walks between the log pile and the house, a log on its head when it goes in
    const walk = s.reduced ? 0.5 : (Math.sin(s.t * 0.5) + 1) / 2, x = CX - 46 + walk * 34;
    toy.pegWithLog(c, x, CY + 26 + bob, { fam: 1, k: 1.8, lift: s.reduced ? 0 : toy.hop(s.t * 0.5, 0, 1) });
    toy.tree(c, CX - 58, CY - 14 + bob, 2, toy.bob(s.t, 1, 0.3, 5));
    toy.tree(c, CX + 60, CY - 2 + bob, 1.7, toy.bob(s.t, 2, 0.3, 5));
    toy.fisher(c, CX + 76, CY + 34 + bob, s.t, { fam: 3, k: 1.6 });
    c.restore();
  };
  view.hover = s => (over(s.mouse && { x: s.mouse.x - view.shift, y: s.mouse.y }) ? site : null);
  view.where = () => ({ x: (CX + 6 + view.shift) / 320, y: (CY - 10) / 200 });
  return view;
}
