/**
 * The price line: `node --test web/scripts/price-line.test.mjs`.
 *
 * When the price window opens its curves are drawn once from left to right, and each last price beside them follows the end of its curve. The
 * rules (src/lib/priceLine.ts) are run over every price series of the atlas: a price that is shown on the way is a price of the series, and
 * the count ends on the text that the window prints. That the window plays it once at each opening, that the chart is cut and nothing else of
 * it, and that a screen reader hears the last price alone is read in the sources.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PRICE_LINE_MS, countText, lineShare, priceAtShare } from '../src/lib/priceLine.ts';
import { fmtSeriesValue } from '../src/lib/priceFormat.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const data = (rel) => JSON.parse(fs.readFileSync(path.join(here, '../../data', rel), 'utf8'));
const DAY = 86400;

/** Every price series with its dates, as `unpack` of src/lib/prices.ts gives them. */
const series = data('prices/index.json').map((meta) => {
  const raw = data(`prices/${meta.id}.json`);
  const [year, month] = (raw.start ?? meta.start).split('-').map(Number);
  const at = { D: (i) => raw.d[i] * DAY, A: (i) => Date.UTC(year + i, 0, 1) / 1000, M: (i) => Date.UTC(year, month - 1 + i, 1) / 1000 }[raw.freq];
  return { meta, x: raw.v.map((_, i) => at(i)), v: raw.v };
});
const lastOf = (s) => s.v.filter((v) => v != null).at(-1);
const whole = (s) => ({ min: s.x[0], max: s.x.at(-1) });

test('the curves are drawn in 1.1 seconds, fast at the start and slow at the end', () => {
  assert.equal(PRICE_LINE_MS, 1100);
  assert.deepEqual([-5, 0, 550, 1100, 9999].map(lineShare), [0, 0, 0.75, 1, 1]);
  for (let at = 1; at <= 1100; at++) assert.ok(lineShare(at) > lineShare(at - 1));
});

test('the price beside a curve is the one at its end: a price of the series at every moment, and the last one at the end', () => {
  assert.ok(series.length > 150, `${series.length} series`);
  for (const s of series) {
    const win = whole(s);
    const known = new Set(s.v);
    let i = 0;
    for (let at = 0; at <= PRICE_LINE_MS; at += 50) {
      const price = priceAtShare(s, win, lineShare(at));
      assert.ok(known.has(price) && price !== null, `${s.meta.id} at ${at} ms`);
      // it goes on in time: never a price from before the one shown last
      const head = win.min + (win.max - win.min) * lineShare(at) + 1;
      const next = s.x.findLastIndex((x, k) => x <= head && s.v[k] != null);
      assert.ok(next === -1 || (next >= i && s.v[next] === price), `${s.meta.id} at ${at} ms`);
      if (next > i) i = next;
    }
    assert.equal(priceAtShare(s, win, 1), lastOf(s), s.meta.id);
  }
});

test('the window in view decides: its first price until the curve begins, its last price at the end, nothing without a price', () => {
  const s = { x: [0, 10, 20, 30, 40, 50].map((d) => d * DAY), v: [1, null, 3, 4, null, 6] };
  const win = (a, b) => ({ min: a * DAY, max: b * DAY });
  assert.equal(priceAtShare(s, win(0, 50), 0), 1);
  assert.equal(priceAtShare(s, win(0, 50), 0.39), 1, 'the month without a price keeps the one before');
  assert.equal(priceAtShare(s, win(0, 50), 0.4), 3);
  assert.equal(priceAtShare(s, win(0, 50), 1), 6);
  assert.equal(priceAtShare(s, win(5, 45), 0), 3, 'the curve has not begun: its first price');
  assert.equal(priceAtShare(s, win(5, 45), 1), 4);
  assert.equal(priceAtShare(s, win(5, 15), 1), null);
  assert.equal(priceAtShare(s, win(60, 90), 0.5), null);
  // the day of an edge belongs to the window, as it does for the statistics (windowStats)
  assert.equal(priceAtShare(s, { min: 20 * DAY + 1, max: 30 * DAY - 1 }, 0), 3);
  assert.equal(priceAtShare(s, { min: 20 * DAY + 1, max: 30 * DAY - 1 }, 1), 4);
  assert.match(read('components/PriceDrawer.tsx'), /const lo = lowerBound\(fs\.x, win\.min - 1\);/);
  assert.match(read('components/PriceDrawer.tsx'), /i < fs\.x\.length && fs\.x\[i\] <= win\.max \+ 1; i\+\+/);
});

test('the count keeps the decimals of the last price and ends on exactly its text', () => {
  assert.equal(countText('93.05', 47.9), '47.90');
  assert.equal(countText('1,100', 2419.18), '2,419');
  assert.equal(countText('48.11', -140.128), '−140.13');
  let wide = 0;
  for (const s of series) {
    const text = fmtSeriesValue(s.meta, lastOf(s));
    assert.equal(countText(text, lastOf(s)), text, s.meta.id);
    const longest = Math.max(...s.v.filter((v) => v != null).map((v) => countText(text, v).length));
    wide = Math.max(wide, longest - text.length);
  }
  // it stands on the right edge of the last price: a digit and a comma more fit in the padding on its left
  assert.ok(wide <= 2, `${wide} characters more`);
});

