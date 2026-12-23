// One way to call a game's Python, wherever it runs: the local server (python -m play), or, when the page
// is opened without it, the same Python inside a web worker (worker.js, Pyodide).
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
  const worker = await self.PLAY_WEB.worker(say);
  let n = 0;
  const waiting = new Map();
  worker.onmessage = e => {
    const { id, out, error, note } = e.data;
    if (note) return say(note);
    const w = waiting.get(id); waiting.delete(id);
    if (error) w.reject(new Error(error)); else w.resolve(JSON.parse(out));
  };
  const call = (method, args = {}) => new Promise((resolve, reject) => {
    waiting.set(++n, { resolve, reject });
    worker.postMessage({ id: n, game, method, args: JSON.stringify(args) });
  });
  await call('ping');
  return call;
}
