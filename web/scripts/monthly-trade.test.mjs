/**
 * The "Latest months" block of a lane page and the folded table of a commodity page: the arithmetic of src/lib/monthlyTrade.ts against the real monthly files and the lane files (every
 * expected value is recomputed here from the series, with Date, and nothing is typed: the months, the base year and the counts come from the
 * files), and what the block's source text may and may not do.
 *
 *     node --test web/scripts/monthly-trade.test.mjs
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { BAND_FOOTNOTE, asMonthlyFile, bandFootnote, baseHead, foreignLine, monthNotes, EXPORT_DASH, MONTHLY_DEFINITION, MONTHLY_DISCLAIMER, NONE_RECORDED, ROWS_SHOWN, baseLine, baseYear, blocReporters, changePct, changeTitle, comtradeCredit, coverRule, coverText, coverTitle, declaredBase, domesticClause, enough, estimatedWeights, gapRanges, gapText, inUnit, last12, lastLine, laneSeries, arrangeReadings, chartSpan, declaredBy, monthCount, monthCountShort, noneText, nullGaps, orderRows, sumTitle, twoNote, windowChange, windowSum, monthAt, monthLabel, partnerRows, readText, reporterLabel, sharePct, shownGroups, signedPct, totalText, xLine } from '../src/lib/monthlyTrade.ts';
import { LANE_GROUPS } from '../src/lib/laneGroups.ts';
import { ESTIMATE, readByHand, sourceNote, volumeLine, volumeNote, volumeTitle } from '../src/lib/monthlyTrade.ts';
import { fmtFlow, sig2 } from '../src/lib/figureText.ts';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '..', '..');
const web = path.join(repo, 'web');
const read = (...p) => fs.readFileSync(path.join(...p), 'utf8');
const json = (...p) => JSON.parse(read(...p));
/** A source file without its comments. */
const code = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`\\])\/\/.*$/gm, '$1');
const flat = (text) => text.split(/\s+/).join(' ');

const folder = path.join(repo, 'data', 'freight', 'lanes-monthly');
const index = json(folder, 'index.json');
const files = Object.fromEntries(index.groups.map((g) => [g, json(folder, `${g}.json`)]));
const laneFiles = Object.fromEntries(index.groups.map((g) => [g, json(repo, 'data', 'freight', 'lanes', `${g}.json`)]));

// the months of a file by Date, the way the test knows them: no arithmetic of the module is reused
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const iso = (d) => d.toISOString().slice(0, 7);
const monthsFrom = (from, n) => Array.from({ length: n }, (_, i) => iso(new Date(Date.UTC(Number(from.slice(0, 4)), Number(from.slice(5)) - 1 + i, 1))));
const indexOf = (from, to) => monthsFrom(from, 1200).indexOf(to);
const mn = (m) => Number(m.slice(0, 4)) * 12 + Number(m.slice(5, 7)) - 1;
const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
const sum = (xs) => xs.reduce((a, b) => a + b, 0);
const near = (a, b) => assert.ok(Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)), `${a} is not ${b}`);

/** Every (file, series, reporter) of the real files that is not a bloc series. */
const rows = [];
for (const g of index.groups) {
  const f = files[g];
  for (const s of f.series) {
    const rep = f.reporters.find((r) => r.r === s.r && r.f === s.f);
    rows.push({ g, f, s, rep });
  }
}
const laneRows = rows.filter((x) => x.s.r !== 'EU27');

test('the files are there and every series has a reporter', () => {
  assert.ok(index.groups.length > 0);
  assert.ok(laneRows.length > 0);
  for (const x of rows) assert.ok(x.rep, `${x.g}: no reporter for ${x.s.r}`);
});

test('every lane of a file with a series finds the series whose reporter, partner and flow match, and no other', () => {
  let found = 0;
  for (const g of index.groups) {
    const f = files[g];
    for (const lane of laneFiles[g].lanes) {
      const want = f.series.filter((s) => (s.f === 'M' && s.r === lane.d && s.p === lane.o) || (s.f === 'X' && s.r === lane.o && s.p === lane.d));
      const got = laneSeries(f, lane);
      assert.deepEqual(got, want, lane.id);
      for (const s of got) {
        found++;
        assert.ok(s.f === 'M' ? s.r === lane.d && s.p === lane.o : s.r === lane.o && s.p === lane.d, lane.id);
      }
    }
  }
  assert.ok(found > 0, 'at least one lane has a series');
});

test('every series of a reporter that is a country belongs to a lane of its group (the block can print it), except the table-only partners of a reporter that has a table', () => {
  let tableOnly = 0;
  for (const { g, f, s, rep } of laneRows) {
    const lanes = laneFiles[g].lanes.filter((l) => laneSeries({ series: [s] }, l).length === 1);
    // a reporter with a name and a coverage (the United States) also has the twelve largest partners of its table, which need not be a lane
    if (rep.name && rep.cover) tableOnly += lanes.length ? 0 : 1;
    else assert.ok(lanes.length >= 1, `${g}: ${s.f} ${s.r} ${s.p} has no lane`);
    assert.equal(f.base, laneFiles[g].y, `${g}: the base year of the file is the lane file's`);
  }
  assert.ok(tableOnly > 0, 'some partner of the table of the United States is not a lane');
});

test('last12 holds the twelve months that end with the reporter\'s last month: how many have a figure and their sum, recomputed here from the real files', () => {
  let full = 0;
  let part = 0;
  for (const { f, s, rep } of rows) {
    const end = indexOf(f.from, rep.to);
    assert.ok(end >= 0, `${rep.r}: the last month is a month of the file`);
    const figures = figs12(s.v, end - 11);
    const got = last12(s.v, f.from, rep.to);
    assert.equal(got.n, figures.length, `${s.r} ${s.p}`);
    if (figures.length) near(got.sum, sum(figures));
    else assert.equal(got.sum, null);
    assert.equal(got.last, rep.to);
    if (end >= 11) assert.equal(got.first, monthsFrom(f.from, end + 1)[end - 11]);
    if (figures.length === 12) full++;
    else part++;
  }
  assert.ok(full > 0 && part > 0, 'the real files hold series with a full window and series with a month missing');
});

// ---- the arithmetic of a window, on series made here
const FROM = '2024-01';
const counting = (n) => Array.from({ length: n }, (_, i) => i + 1);
/** The figures among the twelve months of a series from index `at` on (a month before the file's first month is not one of its months). */
const figs12 = (v, at) => Array.from({ length: 12 }, (_, i) => (at + i >= 0 ? v[at + i] : undefined)).filter(isNum);

test('windowSum counts the months that have a figure and adds them: twelve of twelve, nine of twelve with gaps inside and at the end, none', () => {
  // Jan 2024 to Dec 2025 are 1 to 24: the window to Dec 2025 holds 13 to 24
  assert.deepEqual(windowSum(counting(24), FROM, '2025-12'), { n: 12, sum: 222, first: '2025-01', last: '2025-12' });
  // the series is cut after Oct 2025 (index 21) and has no figure for Mar 2025 (index 14, the value 15): nine months have one
  const v = counting(22);
  v[14] = null;
  assert.deepEqual(windowSum(v, FROM, '2025-12'), { n: 9, sum: sum(counting(22).slice(12)) - 15, first: '2025-01', last: '2025-12' });
  // no month: the sum is not a number, and no zero stands in its place
  assert.deepEqual(windowSum(counting(24).map(() => null), FROM, '2025-12'), { n: 0, sum: null, first: '2025-01', last: '2025-12' });
  assert.equal(windowSum([], FROM, '2025-12').sum, null);
  // a record whose quantity is zero is a month with a figure
  assert.deepEqual(windowSum([0], FROM, '2024-01', 1), { n: 1, sum: 0, first: '2024-01', last: '2024-01' });
});

test('windowSum ends where the reporter\'s months end: a series shorter than its reporter\'s window leaves the later months with no figure and never moves the window back', () => {
  // the series ends in Feb 2025 (index 13) and the reporter reports to Dec 2025: two of the twelve months have a figure
  assert.deepEqual(windowSum(counting(14), FROM, '2025-12'), { n: 2, sum: 27, first: '2025-01', last: '2025-12' });
  // the same series against a reporter that stops with it has its twelve months
  assert.deepEqual(windowSum(counting(14), FROM, '2025-02'), { n: 12, sum: sum(counting(14).slice(2)), first: '2024-03', last: '2025-02' });
  // a window that starts before the file's first month: the months before it have no figure
  assert.deepEqual(windowSum(counting(24), FROM, '2024-05'), { n: 5, sum: 15, first: '2023-06', last: '2024-05' });
  // a reporter whose reading starts after the file's `from`: the months before its own are null, and are not counted
  const late = [null, null, null, null, null, null, ...counting(18)];
  assert.deepEqual(windowSum(late, FROM, '2024-12'), { n: 6, sum: 21, first: '2024-01', last: '2024-12' });
  // a month of the window that is not a month at all gives no figure and no error
  assert.equal(windowSum(counting(24), FROM, 'soon').n, 0);
});

test('baseYear: the sum the file gives counts as the whole year, else the months of January to December that have a figure; a base year outside the series has none', () => {
  // a series with `b`: whole, whatever its months
  assert.deepEqual(baseYear({ v: [], b: 3200.5 }, FROM, 2024), { n: 12, sum: 3200.5, first: '2024-01', last: '2024-12' });
  assert.deepEqual(baseYear({ v: counting(24), b: 5 }, FROM, 2024), { n: 12, sum: 5, first: '2024-01', last: '2024-12' });
  // a series without it: its months of 2024 (1 to 12) and of 2025 (13 to 24)
  assert.deepEqual(baseYear({ v: counting(24) }, FROM, 2024), { n: 12, sum: 78, first: '2024-01', last: '2024-12' });
  assert.equal(baseYear({ v: counting(24) }, FROM, 2025).sum, sum(counting(24).slice(12)));
  // a reporter that starts in Jun 2024: seven months of the base year
  const late = [null, null, null, null, null, ...counting(19)];
  const seven = baseYear({ v: late }, FROM, 2024);
  assert.deepEqual([seven.n, seven.sum], [7, 28]);
  // a base year before the file, after the series, and far outside: no month has a figure
  for (const y of [2020, 2026, 2040]) assert.deepEqual([baseYear({ v: counting(24) }, FROM, y).n, baseYear({ v: counting(24) }, FROM, y).sum], [0, null], String(y));
  // a `b` that is not a number is no sum
  assert.equal(baseYear({ v: counting(24), b: NaN }, FROM, 2024).n, 12);
  assert.equal(baseYear({ v: [], b: undefined }, FROM, 2024).n, 0);
});

test('baseYear of the real files: the sum the file gives, else the months of the base year that have a figure, recomputed here', () => {
  let given = 0;
  let own = 0;
  let part = 0;
  for (const { f, s } of rows) {
    const at = mn(`${f.base}-01`) - mn(f.from);
    const figures = figs12(s.v, at);
    const got = baseYear(s, f.from, f.base);
    if (isNum(s.b)) {
      given++;
      assert.deepEqual([got.n, got.sum], [12, s.b], `${s.r} ${s.p}`);
    } else {
      assert.equal(got.n, figures.length, `${s.r} ${s.p}`);
      if (figures.length) near(got.sum, sum(figures));
      if (figures.length === 12) own++;
      else part++;
    }
    assert.deepEqual([got.first, got.last], [`${f.base}-01`, `${f.base}-12`]);
  }
  assert.ok(given > 0 && own > 0, 'series with the sum given and series with their months');
  assert.ok(part > 0, 'series whose months of the base year are not all there');
});

test('the change is the last twelve months against the base year, each the sum of its months that have a figure: with a count under twelve on either side, and none where a side has no month or the base is zero', () => {
  const w = (n, s) => ({ n, sum: s, first: '', last: '' });
  assert.equal(windowChange(w(12, 150), w(12, 100)), 50);
  // nine of twelve against twelve of twelve, and twelve against seven: the sums as they are
  near(windowChange(w(9, 80), w(12, 100)), -20);
  near(windowChange(w(12, 80), w(7, 40)), 100);
  near(windowChange(w(1, 5), w(1, 10)), -50);
  // no month on a side, or a base of zero
  assert.equal(windowChange(w(0, null), w(12, 100)), null);
  assert.equal(windowChange(w(12, 100), w(0, null)), null);
  assert.equal(windowChange(w(12, 100), w(12, 0)), null);
  assert.equal(windowChange(w(12, 0), w(12, 100)), -100);
  // a change is printed when the last twelve months hold fewer than twelve months of figures
  assert.notEqual(windowChange(w(11, 99), w(12, 100)), null);
});

test('the change printed is the last twelve months against the base year of the same reporter, recomputed here with no stored result', () => {
  let n = 0;
  let partial = 0;
  for (const { f, s, rep } of laneRows) {
    const end = indexOf(f.from, rep.to);
    const a = figs12(s.v, end - 11);
    const at = mn(`${f.base}-01`) - mn(f.from);
    const b = isNum(s.b) ? [s.b] : figs12(s.v, at);
    const bn = isNum(s.b) ? 12 : b.length;
    const got = windowChange(last12(s.v, f.from, rep.to), baseYear(s, f.from, f.base));
    if (!(a.length >= 1 && bn >= 1 && sum(b) > 0)) {
      assert.equal(got, null, `${s.r} ${s.p}`);
      continue;
    }
    n++;
    if (a.length < 12 || bn < 12) partial++;
    const want = (sum(a) / sum(b) - 1) * 100;
    near(got, want);
    const r = Math.round(Math.abs(want) * 10) / 10;
    assert.equal(signedPct(got), `${r === 0 ? '' : want > 0 ? '+' : '−'}${r.toFixed(1)}%`);
  }
  assert.ok(n > 0 && partial > 0, 'some lane has a change, some of them over a month with no record');
  // against a base of zero or a missing figure there is no change
  assert.equal(changePct(5, 0), null);
  assert.equal(changePct(5, -1), null);
  assert.equal(changePct(null, 5), null);
  assert.equal(changePct(5, null), null);
  assert.equal(changePct(NaN, 5), null);
  assert.equal(changePct(0, 5), -100);
});

test('signedPct: the sign is a real minus, one decimal, a change that rounds to zero has no sign, no figure is a dash', () => {
  assert.equal(signedPct(4.84), '+4.8%');
  assert.equal(signedPct(-2.06), '−2.1%');
  assert.equal(signedPct(0.04), '0.0%');
  assert.equal(signedPct(-0.04), '0.0%');
  assert.equal(signedPct(0), '0.0%');
  assert.equal(signedPct(null), '—');
  assert.equal(signedPct(undefined), '—');
  assert.equal(signedPct(NaN), '—');
  assert.ok(!signedPct(-2.06).includes('-'), 'a hyphen is not a minus');
});

test('monthAt and monthLabel agree with Date, across a year end and backwards', () => {
  const from = files[index.groups[0]].from;
  const ms = monthsFrom(from, 40);
  ms.forEach((m, i) => {
    assert.equal(monthAt(from, i), m);
    const d = new Date(`${m}-01T00:00:00Z`);
    assert.equal(monthLabel(m), `${d.toLocaleString('en-US', { month: 'short', timeZone: 'UTC' })} ${d.getUTCFullYear()}`);
  });
  assert.equal(monthAt(from, -1), iso(new Date(Date.UTC(Number(from.slice(0, 4)), Number(from.slice(5)) - 2, 1))));
  assert.equal(monthAt(from, 0), from);
  for (const g of index.groups) assert.match(monthLabel(files[g].to), new RegExp(`^(${MON.join('|')}) \\d{4}$`));
});

test('gapRanges lists the months with no figure among the last n up to the month given, as runs of consecutive months, in order, with the real files recomputed here', () => {
  for (const { f, s, rep } of rows) {
    const end = indexOf(f.from, rep.to);
    const months = monthsFrom(f.from, end + 1);
    for (const n of [12, end + 1, end + 40]) {
      const missing = months.filter((m, i) => i > end - n && !isNum(s.v[i]));
      const runs = gapRanges(s.v, f.from, rep.to, n);
      // the runs, taken apart month by month, are the months with no figure, and two runs never touch
      const flat = runs.flatMap((r) => monthsFrom(r.from, r.count));
      assert.deepEqual(flat, missing, `${s.r} ${s.p} ${n}`);
      for (const r of runs) assert.equal(r.to, monthsFrom(r.from, r.count)[r.count - 1]);
      for (let i = 1; i < runs.length; i++) assert.ok(mn(runs[i].from) - mn(runs[i - 1].to) >= 2, 'a run that follows another has a month with a figure between');
    }
  }
});

test('gapText names a single month, a run of two, a run of eleven with its count, a run that reaches the reporter\'s last month, and says "No figure" for an estimate', () => {
  // the series starts in Jan 2025, is cut after Oct 2025 (index 9) and has no figure for Mar 2025; the reporter reports to Sep 2026
  const v = counting(10);
  v[2] = null;
  const to = '2026-09';
  assert.deepEqual(gapRanges(v, '2025-01', to, 21), [
    { from: '2025-03', to: '2025-03', count: 1 },
    { from: '2025-11', to: '2026-09', count: 11 },
  ]);
  assert.equal(gapText(gapRanges(v, '2025-01', to, 21)), 'No quantity recorded: Mar 2025, Nov 2025 to Sep 2026 (11 months)');
  // only the last twelve months of the window: the single month of March is outside it
  assert.equal(gapText(gapRanges(v, '2025-01', to, 12)), 'No quantity recorded: Nov 2025 to Sep 2026 (11 months)');
  // a run of two has no count, a run of three has
  const w = counting(8);
  w[3] = null;
  w[4] = null;
  assert.equal(gapText(gapRanges(w, '2025-01', '2025-08', 8)), 'No quantity recorded: Apr 2025 to May 2025');
  w[5] = null;
  assert.equal(gapText(gapRanges(w, '2025-01', '2025-08', 8)), 'No quantity recorded: Apr 2025 to Jun 2025 (3 months)');
  // an estimate says "No figure" (a month can lack a density), and a block with two reporters names the one
  assert.equal(gapText(gapRanges(v, '2025-01', to, 12), true), 'No figure: Nov 2025 to Sep 2026 (11 months)');
  assert.equal(gapText(gapRanges(v, '2025-01', to, 12), false, 'Germany'), 'No quantity recorded, Germany: Nov 2025 to Sep 2026 (11 months)');
  // nothing is said where every month has a figure, and months before the file's first month are not months of the series
  assert.equal(gapText(gapRanges(counting(24), FROM, '2025-12', 24)), '');
  assert.equal(gapText(gapRanges(counting(24), FROM, '2024-05', 40)), '');
  assert.equal(gapRanges(counting(3), FROM, '2024-03', 12).length, 0);
});

test('enough: three months with a figure; a zero is a figure, a null is not', () => {
  assert.equal(enough([]), false);
  assert.equal(enough([1, 2, null, null]), false);
  assert.equal(enough([1, 2, 3]), true);
  assert.equal(enough([0, 0, 0]), true);
  assert.equal(enough([1, null, 2, null, 3]), true);
  for (const { s } of rows) assert.equal(enough(s.v), s.v.filter(isNum).length >= 3);
});

test('inUnit turns thousand tonnes into the unit of the lane file: Mt by a thousand, kt unchanged', () => {
  for (const g of index.groups) {
    assert.equal(files[g].unit, laneFiles[g].unit, `${g}: the unit of the monthly file is the lane file's`);
    const v = files[g].series[0].v.find(isNum);
    near(inUnit(v, 'Mt'), v / 1000);
    assert.equal(inUnit(v, 'kt'), v);
  }
});

test('readText writes the date a dataset was read as "accessed 15 Dec 2026" and never "today"', () => {
  for (const g of index.groups) for (const r of files[g].reporters) {
    assert.ok(r.read, `${g} ${r.r}: the file says when it was read`);
    const d = new Date(`${r.read}T00:00:00Z`);
    assert.equal(readText(r.read), `accessed ${d.getUTCDate()} ${MON[d.getUTCMonth()]} ${d.getUTCFullYear()}`);
    assert.ok(!/today|yesterday/i.test(readText(r.read)));
  }
  assert.equal(readText(null), '');
  assert.equal(readText(undefined), '');
  assert.equal(readText('not a date'), '');
});

test('the disclaimer is the sentence of the registry entry and of NOTICE.md', () => {
  const entry = json(repo, 'data', 'sources.json').find((s) => s.id === 'eurostat-comext');
  assert.ok(entry, 'the registry holds eurostat-comext');
  assert.ok(entry.licence.includes(MONTHLY_DISCLAIMER), 'registry text');
  assert.ok(flat(read(repo, 'NOTICE.md')).includes(MONTHLY_DISCLAIMER), 'NOTICE.md');
  assert.ok(flat(read(repo, 'METHODOLOGY.md')).includes(MONTHLY_DISCLAIMER.replace(/\.$/, '')), 'METHODOLOGY.md');
  assert.equal(breaks(MONTHLY_DISCLAIMER).length, 0);
});

