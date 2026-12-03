/* My workbench (LAYOUT.md §4.7, M4): outside the story. The island is only the sea; the bench
 * itself is a room the shell opens at once (app.js, openBench): the boards pinned from any
 * chapter, side by side, linked to the shared year. */
import * as toy from '../lib/toy.js';

export function make() {
  return { bench: true, selected: null, sheetOpen: 0,
    frame(s) { toy.sea(s.ctx, s.W, s.H, s.t); },
    hover() { return null; } };
}
