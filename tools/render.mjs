// node render.mjs <url> <out.png|-> <width> <height> [hash]
// Prints JSON: {text, errors, scrollW, innerW}
import { createRequire } from 'module';
const require = createRequire('/opt/node-tools/');
const { chromium } = require('playwright-core');
const [url, png, w, h, hash] = process.argv.slice(2);
const exe = '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
const fs = require('fs');
const b = await chromium.launch({ executablePath: fs.existsSync(exe) ? exe : undefined });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
const errors = [];
p.on('pageerror', e => errors.push(String(e)));
p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
await p.route('**/fonts.g*/**', r => r.abort());
await p.goto(url + (hash || ''), { waitUntil: 'load' });
await p.evaluate(() => localStorage.clear());
await p.reload({ waitUntil: 'load' });
await p.waitForTimeout(1200);
const out = await p.evaluate(() => { document.querySelectorAll("[data-view]:not([data-view=none])").forEach((e) => (e.hidden = false)); return { text: document.body.innerText, scrollW: document.documentElement.scrollWidth, innerW: innerWidth }; });
if (png !== '-') await p.screenshot({ path: png, fullPage: true });
out.errors = errors.filter(e => !/fonts|ERR_FAILED|net::/.test(e));
console.log(JSON.stringify(out));
await b.close();