test('the window plays it once each time it opens, on the chart of the series that were asked for, and not again', () => {
  const t = read('components/PriceDrawer.tsx');
  // due when the window opens, and only then; a window that closes ends it
  assert.match(t, /useLayoutEffect\(\(\) => \{\s+lineDue\.current = open;\s+if \(!open\) stopLine\.current\?\.\(\);\s+\}, \[open\]\);/);
  assert.equal([...t.matchAll(/lineDue\.current = /g)].length, 2, 'set when it opens, taken back when it plays');
  const play = /const playLine = \(\) => \{([\s\S]*?)\n  \};/.exec(t)[1];
  assert.match(play, /if \(!lineDue\.current \|\| appliedReq\.current !== reqKey\) return;/);
  assert.match(play, /chartOf\.current !== merged\.x \|\| loaded\.map\(\(d\) => d\.meta\.id\)\.join\(\) !== loadIds\.join\(\)/);
  assert.match(play, /if \(waits\) return;\s+lineDue\.current = false;/);
  assert.match(play, /drawnShare\.value = 0;\s+stopLine\.current = playOnce\(\{\s+ms: PRICE_LINE_MS,/);
  // however it ends, the curves are whole
  assert.match(play, /end: \(\) => \{\s+drawnShare\.value = 1;\s+\},\s+\}\);/);
  assert.equal([...t.matchAll(/\bplayOnce\(/g)].length, 1);
  // the request has been applied when its series are the ones chosen
  assert.match(t, /if \(!alive\) return;\s+appliedReq\.current = reqKey;/);
});

test('the chart cuts its curves alone: the axes, the grid and the event marks are whole, and nothing is measured again', () => {
  const t = read('components/charts/TimeChart.tsx');
  const axes = /drawAxes: \[\s*\(u\) => \{([\s\S]*?)\n            \},/.exec(t)[1];
  assert.match(axes, /const share = cbRef\.current\.drawn\?\.peek\(\) \?\? 1;\s+cut = share < 1;\s+if \(!cut\) return;/);
  assert.match(axes, /u\.ctx\.save\(\);\s+u\.ctx\.beginPath\(\);\s+u\.ctx\.rect\(0, 0, u\.bbox\.left \+ u\.bbox\.width \* share, u\.ctx\.canvas\.height\);\s+u\.ctx\.clip\(\);/);
  // `draw` comes after the series and before the event marks are drawn: it takes the cut away first
  assert.match(t, /draw: \[\s*\(u\) => \{\s+const ctx = u\.ctx;\s+if \(cut\) ctx\.restore\(\);\s+const \{ left, top, width, height: h \} = u\.bbox;/);
  // a step of the movement draws the same paths again: no new scale, no new path, no new size
  assert.match(t, /useEffect\(\(\) => props\.drawn\?\.subscribe\(\(\) => uref\.current\?\.redraw\(false\)\), \[props\.drawn\]\);/);
  // the other charts of the site do not ask for it
  const users = fs.readdirSync(path.join(here, '../src/components'), { recursive: true }).filter((f) => /\.tsx$/.test(f) && /\bdrawn=\{/.test(read(`components/${f}`)));
  assert.deepEqual(users, ['PriceDrawer.tsx']);
});

test('assistive technology reads the last price alone, from the first moment', () => {
  const t = read('components/PriceDrawer.tsx');
  const last = /function LastPrice\([\s\S]*?\n\}\n/.exec(t)[0];
  assert.match(last, /<span class="pd-count">\s+<span>\{text\}<\/span>\s+<span aria-hidden="true">\{countText\(text, price\)\}<\/span>\s+<\/span>/);
  assert.match(last, /const text = fmtSeriesValue\(d\.meta, last\);/);
  // the last price is unseen meanwhile, not hidden from the reader, and holds its place
  const css = read('styles/drawers.css');
  assert.match(css, /\.pd-count > :first-child \{\s*opacity: 0;\s*\}/);
  assert.match(css, /\.pd-count > :last-child \{\s*position: absolute;/);
  // it stands in the statistics, which are no live region; the readout, which is one, never counts
  assert.equal([...t.matchAll(/<LastPrice /g)].length, 2);
  const stats = t.indexOf('aria-label="Statistics for the visible range"');
  const readout = t.indexOf('class="pd-read" aria-live="polite"');
  assert.ok(stats > 0 && readout > stats);
  for (const m of t.matchAll(/<LastPrice /g)) assert.ok(m.index > stats && m.index < readout);
  assert.doesNotMatch(t.slice(stats, readout), /aria-live|role="status"/);
});
