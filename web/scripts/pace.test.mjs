/**
 * The "US export inspections" block (lib/pace.ts, components/PaceBlock.tsx, styles/pace.css). The module has no import, so Node runs the TypeScript
 * file as it is. The files of data/commodities/pace/ and data/commodities/history/ are read as published and only what holds for every state the
 * weekly job can leave them in is asserted; no figure and no week count is typed: every number below is recounted from the files with plain
 * arithmetic that does not use the module's own functions, or comes from a file made in the test.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import {
  AVERAGE_YEARS, MIN_AVERAGE_YEARS, MIN_WEEKS, PACE_PAGES, calibration, cumulative, dateText, dayText, kindWord, monthBars, monthsText, monthsTitle,
  paceCurves, paceHeadline, paceRows, usdaFor, usdaLineLabel, usdaName, usdaOf, weekDate, weekNumber, yearWeeks,
} from '../src/lib/pace.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '../..');
const rd = (...p) => JSON.parse(fs.readFileSync(path.join(root, ...p), 'utf8'));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const DAY = 86400000;
const t = (iso) => Date.parse(`${iso}T00:00:00Z`);
const iso = (ms) => new Date(ms).toISOString().slice(0, 10);
const sum = (a) => a.reduce((x, y) => x + y, 0);
const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 1e-9, `${msg}: ${a} against ${b}`);
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const long = (d) => `${Number(d.slice(8))} ${MON[Number(d.slice(5, 7)) - 1]} ${d.slice(0, 4)}`;

const ids = fs.readdirSync(path.join(root, 'data/commodities/pace')).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)).sort();
const files = Object.fromEntries(ids.map((id) => [id, rd('data/commodities/pace', `${id}.json`)]));
const usdaOfPage = (id) => usdaOf(rd('data/commodities/history', `${id}.json`));

/** A file made in a test: `years` is [label, first Thursday, weekly kt, done]. */
const made = (years, through) => ({
  through: through ?? iso(t(years[years.length - 1][1]) + 7 * DAY * (years[years.length - 1][2].length - 1)),
  my: years.map(([y, first, w, done]) => ({ y, first, w, done })),
});
/** The number of weeks of a year counted by walking: the year of the first Thursday's month, to the first Thursday on or after its last day. */
function walkedWeeks(first) {
  const f = new Date(t(first));
  const last = Date.UTC(f.getUTCFullYear() + 1, f.getUTCMonth(), 1) - DAY;
  let n = 1;
  for (let d = t(first); d < last; d += 7 * DAY) n++;
  return n;
}
const ramp = (n, k) => Array.from({ length: n }, (_, i) => k + ((i * 7 + k) % 5));

test('the pages with a pace file are the pages the block opens on, and each file is as the job writes it', () => {
  assert.deepEqual([...PACE_PAGES].sort(), ids, 'PACE_PAGES is the set of the files of data/commodities/pace');
  for (const id of ids) {
    const f = files[id];
    assert.ok(f.my.length >= 1, `${id}: a year`);
    for (const y of f.my) {
      assert.equal(new Date(t(y.first)).getUTCDay(), 4, `${id} ${y.y}: the first week ends on a Thursday`);
      assert.ok(y.w.length >= 1 && y.w.every((v) => typeof v === 'number' && v >= 0 && Number.isFinite(v)), `${id} ${y.y}: every week is a number, a zero week is 0 and never a gap`);
    }
    const last = f.my[f.my.length - 1];
    assert.equal(iso(t(last.first) + 7 * DAY * (last.w.length - 1)), f.through, `${id}: the newest year runs to through`);
    assert.equal(weekNumber(last.first, f.through), last.w.length, `${id}: the week number of through is the length of the newest year`);
    for (const y of f.my.filter((x) => x.done)) assert.equal(y.w.length, walkedWeeks(y.first), `${id} ${y.y}: a year that is done has all the weeks the calendar gives it`);
    for (const y of f.my.slice(0, -1)) assert.ok(y.done, `${id} ${y.y}: only the newest year can be unfinished`);
  }
});

