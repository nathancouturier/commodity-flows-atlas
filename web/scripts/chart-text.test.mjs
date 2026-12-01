/**
 * The paragraph that says what a chart shows (src/lib/chartText.ts) against every series the atlas draws: `node web/scripts/chart-text.test.mjs`.
 *
 * Every lane file of data/freight/lanes (the lanes with two years or more of history), data/freight/routes.json, every file of
 * data/freight/portwatch and every port file of data/freight/port-traffic is read when the test runs (the weekly jobs rewrite the last
 * two). For each series, over all the points and over the last three years (the window of the "3Y" button), the test finds the first,
 * last, lowest and highest value and the earliest index of a tie by a loop and a sort of its own, builds the sentence from them with
 * `String` as the number format, and compares it with the module's. The test holds no figure of the data: nothing is counted that a
 * job can change. The rules the files may not exercise (a missing value, a window with nothing in it, ties, estimates) are tested on
 * documents the test makes.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { facts, sumSeries, summary, windowOf } from '../src/lib/chartText.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const data = path.resolve(here, '../../data/freight');
const read = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const jsonIn = (dir, re = /\.json$/) => (fs.existsSync(path.join(data, dir)) ? fs.readdirSync(path.join(data, dir)).filter((f) => re.test(f)).sort().map((f) => read(path.join(data, dir, f))) : []);

const YEAR = 365.25 * 86400;
const WEEK = 7 * 86400;
const finite = (v) => typeof v === 'number' && Number.isFinite(v);
const iso = (t) => new Date(t * 1000).toISOString().slice(0, 10);
const yearOf = (t) => String(new Date(t * 1000).getUTCFullYear());

/** The sentence, built from numbers of the test's own: a sort, not the module's single pass. */
function expected({ x, series, lo, hi, total, est, unit, prefix = '', date }) {
  const at = (i) => `${prefix}${date(x[i])}`;
  const value = (i) => {
    if (!total) return series[0].values[i];
    const vs = series.map((s) => s.values[i]).filter(finite);
    return vs.length ? vs.reduce((a, b) => a + b, 0) : null;
  };
  const pts = [];
  for (let i = lo; i <= hi; i++) if (finite(value(i))) pts.push({ i, v: value(i) });
  if (!pts.length) return 'No values.';
  const first = pts[0];
  const last = pts[pts.length - 1];
  const low = [...pts].sort((a, b) => a.v - b.v || a.i - b.i)[0];
  const high = [...pts].sort((a, b) => b.v - a.v || a.i - b.i)[0];
  const u = unit ? ` ${unit}` : '';
  const w = (p) => `${String(p.v)}${u} (${at(p.i)})`;
  const flagged = est ? pts.filter((p) => est[p.i]).length : 0;
  const tail = flagged === 0 ? '' : flagged === 1 ? ' One of the values is an Atlas estimate.' : ` ${flagged} of the values are Atlas estimates.`;
  if (pts.length === 1) return `One value: ${w(last)}.${tail}`;
  const parts = total && series.length > 1 ? series.filter((s) => finite(s.values[last.i])).map((s) => `${s.label.toLowerCase()} ${String(s.values[last.i])}`) : [];
  return `${pts.length} values, ${at(first.i)} to ${at(last.i)}. Latest${total ? ' total' : ''} ${w(last)}${parts.length ? `: ${parts.join(', ')}` : ''}. Lowest ${w(low)}. Highest ${w(high)}.${tail}`;
}

/** The inclusive indexes of the points of x inside [min, max] (a second of tolerance), by a plain loop; null when none. */
function indexes(x, min, max) {
  const hit = [];
  x.forEach((t, i) => {
    if (t >= min - 1 && t <= max + 1) hit.push(i);
  });
  return hit.length ? [hit[0], hit[hit.length - 1]] : null;
}

const formats = { num: (v) => String(v), numTotal: (v) => String(v) };

/** Compares the module with the test's sentence over all the points and over the last three years. Returns how many sentences were compared. */
function check(name, { x, series, total, est, unit, prefix, date }) {
  let n = 0;
  const xMax = x[x.length - 1];
  for (const [label, min] of [['all', x[0]], ['3Y', Math.max(x[0], xMax - 3 * YEAR)]]) {
    const w = indexes(x, min, xMax);
    assert.ok(w, `${name}: no point in the window ${label}`);
    const got = summary({ x, series, from: w[0], to: w[1], total, est, unit, datePrefix: prefix, date, ...formats });
    assert.equal(got, expected({ x, series, lo: w[0], hi: w[1], total, est, unit, prefix, date }), `${name} (${label})`);
    // the module's own window rule finds the same points
    assert.deepEqual(windowOf(x, min, xMax), w, `${name}: windowOf (${label})`);
    n++;
  }
  return n;
}

