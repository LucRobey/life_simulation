/* "How to read" (LIVING_ISLAND.md §1.6): the marks of each chapter, each drawn as it stands on the island and
 * told in one sentence. The numbers behind them (one house per how many people, the cuts of a colour) are not
 * here: they come from the server, under "The exact rules". `idle` = this movement is decoration, no data. */
import * as toy from './lib/toy.js';

const W = 36, H = 24, X = 18, Y = 20;                       // the picture, in the island's logical units
const pegs = c => [0.3, 0.68, 0.9].forEach((h, i) => toy.peg(c, 8 + i * 10, Y, { color: toy.happyColor(h), sex: i % 2, k: 1.5 }));
const wave = c => { const t = toy.tokens(); c.strokeStyle = t.seaDeep; c.lineWidth = 0.8; c.lineCap = 'round';
  [9, 18, 27].forEach((x, i) => { c.beginPath(); c.arc(x, 13 + (i % 2) * 4, 3.4, Math.PI * 1.15, Math.PI * 1.85); c.stroke(); }); };
const IDLE = { draw: wave, text: 'Waves, smoke, swaying trees and hopping are decoration: they carry no number.' };
const HOMES = { draw(c) { toy.home(c, 9, Y, 1, { t: 0 }); toy.home(c, 25, Y, 3, { smoke: true, t: 0.6 }); },
  text: 'A home is one real household. Its look is its wealth that year, from a ruin to a manor; smoke means everyone ate enough.' };
const PEOPLE = { draw: pegs, text: 'A person of that household. The colour is happiness: blue is low, coral is high.' };
const NEED = { draw(c) { toy.peg(c, 11, Y, { color: toy.happyColor(0.1), k: 1.5, slump: 0.9 }); toy.peg(c, 25, Y, { color: toy.happyColor(0.68), k: 1.5, need: 1, t: 0 }); },
  text: 'A slumped person is unhappy. A bread bubble means short of food; pale means hungry.' };
const GRAVES = { draw(c) { [10, 18, 26].forEach(x => toy.grave(c, x, Y, 1.5)); }, text: 'Graves count the deaths of the last years.' };
const TREES = { draw(c) { toy.tree(c, 12, Y, 1.2); toy.tree(c, 25, Y, 1); }, text: 'Trees follow the mean happiness of the year: more trees, happier people.' };
const BOARD = { draw: c => toy.noticeBoard(c, X, Y, 1.3, 5), text: 'The notice board lists everything the chapter holds. "Everything here" opens it too.' };

