/**
 * Size budget of the built site (web/dist), checked after `vite build` by the CI and deploy workflows:
 *   the map library chunk, the rest of the JavaScript, the CSS, the largest data file, the whole data folder, the
 *   glyph files of the map's lettering (dist/glyphs) and the static pages (every .html file but the root page and 404.html, and pages.css).
 * The budgets leave about a fifth of room over the release of November 2026 (map library 1,054 kB, other JavaScript
 * 471 kB, CSS 165 kB, largest data file 1,328 kB, data 24.4 MB): a jump beyond them is a regression to look at, not
 * a hard limit of the platform. Change a budget here, with the reason, when the growth is wanted.
 *
 *     node web/scripts/check-size.mjs [dist folder]
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const KB = 1000;
export const BUDGET = {
  mapChunk: 1300 * KB,
  // The other JavaScript measured 702 kB at the release of 8 December 2026, over the budget of 700 kB that had been set on 1 December from a
  // measure of 578 kB plus a fifth (it measured 697 kB at the release of 4 December 2026, the light style). The budget is now 800 kB, the next
  // multiple of 100 kB above that measure, and the room is for the energy pages that follow, which add scripts on purpose (new blocks of the
  // energy pages). What a visitor waits for at the start is guarded by the first-view measures, not by this total.
  // The twenty-third release took it from 744 kB to 793 kB with the top exporters and importers of the passages, the folded pages and the search in French, and to
  // 813 kB with the logo that draws itself and the movements of the map and of the price line. The budget is again the next multiple of 100 kB above the measure.
  otherJs: 900 * KB,
  css: 220 * KB,
  // The font files of dist/assets (Inter Tight and Source Serif 4, `woff2`; a browser fetches the Latin subsets, about 96 kB, and the other subsets only
  // for a character the first does not hold). Measured at the build of release 17: 404 kB; the budget is that plus a fifth, rounded up to 100 kB.
  fonts: 500 * KB,
  // Package NC3 (audit A-010, the metal bulks that were missing: ferrous scrap, chromium, ferro-alloys, pig iron and direct-reduced iron, coke,
  // molybdenum, graphite) took the data folder from 31,715 kB to 34,657 kB (+2,942 kB) and the largest file, the chokepoint lanes, from 1,634 kB
  // to 1,797 kB (+163 kB). The budgets rose by what the pages need and a fifth of room: 32,000 to 35,600 kB and 1,700 to 1,900 kB.
  // Package FNCB (review GNC3.10): the two raised budgets left 5% and 3% of room, because the fifth had been taken of the increase and not of the total.
  // Each is now the size measured after the rebuild of package FNCB plus a fifth, rounded up to 100 kB: the data folder 35,287 kB (the sum of its
  // file sizes: 36,100 kB of disk blocks by `du -sk`) gives 42,400 kB, and the largest file, data/freight/chokepoint-lanes.json, 1,817 kB gives 2,200 kB.
  dataFile: 2200 * KB,
  data: 42400 * KB,
  // The glyph files of the map's lettering (web/public/glyphs/**: the signed-distance bitmaps and the licence text next to them) measure 51 kB
  // (45 kB of bitmaps and 5 kB of licence text) for the 105 characters of the names today. The budget was set from the bitmaps, a fifth over
  // rounded up to 10 kB, and leaves 18% over the whole 51 kB. They are served as they are, outside assets/ and data/, so they had no
  // budget before: a second range or a larger character set is a growth to look at.
  glyphs: 60 * KB,
  // The static pages the build writes (commodities, passages, vessel classes, routes, events and countries, and the three lists: scripts/pages.mjs) are outside assets/,
  // data/ and glyphs/, so a growth in their number or their size would go unseen. `pages` is the sum of every .html file of the build folder other than the root
  // index.html and 404.html, plus pages.css; `pageFile` is the largest of those .html files. Set from the build that holds all six kinds (3,547 kB in all, 1,019 kB
  // compressed; the largest page is the list of the routes, 32.0 kB, and the largest page of a kind is 13.95 kB) plus a fifth, rounded up to 100 kB for the total and
  // to 10 kB for one page: 4,300 kB and 40 kB. A page for each new route, event or country, or a longer list, raises the total on its own: a jump past the budget is
  // a page to look at.
  // The preview of a shared link (og:image, its type, size and words, and the card: eight tags in the head) weighs 0.7 kB on each of the 652 pages, 445 kB in all, and
  // took the total from 3,921 kB to 4,367 kB (1,212 kB compressed). The total was set again by the same rule, that measure plus a fifth, rounded up to 100 kB: 5,300 kB.
  pages: 5300 * KB,
  pageFile: 40 * KB,
};

function files(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    const st = fs.statSync(p); // follows the data symbolic link
    if (st.isDirectory()) out.push(...files(p));
    else out.push({ p, size: st.size });
  }
  return out;
}

/** The static pages of a dist folder: every .html file other than the root index.html and 404.html (the app's own folders are not searched), and pages.css. */
function pageFiles(dist) {
  const skip = new Set(['assets', 'data', 'glyphs']);
  const walk = (dir) =>
    fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
      const p = path.join(dir, e.name);
      if (dir === dist && skip.has(e.name)) return [];
      return e.isDirectory() ? walk(p) : [{ p, size: fs.statSync(p).size }];
    });
  const all = fs.existsSync(dist) ? walk(dist) : [];
  const html = all.filter((f) => f.p.endsWith('.html') && !['index.html', '404.html'].includes(path.relative(dist, f.p)));
  const css = all.filter((f) => path.relative(dist, f.p) === 'pages.css');
  return { html, css };
}