const component = code(read(web, 'src', 'components', 'MonthlyTrade.tsx'));
const stylesheet = read(web, 'src', 'styles', 'monthly-trade.css');
const lib = code(read(web, 'src', 'lib', 'monthlyTrade.ts'));

test('the block stores nothing, holds no colour literal, imports no other monthly block and no download', () => {
  for (const text of [component, lib]) {
    for (const w of ['localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'location.hash']) assert.ok(!text.includes(w), w);
    assert.ok(!/#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(/.test(text), 'a colour literal');
  }
  assert.ok(!/#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(/.test(stylesheet.replace(/\/\*[\s\S]*?\*\//g, '')), 'a colour literal in the stylesheet');
  assert.ok(!/EnergyMonthly/.test(component), 'EnergyMonthly is not imported');
  assert.ok(!/CsvAction|downloadMonthly|download/i.test(component), 'no download');
});

test('the module is pure: only type imports, so that node loads it as it is', () => {
  const imports = lib.match(/^\s*import\s[^;]*;/gm) ?? [];
  assert.ok(imports.length > 0);
  for (const i of imports) assert.match(i, /^\s*import type /, i);
  assert.ok(!/\brequire\(|import\(/.test(lib));
});

test('the chart is called with public props only', () => {
  const el = /<TimeChart\b([\s\S]*?)\/>/.exec(component);
  assert.ok(el, 'the block draws a TimeChart');
  // the attribute names at the top level of the element: what is inside a string or a brace is not one
  const props = [];
  let depth = 0;
  let quote = '';
  let word = '';
  for (const ch of `${el[1]} `) {
    if (quote) { if (ch === quote) quote = ''; continue; }
    if (ch === '"' || ch === "'" || ch === '`') { quote = ch; continue; }
    if (ch === '{') { depth++; continue; }
    if (ch === '}') { depth--; continue; }
    if (depth > 0) continue;
    if (/[A-Za-z]/.test(ch)) word += ch;
    else { if (word) props.push(word); word = ''; }
  }
  const allowed = new Set(['x', 'series', 'unit', 'height', 'bars', 'xFormat', 'zoom', 'ariaLabel', 'readoutFormat', 'foot', 'table', 'notes']);
  const extra = props.filter((p) => !allowed.has(p));
  assert.deepEqual(extra, []);
  assert.match(el[1], /xFormat="month"/);
  assert.match(el[1], /zoom=\{false\}/);
  assert.match(el[1], /foot=\{false\}/);
  assert.match(el[1], /\bbars\b/);
  assert.match(el[1], /\btable\b/);
  assert.match(el[1], /notes=\{notes\}/);
});

test('the sums are the reporter\'s own: the change is computed from the two sums and the block never reads a figure of the CEPII BACI flow', () => {
  assert.match(component, /windowChange\(last, base\)/);
  assert.match(component, /const base = baseYear\(s, m\.from, m\.base\)/);
  assert.match(component, /const last = last12\(s\.v, m\.from, rep\.to\)/);
  // the only use of the lane's flow is the year in the note
  const uses = [...component.matchAll(/lane\.flow\.?\w*/g)].map((m) => m[0]);
  assert.deepEqual([...new Set(uses)], ['lane.flow.y']);
  for (const w of ['lane.hist', 'lane.share', 'laneShare', 'flowV', 'file.seaborne', 'file.world']) assert.ok(!component.includes(w), w);
  // the base cell and the change are printed only when the file's base year is the lane file's
  assert.match(component, /const same = m\.base === file\.y/);
  assert.match(component, /\{same && \(/);
});

test('nothing is drawn for a series of fewer than three months, and the block has no placeholder', () => {
  assert.match(component, /enough\(x\.s\.v\)/);
  assert.match(component, /if \(!rows\.length\) return null/);
  assert.match(component, /if \(!m\) return null/);
  assert.ok(!/Placeholder|Skeleton/.test(component));
});

test('the group file is asked for only when the index lists the group, and a missing index or file prints nothing', () => {
  assert.match(component, /loadOptional<LanesMonthlyIndex>\(`\$\{FOLDER\}\/index\.json`\)/);
  assert.match(component, /Array\.isArray\(ix\?\.groups\) && ix\.groups\.includes\(group\) \? loadGroup\(group\)\.then\(\(f\) => f \?\? 'failed'\) : null/);
});

test('the block has a title with `latest`, no aside year tag, the disclaimer under the source line and the date the dataset was read in it', () => {
  assert.match(component, /<Section title="Latest months" latest>/);
  assert.ok(!/<Section[^>]*aside=/.test(component));
  const at = component.indexOf('<SourceLine');
  assert.ok(at > 0 && component.indexOf('disclaimerFor(rep.s)') > 0 && component.indexOf('{disclaimer && ', at) > at, 'the disclaimer follows the source line');
  assert.match(lib, /readText\(rep\.read\)/, 'the date the dataset was read is in the note, which the module writes');
  assert.match(component, /y=\{`monthly, to \$\{monthLabel\(rep\.to\)\}`\}/);
  assert.match(component, /s=\{rep\.s\}/);
});

test('the words of the block tell the visitor nothing to do and hold no figure of their own', () => {
  const note = /Customs statistics of one country[^<{]*\{lane\.flow\.y\}\./.exec(component);
  assert.ok(note, 'the note');
  const text = note[0].replace('{lane.flow.y}', 'YEAR').replace(/\s+/g, ' ');
  assert.equal(text, "Customs statistics of one country, in net mass and all modes of transport. Not reconciled with the other side's declaration and not added to the CEPII BACI figure of YEAR.");
  assert.deepEqual(breaks(text, { digits: false }), []);
  for (const w of ['Last 12 months', 'same source', 'Change', 'last 12 months against', 'no figure', 'Latest months']) assert.ok(component.includes(w), w);
  for (const w of ['No quantity recorded', 'No figure', 'none recorded', 'of 12 months']) assert.ok(lib.includes(w), w);
  // what the block prints: its string literals and its JSX text (not its identifiers)
  // an apostrophe inside a word of the page's text is not a quote
  const apos = component.replace(/([A-Za-z])'([a-z])/g, '$1\u2019$2');
  const typed = [...[...apos.matchAll(/(['"`])((?:\\.|(?!\1)[^\\])*)\1/g)].map((m) => m[2]), ...[...apos.matchAll(/>([^<>{}]*[A-Za-z][^<>{}]*)</g)].map((m) => m[1])].join(' | ');
  assert.ok(typed.includes('Last 12 months'));
  // the two places that say UN Comtrade estimated part of a weight (the footnote of the dagger, and the source note of India's reading) are the only ones where a word of the block calls a figure an estimate
  const typedNoDagger = typed.replace('† UN Comtrade estimated part of the net weight of the partners marked.', '').replace('(declared, or estimated by UN Comtrade where it says so)', '');
  assert.notEqual(typedNoDagger, typed, 'the footnote of the dagger is in the block');
  for (const w of [/\bsee\b/i, /\bclick\b/i, /\bchoose\b/i, /\bselect\b/i, /\bestimate/i, /\btoday\b/i]) assert.ok(!w.test(typedNoDagger), String(w));
  // each typed sentence of the cells and tooltips passes the rules
  assert.ok(component.includes('Atlas calc: sum of the monthly figures of'));
  for (const t of ['so no sum is shown', 'Atlas calc: the last 12 months against']) assert.ok(lib.includes(t), t);
  assert.deepEqual(breaks('Atlas calc: sum of the monthly figures of the reporter', { digits: true }), []);
  // the words the lib writes under and in the cells pass the same rules, with the figures put aside
  const w = { n: 9, sum: 1, first: '2025-10', last: '2026-09' };
  for (const t of [lastLine(w), baseLine(w, 2024), lastLine(w, true), sumTitle(w, 'line', 'fig', 'Spain', 'the 12 months to Sep 2026', 'calc'), sumTitle({ ...w, n: 0, sum: null }, 'line', '', 'Spain', 'the 12 months to Sep 2026', 'calc'), changeTitle(w, { ...w, n: 12 }, '2024', 'Spain'), declaredBase({ ...w, n: 0, sum: null }, 2024, '', 'Spain'), declaredBase(w, 2024, '3 Mt', 'Spain'), gapText([{ from: '2025-03', to: '2025-05', count: 3 }], false, 'Spain'), estimatedWeights(0.5, 0.25, 2024), NONE_RECORDED]) {
    assert.deepEqual(breaks(t, { digits: true }), [], t);
  }
});

test('the lane page holds the block once, directly after the tiles, and imports it', () => {
  const view = read(web, 'src', 'components', 'views', 'LaneView.tsx');
  assert.equal((view.match(/<LaneMonthly /g) ?? []).length, 1);
  assert.match(view, /import \{ LaneMonthly \} from '\.\.\/MonthlyTrade';/);
  assert.match(view, /<\/div>\n\s*<LaneMonthly file=\{file\} lane=\{lane\} color=\{color\} said=\{pairSaid\(caveat, lane\.o, lane\.d\)\} \/>\n\s*\{lane\.vclass\.length > 0 && \(/);
  assert.match(read(web, 'src', 'components', 'ui.tsx'), /'eurostat-comext': 'Eurostat',/);
});

test('the source-line scan covers the block, and the block is in the registry\'s terms', () => {
  assert.match(read(here, 'source-lines.test.mjs'), /MonthlyTrade/);
  const registry = json(repo, 'data', 'sources.json');
  const known = ['eurostat-comext', 'census-trade-monthly', 'comtrade-monthly'];
  for (const id of known) assert.ok(registry.find((s) => s.id === id), id);
  for (const g of index.groups) for (const r of files[g].reporters) assert.ok(known.includes(r.s), `${g} ${r.r}: ${r.s}`);
  for (const g of index.groups) for (const r of files[g].reporters) assert.equal(r.s, r.r === 'USA' ? 'census-trade-monthly' : r.r === 'IND' ? 'comtrade-monthly' : 'eurostat-comext', `${g} ${r.r}: the source follows the reporter`);
});

test('the stylesheet uses the site\'s tokens: no font size or colour of its own but the tokens and the small print size of the other monthly blocks', () => {
  const css = stylesheet.replace(/\/\*[\s\S]*?\*\//g, '');
  const vars = [...css.matchAll(/var\((--[a-z0-9-]+)/g)].map((m) => m[1]);
  const tokens = read(web, 'src', 'styles', 'tokens.css');
  for (const v of new Set(vars)) assert.ok(tokens.includes(`${v}:`) || tokens.includes(`${v} :`), `${v} is a token`);
});

// ---- the line under the strip of a series whose base-year sum lies outside the band of the comparison with the yearly flows
const EU27 = ['AUT', 'BEL', 'BGR', 'HRV', 'CYP', 'CZE', 'DNK', 'EST', 'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'IRL', 'ITA', 'LVA', 'LTU', 'LUX', 'MLT', 'NLD', 'POL', 'PRT', 'ROU', 'SVK', 'SVN', 'ESP', 'SWE'];

test('the line of a ratio to the yearly flow says what it is, prints x as the file gives it and claims no cause', () => {
  const line = xLine(2031, 'Netherlands', 1.5, false, '3.1 Mt');
  assert.equal(line, "The 2031 figure declared by Netherlands is 1.50 times the 3.1 Mt that CEPII BACI has for the pair (the atlas's extract, all modes); the atlas does not establish why.");
  assert.equal(xLine(2031, 'Spain', 0.62, false, '40 kt'), "The 2031 figure declared by Spain is 0.62 times the 40 kt that CEPII BACI has for the pair (the atlas's extract, all modes); the atlas does not establish why.");
  assert.deepEqual(breaks(xLine('base', 'Spain', 1, false, 'figure'), { digits: true }), [], 'the words');
  // the figure of a volume that the atlas converted is not a figure the reporter declared: the line says what the reporter declared (the volume)
  assert.equal(xLine(2031, 'United States', 5.5, true, '0.7 Mt'), "The 2031 figure that the atlas estimates from the volume declared by United States is 5.50 times the 0.7 Mt that CEPII BACI has for the pair (the atlas's extract, all modes); the atlas does not establish why.");
  assert.deepEqual(breaks(xLine('base', 'United States', 1, true, 'figure'), { digits: true }), [], 'the words of the estimate');
  assert.equal((component.match(/xLine\(m\.base, \w+, \w+\.x, est, /g) ?? []).length, 2, 'the two places that print the line (the strip, the mark of a table row) pass est and the figure of the pair');
  assert.ok(!/because|due to|caused|reflects|re-export|transship|mirror/i.test(line), 'no cause is claimed');
  assert.ok(!/\b(see|click|choose|note)\b/i.test(line), 'nothing to do');
  const xFn = lib.slice(lib.indexOf('export function xLine'));
  assert.ok(!/toLocaleString|Math\.round/.test(xFn.slice(0, xFn.indexOf('\n}\n'))), 'x is printed by toFixed(2) alone');
});

test('the line names the CEPII BACI figure of the pair (xk) in one sentence; a series prints it only with both x and xk, and a figure alone prints no line', () => {
  // x and xk arrive together: the sentence names the figure, in the unit of the page, and says "the atlas's extract"
  assert.equal(xLine(2024, 'France', 4.32, false, '728 kt'), "The 2024 figure declared by France is 4.32 times the 728 kt that CEPII BACI has for the pair (the atlas's extract, all modes); the atlas does not establish why.");
  assert.equal(xLine(2024, 'United States', 4.32, true, '0.7 Mt'), "The 2024 figure that the atlas estimates from the volume declared by United States is 4.32 times the 0.7 Mt that CEPII BACI has for the pair (the atlas's extract, all modes); the atlas does not establish why.");
  assert.deepEqual(breaks(xLine('base', 'France', 1, false, 'figure'), { digits: true }), []);
  // the module has one sentence: no other wording of the comparison, and no figure of the pair left out of it
  assert.ok(!/raw extract/.test(lib), 'one comparison sentence');
  assert.equal([...lib.matchAll(/the atlas's extract, all modes/g)].length, 1, 'one comparison sentence');
  assert.match(lib, /export function xLine\(base: number, reporter: string, x: number, estimate: boolean, ref: string, said\?: string, as = '[^']+'\): string/, 'the figure of the pair is not optional');
  // x or xk alone: the strip prints the line only for a series with both, and the table marks a row only for a series with both
  assert.match(component, /\{same && s\.x != null && s\.xk != null && <div class="mt-x muted small">\{xLine\(m\.base, name, s\.x, est, `\$\{fmtFlow\(inUnit\(s\.xk, unit\), unit\)\} \$\{unit\}`, said\)\}<\/div>\}/);
  assert.match(component, /const compared = r\.x != null && r\.xk != null \? xLine\(m\.base, who, r\.x, est, `\$\{fmtFlow\(inUnit\(r\.xk, unit\), unit\)\} \$\{unit\}`, said\(r\), ''\) : '';/);
  assert.equal([...component.matchAll(/\b[rs]\.xk\b/g)].length, 5, 'xk is read in the guard and in the figure, in the strip and in the row, and where the table decides on its footnote, nowhere else');
  assert.match(component, /const compared = shown\.filter\(\(r\) => r\.x != null && r\.xk != null\);/);
  // the figure of the pair is printed as a figure of the page's unit, never as an estimate (it is the extract's, not the atlas's)
  assert.ok(!/fmtFlow\(inUnit\([rs]\.xk, unit\), unit, est\)/.test(component));
});

test('the line of a lane whose own warning says that the yearly figure is probably counted twice, or too high, says the same, and no other lane\'s does', () => {
  assert.equal(
    xLine(2024, 'United States', 0.48, false, '0.76 Mt', 'counted twice'),
    "The 2024 figure declared by United States is 0.48 times the 0.76 Mt that CEPII BACI has for the pair (the atlas's extract, all modes); the CEPII BACI figure is probably counted twice, as the note on the customs data says.",
  );
  assert.match(xLine(2024, 'United States', 0.7, false, '0.58 Mt', 'too high'), /; the CEPII BACI figure is probably too high, as the note on the customs data says\.$/);
  assert.equal(xLine(2024, 'France', 4.32, false, '728 kt', undefined), xLine(2024, 'France', 4.32, false, '728 kt'));
  // the mark goes from the lane page to the strip, by the block of one reporter and by the row of each reporter of a lane of two
  assert.equal([...component.matchAll(/ said=\{props\.said\} \/>/g)].length, 3, 'the block of one reporter, the rows of two, the strip of a row');
  assert.equal([...component.matchAll(/ said=\{said\} \/>/g)].length, 2, 'the two blocks that the lane page may hold');
  // a row of the table of the commodity page says the same, without the pointer: that page has no note under this name, and its footnote names the partner
  assert.match(xLine(2024, 'United States', 0.48, false, '0.76 Mt', 'counted twice', ''), /\(the atlas's extract, all modes\); the CEPII BACI figure is probably counted twice\.$/);
  assert.match(component, /const compared = r\.x != null && r\.xk != null \? xLine\([^;]*unit\}`, said\(r\), ''\) : '';/);
  // of the pair of the row, in its direction, and only when the warning is about the year of the comparison
  assert.match(component, /const \[o, d\] = rep\.f === 'M' \? \[r\.p, rep\.r\] : \[rep\.r, r\.p\];\s+const entry = caveatFor\(caveats, m\.group, o, d\)\?\.entry;\s+return entry\?\.y === m\.base \? pairSaid\(entry, o, d\) : undefined;/);
  // the page prints the note that the line points to, under this title
  const view = read(web, 'src', 'components', 'views', 'LaneView.tsx');
  assert.match(view, /<b>Note on the customs data<\/b>/);
  // the real files: the ammonia of the United States into Morocco is such a lane, with a comparison to print
  const caveats = JSON.parse(read(web, '..', 'data', 'freight', 'caveats.json'));
  const lanes = JSON.parse(read(web, '..', 'data', 'freight', 'lanes', 'ammonia.json'));
  const lane = lanes.lanes.find((l) => l.o === 'USA' && l.d === 'MAR');
  if (lanes.y === 2024) {
    assert.notEqual(caveats[lane.caveat].pairs.USA.v, undefined);
    assert.ok(rows.some(({ g, s }) => g === 'ammonia' && s.r === 'USA' && s.p === 'MAR' && s.x < 1));
  }
});

test('the footnote of a table names the partners whose yearly figure has a warning of its own, says what it is, and keeps the general sentence for the others', () => {
  const start = 'The base-year figure lies outside the usual range around the CEPII BACI figure of the pair';
  const of = (...rows) => bandFootnote(rows.map(([name, said]) => ({ name, said })));
  assert.equal(of(['Canada'], ['Mexico']), BAND_FOOTNOTE);
  assert.equal(of(['Morocco', 'counted twice']), `${start}: for Morocco, the CEPII BACI figure is probably counted twice.`);
  assert.equal(of(['Canada'], ['Morocco', 'counted twice']), `${start}: for Morocco, the CEPII BACI figure is probably counted twice; for the others, the atlas does not establish why.`);
  assert.equal(of(['Morocco', 'counted twice'], ['Chad', 'too high'], ['Peru', 'counted twice'], ['Togo', 'counted twice']), `${start}: for Morocco, Peru and Togo, the CEPII BACI figure is probably counted twice; for Chad, the CEPII BACI figure is probably too high.`);
  assert.deepEqual(breaks(of(['Canada'], ['Morocco', 'counted twice']), { digits: false }), []);
  // the page gives the table the warnings of the yearly flows, whichever of its tables has the mark
  const view = read(web, 'src', 'components', 'views', 'CommodityView.tsx');
  assert.match(view, /<CommodityMonthly id=\{id\} color=\{color\} caveats=\{caveats \?\? null\} \/>/);
  assert.match(view, /const needCaveats = flows\.some\(\(f\) => f\.caveat\) \|\| \(tables \? allTables\(tables\) : \[\]\)\.some\(\(t\) => t\.data\.twice\);/);
  assert.equal([...component.matchAll(/ caveats=\{caveats\} \/>/g)].length, 2, 'from the page to each group, and from the group to its table');
});

test('the block prints the line for a series that carries x, after the strip and before the note, and for no other', () => {
  assert.match(component, /\{same && s\.x != null && s\.xk != null && <div class="mt-x muted small">/);
  assert.ok(component.indexOf('mt-strip') < component.indexOf('mt-x') && component.indexOf('mt-x') < component.indexOf('class="mt-note muted small"'), 'the order');
  assert.match(stylesheet, /\.mt-x\b/);
  // no other place of the block mentions the ratio, and it is read from the series only: the block of one reporter and the row of each reporter of a lane of two (twice: the guard and the line)
  assert.equal([...component.matchAll(/\bs\.x\b/g)].length, 2, 'the guard and the ratio, once, in the strip that the block of one reporter and each row of a lane of two share');
  assert.ok(!/lane\.flow\.v|lane\.hist/.test(component), 'the BACI figure of the lane is not read to make the ratio');
});

test('a row of the table whose series has x and xk carries a visible double dagger beside its base-year figure, with the whole sentence as the mark\'s title and screen-reader text, and the table has one footnote that states the fact without the row\'s figures', () => {
  assert.equal(BAND_FOOTNOTE, 'The base-year figure lies outside the usual range around the CEPII BACI figure of the pair; the atlas does not establish why.');
  assert.ok(!/declared|estimate/i.test(BAND_FOOTNOTE), 'one footnote for a table of declared figures and for a table of volumes converted by the atlas: it calls the figure neither');
  assert.deepEqual(breaks(BAND_FOOTNOTE, { digits: false }), []);
  assert.ok(!/\d/.test(BAND_FOOTNOTE), 'the footnote holds none of the row\'s figures');
  assert.ok(!/because|due to|caused|reflects|re-export|transship|mirror/i.test(BAND_FOOTNOTE), 'no cause is claimed');
  // the footnote is made by the module, printed once, after the mark it explains and only when a shown row has the mark
  assert.equal((component.match(/bandFootnote/g) ?? []).length, 2, 'the import and the one place that prints it');
  assert.match(component, /const compared = shown\.filter\(\(r\) => r\.x != null && r\.xk != null\);/);
  assert.match(component, /\{compared\.length > 0 && <div class="mt-note mt-note-band muted small">‡ \{bandFootnote\(compared\.map\(\(r\) => \(\{ name: countryName\(r\.p\), said: said\(r\) \}\)\)\)\}<\/div>\}/);
  const [dagger, band] = ['† UN Comtrade estimated part', '‡ {bandFootnote('].map((x) => component.indexOf(x));
  assert.ok(dagger > 0 && dagger < band, 'the two footnotes in the order of their marks');
  // the mark: visible, beside the figure of the base year, with the sentence as its title and as text for a screen reader; the title of the cell does not hold the sentence
  assert.match(component, /<span class="mt-mark" title=\{compared\}>\s*<span aria-hidden="true">‡<\/span>\s*<span class="sr-only">\{compared\}<\/span>/);
  assert.match(component, /<span role="cell" class="mt-fig mt-c-base" title=\{baseText\}>/);
  // the real files: rows with the mark exist, in the table of a bloc, and each has the figure of the pair the sentence names
  const marked = rows.filter(({ s, rep }) => s.x !== undefined && rep.name != null && rep.cover != null);
  assert.ok(marked.length > 0, 'the real files hold a row of a bloc with x');
  for (const { g, s } of marked) assert.ok(isNum(s.xk), `${g} ${s.r} ${s.p}: x comes with xk`);
  // the sentence of a row, as the table prints it, is the one of the lane block
  assert.equal(xLine(2024, 'India', 0.96, false, '21.4 Mt'), "The 2024 figure declared by India is 0.96 times the 21.4 Mt that CEPII BACI has for the pair (the atlas's extract, all modes); the atlas does not establish why.");
  // the stylesheet: the footnote goes with the column of the mark below a phone's width
  assert.match(stylesheet, /@media \(max-width: 480px\)\s*\{[^@]*\.mt-c-base\s*\{\s*display: none;\s*\}\s*[^@]*\.mt-note-band\s*\{\s*display: none;/);
});

test('every x of the real files is a number above zero with two decimals, on a series with each month of the base year', () => {
  const withX = rows.filter(({ s }) => s.x !== undefined);
  assert.ok(withX.length > 0, 'the real files hold series outside the band');
  assert.ok(withX.length < rows.length / 3, 'a ratio is the exception, not the rule');
  for (const { g, f, s } of withX) {
    assert.ok(isNum(s.x) && s.x > 0, `${g} ${s.r} ${s.p}`);
    assert.equal(Math.round(s.x * 100) / 100, s.x, `${g} ${s.r} ${s.p}: two decimals`);
    assert.ok(s.b !== undefined || baseYear(s, f.from, f.base).n >= 1, `${g} ${s.r} ${s.p}: a base-year sum, from the file or from the months`);
    // the two come together: the CEPII BACI figure of the pair, in thousand tonnes with one decimal, above zero
    if (s.xk !== undefined) assert.ok(isNum(s.xk) && s.xk > 0 && Math.round(s.xk * 10) / 10 === s.xk, `${g} ${s.r} ${s.p}: xk`);
  }
});

test('the x of a series is the declared base-year sum over the raw CEPII BACI sum of its pair, read here from the extract; a pair is tested when its larger side reaches 500 kt and x is written where the ratio lies outside the band', () => {
  const withX = rows.filter(({ s }) => s.x !== undefined);
  const want = new Set(withX.map(({ g }) => g));
  // the code that the extract gives to Taiwan is read as Taiwan, and the destination of the pairs of S19_UNSPECIFIED as "Asia, not specified": both tables are read from clean.py
  const clean = read(repo, 'pipeline', 'trade', 'clean.py');
  const fix = Object.fromEntries([...clean.match(/^CODE_FIX = \{([^}]*)\}/m)[1].matchAll(/"(\w+)": "(\w+)"/g)].map((m) => [m[1], m[2]]));
  const unspecified = new Map([...clean.match(/^S19_UNSPECIFIED = \{([^}]*)\}/m)[1].matchAll(/\("([\w-]+)", "(\w+)"\): (\d+)/g)].map((m) => [`${m[1]}|${m[2]}`, Number(m[3])]));
  const unspecifiedPlace = clean.match(/^XAS = "(\w+)"/m)[1];
  assert.ok(Object.keys(fix).length > 0 && unspecified.size > 0 && unspecifiedPlace, 'the two tables of clean.py and the code of the unspecified place are read');
  const lines = zlib.gunzipSync(fs.readFileSync(path.join(repo, 'pipeline', 'cache', 'baci_flows.csv.gz'))).toString('utf8').split('\n');
  const col = Object.fromEntries(lines[0].split(',').map((n, i) => [n, i]));
  const yearly = new Map();
  for (const line of lines.slice(1)) {
    const c = line.split(',');
    if (!want.has(c[col.group]) || !c[col.t]) continue;
    const from = unspecified.get(`${c[col.group]}|${c[col.o]}`);
    const to = c[col.d] in fix && from !== undefined && Number(c[col.year]) >= from ? unspecifiedPlace : (fix[c[col.d]] ?? c[col.d]);
    const k = `${c[col.group]}|${c[col.year]}|${fix[c[col.o]] ?? c[col.o]}|${to}`;
    yearly.set(k, (yearly.get(k) ?? 0) + Number(c[col.t]) / 1000);
  }
  // the band of each source and the pairs outside it, as the builder's comparison file holds them: the Bureau's two flows share one band
  const checks = json(repo, 'pipeline', 'cache', 'monthly_trade_checks.json');
  const bandOf = (rep) => (rep.s === 'comtrade-monthly' ? checks.comtrade : rep.s === 'census-trade-monthly' ? (rep.f === 'X' ? checks.census : checks.census_imports) : checks).band;
  let checked = 0;
  for (const { g, f, s, rep } of withX) {
    const dest = s.r === 'EU27' ? EU27 : [s.r];
    // an import is the reporter's as destination, an export as origin
    const raw = s.f === 'X' ? yearly.get(`${g}|${f.base}|${s.r}|${s.p}`) ?? 0 : sum(dest.map((d) => yearly.get(`${g}|${f.base}|${s.p}|${d}`) ?? 0));
    const declared = baseYear(s, f.from, f.base).sum;
    assert.ok(raw > 0, `${g} ${s.r} ${s.p}: a pair with a ratio has a figure in the extract`);
    // a ratio is written where the larger of the two sides reaches 500 kt (the months of the file are rounded to its decimals: twelve units of the last place of
    // margin on the declared sum); xk is the CEPII BACI side, in thousand tonnes with one decimal
    assert.ok(Math.max(raw, declared) >= 500 - 12 * 10 ** -f.dec, `${g} ${s.r} ${s.p}: the pairs of the comparison are those whose larger side is 500 kt or more`);
    assert.ok(isNum(s.xk) && Math.abs(s.xk - raw) <= 0.05 + 1e-9, `${g} ${s.r} ${s.p}: xk ${s.xk} against ${raw}`);
    // the pair is one that the builder lists outside the band of its source, with the same ratio and the same CEPII BACI figure
    const band = bandOf(rep);
    const listed = band.pairs_outside.find((p) => p.group === g && p.r === s.r && p.p === s.p);
    assert.ok(listed, `${g} ${s.r} ${s.p}: listed outside the band of its source`);
    assert.ok(listed.ratio < band.lo || listed.ratio > band.hi, `${g} ${s.r} ${s.p}: the ratio ${listed.ratio} lies outside ${band.lo} to ${band.hi}`);
    assert.ok(Math.abs(s.x - listed.ratio) <= 0.005 + 1e-9 && Math.abs(s.xk - listed.baci_kt) <= 0.05 + 1e-9, `${g} ${s.r} ${s.p}: x and xk are the listed ratio and figure`);
    // the months of the file are rounded to the decimals of the file: twelve months, half a unit each (the sum of a year the file gives is one rounding)
    assert.ok(Math.abs(s.x - declared / raw) <= 0.005 + ((s.b === undefined ? 12 : 1) * 0.5 * 10 ** -f.dec) / raw, `${g} ${s.r} ${s.p}: x ${s.x} against ${declared / raw}`);
    checked++;
  }
  assert.ok(checked > 0);
  // and the other way: a pair that the builder lists outside its band and that has a series in the files carries x and xk, and no other series does
  let listedWithSeries = 0;
  for (const [band, flow] of [[checks.band, 'M'], [checks.census.band, 'X'], [checks.census_imports.band, 'M'], [checks.comtrade.band, 'M']]) {
    for (const p of band.pairs_outside) {
      const hit = rows.find(({ g, s }) => g === p.group && s.r === p.r && s.f === flow && s.p === p.p);
      if (!hit) continue;
      listedWithSeries++;
      assert.ok(hit.s.x !== undefined && hit.s.xk !== undefined, `${p.group} ${p.r} ${p.p}: outside the band, and no x and xk`);
    }
  }
  assert.ok(listedWithSeries > 0, 'some pair outside the band has a series');
  assert.equal(listedWithSeries, withX.length, 'a series carries x and xk exactly when the comparison file lists its pair outside its band');
});

// ---- the commodity page's folded table "Latest months, as declared"

const commodities = Object.keys(LANE_GROUPS).filter((id) => shownGroups(index, LANE_GROUPS[id]).length > 0);
/** The bloc reporters of every group with a file: what the chips are made of. */
const blocs = index.groups.flatMap((g) => blocReporters(files[g]).map((rep) => ({ g, f: files[g], rep })));

test('the groups of a commodity page that have a file are the page\'s groups that the index lists, in the page\'s order, and none when the index or the groups are missing', () => {
  assert.ok(commodities.length > 0, 'some commodity page has a file');
  for (const id of Object.keys(LANE_GROUPS)) {
    const want = LANE_GROUPS[id].filter((g) => index.groups.includes(g));
    assert.deepEqual(shownGroups(index, LANE_GROUPS[id]), want, id);
  }
  // a made index: a page whose groups have no file shows nothing, and the groups come in the page's order, not the index's
  assert.deepEqual(shownGroups({ groups: ['b', 'a'] }, ['x', 'y']), []);
  assert.deepEqual(shownGroups({ groups: ['b', 'a'] }, ['a', 'b', 'c']), ['a', 'b']);
  assert.deepEqual(shownGroups({ groups: [] }, ['a']), []);
  assert.deepEqual(shownGroups(null, ['a']), []);
  assert.deepEqual(shownGroups(undefined, ['a']), []);
  assert.deepEqual(shownGroups({ groups: ['a'] }, undefined), []);
  // the pages that exist in the real data: a page with one group has one table, one with two groups has two
  const one = commodities.find((id) => shownGroups(index, LANE_GROUPS[id]).length === 1);
  const two = commodities.find((id) => shownGroups(index, LANE_GROUPS[id]).length === 2);
  assert.ok(one && two, 'pages with one group and with two groups');
  assert.equal(commodities.filter((id) => shownGroups(index, LANE_GROUPS[id]).length > 1).every((id) => shownGroups(index, LANE_GROUPS[id]).length === LANE_GROUPS[id].filter((g) => index.groups.includes(g)).length), true);
});

test('every table lists the bloc series of its reporter, with the counts and the sums recomputed here, ordered by the sum of the last twelve months and never summed over', () => {
  assert.ok(blocs.length > 0);
  let rowsChecked = 0;
  let partial = 0;
  for (const { g, f, rep } of blocs) {
    const want = f.series.filter((s) => s.r === rep.r && s.f === rep.f);
    const rows = partnerRows(f, rep);
    assert.deepEqual([...rows.map((r) => r.p)].sort(), want.map((s) => s.p).sort(), `${g}: the rows are the series of the reporter`);
    assert.equal(new Set(rows.map((r) => r.p)).size, rows.length, `${g}: one row for each partner`);
    const end = indexOf(f.from, rep.to);
    const at = mn(`${f.base}-01`) - mn(f.from);
    for (const r of rows) {
      const s = want.find((x) => x.p === r.p);
      const a = figs12(s.v, end - 11);
      const b = isNum(s.b) ? [s.b] : figs12(s.v, at);
      const bn = isNum(s.b) ? 12 : b.length;
      assert.equal(r.last.n, a.length, `${g} ${r.p}: months with a figure`);
      if (a.length) near(r.last.sum, sum(a));
      else assert.equal(r.last.sum, null, `${g} ${r.p}: no zero for a window with no record`);
      assert.equal(r.base.n, bn, `${g} ${r.p}: months of the base year`);
      if (bn) near(r.base.sum, sum(b));
      else assert.equal(r.base.sum, null);
      if (a.length && bn && sum(b) > 0) near(r.change, (sum(a) / sum(b) - 1) * 100);
      else assert.equal(r.change, null, `${g} ${r.p}: no change without both sums`);
      if (a.length < 12) partial++;
      // x, xk and the shares of UN Comtrade's estimated weights go to the row as the file gives them
      assert.deepEqual([r.x, r.xk, r.e12, r.eb], [s.x, s.xk, s.e12, s.eb]);
      // the 24-month line: the last two years to the reporter's last month, a month with no figure kept as null
      const lead = rep.from ? indexOf(f.from, rep.from) : 0;
      const lo = Math.max(lead, end - 23);
      assert.deepEqual(r.trend, monthsFrom(f.from, end + 1).slice(lo).map((_, i) => (isNum(s.v[lo + i]) ? s.v[lo + i] : null)), `${g} ${r.p}: trend`);
      assert.equal(r.trendFrom, monthsFrom(f.from, end + 1)[lo]);
      rowsChecked++;
    }
    // the order: the sums of the last twelve months, largest first; then the rows with no month recorded, by the base year's sum; ties by code
    const key = rows.map((r) => [r.last.n > 0 ? 1 : 0, (r.last.n > 0 ? r.last.sum : r.base.sum) ?? -1, r.p]);
    for (let i = 1; i < key.length; i++) {
      const [x, y] = [key[i - 1], key[i]];
      assert.ok(x[0] > y[0] || (x[0] === y[0] && (x[1] > y[1] || (x[1] === y[1] && x[2] < y[2]))), `${g}: ${rows[i - 1].p} then ${rows[i].p} is not the order of the last twelve months`);
    }
    // the sum of the rows is not made: no row carries a total of partners
    assert.ok(!rows.some((r) => 'total' in r || 'sum' in r), `${g}: partners are not summed`);
  }
  assert.ok(rowsChecked > 0 && partial > 0, 'rows with a month with no record are in the real files, and are summed');
});

test('the rows are ordered by the sum of the last twelve months, the largest first, ties by partner code; a row with no month recorded among the twelve comes after, by its base year, and a row with a month missing keeps its place by the sum of the months it has', () => {
  const file = {
    from: '2024-01',
    base: 2024,
    series: [
      { r: 'EU27', f: 'M', p: 'AAA', v: [...Array(12).fill(100), ...Array(12).fill(1)] },
      { r: 'EU27', f: 'M', p: 'BBB', v: [...Array(12).fill(1), ...Array(12).fill(100)] },
      { r: 'EU27', f: 'M', p: 'CCC', v: [...Array(12).fill(50), ...Array(12).fill(50)] },
      { r: 'EU27', f: 'M', p: 'DDD', v: [...Array(12).fill(1), ...Array(12).fill(500).map((x, i) => (i === 4 ? null : x))] },
      { r: 'EU27', f: 'M', p: 'FFF', v: [...Array(12).fill(1), ...Array(12).fill(null)] },
      { r: 'EU27', f: 'M', p: 'GGG', v: [...Array(12).fill(7), ...Array(12).fill(null)] },
      { r: 'XXX', f: 'M', p: 'EEE', v: Array(24).fill(9999) },
    ],
  };
  const rows = partnerRows(file, { r: 'EU27', f: 'M', to: '2025-12' });
  // DDD has eleven months of 500: 5500, the largest sum; BBB 1200, CCC 600, AAA 12; FFF and GGG have no month of the twelve, and come after, GGG (base 84) before FFF (base 12)
  assert.deepEqual(rows.map((r) => r.p), ['DDD', 'BBB', 'CCC', 'AAA', 'GGG', 'FFF']);
  const d = rows.find((r) => r.p === 'DDD');
  assert.deepEqual([d.last.n, d.last.sum, d.base.n, d.base.sum], [11, 5500, 12, 12]);
  near(d.change, (5500 / 12 - 1) * 100);
  const g = rows.find((r) => r.p === 'GGG');
  assert.deepEqual([g.last.n, g.last.sum, g.base.sum, g.change], [0, null, 84, null]);
  assert.equal(rows.find((r) => r.p === 'BBB').change, (1200 / 12 - 1) * 100);
  assert.equal(rows.find((r) => r.p === 'AAA').base.sum, 1200);
  // the same reporter with another last month reads other months
  assert.deepEqual(partnerRows(file, { r: 'EU27', f: 'M', to: '2024-12' }).map((r) => r.p), ['AAA', 'CCC', 'GGG', 'BBB', 'DDD', 'FFF']);
  // a reporter's series only
  assert.deepEqual(partnerRows(file, { r: 'XXX', f: 'M', to: '2025-12' }).map((r) => r.p), ['EEE']);
});

test('orderRows breaks a tie of sums by partner code, in both groups of rows, and leaves its input alone', () => {
  const w = (n, s) => ({ n, sum: s, first: '', last: '' });
  const rows = [
    { p: 'CCC', last: w(12, 10), base: w(12, 1) },
    { p: 'AAA', last: w(9, 10), base: w(12, 99) },
    { p: 'ZZZ', last: w(0, null), base: w(12, 5) },
    { p: 'YYY', last: w(0, null), base: w(12, 5) },
    { p: 'XXX', last: w(0, null), base: w(0, null) },
    { p: 'BBB', last: w(12, 20), base: w(0, null) },
  ];
  const copy = JSON.stringify(rows);
  assert.deepEqual(orderRows(rows).map((r) => r.p), ['BBB', 'AAA', 'CCC', 'YYY', 'ZZZ', 'XXX']);
  assert.equal(JSON.stringify(rows), copy);
});

test('the bloc reporters of a file are those with a name and a coverage that have series, and the chip names the flow', () => {
  for (const { g, f, rep } of blocs) {
    assert.ok(rep.name && rep.cover, g);
    assert.ok(f.series.some((s) => s.r === rep.r && s.f === rep.f), g);
    assert.equal(reporterLabel(rep), `${rep.name}, ${rep.f === 'M' ? 'imports' : 'exports'}`);
  }
  // a member state is not a bloc, and a bloc with no series is not listed
  const made = { reporters: [{ r: 'EU27', f: 'M', name: 'Union', cover: {} }, { r: 'NLD', f: 'M' }, { r: 'USA', f: 'X', name: 'US', cover: {} }], series: [{ r: 'EU27', f: 'M' }, { r: 'NLD', f: 'M' }] };
  assert.deepEqual(blocReporters(made).map((r) => r.r), ['EU27']);
  assert.deepEqual(blocReporters({ reporters: made.reporters, series: [...made.series, { r: 'USA', f: 'X' }] }).map((r) => r.r), ['EU27', 'USA']);
  assert.equal(reporterLabel({ name: 'European Union (27)', r: 'EU27', f: 'M' }), 'European Union (27), imports');
});

test('the coverage line prints the file\'s cover as a percentage with one decimal and its total, and the pairs file gives the same cover', () => {
  assert.ok(blocs.length > 0);
  const EU = new Set(EU27);
  for (const { g, f, rep } of blocs) {
    const c = rep.cover;
    const label = `the ${g} label`;
    const text = coverText(rep, label, f.unit);
    const own = rep.r === 'USA' || rep.r === 'IND' ? rep.r : null;
    const us = own !== null;
    const who = rep.f === 'M' ? 'importer' : 'exporter';
    assert.equal(
      text,
      us
        ? `Pairs whose ${who} is ${own === 'IND' ? 'India' : 'the United States'} are ${(c.v * 100).toFixed(1)} % of the ${new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(c.tot)} ${f.unit} of the atlas's yearly flows for ${label} in ${c.y} (CEPII BACI with the atlas's corrections and estimates). The table gives the declarations of the ${who}; it covers no other pair.`
        : `Pairs whose importer is a member state of the European Union and whose exporter is outside it are ${(c.v * 100).toFixed(1)} % of the ${new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(c.tot)} ${f.unit} of the atlas's yearly flows for ${label} in ${c.y} (CEPII BACI with the atlas's corrections and estimates). The table gives the declarations of the importers; it covers no other pair.`,
      g,
    );
    assert.equal(sharePct(c.v), (c.v * 100).toFixed(1));
    assert.equal(totalText(c.tot), new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(c.tot));
    assert.match(text, /CEPII BACI/);
    assert.deepEqual(breaks(text.replace(/[\d,.]+/g, 'N').replace(`the ${g} label`, 'the product'), { digits: false }), [], g);
    // the cover is the share of the group's recorded tonnes whose importer is a member state and whose exporter is not, from the pairs file
    const pairs = json(repo, 'data', 'freight', 'pairs', `${g}.json`);
    const at = Object.fromEntries(pairs.cols.map((n, i) => [n, i]));
    let total = 0;
    let eu = 0;
    for (const row of pairs.rows) {
      total += row[at.kt];
      if (us ? row[rep.f === 'M' ? at.d : at.o] === own : EU.has(row[at.d]) && !EU.has(row[at.o])) eu += row[at.kt];
    }
    assert.equal(c.y, pairs.y, `${g}: the year of the cover is the pairs file's`);
    assert.ok(Math.abs(c.v - eu / total) <= 0.0005 + 1e-9, `${g}: cover ${c.v} against ${eu / total}`);
    // the pairs file's tonnes are thousand tonnes; the total is in the unit of the lane file's page
    const tot = f.unit === 'Mt' ? total / 1000 : total;
    assert.equal(f.unit, laneFiles[g].unit);
    assert.ok(Math.abs(c.tot - tot) <= (f.unit === 'Mt' ? 0.05 : 0.5) + 1e-9, `${g}: total ${c.tot} against ${tot}`);
  }
  // a small share is printed as it is; nothing is left out because it is small
  assert.match(coverText({ r: 'EU27', f: 'M', cover: { v: 0.004, y: 2031, tot: 12 } }, 'x', 'Mt'), /are 0\.4 % of the 12 Mt/);
  assert.equal(
    coverText({ name: 'European Union (27)', r: 'EU27', f: 'M', cover: { v: 0.206, y: 2031, tot: 2263.5 } }, 'crude oil', 'Mt'),
    "Pairs whose importer is a member state of the European Union and whose exporter is outside it are 20.6 % of the 2,263.5 Mt of the atlas's yearly flows for crude oil in 2031 (CEPII BACI with the atlas's corrections and estimates). The table gives the declarations of the importers; it covers no other pair.",
  );
  // the total is the atlas's own yearly flows, which are not what CEPII BACI records: the sentence does not say that CEPII BACI records it
  assert.ok(!/that CEPII BACI records/.test(coverText({ r: 'EU27', f: 'M', cover: { v: 0.2, y: 2031, tot: 5 } }, 'x', 'Mt')));
});

test('what the tables of a page cover is said once: under the first table whose reporter stands at the same end, and the share under each', () => {
  const eu = { r: 'EU27', f: 'M', cover: { v: 0.2, y: 2031, tot: 5 } };
  const us = { r: 'USA', f: 'X', cover: { v: 0.3, y: 2031, tot: 5 } };
  assert.equal(coverRule(eu), 'The table gives the declarations of the importers; it covers no other pair.');
  assert.equal(coverRule(us), 'The table gives the declarations of the exporter; it covers no other pair.');
  for (const rep of [eu, us]) {
    assert.ok(coverText(rep, 'corn', 'Mt').endsWith(`). ${coverRule(rep)}`));
    assert.equal(coverText(rep, 'corn', 'Mt', true), coverText(rep, 'corn', 'Mt').replace(` ${coverRule(rep)}`, ''));
  }
  // the page gives the rule to the first group that has it: the reporters chosen in the groups may differ
  const part = component.slice(component.indexOf('export function CommodityMonthly'));
  assert.match(part, /const rules = reporters\.map\(coverRule\);/);
  assert.match(part, /said=\{rules\.indexOf\(rules\[i\]\) < i\}/);
});

test('the title of the coverage line says the share the line says, as a calculation, for each reporter', () => {
  for (const { g, f, rep } of blocs) {
    const label = `the ${g} label`;
    const text = coverText(rep, label, f.unit);
    const title = coverTitle(rep, label, f.unit);
    assert.ok(title.startsWith('Atlas calc: '), g);
    // the share and its basis are said in the title as in the line: the line's first sentence is the title's, but for its lead
    assert.equal(title.slice('Atlas calc: '.length), text.slice(0, text.indexOf('. The table gives')), g);
  }
  // the component gives the line the title of the function, not a sentence of its own
  assert.match(component, /title=\{coverTitle\(\{ \.\.\.rep, cover \}, lowerName\(name\), m\.unit\)\}/);
  assert.ok(!/the share of the tonnes of the group in CEPII BACI/.test(component), 'the title of the line is the function\'s, not a sentence of the share of the tonnes in CEPII BACI');
});

test('the table prints ten rows at first and "Show all (n)" for the rest, as the other monthly tables do', () => {
  assert.equal(ROWS_SHOWN, 10);
  assert.match(component, /rows\.slice\(0, ROWS_SHOWN\)/);
  assert.match(component, /rows\.length > ROWS_SHOWN/);
  assert.match(component, /`Show all \(\$\{rows\.length\}\)`/);
  assert.match(component, /aria-expanded=\{all\}/);
  assert.ok(blocs.some(({ f, rep }) => f.series.filter((s) => s.r === rep.r && s.f === rep.f).length > ROWS_SHOWN), 'a real table has more rows than are shown at first');
});

test('the commodity block is a folded section with `latest`, no aside, nothing stored, no download, and it asks only for the groups of the page that the index lists', () => {
  const part = component.slice(component.indexOf('export function CommodityMonthly'));
  assert.match(part, /<Section fold latest title="Latest months, as declared">/);
  assert.ok(!/<Section[^>]*\baside=/.test(part), 'no aside year tag');
  assert.ok(!/<Section[^>]*\bopen\b/.test(part), 'closed at first');
  assert.match(part, /groups\?\.length/);
  assert.match(part, /shownGroups\(ix, groups\)\.map\(loadGroup\)/);
  assert.match(part, /loadOptional<LanesMonthlyIndex>\(`\$\{FOLDER\}\/index\.json`\)/);
  // with nothing to show, the status region stays only while the load runs (with the place of the block's line, so that the lines under it do not move when it
  // comes) or when a listed file failed: a page whose groups have no file keeps no empty element
  assert.match(part, /const bare = !got \? <>\{status\}<FoldWait \/><\/> : got\.failed \? status : null;/);
  assert.match(part, /if \(!files\.length\) return bare;/);
  assert.match(part, /if \(!groupsShown\.length\) return bare;/);
  assert.ok(!/return status;/.test(part), 'the region is never returned alone without that rule');
  // the chips are component state and nothing else
  assert.match(component, /const \[chosen, setChosen\] = useState<Record<string, number>>\(\{\}\)/);
  assert.match(component, /onClick=\{\(\) => setAt\(k\)\}/);
  assert.ok(!/hash|history\.|location|URLSearchParams|store|signal/.test(component.replace(/import [^;]*;/g, '').replace(/select\(\{ kind: 'country'/g, '')), 'no address and no store: the chips are state of the component');
  assert.ok(!/Placeholder|Skeleton|CsvAction|download/i.test(component));
});

test('the commodity block prints the definition, the coverage line, the source line with the date read and the disclaimer after the last source line', () => {
  assert.equal(MONTHLY_DEFINITION, "Each reporter declares its own trade: the figures are not reconciled with the other side's and are not added to the BACI flows.");
  assert.deepEqual(breaks(MONTHLY_DEFINITION), []);
  const part = component.slice(component.indexOf('export function CommodityMonthly'));
  assert.match(component, /\{MONTHLY_DEFINITION\}/);
  assert.match(component, /coverText\(\{ \.\.\.rep, cover \}, lowerName\(name\), m\.unit, said\)/);
  const group = component.slice(component.indexOf('function GroupMonthly'), component.indexOf('export function CommodityMonthly'));
  assert.match(group, /<Src rep=\{rep\} y=\{`monthly, to \$\{monthLabel\(rep\.to\)\}`\}/);
  assert.ok(!/SourceLine|SourcesLine|ComtradeLine/.test(group), 'the table\'s source line is the lane block\'s component, not a line of its own');
  assert.match(group, /srcNote\(name, rep, rep\.f, m\.unit, staleText\(rep\.stale\)\)/);
  assert.match(lib.slice(lib.indexOf('export function sourceNote')), /readText\(rep\.read\)/, 'the date read is in the note of every source line');
  assert.ok(group.indexOf('coverText') < group.indexOf('<Src '), 'the coverage line comes before the source line');
  assert.ok(part.lastIndexOf('{disclaimer && ') > part.indexOf('groupsShown.map'), 'the disclaimer follows the groups and their source lines');
  assert.match(component, /title=\{coverTitle\(\{ \.\.\.rep, cover \}, lowerName\(name\), m\.unit\)\}/);
  for (const w of ['Last 12 months', 'as declared', 'Change', '24 months', 'no figure', 'Show fewer']) assert.ok(component.includes(w), w);
  assert.ok(lib.includes('of 12 months'), 'the count of months under a sum');
});

test('a group is headed by its name when the page has several, or when the group is not the page\'s own commodity (coal on the page of thermal coal)', () => {
  assert.match(component, /files\.length > 1 \|\| groupName\(m\)\.toLowerCase\(\) !== page\?\.toLowerCase\(\)/);
  assert.match(component, /title=\{titled\(m\) \? groupName\(m\) : undefined\}/);
  // the groups of the two coal pages are shared: the same file serves both
  assert.ok(LANE_GROUPS['thermal-coal'].every((g) => LANE_GROUPS['met-coal'].includes(g)));
  assert.equal(files.coal.label, 'Coal (all types)');
});

test('the commodity page holds the block once, right after the seaborne lanes and before the secondary blocks', () => {
  const view = read(web, 'src', 'components', 'views', 'CommodityView.tsx');
  assert.equal((view.match(/<CommodityMonthly /g) ?? []).length, 1);
  assert.match(view, /import \{ CommodityMonthly \} from '\.\.\/MonthlyTrade';/);
  assert.match(view, /<LaneSummary id=\{id\} color=\{color\} \/>\n\s*<CommodityMonthly id=\{id\} color=\{color\} caveats=\{caveats \?\? null\} \/>\n\s*\{\/\* the secondary blocks/);
});

test('the table is in its own classes, its base-year column goes to the row\'s title on a phone, and nothing in the stylesheet is a colour of its own', () => {
  assert.match(stylesheet, /\.mt-table\b/);
  assert.match(stylesheet, /\.mt-row\b/);
  assert.match(stylesheet, /@media \(max-width: 480px\) \{[\s\S]*\.mt-c-base \{\s*display: none;/);
  assert.match(component, /title=\{`\$\{name\}: \$\{baseText\}`\}/);
  assert.match(component, /<TrendLine vals=\{r\.trend\} at=\{r\.trend\.length - 1\} w=\{56\} title=\{trendTitle\(r, unit, est\)\} \/>/);
  assert.ok(!/EnergyMonthly|LaneTable/.test(component), 'the energy blocks and the lane table are not used');
});

test('the words of the commodity block type no month, no year and no count, and tell the visitor nothing to do', () => {
  const part = component.replace(/([A-Za-z])'([a-z])/g, '$1\u2019$2').slice(component.indexOf('function groupName'));
  // the words that name what UN Comtrade estimated, and the basis of the share of a table (the atlas's yearly flows, with its corrections and estimates), are the only places where the words of the block say "estimate"
  const allowed = (t) => t.replace('† UN Comtrade estimated part of the net weight of the partners marked.', '').replace('(declared, or estimated by UN Comtrade where it says so)', '').replace("(CEPII BACI with the atlas's corrections and estimates)", '');
  const strings = allowed([...part.matchAll(/(['"`])((?:\\.|(?!\1)[^\\])*)\1/g)].map((m) => m[2]).join(' | '));
  const libPart = allowed(lib.slice(lib.indexOf('export const MONTHLY_DEFINITION')));
  for (const text of [strings, libPart.replace(/\$\{[^}]*\}/g, '')]) {
    assert.ok(!/\b(19|20)\d\d\b/.test(text), 'a year is typed');
    assert.ok(!/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/.test(text.replace(/Atlas calc/g, '')), 'a month is typed');
    // the two windows of the method (the last twelve months, the line of two years) are the labels of the columns, not counts of the data
    assert.ok(!/\b\d+ (lanes?|groups?|series|partners?|rows?|months?|countries)\b/.test(text.replace(/\b(12|24) months\b/g, '')), 'a count is typed');
    for (const w of [/\bsee\b/i, /\bclick\b/i, /\bchoose\b/i, /\bselect\b/i, /\bestimate/i, /\btoday\b/i]) assert.ok(!w.test(text), String(w));
  }
  assert.ok(part.includes('Atlas calc: sum of the monthly figures of'));
  for (const t of ['so no sum is shown', 'Atlas calc: the last 12 months against']) assert.ok(lib.includes(t), t);
  assert.deepEqual(breaks('Atlas calc: sum of the monthly figures of the reporter', { digits: true }), []);
});

// ---------------------------------------------------------------- the exports of the United States: a second reporter on the same lane and the same group
import { disclaimerFor, leadOf, dayText, staleText } from '../src/lib/monthlyTrade.ts';

/** A group file with two reporters made here: the importers' declarations (Netherlands, from the file's first month) and the exports of the United States (from a later month, with a base year of its own). */
const two = () => ({
  group: 'g', unit: 'Mt', u: 'kt', dec: 1, from: '2024-01', base: 2024, to: '2025-08',
  reporters: [
    { r: 'EU27', f: 'M', s: 'eurostat-comext', name: 'European Union (27)', to: '2025-08', codes: ['1'], cover: { v: 0.2, y: 2024, tot: 100 } },
    { r: 'NLD', f: 'M', s: 'eurostat-comext', to: '2025-08', codes: ['1'] },
    { r: 'USA', f: 'X', s: 'census-trade-monthly', name: 'United States', from: '2025-01', to: '2025-08', codes: ['2'], cover: { v: 0.3, y: 2024, tot: 100 }, stale: { '2025-03': '2026-12-05', '2025-04': '2026-12-05', '2025-02': '2026-11-01' } },
  ],
  series: [
    { r: 'NLD', f: 'M', p: 'USA', v: Array.from({ length: 20 }, (_, i) => i + 1) },
    { r: 'USA', f: 'X', p: 'NLD', v: [...Array(12).fill(null), 5, 6, 7, 8, 9, 10, 11, 12], b: 60 },
    { r: 'USA', f: 'X', p: 'MEX', v: [...Array(12).fill(null), 1, 2, 3, 4, 5, 6, 7, 8], b: 9.5 },
    { r: 'EU27', f: 'M', p: 'USA', v: Array.from({ length: 20 }, (_, i) => 2 * i + 1) },
  ],
});

test('a lane that two reporters speak for finds both series, and a lane that one speaks for finds only its own', () => {
  const f = two();
  const both = laneSeries(f, { o: 'USA', d: 'NLD' });
  assert.deepEqual(both.map((s) => `${s.r}${s.f}${s.p}`), ['NLDMUSA', 'USAXNLD']);
  assert.deepEqual(laneSeries(f, { o: 'USA', d: 'MEX' }).map((s) => `${s.r}${s.f}${s.p}`), ['USAXMEX']);
  assert.deepEqual(laneSeries(f, { o: 'NLD', d: 'USA' }).map((s) => `${s.r}${s.f}${s.p}`), [], 'a lane the other way round has none: an export is the origin\'s, an import the destination\'s');
});

test('the base year is the sum the file gives when the series has one, and the sum of its twelve months when it has not', () => {
  const f = two();
  const of = (s) => baseYear(s, f.from, f.base);
  assert.deepEqual([of(f.series[1]).n, of(f.series[1]).sum], [12, 60]);
  assert.deepEqual([of({ v: f.series[0].v }).n, of({ v: f.series[0].v }).sum], [12, sum(f.series[0].v.slice(0, 12))]);
  assert.deepEqual([of({ v: f.series[1].v }).n, of({ v: f.series[1].v }).sum], [0, null], 'no figure in the months of the base year and no sum: none recorded');
  assert.deepEqual([of({ v: [], b: 0.5 }).n, of({ v: [], b: 0.5 }).sum], [12, 0.5]);
});

test('a reporter that starts after the file does says so with `from`: nothing before it is a gap', () => {
  const f = two();
  assert.equal(leadOf(f, f.reporters[0]), 0);
  assert.equal(leadOf(f, f.reporters[2]), 12);
  const us = f.series[1];
  const lead = leadOf(f, f.reporters[2]);
  assert.deepEqual(gapRanges(us.v, f.from, '2025-08', monthsFrom(f.from, 20).length - lead), [], 'no month of the United States is missing from its first month');
  assert.deepEqual(gapRanges(us.v, f.from, '2025-08', 20), [{ from: '2024-01', to: '2024-12', count: 12 }], 'counted from the file\'s first month the twelve months before it would be gaps');
});

test('the partner rows of a reporter that starts later begin at its own first month and print the base year the file gives', () => {
  const f = two();
  const rows24 = partnerRows(f, f.reporters[2]);
  assert.deepEqual(rows24.map((r) => r.p), ['NLD', 'MEX'], 'ordered by the sum of the last twelve months');
  for (const r of rows24) {
    assert.equal(r.trendFrom, '2025-01');
    assert.equal(r.trend.length, 8);
    assert.ok(r.trend.every(isNum));
  }
  assert.deepEqual([rows24[0].base.n, rows24[0].base.sum], [12, 60]);
  // the reporter has eight months among the twelve that end with its last: the sum of those eight, counted as eight
  assert.deepEqual([rows24[0].last.n, rows24[0].last.sum], [8, 68]);
  near(rows24[0].change, (68 / 60 - 1) * 100);
  assert.deepEqual([rows24[1].last.n, rows24[1].last.sum, rows24[1].base.sum], [8, 36, 9.5]);
});

test('the sources that ask for a sentence under their figures are the ones whose terms say so', () => {
  assert.equal(disclaimerFor('eurostat-comext'), MONTHLY_DISCLAIMER);
  assert.equal(disclaimerFor('census-trade-monthly'), null);
  assert.equal(disclaimerFor(undefined), null);
  assert.ok(!/Census/.test(MONTHLY_DISCLAIMER));
});

test('the months posted again and not read again are named together by the date of the file whose figures the page shows', () => {
  const f = two();
  assert.equal(staleText(undefined), '');
  assert.equal(staleText({}), '');
  assert.equal(staleText(f.reporters[2].stale), 'Feb 2025: figures of the file read on 1 Nov 2026; Mar 2025, Apr 2025: figures of the file read on 5 Dec 2026');
  assert.equal(staleText(f.reporters[2].stale, (m) => m >= '2025-04'), 'Apr 2025: figures of the file read on 5 Dec 2026');
  assert.equal(dayText('2026-12-05'), '5 Dec 2026');
  assert.equal(dayText('soon'), '');
});

test('the coverage line of the exporter says whose exports it counts and that it covers no other pair', () => {
  const f = two();
  const text = coverText({ ...f.reporters[2], cover: f.reporters[2].cover }, 'corn', 'Mt');
  assert.equal(text, "Pairs whose exporter is the United States are 30.0 % of the 100 Mt of the atlas's yearly flows for corn in 2024 (CEPII BACI with the atlas's corrections and estimates). The table gives the declarations of the exporter; it covers no other pair.");
  assert.deepEqual(breaks(text, { digits: true }), [], 'no instruction');
});

// ---------------------------------------------------------------- a lane that two countries declare: the importer's line and the exporter's, never averaged
test('arrangeReadings puts what the importer declared first whatever the order given, keeps one reading, and leaves its input alone', () => {
  const m = { id: 'm', s: { f: 'M' } };
  const x = { id: 'x', s: { f: 'X' } };
  const m2 = { id: 'm2', s: { f: 'M' } };
  const given = [x, m];
  assert.deepEqual(arrangeReadings(given).map((r) => r.id), ['m', 'x']);
  assert.deepEqual(given.map((r) => r.id), ['x', 'm'], 'the input is not reordered');
  assert.deepEqual(arrangeReadings([m, x]).map((r) => r.id), ['m', 'x']);
  assert.deepEqual(arrangeReadings([x]).map((r) => r.id), ['x']);
  assert.deepEqual(arrangeReadings([m]).map((r) => r.id), ['m']);
  assert.deepEqual(arrangeReadings([]), []);
  assert.deepEqual(arrangeReadings([m2, m]).map((r) => r.id), ['m2', 'm'], 'two of one kind keep their order');
});

test('laneSeries gives two series for a lane the United States exports on and a member state imports, and one for a lane that only one of them declares; the arranged order is the importer\'s first', () => {
  const f = two();
  const both = laneSeries(f, { o: 'USA', d: 'NLD' });
  assert.equal(both.length, 2);
  assert.deepEqual(arrangeReadings(both.map((s) => ({ s }))).map((x) => `${x.s.r}${x.s.f}`), ['NLDM', 'USAX']);
  assert.equal(laneSeries(f, { o: 'USA', d: 'MEX' }).length, 1);
  const one = { ...f, series: f.series.filter((s) => s.r === 'USA') };
  assert.deepEqual(arrangeReadings(laneSeries(one, { o: 'USA', d: 'NLD' }).map((s) => ({ s }))).map((x) => x.s.r), ['USA'], 'a lane with one reading is as it was');
});

test('declaredBy names the country on its line, and twoNote says each country declares its own trade, that nothing is reconciled or averaged, and claims no cause', () => {
  assert.equal(declaredBy('Spain'), 'Declared by Spain');
  const note = twoNote(2024);
  assert.ok(note.includes('Each country declares its own trade; the two figures are not reconciled and are not averaged.'), note);
  assert.ok(note.includes('CEPII BACI figure of 2024'));
  assert.ok(!/because|due to|caused|reflects|re-export|transship|mirror|gap|discrepan/i.test(note), 'no cause is claimed');
  assert.ok(!/\b(see|click|choose|note)\b/i.test(note), 'nothing to do');
  assert.deepEqual(breaks(twoNote('base'), { digits: true }), []);
});

test('nullGaps names the stretches between two figures with none, and nothing before the first or after the last', () => {
  const x = [10, 20, 30, 40, 50, 60, 70];
  assert.deepEqual(nullGaps([1, null, null, 2, 3, null, null], x), [[10, 40]]);
  assert.deepEqual(nullGaps([null, 1, 2, null, 3, null, 4], x), [[30, 50], [50, 70]]);
  assert.deepEqual(nullGaps([null, null, 1, 2, 3, null, null], x), []);
  assert.deepEqual(nullGaps([null, null, null], x), []);
  assert.deepEqual(nullGaps([1, 2, 3], x), []);
});

test('chartSpan runs from the earliest first month to the latest last month of the readings, so that a reading that lags three months ends where it ends', () => {
  const file = { from: '2024-01' };
  assert.deepEqual(chartSpan(file, [{ to: '2025-08' }, { from: '2025-01', to: '2025-08' }]), { lead: 0, span: 20 });
  assert.deepEqual(chartSpan(file, [{ from: '2025-01', to: '2025-08' }, { from: '2025-01', to: '2025-05' }]), { lead: 12, span: 8 });
  const lag = chartSpan(file, [{ from: '2025-01', to: '2025-05' }, { from: '2025-01', to: '2025-08' }]);
  assert.deepEqual(lag, { lead: 12, span: 8 }, 'the span reaches the later of the two ends: the reading that stops three months earlier is a line that stops');
});

test('a lane of two countries is one chart with two lines (no bars, the second dashed), one note, a row and a source line for each, and the disclaimer once', () => {
  const two_ = component.slice(component.indexOf('function MonthlyTwo'), component.indexOf('export function LaneMonthly'));
  assert.ok(two_.length > 500);
  assert.equal([...two_.matchAll(/<TimeChart\b/g)].length, 1, 'one chart');
  assert.ok(!/\bbars\b/.test(two_), 'the bars are off');
  assert.match(two_, /\.\.\.\(k > 0 \? \{ dash: EXPORT_DASH \} : \{\}\)/, 'the second line is dashed, the first is not');
  assert.match(two_, /: declaredBy\(countryName\(rep\.r\)\), values/, 'the label of a line is the reporter\'s, with the name of the label of an estimate added only for one');
  assert.equal([...two_.matchAll(/<ReadingRow\b/g)].length, 1);
  assert.match(two_, /rows\.map\(\(r\) => \(\s*<ReadingRow/, 'a row of sums for each reading');
  assert.equal([...two_.matchAll(/twoNote\(/g)].length, 1, 'one note');
  assert.equal([...two_.matchAll(/<Src\b/g)].length, 1);
  assert.match(two_, /rows\.map\(\(\{ s, rep \}\) => \(\s*<Src/, 'a source line for each reading, mapped from the readings');
  assert.equal([...two_.matchAll(/mt-disclaimer/g)].length, 1, 'the disclaimer once');
  assert.match(two_, /rows\.map\(\(r\) => disclaimerFor\(r\.rep\.s\)\)\.find\(Boolean\)/, 'the disclaimer is the one a reporter\'s source asks for: Eurostat\'s, never the Census\'');
  assert.ok(two_.indexOf('<TimeChart') < two_.indexOf('<ReadingRow') && two_.indexOf('<ReadingRow') < two_.indexOf('twoNote(') && two_.indexOf('twoNote(') < two_.indexOf('<Src') && two_.indexOf('<Src') < two_.indexOf('mt-disclaimer'), 'the order');
});

test('the two declarations are never averaged, added or subtracted: one line of values for each reading, each from its own series', () => {
  const two_ = component.slice(component.indexOf('function MonthlyTwo'), component.indexOf('export function LaneMonthly'));
  assert.ok(!/average|mean\b|reduce\(|Math\.(max|min)\(\s*\.\.\.rows|\/ ?2\b|\bsum\b/i.test(code(two_)), 'no arithmetic over the two readings');
  assert.match(two_, /rows\.map\(\(\{ s, rep \}, k\) => \{/, 'the lines are mapped one for one from the readings');
  assert.match(two_, /s\.v\[lead \+ i\]/, 'each line reads its own series');
  const lane = component.slice(component.indexOf('export function LaneMonthly'));
  assert.match(lane, /rows\.length === 2 && rows\[0\]\.s\.f !== rows\[1\]\.s\.f \?/, 'the lane of two reporters of two flows is the only one drawn as one chart');
  assert.match(lane, /rows\.map\(\(\{ s, rep \}\) => <MonthlyOne/, 'a lane of one reporter keeps its block as it was');
  assert.match(lane, /arrangeReadings\(/);
});

test('the dash of the second line is a pair of positive numbers and the readout is one: the chart is not given a second readout', () => {
  assert.ok(Array.isArray(EXPORT_DASH) && EXPORT_DASH.length === 2 && EXPORT_DASH.every((n) => n > 0));
  const two_ = component.slice(component.indexOf('function MonthlyTwo'), component.indexOf('export function LaneMonthly'));
  assert.equal([...two_.matchAll(/readoutFormat=/g)].length, 1);
  assert.match(two_, /foot=\{false\}/);
});

// ---- the real files of the United States, recomputed here from the cache of the Census files (whole kilograms by month, group and the Bureau's country code)
const cacheDir = path.join(repo, 'pipeline', 'cache');
const censusRows = zlib.gunzipSync(fs.readFileSync(path.join(cacheDir, 'monthly_census.csv.gz'))).toString('utf8').trim().split('\n').slice(1).map((l) => l.split(','));
const censusMeta = json(cacheDir, 'monthly_census_meta.json');
/** A line of a CSV file with fields in double quotes where they hold a comma. */
const csvLine = (l) => [...l.matchAll(/("([^"]*)"|[^,]*)(,|$)/g)].slice(0, 4).map((m) => (m[2] !== undefined ? m[2] : m[1]));
const countryIso = new Map(read(cacheDir, 'census_country_iso.csv').trim().split('\n').slice(1).map(csvLine).filter((c) => c[2]).map((c) => [c[0], c[2]]));
/** {flow: {group: {iso3: {month or year: kg}}}}: X the exports of the United States, M its imports. */
const censusBy = { X: {}, M: {} };
for (const [m, f, group, cty, kg, , unit] of censusRows) {
  if (unit) continue; // a row in a volume unit (barrels, cubic metres): the builder converts it, and it has no kilograms here
  const iso = countryIso.get(cty);
  if (!iso) continue;
  const d = ((censusBy[f][group] ??= {})[iso] ??= {});
  d[m] = (d[m] ?? 0) + Number(kg);
}
const ktRounded = (kg, dec) => Math.round((kg / 1e6) * 10 ** dec + 1e-9) / 10 ** dec;
/** The groups whose file has the United States as a reporter of a flow. */
const usFiles = (flow) => index.groups.filter((g) => files[g].reporters.some((r) => r.r === 'USA' && r.f === flow));
const usRep = (f, flow) => f.reporters.find((r) => r.r === 'USA' && r.f === flow);
/** The groups whose United States figures are sums of kilograms of the cache: not the groups the builder converts from a volume (their reporter says `est`). */
const usMassFiles = (flow) => usFiles(flow).filter((g) => usRep(files[g], flow).est !== true);
/** The lane's end that the United States is on: the origin of an export, the destination of an import. */
const usLanes = (g, flow) => laneFiles[g].lanes.filter((l) => (flow === 'X' ? l.o === 'USA' : l.d === 'USA' && l.o !== 'USA') && (l.set === 'main' || l.set === 'history'));
const partnerOf = (l, flow) => (flow === 'X' ? l.d : l.o);

for (const flow of ['X', 'M']) {
  const what = flow === 'X' ? 'exporter' : 'importer';

  test(`the United States is the ${what} of some group files, and its series are all ${flow === 'X' ? 'exports' : 'imports'}`, () => {
    assert.ok(usFiles(flow).length > 0);
    for (const g of usFiles(flow)) {
      const f = files[g];
      const rep = usRep(f, flow);
      assert.deepEqual([rep.f, rep.s, rep.name], [flow, 'census-trade-monthly', 'United States']);
      for (const s of f.series.filter((x) => x.r === 'USA' && x.f === flow)) assert.equal(s.f, flow, `${g} ${s.p}`);
      // the builder's order: the importers of Eurostat, then the exports of the United States, then its imports, then India's imports (UN Comtrade)
      const order = f.reporters.map((r) => (r.r === 'USA' ? `USA${r.f}` : r.r === 'IND' ? 'IND' : 'EU'));
      assert.deepEqual(order, [...order].sort((a, b) => ['EU', 'USAX', 'USAM', 'IND'].indexOf(a) - ['EU', 'USAX', 'USAM', 'IND'].indexOf(b)), `${g}: the order of the reporters`);
    }
  });

  test(`every series of the United States as ${what} is recomputed from the cache and the country table, in thousand tonnes with the decimals of the file, and its base year is the sum of the file of December`, () => {
    let checked = 0;
    for (const g of usMassFiles(flow)) {
      const f = files[g];
      const rep = usRep(f, flow);
      for (const s of f.series.filter((x) => x.r === 'USA' && x.f === flow)) {
        const by = censusBy[flow][g]?.[s.p] ?? {};
        const months = monthsFrom(f.from, s.v.length);
        s.v.forEach((v, i) => {
          const kg = by[months[i]];
          if (v === null) assert.ok(!kg, `${g} ${s.p} ${months[i]}: a month with a figure is not null`);
          else near(v, ktRounded(kg, f.dec));
        });
        for (const [m, kg] of Object.entries(by)) if (/^\d{4}-\d\d$/.test(m) && m <= rep.to) assert.ok(isNum(s.v[indexOf(f.from, m)]) || kg <= 0, `${g} ${s.p} ${m}: a month of the cache is in the series`);
        const base = by[String(f.base)];
        if (base && ktRounded(base, f.dec) > 0) near(s.b, ktRounded(base, f.dec));
        else assert.equal(s.b, undefined, `${g} ${s.p}: no sum of the base year, no b`);
        checked++;
      }
    }
    assert.ok(checked > 0);
  });

  test(`the ${what} starts where the cache starts: its from is the cache's first month, and no value is before it`, () => {
    for (const g of usFiles(flow)) {
      const f = files[g];
      const rep = usRep(f, flow);
      const first = censusMeta.window_from;
      assert.ok(indexOf(f.from, first) >= 0);
      if (f.from === first) assert.equal(rep.from, undefined, `${g}: the reporter starts where the file starts, so it says nothing`);
      else {
        assert.equal(rep.from, first);
        for (const s of f.series.filter((x) => x.r === 'USA' && x.f === flow)) assert.ok(s.v.slice(0, indexOf(f.from, first)).every((v) => v === null), `${g} ${s.p}`);
      }
      const lastFigure = monthsFrom(f.from, 1200)[Math.max(...f.series.filter((x) => x.r === 'USA' && x.f === flow).map((s) => s.v.length)) - 1];
      assert.ok(rep.to >= lastFigure, `${g}: the latest month the reporter reported is not before the last figure of any of its series`);
    }
  });

  test(`a lane that ${flow === 'X' ? 'starts' : 'ends'} in the United States has its series when the cache holds three months of figures for it`, () => {
    let one = 0;
    for (const g of usMassFiles(flow)) {
      const f = files[g];
      for (const lane of usLanes(g, flow)) {
        const by = censusBy[flow][g]?.[partnerOf(lane, flow)] ?? {};
        const n = Object.entries(by).filter(([m, kg]) => /^\d{4}-\d\d$/.test(m) && kg > 0).length;
        const got = laneSeries(f, lane).filter((s) => s.r === 'USA');
        assert.equal(got.length, n >= 3 ? 1 : 0, `${lane.id}`);
        assert.equal(got.every((s) => s.f === flow), true, lane.id);
        if (got.length) one++;
      }
    }
    assert.ok(one > 0);
  });
}

test('a lane that the United States starts and a member state of the Union ends is declared by two reporters, the importer\'s series first once arranged; a lane that ends in the United States has one', () => {
  let two = 0;
  let ending = 0;
  for (const g of usFiles('X')) {
    const f = files[g];
    for (const lane of laneFiles[g].lanes.filter((l) => l.o === 'USA')) {
      const got = laneSeries(f, lane);
      if (got.length === 2) {
        two++;
        assert.deepEqual(got.map((s) => s.f).sort(), ['M', 'X'], lane.id);
        const arranged = arrangeReadings(got.map((s) => ({ s })));
        assert.deepEqual(arranged.map((x) => `${x.s.f}${x.s.r}${x.s.p}`), [`M${lane.d}USA`, `XUSA${lane.d}`], lane.id);
      }
    }
  }
  for (const g of usFiles('M')) {
    for (const lane of laneFiles[g].lanes.filter((l) => l.d === 'USA' && l.o !== 'USA')) {
      const got = laneSeries(files[g], lane);
      assert.ok(got.length <= 1, `${lane.id}: nobody declares the other end of a lane that ends in the United States`);
      if (got.length) {
        ending++;
        assert.deepEqual([got[0].r, got[0].f], ['USA', 'M']);
      }
    }
  }
  assert.ok(two > 0, 'a lane from the United States to a member state has the two series');
  assert.ok(ending > 0, 'a lane that ends in the United States has its one series');
});

test('the stale months of a reporter are the files the meta lists for its flow, with the date of the file that was read', () => {
  for (const flow of ['X', 'M']) {
    const stale = Object.fromEntries((censusMeta.stale ?? []).filter((n) => n.startsWith(flow === 'X' ? 'EX' : 'IM')).map((n) => [`20${n.slice(4, 6)}-${n.slice(6, 8)}`, censusMeta.files[n].read]));
    for (const g of usFiles(flow)) {
      const rep = usRep(files[g], flow);
      const want = Object.fromEntries(Object.entries(stale).filter(([m]) => m >= censusMeta.window_from && m <= rep.to));
      assert.deepEqual(rep.stale ?? {}, want, `${g} ${flow}`);
    }
  }
});

test('the block of a lane prints the disclaimer of Eurostat only under Eurostat\'s figures, and the Census block names the Bureau as the source', () => {
  assert.match(component, /const disclaimer = disclaimerFor\(rep\.s\);/);
  assert.match(component, /\{disclaimer && <div class="mt-disclaimer muted small">\{disclaimer\}<\/div>\}/);
  assert.ok(!component.includes('MONTHLY_DISCLAIMER'), 'the sentence of Eurostat is not printed by name: it is asked of the source');
  assert.match(read(web, 'src', 'components', 'ui.tsx'), /'census-trade-monthly': 'US Census Bureau',/);
  assert.match(component, /leadOf\(m, rep\)/);
  assert.match(component, /baseYear\(s, m\.from, m\.base\)/);
  assert.match(component, /staleText\(rep\.stale\)/);
  assert.match(component, /const staleIn12 = last\.n > 0 \? staleText\(rep\.stale, /, 'a title on the cell of the last twelve months names the stale months it holds');
  assert.match(component, /\$\{staleIn12 \? `\. \$\{staleIn12\}` : ''\}/);
});

test('the chips of a commodity page are state of the component and the reporters of a group are the importers\' bloc and the exporter', () => {
  const both = index.groups.filter((g) => blocReporters(files[g]).length > 1);
  assert.ok(both.length > 0, 'a group has two reporters with a table');
  // the order of the reporters: the bloc's imports, then the exports of the United States, then its imports, then India's imports
  const order = ['European Union (27), imports', 'United States, exports', 'United States, imports', 'India, imports'];
  for (const g of both) {
    const labels = blocReporters(files[g]).map(reporterLabel);
    assert.deepEqual(labels, order.filter((l) => labels.includes(l)), g);
    assert.equal(new Set(labels).size, labels.length, g);
  }
  const labelsOf = (g) => blocReporters(files[g]).map(reporterLabel);
  assert.ok(both.some((g) => labelsOf(g).includes('United States, exports')) && both.some((g) => labelsOf(g).includes('United States, imports')), 'the United States is the exporter of some groups and the importer of others');
  assert.match(component, /const \[chosen, setChosen\] = useState<Record<string, number>>\(\{\}\)/);
  assert.ok(!/localStorage|sessionStorage/.test(component));
});

// ---- a volume that the atlas converted to tonnes is an estimate of the atlas
test('a converted figure is labelled "Atlas estimate", never "Atlas conversion", in the code that prints it and in the files', () => {
  assert.equal(ESTIMATE, 'Atlas estimate');
  const lib = read(web, 'src', 'lib', 'monthlyTrade.ts');
  for (const text of [component, lib, read(web, 'src', 'types.ts').split('MonthlySeries')[1].split('LanesMonthlyFile')[0]]) assert.ok(!/Atlas conversion/.test(text));
  for (const g of index.groups) assert.ok(!/Atlas (conversion|estimate)/.test(JSON.stringify(files[g])), `${g}: the label is the page's words, not the file's`);
});

test('the note of the source line names the volume, the Bureau, the factor in words and the estimate; the title says what the atlas did', () => {
  const note = volumeNote('Crude oil', 'X', 'a factor in words');
  assert.match(note, /^Crude oil, exports by country of destination; volume of the Census Bureau converted to tonnes by the atlas \(a factor in words\) and summed by the atlas; Atlas estimate$/);
  assert.match(volumeNote('LNG', 'M', undefined), /^LNG, imports by country of origin; volume of the Census Bureau converted to tonnes by the atlas and summed by the atlas; Atlas estimate$/);
  assert.equal(volumeTitle('a factor in words'), 'Atlas estimate: volume converted to tonnes (a factor in words), printed to two significant digits');
  assert.ok(!volumeTitle(undefined).includes('()'));
});

test('an estimate is printed with two significant digits and the figure of a mass is not', () => {
  for (const v of [11.056, 0.4321, 123.456, 1234.5, 9.87654]) {
    assert.equal(fmtFlow(v, 'Mt', true), fmtFlow(sig2(v), 'Mt', true));
    assert.equal(sig2(v), Number(v.toPrecision(2)));
    assert.ok(fmtFlow(v, 'Mt', true).replace(/[^0-9]/g, '').replace(/^0+/, '').replace(/0+$/, '').length <= 2, `${v} -> ${fmtFlow(v, 'Mt', true)}`);
  }
  assert.notEqual(fmtFlow(123.456, 'kt', true), fmtFlow(123.456, 'kt'), 'a mass keeps the file\'s own precision');
});

test('the strip, the readout, the table and the source line of an estimate are driven by the reporter\'s est', () => {
  // the sub of the cells of the sums says what the figure is, and every figure is printed through fmtFlow with est
  assert.match(component, /sub=\{lastLine\(last, est\)\}/, 'the line under the last twelve months is told whether the figure is an estimate');
  assert.match(component, /sub=\{baseLine\(base, m\.base, est\)\}/, 'and so is the one under the base year');
  assert.equal([...component.matchAll(/none=\{noneText\(est\)\}/g)].length, 2, 'a sum that no month backs says "no figure" for an estimate, in the two cells');
  assert.match(component, /\{\.\.\.\(est \? \{ estimated: x\.map\(\(\) => true\) \} : \{\}\)\}/, 'the readout of the chart is told that every point is an estimate');
  assert.match(component, /readoutFormat=\{\(v\) => fmtFlow\(v, unit, est\)\}/);
  assert.equal((component.match(/fmtFlow\(inUnit\([^)]*\), unit, est\)/g) ?? []).length, 5, 'every figure printed through fmtFlow carries est: the figure helper of the strip and the one of the table, the title of the 24-month line, the two sums of a row');
  // the CEPII BACI figure of a pair (xk) is the extract's, not the reporter's: it is the one figure printed without est
  assert.ok(!/fmtFlow\(inUnit\((?:[^()]|\([^()]*\))*\), unit\)/.test(component.replace(/fmtFlow\(inUnit\([rs]\.xk, unit\), unit\)/g, '')), 'no figure of a reporter is printed without est');
  assert.match(component, /return rep\.est \? <SourcesLine items=\{\[\{ s: 'atlas', y: props\.y \}, \{ s: rep\.s, y: props\.y \}\]\} n=\{props\.n\} \/> : <SourceLine s=\{rep\.s\}/, 'the atlas and the Bureau are credited in the same line');
  assert.match(component.slice(component.indexOf('function GroupMonthly')), /<Src rep=\{rep\} y=/, 'the table of a group credits what the block of a lane credits: one component');
  assert.match(component, /sig2\(inUnit\(/, 'the line of an estimate in a chart of two readings is plotted to two significant digits');
});

test('in the files, a series has a conv exactly when its reporter is an estimate, and an estimate says how', () => {
  for (const { g, s, rep } of rows) {
    assert.equal(s.conv !== undefined, rep?.est === true, `${g} ${s.r} ${s.f} ${s.p}`);
    if (s.conv !== undefined) assert.ok(s.conv === 'bbl' || s.conv === 'm3', g);
  }
  for (const g of index.groups) for (const r of files[g].reporters) {
    assert.equal(r.how !== undefined, r.est === true, `${g} ${r.r}`);
    if (r.est) { assert.equal(r.r, 'USA'); assert.equal(r.f, 'X'); assert.ok(typeof r.how === 'string' && r.how.trim().length > 0); }
  }
});

test('a block of an estimate says under its note that the quantities are volumes and not net mass, with the factor in words', () => {
  assert.equal(volumeLine('a factor in words'), 'Atlas estimate: the quantities of this reporter are volumes, not net mass, converted to tonnes (a factor in words) and printed to two significant digits.');
  assert.ok(!volumeLine(undefined).includes('()'));
  assert.equal((component.match(/volumeLine\(rep\.how\)/g) ?? []).length, 2, 'the block of one reporter and the table of a group');
  assert.match(component, /rows\.filter\(\(r\) => r\.rep\.est\)\.map/, 'a lane of two readings says it for the reading that is an estimate');
  assert.ok(component.indexOf('{twoNote(lane.flow.y, rows.some((r) => r.rep.est))}') < component.indexOf('volumeLine(r.rep.how)'), 'after the note of the two readings');
});

test('the note of a block never says net mass of a figure that is a volume converted by the atlas', () => {
  // one reporter: the note that says net mass is for a reporter that is not an estimate, the estimate has its own note with the volume line first
  const one = component.slice(component.indexOf('function MonthlyOne'), component.indexOf('function ReadingRow'));
  assert.match(one, /\{!est && \(\s*<div class="mt-note muted small">\s*Customs statistics of one country, in net mass and all modes of transport\./);
  const estNote = /\{est && \(\s*<div class="mt-note muted small">\s*\{volumeLine\(rep\.how\)\}([^<]*)<\/div>/.exec(one);
  assert.ok(estNote, 'the note of an estimate');
  assert.ok(!/net mass/.test(estNote[1]), 'the estimate\'s note does not say net mass');
  assert.match(estNote[1], /Not reconciled with the other side's declaration and not added to the CEPII BACI figure of \{lane\.flow\.y\}\./);
  assert.deepEqual(breaks(estNote[1].replace('{lane.flow.y}', 'YEAR').replace(/\s+/g, ' ').trim(), { digits: false }), []);
  // two readings: the note says so when one of them is an estimate, and the sentence is the same with the flag off as with no flag
  assert.equal(twoNote(2024, false), twoNote(2024));
  assert.match(twoNote(2024, true), /^Customs statistics of each country, in net mass, except where marked Atlas estimate \(a volume\), and all modes of transport\. Each country declares/);
  assert.deepEqual(breaks(twoNote('base', true), { digits: true }), []);
});

// ---------------------------------------------------------------- UN Comtrade, India: read by hand, the atlas's own sums
// The cache of the reading (pipeline/cache/monthly_comtrade.csv.gz: whole kilograms of net weight by group, month and partner) gives every series of India again, and nothing
// here counts a group, a partner or a month: they come from the files.
const comtradeCache = (() => {
  const out = {};
  const lines = zlib.gunzipSync(fs.readFileSync(path.join(repo, 'pipeline', 'cache', 'monthly_comtrade.csv.gz'))).toString('utf8').split('\n').filter(Boolean);
  assert.ok(['m,r,f,group,p,kg', 'm,r,f,group,p,kg,est'].includes(lines[0]), 'the cache of six columns, or of seven with the estimated kilograms');
  for (const l of lines.slice(1)) {
    const [m, r, f, group, p, kg] = l.split(',');
    assert.equal(r, 'IND');
    assert.equal(f, 'M');
    ((out[group] ??= {})[p] ??= {})[m] = Number(kg);
  }
  return out;
})();
const comtradeMeta = json(repo, 'pipeline', 'cache', 'monthly_comtrade_meta.json');
const indFiles = index.groups.filter((g) => files[g].reporters.some((r) => r.r === 'IND'));
const indRep = (f) => f.reporters.find((r) => r.r === 'IND');

test('India is the importer of some group files: UN Comtrade is its source, it was read by hand on a day the file gives, and Eurostat\'s disclaimer is not printed under it', () => {
  assert.ok(indFiles.length > 0);
  for (const g of indFiles) {
    const rep = indRep(files[g]);
    assert.deepEqual([rep.f, rep.s, rep.name, rep.hand], ['M', 'comtrade-monthly', 'India', true], g);
    assert.match(rep.read, /^\d{4}-\d{2}-\d{2}$/);
    assert.equal(rep.read, comtradeMeta.groups[g].read, `${g}: the day is the cache's`);
    assert.deepEqual(rep.codes, comtradeMeta.groups[g].codes, `${g}: the codes asked for are the cache's`);
    assert.equal(rep.cover.y, files[g].base);
    assert.equal(disclaimerFor(rep.s), null, 'the disclaimer belongs to Eurostat');
    // nothing but India's reporter says it was read by hand, and nothing is scheduled
    for (const o of files[g].reporters.filter((r) => r.r !== 'IND')) assert.equal(o.hand, undefined, `${g} ${o.r}`);
  }
  assert.deepEqual([...indFiles].sort(), Object.keys(comtradeMeta.groups).filter((g) => files[g]?.reporters.some((r) => r.r === 'IND')).sort());
});

test('every series of India is recomputed from the cache in thousand tonnes with the decimals of the file, and is a lane that ends in India or a partner of its table', () => {
  let checked = 0;
  for (const g of indFiles) {
    const f = files[g];
    const rep = indRep(f);
    const lane = laneFiles[g];
    const ends = new Set(lane.lanes.filter((l) => (l.set === 'main' || l.set === 'history') && l.d === 'IND' && l.o !== 'IND').map((l) => l.o));
    const mine = f.series.filter((x) => x.r === 'IND');
    assert.ok(mine.length > 0, g);
    for (const s of mine) {
      assert.equal(s.f, 'M', `${g} ${s.p}: India's series are imports`);
      const by = comtradeCache[g]?.[s.p] ?? {};
      const months = monthsFrom(f.from, s.v.length);
      const unit = 10 ** (6 - f.dec);
      months.forEach((m, i) => {
        const want = by[m] > 0 ? Math.floor((by[m] + unit / 2) / unit) / 10 ** f.dec : null;
        assert.equal(s.v[i], want, `${g} ${s.p} ${m}`);
      });
      assert.ok(isNum(s.v[s.v.length - 1]), `${g} ${s.p}: trailing months with no figure are cut`);
      assert.ok(s.v.filter(isNum).length >= 3, `${g} ${s.p}: a series with fewer than three months is not written`);
      assert.equal(monthsFrom(f.from, s.v.length).at(-1) <= rep.to, true, `${g} ${s.p}: no month past the reporter's own`);
      checked++;
    }
    // every lane that ends in India with a series in the cache of three months has one in the file
    for (const o of ends) if (Object.keys(comtradeCache[g]?.[o] ?? {}).length >= 3) assert.ok(mine.some((x) => x.p === o), `${g}: the lane ${o} to India has a series`);
    // a partner that is no lane is one of the twelve largest of the last twelve months
    assert.ok(mine.filter((x) => !ends.has(x.p)).length <= 12, g);
  }
  assert.ok(checked > 0);
});

test('the source note of a reading by hand says when it was read and what the figures are, with UN Comtrade\'s estimates named; the other readings keep their note', () => {
  assert.equal(readByHand('2026-12-03'), 'read by hand on 3 Dec 2026');
  assert.equal(readByHand(undefined), 'read by hand');
  assert.equal(readByHand('soon'), 'read by hand');
  const india = { s: 'comtrade-monthly', hand: true, read: '2026-12-03' };
  assert.equal(
    sourceNote('Coal', india, 'M', 'Mt', '', 'India'),
    'Coal, imports by country of origin; read by hand on 3 Dec 2026; net weight as UN Comtrade gives it for the declarations of India (declared, or estimated by UN Comtrade where it says so), summed by the atlas',
  );
  assert.ok(sourceNote('Coal', india, 'M', 'Mt', 'Mar 2025: figures of the file read on 5 Dec 2026', 'India').endsWith('; Mar 2025: figures of the file read on 5 Dec 2026'));
  assert.ok(!/accessed/.test(sourceNote('Coal', india, 'M', 'Mt', '', 'India')), 'the line of a reading that nobody refreshes never says "accessed"');
  // Eurostat and the Census Bureau's imports keep their note and its "accessed" date
  const eu = { s: 'eurostat-comext', read: '2026-12-01' };
  assert.equal(sourceNote('Aluminium', eu, 'M', 'kt', '', 'European Union (27)'), 'Aluminium, imports by country of origin; converted to kt and summed by the atlas; accessed 1 Dec 2026');
  assert.equal(sourceNote('Corn', { s: 'census-trade-monthly', read: '2026-12-01' }, 'M', 'Mt', '', 'United States'), 'Corn, imports by country of origin; converted to Mt and summed by the atlas; accessed 1 Dec 2026');
  assert.match(component, /return sourceNote\(label, rep, flow, unit, stale, rep\.name \?\? countryName\(rep\.r\)\)/, 'the block asks the module');
});

test('the source note of the United States\' exports says they are domestic exports, in a mass note and in the note of an estimate, and no other note says it', () => {
  const clause = 'domestic exports (goods of foreign origin shipped out again are not counted)';
  assert.equal(domesticClause('census-trade-monthly', 'X'), clause);
  assert.equal(domesticClause('census-trade-monthly', 'M'), null, 'the imports of the United States are not exports');
  assert.equal(domesticClause('eurostat-comext', 'X'), null);
  assert.equal(domesticClause('eurostat-comext', 'M'), null);
  assert.equal(domesticClause('comtrade-monthly', 'M'), null);
  assert.equal(domesticClause(undefined, 'X'), null);
  const us = { s: 'census-trade-monthly', read: '2026-12-01' };
  assert.equal(sourceNote('Corn', us, 'X', 'Mt', '', 'United States'), `Corn, exports by country of destination; ${clause}; converted to Mt and summed by the atlas; accessed 1 Dec 2026`);
  assert.equal(
    sourceNote('Crude oil', { ...us, est: true, how: '0.136 t per barrel' }, 'X', 'Mt', '', 'United States'),
    `Crude oil, exports by country of destination; ${clause}; volume of the Census Bureau converted to tonnes by the atlas (0.136 t per barrel) and summed by the atlas; Atlas estimate; accessed 1 Dec 2026`,
  );
  assert.equal(volumeNote('Crude oil', 'X', 'x'), 'Crude oil, exports by country of destination; volume of the Census Bureau converted to tonnes by the atlas (x) and summed by the atlas; Atlas estimate', 'without a clause the note of an estimate is what it was');
  assert.deepEqual(breaks(clause, { digits: false }), []);
  // every reporter of the real files: the clause is in the note of the United States' exports and in no other
  let seen = 0;
  for (const { f, rep } of rows.filter((x, i, a) => a.findIndex((y) => y.rep === x.rep) === i)) {
    const note = sourceNote('X', rep, rep.f, f.unit, '', rep.name ?? rep.r);
    assert.equal(note.includes('domestic exports'), rep.s === 'census-trade-monthly' && rep.f === 'X', `${f.group} ${rep.r} ${rep.f}`);
    if (rep.s === 'census-trade-monthly' && rep.f === 'X') seen++;
  }
  assert.ok(seen > 0, 'the real files hold exports of the United States');
});

test('the source line of UN Comtrade begins with the words it asks for, then the dataset\'s name as the registry gives it, all of it', () => {
  const name = 'UN Comtrade, monthly merchandise trade of India (HS, imports by partner)';
  assert.equal(comtradeCredit(name), 'UN Comtrade. Monthly merchandise trade of India (HS, imports by partner)');
  // every word of the registry's name after the credit is printed: nothing of it is cut
  assert.equal(comtradeCredit(`${name}, with a second clause`), 'UN Comtrade. Monthly merchandise trade of India (HS, imports by partner), with a second clause');
  // the credit alone where the registry has no name that starts so
  for (const name of [undefined, '', 'UN Comtrade', 'Comtrade, monthly trade', 'UN Comtrade, ', 'UN Comtrade,   ']) assert.equal(comtradeCredit(name), 'UN Comtrade.', String(name));
  // the registry's name
  const registry = json(repo, 'data', 'sources.json').find((x) => x.id === 'comtrade-monthly');
  assert.ok(registry.name.startsWith('UN Comtrade, '), 'the registry\'s name starts with the credit and a comma');
  assert.equal(comtradeCredit(registry.name), `UN Comtrade. ${registry.name.slice('UN Comtrade, '.length).replace(/^./, (c) => c.toUpperCase())}`);
  const credit = lib.slice(lib.indexOf('export function comtradeCredit'));
  assert.equal((credit.slice(0, credit.indexOf('\n}\n')).match(/\.replace\(/g) ?? []).length, 1, 'the module cuts the leading credit only, no clause of the registry\'s name');
  // both blocks end up here for a source of that id: the line is "Source: UN Comtrade." and the rest, linked at the registry's address
  assert.equal((component.match(/<ComtradeLine /g) ?? []).length, 1, 'one source line for the block of a lane and the table of a commodity page');
  assert.equal((component.match(/<Src /g) ?? []).length, 3, 'the block of one reporter, the lines of a lane that two countries declare, and the table');
  assert.match(component, /if \(rep\.s === COMTRADE\) return <ComtradeLine rep=\{rep\} y=\{props\.y\} n=\{props\.n\} \/>;/);
  const line = component.slice(component.indexOf('function ComtradeLine'), component.indexOf('/** The source line of a reading'));
  assert.match(line, /data-src=\{props\.rep\.s\} data-y=\{props\.y\}/, 'Copy citation reads the source and the date as for every source line');
  assert.match(line, /Source:\{' '\}/);
  assert.match(line, /\{credit\.slice\(lead\.length\)\} · \{props\.y\} · \{props\.n\}/);
  assert.match(line, /const lead = 'UN Comtrade'/);
  assert.match(line, /<a href=\{src\.url\} target="_blank" rel="noopener">/);
  // the id is written once, and it is the registry's
  assert.equal((component.match(/const COMTRADE = 'comtrade-monthly'/g) ?? []).length, 1);
});

test('the words under and in the cells of a sum: twelve months, nine of twelve, none; the base year the same way; an estimate says so first', () => {
  const w = (n, last = '2026-09') => ({ n, sum: n ? 1 : null, first: monthAt(last, -11), last });
  assert.equal(lastLine(w(12)), 'Oct 2025 to Sep 2026');
  assert.equal(lastLine(w(9)), '9 of 12 months to Sep 2026');
  assert.equal(lastLine(w(11)), '11 of 12 months to Sep 2026', 'eleven months are not a whole year');
  assert.equal(lastLine(w(1)), '1 of 12 months to Sep 2026');
  assert.equal(lastLine(w(0)), '0 of 12 months to Sep 2026');
  assert.equal(baseLine(w(12, '2024-12'), 2024), 'Jan to Dec 2024');
  assert.equal(baseLine(w(7, '2024-12'), 2024), '7 of 12 months of 2024');
  assert.equal(baseLine(w(11, '2024-12'), 2024), '11 of 12 months of 2024', 'eleven months are not a whole year');
  assert.equal(baseLine(w(0, '2024-12'), 2024), '0 of 12 months of 2024');
  // an estimate (a converted volume): the line says so; a partial window says how many months, too
  assert.equal(lastLine(w(12), true), ESTIMATE);
  assert.equal(lastLine(w(9), true), 'Atlas estimate, 9 of 12 months to Sep 2026');
  assert.equal(baseLine(w(12, '2024-12'), 2024, true), ESTIMATE);
  assert.equal(baseLine(w(7, '2024-12'), 2024, true), 'Atlas estimate, 7 of 12 months of 2024');
  // the words in the place of a number
  assert.equal(NONE_RECORDED, 'none recorded');
  assert.equal(noneText(), 'none recorded');
  assert.equal(noneText(false), 'none recorded');
  assert.equal(noneText(true), 'no figure', 'a month of an estimate can lack a density: it is not said to be unrecorded');
  assert.equal(monthCount(9), '9 of 12 months');
  assert.equal(monthCountShort(9), '9 of 12', 'the table prints the count without the word the header supplies');
  // the title of a cell: the figure and the line, then what the atlas did; none recorded says that no sum is shown
  const calc = 'Atlas calc: sum of the monthly figures of France';
  assert.equal(sumTitle(w(12), lastLine(w(12)), '5.1 Mt', 'France', 'the 12 months to Sep 2026', calc), `5.1 Mt, Oct 2025 to Sep 2026. ${calc}`);
  assert.equal(sumTitle(w(9), lastLine(w(9)), '3.8 Mt', 'France', 'the 12 months to Sep 2026', calc), `3.8 Mt, 9 of 12 months to Sep 2026. ${calc}`);
  assert.equal(sumTitle(w(11), lastLine(w(11)), '4.9 Mt', 'France', 'the 12 months to Sep 2026', calc), `4.9 Mt, 11 of 12 months to Sep 2026. ${calc}`, 'eleven months are not a whole year');
  // a window with no month: the count stays in the title (the table prints no count under "none recorded")
  assert.equal(sumTitle(w(0), lastLine(w(0)), '', 'France', 'the 12 months to Sep 2026', calc), 'France has no quantity recorded for the 12 months to Sep 2026 (0 of 12 months), so no sum is shown');
  assert.equal(sumTitle(w(0), lastLine(w(0)), '', 'United States', 'the 12 months of 2024', calc, true), 'United States has no figure for the 12 months of 2024 (0 of 12 months), so no sum is shown');
  // the title of the change: both are sums of the months with a quantity recorded; the counts when either is under twelve
  assert.equal(changeTitle(w(12), w(12), '2024', 'France'), 'Atlas calc: the last 12 months against 2024, both sums of the months with a quantity recorded in the monthly figures of France');
  assert.equal(changeTitle(w(9), w(12), '2024', 'France'), 'Atlas calc: the last 12 months against 2024, both sums of the months with a quantity recorded in the monthly figures of France; 9 of 12 months against 12 of 12 months');
  assert.equal(changeTitle(w(11), w(12), '2024', 'France'), 'Atlas calc: the last 12 months against 2024, both sums of the months with a quantity recorded in the monthly figures of France; 11 of 12 months against 12 of 12 months');
  assert.equal(changeTitle(w(12), w(11), '2024', 'France'), 'Atlas calc: the last 12 months against 2024, both sums of the months with a quantity recorded in the monthly figures of France; 12 of 12 months against 11 of 12 months');
  assert.equal(changeTitle(w(12), w(7), '2024 as declared', 'France'), 'Atlas calc: the last 12 months against 2024 as declared, both sums of the months with a quantity recorded in the monthly figures of France; 12 of 12 months against 7 of 12 months');
  // the base year of a row, where its column is not in view
  assert.equal(declaredBase(w(12), 2024, '3.2 Mt', 'France'), '2024 as declared 3.2 Mt');
  assert.equal(declaredBase(w(7), 2024, '1.9 Mt', 'France'), '2024 as declared 1.9 Mt, 7 of 12 months');
  assert.equal(declaredBase(w(11), 2024, '3.0 Mt', 'France'), '2024 as declared 3.0 Mt, 11 of 12 months', 'eleven months are not a whole year');
  assert.equal(declaredBase(w(0), 2024, '', 'France'), '2024 as declared: France has no quantity recorded for the 12 months of 2024 (0 of 12 months), so no sum is shown');
  assert.equal(declaredBase(w(0), 2024, '', 'United States', true), '2024, same source: United States has no figure for the 12 months of 2024 (0 of 12 months), so no sum is shown');
});

test('the cells of the two blocks are written by the module\'s words, and the cell says "none recorded" with its count where no month backs the sum', () => {
  assert.equal((component.match(/<Cell label="Last 12 months"/g) ?? []).length, 1, 'one strip for the block of one reporter and for each row of a lane of two');
  assert.match(component, /value=\{last\.sum == null \? null : fig\(last\.sum\)\} none=\{noneText\(est\)\} sub=\{lastLine\(last, est\)\}/);
  assert.match(component, /value=\{base\.sum == null \? null : fig\(base\.sum\)\} none=\{noneText\(est\)\} sub=\{baseLine\(base, m\.base, est\)\}/);
  assert.match(component, /title=\{changeTitle\(last, base, String\(m\.base\), name, est\)\}/);
  // the table: from one to eleven months the count is visible text under the figure ("7 of 12", the word "months" read aloud only), in both columns
  assert.match(component, /\{r\.last\.n > 0 && r\.last\.n < 12 && <Count n=\{r\.last\.n\} \/>\}/);
  assert.match(component, /\{r\.base\.n > 0 && r\.base\.n < 12 && <Count n=\{r\.base\.n\} \/>\}/);
  const count = component.slice(component.indexOf('function Count'), component.indexOf('/** One figure of the strip'));
  assert.match(count, /<small>\s*\{monthCountShort\(n\)\}\s*<span class="sr-only"> months<\/span>\s*<\/small>/);
  // no month: "none recorded" (or "no figure") with no count line under it; the count is accessible text, and the cell's title holds it as well
  assert.equal((component.match(/<span class="mt-none">\s*\{noneText\(est\)\}\s*<span class="sr-only"> \{monthCount\(0\)\}<\/span>\s*<\/span>/g) ?? []).length, 2, 'both columns');
  assert.ok(!/<small>\{monthCount\(/.test(component), 'no visible "of 12 months" under a figure of the table');
  // no sum is withheld for a month with no record, and no sentence says so
  assert.ok(!component.includes('gives a figure for'), 'no sentence withholds a sum');
  assert.ok(!lib.includes('gives a figure for'));
  assert.ok(!/\bfigures\(s\.v/.test(component) && !/const figures =/.test(component), 'the local count of figures is gone: the module counts');
  // the months with no figure are told as ranges, by the module, in both blocks
  assert.match(component, /gapText\(gapRanges\(s\.v, m\.from, rep\.to, span\), est\)/);
  assert.match(component, /gapText\(gapRanges\(s\.v, m\.from, rep\.to, span\), !!rep\.est, name\)/);
  // the header of the column says to which month, in text a screen reader reads as well as in its title
  assert.match(component, /Last 12 months<span class="sr-only"> to \{toLabel\}<\/span>/);
});

test('UN Comtrade\'s estimated weights are told in one sentence, with the parts that are there, and a row of the table carries a mark with the same sentence as its text', () => {
  assert.equal(estimatedWeights(0.548, 0.784, 2024), 'UN Comtrade estimated part of these net weights: 54.8 % of the mass of the last 12 months, 78.4 % of 2024.');
  assert.equal(estimatedWeights(0.548, undefined, 2024), 'UN Comtrade estimated part of these net weights: 54.8 % of the mass of the last 12 months.');
  assert.equal(estimatedWeights(undefined, 0.784, 2024), 'UN Comtrade estimated part of these net weights: 78.4 % of 2024.');
  assert.equal(estimatedWeights(undefined, undefined, 2024), '');
  assert.equal(estimatedWeights(0.005, 1, 2024), 'UN Comtrade estimated part of these net weights: 0.5 % of the mass of the last 12 months, 100.0 % of 2024.');
  assert.deepEqual(breaks(estimatedWeights(0.5, 0.2, 'the base year'), { digits: true }), []);
  // the line under the strip, only where the series has the share (and the base year's part only where the base year is printed)
  assert.match(component, /const weights = estimatedWeights\(s\.e12, same \? s\.eb : undefined, m\.base\)/);
  assert.match(component, /\{weights && <div class="mt-weights muted small">\{weights\}<\/div>\}/);
  // the mark of a row: a dagger the eye sees, the sentence for a screen reader and in the title, and a footnote under the table that says what the dagger is
  assert.match(component, /const weights = estimatedWeights\(r\.e12, r\.eb, m\.base\)/);
  assert.match(component, /<span class="mt-mark" title=\{weights\}>\s*<span aria-hidden="true">†<\/span>\s*<span class="sr-only">\{weights\}<\/span>/);
  assert.match(component, /\{marked && <div class="mt-note muted small">† UN Comtrade estimated part of the net weight of the partners marked\.<\/div>\}/);
  assert.match(stylesheet, /\.mt-mark\b/);
  assert.match(stylesheet, /\.mt-weights\b/);
});

test('the coverage line names India and its declarations, and the pairs file gives the same cover', () => {
  for (const g of indFiles) {
    const rep = indRep(files[g]);
    const text = coverText(rep, `the ${g} label`, files[g].unit);
    assert.match(text, /^Pairs whose importer is India are \d+\.\d %/);
    assert.match(text, /The table gives the declarations of the importer; it covers no other pair\.$/);
    const pairs = json(repo, 'data', 'freight', 'pairs', `${g}.json`);
    const at = Object.fromEntries(pairs.cols.map((n, i) => [n, i]));
    let total = 0;
    let ind = 0;
    for (const r of pairs.rows) {
      total += r[at.kt];
      if (r[at.d] === 'IND') ind += r[at.kt];
    }
    assert.ok(Math.abs(rep.cover.v - ind / total) <= 0.0005 + 1e-9, `${g}: cover ${rep.cover.v} against ${ind / total}`);
  }
});

test('the cache of the reading is the atlas\'s own sums: under 20,000 rows, no record as received, no value in dollars, and the meta says it was read by hand', () => {
  const n = Object.values(comtradeCache).reduce((a, g) => a + Object.values(g).reduce((b, p) => b + Object.keys(p).length, 0), 0);
  assert.ok(n > 0 && n < 20000, `${n} rows`);
  const head = zlib.gunzipSync(fs.readFileSync(path.join(repo, 'pipeline', 'cache', 'monthly_comtrade.csv.gz'))).toString('utf8').split('\n')[0];
  assert.ok(!/usd|value|cif|fob|qty/i.test(head), head);
  assert.equal(comtradeMeta.by, 'hand');
  assert.equal(comtradeMeta.reporter.iso3, 'IND');
  assert.match(comtradeMeta.window_from, /^\d{4}-01$/, 'the window opens in January');
  for (const g of indFiles) assert.equal(files[g].from, comtradeMeta.window_from, `${g}: the file starts where the reading starts`);
  assert.equal(comtradeMeta.filters.honoured, true);
});


// ---- the words of the chart behind the block: one sentence run for each reporter, under its label

import { summary, summaryEach } from '../src/lib/chartText.ts';

/** "Sep 2026" for the first of a month, by Date: the way the chart writes a month. */
const monthWord = (t) => `${MON[new Date(t * 1000).getUTCMonth()]} ${new Date(t * 1000).getUTCFullYear()}`;
/** The sentence of one series over all its points, by loops of the test's own (a sort for the lowest and the highest, the earliest of equal values). */
function sentenceOf(x, values, unit, write) {
  const pts = [];
  values.forEach((v, i) => { if (isNum(v)) pts.push({ i, v }); });
  if (!pts.length) return 'No values.';
  const at = (p) => `${write(p.v)} ${unit} (${monthWord(x[p.i])})`;
  const last = pts[pts.length - 1];
  if (pts.length === 1) return `One value: ${at(last)}.`;
  const low = [...pts].sort((a, b) => a.v - b.v || a.i - b.i)[0];
  const high = [...pts].sort((a, b) => b.v - a.v || a.i - b.i)[0];
  return `${pts.length} values, ${monthWord(x[pts[0].i])} to ${monthWord(x[last.i])}. Latest ${at(last)}. Lowest ${at(low)}. Highest ${at(high)}.`;
}
/** The points of the chart of a reading or of two, as the block builds them: the months by Date, the values of each series in the unit of the page. */
function chartOf(f, readings) {
  const lead = Math.min(...readings.map(({ rep }) => (rep.from ? indexOf(f.from, rep.from) : 0)));
  const end = Math.max(...readings.map(({ rep }) => indexOf(f.from, rep.to)));
  const span = end + 1 - lead;
  const x = Array.from({ length: span }, (_, i) => Date.UTC(Number(f.from.slice(0, 4)), Number(f.from.slice(5)) - 1 + lead + i, 1) / 1000);
  const values = readings.map(({ s }) => Array.from({ length: span }, (_, i) => (isNum(s.v[lead + i]) ? inUnit(s.v[lead + i], f.unit) : null)));
  return { x, values };
}
const formats = (unit) => ({ num: (v) => fmtFlow(v, unit), numTotal: (v) => fmtFlow(v, unit), date: monthWord });

test('the chart of a lane that two reporters declare has one run of words for each, under its label: the first and the last month, the latest, the lowest and the highest of that reporter alone', () => {
  let two = 0;
  for (const g of index.groups) {
    const f = files[g];
    for (const lane of laneFiles[g].lanes) {
      const readings = arrangeReadings(laneSeries(f, lane).map((s) => ({ s, rep: f.reporters.find((r) => r.r === s.r && r.f === s.f) })).filter((x) => x.rep && enough(x.s.v)));
      if (readings.length !== 2 || readings[0].s.f === readings[1].s.f) continue;
      two++;
      const { x, values } = chartOf(f, readings);
      const labels = readings.map(({ rep }) => declaredBy(rep.r));
      const got = summaryEach({ x, series: readings.map((r, k) => ({ label: labels[k], values: values[k] })), unit: f.unit, ...formats(f.unit) });
      const want = readings.map((r, k) => `${labels[k]}: ${sentenceOf(x, values[k], f.unit, (v) => fmtFlow(v, f.unit))}`).join(' ');
      assert.equal(got, want, lane.id);
      // the reporter of each end is named once, the importer's words first, and no sentence of the one holds a value of the other
      for (const [k, { rep }] of readings.entries()) assert.equal(got.split(labels[k]).length - 1, 1, `${lane.id}: ${rep.r} is named once`);
      assert.ok(got.indexOf(labels[0]) < got.indexOf(labels[1]), `${lane.id}: the importer's words come first`);
    }
  }
  assert.ok(two >= 10, `${two} lanes with two reporters were read`);
});

test('the chart of a lane that one reporter declares says what the summary of the chart says over the months it draws: the unit, the months as "Sep 2026", a month with no figure, a reading that starts late', () => {
  let one = 0;
  let late = 0;
  let gap = 0;
  for (const g of index.groups) {
    const f = files[g];
    for (const lane of laneFiles[g].lanes) {
      const readings = laneSeries(f, lane).map((s) => ({ s, rep: f.reporters.find((r) => r.r === s.r && r.f === s.f) })).filter((x) => x.rep && enough(x.s.v));
      if (readings.length !== 1) continue;
      one++;
      const { x, values } = chartOf(f, readings);
      if (readings[0].rep.from) late++;
      if (values[0].some((v) => v == null)) gap++;
      const got = summary({ x, series: [{ label: 'Imports', values: values[0] }], unit: f.unit, ...formats(f.unit) });
      assert.equal(got, sentenceOf(x, values[0], f.unit, (v) => fmtFlow(v, f.unit)), lane.id);
      assert.match(got, /\([A-Z][a-z]{2} \d{4}\)/, `${lane.id}: a month, not a day`);
      assert.ok(got.includes(` ${f.unit} (`), `${lane.id}: the unit follows the value`);
    }
  }
  assert.ok(one > 50 && late > 0 && gap > 0, `${one} lanes with one reporter, ${late} with a late start, ${gap} with a month missing`);
});

test('a line of estimates is named as one in its sentence, a value at the start of the window that is null is not counted, a month with no figure is not a value', () => {
  const x = [0, 1, 2, 3, 4].map((i) => Date.UTC(2025, 9 + i, 1) / 1000);
  const series = [
    { label: 'Declared by Netherlands', values: [null, 0.5, 0.6, null, 0.7] },
    { label: [declaredBy('United States'), ESTIMATE].join(', '), values: [0.12, 0.13, 0.11, 0.1, 0.09] },
  ];
  const got = summaryEach({ x, series, unit: 'Mt', num: (v) => String(v), numTotal: String, date: monthWord });
  assert.equal(
    got,
    'Declared by Netherlands: 3 values, Nov 2025 to Feb 2026. Latest 0.7 Mt (Feb 2026). Lowest 0.5 Mt (Nov 2025). Highest 0.7 Mt (Feb 2026). ' +
      'Declared by United States, Atlas estimate: 5 values, Oct 2025 to Feb 2026. Latest 0.09 Mt (Feb 2026). Lowest 0.09 Mt (Feb 2026). Highest 0.13 Mt (Nov 2025).',
  );
  // a series with no value says so, and the other is not spoken for it
  assert.equal(summaryEach({ x, series: [{ label: 'A', values: [null, null, null, null, null] }, series[0]], unit: 'Mt', num: String, numTotal: String, date: monthWord }), `A: No values. ${'Declared by Netherlands'}: 3 values, Nov 2025 to Feb 2026. Latest 0.7 Mt (Feb 2026). Lowest 0.5 Mt (Nov 2025). Highest 0.7 Mt (Feb 2026).`);
  // the label of an estimate is the visible one: the component builds it from the same words
  assert.match(component, /rep\.est \? \[declaredBy\(countryName\(rep\.r\)\), ESTIMATE\]\.join\(', '\) : declaredBy\(countryName\(rep\.r\)\)/);
});

test('the chart that draws two declarations asks for the words of each, no other chart does, and the chart writes them with summaryEach only when asked', () => {
  const two_ = component.slice(component.indexOf('function MonthlyTwo'), component.indexOf('export function LaneMonthly'));
  assert.match(/<TimeChart\b[^>]*\bsummaryEach\b/.exec(two_)?.[0] ?? '', /summaryEach/, 'the chart of two declarations asks for the words of each');
  const one_ = component.slice(component.indexOf('function MonthlyOne'), component.indexOf('type Reading'));
  assert.ok(!/summaryEach/.test(one_), 'the chart of one reporter keeps its single paragraph');
  const chart = code(read(web, 'src', 'components', 'charts', 'TimeChart.tsx'));
  assert.match(chart, /summaryEach\?: boolean;/);
  assert.match(chart, /props\.summaryEach && series\.length > 1 \? summaryEach\(input\) : summary\(input\)/);
  assert.match(chart, /\|\| !!props\.summaryEach\);/, 'a chart of several series that are not stacked has a paragraph when it asks for one');
  const callers = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) walk(p);
      else if (/\.tsx$/.test(e.name) && /\bsummaryEach\b/.test(read(p))) callers.push(path.relative(path.join(web, 'src'), p).split(path.sep).join('/'));
    }
  };
  walk(path.join(web, 'src', 'components'));
  assert.deepEqual(callers.sort(), ['components/MonthlyTrade.tsx', 'components/charts/TimeChart.tsx']);
});

test('the name of each chart of the block is a noun phrase that says what the chart draws, the reporters, and the unit', () => {
  assert.match(component, /ariaLabel=\{`Monthly \$\{est \? 'volume converted to tonnes' : 'net mass'\} declared by \$\{name\}, \$\{unit\}`\}/);
  assert.match(component, /ariaLabel=\{`Monthly \$\{rows\.some\(\(r\) => r\.rep\.est\) \? 'figures' : 'net mass'\} declared by \$\{names\.join\(' and by '\)\}, \$\{unit\}`\}/);
});

test('a group file that is well formed JSON of another shape is no file: every real file passes, and each field the blocks read is needed', () => {
  for (const g of index.groups) assert.equal(asMonthlyFile(files[g]), files[g], `${g}: a real file is read as it is`);
  const real = files.coal;
  const copy = () => JSON.parse(JSON.stringify(real));
  for (const x of [null, undefined, 0, 'coal', [], {}, { groups: 'coal' }, { error: 'not found' }]) assert.equal(asMonthlyFile(x), null, `${JSON.stringify(x)} is no file`);
  const lacks = (what, make) => {
    const f = copy();
    make(f);
    assert.equal(asMonthlyFile(f), null, what);
  };
  lacks('no series', (f) => delete f.series);
  lacks('series that is not a list', (f) => { f.series = {}; });
  lacks('no reporters', (f) => delete f.reporters);
  lacks('a series without its values', (f) => delete f.series[0].v);
  lacks('a series whose values are not a list', (f) => { f.series[0].v = 'x'; });
  lacks('a series that is null', (f) => { f.series[1] = null; });
  lacks('a series without a flow', (f) => { f.series[0].f = 'Q'; });
  lacks('a reporter without its latest month', (f) => delete f.reporters[0].to);
  lacks('a reporter whose latest month is not a month', (f) => { f.reporters[0].to = 'Sep'; });
  lacks('no first month', (f) => delete f.from);
  lacks('a first month that is not a month', (f) => { f.from = '2024'; });
  lacks('no unit', (f) => delete f.unit);
  lacks('a base year that is text', (f) => { f.base = '2024'; });
  // the index is a list of groups, not any text that happens to hold one
  assert.deepEqual(shownGroups({ groups: 'coal' }, ['coal']), []);
  assert.deepEqual(shownGroups({}, ['coal']), []);
  assert.deepEqual(shownGroups(null, ['coal']), []);
  assert.deepEqual(shownGroups({ groups: ['coal', 'iron-ore'] }, ['iron-ore', 'x', 'coal']), ['iron-ore', 'coal']);
});

test('both blocks read a group file through asMonthlyFile and the index through a list check: nothing of the file reaches a render before it', () => {
  const body = code(component);
  const asks = [...body.matchAll(/load(?:Optional)?<[^>]+>\(`\$\{FOLDER\}\/(?:\$\{[a-z]+\}|index)\.json`\)/g)].map((m) => m[0]);
  assert.equal(asks.length, 3, 'the index in each block, and a group file in the one function that asks for it');
  assert.equal(body.match(/load<unknown>\(`\$\{FOLDER\}\/\$\{[a-z]+\}\.json`\)\.then\(asMonthlyFile, \(\) => null\)/g)?.length, 1, 'a group file is passed through asMonthlyFile, and a failure of its request is a file that is not there');
  assert.equal(body.match(/loadGroup\(group\)|\.map\(loadGroup\)/g)?.length, 2, 'each of the two blocks asks for a group file through it');
  assert.doesNotMatch(body, /load(?:Optional)?<LanesMonthlyFile>/, 'no group file is typed and trusted');
  assert.match(body, /Array\.isArray\(ix\?\.groups\) && ix\.groups\.includes\(group\)/, 'the lane page asks for a group file only when the index lists groups');
});


// ---- the sentence on the exports of goods of foreign origin

const FOREIGN_OPEN = 'Not counted here: the exports of goods of foreign origin shipped out again, which the Census Bureau records apart.';

test('foreignLine says what the United States\' exports leave out with the two totals of the year, by the function that prints every flow, an estimate named for a converted volume', () => {
  const mass = foreignLine('potash', 2024, { b: 4330.071, d: 104.062 }, 'kt', false, fmtFlow);
  assert.equal(mass, `${FOREIGN_OPEN} For potash they were 4,330.1 kt in 2024, to all destinations, against 104.1 kt of domestic exports.`);
  assert.equal(foreignLine('potash', 2024, { b: 4330.071, d: 104.062 }, 'Mt', false, fmtFlow), `${FOREIGN_OPEN} For potash they were 4.33 Mt in 2024, to all destinations, against 0.10 Mt of domestic exports.`, 'the unit of the file');
  const volume = foreignLine('crude oil', 2024, { b: 7280.783, d: 197008.004 }, 'Mt', true, fmtFlow);
  assert.equal(volume, `${FOREIGN_OPEN} For crude oil they were an estimated 7.3 Mt in 2024, to all destinations, against an estimated 200 Mt of domestic exports.`);
  assert.equal(foreignLine('lng', 2031, { b: 1500, d: 2500 }, 'Mt', true, fmtFlow), `${FOREIGN_OPEN} For lng they were an estimated 1.5 Mt in 2031, to all destinations, against an estimated 2.5 Mt of domestic exports.`, 'the year is the one given');
  // both totals pass through the function that is given, in the unit's own scale
  assert.equal(foreignLine('x', 2024, { b: 2000, d: 500 }, 'Mt', false, (v, u, est) => `<${v}|${u}|${est}>`), `${FOREIGN_OPEN} For x they were <2|Mt|false> Mt in 2024, to all destinations, against <0.5|Mt|false> Mt of domestic exports.`);
  // a field that is missing or is not two positive numbers prints nothing, and breaks nothing
  for (const bad of [undefined, null, 0, 'x', [], {}, { b: 1 }, { d: 1 }, { b: 0, d: 5 }, { b: 5, d: 0 }, { b: -1, d: 5 }, { b: '5', d: 5 }, { b: NaN, d: 5 }, { b: 5, d: Infinity }, { b: null, d: 5 }]) {
    assert.equal(foreignLine('potash', 2024, bad, 'Mt', false, fmtFlow), '', JSON.stringify(bad));
  }
  assert.deepEqual(breaks(mass, { digits: true }), []);
  assert.ok(!/because|due to|caused|reflects|transship|mirror/i.test(mass), 'no cause is claimed');
  // the group is a name the caller writes as the block does; the module types none
  assert.ok(!/potash|crude|lng|Census Bureau records apart.*\d/.test(lib.slice(lib.indexOf('export function foreignLine'), lib.indexOf('/** What the cells of a converted figure'))), 'no group and no figure typed');
});

test('every reporter of the real files that carries `foreign` gets a sentence whose two figures are the file\'s, printed as every flow is, and every other reporter gets none', () => {
  for (const g of index.groups) {
    const f = files[g];
    for (const rep of f.reporters) {
      const line = foreignLine('GROUP', f.base, rep.foreign, f.unit, !!rep.est, fmtFlow);
      if (rep.foreign === undefined) {
        assert.equal(line, '', `${g} ${rep.r} ${rep.f}: no field, no sentence`);
        continue;
      }
      const fig = (kt) => `${rep.est ? 'an estimated ' : ''}${fmtFlow(inUnit(kt, f.unit), f.unit, !!rep.est)} ${f.unit}`;
      assert.ok(line.startsWith(FOREIGN_OPEN), `${g}: the sentence`);
      assert.ok(line.includes(` they were ${fig(rep.foreign.b)} in ${f.base}, to all destinations, against ${fig(rep.foreign.d)} of domestic exports.`), `${g}: the two figures of the file, the foreign ones first`);
      assert.ok(isNum(rep.foreign.b) && rep.foreign.b > 0 && isNum(rep.foreign.d) && rep.foreign.d > 0, `${g}: two positive numbers`);
      assert.equal(rep.s, 'census-trade-monthly', `${g}: the field is the Bureau's`);
      assert.equal(rep.f, 'X', `${g}: and the exports'`);
    }
  }
});

test('the sentence is printed in the three places where the figures of such a reporter are printed, once each, and nowhere else; a reporter without the field leaves no element', () => {
  assert.equal((component.match(/<Foreign /g) ?? []).length, 3, 'the block of one reporter, the lines of a lane of two countries, the table of a commodity page');
  assert.equal((component.match(/foreignLine\(/g) ?? []).length, 1, 'one place builds it');
  const foreign = component.slice(component.indexOf('function Foreign'), component.indexOf('function Sums'));
  assert.match(foreign, /foreignLine\(lowerName\(props\.label\), m\.base, rep\.foreign, m\.unit, !!rep\.est, fmtFlow\)/, 'the year is the file\'s, the unit the file\'s, the figures are printed by fmtFlow, the group as the block names it');
  assert.match(foreign, /return text \? <div class="mt-note mt-foreign muted small">/, 'a line of its own, beside the classes of a note, and no empty element');
  assert.match(foreign, /: null;/);
  assert.match(foreign, /\{who \? `\$\{declaredBy\(who\)\}: ` : ''\}/, 'a lane of two countries says whose exports it speaks of, as the line of a converted volume does');
  const one = component.slice(component.indexOf('function MonthlyOne'), component.indexOf('type Reading'));
  assert.ok(one.indexOf('Customs statistics of one country') < one.indexOf('<Foreign ') && one.indexOf('<Foreign ') < one.indexOf('<Src '), 'under the note of the block, above its source line');
  const two = component.slice(component.indexOf('function MonthlyTwo'), component.indexOf('export function LaneMonthly'));
  assert.ok(two.indexOf('volumeLine(r.rep.how)') < two.indexOf('<Foreign ') && two.indexOf('<Foreign ') < two.indexOf('<Src '), 'under the notes, above the source lines');
  assert.match(two, /<Foreign key=\{`\$\{r\.s\.r\}\$\{r\.s\.f\}`\} m=\{m\} rep=\{r\.rep\} label=\{group\} who=\{countryName\(r\.rep\.r\)\} \/>/);
  assert.equal((two.match(/<Foreign /g) ?? []).length, 1, 'once for the reporter that carries the field: the others return nothing');
  const group = component.slice(component.indexOf('function GroupMonthly'), component.indexOf('export function CommodityMonthly'));
  assert.ok(group.indexOf('coverText') < group.indexOf('<Foreign ') && group.indexOf('<Foreign ') < group.indexOf('<Src '), 'under the line of the share, above the source line');
  // the sentence does not depend on the base-year cell: it is printed whether or not `same` holds
  assert.ok(!/same &&[^\n]*<Foreign/.test(component));
  assert.match(stylesheet.replace(/\/\*[\s\S]*?\*\//g, ''), /\.mt-note \+ \.mt-note\b/, 'the sentence follows the other notes closely');
});

// ---- a table whose figures are estimates is not headed "as declared"

test('the header, the texts of a row and the title of the change of a table of estimates say "same source" and name the figure an Atlas estimate; the other tables say "as declared" as before', () => {
  const w = (n) => ({ n, sum: n ? 1 : null, first: '2025-10', last: '2026-09' });
  assert.equal(baseHead(2024), '2024 as declared');
  assert.equal(baseHead(2024, false), '2024 as declared');
  assert.equal(baseHead(2024, true), '2024, same source');
  assert.equal(declaredBase(w(12), 2024, '200 Mt', 'United States', true), '2024, same source: Atlas estimate 200 Mt');
  assert.equal(declaredBase(w(7), 2024, '200 Mt', 'United States', true), '2024, same source: Atlas estimate 200 Mt, 7 of 12 months');
  assert.equal(declaredBase(w(11), 2024, '200 Mt', 'United States', true), '2024, same source: Atlas estimate 200 Mt, 11 of 12 months');
  assert.equal(declaredBase(w(12), 2024, '3.2 Mt', 'France', false), '2024 as declared 3.2 Mt');
  assert.equal(declaredBase(w(0), 2024, '', 'United States', true), '2024, same source: United States has no figure for the 12 months of 2024 (0 of 12 months), so no sum is shown');
  assert.equal(changeTitle(w(12), w(12), baseHead(2024, true), 'United States', true), 'Atlas calc: the last 12 months against 2024, same source, both sums of the months with a quantity recorded in the monthly figures of United States. Computed from the sums before they are rounded to two significant digits');
  assert.equal(changeTitle(w(12), w(7), baseHead(2024), 'France'), 'Atlas calc: the last 12 months against 2024 as declared, both sums of the months with a quantity recorded in the monthly figures of France; 12 of 12 months against 7 of 12 months');
  for (const t of [baseHead(2024, true), declaredBase(w(7), 2024, '200 Mt', 'United States', true), declaredBase(w(0), 2024, '', 'United States', true), changeTitle(w(12), w(7), baseHead(2024, true), 'United States', true)]) assert.ok(!/as declared/.test(t), t);
  // the component hands the flag to every one of them, and the table's name ends with the estimate
  const table = component.slice(component.indexOf('function PartnerTable'), component.indexOf('function GroupMonthly'));
  assert.match(table, /\{baseHead\(m\.base, est\)\}/, 'the header');
  assert.match(table, /declaredBase\(r\.base, m\.base, r\.base\.sum == null \? '' : fig\(r\.base\.sum\), who, est\)/, 'the text of a row');
  assert.match(table, /changeTitle\(r\.last, r\.base, baseHead\(m\.base, est\), who, est\)/, 'the title of the change');
  assert.match(table, /against \{baseHead\(m\.base, est\)\}: /, 'the hidden words before the change');
  assert.match(table, /aria-label=\{`\$\{label\}, \$\{reporterLabel\(rep\)\}\$\{est \? `, \$\{ESTIMATE\}` : ''\}`\}/, 'the accessible name of the table');
  assert.ok(!/as declared/.test(table), 'no "as declared" is typed in the table: the words come from baseHead');
  assert.ok(component.includes('Latest months, as declared'), 'the section\'s own title stays: it holds every reporter of the page');
  // the real files: no text of the table of a reporter whose figures are estimates holds "as declared", and every other table's does
  let other = 0;
  for (const { f, rep } of blocs) {
    for (const r of partnerRows(f, rep)) {
      const texts = [baseHead(f.base, !!rep.est), declaredBase(r.base, f.base, '1 Mt', rep.name, !!rep.est), changeTitle(r.last, r.base, baseHead(f.base, !!rep.est), rep.name, !!rep.est), `against ${baseHead(f.base, !!rep.est)}: `];
      for (const t of texts) {
        if (rep.est) assert.ok(!/as declared/.test(t), `${rep.r}: ${t}`);
        else assert.ok(t.includes(`${f.base} as declared`), t);
      }
      if (!rep.est) other++;
    }
  }
  assert.ok(other > 0, 'the real files hold tables of declared figures');
});

// ---- the ratio of the comparison sentence

test('the ratio of the comparison sentence has two decimals always, in the sentence of the lane block and in the mark of the table (one function)', () => {
  const ratio = (x) => /is (\S+) times the/.exec(xLine(2024, 'France', x, false, '1 Mt'))[1];
  assert.equal(ratio(3.2), '3.20');
  assert.equal(ratio(0.5), '0.50');
  assert.equal(ratio(0.39), '0.39');
  assert.equal(ratio(1), '1.00');
  assert.equal(ratio(12.345), '12.35');
  assert.equal(ratio(0.04), '0.04');
  assert.equal(/is (\S+) times the/.exec(xLine(2024, 'United States', 3.2, true, '1 Mt'))[1], '3.20', 'an estimate too');
  // the CEPII BACI figure beside it is printed as every flow is: unchanged
  assert.match(component, /xLine\(m\.base, name, s\.x, est, `\$\{fmtFlow\(inUnit\(s\.xk, unit\), unit\)\} \$\{unit\}`, said\)/);
  // every x of the real files prints with two decimals
  for (const { s } of rows.filter(({ s }) => s.x !== undefined)) assert.match(/is (\S+) times the/.exec(xLine(2024, 'X', s.x, false, '1 Mt'))[1], /^\d+\.\d\d$/);
});

// ---- a figure that is not zero is never printed as zero

test('fmtFlow prints a figure that is not zero and would print as 0.0 kt with two significant digits, and every other figure as before', () => {
  assert.equal(fmtFlow(0.025, 'kt'), '0.025');
  assert.equal(fmtFlow(0.049, 'kt'), '0.049');
  assert.equal(fmtFlow(0.05, 'kt'), '0.1', 'a tenth of a kt is the least that is printed with one decimal');
  assert.equal(fmtFlow(0.04999, 'kt'), '0.050');
  assert.equal(fmtFlow(0.0004, 'kt'), '0.00040');
  assert.equal(fmtFlow(0, 'kt'), '0.0', 'a zero is a zero');
  assert.equal(fmtFlow(-0.02, 'kt'), '-0.020');
  assert.equal(fmtFlow(-0.2, 'kt'), '-0.2');
  assert.equal(fmtFlow(0.1234, 'kt'), '0.1');
  assert.equal(fmtFlow(5, 'kt'), '5.0');
  assert.equal(fmtFlow(1234.56, 'kt'), '1,234.6');
  assert.equal(fmtFlow(0.025, 'kt', true), '0.025', 'an estimate keeps its two significant digits');
  assert.equal(fmtFlow(0.1234, 'kt', true), '0.12');
  assert.equal(fmtFlow(0.025, 'Mt'), '0.025', 'the other units print as they did');
  assert.equal(fmtFlow(0.0004, 'Mt'), '0.00040');
  assert.equal(fmtFlow(null, 'kt'), '—');
  assert.equal(fmtFlow(NaN, 'kt'), '—');
});

test('in the files, no figure of a group published in kt that is not zero prints as zero: every month and every sum of the monthly files, every flow and year of the lane files', () => {
  const shown = (v) => fmtFlow(v, 'kt');
  for (const g of index.groups) {
    const f = files[g];
    if (f.unit !== 'kt') continue;
    for (const s of f.series) {
      const rep = f.reporters.find((r) => r.r === s.r && r.f === s.f);
      const values = [...s.v.filter(isNum), last12(s.v, f.from, rep.to).sum, baseYear(s, f.from, f.base).sum].filter(isNum);
      for (const v of values) {
        if (v !== 0) assert.ok(!/^-?0\.0$/.test(shown(v)), `${g} ${s.r} ${s.p}: ${v} prints as ${shown(v)}`);
      }
    }
  }
  // the yearly figures of those groups go through the same function: none is under 0.05 kt without being zero, so each prints to one decimal
  for (const g of index.groups) {
    const lf = laneFiles[g];
    if (lf.unit !== 'kt') continue;
    for (const lane of lf.lanes) {
      for (const v of [lane.flow.v, ...(lane.hist ?? [])].filter(isNum)) {
        assert.ok(v === 0 || Math.abs(v) >= 0.05, `${g} ${lane.id}: ${v} is under 0.05 kt and not zero, and would not print to one decimal`);
        if (v !== 0 && Math.abs(v) >= 0.05) assert.equal(shown(v), (Math.round(v * 10) / 10).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }), `${g} ${lane.id}: a yearly figure prints as it did`);
      }
    }
  }
});

// ---- the change of two estimates

test('the change of two estimates is printed with two significant digits, and the title says it is computed before the sums are rounded; the declared changes keep one decimal', () => {
  assert.equal(signedPct(334.4, true), '+330%');
  assert.equal(signedPct(-12.3, true), '−12%');
  assert.equal(signedPct(4.46, true), '+4.5%');
  assert.equal(signedPct(-0.357, true), '−0.36%');
  assert.equal(signedPct(99.6, true), '+100%');
  assert.equal(signedPct(0, true), '0%');
  assert.equal(signedPct(null, true), '—');
  assert.equal(signedPct(NaN, true), '—');
  assert.equal(signedPct(undefined, true), '—');
  assert.equal(signedPct(334.4), '+334.4%', 'the declared figures keep one decimal');
  assert.equal(signedPct(334.4, false), '+334.4%');
  assert.equal(signedPct(-0.04), '0.0%');
  const w = (n) => ({ n, sum: n ? 1 : null, first: '2025-10', last: '2026-09' });
  assert.match(changeTitle(w(12), w(12), '2024', 'United States', true), /Computed from the sums before they are rounded to two significant digits$/);
  assert.ok(!/rounded/.test(changeTitle(w(12), w(12), '2024', 'France')), 'a declared change says nothing of rounding');
  // the lane block's change and the table's both pass the flag
  assert.match(component, /signedPct\(change, est\)/);
  assert.match(component, /signedPct\(r\.change, est\)/);
  assert.equal([...component.matchAll(/signedPct\(/g)].length, 2, 'no change is printed without the flag');
});

// ---- the table behind the monthly chart

test('monthNotes names, for each month of the chart, a month with no figure in the words of the block and an estimate as one; a chart of two readings names the reporter; a month outside a reporter\'s window has no note', () => {
  assert.deepEqual(monthNotes([{ est: false, v: [1, null, 3, null], first: 0, last: 3 }], 0, 4), [undefined, 'none recorded', undefined, 'none recorded']);
  assert.deepEqual(monthNotes([{ est: true, v: [1, null, 3], first: 0, last: 2 }], 0, 3), [ESTIMATE, 'no figure', ESTIMATE]);
  // the chart starts `lead` months after the file's first month
  assert.deepEqual(monthNotes([{ est: false, v: [9, 9, 1, null], first: 2, last: 3 }], 2, 2), [undefined, 'none recorded']);
  // a month past a series' end, or before its start, is not a month it reported
  assert.deepEqual(monthNotes([{ est: false, v: [null, 1, 1], first: 1, last: 2 }], 0, 4), [undefined, undefined, undefined, undefined]);
  assert.deepEqual(monthNotes([{ est: false, v: [1, null], first: 0, last: 1 }], 0, 4), [undefined, 'none recorded', undefined, undefined]);
  // two readings: each note names its reporter, in one note when both lack the month
  const two = monthNotes(
    [
      { who: 'Belgium', est: false, v: [1, null, null, 4], first: 0, last: 3 },
      { who: 'United States', est: true, v: [2, 2, null, null], first: 0, last: 2 },
    ],
    0,
    4,
  );
  assert.deepEqual(two, ['Declared by United States: Atlas estimate', 'Declared by Belgium: none recorded; Declared by United States: Atlas estimate', 'Declared by Belgium: none recorded; Declared by United States: no figure', undefined]);
  // the real files: the months a series lacks within its window are the months the note names, as many as the line under the chart counts
  let checked = 0;
  for (const { f, s, rep } of rows) {
    const lead = leadOf(f, rep);
    const span = mn(rep.to) - mn(f.from) + 1 - lead;
    if (!enough(s.v) || span < 1) continue;
    const notes = monthNotes([{ est: !!rep.est, v: s.v, first: lead, last: lead + span - 1 }], lead, span);
    assert.equal(notes.length, span);
    const gaps = sum(gapRanges(s.v, f.from, rep.to, span).map((r) => r.count));
    assert.equal(notes.filter((n) => n === noneText(!!rep.est)).length, gaps);
    if (rep.est) assert.equal(notes.filter((n) => n === ESTIMATE).length, span - gaps);
    else assert.equal(notes.filter((n) => n === undefined).length, span - gaps);
    checked++;
  }
  assert.ok(checked > 0);
});

test('both monthly charts ask for the table of their points, with the notes of their months; the table has room for the months of every file', () => {
  const charts = [...component.matchAll(/<TimeChart\b([\s\S]*?)\/>/g)].map((m) => m[1]);
  assert.equal(charts.length, 2, 'the chart of one reporter and the chart of two');
  for (const c of charts) {
    assert.match(c, /\btable\b/);
    assert.match(c, /notes=\{notes\}/);
  }
  assert.match(component, /monthNotes\(\[\{ est, v: s\.v, first: lead, last: lead \+ span - 1 \}\], lead, span\)/);
  assert.match(component, /monthNotes\(\s*rows\.map\(\(\{ s, rep \}\) => \(\{ who: countryName\(rep\.r\), est: !!rep\.est, v: s\.v, first: leadOf\(m, rep\), last: monthNumber\(rep\.to\) - monthNumber\(m\.from\) \}\)\), lead, span\)/);
  const chartText = read(web, 'src', 'lib', 'chartText.ts');
  const MAX = Number(/MAX_TABLE_ROWS = (\d+)/.exec(chartText)[1]);
  for (const g of index.groups) {
    const f = files[g];
    const span = Math.max(...f.reporters.map((r) => mn(r.to))) - mn(f.from) + 1;
    assert.ok(span <= MAX, `${g}: ${span} months against the ${MAX} rows a table may have`);
  }
});

// ---- a group file that cannot be loaded says so

test('a group file that the index lists and that cannot be loaded prints one sentence in a status region; a group the index does not list prints nothing and asks for no file', () => {
  assert.match(component, /const NOT_LOADED = 'The latest months could not be loaded\.';/);
  assert.deepEqual(breaks('The latest months could not be loaded.'), []);
  assert.match(component, /role="status" class=\{failed \? 'pd-msg mt-failed' : undefined\}>\{failed \? NOT_LOADED : null\}/, 'the region is in the page, empty, and holds the sentence when a file has failed');
  // the file of a group is asked for through `load`, which rejects: a failure, an error status and a body that is not JSON are a null file, a body of another shape too
  assert.match(component, /return load<unknown>\(`\$\{FOLDER\}\/\$\{group\}\.json`\)\.then\(asMonthlyFile, \(\) => null\);/);
  // the lane page: not listed -> null (nothing), listed and not loaded -> the sentence, an index that cannot be loaded -> nothing
  assert.match(component, /ix\.groups\.includes\(group\) \? loadGroup\(group\)\.then\(\(f\) => f \?\? 'failed'\) : null/);
  assert.match(component, /if \(m === undefined \|\| m === 'failed'\) return <NotLoaded failed=\{m === 'failed'\} \/>;\n\s*if \(!m\) return null;/);
  // the commodity page: the groups the index lists are asked for, one that fails makes the sentence, a page without groups asks for nothing
  assert.match(component, /failed: r\.some\(\(x\) => !x\)/);
  assert.match(component, /if \(!groups\?\.length\) return null;/);
  assert.match(component, /\{status\}\s*<Section fold latest title="Latest months, as declared">/, 'a page that shows some groups and lost another says so too');
  // `loadOptional` is the index's reader only: it is not changed for its other callers
  assert.equal([...component.matchAll(/loadOptional</g)].length, 2);
  const data = read(web, 'src', 'lib', 'data.ts');
  assert.match(data, /export function loadOptional<T>\(path: string\): Promise<T \| null> \{\n  return load<T>\(path\)\.catch\(\(\) => null\);\n\}/);
  // the comment says what an index that cannot be loaded does
  assert.match(read(web, 'src', 'components', 'MonthlyTrade.tsx'), /An index that cannot be loaded prints nothing/);
});
