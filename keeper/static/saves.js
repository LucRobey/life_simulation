// Where the games are kept: files beside the app when its own server runs (python -m keeper), else this browser.
//   const saves = await openSaves();   saves.all  (the last played first)   saves.put(game)   saves.drop(key)
const KEY = 'keeper-games';

export async function openSaves() {
  const files = self.PLAY_WEB ? null : await fetch('saves').then(r => r.ok ? r.json() : null, () => null), post = (what, body) => fetch('saves/' + what, { method: 'POST', body: JSON.stringify(body) });
  let all = files || read();
  const order = () => all.sort((a, b) => b.at - a.at);
  let last = Promise.resolve();                            // one after the other: the newest state of a game is the one that stays
  const send = (what, body) => {
    if (!files) return write(all);
    const text = structuredClone(body); last = last.then(() => post(what, text)).then(r => { if (!r.ok) throw new Error(r.statusText); }).catch(e => console.error('the game was not saved:', e));
  };
  order();
  return {
    get all() { return all; },
    put(game) { game.at = Date.now(); if (!all.includes(game)) all = [game, ...all.filter(g => g.key !== game.key)]; order(); send('put', game); },
    drop(key) { all = all.filter(g => g.key !== key); send('drop', { key }); },
  };
}
function read() { try { const a = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(a) ? a.filter(g => g && g.key && g.seed && Array.isArray(g.moves)) : []; } catch { return []; } }
function write(all) { try { localStorage.setItem(KEY, JSON.stringify(all)); } catch { /* private window: the games are just not kept */ } }
