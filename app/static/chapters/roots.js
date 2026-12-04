/* The family roots under the lifted island (LAYOUT.md §4 "The people", APP.md §9.3, Z1 + Z6, M8).
 *
 *   const roots = await openRoots(stage, ctx)
 *
 * stage: the shell's toy.stage object (s: ctx, W, H, mouse, t, reduced), 320 x 200 logical units.
 * ctx:   {run, pid, year, api(path) -> Promise<json>,
 *         onFocus(pid, year)   the person in focus changed (the year follows them),
 *         onClose()            the island is back down,
 *         sheet?(cls)          a fresh sheet element from the shell (chapterShell().sheet), for the roots' sheet,
 *         closeSheet?(), legend?(text), drawIsland?(s, dt)  the chapter's own island, drawn lifted and shrunk,
 *         onRiver?(pid)        opens the family river (Z3) when the chapter has it}
 * returns {frame(s, dt) -> false once the island is down, hover(s) -> {label, tip, id, kind} | null,
 *          click(s) -> true when used, focus(pid), gene(k | null), close(), pid, year, data,
 *          sheetOpen (set it like a view's: the share of the stage a sheet hides; the roots slide left)}
 *
 * The server lays out everything (app/panels/roots.py): x in -1..1 (a slot's place in a balanced
 * binary tree, mother left) and depth = birth year. This module only scales, draws and animates.
 * God's hand: a pointed face grows and rises, a pointed bundle gets a ring (A); click anyone or any
 * bundle to take them in hand: the roots regrow around them (pattern: the hand picks one). Idle: the
 * island bobs, the hair roots sway. Keys: ← father, → mother, ↑ first child, S spouse, Esc puts it down. */
import * as toy from '../lib/toy.js';

const CX = 160, TOP = 44, BOT = 194, FY = 84, KY = 67, HT = 96, HB = 52;     // earth block and the person in hand
const WIDTH = [2.8, 2.4, 1.8, 1.3, 0.8], RAD = [4.2, 3, 2.6, 2.1];
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const first = name => String(name).split(' ')[0];
const yr = v => v == null ? '?' : String(Math.round(v));
const pct = v => (v * 100).toFixed(v < 0.1 ? 1 : 0) + ' %';
const half = y => HT + (HB - HT) * clamp((y - TOP) / (BOT - TOP));

/** "mother's father" from a slot (g, s): s read as g bits, first step = most significant bit. */
export function relation(g, s) {
  const w = [];
  for (let i = g - 1; i >= 0; i--) w.push((s >> i) & 1 ? 'father' : 'mother');
  return w.length ? w.join("'s ") : 'in hand';
}