test('every annual history of a lane file reads as the test computes it', () => {
  let checked = 0;
  for (const file of jsonIn('lanes').filter((d) => Array.isArray(d.lanes) && Array.isArray(d.years))) {
    const x = file.years.map((y) => Date.UTC(y, 0, 1) / 1000);
    for (const lane of file.lanes) {
      if (!Array.isArray(lane.hist) || lane.hist.length < 2) continue;
      assert.equal(lane.hist.length, file.years.length, `${lane.id}: one value per year`);
      const est = file.years.map((y) => file.s === 'atlas' || lane.histFlags?.[String(y)] === 'est');
      checked += check(lane.id, { x, series: [{ label: 'Volume', values: lane.hist }], est, unit: file.unit, date: yearOf });
    }
  }
  assert.ok(checked > 0, 'no lane file was read');
});

test('every corridor history of routes.json reads as the test computes it', () => {
  const routes = fs.existsSync(path.join(data, 'routes.json')) ? read(path.join(data, 'routes.json')) : [];
  let checked = 0;
  for (const r of routes) {
    if (!Array.isArray(r.history) || r.history.length < 2) continue;
    const x = r.history.map((h) => Date.UTC(h.y, 0, 1) / 1000);
    checked += check(r.id, { x, series: [{ label: 'Volume', values: r.history.map((h) => h.v) }], unit: r.historyUnit ?? '', date: yearOf });
  }
  assert.ok(checked > 0, 'no route has a history');
});

test('every passage file reads as the test computes it, in vessels and in tonnes, as a stack of four ship types', () => {
  let checked = 0;
  for (const doc of jsonIn('portwatch').filter((d) => Array.isArray(d.tanker))) {
    const t0 = Date.parse(`${doc.start}T00:00:00Z`) / 1000;
    const x = doc.tanker.map((_, i) => t0 + i * WEEK);
    for (const [mode, src] of [['vessels', doc], ['tonnes', doc.vol]]) {
      if (!src || !Array.isArray(src.tanker)) continue;
      const series = [['Tanker', 'tanker'], ['Dry bulk', 'dry'], ['Container', 'container'], ['Other', 'other']].map(([label, k]) => ({ label, values: src[k] }));
      checked += check(`${doc.id} ${mode}`, { x, series, total: true, unit: mode === 'vessels' ? 'vessels/day' : 'Mt/day', prefix: 'week of ', date: iso });
    }
  }
  assert.ok(checked > 0, 'no passage file was read');
});

test('every port file reads as the test computes it, for calls, exports and imports', () => {
  let checked = 0;
  for (const doc of jsonIn('port-traffic', /^(port|fso)\d+\.json$/)) {
    const t0 = Date.parse(`${doc.start}T00:00:00Z`) / 1000;
    const x = doc.calls.tanker.map((_, i) => t0 + i * WEEK);
    for (const m of ['calls', 'exports', 'imports']) {
      const series = [['Tanker', 'tanker'], ['Dry bulk', 'dry'], ['Container', 'container'], ['Other', 'other']].map(([label, k]) => ({ label, values: doc[m][k] }));
      checked += check(`${doc.id} ${m}`, { x, series, total: true, unit: m === 'calls' ? 'calls/week' : 'kt/week', prefix: 'week of ', date: iso });
    }
  }
  assert.ok(checked > 0, 'no port file was read');
});

// ---------------------------------------------------------------- the rules, on documents the test makes
const X = [0, 1, 2, 3, 4].map((k) => Date.UTC(2020 + k, 0, 1) / 1000);
const one = (values, extra = {}) => summary({ x: X, series: [{ label: 'Volume', values }], date: yearOf, ...formats, ...extra });

test('a missing value and NaN are skipped; a point with no value is never the latest', () => {
  assert.equal(one([1, 5, NaN, null, null]), '2 values, 2020 to 2021. Latest 5 (2021). Lowest 1 (2020). Highest 5 (2021).');
  assert.equal(one([null, NaN, 4, 2, null]), '2 values, 2022 to 2023. Latest 2 (2023). Lowest 2 (2023). Highest 4 (2022).');
  assert.deepEqual(facts([null, NaN, 4, 2, null]), { n: 2, first: { i: 2, v: 4 }, last: { i: 3, v: 2 }, low: { i: 3, v: 2 }, high: { i: 2, v: 4 } });
});

