/* Twin worlds (G3, docs/ANALYSIS.md "Twin worlds", docs/APP.md §9.8): the room inside the mirror of The next bet.
 * One founder's two lives on the mirror board, then what all the pairs say. The server finds the pairs and does the math. */
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const signed = v => v == null ? '–' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${shapes.number(Math.abs(v))}`;

export async function twinsRoom(roomEl, shell, set = null) {
  roomEl.classList.add('topic-family');
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div'), title = el('div', 'title', 'Twin worlds');
  back.onclick = shell.back;
  tt.append(el('small', null, 'The next bet · the mirror'), title); head.append(back, tt); roomEl.append(head);
  const claim = el('p', 'claim', 'Opening the two worlds…'), bar = el('div', 'barrow'), cv = el('canvas', 'board wide'), told = el('p'), grid = el('div', 'roomgrid');
  const measure = el('div', 'switch'), pickSet = el('select'), pickSeed = el('select'), find = el('input'), names = el('datalist'), other = el('button', 'mini', 'Another founder'), again = el('button', 'mini', 'Live again');
  pickSet.setAttribute('aria-label', 'The changed rule'); pickSeed.setAttribute('aria-label', 'The pair (seed)');
  names.id = 'twin-names'; find.setAttribute('list', names.id); find.type = 'search'; find.placeholder = 'Find a founder'; find.setAttribute('aria-label', 'Find a founder');
  bar.append(measure, pickSet, pickSeed, find, names, other, again);
  const left = el('div'), right = el('div'), one = el('div'), tabs = el('div', 'switch'); grid.append(left, right);
  one.append(bar, cv, told); roomEl.append(claim, tabs, one, grid);
  const views = [['One life', one], ['All the lives', grid]];                  // a life, or what all the pairs say
  const look = k => { views.forEach(([, e], i) => e.classList.toggle('hide', i !== k)); [...tabs.children].forEach((b, i) => b.classList.toggle('on', i === k)); };
  tabs.append(...views.map(([name], i) => { const b = el('button', null, name); b.onclick = () => look(i); return b; }));
  look(0);

  let d = null, m = 'wealth', p = 1, asked = 0, drawn = false;
  const M = () => d.measures.find(x => x.id === m);
  shapes.mirrorBoard(cv, () => {
    if (!d) return null;
    if (p < 1) p = Math.min(1, p + 1 / 480);                                   // about eight seconds for the whole story
    const l = d.life;
    return { years: d.years, title: `${l.name}: ${M().unit}`, topic: M().topic, parts: l.parts, p,
      lives: l.lives.map((x, i) => ({ label: i ? d.labels.twin : d.labels.base, t: x.t, y: x[m], events: x.events })) };
  });

  async function load(q) {
    const mine = ++asked, s = new URLSearchParams(Object.entries(q).filter(([, v]) => v != null));
    try { const got = await shell.api(`twins?${s}`); if (mine !== asked) return; d = got; } catch (e) { if (mine === asked) claim.textContent = e.message; return; }
    p = still() ? 1 : 0;
    draw();
  }
  const here = more => load({ set: d.set, seed: d.seed, ...more });
  pickSet.onchange = () => load({ set: pickSet.value });
  pickSeed.onchange = () => here({ seed: pickSeed.value, founder: d.life.id });
  other.onclick = () => { if (!d) return; const a = d.founders.filter(f => f.n >= 4 && f.id !== d.life.id); if (a.length) here({ founder: a[Math.floor(Math.random() * a.length)].id }); };
  again.onclick = () => { p = still() ? 1 : 0; };
  find.onchange = () => { const f = d && d.founders.find(x => x.name === find.value); if (f) { find.value = ''; here({ founder: f.id }); } };

  function draw() {
    const l = d.life, n = d.founders.length, same = d.founders.filter(f => f.parts == null).length;
    claim.textContent = `The same ${n} founders, the same dice, one rule changed: ${d.labels.base} above the line, ${d.labels.twin} below.`;
    measure.replaceChildren(...d.measures.map(x => { const b = el('button', x.id === m ? 'on' : null, x.label); b.onclick = () => { m = x.id; draw(); }; return b; }));
    const options = (sel, list, now, say) => sel.replaceChildren(...list.map(v => { const o = el('option', null, say(v)); o.value = v; o.selected = v === now; return o; }));
    options(pickSet, d.sets, d.set, v => v); options(pickSeed, d.seeds, d.seed, v => `Pair of seed ${v}`);
    names.replaceChildren(...d.founders.filter(f => f.n).map(f => { const o = el('option'); o.value = f.name; return o; }));
    const start = l.age == null ? '' : `, ${l.age} years old in year 0`, first = l.lives.flatMap((x, i) => x.events.filter(e => e.alone && e.t === l.parts).map(e => `${e.text}: only ${i ? 'below' : 'above'} the line`))[0];
    told.textContent = `${l.name}${start}. ` + (l.parts == null ? 'The two lives hold the same marriages, births and death.' : `The two lives part in year ${Math.floor(l.parts)}: ${l.name.split(' ')[0]} ${first}.`);
    if (drawn && drawn === `${d.set}`) return;
    drawn = d.set;
    const part = el('canvas', 'board'), tw = d.part.twin, st = d.part.stranger;
    left.replaceChildren(el('div', 'section-title', `All ${tw.n} pairs: lives that have not parted yet`), part,
      el('p', 'note', `Share of the ${n} founders whose two lives hold the same marriages, births and death so far. Line: twins, with one sd over the seeds.`
        + (st ? ' Dashed: the same founders with other dice (luck alone).' : '') + ' Money and happiness differ a little from the first day.'));
    shapes.curveBoard(part, () => ({ x: d.part.x, xint: true, ymax: 1, xlabel: 'year', ylabel: 'Share of founders, lives not parted', band: { lo: d.part.twin.lo, hi: d.part.twin.hi },
      series: [{ label: 'twins', y: d.part.twin.mean, role: 'main' }, ...(d.part.stranger ? [{ label: 'strangers: same founders, other dice', y: d.part.stranger.mean, role: 'other' }] : [])] }), { topic: 'family', rest: () => 20 });
    const t = el('table', 'plain'), hr = el('tr');
    ['Mean over the run', 'What the rule did', '± sd, twins', '± sd, strangers'].forEach(x => hr.append(el('th', null, x))); t.append(hr);
    for (const e of d.effects) { const tr = el('tr'); [e.label, signed(e.mean), e.sd == null ? '–' : shapes.number(e.sd), e.sd_strangers == null ? '–' : shapes.number(e.sd_strangers)].forEach((x, i) => tr.append(el('td', i ? 'n' : null, x))); t.append(tr); }
    right.replaceChildren(el('div', 'section-title', `What ${d.labels.twin} did, pair by pair`), t,
      el('p', 'note', `The difference between the two worlds of a pair, then its mean and spread over ${tw.n} seeds. A smaller spread with twins means fewer seeds are needed; `
        + `with ${tw.n} seeds the spreads themselves are rough. A baby's twin has the same mother and the same dice, and may have another father.`));
  }
  await load({ set });
}