test('the weeks of a year are derived from its first Thursday: 52, 53 and 54 weeks as the calendar gives them', () => {
  for (const first of ['2026-09-03', '2023-09-07', '2023-06-01', '2024-06-06', '2021-09-02', '2022-09-01', '2020-09-03']) {
    assert.equal(yearWeeks(first), walkedWeeks(first), `a year whose first week ends ${first}`);
  }
  assert.equal(new Date(t('2026-09-03')).getUTCDay(), 4);
  assert.ok(yearWeeks('2026-09-03') > 52, 'a year whose first Thursday is the 3rd has a 53rd week');
  assert.equal(weekDate('2026-09-03', 52), iso(t('2026-09-03') + 52 * 7 * DAY));
  assert.equal(weekNumber('2026-09-03', weekDate('2026-09-03', 52)), 53, 'the week number of the 53rd Thursday is 53');
  assert.equal(weekNumber('2026-09-03', '2026-09-03'), 1);
});

test('the cumulative equals a naive running sum of the weeks', () => {
  for (const id of ids) {
    for (const y of files[id].my) {
      const c = cumulative(y.w);
      let s = 0;
      y.w.forEach((v, i) => {
        s += v;
        near(c[i], s, `${id} ${y.y} week ${i + 1}`);
      });
    }
    const c = paceCurves(files[id], usdaOfPage(id));
    const cur = files[id].my[files[id].my.length - 1];
    let s = 0;
    cur.w.forEach((v, i) => {
      s += v;
      near(c.thisYear[i], s / 1000, `${id}: this year's curve, week ${i + 1}, in million tonnes`);
    });
    assert.ok(c.thisYear.slice(cur.w.length).every((v) => v === null), `${id}: nothing is drawn after through`);
    assert.equal(c.x.length, Math.max(yearWeeks(cur.first), cur.w.length));
    assert.equal(c.x[0], cur.first);
  }
});

test("last year's value at the week number equals the sum of its first n weeks", () => {
  for (const id of ids) {
    const f = files[id];
    const c = paceCurves(f, usdaOfPage(id));
    if (f.my.length < 2) {
      assert.equal(c.lastYear, null);
      continue;
    }
    const prev = f.my[f.my.length - 2];
    assert.equal(c.prev, prev.y);
    for (let n = 1; n <= c.x.length; n++) {
      const v = c.lastYear[n - 1];
      if (n > prev.w.length) assert.equal(v, null, `${id}: past the last week of ${prev.y}`);
      else near(v, sum(prev.w.slice(0, n)) / 1000, `${id}: ${prev.y} to week ${n}`);
    }
  }
});

test('the average is the mean of the five done years before the newest, at the same week number', () => {
  for (const id of ids) {
    const f = files[id];
    const c = paceCurves(f, usdaOfPage(id));
    const set = f.my.slice(0, -1).filter((y) => y.done).slice(-5);
    assert.deepEqual(c.averageYears, set.map((y) => y.y), `${id}: the years of the average`);
    if (set.length < 3) {
      assert.equal(c.average, null);
      continue;
    }
    for (let n = 1; n <= c.x.length; n++) {
      const have = set.filter((y) => y.w.length >= n);
      const v = c.average[n - 1];
      if (have.length < 3) assert.equal(v, null, `${id}: week ${n} has fewer than three years`);
      else near(v, sum(have.map((y) => sum(y.w.slice(0, n)))) / have.length / 1000, `${id}: the average at week ${n}`);
    }
  }
});

test('the average uses at most the five latest done years, whatever the file holds', () => {
  const years = Array.from({ length: 8 }, (_, i) => [`${2018 + i}/${19 + i}`, `${2018 + i}-09-06`, ramp(52, i * 3 + 1), i < 7]);
  const f = made(years.map(([y, first, w, done]) => [y, first, w, done]));
  // a made file need not start on a Thursday for the arithmetic of the curves: give it real Thursdays
  f.my.forEach((y) => {
    const d = new Date(t(y.first));
    y.first = iso(t(y.first) + ((4 - d.getUTCDay() + 7) % 7) * DAY);
  });
  const c = paceCurves(f, null);
  const done = f.my.slice(0, -1).filter((y) => y.done);
  assert.equal(c.averageYears.length, 5, 'five years, not six');
  assert.deepEqual(c.averageYears, done.slice(-5).map((y) => y.y));
  const n = 20;
  near(c.average[n - 1], sum(done.slice(-5).map((y) => sum(y.w.slice(0, n)))) / 5 / 1000, 'the mean of the five latest');
  assert.ok(Math.abs(c.average[n - 1] - sum(done.slice(-6).map((y) => sum(y.w.slice(0, n)))) / 6 / 1000) > 1e-6, 'the file is made so that a sixth year would change the mean');
  assert.equal(AVERAGE_YEARS, 5);
});