test('no value at all, an empty window and an empty series read "No values."', () => {
  assert.equal(one([null, null, null, null, null]), 'No values.');
  assert.equal(one([NaN, NaN, NaN, NaN, NaN]), 'No values.');
  assert.equal(one([1, 2, 3, 4, 5], { from: 0, to: -1 }), 'No values.');
  assert.equal(one([1, 2, 3, 4, 5], { from: 3, to: 2 }), 'No values.');
  assert.equal(one([null, null, 3, 4, 5], { from: 0, to: 1 }), 'No values.');
  assert.equal(summary({ x: [], series: [{ label: 'Volume', values: [] }], date: yearOf, ...formats }), 'No values.');
  assert.equal(summary({ x: X, series: [], date: yearOf, ...formats }), 'No values.');
});

test('a window of one value names it, with its unit and date', () => {
  assert.equal(one([1, 2, 3, 4, 5], { from: 2, to: 2, unit: 'Mt' }), 'One value: 3 Mt (2022).');
  assert.equal(one([null, 2, null, 4, 5], { from: 0, to: 2, unit: 'Mt' }), 'One value: 2 Mt (2021).');
  assert.equal(one([7, null, null, null, null]), 'One value: 7 (2020).');
});

test('of equal values the earliest is named, for the lowest and for the highest', () => {
  assert.equal(one([5, 1, 5, 1, 3]), '5 values, 2020 to 2024. Latest 3 (2024). Lowest 1 (2021). Highest 5 (2020).');
  assert.equal(one([2, 2, 2, 2, 2]), '5 values, 2020 to 2024. Latest 2 (2024). Lowest 2 (2020). Highest 2 (2020).');
  assert.deepEqual(facts([3, 9, 9, 1, 1]).high, { i: 1, v: 9 });
  assert.deepEqual(facts([3, 9, 9, 1, 1]).low, { i: 3, v: 1 });
});

test('a window that starts before the first point or ends after the last is held to the points', () => {
  const a = one([1, 2, 3, 4, 5], { from: -10, to: 99 });
  assert.equal(a, one([1, 2, 3, 4, 5]));
  assert.equal(a, '5 values, 2020 to 2024. Latest 5 (2024). Lowest 1 (2020). Highest 5 (2024).');
  assert.equal(one([1, 2, 3, 4, 5], { from: 3, to: 99 }), '2 values, 2023 to 2024. Latest 5 (2024). Lowest 4 (2023). Highest 5 (2024).');
  assert.equal(one([1, 2, 3, 4, 5], { to: 1 }), '2 values, 2020 to 2021. Latest 2 (2021). Lowest 1 (2020). Highest 2 (2021).');
});

test('the unit follows each value; the prefix goes before every date and changes nothing else', () => {
  const plain = one([1, 2, 3, 4, 5], { unit: 'Mt' });
  assert.equal(plain, '5 values, 2020 to 2024. Latest 5 Mt (2024). Lowest 1 Mt (2020). Highest 5 Mt (2024).');
  const prefixed = one([1, 2, 3, 4, 5], { unit: 'Mt', datePrefix: 'week of ' });
  assert.equal(prefixed, '5 values, week of 2020 to week of 2024. Latest 5 Mt (week of 2024). Lowest 1 Mt (week of 2020). Highest 5 Mt (week of 2024).');
  assert.equal(prefixed.replaceAll('week of ', ''), plain);
  assert.equal(one([1, null, null, null, null], { datePrefix: 'week of ' }), 'One value: 1 (week of 2020).');
});

test('estimates: one, several, and a flagged point with no value is not counted', () => {
  const v = [1, 2, 3, 4, 5];
  assert.equal(one(v, { est: [false, false, true, false, false] }), '5 values, 2020 to 2024. Latest 5 (2024). Lowest 1 (2020). Highest 5 (2024). One of the values is an Atlas estimate.');
  assert.equal(one(v, { est: [true, false, true, false, true] }), '5 values, 2020 to 2024. Latest 5 (2024). Lowest 1 (2020). Highest 5 (2024). 3 of the values are Atlas estimates.');
  assert.equal(one(v, { est: [true, true, true, true, true] }).endsWith(' 5 of the values are Atlas estimates.'), true);
  // the flags of points without a value (an atlas file flags every year) do not count
  assert.equal(one([1, null, 3, null, null], { est: [true, true, true, true, true] }).endsWith(' 2 of the values are Atlas estimates.'), true);
  assert.equal(one([1, null, NaN, null, null], { est: [false, true, true, true, true] }), 'One value: 1 (2020).');
  assert.equal(one([1, null, NaN, null, null], { est: [true, true, true, true, true] }), 'One value: 1 (2020). One of the values is an Atlas estimate.');
  // only the window is counted
  assert.equal(one(v, { est: [true, true, false, false, false], from: 2 }).includes('Atlas estimate'), false);
  assert.equal(one(v, { est: [false, false, false, false, false] }).includes('Atlas estimate'), false);
});

