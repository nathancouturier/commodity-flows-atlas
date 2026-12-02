/**
 * The 12-month average of the price drawer (src/lib/priceAnalysis.ts): `node web/scripts/price-analysis.test.mjs`.
 * The definition is worked by hand on small made series; on the published files every expected value comes from a loop of this
 * test's own that does not use the module. No price, no count of quotes and no number of days of a file is typed here.
 * Source tests keep the dash pattern in lib/palette.ts, the average out of the chips, the tiles and the CSV, and the drawer free of
 * browser storage.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { AVG_DAYS, AVG_DEFINITION, AVG_LABEL, AVG_MIN_QUOTES, AVG_MONTHS, AVG_SUFFIX, AVG_NOT_ANNUAL, averageGaps, averageOf, movingAverage12 } from '../src/lib/priceAnalysis.ts';
import { AVERAGE_DASH, isDashed } from '../src/lib/palette.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const json = (rel) => JSON.parse(read(rel));
const DAY = 86400;
const month = (y, m) => Date.UTC(y, m, 1) / 1000;
/** `n` consecutive months from January 2020 */
const months = (n) => Array.from({ length: n }, (_, i) => month(2020, i));
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
const near = (a, b, msg) => assert.ok(Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)), `${msg}: ${a} against ${b}`);

// ---------------------------------------------------------------- monthly, by hand

test('monthly: the first average is the mean of the values 1 to 12, and none comes before it', () => {
  // values 1 to 14, January 2020 to February 2021.
  // The average of December 2020 (the 12th point) is (1 + 2 + ... + 12) / 12 = 78 / 12 = 6.5.
  // The 13th is (2 + ... + 13) / 12 = 90 / 12 = 7.5, the 14th (3 + ... + 14) / 12 = 102 / 12 = 8.5.
  const v = Array.from({ length: 14 }, (_, i) => i + 1);
  const a = movingAverage12(months(14), v, 'M');
  assert.equal(a.length, 14);
  for (let i = 0; i < 11; i++) assert.equal(a[i], null, `the point ${i + 1} has fewer than 12 months behind it`);
  assert.equal(a[11], 6.5);
  assert.equal(a[12], 7.5);
  assert.equal(a[13], 8.5);
});

test('monthly: a missing value is a hole, and the 12 months after it have no average; nothing is interpolated', () => {
  // 20 points, the 4th (index 3) has no value: the windows that hold it end at the points of index 3 to 14, so those have none.
  // The window of index 15 is the points 4 to 15 (values 5 to 16) = (5 + 6 + ... + 16) / 12 = 126 / 12 = 10.5.
  const v = Array.from({ length: 20 }, (_, i) => i + 1);
  v[3] = null;
  const a = movingAverage12(months(20), v, 'M');
  for (let i = 0; i <= 14; i++) assert.equal(a[i], null, `index ${i}`);
  assert.equal(a[15], 10.5);
  // (6 + ... + 17) / 12 = 138 / 12 = 11.5
  assert.equal(a[16], 11.5);
});

test('monthly: a month the series does not carry is a hole too', () => {
  // January to May 2020, then July 2020 to the end: June 2020 is not in x. 18 points, 5 + 13.
  const x = [...months(5), ...months(19).slice(6)];
  assert.equal(x.length, 18);
  const v = x.map((_, i) => i + 1);
  const a = movingAverage12(x, v, 'M');
  // July 2020 is index 5 of x. The first window of 12 months in a row after the hole is July 2020 to June 2021, which ends at index 16;
  // every window that ends before holds the missing June 2020 or has fewer than 12 months behind it.
  for (let i = 0; i < 16; i++) assert.equal(a[i], null, `index ${i} has the missing June in its window or fewer than 12 months`);
  // the values of indices 5 to 16 are 6 to 17: (6 + ... + 17) / 12 = 138 / 12 = 11.5
  assert.equal(a[16], 11.5);
  assert.equal(a[17], mean(v.slice(6, 18)));
});

test('monthly: the series that has no value to average has no average', () => {
  assert.equal(averageOf({ meta: { id: 'a', name: 'A', freq: 'M' }, x: months(11), v: Array(11).fill(1) }), null);
});

// ---------------------------------------------------------------- daily, by hand

test('daily: 199 quotes in the window have no average, 200 have one', () => {
  // quotes on consecutive days, the value of each is its day number (0, 1, 2, ...): at the day 198 the window holds 199 quotes
  // (days 0 to 198), at the day 199 it holds 200 quotes: the mean of 0 to 199 is 199 / 2 = 99.5
  const x = Array.from({ length: 200 }, (_, i) => i * DAY);
  const v = x.map((_, i) => i);
  const a = movingAverage12(x, v, 'D');
  assert.equal(a[198], null, '199 quotes');
  assert.equal(a[199], 99.5, '200 quotes');
  for (let i = 0; i < 199; i++) assert.equal(a[i], null);
});

