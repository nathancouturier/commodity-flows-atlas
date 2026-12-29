/**
 * The 12-month average of the price drawer (src/lib/priceAnalysis.ts): `node web/scripts/price-analysis.test.mjs`.
 * The definition is worked by hand on small made series; on the published files every expected value comes from a loop of this
 * test's own that does not use the module. No price, no count of quotes and no number of days of a file is typed here.
 * Source tests keep the dash pattern in lib/palette.ts, the average out of the chips, the tiles and the CSV, and the drawer free of
 * browser storage.
 * The seasonal pattern (the same module, the fold in components/SeasonalFold.tsx) is worked on made series whose pattern is built in
 * the comments, and on the published files against a plain loop of this test's own that shares no code with the module.
 * The volatility of the window (the same module, one tile of the statistics) is worked on two returns by hand and on the published files
 * against a loop of this test's own; no figure of a file is typed.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { AVG_DAYS, AVG_DEFINITION, AVG_LABEL, AVG_MIN_QUOTES, AVG_MONTHS, AVG_SUFFIX, AVG_NOT_ANNUAL, SEASON_FEW, SEASON_GAPS, SEASON_LABEL, SEASON_MEASURE, SEASON_MIN_QUOTES, SEASON_MIN_YEARS, SEASON_NONE, SEASON_NOT_ANNUAL, SEASON_NOT_DEVIATION, SEASON_ZERO, VOL_DAILY_PERIODS, VOL_LABEL, VOL_MAX_GAP_DAYS, VOL_MIN_RETURNS, VOL_MONTHLY_PERIODS, VOL_NOTE_FEW, VOL_NOTE_NONE, VOL_NOTE_ZERO, VOL_TITLE, VOL_UNIT, averageGaps, averageOf, fmtVolatility, monthGapsOf, movingAverage12, seasonalPattern, seasonalReading, volatility, volatilityOf } from '../src/lib/priceAnalysis.ts';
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

test('monthGapsOf: a month without a value between two observations is a stretch the line is not drawn over, a start or an end without values is not', () => {
  const x = months(8);
  assert.deepEqual(monthGapsOf(x, [1, 2, 3, 4, 5, 6, 7, 8]), [], 'no hole, no gap');
  assert.deepEqual(monthGapsOf(x, [null, 2, 3, 4, 5, 6, null, null]), [], 'the ends are not gaps');
  assert.deepEqual(monthGapsOf(x, [1, null, 3, 4, 5, 6, 7, 8]), [[x[0], x[2]]], 'one month');
  assert.deepEqual(monthGapsOf(x, [1, null, null, null, 5, null, 7, 8]), [[x[0], x[4]], [x[4], x[6]]], 'a run of months, then a lone month: the point between them is alone');
  // the months of a year are 28 to 31 days apart: none is taken for a hole
  const year = Array.from({ length: 36 }, (_, i) => month(2019, i));
  assert.deepEqual(monthGapsOf(year, year.map((_, i) => i)), []);
});

test('monthGapsOf on the published rice file: its gaps are the months the workbook gives no price for', () => {
  const { x, v } = loadFile('rice-thai25-m');
  const g = monthGapsOf(x, v);
  const holes = v.map((q, i) => (q == null ? i : -1)).filter((i) => i >= 0);
  assert.ok(holes.length > 0);
  // every missing month lies inside exactly one gap, and no gap holds a month with a value
  for (const h of holes) assert.equal(g.filter(([a, b]) => x[h] > a && x[h] < b).length, 1, `index ${h}`);
  for (const [a, b] of g) for (let i = 0; i < x.length; i++) if (x[i] > a && x[i] < b) assert.equal(v[i], null);
  // 2008: February to June is one stretch from January to July
  assert.ok(g.some(([a, b]) => a === month(2008, 0) && b === month(2008, 6)), 'January to July 2008');
});

test('the drawer reads the monthly gaps where it reads the daily ones, and the loaders set them', () => {
  const prices = read('../src/lib/prices.ts');
  assert.equal((prices.match(/monthGapsOf\(/g) ?? []).length, 2, 'both loaders (a file and a spread) set the gaps of a monthly series');
  assert.match(read('../src/components/PriceDrawer.tsx'), /d\.meta\.freq === 'M' \? 'with a month that has no value'/);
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

// ---------------------------------------------------------------- the seasonal pattern

// A made shape: the index of each calendar month, January first. Its twelve values add to 1200, so their mean is 100.
const SHAPE = [108, 104, 97, 92, 90, 94, 98, 101, 103, 104, 105, 104];
/** the whole of 2018 to 2023 (72 months) and the window that holds all of them */
const SIX = { min: month(2018, 0), max: month(2023, 11) };
const monthsFrom = (y, n) => Array.from({ length: n }, (_, i) => month(y, i));
const everyone = (x) => ({ min: x[0], max: x.at(-1) });
const calendarMonth = (t) => new Date(t * 1000).getUTCMonth();
const yearOf = (t) => new Date(t * 1000).getUTCFullYear();

/**
 * The pattern again, by plain loops over a dense array of months and none of the module's code. A month is `null` when the series has
 * no value there (a daily series: fewer than 10 quotes); the window is read on the first day of each month.
 */
function reference(x, v, freq, runs, win) {
  const ym = (t) => yearOf(t) * 12 + calendarMonth(t);
  const first = ym(x[0]);
  const n = ym(x.at(-1)) - first + 1;
  const sum = new Array(n).fill(0);
  const cnt = new Array(n).fill(0);
  for (let i = 0; i < x.length; i++) {
    if (v[i] == null) continue;
    sum[ym(x[i]) - first] += v[i];
    cnt[ym(x[i]) - first]++;
  }
  const m = sum.map((s, k) => (cnt[k] > 0 && (freq === 'M' || cnt[k] >= 10) && s / cnt[k] > 0 ? s / cnt[k] : null));
  const ratios = Array.from({ length: 12 }, () => []);
  const ys = new Set();
  for (let t = 6; t < n - 6; t++) {
    const k = first + t;
    const y = Math.floor(k / 12);
    const start = Date.UTC(y, k % 12, 1) / 1000;
    if (start < win.min - 1 || start > win.max + 1) continue;
    if ((runs ?? []).some(([a, b]) => y >= a && y <= b)) continue;
    let ok = m[t] != null;
    for (let j = t - 6; j <= t + 6; j++) if (m[j] == null) ok = false;
    if (!ok) continue;
    let c = m[t - 6] / 2 + m[t + 6] / 2;
    for (let j = t - 5; j <= t + 5; j++) c += m[j];
    ratios[k % 12].push((100 * m[t]) / (c / 12));
    ys.add(y);
  }
  if (ratios.some((r) => r.length < 3)) return null;
  const raw = ratios.map((r) => r.reduce((a, b) => a + b, 0) / r.length);
  const scale = 100 / (raw.reduce((a, b) => a + b, 0) / 12);
  return { index: raw.map((q) => q * scale), years: ys.size, first: Math.min(...ys), last: Math.max(...ys) };
}
/** the runs of calendar years of twelve identical monthly values, as the index lists them for a series */
const runsOf = (id) => json('../../data/prices/index.json').find((s) => s.id === id)?.annual;
const sameAs = (got, want, msg) => {
  assert.ok(got && want, `${msg}: both give a pattern`);
  for (let m = 0; m < 12; m++) near(got.index[m], want.index[m], `${msg}, month ${m}`);
  assert.deepEqual([got.years, got.first, got.last], [want.years, want.first, want.last], `${msg}: the years`);
};