export async function openRoots(stage, ctx) {
  const t = toy.tokens();
  let data = null, thread = null, gene = null, pid = +ctx.pid, year = ctx.year;
  let under = 0, target = 1, grow = 0, hits = [], hover = null, closing = false, closed = false, token = 0, shift = 0, tgrow = 0;
  const self = { sheetOpen: 0 };                             // share of the stage hidden by a sheet (set by the caller, as for a view)
  const lifts = new Map();                                    // id -> spring of a pointed face

  /* ---------------- data ---------------- */
  async function load(id) {
    const mine = ++token;
    const d = await ctx.api(`runs/${encodeURIComponent(ctx.run)}/roots/${id}`);
    if (mine !== token) return;
    data = d; pid = d.person.id; grow = stage.reduced ? 60 : 0; thread = null;
    const ys = d.person.years;                                // the year follows the person in hand
    if (ys && year != null && year !== '') year = Math.max(ys[0], Math.min(ys[1], +year));
    else if (ys) year = Math.min(ys[1], Math.round(d.person.birth ?? ys[0]) + 40);
    if (gene) await loadThread();
    sheet();
    ctx.onFocus && ctx.onFocus(pid, year);
  }
  async function loadThread() {
    if (!gene || !data) { thread = null; return; }
    const mine = token, th = await ctx.api(`runs/${encodeURIComponent(ctx.run)}/thread/${pid}?gene=${encodeURIComponent(gene)}`);
    if (mine === token) { thread = th; tgrow = stage.reduced ? 60 : 0; }
  }

  /* ---------------- the layout, scaled to the stage ---------------- */
  function scale() {
    const d = data.depth, span = Math.max(20, d.top - d.bottom), k = Math.min(0.9, (BOT - 10 - FY) / span);
    const Y = b => FY + (d.top - (b ?? d.top)) * k;
    const X = (x, y) => CX + x * (half(y) - 10);
    const pos = new Map([[pid, { x: CX, y: FY }]]);
    for (const f of data.faces) { const y = Y(f.birth); pos.set(f.id, { x: X(f.x, y), y }); }
    for (const b of data.bundles) { const y = Y(b.birth); if (!pos.has(b.b)) pos.set(b.b, { x: X(b.x, y), y }); }
    return { Y, X, pos };
  }

  /* ---------------- the sheet ---------------- */
  function sheet() {
    if (!ctx.sheet || !data) return;
    const sh = ctx.sheet('topic-family'), p = data.person;
    sh.append(el('div', 'section-title', 'In hand · the roots of a family'), el('div', 'title', p.name));
    sh.lastChild.id = 'sheettitle';
    sh.append(el('p', 'claim', data.sentence));
    const born = p.founder ? 'One of the founders' : `Born in year ${yr(p.birth)}`;
    const kids = data.children.length + data.more;
    sh.append(el('p', null, `${born}${p.death != null ? `, died in year ${yr(p.death)}` : ', alive at the end of the run'}. ` +
      (kids ? `${kids} ${kids > 1 ? 'children' : 'child'}, standing on the edge of the island${data.more ? ` (${data.more} folded into +${data.more})` : ''}.` : 'No children.')));
    if (data.founders.n) {
      sh.append(el('div', 'section-title', `Descends from ${data.founders.n.toLocaleString('en')} of ${data.founders.of.toLocaleString('en')} founders`));
      sh.append(el('p', null, 'The largest expected shares of their genes (each parent passes on half):'));
      for (const f of data.founders.top) {
        const r = el('button', 'row'), sp = el('span', null, f.name); r.append(sp, el('b', null, pct(f.share)));
        r.onclick = () => focus(f.id); sh.append(r);
      }
    }
    const st = el('div', 'stats');
    for (const [k, v] of [['Distinct ancestors', data.ancestors.toLocaleString('en')],
      ['In the bundles', `${data.in_bundles.toLocaleString('en')} people`]]) { const s = el('div', 'stat'); s.append(el('small', null, k), el('b', null, v)); st.append(s); }
    sh.append(st);
    if (data.bundles.length) sh.append(el('p', 'note', `Counted bundle by bundle they make ${data.bundle_sum.toLocaleString('en')}: a line that folds back on itself (cousins marrying) puts the same people in several bundles.`));
    sh.append(el('div', 'readout', legendText()));
    if (data.genes.length) {
      sh.append(el('div', 'section-title', 'Follow a gene'));
      const chips = el('div', 'chips');
      for (const g of [{ id: null, label: 'none' }, ...data.genes]) {
        const b = el('button', 'chip' + (gene === g.id ? ' on' : '')); if (g.id) b.append(el('i', 'topic-genes'));
        b.append(g.label); b.onclick = () => setGene(g.id); chips.append(b);
      }
      sh.append(chips, el('p', null, thread ? thread.say : 'Choose a gene: one thread lights up from this person down to where their copy entered the story, with a knot where it mutated.'));
    }
    sh.append(el('div', 'section-title', 'Move'), el('p', null, 'Click anyone or any bundle to take them in hand. Keys: ← father, → mother, ↑ first child, S spouse, Esc puts the island down.'));
    const row = el('p'), down = el('button', 'pill', 'Put the island down'); down.onclick = close; row.append(down);
    if (ctx.onRiver) { const r = el('button', 'mini', 'Family river'); r.onclick = () => ctx.onRiver(pid); row.append(' ', r); }
    sh.append(row);
  }
  function legendText() {
    return `How to read the roots: deeper is older, the lines in the soil are ${data.soil_years} years apart (depth is the birth year). ` +
      'A root has the colour of that ancestor\'s family line, so a marriage is a root of another colour joining. ' +
      'Thick roots with a face are the last three generations; each great-great-grandparent starts one bundle of hair roots holding everyone behind them, its thickness growing like √(people in it). A seed marks a founder.';
  }

  /* ---------------- drawing ---------------- */
  function frame(s, dt) {
    const c = s.ctx;
    under = s.reduced ? target : toy.lerp(under, target, clamp(dt * 5));
    if (closing && under < 0.01) { if (!closed) { closed = true; ctx.onClose && ctx.onClose(); } return false; }
    if (data) { grow = s.reduced ? 60 : Math.min(60, grow + dt * 2.4); tgrow = s.reduced ? 60 : Math.min(60, tgrow + dt * 4); }
    toy.sea(c, s.W, s.H, s.t);
    shift = s.reduced ? -self.sheetOpen * s.W / 2 : toy.lerp(shift, -self.sheetOpen * s.W / 2, clamp(dt * 6));
    c.save(); c.translate(shift, 0);
    hits = [];
    if (data && under > 0.02) underworld(s, under);
    const sc = 1 - 0.4 * under, bob = toy.bob(s.t, 0, 0.4);
    c.save(); c.translate(CX, toy.lerp(106, 26, under) + bob); c.scale(sc, sc); c.translate(-CX, -106);
    if (ctx.drawIsland) ctx.drawIsland(s, dt); else toy.island(c, CX, 106, 140, { side: 8 });
    c.restore();
    if (data && under > 0.5) edge(s, under);
    c.restore();
    return true;
  }

  function underworld(s, u) {
    const c = s.ctx, a = clamp((u - 0.3) / 0.5), { Y, X, pos } = scale();
    const depth = data.bundles.length ? data.bundles[0].slots[0][0] - 1 : data.faces.reduce((m, f) => Math.max(m, f.g), 0);
    toy.earthBlock(c, CX, TOP, BOT, { a: clamp(u * 1.6), lines: data.soil.map(y => ({ y: Y(y), text: `year ${y}` })) });
    const onThread = new Set(thread ? [pid, ...thread.steps.map(st => st.id)] : []);
    const dim = id => (gene && thread && !onThread.has(id) ? 0.45 : 1);
    c.save(); c.globalAlpha = a;
    c.strokeStyle = toy.famColor(data.person.colour); c.lineWidth = 2.8; c.lineCap = 'round';      // the trunk root
    c.beginPath(); c.moveTo(CX, 70); c.lineTo(CX, FY); c.stroke();
    // the roots, one generation at a time
    for (const l of data.links) {
      const p0 = pos.get(l.child), p1 = pos.get(l.parent); if (!p0 || !p1) continue;
      const g = clamp(grow - l.g + 1); if (!g) continue;
      c.globalAlpha = a * dim(l.parent);
      toy.root(c, p0.x, p0.y, p1.x, p1.y, toy.famColor(l.colour), { width: WIDTH[Math.min(4, l.g)] + (hover && hover.id === l.parent ? 0.8 : 0), grow: g });
    }
    // the hair-root bundles: everyone behind a great-great-grandparent
    for (const [i, b] of data.bundles.entries()) {
      const p = pos.get(b.b), gb = clamp(grow - depth - 1.2); if (!p || !gb) continue;
      const hot = hover && hover.kind === 'bundle' && hover.id === b.b;
      c.globalAlpha = a * dim(b.b);
      const w = toy.hairBundle(c, p.x, p.y, Math.max(p.y + 6, Y(b.oldest)), b.n, toy.famColor(b.colour), { grow: gb, t: s.t, phase: i, hot });
      hits.push({ kind: 'bundle', id: b.b, x: p.x, y: (p.y + Y(b.oldest)) / 2, rx: w + 3, ry: Math.max(5, (Y(b.oldest) - p.y) / 2 + 2),
        label: `${b.n.toLocaleString('en')} people behind ${first(b.name)}`,
        tip: `${b.name}, born in year ${yr(b.birth)}, and every ancestor behind them, back to year ${yr(b.oldest)} (${b.founders} founders)<br>${relation(b.slots[0][0], b.slots[0][1])}<br>click to take ${first(b.name)} in hand` });
    }
    // the gene's thread
    if (thread && thread.steps.length) {
      c.globalAlpha = a; let p0 = pos.get(pid), inBundle = null, xb = 0;
      for (const st of thread.steps) {
        let p1 = pos.get(st.id);
        if (st.g === depth + 1) { inBundle = p1; xb = st.x; }
        if (!p1 || st.g > depth + 1) {   // inside a bundle: the slot's x keeps halving around the bundle's; depth = birth year
          const y = Y(st.year), x = inBundle ? inBundle.x + (st.x - xb) * 2 ** (depth + 1) * 5 : X(st.x, y);
          p1 = { x, y };
        }
        const g = Math.min(clamp(grow - st.g + 1), clamp(tgrow - st.g + 1)); if (!g) break;
        toy.geneThread(c, p0.x, p0.y, p1.x, p1.y, { grow: g, width: st.g > depth ? 0.9 : 1.4 });
        if (st.knot && g >= 1) toy.knot(c, (p0.x + p1.x) / 2, (p0.y + p1.y) / 2, 1);
        p0 = p1;
      }
      if (tgrow > thread.steps.length) {
        const last = thread.steps[thread.steps.length - 1];
        if (thread.end === 'founder') toy.founderSeed(c, p0.x, p0.y + 2, 0.9);
        toy.label(c, `${first(last.name)} · ${thread.end === 'founder' ? 'a founder' : 'never seen'}`, p0.x + 3, p0.y + 9, { size: 3.6, weight: 600, color: t.card });
      }
    }
    // the faces of the last generations
    for (const f of data.faces) {
      const p = pos.get(f.id); if (grow < f.g + 0.4) continue;
      const hot = hover && hover.kind === 'face' && hover.id === f.id;
      const sp = lifts.get(f.id) || toy.spring(0); lifts.set(f.id, sp); sp.target = hot ? 1 : 0; sp.step(1 / 60);
      const r = RAD[f.g] + sp.v * 0.9;
      c.globalAlpha = a * dim(f.id);
      toy.medal(c, p.x, p.y - sp.v, r, toy.famColor(f.colour), { dead: f.death != null });
      if (f.founder) toy.founderSeed(c, p.x, p.y + r + 1, 0.8);
      if (f.g <= 2) toy.label(c, first(f.name), p.x, p.y + r + (f.founder ? 8 : 4.6), { size: 3.8, weight: 500, color: t.card, align: 'center' });
      const rel = f.slots.map(([g, s]) => relation(g, s)).join(' and ');
      hits.push({ kind: 'face', id: f.id, x: p.x, y: p.y, r: f.g <= 2 ? 6 : 4.5, label: f.name,
        tip: `${f.founder ? 'a founder' : 'born in year ' + yr(f.birth)}${f.death != null ? ', died in year ' + yr(f.death) : ''}<br>${rel}${f.slots.length > 1 ? ' (the line folds: drawn once)' : ''}<br>click to take in hand` });
    }
    c.globalAlpha = a;
    const p = data.person;
    toy.medal(c, CX, FY, RAD[0], toy.famColor(p.colour), { dead: p.death != null });
    if (p.founder) toy.founderSeed(c, CX, FY + RAD[0] + 1, 1);
    toy.label(c, first(p.name), CX + 7, FY + 2, { size: 5, weight: 600, color: t.card });
    c.restore();
  }

  /* the children stand on the edge of the island */
  function edge(s, u) {
    const c = s.ctx, ks = data.children, n = ks.length, gap = n > 6 ? 19 : 24, a = clamp((u - 0.5) * 2);
    c.save(); c.globalAlpha = a;
    ks.forEach((k, i) => {
      const kx = CX + (i - (n - 1) / 2) * gap, hot = hover && hover.kind === 'child' && hover.id === k.id, l = hot ? toy.hop(s.t, i, 1.2) : 0;
      c.strokeStyle = toy.famColor(k.colour); c.lineWidth = 1.2; c.lineCap = 'round';
      c.beginPath(); c.moveTo(CX, 80); c.quadraticCurveTo(kx, 78, kx, KY); c.stroke();
      toy.peg(c, kx, KY, { fam: k.colour, sex: k.sex === 'f' ? 1 : 0, old: k.death != null, k: 1.7, lift: l });
      toy.label(c, first(k.name) + (k.kids ? ` +${k.kids}` : ''), kx, KY - 13 - l, { size: 3.8, weight: 600, color: t.ink, align: 'center' });
      hits.push({ kind: 'child', id: k.id, x: kx, y: KY - 5, r: 7, label: k.name,
        tip: `child, born in year ${yr(k.birth)}${k.kids ? ` · ${k.kids} ${k.kids > 1 ? 'children' : 'child'}` : ''}<br>click to take in hand` });
    });
    if (data.more) toy.moreTag(c, CX + ((n - 1) / 2 + 0.8) * gap, KY - 2, data.more);
    c.restore();
  }

  /* ---------------- the hand ---------------- */
  function hoverAt(s) {
    const m = s.mouse && { x: s.mouse.x - shift, y: s.mouse.y }; if (!m || !data || under < 0.6) { hover = null; return null; }
    hover = null;
    for (const h of hits) {
      const inside = h.kind === 'bundle' ? toy.inEllipse(m, h.x, h.y, h.rx, h.ry) : Math.hypot(m.x - h.x, m.y - h.y) < h.r;
      if (inside && (!hover || hover.kind === 'bundle')) hover = h;
    }
    return hover ? { label: hover.label, tip: hover.tip, id: hover.id, kind: hover.kind } : null;
  }
  function click(s) { const h = hoverAt(s); if (!h) return false; focus(h.id); return true; }
  function focus(id) { if (id == null || id < 0) return; load(id).catch(err); }
  function err(e) { if (ctx.sheet) { const sh = ctx.sheet(''); sh.append(el('div', 'title', 'The roots'), el('p', 'claim', e.message)); } }
  async function setGene(k) { gene = k; await loadThread().catch(err); sheet(); }
  function close() {
    if (closing) return; closing = true; target = 0; token++;
    removeEventListener('keydown', onKey, true);
    ctx.closeSheet && ctx.closeSheet();
    if (stage.reduced) { closed = true; ctx.onClose && ctx.onClose(); }
  }
  function onKey(e) {
    if (closing || !data || e.target.closest && e.target.closest('input, textarea, select')) return;
    const p = data.person, go = id => { if (id != null && id >= 0) { e.preventDefault(); focus(id); } };
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); }
    else if (e.key === 'ArrowLeft') go(p.father);
    else if (e.key === 'ArrowRight') go(p.mother);
    else if (e.key === 'ArrowUp') go(p.first_child);
    else if (e.key === 's' || e.key === 'S') go(p.partner);
  }
  addEventListener('keydown', onKey, true);

  await load(pid);
  ctx.legend && ctx.legend(legendText().replace('How to read the roots: ', ''));
  Object.assign(self, { frame, hover: hoverAt, click, focus, close, gene: k => setGene(k) });
  return Object.defineProperties(self, { pid: { get: () => pid }, data: { get: () => data }, year: { get: () => year } });
}
