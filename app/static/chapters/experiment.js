/* The experiment room (M20, docs/APP.md 9.13, docs/ANALYSIS.md "The experiment room"): a room of A new world.
 * Ask one question and guess one number; pairs of twin worlds are made; read one sentence. The server keeps the
 * question, finds the worlds and does the math: no number of these worlds is here before every pair is finished.
 * Address: open=experiment:<subject> (ask) or experiment:X-001 (one already asked). */
import * as shapes from '../lib/shapes.js';

const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const time = s => s < 90 ? `about ${Math.max(1, Math.round(s))} seconds` : s < 5400 ? `about ${Math.round(s / 60)} minutes` : `about ${(s / 3600).toFixed(1)} hours`;
const size = b => b >= 1e9 ? `${(b / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(b / 1e6))} MB`;
const STEPS = ['Ask', 'Run', 'Read'];
const POLL_MS = 3000;

/** Fill a room element. what = a subject's id, or an experiment's. */
export async function experimentRoom(room, shell, what) {
  const post = (path, body) => shell.api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
  const head = el('div', 'inhead'), back = el('button', 'pill', '← Back to the sea'), tt = el('div'), small = el('small'), title = el('div', 'title');
  back.onclick = shell.back; tt.append(small, title); head.append(back, tt);
  const top = el('div', 'inhead'), body = el('div');
  room.append(head, top, body);
  const here = () => body.isConnected && room.classList.contains('open');
  let timer = null;

  function step(n, subject, name) {
    room.classList.add('topic-' + subject.topic);
    small.textContent = `An experiment · ${subject.title}`; title.textContent = name;
    const sw = el('div', 'switch'); sw.setAttribute('aria-label', 'The three steps');
    STEPS.forEach((s, i) => { const b = el('button', i === n ? 'on' : null, `${i + 1} · ${s}`); b.disabled = true; if (i === n) b.setAttribute('aria-current', 'step'); sw.append(b); });
    top.replaceChildren(sw); body.replaceChildren();
    const g = el('div', 'roomgrid'), l = el('div'), r = el('div'); g.append(l, r); body.append(g); return [l, r];
  }
  const warn = (box, e) => box.replaceChildren(el('p', 'warn', e.message));

  /* 1. the question, the number to watch, the guess */
  async function ask(id) {
    clearTimeout(timer);
    const d = await shell.api(`experiments?subject=${encodeURIComponent(id)}`);
    shell.address(`experiment:${id}`);
    const [l, r] = step(0, d.subject, d.ready.ask), knobs = Object.fromEntries(d.knobs.map(k => [k.key, k]));
    const st = { knob: d.ready.knob, value: d.ready.value, outcome: d.ready.outcome, guess: 0, touched: false, pairs: d.pairs };
    const O = () => d.outcomes.find(o => o.key === st.outcome), K = () => knobs[st.knob];

    const pick = el('select'), value = el('input'), half = el('button', 'mini', 'Half'), twice = el('button', 'mini', 'Double'), again = el('button', 'mini', 'The ready question'), said = el('p', 'note');
    pick.setAttribute('aria-label', 'The rule to change'); value.setAttribute('aria-label', 'Its new value'); value.type = 'number'; value.step = 'any';
    pick.append(...d.knobs.map(k => { const o = el('option', null, k.key); o.value = k.key; return o; }));
    const row = el('div', 'barrow'); row.append(pick, value, half, twice, again);
    const round = v => K().type === 'int' ? Math.max(1, Math.round(v)) : +v.toPrecision(6);
    const rule = () => {
      const k = K(), ready = st.knob === d.ready.knob && st.value === d.ready.value;
      pick.value = st.knob; if (+value.value !== st.value || value.value === '') value.value = st.value ?? '';
      half.disabled = twice.disabled = !k.default; again.classList.toggle('hide', ready);
      title.textContent = ready ? d.ready.ask : `What if ${st.knob} went from ${k.default} to ${st.value ?? '…'}?`;
      const [, unit, help] = /^(?:(\/\w+): )?(.*)$/s.exec(k.help || '');
      said.textContent = `${st.knob} is ${k.default}${unit ? ` ${unit}` : ''} today${help ? `: ${help}` : ''}.`; cost();
    };
    pick.onchange = () => { st.knob = pick.value; const v = K().default; st.value = st.knob === d.ready.knob ? d.ready.value : v ? round(2 * v) : null; value.value = ''; rule(); };
    value.oninput = () => { st.value = value.value === '' ? null : +value.value; rule(); };
    half.onclick = () => { st.value = round(K().default / 2); rule(); }; twice.onclick = () => { st.value = round(K().default * 2); rule(); };
    again.onclick = () => { st.knob = d.ready.knob; st.value = d.ready.value; rule(); };

    const watch = el('select'), about = el('p', 'note'), risky = el('p', 'warn hide'), g = el('input'), gv = el('b'), gl = el('label', null, 'Your guess, how much it changes: '), gk = el('div', 'knobs');
    watch.setAttribute('aria-label', 'The number to watch'); g.type = 'range'; gl.append(gv, g); gk.append(gl);
    watch.append(...d.outcomes.map(o => { const x = el('option', null, o.label); x.value = o.key; return x; }));
    const wrow = el('div', 'barrow'); wrow.append(watch);
    const guessed = () => { const o = O(), v = st.guess, s = v > 0 ? '+' : v < 0 ? '−' : ''; gv.textContent = !st.touched ? 'move the slider' : o.share ? `${s}${Math.round(100 * Math.abs(v))} %` : `${s}${+Math.abs(v).toFixed(3)}`; };
    const number = () => {
      const o = O(); watch.value = o.key; g.min = -o.reach; g.max = o.reach; g.step = o.step; g.value = 0; st.guess = 0; st.touched = false; guessed();
      about.textContent = (o.level == null ? '' : `It is about ${o.digits === 0 ? shapes.number(Math.round(o.level)) : o.level.toFixed(o.digits)} in an unchanged world. `) + `A change under ${o.share ? `${Math.round(100 * o.m)} %` : o.m} is not worth noticing.`;
      risky.textContent = o.warn || ''; risky.classList.toggle('hide', !o.warn); ready();
    };
    watch.onchange = () => { st.outcome = watch.value; number(); };
    const touch = () => { st.guess = +g.value; st.touched = true; guessed(); ready(); };
    g.oninput = touch; g.onclick = touch;
    l.append(el('div', 'section-title', 'The rule to change'), row, said, el('div', 'section-title', 'The one number to watch'), wrow, about, risky, gk);

    const say = el('div', 'readout', 'Counting the worlds…'), err = el('div'), run = el('button', 'pill on', 'Run'), pairs = el('input'), pl = el('label', null, 'Pairs of worlds '), p = el('p'), form = el('button', 'mini', 'The form with every parameter');
    pairs.type = 'number'; pairs.min = d.pairs_min; pairs.max = d.pairs_max; pairs.value = st.pairs; pl.append(pairs);
    pairs.oninput = () => { st.pairs = +pairs.value; cost(); };
    form.onclick = () => shell.go('worlds', { open: `plant:${st.knob}=${st.value ?? K().default}` });
    let payable = false, asked = 0, soon = null, busy = false;
    const ready = () => { run.disabled = busy || !payable || !st.touched; };
    function cost() {
      const my = ++asked; payable = false; ready(); clearTimeout(soon);
      soon = setTimeout(async () => {
        try {
          const c = await post('experiments/preview', { knob: st.knob, value: st.value, pairs: st.pairs }); if (my !== asked) return;
          say.textContent = (c.make ? `${plural(c.make, 'world')} to make, ${time(c.seconds)}, ${size(c.bytes)}` : 'Every world is already there: the answer comes at once')
            + (c.make && c.reused ? `. ${plural(c.reused, 'world')} reused.` : '.');
          err.replaceChildren(); payable = true; ready();
        } catch (e) { if (my === asked) { say.textContent = 'Not ready yet.'; warn(err, e); } }
      }, 150);
    }
    run.onclick = async () => {
      busy = true; ready();
      try { show(await post('experiments', { subject: id, ...st })); if (shell.refresh) shell.refresh(); } catch (e) { warn(err, e); busy = false; ready(); }
    };
    p.append(run, ' ', form);
    const bar = el('div', 'barrow'); bar.append(pl);
    r.append(el('div', 'section-title', 'What will be made'), bar, say, err, p,
      el('p', 'note', `Each pair is two worlds with the same founders and the same dice; only this rule differs. Each world lives ${d.years} years. Your question and guess are written down before the first world starts.`));
    if (d.asked.length) {
      r.append(el('div', 'section-title', 'Asked before'));
      for (const x of d.asked) { const b = el('button', 'row'), sp = el('span', null, x.ask); sp.append(el('br'), el('small', null, x.say)); b.append(sp); b.onclick = () => open(x.id).catch(e => warn(err, e)); r.append(b); }
    }
    number(); rule();
  }

  /* 2. counts only, 3. the sentence */
  const open = async id => show(await shell.api(`experiments/${id}`));
  function show(d) {
    clearTimeout(timer); shell.address(`experiment:${d.id}`);
    return d.answer ? read(d) : wait(d);
  }
  const facts = (box, d) => { for (const [k, v] of [['The rule changed', d.change], ['The number watched', d.label], ['Worlds', `${d.years} years, ${d.n0} founders`]]) { const x = el('div', 'row'); x.append(el('span', null, k), el('b', null, v)); box.append(x); } };
  const another = d => { const b = el('button', 'mini', 'Ask another question'); b.onclick = () => ask(d.subject.id); return b; };

  function wait(d) {
    const [l, r] = step(1, d.subject, d.ask), p = d.progress, bar = el('progress'), err = el('div');
    bar.max = p.worlds; bar.value = p.made; bar.setAttribute('aria-label', 'Worlds finished');
    l.append(el('div', 'section-title', 'The worlds are being made'), el('p', 'claim', `${p.done} of ${plural(p.pairs, 'pair')} finished.`), bar,
      el('p', 'note', 'The answer comes when every pair is there. A look before would give luck one more chance. You can leave this room: it goes on without you.'));
    if (d.version_note) l.append(el('p', 'warn', d.version_note));
    else if (p.missing || p.stopped) {
      const b = el('button', 'pill on', 'Make the missing worlds');
      b.onclick = async () => { b.disabled = true; try { show(await post(`experiments/${d.id}/missing`)); } catch (e) { warn(err, e); b.disabled = false; } };
      l.append(el('p', 'warn', p.missing ? `${plural(p.missing, 'world')} failed, was cancelled or was deleted.` : 'The queue stopped when the app was closed.'), b);
    }
    l.append(err); facts(r, d); r.append(another(d));
    if (!d.version_note && p.busy && !p.stopped) timer = setTimeout(async () => { if (!here()) return; try { const n = await shell.api(`experiments/${d.id}`); if (here()) show(n); } catch (e) { warn(err, e); } }, POLL_MS);
  }

  function read(d) {
    const a = d.answer, [l, r] = step(2, d.subject, d.ask), cv = el('canvas', 'board'), err = el('div');
    l.append(el('div', 'section-title', 'The answer'), el('div', 'title', a.say), el('p', 'readout', a.guess), el('p', 'note', a.note));
    if (d.version_note) l.append(el('p', 'warn', d.version_note));
    r.append(cv); shapes.pairBoard(cv, () => a.board, { topic: d.topic });
    const p = el('p');
    if (a.enter) { const b = el('button', 'pill', 'Enter this world'); b.onclick = () => shell.useRun(a.enter); p.append(b, ' '); }
    if (a.twins) { const b = el('button', 'pill', 'Two lives compared'); b.onclick = () => shell.go('bets', { open: `twins:${a.twins}` }); p.append(b, ' '); }
    if (!d.version_note) for (const [i, n] of a.more.entries()) {
      const b = el('button', 'pill' + (a.word === 'unclear' && !i ? ' on' : ''), `Go to ${n} pairs`);
      b.onclick = async () => { b.disabled = true; try { show(await post(`experiments/${d.id}/pairs`, { pairs: n })); } catch (e) { warn(err, e); b.disabled = false; } };
      p.append(b, ' ');
    }
    p.append(another(d)); l.append(el('div', 'section-title', 'What next?'), p, err);
    if (a.others.length) r.append(el('div', 'section-title', 'Worth testing next'), ...a.others.map(x => el('p', null, x)), el('p', 'note', 'These numbers moved too, but you did not choose them beforehand. Among many numbers luck always moves a few, so each needs its own experiment.'));
    facts(r, d);
  }

  if (/^X-/.test(what)) await open(what); else await ask(what);
}