test('seasonal: a series that is its shape, year after year, gives the shape (and so does the ratio to a centred average that is 100 at every month)', () => {
  // v(i) = SHAPE[i mod 12], January 2018 to December 2023. C(t) is the mean of the twelve months round t, the two ends counted
  // half each: they are the same calendar month, so C(t) = 1200 / 12 = 100 for every t, r(t) = SHAPE[month], and the mean of the
  // twelve indices is 100, so the scaling changes nothing.
  const x = monthsFrom(2018, 72);
  const v = x.map((_, i) => SHAPE[i % 12]);
  const p = seasonalPattern(x, v, 'M', undefined, SIX);
  assert.equal(p.index.length, 12);
  SHAPE.forEach((q, m) => near(p.index[m], q, `month ${m}`));
  // the months with six neighbours on each side are July 2018 to June 2023: five values for each calendar month, six years touched
  assert.deepEqual([p.years, p.first, p.last], [6, 2018, 2023]);
});

test('seasonal: the shape times a trend is recovered within the trend\'s own distortion, and the twelve indices have a mean of 100', () => {
  // v(i) = SHAPE[i mod 12] * (1 + 0.004 i): a rise of 0.4 percent of the first month, every month. The centred average of the shape alone is 100,
  // that of the line 1 + 0.004 t exactly (its weights are symmetric); the shape and the line are not separable inside the window, so each
  // ratio is off by the slope times a few months: the test holds every index to within 0.1 of the shape (it is off by 0.054 at most).
  const x = monthsFrom(2018, 72);
  const v = x.map((_, i) => SHAPE[i % 12] * (1 + 0.004 * i));
  const p = seasonalPattern(x, v, 'M', undefined, SIX);
  SHAPE.forEach((q, m) => assert.ok(Math.abs(p.index[m] - q) < 0.1, `month ${m}: ${p.index[m]} against ${q}`));
  near(mean(p.index), 100, 'the mean of the twelve indices');
  sameAs(p, reference(x, v, 'M', undefined, SIX), 'against the plain loops');
});

test('seasonal: a constant series gives 100 for every month', () => {
  const x = monthsFrom(2018, 72);
  const p = seasonalPattern(x, x.map(() => 7.5), 'M', undefined, SIX);
  for (const q of p.index) near(q, 100, 'constant');
});

test('seasonal: a calendar month needs three values: two years in the window give no pattern, three do', () => {
  const x = monthsFrom(2018, 72);
  const v = x.map((_, i) => SHAPE[i % 12]);
  // a window of two calendar years (2020 and 2021): two months of each kind. Their neighbours are outside the window, and used.
  assert.equal(seasonalPattern(x, v, 'M', undefined, { min: month(2020, 0), max: month(2021, 11) }), null);
  const three = seasonalPattern(x, v, 'M', undefined, { min: month(2020, 0), max: month(2022, 11) });
  assert.ok(three, 'three calendar years');
  assert.deepEqual([three.years, three.first, three.last], [3, 2020, 2022]);
  assert.equal(SEASON_MIN_YEARS, 3);
  assert.equal(SEASON_FEW, 'Fewer than 3 years in view');
});

test('seasonal: the margins are read outside the window: one calendar year of an eight-year series gives no pattern, the whole series gives one', () => {
  const x = monthsFrom(2016, 96);
  const v = x.map((_, i) => SHAPE[i % 12] * (1 + 0.002 * i));
  // inside the window of 2020 each calendar month has one value, which is far from three; its ratios still use 2019 and 2021
  assert.equal(seasonalPattern(x, v, 'M', undefined, { min: month(2020, 0), max: month(2020, 11) }), null);
  // a window that starts in 2016 loses its first six months and ends in 2023 with its last six: 84 months give seven values a month
  const all = seasonalPattern(x, v, 'M', undefined, everyone(x));
  assert.ok(all);
  sameAs(all, reference(x, v, 'M', undefined, everyone(x)), 'the whole series');
  // a window of the first three calendar years, whose last six months have their neighbours only in 2019, is still a pattern
  const head = seasonalPattern(x, v, 'M', undefined, { min: month(2016, 0), max: month(2018, 11) });
  assert.equal(head, null, '2016 has no month with six before it: the first calendar months have two values, not three');
});

test('seasonal: a month with a missing neighbour is left out, with its 12 neighbours; a value that is not above zero gives no pattern', () => {
  const x = monthsFrom(2018, 72);
  const clean = x.map((_, i) => SHAPE[i % 12]);
  const plain = seasonalPattern(x, clean, 'M', undefined, SIX);
  // a value ten times too large in the middle moves the pattern; the month with no value leaves out the 13 months that read it
  const loud = clean.slice();
  loud[30] = 10 * loud[30];
  const moved = seasonalPattern(x, loud, 'M', undefined, SIX);
  assert.ok(SHAPE.some((q, m) => Math.abs(moved.index[m] - q) > 1), 'the control: the outlier is felt');
  const v = clean.slice();
  v[30] = null;
  const p = seasonalPattern(x, v, 'M', undefined, SIX);
  assert.ok(p, 'with no value the calendar months still have three values');
  plain.index.forEach((q, m) => near(p.index[m], q, `null: month ${m}`));
  // a value at or below zero is not a hole: the index would rest on the months above zero only, so there is none (seasonal reading, below)
  for (const hole of [0, -5]) {
    const w = clean.slice();
    w[30] = hole;
    assert.equal(seasonalPattern(x, w, 'M', undefined, SIX), null, `with ${hole} there is no pattern`);
  }
  // a month the series does not carry at all is a hole as well
  const x2 = x.filter((_, i) => i !== 30);
  const p2 = seasonalPattern(x2, clean.filter((_, i) => i !== 30), 'M', undefined, SIX);
  plain.index.forEach((q, m) => near(p2.index[m], q, `absent: month ${m}`));
  // the missing neighbour is not interpolated: with 10 holes in a row no calendar month keeps three values
  const wide = clean.slice();
  for (let i = 20; i < 40; i++) wide[i] = null;
  assert.equal(seasonalPattern(x, wide, 'M', undefined, SIX), null);
});