/** {measures, problems} of a dist folder. */
export function measure(dist) {
  const assets = files(path.join(dist, 'assets'));
  const js = assets.filter((f) => f.p.endsWith('.js'));
  const map = js.filter((f) => /maplibre/.test(path.basename(f.p)));
  const data = fs.existsSync(path.join(dist, 'data')) ? files(path.join(dist, 'data')) : [];
  const largest = data.reduce((a, f) => (f.size > a.size ? f : a), { p: '', size: 0 });
  const glyphs = fs.existsSync(path.join(dist, 'glyphs')) ? files(path.join(dist, 'glyphs')) : [];
  const largestGlyph = glyphs.reduce((a, f) => (f.size > a.size ? f : a), { p: '', size: 0 });
  const page = pageFiles(dist);
  const largestPage = page.html.reduce((a, f) => (f.size > a.size ? f : a), { p: '', size: 0 });
  const m = {
    mapChunk: Math.max(0, ...map.map((f) => f.size)),
    otherJs: js.filter((f) => !map.includes(f)).reduce((a, f) => a + f.size, 0),
    css: assets.filter((f) => f.p.endsWith('.css')).reduce((a, f) => a + f.size, 0),
    fonts: assets.filter((f) => /\.woff2?$/.test(f.p)).reduce((a, f) => a + f.size, 0),
    dataFile: largest.size,
    data: data.reduce((a, f) => a + f.size, 0),
    glyphs: glyphs.reduce((a, f) => a + f.size, 0),
    pages: [...page.html, ...page.css].reduce((a, f) => a + f.size, 0),
    pageFile: largestPage.size,
  };
  const problems = Object.entries(BUDGET)
    .filter(([k, b]) => m[k] > b)
    .map(([k, b]) => `${k}: ${Math.round(m[k] / KB)} kB, over its budget of ${Math.round(b / KB)} kB${k === 'dataFile' ? ` (${path.relative(dist, largest.p)})` : ''}${k === 'glyphs' ? ` (largest: ${path.relative(dist, largestGlyph.p)})` : ''}${k === 'pageFile' ? ` (${path.relative(dist, largestPage.p)})` : ''}`);
  if (!js.length) problems.push('no JavaScript in assets/: is this a built site?');
  return { m, problems };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dist = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'dist'));
  const { m, problems } = measure(dist);
  console.log(Object.entries(m).map(([k, v]) => `${k} ${Math.round(v / KB)} kB (budget ${Math.round(BUDGET[k] / KB)})`).join(', '));
  if (problems.length) {
    console.error(`size budget exceeded:\n${problems.join('\n')}`);
    process.exit(1);
  }
  console.log('size budget OK');
}