test('the average is absent with fewer than three done years, and a year that is not done is never in it', () => {
  const two = made([['2023/24', '2023-09-07', ramp(52, 1), true], ['2024/25', '2024-09-05', ramp(52, 2), true], ['2025/26', '2025-09-04', ramp(30, 3), false]]);
  assert.equal(paceCurves(two, null).average, null, 'two done years');
  assert.deepEqual(paceCurves(two, null).averageYears, ['2023/24', '2024/25']);
  const three = made([['2022/23', '2022-09-01', ramp(52, 4), true], ...two.my.map((y) => [y.y, y.first, y.w, y.done])]);
  const c3 = paceCurves(three, null);
  assert.ok(c3.average, 'three done years');
  assert.equal(c3.average.length, c3.x.length);
  near(c3.average[9], sum(three.my.slice(0, 3).map((y) => sum(y.w.slice(0, 10)))) / 3 / 1000, 'the mean of the three');
  // a year before the newest that is not done is left out
  const hole = made([['2021/22', '2021-09-02', ramp(52, 5), true], ['2022/23', '2022-09-01', ramp(52, 6), true], ['2023/24', '2023-09-07', ramp(20, 7), false], ['2024/25', '2024-09-05', ramp(40, 8), false]]);
  assert.deepEqual(paceCurves(hole, null).averageYears, ['2021/22', '2022/23']);
  assert.equal(MIN_AVERAGE_YEARS, 3);
});

test("the USDA's number is found by the label of the year, not by the kind and not by the position", () => {
  const f = made([['2024/25', '2024-09-05', ramp(52, 1), true], ['2025/26', '2025-09-04', ramp(52, 2), true], ['2026/27', '2026-09-03', ramp(10, 3), false]]);
  // the series is in another order than the file, with a forecast on the middle year and a null where the newest year's number would be by position
  const usda = { labels: ['2026/27', '2024/25', '2025/26', '2027/28'], kinds: ['forecast', null, 'estimate', 'forecast'], values: [80, 70, 75, 99] };
  const c = paceCurves(f, usda);
  assert.equal(c.target, 80, 'the label 2026/27 is the first of the series, the third of the file');
  assert.equal(c.targetKind, 'forecast');
  assert.deepEqual(c.years.map((y) => [y.y, y.usda, y.kind]), [['2024/25', 70, null], ['2025/26', 75, 'estimate'], ['2026/27', 80, 'forecast']]);
  // by kind: the one forecast of the series that is not the newest year's would be wrong
  const other = { labels: ['2025/26', '2026/27'], kinds: ['forecast', 'estimate'], values: [75, 81] };
  assert.equal(paceCurves(f, other).target, 81);
  assert.equal(paceCurves(f, other).targetKind, 'estimate');
  assert.equal(usdaFor(usda, '2030/31'), null, 'a label the series does not hold');
  assert.equal(usdaFor({ labels: ['2026/27'], values: [null] }, '2026/27'), null, 'a missing value');
  assert.equal(paceCurves(f, { labels: ['2025/26'], values: [75] }).target, null, 'no number for the newest year: no line, even though the series has another');
  assert.equal(paceCurves(f, null).target, null);
});