test('seasonal: a calendar year of identical monthly values is left out, and so is no neighbour of it', () => {
  // eight years, the middle one (2019) is the same value twelve times (what a source that publishes one price a year gives)
  const x = monthsFrom(2016, 96);
  const v = x.map((_, i) => SHAPE[i % 12] * (1 + 0.002 * i));
  for (let i = 36; i < 48; i++) v[i] = 90;
  const win = everyone(x);
  const withRun = seasonalPattern(x, v, 'M', [[2019, 2019]], win);
  const without = seasonalPattern(x, v, 'M', undefined, win);
  sameAs(withRun, reference(x, v, 'M', [[2019, 2019]], win), 'the year left out');
  sameAs(without, reference(x, v, 'M', undefined, win), 'no run given');
  assert.ok(withRun.index.some((q, m) => Math.abs(q - without.index[m]) > 1e-6), 'the run changes the pattern');
  // the year is still read as a neighbour (the value stands) but contributes no ratio: the years touched are the others
  assert.equal(without.years, withRun.years + 1, 'one year fewer contributes');
  // a run that covers several years, as the file lists it: [first, last]
  const two = seasonalPattern(x, v, 'M', [[2016, 2018]], win);
  assert.ok(two.first >= 2019);
});

test('seasonal: a daily series is first reduced to the months that hold at least 10 quotes', () => {
  // 28 quotes a month, each the month's shape value: the pattern is the shape. Then one month has 9 quotes at ten times the value:
  // with 9 it is a hole (and leaves its 13 months out), with 10 it is a value and is felt.
  const days = (cnt) => {
    const x = [];
    const v = [];
    for (let i = 0; i < 72; i++)
      for (let d = 1; d <= (i === 30 ? cnt : 28); d++) {
        x.push(Date.UTC(2018, i, d) / 1000);
        v.push(SHAPE[i % 12] * (i === 30 ? 10 : 1));
      }
    return { x, v };
  };
  const win = SIX;
  const nine = days(SEASON_MIN_QUOTES - 1);
  const ten = days(SEASON_MIN_QUOTES);
  const p9 = seasonalPattern(nine.x, nine.v, 'D', undefined, win);
  const p10 = seasonalPattern(ten.x, ten.v, 'D', undefined, win);
  SHAPE.forEach((q, m) => near(p9.index[m], q, `nine quotes: month ${m} is the shape`));
  assert.ok(SHAPE.some((q, m) => Math.abs(p10.index[m] - q) > 1), 'ten quotes: the month stands and is felt');
  sameAs(p9, reference(nine.x, nine.v, 'D', undefined, win), 'nine');
  sameAs(p10, reference(ten.x, ten.v, 'D', undefined, win), 'ten');
  assert.equal(SEASON_MIN_QUOTES, 10);
  // the means are of the quotes that exist: a null quote is not counted, so a month of 10 days with one null has 9
  const holey = days(SEASON_MIN_QUOTES);
  const at = holey.x.findIndex((t) => t === Date.UTC(2018, 30, 1) / 1000);
  holey.v[at] = null;
  const ph = seasonalPattern(holey.x, holey.v, 'D', undefined, win);
  SHAPE.forEach((q, m) => near(ph.index[m], q, `ten quotes, one without a value: month ${m}`));
});

test('seasonal: an annual series has no pattern', () => {
  assert.equal(seasonalPattern([month(2000, 0), month(2001, 0)], [1, 2], 'A', undefined, { min: 0, max: 1e10 }), null);
  assert.equal(SEASON_NOT_ANNUAL, AVG_NOT_ANNUAL);
});

test('seasonal reading: each empty state says its own reason, and the sentence of each is a statement', () => {
  const x = monthsFrom(2018, 72);
  const v = x.map((_, i) => SHAPE[i % 12]);
  // annual
  assert.equal(seasonalReading([month(2000, 0), month(2001, 0)], [1, 2], 'A', undefined, { min: 0, max: 1e10 }).none, 'annual');
  // short: the window holds the first day of 35 months (a year short of three, less one month), then 36
  assert.equal(seasonalReading(x, v, 'M', undefined, { min: month(2020, 0), max: month(2022, 10) }).none, 'short', '35 months');
  assert.equal(seasonalReading(x, v, 'M', undefined, { min: month(2020, 0), max: month(2022, 11) }).none, undefined, '36 months: a pattern');
  // a window that starts the day after January 1st loses that first day: 35 firsts of a month, Feb 2020 to Dec 2022
  assert.equal(seasonalReading(x, v, 'M', undefined, { min: month(2020, 0) + 86400, max: month(2023, 0) - 2 }).none, 'short', '35 firsts of a month');
  assert.equal(seasonalReading(x, v, 'M', undefined, { min: month(2020, 0), max: month(2022, 11) + 20 * 86400 }).none, undefined);
  // zero: a value at or below zero inside the window (series index 24 to 59), and in the six months on each side of it (18 to 23, 60 to 65), but not in the seventh (17, 66)
  const win = { min: month(2020, 0), max: month(2022, 11) };
  for (const at of [18, 23, 24, 41, 59, 60, 65]) {
    const w = v.slice();
    w[at] = 0;
    assert.equal(seasonalReading(x, w, 'M', undefined, win).none, 'zero', `index ${at}`);
  }
  for (const at of [0, 17, 66, 71]) {
    const w = v.slice();
    w[at] = -3;
    assert.ok(seasonalReading(x, w, 'M', undefined, win).pattern, `index ${at} is more than six months outside the window: it is not read`);
  }
  // gaps: the window is long enough, a calendar month has fewer than three usable months
  const holes = v.slice();
  for (let i = 20; i < 40; i++) holes[i] = null;
  assert.equal(seasonalReading(x, holes, 'M', undefined, SIX).none, 'gaps');
  const run = seasonalReading(x, v, 'M', [[2019, 2021]], SIX);
  assert.equal(run.none, 'gaps', 'three calendar years of identical values leave too few months');
  // a pattern has no reason; a reason has no pattern
  const ok = seasonalReading(x, v, 'M', undefined, SIX);
  assert.ok(ok.pattern && ok.none === undefined);
  assert.deepEqual(Object.keys(SEASON_NONE).sort(), ['annual', 'gaps', 'short', 'zero']);
  assert.equal(SEASON_NONE.annual, SEASON_NOT_ANNUAL);
  assert.equal(SEASON_NONE.short, SEASON_FEW);
  assert.equal(SEASON_NONE.zero, SEASON_ZERO);
  assert.equal(SEASON_NONE.gaps, SEASON_GAPS);
  assert.equal(new Set([...Object.values(SEASON_NONE), SEASON_NOT_DEVIATION]).size, 5, 'five sentences, none the same');
  for (const t of [...Object.values(SEASON_NONE), SEASON_NOT_DEVIATION]) assert.doesNotMatch(t, /^(use|try|press|click|choose|select|open|add|hover|type)\b/i, `a statement: ${t}`);
  assert.equal(SEASON_GAPS, 'A calendar month has fewer than 3 usable values in view');
  assert.equal(SEASON_ZERO, 'A monthly value in view or within six months of it is at or below zero');
  assert.equal(SEASON_NOT_DEVIATION, 'Not for a deviation from a trend or an average, which crosses zero');
});