export const MARKS = {
  cover: [HOMES,
    { draw(c) { [[12, true], [27, false]].forEach(([x, lit]) => { toy.home(c, x, Y, 2, {}); c.fillStyle = lit ? toy.tokens().windowLit : toy.tokens().woodDark; c.fillRect(x + 0.9, Y - 3.4, 1.3, 1.4); }); },
      text: 'A lit window: everyone in this home ate enough that year. A dark one: someone went short of food. Click a home to walk in.' },
    { draw(c) { c.fillStyle = toy.tokens().woodDark; c.fillRect(X - 0.3, Y - 9, 0.6, 9); toy.ellipse(c, X, Y - 9.4, 1.4, 1.6, toy.tokens().sun); }, text: 'Street lamps and fireflies are only there for the night.' },
    GRAVES, TREES, BOARD, IDLE],
  rules: [{ draw: c => toy.hut(c, 13, Y, toy.topicColor('money'), { k: 1.2, built: true }), text: 'A hut is one rule. Its roof has the colour of its topic. Click it, then walk in for the equation.' },
    { draw(c) { toy.path(c, 5, 18, 31, 8, { on: true, w: 1.2, color: toy.topicColor('money') }); toy.pathBead(c, 5, 18, 31, 8, 0.6, { k: 1.4 }); }, text: 'Point at a hut to see its paths: in its colour, what this rule feeds; white, what feeds it. Beads run from cause to effect.' },
    { draw: c => toy.tubeHouse(c, X, Y, { k: 1.1 }), text: 'The test tube: one household alone under the real rules.' },
    { draw: c => toy.leverRack(c, X, Y, { k: 1 }), text: 'The lever rack ranks the parameters by how much each one moves the world.' }, BOARD, IDLE],
  worlds: [{ draw(c) { toy.island(c, X, 13, 14, { side: 3 }); toy.runHouse(c, 13, 14, 'done', {}); toy.runHouse(c, 23, 15, 'done', {}); }, text: 'An islet is one world (one set of rules). Each house on it is a run with its own seed, its own luck.' },
    { draw: c => toy.runHouse(c, X, Y, 'running', { p: 0.5 }), text: 'A run being computed: the walls rise with the years done.' },
    { draw: c => toy.flag(c, 14, Y, toy.tokens().coral, { k: 1.4, t: 0 }), text: 'The coral flag marks the world you are in.' },
    { draw: c => toy.emptyPlot(c, X, Y, 1), text: 'The empty plot: build a new world here.' },
    { draw: c => toy.crate(c, X, Y, { k: 1.3, n: 1 }), text: 'The crate holds the worlds you threw away.' },
    { draw: c => toy.telescope(c, X, Y, { k: 1.2, t: 0 }), text: 'The telescope compares the worlds of one experiment.' }, BOARD, IDLE],
  years: [HOMES, PEOPLE, NEED, GRAVES, TREES,
    { draw: c => toy.place(c, 'bakery', 14, Y, toy.topicColor('body'), 0.9), text: 'A house with a picture sign is a place: bakery, school, market, nursery, the richest house. Click it for its curve over the years.' },
    { draw(c) { toy.heart(c, X, 6, 1.4); toy.peg(c, X, Y, { fam: 1, child: true, k: 1.8 }); }, text: '"Live it" plays every event of the followed homes: a birth has a heart, someone who dies rises and fades, a home bounces when it gets richer or poorer.' },
    { draw: c => toy.pier(c, 11, 4, { t: 0 }), text: 'The pier: people come from, or leave for, a home that is not followed here.' },
    { draw(c) { toy.field(c, X, 13, { k: 0.8 }); }, text: 'Walks to the field, the school and the square are decoration, and so are the seasons. Only a walk with a word ("moves house") or by the pier is an event.' },
    { draw: c => toy.newsStand(c, X, Y, 1.1, 4), text: 'The newspaper stand has one paper per issue printed so far.' },
    { draw: c => toy.trail(c, [[4, 17], [12, 12], [20, 16], [31, 8]]), text: 'The dotted line is where the person you follow has lived.' }, BOARD, IDLE],
  people: [HOMES, PEOPLE, NEED,
    { draw(c) { toy.ring(c, X, Y, 5, { selected: true }); toy.peg(c, X, Y, { fam: 1, k: 1.7 }); }, text: 'A ring marks the people you asked for with "Show me"; the others fade.' },
    { draw(c) { toy.peg(c, X, 23, { fam: 1, k: 1.3 }); toy.bubbles(c, X, 11, [['body', 0.8], ['money', 0.5], ['mind', 0.2]].map(([t, value]) => ({ value, color: toy.topicColor(t) })), {}); },
      text: 'Pick someone up: three bubbles show what they need that year (food, work, comfort). Fuller means stronger.' },
    { draw: c => toy.thread(c, 5, 21, 32, 6, 0, 0.3), text: 'The dotted thread ties the person in your hand to their sheet. The camera stays with them, also while the years pass.' },
    { draw(c) { toy.heart(c, X, 6, 1.4); toy.peg(c, X, Y, { fam: 1, child: true, k: 1.8 }); }, text: '"Live it" plays the births, deaths and moves of these homes. Other walks are decoration.' },
    GRAVES, BOARD, IDLE],
  findings: [{ z: 1, draw: c => toy.flag(c, 14, 22, toy.tokens().work, { k: 1.9, t: 0, mark: 'ok' }), text: 'A green flag with a tick: the runs support this finding.' },
    { z: 1, draw: c => toy.flag(c, 14, 22, toy.tokens().danger, { k: 1.9, t: 0, mark: 'no' }), text: 'A red flag with a cross: the runs refute it. Undecided findings have no flag, they are on the notice board.' },
    HOMES, PEOPLE, BOARD, IDLE],
  bets: [{ z: 1, draw: c => toy.easel(c, X, 22, { k: 1.25, t: 0 }), text: 'An easel is one question. Walk in and draw your guess.' },
    { z: 1, draw: c => toy.easel(c, X, 22, { k: 1.25, t: 0, flag: true, curve: [0.2, 0.35, 0.7, 0.9] }), text: 'With a coral flag: your guess is locked and the answer is ready.' },
    { z: 1, draw: c => toy.mirror(c, X, 22, { k: 0.8, t: 0 }), text: 'The mirror shows twin worlds: the same start, one rule changed.' },
    { draw: c => toy.noticeBoard(c, X, Y, 1.3, 5), text: 'The notice board keeps the book of every bet and its score.' }, IDLE],
};

/** Draws one mark in its canvas (.mark), once: nothing moves in a list. */
export function drawMark(canvas, mark) {
  const d = devicePixelRatio || 1, w = canvas.clientWidth || 72;
  canvas.width = Math.round(w * d); canvas.height = Math.round(w * d * H / W);
  const c = canvas.getContext('2d'), z = mark.z || 1.35; c.scale(canvas.width / W, canvas.width / W);
  c.translate(X, Y); c.scale(z, z); c.translate(-X, -Y);                 // closer, from the feet; z: a tall mark steps back
  mark.draw(c);
}