test("the share is that year's inspections over that year's own USDA number, never over the newest year's", () => {
  const f = made([
    ['2021/22', '2021-09-02', ramp(52, 1), true], ['2022/23', '2022-09-01', ramp(52, 2), true], ['2023/24', '2023-09-07', ramp(52, 3), true],
    ['2024/25', '2024-09-05', ramp(52, 4), true], ['2025/26', '2025-09-04', ramp(52, 5), true], ['2026/27', '2026-09-03', ramp(14, 6), false],
  ]);
  const usda = { labels: f.my.map((y) => y.y), kinds: [null, null, null, null, 'estimate', 'forecast'], values: [11, 13, 17, 19, 23, 29] };
  const rows = paceRows(f, usda);
  const n = rows.week;
  assert.equal(n, 14);
  const cumTo = (i, k) => sum(f.my[i].w.slice(0, k)) / 1000;
  const [a, b, c2] = rows.columns;
  near(a.cum, cumTo(5, n), 'this year, Mt');
  near(a.share, (100 * cumTo(5, n)) / 29, 'this year over the forecast');
  near(b.cum, cumTo(4, n), 'last year, Mt');
  near(b.share, (100 * cumTo(4, n)) / 23, 'last year over its own number');
  assert.ok(Math.abs(b.share - (100 * cumTo(4, n)) / 29) > 1e-6, 'the file is made so that the newest year\'s number would give another share');
  const shares = [0, 1, 2, 3, 4].map((i) => (100 * cumTo(i, n)) / [11, 13, 17, 19, 23][i]);
  near(c2.share, sum(shares) / 5, 'the average share is the mean of the shares of the five years');
  near(c2.cum, sum([0, 1, 2, 3, 4].map((i) => cumTo(i, n))) / 5, 'the average, Mt');
  assert.equal(rows.shares, true);
  assert.equal(rows.date, f.through, 'the row is the latest week');
  // without a number for the newest year: no share row, the tonnes stay
  const none = paceRows(f, { labels: ['2025/26'], values: [23] });
  assert.equal(none.shares, false);
  assert.equal(none.columns[0].share, null);
  assert.ok(none.columns[0].cum > 0);
  near(none.columns[1].share, (100 * cumTo(4, n)) / 23, 'last year still has its own number');
});

test('the headline is built from through and the share of the files', () => {
  for (const id of ids) {
    const f = files[id];
    const usda = usdaOfPage(id);
    const cur = f.my[f.my.length - 1];
    const cum = sum(cur.w) / 1000;
    const hist = usda.labels.indexOf(cur.y);
    const v = hist < 0 ? null : usda.values[hist];
    const kind = hist < 0 ? null : usda.kinds?.[hist];
    const want = cur.w.length < MIN_WEEKS
      ? `${cur.y}: first inspections not yet reported`
      : v == null
        ? `to ${long(f.through)}: ${cum.toFixed(1)} Mt inspected`
        : `to ${long(f.through)}: ${Math.round((100 * cum) / v)}% of the USDA ${kind === 'forecast' ? 'forecast' : 'estimate'}`;
    assert.equal(paceHeadline(f, usda), want, id);
  }
  const f = made([['2025/26', '2025-09-04', ramp(52, 1), true], ['2026/27', '2026-09-03', ramp(1, 2), false]]);
  assert.equal(paceHeadline(f, null), '2026/27: first inspections not yet reported', 'one week is not a curve');
  const g = made([['2025/26', '2025-09-04', ramp(52, 1), true], ['2026/27', '2026-09-03', [10000, 20040, 5000], false]]);
  assert.equal(paceHeadline(g, null), `to ${long(g.through)}: ${(35.04).toFixed(1)} Mt inspected`);
  assert.equal(paceHeadline(g, { labels: ['2026/27'], kinds: ['forecast'], values: [70.08] }), `to ${long(g.through)}: 50% of the USDA forecast`);
  assert.equal(paceHeadline(g, { labels: ['2026/27'], kinds: [null], values: [70.08] }), `to ${long(g.through)}: 50% of the USDA estimate`);
  assert.equal(kindWord('forecast'), 'forecast');
  assert.equal(kindWord('estimate'), 'estimate');
  assert.equal(kindWord(null), 'estimate');
});

test('a week without a certificate keeps the line flat and the line has no gap; a 53rd week is drawn', () => {
  const w = [12, 30, 0, 0, 25, 0, 40];
  const f = made([['2024/25', '2024-09-05', ramp(52, 1), true], ['2025/26', '2025-09-04', ramp(52, 2), true], ['2026/27', '2026-09-03', w, false]]);
  const c = paceCurves(f, null);
  assert.equal(c.x.length, walkedWeeks('2026-09-03'), 'the 53 weeks of the year are on the axis');
  assert.equal(c.x[c.x.length - 1], iso(t('2026-09-03') + (c.x.length - 1) * 7 * DAY));
  const run = [];
  let s = 0;
  for (const v of w) run.push((s += v) / 1000);
  c.thisYear.slice(0, w.length).forEach((v, i) => near(v, run[i], `week ${i + 1}`));
  assert.equal(c.thisYear[2], c.thisYear[1], 'a zero week stands still');
  assert.equal(c.thisYear[3], c.thisYear[1], 'two zero weeks stand still');
  assert.ok(c.thisYear.slice(0, w.length).every((v) => typeof v === 'number'), 'no gap in the weeks read');
  assert.ok(c.thisYear.slice(w.length).every((v) => v === null), 'nothing after through');
  assert.equal(c.week, w.length);
  // the week 53 of the year before is on the page when the year has the week
  const long53 = made([['2025/26', '2025-09-04', ramp(52, 2), true], ['2026/27', '2026-09-03', ramp(53, 4), false]]);
  const k = paceCurves(long53, null);
  assert.equal(k.week, 53);
  assert.equal(k.x.length, 53);
  assert.notEqual(k.thisYear[52], null);
  // the rows say the zero week as a figure, not as a dash
  const rows = paceRows(made([['2025/26', '2025-09-04', ramp(52, 2), true], ['2026/27', '2026-09-03', [5, 0, 0], false]]), null);
  assert.equal(rows.columns[0].cum, 0.005);
});

