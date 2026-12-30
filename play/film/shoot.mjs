/* Step the film's page and write JPEG frames: node shoot.mjs <url> <folder> <all | every:4 | 1.5,20> <which> <of> <fps> */
import { createRequire } from 'node:module';
import fs from 'node:fs';
const require = createRequire(import.meta.url);
let pw; for (const p of ['playwright', '/opt/node22/lib/node_modules/playwright']) { try { pw = require(p); break; } catch { /* try the next place */ } }
const [url, dir, what, which, of, fps] = process.argv.slice(2);
const b = await pw.chromium.launch(), page = await b.newPage({ viewport: { width: 960, height: 540 } });
let bad = 0; page.on('pageerror', e => { bad++; console.error('page:', e.message); }); page.on('console', m => { if (m.type() === 'error' && !/favicon|404/.test(m.text())) { bad++; console.error('console:', m.text()); } });
await page.goto(url); await page.waitForFunction(() => document.body.dataset.ready === '1', null, { timeout: 60000 });
const total = await page.evaluate(() => film.total), n = Math.floor(total * fps);
const list = what === 'all' ? Array.from({ length: n }, (_, i) => [i / fps, String(i).padStart(5, '0')]) : (what.startsWith('every:') ? Array.from({ length: Math.ceil(total / +what.slice(6)) }, (_, i) => i * +what.slice(6)) : what.split(',').map(Number)).map(t => [t, t.toFixed(1).padStart(6, '0')]);
const t0 = Date.now(), from = what === 'all' ? Math.floor(list.length * which / of) : 0, to = what === 'all' ? Math.floor(list.length * (+which + 1) / of) : list.length;
for (let i = from; i < to; i++) {
  if (what !== 'all' && i % of !== +which) continue;
  const f = `${dir}/${list[i][1]}.jpg`; if (what === 'all' && process.env.KEEP && fs.existsSync(f)) continue;
  const d = await page.evaluate(t => film.frame(t), list[i][0]); fs.writeFileSync(f, Buffer.from(d.slice(d.indexOf(',') + 1), 'base64'));
  if (what === 'all' && (i - from) % 300 === 299) console.log(`page ${which}: ${i - from + 1}/${to - from}, ${((Date.now() - t0) / (i - from + 1)).toFixed(0)} ms a frame`);
}
await b.close(); process.exit(bad ? 1 : 0);
