/**
 * The 12-month average of the price drawer (src/lib/priceAnalysis.ts): `node web/scripts/price-analysis.test.mjs`.
 * The definition is worked by hand on small made series; on the published files every expected value comes from a loop of this
 * test's own that does not use the module. No price, no count of quotes and no number of days of a file is typed here.
 * Source tests keep the dash pattern in lib/palette.ts, the average out of the chips, the tiles and the CSV, and the drawer free of
 * browser storage.
 * The seasonal pattern (the same module, the fold in components/SeasonalFold.tsx) is worked on made series whose pattern is built in
 * the comments, and on the published files against a plain loop of this test's own that shares no code with the module.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { AVG_DAYS, AVG_DEFINITION, AVG_LABEL, AVG_MIN_QUOTES, AVG_MONTHS, AVG_SUFFIX, AVG_NOT_ANNUAL, SEASON_FEW, SEASON_LABEL, SEASON_MEASURE, SEASON_MIN_QUOTES, SEASON_MIN_YEARS, SEASON_NOT_ANNUAL, averageGaps, averageOf, movingAverage12, seasonalPattern } from '../src/lib/priceAnalysis.ts';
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

test('seasonal: a month with a missing neighbour is left out, with its 12 neighbours; a value that is not above zero is a hole too', () => {
  const x = monthsFrom(2018, 72);
  const clean = x.map((_, i) => SHAPE[i % 12]);
  const plain = seasonalPattern(x, clean, 'M', undefined, SIX);
  // a value ten times too large in the middle moves the pattern; the month with no value (or 0, or below) leaves out the 13 months that read it
  const loud = clean.slice();
  loud[30] = 10 * loud[30];
  const moved = seasonalPattern(x, loud, 'M', undefined, SIX);
  assert.ok(SHAPE.some((q, m) => Math.abs(moved.index[m] - q) > 1), 'the control: the outlier is felt');
  for (const hole of [null, 0, -5]) {
    const v = clean.slice();
    v[30] = hole;
    const p = seasonalPattern(x, v, 'M', undefined, SIX);
    assert.ok(p, `with ${hole} the calendar months still have three values`);
    plain.index.forEach((q, m) => near(p.index[m], q, `${hole}: month ${m}`));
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
  assert.match(foldSrc, /return <div class="pdf-none">\{SEASON_FEW\}<\/div>/);
  assert.equal(SEASON_MEASURE, "index of each month against the year's level (100 = no seasonal effect)");
  assert.doesNotMatch(foldSrc, /^import (?!type)[^\n]*from '\.\.\/lib\/(?!priceAnalysis)/m, 'the body reads the pattern from the module and nothing else');
});

test('the seasonal pattern keeps the module free of storage and colour, and its constants are written once', () => {
  assert.doesNotMatch(analysis, /localStorage|sessionStorage|indexedDB/);
  assert.doesNotMatch(analysis, /#[0-9a-fA-F]{3,8}\b/);
  assert.doesNotMatch(block, /Fewer than|\(100 = no seasonal effect\)/, 'the words are the module\'s');
  assert.doesNotMatch(foldSrc, /Fewer than|\(100 = no seasonal effect\)/);
});