test('the calibration is a computed fact of the latest complete year and its number', () => {
  for (const id of ids) {
    const f = files[id];
    const usda = usdaOfPage(id);
    const cal = calibration(f, usda);
    const year = [...f.my].reverse().find((y) => y.done);
    const i = year ? usda.labels.indexOf(year.y) : -1;
    if (!year || i < 0 || usda.values[i] == null) {
      assert.equal(cal, null, id);
      continue;
    }
    const inspected = sum(year.w) / 1000;
    const kind = usda.kinds?.[i];
    const name = kind === 'forecast' ? "the USDA's forecast" : kind === 'estimate' ? "the USDA's estimate" : "the USDA's latest figure";
    assert.equal(cal.y, year.y);
    near(cal.pct, (100 * inspected) / usda.values[i], id);
    assert.equal(cal.text, `In ${year.y} inspections for the whole year were ${cal.pct.toFixed(1)}% of ${name} of that year's exports (${inspected.toFixed(1)} of ${usda.values[i].toFixed(1)} Mt), computed from the two series`);
  }
  assert.equal(calibration({ through: '2026-01-01', my: [{ y: '2025/26', first: '2025-09-04', w: [1, 2], done: false }] }, { labels: ['2025/26'], values: [1] }), null, 'no complete year');
  assert.equal(usdaName('forecast'), "the USDA's forecast");
  assert.equal(usdaName(undefined), "the USDA's latest figure");
});

test('the USDA of a page is the series of the United States exports of its history file, and the line is named by the kind', () => {
  for (const id of ids) {
    const h = rd('data/commodities/history', `${id}.json`);
    const u = usdaOf(h);
    assert.deepEqual(u.labels, h.t.exports.labels);
    assert.deepEqual(u.values, h.t.exports.c.USA);
    assert.equal(u.labels.length, u.values.length);
  }
  assert.equal(usdaOf(null), null);
  assert.equal(usdaOf({ t: { exports: { labels: ['2026/27'], c: {} } } }), null);
  assert.equal(usdaLineLabel('forecast', 'November 2026'), 'USDA forecast, November 2026');
  assert.equal(usdaLineLabel('estimate'), 'USDA estimate');
  assert.equal(usdaLineLabel(null), 'USDA latest figure');
});

test('the months strip is the twelve shares of the file, named by the years it was derived from', () => {
  for (const id of ids) {
    const m = files[id].months;
    if (!m) continue;
    const bars = monthBars(m);
    assert.equal(bars.length, 12);
    assert.deepEqual(bars.map((b) => b.v), m.v);
    assert.deepEqual(bars.map((b) => b.name), MON);
    near(sum(m.v), 100, `${id}: the shares sum to 100`);
    assert.equal(monthsTitle(m), `Inspections certified by month of the year, ${m.from} to ${m.to} average (derived)`);
    assert.equal(monthsText(m), m.v.map((v, i) => `${MON[i]} ${v.toFixed(1)}%`).join(', '));
  }
  assert.equal(monthBars(undefined), null);
  assert.equal(monthBars({ from: 2020, to: 2024, v: [1, 2, 3] }), null);
  assert.equal(dateText('2026-12-03'), '3 Dec 2026');
  assert.equal(dayText('2026-12-03'), '3 Dec');
  assert.equal(dateText('x'), 'x');
});