test('the number format takes the point: an estimated point is written as the readout writes it', () => {
  const num = (v, i) => (i === 2 ? `~${v}` : String(v));
  assert.equal(one([1, 2, 3, 4, 5], { num }), '5 values, 2020 to 2024. Latest 5 (2024). Lowest 1 (2020). Highest 5 (2024).');
  assert.equal(one([1, 2, 30, 4, 5], { num }), '5 values, 2020 to 2024. Latest 5 (2024). Lowest 1 (2020). Highest ~30 (2022).');
  assert.equal(one([1, 2, 3, 4, 5], { num, from: 2, to: 2 }), 'One value: ~3 (2022).');
});

const stack = (a, b, c) => [
  { label: 'Tanker', values: a },
  { label: 'Dry bulk', values: b },
  { label: 'Container', values: c },
];
const stacked = (series, extra = {}) => summary({ x: X, series, total: true, unit: 'v/day', date: yearOf, num: (v) => `<${v}>`, numTotal: (v) => `[${v}]`, ...extra });

test('a stack speaks of its total, with the parts of the latest point; a total over no value is left out', () => {
  assert.deepEqual(sumSeries(stack([1, null, null], [2, null, 5], [3, null, null])), [6, null, 5]);
  assert.deepEqual(sumSeries([]), []);
  assert.equal(
    stacked(stack([1, 2, null, 4, 5], [1, 1, null, 1, 1], [0, 0, null, 0, null])),
    '4 values, 2020 to 2024. Latest total [6] v/day (2024): tanker <5>, dry bulk <1>. Lowest [2] v/day (2020). Highest [6] v/day (2024).',
  );
  // the point with no value in any series is not a point of the total, and a zero is a value
  assert.equal(stacked(stack([null, null, null, 0, 0], [null, null, null, 0, 0], [null, null, null, 0, 0])), '2 values, 2023 to 2024. Latest total [0] v/day (2024): tanker <0>, dry bulk <0>, container <0>. Lowest [0] v/day (2023). Highest [0] v/day (2023).');
  assert.equal(stacked(stack([null, null], [null, null], [null, null])), 'No values.');
  // the latest total is the last point with a value
  assert.ok(stacked(stack([1, 2, 3, null, null], [1, 1, 1, null, null], [0, 0, 0, null, null])).includes('Latest total [4] v/day (2022): tanker <3>, dry bulk <1>, container <0>.'));
  assert.equal(stacked(stack([1, 2, 3, null, null], [1, 1, 1, null, null], [0, 0, 0, null, null]), { from: 3, to: 4 }), 'No values.');
});

test('the estimates of a stack are counted over the points that have a total', () => {
  const s = stack([1, 2, null, 4, 5], [1, 1, null, 1, 1], [0, 0, null, 0, null]);
  assert.ok(stacked(s, { est: [true, true, true, false, false] }).endsWith(' 2 of the values are Atlas estimates.'));
});

test('windowOf: inclusive indexes, a second of tolerance, null when no point', () => {
  const x = [100, 200, 300, 400];
  assert.deepEqual(windowOf(x, 200, 300), [1, 2]);
  assert.deepEqual(windowOf(x, 0, 1000), [0, 3]);
  assert.deepEqual(windowOf(x, 199, 301), [1, 2]);
  assert.deepEqual(windowOf(x, 200.9, 299.1), [1, 2]);
  assert.deepEqual(windowOf(x, 201, 299), [1, 2]);
  assert.equal(windowOf(x, 202, 298), null);
  assert.deepEqual(windowOf(x, 201.5, 400), [2, 3]);
  assert.deepEqual(windowOf(x, 150, 199.5), [1, 1]);
  assert.equal(windowOf(x, 500, 600), null);
  assert.equal(windowOf([], 0, 1), null);
});

test('the module is a pure function of its input: the same input gives the same words', () => {
  const input = { x: X, series: [{ label: 'Volume', values: [3, 1, 4, 1, 5] }], date: yearOf, ...formats };
  const before = JSON.stringify(input.series);
  assert.equal(summary(input), summary(input));
  assert.equal(JSON.stringify(input.series), before);
});
