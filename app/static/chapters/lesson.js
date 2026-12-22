/* A subject's lesson (M18, docs/APP.md 9.12, MODEL.md C9): a room of The rules, five steps, one at a time:
 * look, build the rule, guess then try, work it out, check it in the world. Drawn from GET /api/lessons/<id>
 * alone, so every lesson looks the same; no equation is computed here. The step is kept in the address
 * (open=lesson:food:3). "Words only" writes the rule and its working without symbols. */
import * as toy from '../lib/toy.js';
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const math = (box, tex) => { try { window.katex.render(tex, box, { throwOnError: false, trust: true, strict: false }); } catch { box.textContent = tex; } };
const STEPS = ['Look', 'Build the rule', 'Guess, then try', 'Work it out', 'Check it in the world'];
const WORDS = 'lifesim.words';

/** Fill a room element with a lesson. shell = the shell's chapterShell(); step = 1 to 5. */
export async function lessonRoom(room, shell, id, step = 1) {
  const run = encodeURIComponent(shell.run || ''), d = await shell.api(`lessons/${id}?run=${run}&year=${shell.year ?? ''}`);
  room.classList.add('topic-' + d.topic);
  let words = localStorage.getItem(WORDS) === '1', checked = null;
  const seen = { build: 0, lines: d.derivations.map(() => 1), tries: d.tries.map(q => ({ guess: q.guess.value, open: false, values: Object.fromEntries(q.sliders.map(s => [s.key, s.value])) })), q: 0, k: 0 };

  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the meadow'), tt = el('div'), body = el('div');
  back.onclick = shell.back;
  tt.append(el('small', null, `A lesson · ${d.title}`), el('div', 'title', d.question)); head.append(back, tt);
  const steps = el('div', 'switch'), foot = el('div', 'inhead'), prev = el('button', 'pill'), next = el('button', 'pill on');
  steps.setAttribute('aria-label', 'The five steps');
  STEPS.forEach((s, i) => { const b = el('button', null, `${i + 1} · ${s}`); b.onclick = () => show(i + 1); steps.append(b); });
  const top = el('div', 'inhead'); top.append(steps);
  foot.append(prev, next); room.append(head, top, body, foot);

  const DRAW = [look, build, guess, work, check];
  function show(n) {
    step = Math.max(1, Math.min(STEPS.length, n || 1));
    steps.querySelectorAll('button').forEach((b, i) => { b.classList.toggle('on', i === step - 1); b.setAttribute('aria-current', i === step - 1 ? 'step' : 'false'); });
    body.replaceChildren(); DRAW[step - 1]();
    prev.classList.toggle('hide', step === 1); next.classList.toggle('hide', step === STEPS.length);
    prev.textContent = `← ${STEPS[step - 2] || ''}`; next.textContent = `${STEPS[step] || ''} →`;
    shell.address(`lesson:${id}:${step}`); room.scrollTop = 0;
  }
  prev.onclick = () => show(step - 1); next.onclick = () => show(step + 1);

  const grid = () => { const g = el('div', 'roomgrid'), l = el('div'), r = el('div'); g.append(l, r); body.append(g); return [l, r]; };
  const chooser = (names, at, pick) => { const sw = el('div', 'switch'); names.forEach((t, i) => { const b = el('button', i === at ? 'on' : null, t); b.onclick = () => pick(i); sw.append(b); }); return sw; };
  const ready = on => next.classList.toggle('on', on);       // the way on lights up once the step is done; it is always open
  const bar = (...x) => { const h = el('div', 'inhead'); h.append(...x); body.append(h); };
  const redraw = () => { body.replaceChildren(); DRAW[step - 1](); };
  const wordsSwitch = () => chooser(['Symbols', 'Words only'], words ? 1 : 0, i => { words = !!i; localStorage.setItem(WORDS, words ? '1' : '0'); redraw(); });

  /* 1. an everyday sentence, and something that happened in this world */
  function look() {
    ready(true);
    const [l, r] = grid(), cv = el('canvas', 'board');
    l.append(el('div', 'section-title', 'What happens'), el('p', 'claim', d.look.claim), el('p', 'readout', d.look.say));
    r.append(cv); shapes.curveBoard(cv, () => d.look.board, { topic: d.topic, waiting: 'nothing to draw yet' });
  }

  /* 2. the rule, one term at a time; the new term is underlined and the teacher walks to it when pointed at */
  function build() {
    const all = d.build.flatMap((p, k) => p.steps.map(s => ({ ...s, part: k }))), at = all[seen.build], part = d.build[at.part];
    const [l, r] = grid(), bb = el('div', 'bb'), eq = el('div');
    if (words) eq.textContent = at.words; else math(eq, at.tex);
    eq.querySelectorAll('[data-t]').forEach(e => e.classList.add('term'));
    bb.append(eq); l.append(el('div', 'section-title', part.title), bb); toy.blackboardTeacher(bb);
    const p = el('p'), more = el('button', 'pill on', 'Next term'), less = el('button', 'pill', 'Back one');
    const last = seen.build === all.length - 1; ready(last);
    more.classList.toggle('hide', last); less.classList.toggle('hide', seen.build === 0);
    if (!last && all[seen.build + 1].part !== at.part) more.textContent = 'The next rule';
    more.onclick = () => { seen.build++; redraw(); }; less.onclick = () => { seen.build--; redraw(); };
    p.append(less, ' ', more, ' ', wordsSwitch()); l.append(p);
    r.append(el('div', 'section-title', 'In words'), ...part.steps.slice(0, seen.build - all.findIndex(s => s.part === at.part) + 1)
      .map((s, i, a) => el('p', i === a.length - 1 ? 'readout' : 'claim', s.say)));
    if (last || all[seen.build + 1].part !== at.part) {
      const open = el('button', 'mini', 'Open this rule on the meadow'); open.onclick = () => shell.room(part.rule); r.append(open);
    }
  }

  /* 3. a guess first; then the model's curve with both, and sliders to move it */
  function guess() {
    const q = d.tries[seen.q], mine = seen.tries[seen.q]; ready(mine.open);
    bar(chooser(d.tries.map((_, i) => `Question ${i + 1}`), seen.q, i => { seen.q = i; redraw(); }));
    const [l, r] = grid(), cv = el('canvas', 'board'), say = el('p', 'readout hide'), g = el('input'), val = el('b'), lab = el('label', null, 'Your guess: ');
    const by = q.guess.step || 1, unit = v => `${(by < 1 ? +v.toFixed(2) : Math.round(v)).toLocaleString('en')} ${q.guess.unit}`;
    g.type = 'range'; g.min = q.guess.lo; g.max = q.guess.hi; g.step = by; g.value = mine.guess; val.textContent = unit(mine.guess); lab.append(val, g);
    const knobs = el('div', 'knobs'), tell = el('button', 'pill on', 'Show me'), after = el('div', mine.open ? null : 'hide');
    knobs.append(lab); const p = el('p'); p.append(tell);
    l.append(el('p', 'claim', q.ask), knobs, p, say, after); r.append(cv);
    let board = null, asked = 0, timer = null, wait = 'your guess first';
    shapes.curveBoard(cv, () => board, { topic: d.topic, waiting: () => wait });
    const ask = async () => {
      const my = ++asked, u = new URLSearchParams({ run: shell.run || '', guess: mine.guess, ...mine.values });
      try {
        const a = await shell.api(`lessons/${id}/try/${seen.q}?${u}`); if (my !== asked) return;
        board = a.board; say.textContent = a.say; say.classList.remove('hide'); after.classList.remove('hide'); tell.classList.add('hide'); mine.open = true; ready(true);
      } catch (e) { if (my === asked) { wait = 'no answer'; say.textContent = e.message; say.classList.remove('hide'); } }
    };
    const soon = () => { clearTimeout(timer); timer = setTimeout(ask, 120); };
    g.oninput = () => { mine.guess = +g.value; val.textContent = unit(mine.guess); if (mine.open) soon(); };
    tell.onclick = ask;
    after.append(el('div', 'section-title', 'Now move it'));
    const row = el('div', 'knobs');
    for (const s of q.sliders) {
      const i = el('input'), b = el('b'), text = v => s.percent ? `${Math.round(100 * v)} %` : String(+v.toFixed(2)), lb = el('label', null, `${s.label}: `);
      i.type = 'range'; i.min = s.lo; i.max = s.hi; i.step = s.step; i.value = mine.values[s.key]; b.textContent = text(+i.value);
      i.oninput = () => { mine.values[s.key] = +i.value; b.textContent = text(+i.value); soon(); };
      lb.append(b, i); row.append(lb);
    }
    after.append(row);
    if (seen.q < d.tries.length - 1) { const n = el('button', 'mini', 'The next question'); n.onclick = () => { seen.q++; redraw(); }; after.append(n); }
    if (mine.open) ask();
  }

  /* 4. the working, one line per press */
  function work() {
    const v = d.derivations[seen.k], n = seen.lines[seen.k];
    bar(chooser(d.derivations.map((_, i) => `Question ${i + 1}`), seen.k, i => { seen.k = i; redraw(); }), wordsSwitch());
    const bb = el('div', 'bb worked' + (words ? ' words' : ''));
    for (const x of v.lines.slice(0, n)) { const line = el('div', 'line'), eq = el('span'); line.append(el('p', null, x.say)); if (!words) { math(eq, x.tex); line.append(eq); } bb.append(line); }
    body.append(el('div', 'section-title', v.title), bb);
    const p = el('p'), more = el('button', 'pill on', 'Next line'), whole = el('button', 'mini', n < v.lines.length ? 'All the lines' : 'From the first line');
    more.classList.toggle('hide', n >= v.lines.length); ready(n >= v.lines.length); more.onclick = () => { seen.lines[seen.k]++; redraw(); };
    whole.onclick = () => { seen.lines[seen.k] = n < v.lines.length ? v.lines.length : 1; redraw(); };
    p.append(more, ' ', whole); body.append(p, el('p', 'note', `From ${d.source}. Each result is tested against the model's own code.`));
  }

  /* 5. the result against what the runs of this world did, then what to do next */
  function check() {
    const [l, r] = grid(), cv = el('canvas', 'board'), say = el('p', 'claim', 'Reading the runs of this world…'), note = el('p', 'note');
    let board = null, wait = 'reading the runs…';
    l.append(el('div', 'section-title', 'Does it hold here?'), say, note); r.append(cv);
    shapes.curveBoard(cv, () => board, { topic: d.topic, waiting: () => wait });
    checked = checked || shell.api(`lessons/${id}/check?run=${run}`);
    checked.then(c => { board = c.board; say.textContent = c.say; note.textContent = c.note; }).catch(e => { checked = null; wait = 'nothing to draw'; say.textContent = e.message; });
    const p = el('p'), change = el('button', 'pill on', 'Change this rule'), found = el('button', 'pill', `Findings about ${d.title.toLowerCase()}`);
    change.onclick = () => shell.go('worlds', { subject: id, open: `experiment:${id}` });
    found.onclick = () => { shell.back(); shell.openSubject(id); };
    const more = el('button', 'pill', `What emerged around ${d.title.toLowerCase()}?`);
    more.onclick = () => shell.go('findings', { subject: id, open: `patterns:${id}` });
    p.append(change, ' ', more, ' ', found);
    r.append(el('div', 'section-title', 'What next?'), p, el('p', 'note', `"Change this rule" opens an experiment: ${d.experiment} Nothing starts until you press Run.`));
  }

  show(step);
}