test('daily: a quote 365 days earlier is outside the window, one 364 days earlier is inside', () => {
  // a quote of 1000 on day 0, then 200 quotes of 1 on days 166 to 365. At the day 365 the window is the days after 0 up to 365:
  // the quote of day 0 is out, the 200 others are in, the mean is 1 (with the quote of day 0 it would hold 201 quotes and the mean would be 5.975).
  const x = [0, ...Array.from({ length: 200 }, (_, i) => 166 + i)].map((d) => d * DAY);
  const v = x.map((_, i) => (i === 0 ? 1000 : 1));
  const a = movingAverage12(x, v, 'D');
  assert.equal(a.at(-1), 1);
  // the day before, 364: 199 quotes of 1 (days 166 to 364) and the quote of day 0 = 200 quotes: (1000 + 199) / 200 = 5.995
  assert.equal(a.at(-2), (1000 + 199) / 200);
  assert.equal(AVG_DAYS, 365);
});

test('daily: a day with no quote has no average; the window is counted in quotes, not days', () => {
  // 220 quotes on every day but the 100th; at the day of the missing one there is no point to draw
  const days = Array.from({ length: 220 }, (_, i) => i).filter((d) => d !== 100);
  const x = days.map((d) => d * DAY);
  const a = movingAverage12(x, x.map(() => 2), 'D');
  assert.equal(a.at(-1), 2, '219 quotes');
  assert.equal(a.filter((v) => v != null).length, x.length - (AVG_MIN_QUOTES - 1), 'an average from the 200th quote on');
  const withNull = movingAverage12(x, x.map((_, i) => (i === 50 ? null : 2)), 'D');
  assert.equal(withNull[50], null, 'a point with no value has none');
});

test('annual: no average', () => {
  assert.equal(movingAverage12([month(2000, 0), month(2001, 0)], [1, 2], 'A'), null);
  assert.equal(averageOf({ meta: { id: 'a', name: 'A', freq: 'A' }, x: [month(2000, 0)], v: [1] }), null);
});

// ---------------------------------------------------------------- the line

test('averageGaps: the line stops where an average is missing between two averages, and an isolated average is told apart', () => {
  const x = [1, 2, 3, 4, 5, 6, 7, 8];
  assert.deepEqual(averageGaps(x, [null, null, 5, 6, 7, 8, 9, 10]), [], 'a start without averages is no gap');
  assert.deepEqual(averageGaps(x, [null, 1, 2, null, null, 3, 4, null]), [[3, 6]], 'the run between two averages is a gap, the end is not');
  assert.deepEqual(averageGaps(x, [1, null, 2, null, 3, 4, 5, 6]), [[1, 3], [3, 5]], 'two gaps that meet at an isolated average');
  // the series' own gaps are kept, sorted and merged with the others
  assert.deepEqual(averageGaps(x, [1, 2, 3, 4, 5, 6, 7, 8], [[6, 8], [2, 3]]), [[2, 3], [6, 8]]);
  assert.deepEqual(averageGaps(x, [1, null, 2, 3, 4, 5, 6, 7], [[2, 4]]), [[1, 4]], 'overlapping gaps are one');
});

test('averageOf: the same timestamps and meta, a name that says what it is, the gaps of the series and of the average', () => {
  const x = months(16);
  const v = Array.from({ length: 16 }, (_, i) => i + 1);
  v[2] = null;
  const d = { meta: { id: 'x-m', name: 'X', freq: 'M', unit: 'USD/t', dp: 1 }, x, v };
  const a = averageOf(d);
  assert.equal(a.meta.id, 'x-m' + AVG_SUFFIX);
  assert.equal(a.meta.name, `X, ${AVG_LABEL}`);
  assert.equal(a.meta.unit, 'USD/t');
  assert.equal(a.meta.dp, 1);
  assert.equal(a.x, x);
  assert.deepEqual(d.v[2], null, 'the series is not changed');
  // the windows that hold the point of index 2 end at the indices 2 to 13: the averages are those of the indices 14 and 15, side by side
  assert.deepEqual(a.v.map((q, i) => (q != null ? i : -1)).filter((i) => i >= 0), [14, 15]);
  assert.deepEqual(a.gaps, []);
});

// ---------------------------------------------------------------- the published files, against a loop of the test's own

/** a series file as the drawer unpacks it: the monthly or annual ones from `start`, the daily ones from the day numbers */
function loadFile(id) {
  const doc = json(`../../data/prices/${id}.json`);
  const x = doc.d ? doc.d.map((d) => d * DAY) : doc.v.map((_, i) => {
    const [y, m] = doc.start.split('-').map(Number);
    return Date.UTC(y, m - 1 + i, 1) / 1000;
  });
  return { x, v: doc.v, freq: doc.freq };
}

