/* The nine subjects (M18, docs/APP.md 9.12, LAYOUT.md 3.5): a way across the chapters. The chips on the
 * cover, the button in the caption, the sheet of all subjects and the sheet of one: its lesson, an experiment, its
 * rules, its series, this world's findings. The subject lives in the address (subject=food).
 * shell = {api, go(chapter, extra), sheetFrame(cls), run(), choose(id), address(open)}. */
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const VERDICT = { supported: 'ok', refuted: 'no' };

let list = [];
export async function load(api) { try { list = (await api('subjects')).subjects; } catch { list = []; } return list; }
export const find = id => list.find(s => s.id === id) || null;

/** Choosing a subject opens its lesson; one whose lesson is not written yet opens its sheet. */
export function pick(s, shell) {
  if (s.lesson) shell.go('rules', { subject: s.id, open: `lesson:${s.id}` });
  else { shell.choose(s.id); sheet(s.id, shell); }
}

/** The row above the cover's island: "What do you want to understand?" and the nine chips. */
export function chips(box, shell, current) {
  box.replaceChildren(el('b', null, 'What do you want to understand?'), ...list.map(s => {
    const b = el('button', `chip topic-${s.topic}` + (s.id === current ? ' on' : ''));
    b.append(el('i'), s.title); b.title = s.question; b.onclick = () => pick(s, shell);
    return b;
  }));
}

/** The caption's button: the subject you follow, or "Choose a subject". */
export function button(b, id, shell) {
  const s = find(id);
  b.className = 'subject' + (s ? ` topic-${s.topic}` : '');
  b.replaceChildren(...(s ? [el('i')] : []), s ? `${s.title} ▾` : 'Choose a subject ▾');
  b.onclick = () => s ? sheet(s.id, shell) : all(shell);
  b.classList.toggle('hide', !list.length);
}

function row(title, small, onclick) {
  const r = el('button', 'row'), sp = el('span', null, title);
  if (small) sp.append(el('br'), small instanceof Node ? small : el('small', null, small));
  r.append(sp); r.onclick = onclick; return r;
}

/** Every subject, with its opening question. */
export function all(shell) {
  const sh = shell.sheetFrame(), title = el('div', 'title', 'What do you want to understand?');
  title.id = 'sheettitle';
  sh.append(el('div', 'section-title', 'All subjects'), title);
  for (const s of list) { const r = row(s.title, s.question + (s.lesson ? ' · lesson' : ''), () => pick(s, shell)); sh.append(r); }
  sh.append(el('p', 'note', 'A subject stays with you from chapter to chapter: its name in the caption lists what each one holds about it.'));
  const none = el('button', 'mini', 'Follow no subject'); none.onclick = () => { shell.choose(''); shell.closeSheet(); };
  sh.append(none);
  shell.address('subjects');
}

/** One subject, chapter by chapter. */
export async function sheet(id, shell) {
  const s = find(id);
  if (!s) return all(shell);
  const sh = shell.sheetFrame(`topic-${s.topic}`), title = el('div', 'title', s.question), body = el('div');
  title.id = 'sheettitle';
  const back = el('button', 'mini', '← All subjects'); back.onclick = () => all(shell);
  sh.append(el('div', 'section-title', s.title), title, back, body);
  shell.address(`subject:${id}`);
  if (s.lesson) { const p = el('p'), b = el('button', 'pill on', 'Open the lesson'); b.onclick = () => shell.go('rules', { subject: id, open: `lesson:${id}` }); p.append(b); body.append(p); }
  else body.append(el('p', 'claim', 'Its lesson is not written yet. Here is what the app already holds about it.'));
  const x = el('p'), xb = el('button', 'pill', 'Run an experiment'); xb.onclick = () => shell.go('worlds', { subject: id, open: `experiment:${id}` });
  const pb = el('button', 'pill', 'What emerged?'); pb.onclick = () => shell.go('findings', { subject: id, open: `patterns:${id}` });
  x.append(xb, ' ', pb); body.append(x);
  let d;
  try { d = await shell.api(`subjects/${id}?run=${encodeURIComponent(shell.run() || '')}`); }
  catch (e) { body.append(el('p', 'note', e.message)); return; }
  body.append(el('div', 'section-title', 'The rules'), ...d.rules.map(r => row(r.title, r.line, () => shell.go('rules', { subject: id, open: `room:${r.id}` }))));
  if (d.series.length) body.append(el('div', 'section-title', 'The years'), ...d.series.map(x => row(x.title, x.unit, () => shell.go('years', { subject: id, open: `series:${x.id}` }))));
  body.append(el('div', 'section-title', 'The findings'));
  if (!d.findings.length) body.append(el('p', 'note', 'This world has no finding about it yet.'));
  body.append(...d.findings.map(f => row(f.title, el('span', 'verdict ' + (VERDICT[f.verdict] || 'wait'), f.word), () => shell.go('findings', { subject: id, open: f.id }))));
}