test('seasonal reading: the monthly mean of a daily series decides, not a single day (a day below zero in a month whose mean is above)', () => {
  // 1,096 quotes over three calendar years plus margins, one a day; one day at -2 in a month whose other days are 50 has a mean above zero
  const days = [];
  for (let t = Date.UTC(2017, 0, 1) / 1000; t < Date.UTC(2024, 0, 1) / 1000; t += DAY) days.push(t);
  const v = days.map((t) => 50 * (1 + 0.05 * Math.sin(((new Date(t * 1000).getUTCMonth() + 1) * Math.PI) / 6)));
  v[days.findIndex((t) => t >= Date.UTC(2020, 3, 20) / 1000)] = -2;
  const win = { min: Date.UTC(2019, 0, 1) / 1000, max: Date.UTC(2022, 0, 1) / 1000 };
  assert.ok(seasonalReading(days, v, 'D', undefined, win).pattern, 'the mean of April 2020 is above zero: a pattern');
  // a month whose quotes are all below zero has a mean below zero, and the pattern goes with it
  const below = days.map((t, i) => (new Date(t * 1000).getUTCFullYear() === 2020 && new Date(t * 1000).getUTCMonth() === 3 ? -3 : v[i]));
  assert.equal(seasonalReading(days, below, 'D', undefined, win).none, 'zero', 'a month whose mean is below zero');
});

test('seasonal reading: the two deviation series, and every series whose unit says deviation, give no pattern in any window', () => {
  const index = json('../../data/prices/index.json');
  const deviations = index.filter((m) => /deviation/i.test(m.unit) && m.freq !== 'A').map((m) => m.id);
  assert.deepEqual(deviations.sort(), ['gscpi-m', 'igrea-m'], 'the two series the drawer calls deviations');
  for (const id of deviations) {
    const { x, v, freq } = loadFile(id);
    assert.ok(v.some((q) => q != null && q <= 0), `${id} crosses zero`);
    for (const years of [1, 5, 20, null]) {
      const win = { min: years == null ? x[0] : Math.max(x[0], x.at(-1) - years * 365.25 * DAY), max: x.at(-1) };
      assert.equal(seasonalReading(x, v, freq, runsOf(id), win).pattern, null, `${id}, ${years ?? 'all'}`);
    }
  }
});

/**
 * Every empty state of every monthly and daily series (and of three spreads built as the drawer builds them) at four windows is
 * true, by plain loops of this test's own: a 'short' window holds fewer than 36 first days of a month; a 'zero' one holds a monthly
 * value at or below zero in the window or the six months on each side; a 'gaps' one is neither and has a calendar month with fewer than
 * three usable months; and no series that has a pattern has a monthly value at or below zero in what it read.
 */
test('seasonal reading: over every series and four windows each empty state is true, and no pattern rests on a month at or below zero', () => {
  const index = json('../../data/prices/index.json');
  const series = index.filter((m) => m.freq !== 'A' && !/deviation/i.test(m.unit)).map((m) => ({ id: m.id, runs: m.annual, freq: m.freq, ...loadFile(m.id) }));
  const spread = (a, b, id) => {
    const A = loadFile(a);
    const B = new Map(loadFile(b).x.map((t, i) => [t, loadFile(b).v[i]]));
    const x = [];
    const v = [];
    A.x.forEach((t, i) => {
      if (A.v[i] != null && B.get(t) != null) {
        x.push(t);
        v.push(A.v[i] - B.get(t));
      }
    });
    return { id, runs: undefined, freq: A.freq, x, v };
  };
  series.push(spread('brent-m', 'dubai-m', 'brent-dubai'), spread('ttf-m', 'hh-m', 'ttf-hh'), spread('brent-d', 'wti-d', 'brent-wti-d'));
  const ym = (t) => yearOf(t) * 12 + calendarMonth(t);
  const seen = { short: 0, zero: 0, gaps: 0, pattern: 0 };
  for (const s of series) {
    for (const years of [1, 5, 20, null]) {
      const win = { min: years == null ? s.x[0] : Math.max(s.x[0], s.x.at(-1) - years * 365.25 * DAY), max: s.x.at(-1) };
      const got = seasonalReading(s.x, s.v, s.freq, s.runs, win);
      // plain loops: the monthly values (a daily series: the means of months with ten quotes), the first days of a month in the window
      const sum = new Map();
      const cnt = new Map();
      s.x.forEach((t, i) => {
        if (s.v[i] == null) return;
        sum.set(ym(t), (sum.get(ym(t)) ?? 0) + s.v[i]);
        cnt.set(ym(t), (cnt.get(ym(t)) ?? 0) + 1);
      });
      const mv = new Map([...sum].filter(([k]) => s.freq === 'M' || cnt.get(k) >= SEASON_MIN_QUOTES).map(([k, q]) => [k, q / cnt.get(k)]));
      const firsts = [];
      for (let k = ym(win.min) - 1; k <= ym(win.max) + 1; k++) {
        const t = Date.UTC(Math.floor(k / 12), k % 12, 1) / 1000;
        if (t >= win.min - 1 && t <= win.max + 1) firsts.push(k);
      }
      const nonpositive = [];
      for (let k = firsts[0] - 6; k <= firsts.at(-1) + 6; k++) if (mv.has(k) && !(mv.get(k) > 0)) nonpositive.push(k);
      const label = `${s.id} ${years ?? 'all'}`;
      if (got.pattern) {
        seen.pattern++;
        assert.ok(firsts.length >= 36 && !nonpositive.length, `${label}: a pattern needs 36 months and none at or below zero`);
      } else if (got.none === 'short') {
        seen.short++;
        assert.ok(firsts.length < 36, `${label}: short is shorter than three years of first days of a month (${firsts.length})`);
      } else if (got.none === 'zero') {
        seen.zero++;
        assert.ok(firsts.length >= 36 && nonpositive.length, `${label}: zero names a month at or below zero in what is read`);
      } else {
        seen.gaps++;
        assert.equal(got.none, 'gaps', label);
        assert.ok(firsts.length >= 36 && !nonpositive.length, `${label}: gaps is neither short nor zero`);
        const kept = new Map();
        for (const k of firsts) {
          if ((s.runs ?? []).some(([a, b]) => Math.floor(k / 12) >= a && Math.floor(k / 12) <= b)) continue;
          if ([...Array(13).keys()].every((j) => mv.has(k - 6 + j))) kept.set(k % 12, (kept.get(k % 12) ?? 0) + 1);
        }
        assert.ok([...Array(12).keys()].some((m) => (kept.get(m) ?? 0) < SEASON_MIN_YEARS), `${label}: some calendar month has fewer than three usable months`);
      }
    }
  }
  // the loop sees every state at least once on the files as they are (a state no file reaches would be tested by the made series above)
  assert.ok(seen.pattern > 0 && seen.short > 0 && seen.zero > 0, JSON.stringify(seen));
});

test('seasonal: hh-m, ttf-m, wheat-hrw-m and copper-m over windows of whole calendar years equal the plain loops, and nothing is typed', () => {
  for (const id of ['hh-m', 'ttf-m', 'wheat-hrw-m', 'copper-m']) {
    const doc = json(`../../data/prices/${id}.json`);
    const { x, v } = loadFile(id);
    const runs = runsOf(id);
    const last = yearOf(x.at(-1)) - 1;
    for (const [y0, y1] of [[last - 19, last], [last - 9, last], [last - 4, last - 1]]) {
      const win = { min: month(y0, 0), max: month(y1, 11) };
      const got = seasonalPattern(x, v, 'M', runs, win);
      const want = reference(x, v, 'M', runs, win);
      sameAs(got, want, `${id} ${y0} to ${y1}`);
      near(mean(got.index), 100, `${id}: the mean of the twelve`);
    }
    assert.equal(doc.freq, 'M');
  }
});

