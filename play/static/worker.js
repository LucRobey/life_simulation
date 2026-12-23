// The games' Python in the browser: Pyodide inside a worker made by engine.js. It fetches nothing: the page
// sends the bytes of web/*.json (packed by build_web.py), so it also works where a worker may not reach the network.
let python = null;
self.importScripts = undefined;           // Pyodide refuses classic workers when it can call this; everything here comes by import(), which works in both

const text = bytes => new TextDecoder().decode(bytes);
function base64(s) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s);
  const b = atob(s), out = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) out[i] = b.charCodeAt(i);
  return out;
}
async function unpack(bytes) {
  const { sizes, data } = JSON.parse(text(bytes));
  const all = new Uint8Array(await new Response(new Blob([base64(data)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
  const files = {}; let at = 0;
  for (const [name, n] of Object.entries(sizes)) { files[name] = all.subarray(at, at + n); at += n; }
  return files;
}
async function module(bytes) {
  const url = URL.createObjectURL(new Blob([bytes], { type: 'text/javascript' }));
  try { return await import(url); } finally { URL.revokeObjectURL(url); }
}

async function boot(packed) {
  const [runtime, numpy] = await Promise.all([unpack(packed['runtime.json']), unpack(packed['numpy.json'])]), py = JSON.parse(text(packed['py.json']));
  const [{ loadPyodide }, asm] = await Promise.all([module(runtime['pyodide.mjs']), module(runtime['pyodide.asm.mjs'])]);
  const HOME = 'https://pack.invalid/', real = self.fetch;            // Pyodide asks for its files by address: they are already here
  self.fetch = async (what, how) => {
    const url = String(what.url || what);
    if (!url.startsWith(HOME)) return real(what, how);
    const file = runtime[url.slice(HOME.length)];
    return file ? new Response(file, { headers: { 'Content-Type': url.endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream' } }) : new Response('', { status: 404 });
  };
  const lib = await loadPyodide({ indexURL: HOME, lockFileContents: text(runtime['pyodide-lock.json']), packageBaseUrl: HOME, createPyodideModule: asm.default,
    fsInit: async (FS, { sitePackages }) => {
      const put = (root, files) => { for (const [name, body] of Object.entries(files)) { const path = root + '/' + name; FS.mkdirTree(path.slice(0, path.lastIndexOf('/'))); FS.writeFile(path, body); } };
      put(sitePackages, numpy); put('/game', py);
    } });
  self.fetch = real;
  lib.runPython(`
import sys, json, importlib
sys.path.insert(0, "/game")
def _call(game, method, args):
    return json.dumps(importlib.import_module({"keeper": "keeper.game"}.get(game, "play." + game)).call(method, json.loads(args)), allow_nan=False)
`);
  python = lib.globals.get('_call');
}

self.onmessage = async ({ data: { id, boot: packed, game, method, args } }) => {
  try {
    if (packed) { await boot(packed); return postMessage({ id, out: 'true' }); }
    postMessage({ id, out: python(game, method, args) });
  } catch (e) {
    console.error(e);
    postMessage({ id, error: String(e.message || e).trim().split('\n').pop() });     // Python's last line says what is wrong
  }
};