test('the coverage cell says that the block is present on the pages that have a file with a week', () => {
  const cov = rd('data/coverage.json');
  const present = cov.pages.filter((p) => p.cells.pace === 'p').map((p) => p.id).sort();
  const withWeeks = ids.filter((id) => files[id].my.some((y) => y.w.length)).sort();
  assert.deepEqual(present, withWeeks);
  assert.ok(cov.blocks.some((b) => b.id === 'pace' && b.families.join() === 'softs'));
  const softs = rd('data/commodities/index.json').filter((p) => p.family === 'softs').map((p) => p.id);
  for (const p of cov.pages.filter((p) => softs.includes(p.id) && !withWeeks.includes(p.id))) assert.equal(p.cells.pace, 'm', `${p.id}: a missing block is never typed away`);
});

// ---- the sources of the block

const FILES = ['lib/pace.ts', 'components/PaceBlock.tsx', 'styles/pace.css'];

test('the new files store nothing and carry no colour but the tokens', () => {
  for (const f of FILES) {
    const s = src(f);
    assert.doesNotMatch(s, /localStorage|sessionStorage|indexedDB/, f);
    assert.doesNotMatch(s, /#[0-9a-fA-F]{3,8}\b/, `${f}: no hex colour`);
    assert.doesNotMatch(s, /\brgba?\(|\bhsla?\(/, `${f}: no colour function`);
  }
  assert.match(src('styles/pace.css'), /var\(--/);
  assert.doesNotMatch(src('lib/pace.ts'), /^\s*import\s/m, 'the module has no import, so that Node loads it as it is');
});

/** The file without its comment lines. */
const code = (f) => src(f).split('\n').filter((l) => !/^\s*(\/\/|\*|\/\*)/.test(l)).join('\n');

test('a count is called inspections, never exports, shipments or sales', () => {
  // each occurrence of the three words is inside one of the sentences that use it for something else: the USDA's number is the USDA's exports,
  // and a sentence says what the counts are not
  const allowed = [
    'not sales and not customs exports',
    "that year's exports",
    'exports of the United States',
    'exports of the page',
    "the USDA's exports",
    'export inspections',
    'export grain',
  ];
  for (const f of ['lib/pace.ts', 'components/PaceBlock.tsx']) {
    const s = code(f);
    for (const m of s.matchAll(/(?<![.\w])(exports|shipments|sales|shipped)\b/gi)) {
      const around = s.slice(Math.max(0, m.index - 40), m.index + 40);
      assert.ok(allowed.some((a) => around.includes(a)), `${f}: "${m[0]}" outside an allowed sentence: ${around.replace(/\n/g, ' ')}`);
    }
  }
  assert.doesNotMatch(src('components/PaceBlock.tsx') + src('lib/pace.ts'), /public information/i);
});

test('the block offers no download, no citation, no control and no hint', () => {
  const s = src('components/PaceBlock.tsx');
  assert.doesNotMatch(s, /csv|Copy citation|<button|onClick|onInput|<input|<select|download/i);
  assert.doesNotMatch(s, /\b(click|tap|hover|press|select a)\b/i);
  assert.match(s, /\n\s*summary=\{false\}\n/, 'no summary paragraph: it would date the earlier years with this year\'s dates');
  assert.match(s, /\n\s*notes=\{notes\}\n/, 'the table names the week of every point');
  assert.match(s, /<SourceLine s="usda-fgis"/);
  assert.match(s, /<SourceLine s="usda-psd"/);
  assert.match(s, /<Section fold latest title="US export inspections"/);
  assert.match(src('components/views/CommodityView.tsx'), /<PaceBlock id=\{id\} \/>\n\s*<EnergyMonthly id=\{id\} \/>/, 'the block stands directly before the monthly series');
  assert.match(src('components/ui.tsx'), /'usda-fgis': 'USDA \(FGIS\)'/);
});

test('the file of a page is asked for only when the page is one of the four', () => {
  const s = code('components/PaceBlock.tsx');
  assert.equal((s.match(/commodities\/pace\//g) ?? []).length, 1, 'one request path');
  assert.match(s, /PACE_PAGES\.has\(id\) \? loadOptional<PaceFile>\(`commodities\/pace\/\$\{id\}\.json`\)/);
  assert.match(s, /PACE_PAGES\.has\(id\)\s*\?\s*Promise\.all\(\[loadHistory\(id\)/);
  assert.doesNotMatch(src('main.tsx') + src('lib/data.ts'), /commodities\/pace/, 'no other module asks for the files');
});