test('seasonal: hh-m over twenty whole calendar years: January and the lowest month are read from the loop, the module agrees', () => {
  const { x, v } = loadFile('hh-m');
  const last = yearOf(x.at(-1)) - 1;
  const win = { min: month(last - 19, 0), max: month(last, 11) };
  const want = reference(x, v, 'M', runsOf('hh-m'), win);
  const got = seasonalPattern(x, v, 'M', runsOf('hh-m'), win);
  const low = (p) => p.index.indexOf(Math.min(...p.index));
  assert.equal(low(got), low(want), 'the month with the lowest index');
  near(got.index[0], want.index[0], 'January');
  // the window is twenty years of ratios whose margins are read from the file: every year of it contributes
  assert.deepEqual([got.years, got.first, got.last], [20, last - 19, last]);
  // the design's own reading of its window (2006 to 2025) is compared in the report as a remark, never asserted here.
});

test('seasonal: hh-d, reduced by the loop to months with at least 10 quotes, equals the module', () => {
  const { x, v } = loadFile('hh-d');
  const last = yearOf(x.at(-1)) - 1;
  const win = { min: month(last - 14, 0), max: month(last, 11) };
  sameAs(seasonalPattern(x, v, 'D', undefined, win), reference(x, v, 'D', undefined, win), 'hh-d');
});

test('seasonal: the window decides the months, the file decides the margins', () => {
  const { x, v } = loadFile('hh-m');
  const last = yearOf(x.at(-1)) - 1;
  const narrow = seasonalPattern(x, v, 'M', runsOf('hh-m'), { min: month(last, 0), max: month(last, 11) });
  assert.equal(narrow, null, 'one year of a long file: one value a month');
  const wide = seasonalPattern(x, v, 'M', runsOf('hh-m'), { min: month(last - 4, 0), max: month(last, 11) });
  assert.ok(wide && wide.years === 5, 'five years in the window, five contribute');
});

// ---------------------------------------------------------------- the volatility of the window

/**
 * A made price series whose log returns are the given ones: the price after each return is the one before times e^r, from 100.
 * Two worked returns: +0.1 then -0.1, six times over, so that 12 returns stand in 13 months (January 2020 to January 2021).
 * Their mean is 0, the sum of their squares is 12 x 0.01 = 0.12, the sample variance is 0.12 / 11 = 0.0109090..., the standard
 * deviation 0.104447..., and times the square root of 12 (3.464101...) it is 0.361814..., that is 36.18 percent a year.
 * With n instead of n - 1 it would be 0.1 x 3.4641 = 34.64.
 */
const made = (returns) => returns.reduce((a, r) => [...a, a.at(-1) * Math.exp(r)], [100]);
const SWING = Array.from({ length: 12 }, (_, i) => (i % 2 === 0 ? 0.1 : -0.1));
const EVERYWHERE = { min: -1e12, max: 1e12 };

test('volatility: two returns of +0.1 and -0.1, six times over, give the sample standard deviation times the root of 12', () => {
  const v = made(SWING);
  assert.equal(v.length, 13);
  const got = volatility(months(13), v, 'M', EVERYWHERE);
  assert.equal(got.n, 12);
  near(got.value, 100 * Math.sqrt(0.12 / 11) * Math.sqrt(12), 'the hand-worked figure');
  assert.ok(Math.abs(got.value - 36.1814) < 1e-3, 'about 36.18 percent, worked above');
  assert.ok(Math.abs(got.value - 34.641) > 1, 'not the population standard deviation (n, not n - 1)');
  assert.equal(got.first, months(13)[0]);
  assert.equal(got.last, months(13)[12]);
});

test('volatility: a constant series gives 0, and a series that grows by one rate every month too (the returns are all alike)', () => {
  assert.equal(volatility(months(13), Array(13).fill(7), 'M', EVERYWHERE).value, 0);
  const g = volatility(months(13), made(Array(12).fill(0.02)), 'M', EVERYWHERE);
  assert.ok(g.value < 1e-9, 'the sample standard deviation of equal returns is 0');
});

test('volatility: fewer than 12 returns give null, 12 give a figure', () => {
  assert.equal(VOL_MIN_RETURNS, 12);
  assert.equal(volatility(months(12), made(SWING.slice(0, 11)), 'M', EVERYWHERE), null, '11 returns');
  assert.notEqual(volatility(months(13), made(SWING), 'M', EVERYWHERE), null, '12 returns');
});

test('volatility: a daily series uses the root of 252, not of 12', () => {
  const x = Array.from({ length: 13 }, (_, i) => i * DAY);
  const got = volatility(x, made(SWING), 'D', EVERYWHERE);
  near(got.value, 100 * Math.sqrt(0.12 / 11) * Math.sqrt(252), 'the same returns, annualised with 252');
  assert.equal(VOL_DAILY_PERIODS, 252);
  assert.equal(VOL_MONTHLY_PERIODS, 12);
  const m = volatility(months(13), made(SWING), 'M', EVERYWHERE);
  near(got.value / m.value, Math.sqrt(252 / 12), 'the ratio of the two annualisations');
});

test('volatility: an annual series gives null', () => {
  const x = Array.from({ length: 20 }, (_, i) => Date.UTC(2000 + i, 0, 1) / 1000);
  assert.equal(volatility(x, made(Array.from({ length: 19 }, (_, i) => (i % 2 ? 0.1 : -0.1))), 'A', EVERYWHERE), null);
  assert.deepEqual(volatilityOf({ meta: { id: 'a', name: 'A', freq: 'A' }, x, v: Array(20).fill(1) }, EVERYWHERE, false), { vol: null, note: VOL_NOTE_NONE });
});

test('volatility: a window that holds a value at or below zero gives null, whether the value is the first, a middle one or the last', () => {
  for (const bad of [0, -3]) {
    for (const at of [0, 6, 12]) {
      const v = made(SWING);
      v[at] = bad;
      assert.equal(volatility(months(13), v, 'M', EVERYWHERE), null, `a value of ${bad} at ${at}`);
    }
  }
  // the value at or below zero is outside the window: the window's own returns stand (the 12 months after it are positive)
  const v = [-5, ...made(SWING)];
  const win = { min: month(2020, 1), max: month(2021, 1) };
  assert.equal(volatility(months(14), v, 'M', win).n, 12);
  assert.equal(volatility(months(14), v, 'M', { min: month(2020, 0), max: month(2021, 1) }), null, 'the same series with the zero in view');
  // the statement says which of the two it is
  const d = { meta: { id: 'a', name: 'A', freq: 'M' }, x: months(14), v };
  assert.equal(volatilityOf(d, { min: month(2020, 0), max: month(2021, 1) }, false).note, VOL_NOTE_ZERO);
  assert.equal(volatilityOf({ ...d, v: made(SWING.slice(0, 5)) , x: months(6) }, EVERYWHERE, false).note, VOL_NOTE_FEW);
});