test('copper-m: the last average is the mean of the last twelve values of the file', () => {
  const { x, v } = loadFile('copper-m');
  const a = movingAverage12(x, v, 'M');
  const last = v.slice(-12);
  assert.ok(last.every((q) => q != null), 'the file has twelve values at its end (the month the average ends on has one)');
  near(a.at(-1), mean(last), 'copper-m');
  // every average of the file, by a loop that counts calendar months back from each point
  for (let i = 0; i < x.length; i++) {
    const want = [];
    const d0 = new Date(x[i] * 1000);
    for (let k = 0; k < AVG_MONTHS; k++) {
      const at = x.indexOf(Date.UTC(d0.getUTCFullYear(), d0.getUTCMonth() - k, 1) / 1000);
      want.push(at >= 0 ? v[at] : null);
    }
    const ok = want.every((q) => q != null);
    if (!ok) assert.equal(a[i], null, `index ${i} has a hole behind it`);
    else near(a[i], mean(want), `index ${i}`);
  }
});

test('a monthly file with holes: no average stands in a window with a hole', () => {
  // rice-thai25-m has months with no value (its file holds a null): the test finds them in the file
  const { x, v } = loadFile('rice-thai25-m');
  const holes = v.map((q, i) => (q == null ? i : -1)).filter((i) => i >= 0);
  assert.ok(holes.length > 0, 'the file has a month without a value');
  const a = movingAverage12(x, v, 'M');
  for (const h of holes) for (let i = h; i < Math.min(x.length, h + AVG_MONTHS); i++) assert.equal(a[i], null, `index ${i}: its window holds the missing month of index ${h}`);
  const gaps = averageGaps(x, a);
  assert.ok(gaps.length > 0, 'the line stops at the holes');
  // the chart does not draw over any gap: no average lies strictly inside one
  for (const [g0, g1] of gaps) for (let i = 0; i < x.length; i++) if (x[i] > g0 && x[i] < g1) assert.equal(a[i], null);
});

test('hh-d: the average stands where the window holds 200 quotes or more, and nowhere else (counted by a loop of its own)', () => {
  // this test types no count: the quotes of the window are counted for every day of the file
  const { x, v } = loadFile('hh-d');
  const a = movingAverage12(x, v, 'D');
  const win = AVG_DAYS * DAY;
  let firstSparse = -1;
  let present = 0;
  for (let i = 0, lo = 0; i < x.length; i++) {
    while (x[lo] <= x[i] - win) lo++;
    let n = 0;
    let s = 0;
    for (let k = lo; k <= i; k++) if (v[k] != null) { n++; s += v[k]; }
    if (n < AVG_MIN_QUOTES) {
      assert.equal(a[i], null, `index ${i}: ${n} quotes`);
      if (firstSparse < 0 && x[i] - x[0] > win) firstSparse = i;
    } else {
      near(a[i], s / n, `index ${i}`);
      present++;
    }
  }
  // the first day with fewer than 200 quotes in its window, a year or more into the file (METHODOLOGY section 7, "Gaps"): the line is absent there
  assert.ok(firstSparse > 0, 'the file has a year with fewer than 200 quotes after its first');
  assert.equal(a[firstSparse], null);
  // the last day of the file has an average where its own window holds enough quotes
  const last = x.length - 1;
  let n = 0;
  for (let k = last; k >= 0 && x[k] > x[last] - win; k--) if (v[k] != null) n++;
  assert.ok(n >= AVG_MIN_QUOTES, 'the last year of the file is dense');
  assert.notEqual(a[last], null);
  assert.ok(present > 0);
});

// ---------------------------------------------------------------- source tests

const drawer = read('../src/components/PriceDrawer.tsx');
const palette = read('../src/lib/palette.ts');
const analysis = read('../src/lib/priceAnalysis.ts');

