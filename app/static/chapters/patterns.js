/* The pattern search (M21, docs/APP.md 9.14, docs/ANALYSIS.md "The pattern search"): a room of The findings.
 * "What emerged around food?": three pairs to guess, then the links that hold in every world and that no rule contains.
 * The list is on the left, the link you point at on the right: its lines, one per world, the switch "alike in", what the
 * rules say, and "Test it". The server chooses the worlds and does the math.
 * Address: open=patterns:<subject> or patterns:all. */
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const q = v => encodeURIComponent(v ?? ''), signed = v => { const a = Math.abs(v).toFixed(2); return +a ? (v < 0 ? '−' : '+') + a : a; };
const CLS = { emerged: 'ok', tug: 'wait', against: 'no', written: '' };
const POLL_MS = 1000;
const guessed = new Set();                                   // the subjects whose three questions were answered or skipped, until the page is reloaded

/** Fill a room element. id = a subject, or "all". */
export async function patternRoom(room, shell, id) {
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the island'), tt = el('div'), small = el('small', null, 'The pattern search'), title = el('div', 'title');
  back.onclick = shell.back; tt.append(small, title); head.append(back, tt);
  const top = el('div', 'barrow'), body = el('div');
  room.append(head, top, body);
  const here = () => body.isConnected && room.classList.contains('open');

  const d = await load();
  const pick = el('select'), about = [{ id: 'all', title: 'Every subject' }, ...d.subjects];
  pick.setAttribute('aria-label', 'The subject');
  pick.append(...about.map(s => { const o = el('option', null, s.title); o.value = s.id; return o; })); pick.value = id;
  pick.onchange = () => shell.go('findings', { subject: pick.value === 'all' ? '' : pick.value, open: `patterns:${pick.value}` });
  top.append('Subject ', pick);
  title.textContent = d.subject ? `What emerged around ${d.subject.title.toLowerCase()}?` : 'What emerged?';
  if (d.subject) room.classList.add('topic-' + d.subject.topic);
  show(d);

  function load() { return shell.api(`patterns?run=${q(shell.run)}&subject=${id === 'all' ? '' : q(id)}`); }

  function show(d) {
    body.replaceChildren();
    if (d.state === 'few') return few(d);
    if (d.state === 'measuring') return measuring(d);
    if (d.guesses.length && !guessed.has(id)) return guess(d);
    cards(d);
  }

  function few(d) {
    const b = el('button', 'pill on', `Build ${d.need} more`), p = el('p'); p.append(b);
    if (d.need === 3) b.textContent = 'Build three';
    b.onclick = () => shell.go('worlds', { open: `grow:${d.launch.years}:${d.launch.seeds.join(',')}` });
    body.append(el('div', 'section-title', 'More worlds are needed'), el('p', 'claim', d.say), p, el('p', 'note', 'The launch form opens with the rules, the length and the seeds filled in. Nothing starts until you press Build.'));
  }

  function measuring(d) {
    const bar = el('progress'); bar.max = d.total; bar.value = d.done; bar.setAttribute('aria-label', 'Worlds measured');
    body.append(el('div', 'section-title', 'Reading the lives of these worlds'), el('p', 'claim', `${d.done} of ${d.total} worlds measured.`), bar,
      el('p', 'note', 'Each world is measured once. After that this room opens at once.'));
    setTimeout(async () => { if (!here()) return; try { const n = await load(); if (here()) show(n); } catch (e) { body.replaceChildren(el('p', 'warn', e.message)); } }, POLL_MS);
  }

  /* 1. guess before looking */
  function guess(d) {
    const box = el('div'), left = new Set(d.guesses), p = el('p'), go = el('button', 'pill', 'Skip');
    body.append(el('div', 'section-title', 'Guess first'), el('p', null, 'Across a whole life, do these two rise together, move apart, or have no link?'), box, p); p.append(go);
    go.onclick = () => { guessed.add(id); show(d); };
    let right = 0;
    for (const g of d.guesses) {
      const row = el('div', 'evidence'), sw = el('div', 'chips'), say = el('p', 'note');
      row.append(el('div', 'title', g.ask), sw, say); box.append(row);
      for (const a of d.answers) {
        const b = el('button', 'pill', a.label); b.dataset.id = a.id; sw.append(b);
        b.onclick = () => {
          if (!left.delete(g)) return;
          const ok = a.id === g.answer; right += ok;
          b.classList.add('on'); sw.querySelectorAll('button').forEach(x => { x.disabled = true; });
          say.replaceChildren(el('span', 'verdict ' + (ok ? 'ok' : 'no'), ok ? 'right' : 'not here'), ` ${g.say} r = ${g.r.map(signed).join(', ')} in the three worlds.`);
          if (!left.size) { go.className = 'pill on'; go.textContent = `${right} of ${d.guesses.length} right. See what emerged`; }
        };
      }
    }
  }

  /* 2. the links on the left, the chosen one on the right */
  function cards(d) {
    const g = el('div', 'roomgrid'), l = el('div'), r = el('div'), rows = []; g.append(l, r); body.append(g);
    const row = (c, under) => {
      const b = el('button', 'row link' + (under ? ' under' : '')), sp = el('span', null, c.say), n = el('b', null, signed(c.mean));
      if (under) sp.append(el('br'), el('small', null, `through ${c.by.name}`));
      b.append(sp, ...(c.label === 'written' ? [] : [el('span', 'verdict ' + CLS[c.label], c.word)]), n);
      b.onclick = () => { choose(c); if (r.offsetTop > l.offsetTop) r.scrollIntoView({ behavior: 'smooth' }); }; rows.push([b, c]); return b;
    };
    l.append(el('div', 'section-title', 'Links no rule decides'));
    if (d.nothing) l.append(el('p', 'claim', d.nothing));
    for (const c of d.cards) l.append(row(c), ...c.under.map(u => row(u, true)));
    if (d.written.length) {
      const det = el('details', 'group'), sum = el('summary', null, `Links written in the rules (${d.written.length})`);
      det.append(sum, el('p', 'note', 'These hold in every world too, but we put them there.'), ...d.written.map(c => row(c))); l.append(det);
    }
    l.append(el('div', 'section-title', 'How we know'), el('p', 'note', d.say), el('p', 'note', d.note));
    const again = el('button', 'mini', 'Guess again'); again.onclick = () => { guessed.delete(id); show(d); };
    if (d.guesses.length) l.append(again);
    const first = d.cards[0] || d.written[0];
    if (first) choose(first);

    function choose(c) {
      rows.forEach(([b, x]) => { b.classList.toggle('on', x === c); b.setAttribute('aria-pressed', x === c); });
      const cv = el('canvas', 'board'), got = {}, worlds = el('p', 'note'); let alike = '', data = null;
      r.replaceChildren(el('div', 'title', c.say), cv);
      shapes.fifthsBoard(cv, () => data, { topic: d.subject ? d.subject.topic : 'money' });
      const draw = async () => {
        const my = alike;
        try { got[my] = got[my] || await shell.api(`patterns/board?run=${q(shell.run)}&x=${c.x}&y=${c.y}&q=${my}`); } catch (e) { worlds.textContent = e.message; return; }
        if (my !== alike) return;
        data = got[my]; worlds.textContent = `r in each world: ${data.lines.map(x => signed(x.r)).join(', ')}.`;
      };
      if (c.by) {
        const lb = el('label'), i = el('input'), w = el('div', 'barrow'); i.type = 'checkbox'; lb.append(i, ` Compare only people alike in ${c.by.name}`); w.append(lb);
        i.onchange = () => { alike = i.checked ? c.by.q : ''; draw(); }; r.append(w);
      }
      r.append(worlds, el('p', 'note', 'Height: where a group stands, on average, among people born in the same decade, from 0 (the lowest) to 100 (the highest). Grey: each world. Colour: all of them.'), el('div', 'section-title', 'What the rules say'), el('p', null, c.why));
      if (c.rules.length) { const p = el('p'); c.rules.forEach(x => { const b = el('button', 'mini', x.title); b.onclick = () => shell.go('rules', { open: `room:${x.id}` }); p.append(b, ' '); }); r.append(p); }
      if (c.by) r.append(el('div', 'section-title', 'What explains it'), el('p', 'readout', c.by.say));
      c.notes.forEach(n => r.append(el('p', 'note', n)));
      const p = el('p'), t = el('button', 'pill on', 'Test it'); t.onclick = () => shell.go('worlds', { subject: c.test.subject, open: `experiment:${c.test.subject}` }); p.append(t);
      r.append(p, el('p', 'note', `A link is not a cause. "Test it" opens an experiment about ${c.test.title.toLowerCase()}: change one rule and see what follows.`));
      draw();
    }
  }
}