test('volatility: a missing value breaks the chain; no return is made across it, and nothing is filled in', () => {
  // 15 points, 14 returns when whole; the value at index 7 is missing: the returns of index 7 and 8 are gone, 12 remain
  const v = made([...SWING, 0.1, -0.1]);
  v[7] = null;
  const got = volatility(months(15), v, 'M', EVERYWHERE);
  assert.equal(got.n, 12);
  // the same value of a series with one more point missing leaves 10 returns: null
  v[3] = null;
  assert.equal(volatility(months(15), v, 'M', EVERYWHERE), null);
  // the returns used are those between neighbours: the standard deviation is that of the returns made by a plain loop
  const w = made([...SWING, 0.1, -0.1]);
  w[7] = null;
  const r = [];
  for (let i = 1; i < w.length; i++) if (w[i] != null && w[i - 1] != null) r.push(Math.log(w[i] / w[i - 1]));
  const m = mean(r);
  const sd = Math.sqrt(r.reduce((a, q) => a + (q - m) ** 2, 0) / (r.length - 1));
  near(volatility(months(15), w, 'M', EVERYWHERE).value, 100 * sd * Math.sqrt(12), 'the loop of the test');
});

test('volatility: a month the series does not carry breaks a monthly chain, a stretch of more than 7 days without a quote breaks a daily one', () => {
  const v = made([...SWING, 0.1, -0.1]);
  const x = months(15);
  x.splice(7);
  const x2 = [...x, ...months(16).slice(8)];
  assert.equal(x2.length, 15);
  assert.equal(volatility(x2, v, 'M', EVERYWHERE).n, 13, 'January to July, then September: of 14 returns the one across August is not made');
  // daily: 20 quotes a day apart, then a gap of 8 days, then 3 more: the return across the gap is not made, the rest are
  assert.equal(VOL_MAX_GAP_DAYS, 7);
  const dx = [...Array.from({ length: 20 }, (_, i) => i * DAY), ...[0, 1, 2].map((i) => (27 + i) * DAY)];
  const dv = made([...SWING, 0.1, -0.1, 0.1, -0.1, 0.1, -0.1, 0.1, -0.1, 0.1, -0.1, 0.1, -0.1]).slice(0, 23);
  assert.equal(volatility(dx, dv, 'D', EVERYWHERE).n, 19 + 2, 'across a gap of 8 days nothing is bridged');
  const dx7 = [...dx.slice(0, 20), ...[0, 1, 2].map((i) => (26 + i) * DAY)];
  assert.equal(volatility(dx7, dv, 'D', EVERYWHERE).n, 19 + 3, 'a stretch of 7 days is a return (a weekend and a holiday)');
});

test('volatility: the window bounds are respected, on the first and last observation both', () => {
  const x = months(25);
  const v = made(Array.from({ length: 24 }, (_, i) => (i % 2 ? -0.1 : 0.1)));
  // observations 5 to 17 (13 points, 12 returns) in view
  const got = volatility(x, v, 'M', { min: x[5], max: x[17] });
  assert.equal(got.n, 12);
  assert.equal(got.first, x[5]);
  assert.equal(got.last, x[17]);
  // one month fewer on either side leaves 11 returns
  assert.equal(volatility(x, v, 'M', { min: x[6], max: x[17] }), null);
  assert.equal(volatility(x, v, 'M', { min: x[5], max: x[16] }), null);
  // a wider window uses more returns, and its figure is of the returns in it
  assert.equal(volatility(x, v, 'M', EVERYWHERE).n, 24);
  // a series whose swings grow: the volatility of the early window is lower than that of the late one
  const grow = made(Array.from({ length: 24 }, (_, i) => (i % 2 ? -1 : 1) * (i < 12 ? 0.02 : 0.2)));
  assert.ok(volatility(x, grow, 'M', { min: x[0], max: x[12] }).value < volatility(x, grow, 'M', { min: x[12], max: x[24] }).value);
});

test('fmtVolatility: the nearest percent, and one decimal below 10 percent', () => {
  assert.equal(fmtVolatility(23.4), '23%');
  assert.equal(fmtVolatility(23.6), '24%');
  assert.equal(fmtVolatility(8.44), '8.4%');
  assert.equal(fmtVolatility(0), '0.0%');
  assert.equal(fmtVolatility(9.96), '10%', 'a figure that rounds up to 10 is written as a whole percent');
  assert.equal(fmtVolatility(10.2), '10%');
  assert.equal(fmtVolatility(1234.4), '1,234%');
});

/**
 * The volatility again, by plain loops: the observations in the window, in the order of the file, with their neighbours in the file;
 * a return between two neighbours that are both in view and both have a value (a month later for a monthly file, at most 7 days
 * later for a daily one). The variance is the textbook (sum of squares - n mean^2) / (n - 1), a form the module does not use.
 */
function volReference(x, v, freq, win) {
  const inView = (i) => x[i] >= win.min - 1 && x[i] <= win.max + 1;
  const r = [];
  let first = null;
  let last = null;
  for (let i = 0; i < x.length; i++) {
    if (!inView(i) || v[i] == null) continue;
    if (v[i] <= 0) return null;
    if (i === 0 || !inView(i - 1) || v[i - 1] == null) continue;
    const apart = freq === 'M' ? (yearOf(x[i]) * 12 + calendarMonth(x[i])) - (yearOf(x[i - 1]) * 12 + calendarMonth(x[i - 1])) === 1 : (x[i] - x[i - 1]) / DAY <= 7;
    if (!apart) continue;
    r.push(Math.log(v[i] / v[i - 1]));
    first ??= x[i - 1];
    last = x[i];
  }
  const n = r.length;
  if (n < 12) return null;
  const s1 = r.reduce((a, q) => a + q, 0);
  const s2 = r.reduce((a, q) => a + q * q, 0);
  const variance = (s2 - (s1 * s1) / n) / (n - 1);
  return { value: 100 * Math.sqrt(Math.max(variance, 0)) * Math.sqrt(freq === 'M' ? 12 : 252), n, first, last };
}
const sameVol = (got, want, msg) => {
  assert.ok(got && want, `${msg}: both give a figure`);
  near(got.value, want.value, `${msg}: the value`);
  assert.deepEqual([got.n, got.first, got.last], [want.n, want.first, want.last], `${msg}: the returns`);
};

test('copper-m over windows of the file: the module equals the loop of this test, and nothing is typed', () => {
  const { x, v } = loadFile('copper-m');
  const last = yearOf(x.at(-1)) - 1;
  for (const [y0, y1] of [[last - 19, last], [last - 9, last], [last - 2, last - 1], [yearOf(x[0]), yearOf(x[0]) + 4]]) {
    const win = { min: month(y0, 0), max: month(y1, 11) };
    sameVol(volatility(x, v, 'M', win), volReference(x, v, 'M', win), `copper-m ${y0} to ${y1}`);
  }
  // a window of the last 12 months of the file holds at most 11 returns: no figure
  const win = { min: x.at(-12), max: x.at(-1) };
  assert.equal(volReference(x, v, 'M', win), null);
  assert.equal(volatility(x, v, 'M', win), null);
  // and a longer window is not the same figure as a shorter one
  const a = volatility(x, v, 'M', { min: month(last - 19, 0), max: month(last, 11) });
  const b = volatility(x, v, 'M', { min: month(last - 4, 0), max: month(last, 11) });
  assert.notEqual(a.value, b.value);
});

