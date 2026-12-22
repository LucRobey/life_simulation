/* The people (LAYOUT.md §4 "The people", APP.md §9.3, M8): what happened to this family, this life?
 * The island is The years' village in the shared year, its homes on the same spots (years.js
 * villageSpots), each member of a followed household a peg drawn by its state (colour = H, slump,
 * bread bubble, pale when hungry). The server says who is who, the casting and every number.
 * - Show me (Z7): casting chips in the slim time strip light their people and fade the rest; each
 *   chip's sheet says how it was chosen and its numbers.
 * - Pick someone up (Z4): the peg lifts, three need bubbles appear (food, work, comfort), the family
 *   stays bright and its homes get a ring; the sheet tells the life and shows its board.
 * - Two in hand (Z8): "Compare with someone", then a second peg: the two fates room, aligned by age.
 * - Walk into a house (Z5): a room with the year's money board, who did what, what a coin was worth, and
 *   the house over the years (shapes.moneyBoard, shapes.budgetStrip); the shared year moves the room.
 * - Family river (Z3): a room drawn by shapes.riverBoard.
 * - Lift the island (Z1, Z6): the roots are drawn by roots.js (built on its own branch); this module
 *   lifts the island and hands it the stage: m.openRoots(stage, {run, pid, year, api, onFocus, onClose}).
 * God's hand: a pointed peg rises (A), the held family stays bright and the rest fade (D), a click
 * picks up (E). Idle: the island bobs, chimneys smoke, hungry bubbles pulse, trees sway. */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';
import { VILLAGE, villageSpots, villageTrees, pegSex } from './years.js';

const { CX, CY, IR, HOUSE_K, TREE_K, HOME_K, PLACES } = VILLAGE;
const PEG_K = 0.95;                                       // a member's peg in front of its home (× the home's scale)
const BUBBLES = [['food', 'body', 'food'], ['work', 'learning', 'work'], ['comfort', 'mind', 'comfort']];
const YEAR_CHIPS = [{ id: 'hungry', chip: 'Hungry this year', how: 'Everyone on the island whose mean hunger this year was above 0 (a bread bubble or pale).' }];
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const q = v => encodeURIComponent(v ?? '');
const pct = v => v == null ? '–' : `${Math.round(v * 100)} %`;

