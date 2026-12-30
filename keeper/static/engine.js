// One way to call a game's Python, wherever it runs: the local server (python -m keeper, python -m play), or, in the copy made by
// play/build_web.py (it sets PLAY_WEB), the same Python inside a web worker (worker.js, Pyodide).
//   const engine = await connect('life', note => ...);   const state = await engine('new', { seed: 42 });
export async function connect(game, say = () => {}) {
  if (!self.PLAY_WEB) {
    return async (method, args = {}) => {
      const r = await fetch(`/api/${game}/${method}`, { method: 'POST', body: JSON.stringify(args) });
      const out = await r.json();
      if (!r.ok) throw new Error(out.error || r.statusText);
      return out;
    };
  }
  if (typeof WebAssembly !== 'object' || typeof Worker !== 'function' || typeof DecompressionStream !== 'function') return sorry(say, 'no WebAssembly, workers or DecompressionStream');
  let worker, files;
  try { files = await bring(say); } catch (e) { return sorry(say, e, 'The boat with the islanders did not arrive. Check your connection and open the page again.'); }
  say('The islanders are waking up…');
  try {
    const url = URL.createObjectURL(new Blob([files['worker.js']], { type: 'text/javascript' }));
    delete files['worker.js'];
    worker = new Worker(url);                                       // a classic one: Chromium refuses module workers from a blob in a sandboxed frame
  } catch (e) { return sorry(say, e); }
  let n = 0;
  const waiting = new Map();
  worker.onmessage = e => {
    const { id, out, error } = e.data, w = waiting.get(id); waiting.delete(id);
    if (error) w.reject(new Error(error)); else w.resolve(JSON.parse(out));
  };
  worker.onerror = e => { for (const w of waiting.values()) w.reject(new Error(e.message || 'the worker did not start')); waiting.clear(); };
  const send = (message, give) => new Promise((resolve, reject) => { waiting.set(++n, { resolve, reject }); worker.postMessage({ id: n, ...message }, give); });
  const call = (method, args = {}) => send({ game, method, args: JSON.stringify(args) });
  try { await send({ boot: files }, Object.values(files).map(f => f.buffer)); } catch (e) { return sorry(say, e); }
  await call('ping');
  return call;
}

/** The files of web/, all at once, telling how much of them has arrived. */
async function bring(say) {
  const { base, sizes } = self.PLAY_WEB, all = Object.values(sizes).reduce((a, b) => a + b, 0), mb = b => (b / 1e6).toFixed(1);
  let got = 0, told = -1, lost = false;
  const tell = () => { const pc = Math.min(100, Math.floor(got / all * 100)); if (pc !== told && !lost) say(`The islanders are sailing in: ${told = pc}% (${mb(got)} of ${mb(all)} MB)`); };
  tell();
  const one = async name => {
    const r = await fetch(base + name); if (!r.ok) throw new Error(`${name}: ${r.status}`);
    const parts = [], from = r.body.getReader(); let size = 0;
    for (let p; !(p = await from.read()).done;) { parts.push(p.value); size += p.value.length; got += p.value.length; tell(); }
    const bytes = new Uint8Array(size); let at = 0; for (const p of parts) { bytes.set(p, at); at += p.length; }
    return [name, bytes];
  };
  try { return Object.fromEntries(await Promise.all(Object.keys(sizes).map(one))); } catch (e) { lost = true; throw e; }
}

/** This page cannot run the island: a kind sentence stays on the page (the game keeps waiting), the reason goes to the console. */
function sorry(say, why, text = 'This browser will not let the island live here. A recent Chrome, Edge, Firefox or Safari will.') {
  console.error('the engine did not start:', why); say(text);
  return new Promise(() => {});
}