test('brent-d over windows of the file: the module equals the loop of this test, with the root of 252', () => {
  const { x, v } = loadFile('brent-d');
  const end = x.at(-1);
  for (const days of [365, 5 * 365, 15 * 365]) {
    const win = { min: end - days * DAY, max: end };
    const want = volReference(x, v, 'D', win);
    assert.ok(want, `${days} days hold a figure`);
    sameVol(volatility(x, v, 'D', win), want, `brent-d ${days} days`);
  }
  const win = { min: end - 365 * DAY, max: end };
  const m = volatility(x, v, 'D', win);
  assert.ok(m.n > 200 && m.n < 300, 'about the trading days of a year');
});

test('wti-d: a window that holds the day of the negative price gives null, a window after it gives a figure', () => {
  const { x, v } = loadFile('wti-d');
  // the day(s) at or below zero are read from the file by a loop, not typed
  const bad = v.map((q, i) => (q != null && q <= 0 ? i : -1)).filter((i) => i >= 0);
  assert.ok(bad.length >= 1, 'the file holds a price at or below zero');
  const t = x[bad[0]];
  const around = { min: t - 400 * DAY, max: t + 400 * DAY };
  assert.equal(volReference(x, v, 'D', around), null);
  assert.equal(volatility(x, v, 'D', around), null);
  const d = { meta: { id: 'wti-d', name: 'WTI', freq: 'D' }, x, v };
  assert.equal(volatilityOf(d, around, false).note, VOL_NOTE_ZERO);
  const after = { min: x[bad.at(-1)] + DAY, max: x.at(-1) };
  const got = volatility(x, v, 'D', after);
  assert.ok(got, 'after the day, a figure');
  sameVol(got, volReference(x, v, 'D', after), 'wti-d after the negative price');
  const before = { min: x[0], max: t - DAY };
  sameVol(volatility(x, v, 'D', before), volReference(x, v, 'D', before), 'wti-d before it');
  // the window that ends on the day, and the one that starts on it, both hold it
  assert.equal(volatility(x, v, 'D', { min: x[0], max: t }), null);
  assert.equal(volatility(x, v, 'D', { min: t, max: x.at(-1) }), null);
});

