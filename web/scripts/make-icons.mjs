// Draws the icons of the site again: favicon.svg, favicon-32.png, apple-touch-icon.png, icon-192.png, icon-512.png and
// icon-maskable-512.png (and, with --og, og.png) into web/public. A hand run: no test, no npm script and no workflow runs it.
//   cd web && node scripts/make-icons.mjs                  the six small files; no server, no network
//   cd web && BASE=http://127.0.0.1:5525/ node scripts/make-icons.mjs --og
//                                                          og.png only: a capture of the world view of a built, served site
//                                                          (npm run build, then a static server on dist), with a brand card
//   --out=<folder>   writes into that existing folder instead of web/public (for trial runs)
// The drawing of the mark comes from src/lib/brandMark.ts and the colours from src/lib/palette.ts, never typed here. Playwright is not a dependency of the project: it is
// loaded if it can be found (NODE_PATH may point to it) and the script stops, writing nothing, if it cannot.
// Same geometry and same Chromium give the same bytes; for each file the script prints its pixel size (read from the PNG
// header), its byte length and its sha256, and it writes nothing at all if one size is not the one expected.
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
import { existsSync, statSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { MARK_BOX, MARK_SIZE, markEdge, markSvg } from '../src/lib/brandMark.ts';
import { BRAND, BRAND_ON_NAVY, UI } from '../src/lib/palette.ts';

let chromium;
try {
  ({ chromium } = createRequire(import.meta.url)('playwright'));
} catch (e) {
  console.error('Playwright is not installed here: ' + String(e.message).split('\n')[0]);
  process.exit(1);
}

const args = process.argv.slice(2);
const OG = args.includes('--og');
const outArg = args.find((a) => a.startsWith('--out='));
const OUT = outArg ? path.resolve(outArg.slice('--out='.length)) : path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../public');
if (!existsSync(OUT) || !statSync(OUT).isDirectory()) {
  console.error('The folder ' + OUT + ' does not exist.');
  process.exit(1);
}

// What stands under the mark, in its box of 64 units:
// - in a browser's tab it stands bare, with a thin light edge: on a light tab bar the edge is hardly seen, on a dark one it keeps the shape of the navy legs, which melt into the bar without it;
// - on a home screen it stands on a full navy ground in its colours for the navy, at 44/64 of its size and a little above the middle, where the eye puts a shape with a narrow head and
//   wide feet. Its points are then inside the circle of 80% of the width that a round or a rounded mask leaves whole.
const EDGE = 4;
const MID = MARK_SIZE / 2;
const ground = (rx) => `<rect width="${MARK_SIZE}" height="${MARK_SIZE}" rx="${rx}" fill="${UI.navy}"/>`;
const TILE_RX = 14;
const ON_TILE = { scale: 44 / 64, y: 34 };
// the mark and its edge are 67.5 units high: made smaller, they fit in the box
const IN_TAB = { scale: 0.94, y: 32.25 };

const svg = (size, inner) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${MARK_BOX}" width="${size}" height="${size}">${inner}</svg>`;
/** `inner` at a scale, the height `y` of the drawing in the middle of the box. */
const at = ({ scale, y }, inner) => `<g transform="translate(${MID} ${MID}) scale(${scale}) translate(${-MID} ${-y})">${inner}</g>`;
const tab = (size) => svg(size, at(IN_TAB, markEdge(UI.panel, EDGE) + markSvg(BRAND)));
const home = (size, rx) => svg(size, ground(rx) + at(ON_TILE, markSvg(BRAND_ON_NAVY)));

// file, size, drawing. The full square is for the systems that cut the corners themselves (the Apple icon and the maskable one).
const PNGS = [
  ['favicon-32.png', 32, tab(32)],
  ['apple-touch-icon.png', 180, home(180, 0)],
  ['icon-192.png', 192, home(192, TILE_RX)],
  ['icon-512.png', 512, home(512, TILE_RX)],
  ['icon-maskable-512.png', 512, home(512, 0)],
];

const pngSize = (buf) => {
  const sig = buf.subarray(0, 8).toString('hex');
  if (sig !== '89504e470d0a1a0a') throw new Error('not a PNG');
  return [buf.readUInt32BE(16), buf.readUInt32BE(20)];
};

const report = (name, buf, want) => {
  const [w, h] = pngSize(buf);
  console.log(`${name}  ${w}x${h}  ${buf.length} B  sha256 ${createHash('sha256').update(buf).digest('hex')}`);
  if (w !== want[0] || h !== want[1]) throw new Error(`${name} is ${w}x${h}, expected ${want[0]}x${want[1]}: nothing written`);
};

/** `rgba(...)` of a six-digit hex colour at an alpha. */
const rgba = (hex, a) => `rgba(${[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(', ')}, ${a})`;

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
try {
  if (!OG) {
    const files = [];
    // the favicon: it has no size of its own, a browser gives it one
    const fav = tab(MARK_SIZE).replace(` width="${MARK_SIZE}" height="${MARK_SIZE}"`, '');
    files.push(['favicon.svg', Buffer.from(fav + '\n', 'utf8')]);
    let total = 0;
    for (const [name, size, drawing] of PNGS) {
      const ctx = await browser.newContext({ viewport: { width: size, height: size }, deviceScaleFactor: 1 });
      const page = await ctx.newPage();
      await page.setContent(`<!doctype html><html><body style="margin:0;background:transparent">${drawing}</body></html>`);
      const buf = await page.screenshot({ omitBackground: true, type: 'png', clip: { x: 0, y: 0, width: size, height: size } });
      await ctx.close();
      report(name, buf, [size, size]);
      total += buf.length;
      files.push([name, buf]);
    }
    console.log(`the five PNG files together: ${total} B`);
    if (total > 120000) throw new Error('the five PNG files weigh more than 120,000 B: nothing written');
    console.log(`favicon.svg  ${files[0][1].length} B  sha256 ${createHash('sha256').update(files[0][1]).digest('hex')}`);
    for (const [name, buf] of files) writeFileSync(path.join(OUT, name), buf);
  } else {
    const base = (process.env.BASE || 'http://127.0.0.1:5525/').replace(/\/?$/, '/');
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    await page.goto(base, { waitUntil: 'load' });
    // for this capture only: the panels, the top bar and the map controls are hidden
    await page.addStyleTag({
      content: '.topbar,.side-panel,.legend-dock,.maplibregl-ctrl-top-right,.maplibregl-ctrl-bottom-left,.maplibregl-ctrl-bottom-right{display:none !important}',
    });
    await page.waitForTimeout(3500);
    const card = {
      plate: rgba(UI.panel, 0.94),
      hairline: 'rgba(30, 50, 90, 0.30)',
    };
    await page.evaluate(
      ({ mark, card, colours }) => {
        const el = document.createElement('div');
        el.id = 'og-card';
        el.setAttribute('style',
          `position:absolute;left:48px;bottom:48px;z-index:99999;display:flex;align-items:center;gap:28px;padding:28px 40px 28px 28px;` +
          `background:${card.plate};border:1px solid ${card.hairline};border-radius:12px;`);
        el.innerHTML =
          `<div style="width:96px;height:96px;flex:none">${mark}</div>` +
          `<div><div style="font:700 64px/1.05 'Source Serif 4 Variable','Source Serif 4','Iowan Old Style','Palatino Linotype',Georgia,serif;color:${colours.navy}">Commodity Flows Atlas</div>` +
          `<div style="margin-top:10px;font:400 26px/1.25 'Inter Tight Variable','Inter Tight',system-ui,sans-serif;color:${colours.ink2}">Raw materials, trade routes, freight and chokepoints on one map</div></div>`;
        document.body.appendChild(el);
      },
      { mark: svg(96, markSvg(BRAND)), card, colours: { navy: UI.navy, ink2: UI.ink2 } },
    );
    await page.evaluate(async () => {
      await document.fonts.load("700 64px 'Source Serif 4 Variable'");
      await document.fonts.load("400 26px 'Inter Tight Variable'");
      await document.fonts.ready;
    });
    const buf = await page.screenshot({ type: 'png', clip: { x: 0, y: 0, width: 1200, height: 630 } });
    await ctx.close();
    report('og.png', buf, [1200, 630]);
    if (buf.length > 1000000) throw new Error('og.png is above 1,000,000 B: nothing written');
    writeFileSync(path.join(OUT, 'og.png'), buf);
  }
} catch (e) {
  console.error(String(e.message || e));
  await browser.close();
  process.exit(1);
}
await browser.close();