export function make(scene, shell = {}) {
  const rows = scene.timeline, byYear = new Map(rows.map((r, i) => [r.year, i]));
  const sample = scene.sample, lens = scene.lens, run = scene.context.run, cards = scene.casting || [];
  const most = Math.max(6, ...lens.used.map(u => u[0]));
  const { spots, spotsFor } = villageSpots(most);
  const trees = villageTrees();
  let yi = byYear.get(scene.context.year) ?? rows.length - 1, row = rows[yi];
  const view = { selected: null, sheetOpen: 0, hits: [], timeline: rows, slim: true };
  const tf = { k: 1, x: 0, y: 0 };
  let hover = null, held = null, second = false, cast = null, lifted = null, up = 0, houseRoom = null;
  const lifts = new Map();                                // person id -> current lift (spring-ish)
  const lives = new Map();                                // person id -> promise of /person/<id>

  /* ---------------- who stands where this year ---------------- */
  const homes = () => scene.homes[yi] || [];
  const ageOf = id => row.year - sample[id][1];
  function lit(id, m, h) {                                 // is this person lit by the chosen chip?
    if (!cast) return true;
    if (cast.id === 'hungry') return m[3] >= 1;
    return (sample[id][5] || []).includes(cast.id);
  }
  function bright(id, m, h) {                               // D: the held family stays bright, the rest fade
    if (held) return id === held.id || sample[id][4] === held.family;
    return lit(id, m, h);
  }

  view.setYear = y => {
    let i = byYear.get(y);
    if (i == null) i = rows.reduce((b, x, j) => Math.abs(x.year - y) < Math.abs(rows[b].year - y) ? j : b, 0);
    yi = i; row = rows[i];
    spotsFor(Math.max(...lens.used[yi]));
    if (held) renderNeeds();
    if (cast) castCount();
    if (houseRoom) houseRoom.show(row.year);
  };
  view.row = () => ({ year: row.year, say: row.say + (cast ? ` · ${castCount()} lit by "${cast.chip}"` : '') });
  view.legend = () => scene.legend;

  /* ---------------- the Show me chips (casting) in the slim strip ---------------- */
  const bar = document.getElementById('tbar');
  function chipRow() {
    if (!bar) return;
    const all = [...cards, ...YEAR_CHIPS];
    bar.replaceChildren(el('span', null, 'Show me'), ...all.map(c => {
      const b = el('button', 'chip' + (cast && cast.id === c.id ? ' on' : ''), c.chip);
      b.title = c.how;
      b.onclick = () => { cast = cast && cast.id === c.id ? null : c; chipRow(); if (cast) castSheet(cast); else shell.closeSheet && shell.closeSheet(); shell.refreshBar && shell.refreshBar(); };
      return b;
    }));
    bar.classList.remove('hide');
  }
  function castCount() {
    let n = 0;
    for (const h of homes()) for (const m of h[3]) if (cast && lit(m[0], m, h)) n++;
    return n;
  }
  function castSheet(c) {
    const sh = shell.sheet && shell.sheet('topic-family'); if (!sh) return;
    sh.append(el('div', 'section-title', 'Show me · casting'), el('div', 'title', c.chip));
    if (c.caption) sh.append(el('p', 'claim', c.caption));
    sh.append(el('p', null, `How chosen: ${c.how}`));
    if (c.numbers && c.numbers.length) {
      const st = el('div', 'stats');
      for (const [k, v] of c.numbers) { const s = el('div', 'stat'); s.append(el('small', null, k), el('b', null, v)); st.append(s); }
      sh.append(st);
    }
    const n = castCount();
    sh.append(el('p', 'note', n ? `${n} of its people stand on the island in year ${row.year}: they wear a ring, the others fade.`
      : `Nobody of ${c.kind === 'person' ? 'them' : 'this family'} is in the sample (1 in ${scene.sample_every} households) in year ${row.year}: move the year, or open the life below.`));
    if (c.pid != null) {
      const p = el('p'), open = el('button', 'pill', `Open ${c.pid_name || sample[c.pid]?.[3] || 'their'} life`);
      open.onclick = () => pick(c.pid);
      p.append(open);
      if (c.kind !== 'person') { const r = el('button', 'pill', 'Family river'); r.onclick = () => openRiver(c.pid); p.append(' ', r); }
      sh.append(p);
    }
    const all = (scene.casting || []).find(x => x.id === c.id);
    if (all && all.n != null) sh.append(el('p', 'note', `${all.n} people in all; ${all.in_sample} of them ever live in the followed households.`));
  }

  /* ---------------- drawing the island ---------------- */
  function drawIsland(c, s, hits, items) {
    const t = toy.tokens(), bob = toy.bob(s.t, 0, 0.5);
    toy.island(c, CX, CY + bob, IR, { side: 10 });
    const G = PLACES.graveyard;
    toy.ellipse(c, G.x, G.y - 2 + bob, 20, 9, t.sand);
    for (let i = 0, cols = 7; i < row.graves; i++) {
      const gx = G.x - 15 + (i % cols) * 5 + (Math.floor(i / cols) % 2) * 2.5, gy = G.y - 8 + Math.floor(i / cols) * 4.5;
      if (gy > G.y + 8) break;
      items.push({ y: gy, d() { toy.grave(c, gx, gy + bob, 1); } });
    }
    for (const id of ['bakery', 'school', 'market', 'nursery', 'manor']) {       // landmarks of The years (no sign posts here)
      const p = PLACES[id];
      items.push({ y: p.y, d() { c.save(); c.translate(p.x, p.y + bob); c.scale(HOUSE_K, HOUSE_K); c.globalAlpha = 0.85; toy.house(c, 0, 0, id === 'nursery' ? 0 : id === 'manor' ? 2 : 1); c.restore(); } });
    }
    items.push({ y: PLACES.square.y, d() { toy.well(c, PLACES.square.x, PLACES.square.y + bob, 1.2); } });
    const B = PLACES.board, onBoard = hover && hover.id === 'board';
    hits.push({ id: 'board', x: B.x, y: B.y - 6, r: 8 });
    items.push({ y: B.y, d() { if (onBoard || view.selected === 'board') toy.ring(c, B.x, B.y + bob, 8, { selected: view.selected === 'board' }); toy.noticeBoard(c, B.x, B.y + bob - (onBoard && !s.reduced ? 1.2 : 0), 1.2, 5); } });
    for (const tr of trees.slice(0, row.trees)) items.push({ y: tr.y, d() { toy.tree(c, tr.x, tr.y + bob, TREE_K, toy.bob(s.t, tr.ph, 0.3, 5)); } });
    const byHh = new Map(homes().map(h => [h[0], h]));
    for (const [hh, , slot] of lens.at[yi]) {
      const h = byHh.get(hh); if (!h) continue;
      const sp = spots[slot] || { x: CX, y: CY }, x = sp.x, y = sp.y + bob, kk = HOME_K, n = h[3].length;
      const famHome = held && h[3].some(m => sample[m[0]][4] === held.family);
      const pointed = hover && hover.home === hh;
      hits.push({ id: 'home:' + hh, home: hh, x, y: y - 3 * kk, r: 4 * kk });
      const dimHome = !h[3].some(m => bright(m[0], m, h));
      items.push({ y, d() {
        if (pointed) toy.ring(c, x, y + 1, 6.5 * kk);
        if (famHome) toy.ring(c, x, y + 1, 6.5 * kk, { selected: true });
        c.save(); if (dimHome) c.globalAlpha = 0.35; c.translate(x, y); c.scale(kk, kk); toy.home(c, 0, 0, h[1], { smoke: !!h[2], t: s.t + h[0] * 0.37 }); c.restore();
      } });
      h[3].forEach((m, j) => {
        const id = m[0], px = x + (j - (n - 1) / 2) * 2.6 * kk + 0.4 * kk, py = y + 2.8 * kk, k = kk * PEG_K;
        const want = held && held.id === id ? 6 : hover && hover.person === id && !s.reduced ? 1.6 : 0;
        const l = (lifts.get(id) || 0) + (want - (lifts.get(id) || 0)) * (s.reduced ? 1 : 0.2); lifts.set(id, l);
        const isLit = cast && lit(id, m, h), on = bright(id, m, h), age = ageOf(id), p = sample[id];
        items.push({ y: py + 0.01, d() {
          if (isLit && !held) toy.ring(c, px, py, 2.6 * k, { selected: true });
          toy.peg(c, px, py, { color: toy.happyColor(m[1] / 100), sex: pegSex(p[0]), child: age < 16, old: age >= 60, k,
            slump: m[2] / 100, need: m[3], t: s.t + id * 0.37, lift: l, dim: !on });
          if (held && held.id === id) drawBubbles(c, px, py - l - 9 * k);
        } });
        hits.push({ id: 'person:' + id, person: id, x: px, y: py - 2.5 * k - l, r: 2.4 * k });
      });
    }
  }
  function drawBubbles(c, x, y) {
    const v = needsNow(); if (!v) return;
    toy.bubbles(c, x, y, BUBBLES.map(([key, topic]) => ({ value: v[key] ?? 0, color: toy.topicColor(topic) })), { big: true });
  }
  function needsNow() {
    const d = held && held.data; if (!d) return null;
    const i = d.path.year.indexOf(row.year); if (i < 0) return null;
    return { food: d.path.food[i], work: d.path.work[i], comfort: d.path.comfort[i], H: d.path.H[i] };
  }

  view.frame = (s, dt) => {
    view.s = s;
    const c = s.ctx;
    /* roots.js draws the whole stage while the island is lifted: sea, earth, roots, our island lifted */
    if (lifted && lifted.frame) { lifted.sheetOpen = view.sheetOpen || 0; view.hits = []; if (lifted.frame(s, dt) === false) putDown(); return; }
    const k = Math.max(0.5, Math.min(1, 0.97 - view.sheetOpen)), vf = s.reduced ? 1 : Math.min(1, dt * 5);
    const want = view.sheetOpen ? [k, 2, (1 - k) * 100] : [1, 0, 0];
    tf.k += (want[0] - tf.k) * vf; tf.x += (want[1] - tf.x) * vf; tf.y += (want[2] - tf.y) * vf;
    up += ((lifted ? 1 : 0) - up) * (s.reduced ? 1 : Math.min(1, dt * 3));
    toy.sea(c, s.W, s.H, s.t);
    c.save();
    /* J: the island rises and shrinks to the top of the stage while the roots grow under it */
    const lk = 1 - 0.5 * up, ly = -62 * up;
    c.translate(tf.x + CX * (1 - lk), tf.y + ly + 30 * (1 - lk)); c.scale(tf.k * lk, tf.k * lk);
    const hits = [], items = [];
    drawIsland(c, s, hits, items);
    items.sort((a, b) => a.y - b.y).forEach(it => it.d());
    c.restore();
    view.hits = up > 0.05 ? [] : hits;
  };

  /* ---------------- the hand ---------------- */
  const toLocal = s => s.mouse ? { x: (s.mouse.x - tf.x) / tf.k, y: (s.mouse.y - tf.y) / tf.k } : null;
  view.hover = s => {
    if (lifted) { hover = null; return lifted.hover ? lifted.hover(s) : null; }
    const mm = toLocal(s); hover = null;
    if (!mm) return null;
    let best = Infinity;
    for (const h of view.hits) { const d = Math.hypot(mm.x - h.x, mm.y - h.y); if (d < h.r && d + (h.home != null ? 100 : 0) < best) { best = d + (h.home != null ? 100 : 0); hover = h; } }   // a peg wins over its house
    if (!hover) return null;
    if (hover.id === 'board') return scene.objects.find(o => o.id === 'board');
    if (hover.home != null) {
      const k = homes().findIndex(h => h[0] === hover.home), h = homes()[k], s1 = scene.saved && scene.saved[yi][k];
      const oldest = h[3].map(x => x[0]).sort((a, b) => ageOf(b) - ageOf(a))[0], n = h[3].length;
      const kept = s1 == null ? '' : Math.abs(s1) < 0.5 ? ' · saved nothing this year' : ` · ${s1 > 0 ? 'saved' : 'used up'} ${Math.abs(s1) < 10 ? Math.abs(s1).toFixed(1) : shapes.number(Math.abs(s1))} coins this year`;
      return { id: hover.id, label: `The ${familyOf(oldest)} home`, tip: `${n} ${n === 1 ? 'person lives' : 'people live'} here${kept}<br><i>click to walk in</i>` };
    }
    const id = hover.person, p = sample[id], m = homes().flatMap(h => h[3]).find(x => x[0] === id);
    const H = m ? (m[1] / 100).toFixed(2) : '–', hu = m && m[7] ? ` · hunger ${(m[7] / 1000).toFixed(2)}` : '';
    return { id: hover.id, label: p[3], tip: `${ageOf(id)} years old · happiness ${H}${hu}<br><i>${second ? 'click: compare their fates' : 'click to pick up'}</i>` };
  };
  view.click = s => {
    if (lifted) { if (lifted.click) lifted.click(s); return; }
    if (hover && hover.home != null) { openHouse(hover.home); return; }
    if (!hover || hover.person == null) return;
    if (second && held && hover.person !== held.id) { const a = held.id; second = false; openFates(a, hover.person); return; }
    pick(hover.person);
  };
  view.where = id => {
    const h = view.hits.find(x => x.id === id || (held && x.person === held.id && id === 'held'));
    return h ? { x: (h.x * tf.k + tf.x) / 320, y: (h.y * tf.k + tf.y) / 200 } : null;
  };
  view.closed = () => { held = null; second = false; view.selected = null; };

  /* ---------------- a life (Z4) ---------------- */
  const life = id => {
    if (!lives.has(id)) lives.set(id, shell.api(`runs/${q(run)}/person/${id}`).catch(e => { lives.delete(id); throw e; }));
    return lives.get(id);
  };
  let needsBox = null, houseDoor = null;
  function renderNeeds() {
    if (houseDoor) { const off = houseDoor.d.path.year.indexOf(row.year) < 0; houseDoor.el.disabled = off; houseDoor.el.title = off ? 'Not alive in this year: move the year.' : ''; }
    if (!needsBox || !held || !held.data) return;
    const v = needsNow(), d = held.data;
    needsBox.replaceChildren(el('div', 'section-title', `What ${d.sex === 0 ? 'she' : 'he'} needs in year ${row.year}`));
    if (!v) { needsBox.append(el('p', 'note', row.year < d.first_year ? 'Not born yet in this year.' : 'Not alive in this year: move the year.')); return; }
    const st = el('div', 'stats');
    for (const [k, v2] of [['food (hunger)', pct(v.food)], ['work (effort)', pct(v.work)], ['comfort wanting', pct(v.comfort)], ['happiness H', v.H == null ? '–' : v.H.toFixed(2)]]) {
      const s = el('div', 'stat'); s.append(el('small', null, k), el('b', null, v2)); st.append(s);
    }
    needsBox.append(st, el('p', 'note', 'The three bubbles over the head, the fuller the stronger: food = the year\'s mean hunger, work = the year\'s mean effort, comfort = 1 − s_c, what the household\'s possessions per member leave wanting against its aspiration (MODEL.md A4).'));
  }
  async function pick(id) {
    id = +id;
    const sh = shell.sheet && shell.sheet('topic-family'); if (!sh) return;
    held = { id, family: sample[id] ? sample[id][4] : null, data: null };
    view.selected = null;
    shell.address && shell.address('person:' + id);
    sh.append(el('p', 'note', 'Reading their life…'));
    let d;
    try { d = await life(id); } catch (e) { sh.replaceChildren(el('p', 'claim', e.message)); return; }
    if (!held || held.id !== id) return;
    held.data = d; held.family = d.family.line;
    const keep = sh.querySelector('.x'); sh.replaceChildren(...(keep ? [keep] : []));
    const she = d.sex === 0 ? 'she' : 'he', first = d.name.split(' ')[0];
    sh.append(el('div', 'section-title', `In hand · the ${d.family.surname} family`), el('div', 'title', d.name));
    sh.lastChild.id = 'sheettitle';
    const born = d.founder ? `${first} was one of the founders, born about year ${d.born}` : `${first} was born in year ${d.born}`;
    const now = row.year >= d.first_year && (d.died == null || row.year <= d.died) ? ` In year ${row.year} ${she} is ${row.year - d.born}.` : '';
    const end = d.death ? ` ${she[0].toUpperCase() + she.slice(1)} died ${d.death.cause} in year ${d.death.year}, at ${d.death.age}.` : ' Alive at the end of the run.';
    sh.append(el('p', 'claim', `${born}${d.start ? ` into ${d.start}` : ''}.${now}${end}`));
    sh.append(el('p', null, `${first[0].toUpperCase() + first.slice(1)} is ${d.traits_words}.${d.end ? ` As an adult, ${she} lived in ${d.end}.` : ''}`));
    const acts = el('p'), liftB = el('button', 'pill', 'Lift the island: the roots'), riv = el('button', 'pill', 'Family river'), two = el('button', 'pill', 'Compare with someone');
    liftB.onclick = () => liftIsland(id); riv.onclick = () => openRiver(id);
    two.onclick = () => { second = true; two.textContent = 'Now click a second person'; two.disabled = true; };
    const hi = d.path.year.indexOf(row.year);
    const door = el('button', 'pill', 'Their house this year');
    door.disabled = hi < 0; if (hi < 0) door.title = 'Not alive in this year: move the year.';
    door.onclick = () => { const i = d.path.year.indexOf(row.year); if (i >= 0) openHouse(d.path.hh[i]); };
    houseDoor = { el: door, d };
    acts.append(door, ' ', liftB, ' ', riv, ' ', two); sh.append(acts);
    needsBox = el('div'); sh.append(needsBox); renderNeeds();
    const cv = el('canvas', 'board'); sh.append(el('div', 'section-title', 'Wealth rank and happiness over the life'), cv, el('p', 'note', d.board.note));
    shapes.seriesBoard(cv, () => d.board, { year: () => row.year });
    if (d.founders) sh.append(el('p', null, `Descends from ${d.founders.n} of ${d.founders.of} founders; the largest shares: ` +
      d.founders.top.map(f => `${f.name} ${(f.share * 100).toFixed(1)} %`).join(', ') + '.'));
    if (d.cast.length) sh.append(el('p', 'note', 'On the casting: ' + d.cast.map(c => (cards.find(x => x.id === c) || { chip: c }).chip).join(', ') + '.'));
    const people = (title, list) => {
      if (!list.length) return;
      sh.append(el('div', 'section-title', title));
      for (const p of list) {
        const r = el('button', 'row'), sp = el('span', null, p.name);
        sp.append(el('br'), el('small', null, `${p.born ?? '?'}–${p.died ?? ''} · #${p.id}`)); r.append(sp);
        r.onclick = () => pick(p.id); sh.append(r);
      }
    };
    people('Parents', d.parents); people('Partners', d.partners); people('Children', d.children);
    sh.append(el('div', 'section-title', 'Their life, year by year'));
    for (const [yr, text] of d.events) { const p = el('p'); p.append(el('b', null, String(yr)), ` · ${text}`); sh.append(p); }
    sh.append(el('div', 'section-title', 'The told story'));
    for (const line of d.story) sh.append(el('p', 'note', line));
    const bench = el('button', 'mini', 'Put them on the rules\' bench →');
    bench.onclick = () => shell.go && shell.go('rules', { year: String(row.year) });
    sh.append(el('p', null, ''), bench);
  }

  const familyOf = id => sample[id][3].split(' ').slice(1).join(' ');

  function pegOnce(cv, m) {                                 // drawn once, no loop: the table is rebuilt at every year
    const k = 6; cv.width = 10 * k; cv.height = 12 * k;
    const c = cv.getContext('2d'); c.scale(k, k);
    toy.peg(c, 5, 10.5, { color: toy.happyColor(m.H ?? 0.5), sex: pegSex(m.sex), child: m.age < 16, old: m.age >= 60, k: 1.4 });
  }

  /* ---------------- the inside of a house (Z5): a room, one year of its money ---------------- */
  async function openHouse(hh) {
    const room = shell.walkIn(view.where('home:' + hh), `house:${hh}`);
    const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div'), title = el('div', 'title', 'A house');
    back.onclick = () => shell.back(); tt.append(el('small', null, 'A household\'s year'), title); head.append(back, tt);
    const wait = el('p', 'note', 'Counting the coins…'); room.append(head, wait);
    let d;
    try { d = await shell.api(`runs/${q(run)}/household/${hh}`); } catch (e) { wait.textContent = e.message; return; }
    if (!room.contains(head)) return;                       // another room opened meanwhile
    wait.remove();
    const ys = d.years.map(r => r.year), near = y => d.years.reduce((a, r) => Math.abs(r.year - y) < Math.abs(a.year - y) ? r : a);
    let cur = near(row.year);
    const bar = el('div', 'card benchyear'), yb = el('b'), rw = el('div'), r = el('input');
    r.type = 'range'; r.min = ys[0]; r.max = ys[ys.length - 1]; r.setAttribute('aria-label', 'Year');
    r.oninput = () => shell.setYear(+r.value);
    rw.append(r); bar.append(yb, rw);
    const say = el('p', 'claim'), outside = el('p', 'note'), kids = el('p');
    const money = el('canvas', 'board money'), strip = el('canvas', 'board strip'), lam = el('canvas', 'board');
    const people = el('table', 'plain'), cardP = el('div', 'card'), cardL = el('div', 'card'), grid = el('div', 'roomgrid');
    cardP.append(el('div', 'section-title', 'Who did what'), people, el('p', 'note', 'Effort and care are yearly means: effort from 0 to 1, care in the same units. The wage is what a working day paid, on average. Click a name to open the life.'));
    cardL.append(el('div', 'section-title', 'What a coin was worth'), lam, el('p', 'note', 'λ is the happiness one more coin would have bought the house: high in lean years, low in easy ones.'));
    grid.append(cardP, cardL);
    room.append(bar, outside, say, money, kids, el('p', 'note', d.note), grid, el('div', 'section-title', 'The house over the years'), strip,
      el('p', 'note', 'The lower bar of every year, as shares, in the same colours. Click or drag to move the year.'));
    toy.rider(r);
    shapes.moneyBoard(money, () => ({ came: cur.came, went: cur.went, closed: d.closed }));
    shapes.budgetStrip(strip, () => d.strip, { year: () => cur.year, onPick: y => shell.setYear(y) });
    shapes.seriesBoard(lam, () => d.lam, { year: () => cur.year });
    const show = y => {
      if (!room.contains(head)) { houseRoom = null; return; }
      cur = near(y);
      title.textContent = `The ${cur.family} home`;
      yb.textContent = `Year ${cur.year}`; r.value = cur.year; say.textContent = cur.say;
      outside.textContent = y === cur.year ? '' : `In year ${y} this house ${y < ys[0] ? 'was not founded yet' : 'was gone'}: here is year ${cur.year}, the nearest it lived.`;
      outside.classList.toggle('hide', y === cur.year);
      const minors = cur.members.filter(m => m.age < 18).length;
      kids.textContent = cur.children_cost > 0 ? `The children cost at least ${Math.round(cur.children_cost).toLocaleString('en').replace(/,/g, ' ')} coins this year: what they ate and their school${minors ? '' : ' (none was under 18 any more when the year ended)'}.` : '';
      kids.classList.toggle('hide', !(cur.children_cost > 0));
      const hr = el('tr'); ['Who', 'Effort', 'Care', 'Wage a day'].forEach(x => hr.append(el('th', null, x)));
      people.replaceChildren(hr, ...cur.members.map(m => {
        const tr = el('tr'), td = el('td'), cv = el('canvas', 'housepeg'), b = el('button', 'mini', m.name);
        b.onclick = () => { shell.back(); pick(m.id); };
        td.append(cv, b, el('small', null, ` ${m.age} years old${m.school ? ', at school' : ''}`));
        pegOnce(cv, m);
        const num = (v, k) => el('td', 'n', v == null || (k && !(v > 0)) ? '–' : v.toFixed(2));
        tr.append(td, num(m.effort, true), num(m.care, true), num(m.wage, true)); return tr;
      }));
    };
    houseRoom = { show }; show(row.year);
  }

  /* ---------------- two fates (Z8): a room, both lives aligned by age ---------------- */
  async function openFates(a, b) {
    const room = shell.walkIn(view.where('held'), a != null ? `fates:${a},${b}` : 'fates');
    const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div');
    back.onclick = () => shell.back(); tt.append(el('small', null, 'Two fates'), el('div', 'title', 'Same start, different ends'));
    head.append(back, tt); room.append(head, el('p', 'note', 'Reading both lives…'));
    let d;
    try { d = await shell.api(`runs/${q(run)}/fates${a != null ? `?a=${a}&b=${b}` : ''}`); }
    catch (e) { room.lastChild.textContent = e.message; return; }
    room.lastChild.remove();
    const al = d.alike;
    room.append(el('p', 'claim', al ? (al.yes ? `${d.a.name} and ${d.b.name} started alike: born ${al.birth} years apart, their parents ${Math.round(al.rank * 100)} points of rank apart at age 10, traits ${al.traits} apart.`
      : `${d.a.name} and ${d.b.name} did not start alike (born ${al.birth} years apart, parents ${Math.round(al.rank * 100)} points of rank apart, traits ${al.traits} apart): compared all the same.`)
      : `${d.a.name} and ${d.b.name}: one of them has no rank at age 10 or at ages 35–45, so their starts cannot be compared.`));
    room.append(el('p', null, d.rule));
    const grid = el('div', 'roomgrid');
    for (const [p, side] of [[d.a, 'solid line'], [d.b, 'dashed line']]) {
      const card = el('div', 'card');
      card.append(el('small', null, `the ${side}`), el('div', 'title', p.name),
        el('p', null, `Born ${p.born}${p.died != null ? `, died ${p.died}` : ', alive at the end'} · the ${p.family.surname} family`),
        el('p', null, `Start: parents at rank ${pct(p.start)} at age 10. End: rank ${pct(p.end)} at ages 35–45.`),
        el('p', 'note', `${p.traits_words[0].toUpperCase()}${p.traits_words.slice(1)}.`));
      for (const [yr, text] of p.events.slice(0, 12)) { const e = el('p', 'note'); e.append(el('b', null, String(yr)), ` · ${text}`); card.append(e); }
      const o = el('button', 'mini', 'Open this life'); o.onclick = () => { shell.back(); pick(p.id); }; card.append(o);
      grid.append(card);
    }
    room.append(grid);
    const boards = el('div', 'roomgrid');
    for (const bd of d.boards) {
      const card = el('div', 'card'), cv = el('canvas', 'board'); card.append(cv); boards.append(card);
      shapes.curveBoard(cv, () => bd, { topic: bd.topic, rest: () => Math.max(0, row.year - d.a.born) });
    }
    room.append(el('div', 'section-title', 'Both lives by age'), boards,
      el('p', 'note', `Solid: ${d.a.name}; dashed: ${d.b.name}. Height = the wealth rank of their household that year (left) and their happiness H (right), at the same age.`));
    if (d.pairs.length) {
      room.append(el('div', 'section-title', `The ${d.n_pairs} alike pairs of this run, the widest first`));
      const t = el('table', 'plain'), hr = el('tr'); ['Pair', 'Ends apart'].forEach(x => hr.append(el('th', null, x))); t.append(hr);
      for (const p of d.pairs) {
        const tr = el('tr'), b1 = el('button', 'mini', `${p.names[0]} · ${p.names[1]}`); b1.onclick = () => openFates(p.a, p.b);
        const td = el('td'); td.append(b1); tr.append(td, el('td', 'n', `${Math.round(p.gap * 100)} points`)); t.append(tr);
      }
      room.append(t);
    }
  }

  /* ---------------- the family river (Z3): a room ---------------- */
  async function openRiver(pid, opts = {}) {
    const depth = opts.depth || 3, measure = opts.measure || 'money';
    const room = shell.walkIn(view.where('held'), `river:${pid}`);
    const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div'), title = el('div', 'title', 'The family river');
    back.onclick = () => shell.back(); tt.append(el('small', null, 'A family'), title); head.append(back, tt); room.append(head);
    const sw = el('div', 'switch'), sw2 = el('div', 'switch');
    for (const k of [1, 2, 3, 4]) { const b = el('button', k === depth ? 'on' : null, `${k} generation${k > 1 ? 's' : ''}`); b.onclick = () => openRiver(pid, { depth: k, measure }); sw.append(b); }
    for (const [k, w] of [['money', 'money'], ['wealth', 'money + possessions']]) { const b = el('button', k === measure ? 'on' : null, w); b.onclick = () => openRiver(pid, { depth, measure: k }); sw2.append(b); }
    const say = el('p', 'note', 'Reading the family…'), cv = el('canvas', 'board wide'), side = el('div', 'card');
    room.append(el('p', null, 'In full around the person in hand:'), sw, el('p', null, 'Height = the rank of'), sw2, cv, say, side);
    let d = null, focus = pid;
    shapes.riverBoard(cv, () => d, { focus: () => focus, year: () => row.year,
      onPick: id => { focus = id; card(); }, onPartner: p => openRiver(p.id, { depth, measure }) });
    try { d = await shell.api(`runs/${q(run)}/family/${pid}?depth=${depth}&measure=${measure}`); }
    catch (e) { say.textContent = e.message; return; }
    d.title = `The ${d.family.surname} family: ${d.family.n} people`;
    title.textContent = `The ${d.family.surname} family river`;
    say.textContent = `${d.legend} ${d.note}`;
    function card() {
      const s = d.strands.find(x => x.id === focus) || {};
      side.replaceChildren(el('div', 'section-title', 'In focus'), el('div', 'title', s.name || `#${focus}`),
        el('p', null, `Seen from year ${s.years ? s.years[0] : '?'}${s.died != null ? `, died in year ${s.died}` : ''}. Click a strand to focus on it, a ring to go to the partner's family.`));
      const o = el('button', 'mini', 'Open this life'); o.onclick = () => { shell.back(); pick(focus); }; side.append(o);
    }
    card();
  }

  /* ---------------- lift the island: the roots (roots.js, the other branch of M8) ---------------- */
  async function liftIsland(pid) {
    const m = await import('./roots.js').catch(() => null);
    if (!m || !m.openRoots) {
      const sh = document.getElementById('sheet');
      if (sh) sh.append(el('p', 'note', 'The roots arrive with the other branch of this milestone (roots.js): the island stays down for now.'));
      return;
    }
    shell.closeSheet && shell.closeSheet();
    lifted = { pid };
    while (!view.s) await new Promise(r => requestAnimationFrame(r));   // opened from the address: wait for the first frame
    /* the chapter's own island, drawn by roots.js lifted and shrunk (it scales around (160, 106)) */
    const island = s => {                    // this island is rounder than the roots' plain one: shrink it to the same top half
      const c = s.ctx, hits = [], items = []; c.save(); c.translate(CX, 92); c.scale(0.7, 0.7); c.translate(-CX, -92);
      drawIsland(c, s, hits, items); items.sort((a, b) => a.y - b.y).forEach(it => it.d()); c.restore(); };
    let r;
    try {
      r = await m.openRoots(view.s, { run, pid, year: row.year, api: shell.api,
        sheet: shell.sheet, closeSheet: shell.closeSheet, legend: shell.legend, drawIsland: island,
        onRiver: id => openRiver(id),
        onFocus: (id, year) => { if (year != null && shell.setYear) shell.setYear(year); held = { id: +id, family: sample[id] ? sample[id][4] : null, data: null }; },
        onClose: () => { lifted = null; } });
    } catch (e) {
      lifted = null;
      const sh = shell.sheet && shell.sheet('topic-family');
      if (sh) sh.append(el('div', 'title', 'The roots'), el('p', 'claim', e.message));
      return;
    }
    if (lifted) lifted = r;
  }
  /* roots.js listens to its own keys (← → ↑ S, Esc closes and calls onClose once the island is down) */
  function putDown() { lifted = null; }

  /* ---------------- the notice board: everything here, as a plain list ---------------- */
  view.sheetPart = (sh, o) => {
    if (o.id !== 'board') return;
    sh.append(el('div', 'section-title', 'Show me (casting)'));
    for (const c of cards) {
      const r = el('button', 'row'), sp = el('span', null, c.chip); sp.append(el('br'), el('small', null, c.how)); r.append(sp);
      r.onclick = () => { cast = c; chipRow(); castSheet(c); }; sh.append(r);
    }
    const f = el('button', 'row'), fs = el('span', null, 'Two fates'); fs.append(el('br'), el('small', null, 'The two people who started most alike and ended furthest apart')); f.append(fs);
    f.onclick = () => openFates(); sh.append(f);
    const list = homes().flatMap(h => h[3].map(m => m[0])).sort((a, b) => sample[a][3].localeCompare(sample[b][3]));
    sh.append(el('div', 'section-title', `On the island in year ${row.year} (${list.length})`));
    for (const id of list) {
      const r = el('button', 'row'), sp = el('span', null, sample[id][3]); sp.append(el('br'), el('small', null, `${ageOf(id)} years old · #${id}`)); r.append(sp);
      r.onclick = () => pick(id); sh.append(r);
    }
  };

  /* ---------------- the address: person:<id>, house:<household>, river:<id>, roots:<id>, fates or fates:<a>,<b> ---------------- */
  view.openAddress = open => {
    const [k, v] = (open || '').split(':');
    if (k === 'person' && v) { pick(+v); return true; }
    if (k === 'house' && v) { openHouse(+v); return true; }
    if (k === 'river' && v) { openRiver(+v); return true; }
    if (k === 'roots' && v) { liftIsland(+v); return true; }
    if (k === 'fates') { const [a, b] = (v || '').split(','); openFates(a ? +a : undefined, b ? +b : undefined); return true; }
    return false;
  };

  chipRow();
  return view;
}