test('volatilityOf: a deviation, an annual series and a window with too few returns each get a statement, never an instruction', () => {
  const d = { meta: { id: 'a', name: 'A', freq: 'M' }, x: months(13), v: made(SWING) };
  assert.deepEqual(volatilityOf(d, EVERYWHERE, true), { vol: null, note: VOL_NOTE_NONE }, 'a deviation crosses zero');
  const ok = volatilityOf(d, EVERYWHERE, false);
  assert.equal(ok.note, '');
  assert.equal(ok.vol.n, 12);
  for (const note of [VOL_NOTE_FEW, VOL_NOTE_NONE, VOL_NOTE_ZERO]) assert.doesNotMatch(note, /\b(click|tap|press|use|choose|select|try|zoom|widen)\b/i, note);
  assert.equal(VOL_NOTE_FEW, 'fewer than 12 returns');
  assert.equal(VOL_NOTE_NONE, 'not for this series');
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
  // the height of the drawer follows the box of its chart, not the number of series (the layout is in scripts/price-foot.test.mjs)
  assert.doesNotMatch(drawer, /pd-tall/);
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

// ---------------------------------------------------------------- the seasonal fold: source tests

const foldSrc = read('../src/components/SeasonalFold.tsx');
const block = drawer.slice(drawer.indexOf('function SeasonalBlock'), drawer.indexOf('/** What each charted price measures'));

test('the fold is closed on load, its state is the block\'s own, and its body is read the first time it opens', () => {
  assert.ok(block.length > 100, 'the block is found');
  assert.match(block, /const \[open, setOpen\] = useState\(false\)/, 'closed to begin with');
  assert.match(block, /<details class="pd-fold" open=\{open\} onToggle=/);
  assert.doesNotMatch(drawer, /<details[^>]*\sopen[\s>]/, 'no details element is born open');
  assert.match(block, /if \(!open \|\| body \|\| failed\) return;\s*\n\s*import\('\.\/SeasonalFold'\)/, 'the file is read when the fold is open, once');
  assert.equal(drawer.match(/import\('\.\/SeasonalFold'\)\.then/g)?.length, 1, 'one call (the type alias names the module too)');
  assert.doesNotMatch(drawer, /from '\.\/SeasonalFold'/, 'no static import of the body');
  assert.doesNotMatch(block, /\blazy\(/);
  assert.match(block, /d\.meta\.freq === 'A'\) return <div class="pd-fold pd-fold-none">\{SEASON_NOT_ANNUAL\}/, 'an annual series gets one muted line');
  assert.match(block, /if \(isDeviation\(d\.meta\)\) return <div class="pd-fold pd-fold-none">\{SEASON_NOT_DEVIATION\}<\/div>;/, 'a deviation series gets one muted line, by the rule the tile and the Index switch apply');
  assert.ok(block.indexOf('isDeviation(d.meta)') < block.indexOf('<details'), 'before the fold is drawn');
  assert.doesNotMatch(block, /\/deviation\/i/, 'the drawer\'s rule is written once');
  assert.match(drawer, /const isDeviation = \(m: PriceMeta\): boolean => \/deviation\/i\.test\(m\.unit\);/);
  assert.match(block, /\{SEASON_LABEL\}/);
  assert.equal(SEASON_LABEL, 'Seasonal pattern');
});

test('the fold reads the focused series of the displayed list over the window in view, and sits after the statistics and before the readout', () => {
  assert.match(drawer, /\{ready && fs && <SeasonalBlock d=\{fs\} color=\{colors\[fi\]\} win=\{win\} \/>\}/);
  assert.match(drawer, /const fs = ready \? data\[fi\] : null;/, 'fs is of `data`, the list after units and currency');
  assert.ok(drawer.indexOf('<SeasonalBlock d={fs}') < drawer.indexOf('<div class="pd-read"'), 'before the readout');
  assert.ok(drawer.indexOf('aria-label="Statistics for the visible range"') < drawer.indexOf('<SeasonalBlock d={fs}'), 'after the statistics');
  assert.doesNotMatch(block, /\bloaded[.[,)}]/, 'never the published series');
  assert.match(block, /x=\{d\.x\} v=\{d\.v\} freq=\{d\.meta\.freq\} annual=\{d\.meta\.annual\} win=\{win\} source=\{sourceLabel\(d\.meta\.s\)\}/);
});

test('the fold is not in the address, and the pattern is not a line of the chart', () => {
  for (const f of ['../src/lib/priceHash.ts', '../src/lib/store.ts']) assert.doesNotMatch(read(f), /season/i, `${f} knows nothing of the fold`);
  assert.doesNotMatch(drawer.slice(drawer.indexOf('const merged'), drawer.indexOf('const hoverRows')), /seasonalPattern|SeasonalBlock/, 'no rolling seasonal line on the chart');
  assert.doesNotMatch(drawer, /seasonalPattern/, 'the drawer computes nothing: the body does, when it is open');
});

test('SeasonalFold.tsx keeps nothing in the browser, types no colour, and describes the drawing for assistive technology without an instruction', () => {
  assert.doesNotMatch(foldSrc, /localStorage|sessionStorage|indexedDB/);
  assert.doesNotMatch(foldSrc, /#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(/, 'no colour literal: the series colour is a prop');
  assert.match(foldSrc, /style=\{\{ '--c': p\.color \}\}/);
  assert.match(foldSrc, /role="img" aria-label=\{label\}/);
  assert.match(foldSrc, /<p class="sr-only">\{pat\.index\.map\(/, 'the twelve values in words');
  assert.match(foldSrc, /highest \$\{MON\[top\]\}.*lowest \$\{MON\[bottom\]\}/, 'the label names the highest and the lowest month');
  assert.doesNotMatch(foldSrc, /\b(click|tap|press|hover over|use)\b/i, 'no sentence that tells the visitor what to do');
  assert.match(foldSrc, /computed by the Atlas from \{p\.source\}/);
  assert.match(foldSrc, /\{SEASON_MEASURE\}/);
  assert.match(foldSrc, /return <div class="pdf-none">\{SEASON_NONE\[read\.none\]\}<\/div>/, 'the fold says the reason the module gives');
  assert.equal(SEASON_MEASURE, "index of each month against the year's level (100 = no seasonal effect)");
  assert.doesNotMatch(foldSrc, /^import (?!type)[^\n]*from '\.\.\/lib\/(?!priceAnalysis)/m, 'the body reads the pattern from the module and nothing else');
});

test('the seasonal pattern keeps the module free of storage and colour, and its constants are written once', () => {
  assert.doesNotMatch(analysis, /localStorage|sessionStorage|indexedDB/);
  assert.doesNotMatch(analysis, /#[0-9a-fA-F]{3,8}\b/);
  assert.doesNotMatch(block, /Fewer than|\(100 = no seasonal effect\)/, 'the words are the module\'s');
  assert.doesNotMatch(foldSrc, /Fewer than|\(100 = no seasonal effect\)/);
});

// ---------------------------------------------------------------- the volatility tile: source tests

const single = drawer.slice(drawer.indexOf('{data.length <= 1 ? ('), drawer.indexOf('<div class="pd-st-g pd-st-cols">'));
const multi = drawer.slice(drawer.indexOf('<div class="pd-st-g pd-st-cols">'), drawer.indexOf('<SeasonalBlock d={fs}'));

test('the volatility tile is in the single-series statistics only, after High, and reads the displayed series over the window in view', () => {
  assert.ok(single.length > 200 && multi.length > 200, 'both blocks are found');
  assert.equal(drawer.match(/label=\{VOL_LABEL\}/g)?.length, 1, 'one tile');
  assert.ok(single.includes('label={VOL_LABEL}'), 'in the block of one series');
  assert.ok(single.indexOf('label="High"') < single.indexOf('label={VOL_LABEL}'), 'after High');
  assert.doesNotMatch(multi, /volat|VOL_|Volatility/i, 'the grid of several series is not changed');
  assert.match(drawer, /const volat = useMemo\(\(\) => \(fs && win && data\.length <= 1 \? volatilityOf\(fs, win, isDeviation\(fs\.meta\)\) : null\), \[fs, win, data\]\);/, 'the focused series of `data`, over `win`, one series only');
  assert.doesNotMatch(drawer, /volatilityOf\(loaded|volatility\(loaded/, 'never the published series: the volatility of the price in euros is not that of the price in dollars');
  assert.match(single, /title=\{VOL_TITLE\}/);
  assert.match(single, /value=\{volat\.vol \? fmtVolatility\(volat\.vol\.value\) : '—'\}/);
  assert.match(single, /unit=\{volat\.vol \? VOL_UNIT : undefined\}/);
  assert.match(single, /\$\{FREQ_WORD\[fs\.meta\.freq\]\} returns, \$\{fmtObsDate\(volat\.vol\.first, fs\.meta\.freq\)\} to \$\{fmtObsDate\(volat\.vol\.last, fs\.meta\.freq\)\}/, 'monthly or daily returns, from the first to the last observation used');
  assert.match(single, /: volat\.note/, 'the statement of the module when there is no figure');
});

test('the tile\'s words come from the module and are written once; the drawer draws no line and adds no axis for it', () => {
  assert.equal(VOL_LABEL, 'Volatility');
  assert.equal(VOL_UNIT, 'a year');
  assert.equal(VOL_TITLE, 'Standard deviation of the log returns between consecutive observations in the visible window, annualised (12 monthly or 252 daily periods a year)');
  assert.doesNotMatch(drawer, /Standard deviation|fewer than 12|not for this series|at or below zero/, 'the drawer holds none of the words');
  assert.doesNotMatch(drawer.slice(drawer.indexOf('const merged'), drawer.indexOf('const hoverRows')), /volat/i, 'no rolling line on the chart');
  assert.doesNotMatch(read('../src/lib/priceHash.ts') + read('../src/lib/store.ts'), /volat/i, 'nothing of it in the address');
});

test('the module: the sample standard deviation (n - 1), the gap is the chart\'s own, and nothing is stored or coloured', () => {
  const body = analysis.slice(analysis.indexOf('export function volatility('), analysis.indexOf('export function volatilityOf'));
  assert.match(body, /\/ \(r\.length - 1\)\)/, 'n - 1');
  assert.doesNotMatch(body, /\/ r\.length\)/, 'not the population form');
  assert.match(body, /freq === 'M' \? VOL_MONTHLY_PERIODS : VOL_DAILY_PERIODS/);
  assert.match(body, /if \(!\(q > 0\)\) return null;/, 'a value at or below zero in the window gives none');
  assert.match(body, /x\[i\] < lo/);
  assert.match(body, /x\[i\] > hi/);
  const prices = read('../src/lib/prices.ts');
  assert.equal(Number(prices.match(/export const GAP_DAYS = (\d+);/)[1]), VOL_MAX_GAP_DAYS, 'the stretch the chart does not join is the stretch no return is made across');
  assert.doesNotMatch(analysis, /localStorage|sessionStorage|indexedDB/);
  assert.doesNotMatch(analysis, /#[0-9a-fA-F]{3,8}\b/);
});

test('the tile takes a row of its own through one rule of the stylesheet, with no colour literal', () => {
  const css = read('../src/styles/drawers.css');
  assert.match(css, /\.pd-tile-wide \{\s*grid-column: 1 \/ -1;\s*\}/);
  assert.match(drawer, /props\.wide \? 'pd-tile pd-tile-wide' : 'pd-tile'/);
});