test('the dash of the average line is a constant of lib/palette.ts, and the drawer types no dash pattern', () => {
  assert.match(palette, /export const AVERAGE_DASH: number\[\] = \[/);
  assert.ok(isDashed(AVERAGE_DASH), 'a pattern with a gap');
  assert.match(drawer, /import \{[^}]*\bAVERAGE_DASH\b[^}]*\} from '\.\.\/lib\/palette'/);
  assert.match(drawer, /dash: AVERAGE_DASH/);
  assert.doesNotMatch(drawer, /\bdash:\s*\[/, 'no pattern typed in the drawer');
  assert.doesNotMatch(read('../src/components/charts/TimeChart.tsx'), /AVERAGE_DASH|dash:\s*\[/);
});

test('the average has no chip, no tile, no statistics, no source line and no CSV: it is read from avgList and by the chart and the cursor only', () => {
  // every reader of the charted series reads `data`, which holds none of the averages
  assert.match(drawer, /const merged = useMemo\(\(\) => \(ready \? mergeSeries\(\[\.\.\.data, \.\.\.avgList\.map\(\(a\) => a\.s\)\]\) : null\), \[data, avgList, ready\]\)/);
  assert.match(drawer, /\{staged\.map\(\(s, j\) => \{\s*const i = kept\.indexOf\(j\);/, 'the chips are the series, those the currency leaves out included');
  assert.match(drawer, /const d = data\[i\];\s*return \(\s*<span class=\{`pd-chip/, 'the chip of a series that is drawn reads `data`');
  // the average is of the series as shown (converted when a unit is chosen), never of the published one: the CSV is the only reader of `loaded`
  assert.match(drawer, /return data\.flatMap\(\(d, i\) => \{\s*const a = averageOf\(d\);/, 'the average is computed from `data`, the list in the units shown');
  assert.doesNotMatch(drawer, /averageOf\(loaded/);
  assert.match(drawer, /offeredPrices\(loaded\)/, 'the file is of the series as published');
  assert.doesNotMatch(drawer, /offeredPrices\(avg|downloadPrices\([^)]*avg/);
  const uses = [...drawer.matchAll(/avgList/g)].length;
  assert.ok(uses >= 4 && uses <= 10, 'avgList is read in the few places that draw or read out the lines');
  assert.doesNotMatch(drawer, /allStats[^\n]*avg|windowStats\([^)]*avg/i, 'no statistics of an average');
  assert.match(drawer, /data\.length >= 2 \? ' pd-tall'/, 'the height rules read the charted series');
});

test('the switch: its label and its title come from the module, and it is disabled for annual series', () => {
  assert.match(drawer, /\{AVG_LABEL\}/);
  assert.match(drawer, /disabled=\{!avgOk\}/);
  assert.match(drawer, /title=\{avgOk \? `Dashed line: \$\{AVG_DEFINITION\}\. Not drawn where a month is missing` : AVG_NOT_ANNUAL\}/);
  assert.equal(AVG_NOT_ANNUAL, 'Not for annual series');
  assert.equal(AVG_LABEL, '12-month average');
  assert.match(AVG_DEFINITION, /^mean of the last 12 monthly values \(daily series: of the quotes of the last 365 days, where there are at least 200\)$/);
  assert.match(drawer, /The dashed line is the \{AVG_DEFINITION\}\./, 'the block "What the price measures" says it');
  assert.match(drawer, /const avgOk = data\.some\(\(d\) => d\.meta\.freq !== 'A'\)/);
});

test('the average is read out under its series, from the Atlas, and the lookup is left as it was', () => {
  assert.match(drawer, /averageRowAt\(a\.s, colors\[i\], t\)/);
  assert.match(drawer, /source: `computed by the Atlas from \$\{sourceOf\(a\.meta\)\}`/);
  // the lookup rows (a period, a day) are built from `data` by rowAt, periodRow and withYoy only
  assert.match(drawer, /const rows = data\.map\(\(d, i\) => withYoy\(d, p\.precision === 'day'/);
  const lookupBlock = drawer.slice(drawer.indexOf('const lookupRows'), drawer.indexOf('const hoverRows'));
  assert.doesNotMatch(lookupBlock, /avgList|averageRowAt|avgOn/, 'the lookup rows are not given the average');
});

test('the average is drawn on the series\' own axis, rebased with the series\' base, as a line (not a step) with the series\' colour', () => {
  const block = drawer.slice(drawer.indexOf('const dashed: TimeSeries[]'), drawer.indexOf('return [...lines, ...dashed]'));
  assert.match(block, /color: colors\[a\.i\]/);
  assert.match(block, /scale: lines\[a\.i\]\.scale/);
  assert.match(block, /\(v \/ base\) \* 100/);
  assert.match(block, /step: false/);
  assert.match(block, /gaps: a\.s\.gaps/);
  assert.match(block, /roles\[a\.i\] === 'off'/, 'a series that is not drawn has no average');
});

test('the address carries the average: pf=a, written and read in the drawer', () => {
  assert.match(drawer, /if \(req\.avg != null\) setAvg\(req\.avg\)/);
  assert.match(drawer, /avg: avgOn,/);
});

test('the module and the drawer keep nothing in the browser', () => {
  for (const [name, text] of [['priceAnalysis.ts', analysis], ['PriceDrawer.tsx', drawer]]) assert.doesNotMatch(text, /localStorage|sessionStorage|indexedDB/, `${name} stores nothing`);
  assert.doesNotMatch(analysis, /^import (?!type)/m, 'the module imports types only');
  assert.doesNotMatch(analysis, /#[0-9a-fA-F]{3,8}\b/, 'no colour literal');
});
