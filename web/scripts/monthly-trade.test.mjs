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
import { MONTHLY_DEFINITION, MONTHLY_DISCLAIMER, ROWS_SHOWN, baseSum, blocReporters, changePct, coverText, enough, inUnit, last12, laneSeries, monthAt, monthLabel, monthsWithout, partnerRows, readText, reporterLabel, sharePct, shownGroups, signedPct, totalText, xLine } from '../src/lib/monthlyTrade.ts';
import { LANE_GROUPS } from '../src/lib/laneGroups.ts';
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

test('every series of a reporter that is a country belongs to a lane of its group (the block can print it)', () => {
  for (const { g, f, s } of laneRows) {
    const lanes = laneFiles[g].lanes.filter((l) => laneSeries({ series: [s] }, l).length === 1);
    assert.ok(lanes.length >= 1, `${g}: ${s.f} ${s.r} ${s.p} has no lane`);
    assert.equal(f.base, laneFiles[g].y, `${g}: the base year of the file is the lane file's`);
  }
});

test('last12 has the twelve months that end with the reporter\'s last month, each with a figure, or is null', () => {
  let some = 0;
  let none = 0;
  for (const { f, s, rep } of rows) {
    const end = indexOf(f.from, rep.to);
    assert.ok(end >= 0, `${rep.r}: the last month is a month of the file`);
    const window = s.v.slice(end - 11, end + 1);
    const got = last12(s.v, f.from, rep.to);
    if (end >= 11 && window.length === 12 && window.every(isNum)) {
      some++;
      assert.ok(got, `${s.r} ${s.p}`);
      near(got.sum, sum(window));
      assert.equal(got.last, rep.to);
      assert.equal(got.first, monthsFrom(f.from, end + 1)[end - 11]);
    } else {
      none++;
      assert.equal(got, null, `${s.r} ${s.p}: a sum over a month with no figure`);
    }
  }
  assert.ok(some > 0 && none > 0, 'the real files hold series with and without a full window');
});

test('last12 does not accept eleven months: one month of the window set to null, or a window that runs past the end of the series, gives null', () => {
  const x = laneRows.find(({ f, s, rep }) => last12(s.v, f.from, rep.to));
  assert.ok(x);
  const end = indexOf(x.f.from, x.rep.to);
  for (let i = end - 11; i <= end; i++) {
    const v = x.s.v.slice();
    v[i] = null;
    assert.equal(last12(v, x.f.from, x.rep.to), null, `month ${i} missing`);
  }
  // the series stops one month before the reporter's last month
  assert.equal(last12(x.s.v.slice(0, end), x.f.from, x.rep.to), null);
  // a window that starts before the first month of the file
  assert.equal(last12(x.s.v, x.f.from, monthAt(x.f.from, 10)), null);
  // zero is a figure
  const z = x.s.v.slice();
  z[end] = 0;
  near(last12(z, x.f.from, x.rep.to).sum, sum(z.slice(end - 11, end + 1)));
});

test('baseSum is the sum of January to December of the base year, and null when a month of it is missing or outside the series', () => {
  let some = 0;
  let none = 0;
  for (const { f, s } of rows) {
    const months = monthsFrom(f.from, s.v.length);
    const at = months.map((m, i) => (m.startsWith(`${f.base}-`) ? i : -1)).filter((i) => i >= 0);
    const got = baseSum(s.v, f.from, f.base);
    const vals = at.map((i) => s.v[i]);
    if (at.length === 12 && vals.every(isNum)) {
      some++;
      near(got, sum(vals));
    } else {
      none++;
      assert.equal(got, null, `${s.r} ${s.p}`);
    }
  }
  assert.ok(some > 0 && none > 0);
  // a copy of a real series with one month of the base year set to null
  const x = rows.find(({ f, s }) => baseSum(s.v, f.from, f.base) != null);
  const first = indexOf(x.f.from, `${x.f.base}-01`);
  for (let i = first; i < first + 12; i++) {
    const v = x.s.v.slice();
    v[i] = null;
    assert.equal(baseSum(v, x.f.from, x.f.base), null, `month ${i - first} of the base year missing`);
  }
  // a base year the series does not reach, and one that starts before it
  assert.equal(baseSum(x.s.v, x.f.from, x.f.base + 10), null);
  assert.equal(baseSum(x.s.v, x.f.from, Number(x.f.from.slice(0, 4)) - 1), null);
});

test('the change printed is the last twelve months against the base year of the same reporter, recomputed here with no stored result', () => {
  let n = 0;
  for (const { f, s, rep } of laneRows) {
    const end = indexOf(f.from, rep.to);
    const a = s.v.slice(end - 11, end + 1);
    const at = indexOf(f.from, `${f.base}-01`);
    const b = s.v.slice(at, at + 12);
    const l12 = last12(s.v, f.from, rep.to);
    const base = baseSum(s.v, f.from, f.base);
    if (!(l12 && base != null)) {
      assert.equal(l12 && base != null ? 1 : 0, 0);
      continue;
    }
    n++;
    const got = changePct(l12.sum, base);
    if (!(sum(b) > 0)) {
      assert.equal(got, null, `${s.r} ${s.p}: a base year of zero has no change`);
      continue;
    }
    const want = (sum(a) / sum(b) - 1) * 100;
    near(got, want);
    const r = Math.round(Math.abs(want) * 10) / 10;
    assert.equal(signedPct(got), `${r === 0 ? '' : want > 0 ? '+' : '−'}${r.toFixed(1)}%`);
  }
  assert.ok(n > 0, 'some lane has both sums');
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

test('monthsWithout lists the months with no figure among the last n up to the month given, in order', () => {
  for (const { f, s, rep } of rows) {
    const end = indexOf(f.from, rep.to);
    const months = monthsFrom(f.from, end + 1);
    for (const n of [12, end + 1, end + 40]) {
      const want = months.map((m, i) => (i > end - n && !isNum(s.v[i]) ? monthLabel(m) : null)).filter(Boolean);
      assert.deepEqual(monthsWithout(s.v, f.from, rep.to, n), want, `${s.r} ${s.p} ${n}`);
    }
  }
  // a month past the end of the series has no figure
  const x = laneRows[0];
  const end = indexOf(x.f.from, x.rep.to);
  const out = monthsWithout(x.s.v.slice(0, end), x.f.from, x.rep.to, 1);
  assert.deepEqual(out, [monthLabel(x.rep.to)]);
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
  const allowed = new Set(['x', 'series', 'unit', 'height', 'bars', 'xFormat', 'zoom', 'ariaLabel', 'readoutFormat', 'foot']);
  const extra = props.filter((p) => !allowed.has(p));
  assert.deepEqual(extra, []);
  assert.match(el[1], /xFormat="month"/);
  assert.match(el[1], /zoom=\{false\}/);
  assert.match(el[1], /foot=\{false\}/);
  assert.match(el[1], /\bbars\b/);
});

test('the sums are the reporter\'s own: the change is computed from the two sums and the block never reads a figure of the CEPII BACI flow', () => {
  assert.match(component, /changePct\(l12\.sum, base\)/);
  assert.match(component, /const base = same \? baseSum\(s\.v, m\.from, m\.base\) : null/);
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
  assert.match(component, /ix\?\.groups\.includes\(group\) \? loadOptional<LanesMonthlyFile>\(`\$\{FOLDER\}\/\$\{group\}\.json`\) : null/);
});

test('the block has a title with `latest`, no aside year tag, the disclaimer under the source line and the date the dataset was read in it', () => {
  assert.match(component, /<Section title="Latest months" latest>/);
  assert.ok(!/<Section[^>]*aside=/.test(component));
  const at = component.indexOf('<SourceLine');
  assert.ok(at > 0 && component.indexOf('MONTHLY_DISCLAIMER', at) > at, 'the disclaimer follows the source line');
  assert.match(component, /readText\(rep\.read\)/);
  assert.match(component, /y=\{`monthly, to \$\{monthLabel\(rep\.to\)\}`\}/);
  assert.match(component, /s=\{rep\.s\}/);
});

test('the words of the block tell the visitor nothing to do and hold no figure of their own', () => {
  const note = /Customs statistics of one country[^<{]*\{lane\.flow\.y\}\./.exec(component);
  assert.ok(note, 'the note');
  const text = note[0].replace('{lane.flow.y}', 'YEAR').replace(/\s+/g, ' ');
  assert.equal(text, "Customs statistics of one country, in net mass and all modes of transport. Not reconciled with the other side's declaration and not added to the CEPII BACI figure of YEAR.");
  assert.deepEqual(breaks(text, { digits: false }), []);
  for (const w of ['Last 12 months', 'same source', 'Change', 'last 12 months against', 'No figure', 'no figure', 'of 12 months', 'Latest months']) assert.ok(component.includes(w), w);
  // what the block prints: its string literals and its JSX text (not its identifiers)
  // an apostrophe inside a word of the page's text is not a quote
  const apos = component.replace(/([A-Za-z])'([a-z])/g, '$1\u2019$2');
  const typed = [...[...apos.matchAll(/(['"`])((?:\\.|(?!\1)[^\\])*)\1/g)].map((m) => m[2]), ...[...apos.matchAll(/>([^<>{}]*[A-Za-z][^<>{}]*)</g)].map((m) => m[1])].join(' | ');
  assert.ok(typed.includes('Last 12 months'));
  for (const w of [/\bsee\b/i, /\bclick\b/i, /\bchoose\b/i, /\bselect\b/i, /\bestimate/i, /\btoday\b/i]) assert.ok(!w.test(typed), String(w));
  // each typed sentence of the cells and tooltips passes the rules
  for (const s of ['Atlas calc: sum of the monthly figures of', 'so no sum is shown', 'Atlas calc: the last 12 months against']) assert.ok(component.includes(s), s);
  assert.deepEqual(breaks('Atlas calc: sum of the monthly figures of the reporter', { digits: true }), []);
});

test('the lane page holds the block once, directly after the tiles, and imports it', () => {
  const view = read(web, 'src', 'components', 'views', 'LaneView.tsx');
  assert.equal((view.match(/<LaneMonthly /g) ?? []).length, 1);
  assert.match(view, /import \{ LaneMonthly \} from '\.\.\/MonthlyTrade';/);
  assert.match(view, /<\/div>\n\s*<LaneMonthly file=\{file\} lane=\{lane\} color=\{color\} \/>\n\s*\{lane\.vclass\.length > 0 && \(/);
  assert.match(read(web, 'src', 'components', 'ui.tsx'), /'eurostat-comext': 'Eurostat',/);
});

test('the source-line scan covers the block, and the block is in the registry\'s terms', () => {
  assert.match(read(here, 'source-lines.test.mjs'), /MonthlyTrade/);
  const entry = json(repo, 'data', 'sources.json').find((s) => s.id === 'eurostat-comext');
  for (const g of index.groups) for (const r of files[g].reporters) assert.equal(r.s, entry.id);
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
  const line = xLine(2031, 'Netherlands', 1.5);
  assert.equal(line, 'The 2031 figure declared by Netherlands is 1.5 times the CEPII BACI figure of the pair (raw extract, all modes); the atlas does not establish why.');
  assert.equal(xLine(2031, 'Spain', 0.62), 'The 2031 figure declared by Spain is 0.62 times the CEPII BACI figure of the pair (raw extract, all modes); the atlas does not establish why.');
  assert.deepEqual(breaks(xLine('base', 'Spain', 'ratio')), [], 'the words, with the figures of the file put aside');
  assert.ok(!/because|due to|caused|reflects|re-export|transship|mirror/i.test(line), 'no cause is claimed');
  assert.ok(!/\b(see|click|choose|note)\b/i.test(line), 'nothing to do');
  const xFn = lib.slice(lib.indexOf('export function xLine'));
  assert.ok(!/toFixed|toLocaleString|Math\.round/.test(xFn.slice(0, xFn.indexOf('\n}\n'))), 'x is not reformatted');
});

test('the block prints the line for a series that carries x, after the strip and before the note, and for no other', () => {
  assert.match(component, /\{same && s\.x != null && <div class="mt-x muted small">\{xLine\(m\.base, name, s\.x\)\}<\/div>\}/);
  assert.ok(component.indexOf('mt-strip') < component.indexOf('mt-x') && component.indexOf('mt-x') < component.indexOf('mt-note'), 'the order');
  assert.match(stylesheet, /\.mt-x\b/);
  // no other place of the block mentions the ratio, and it is read from the series only
  assert.equal([...component.matchAll(/\bs\.x\b/g)].length, 2);
  assert.ok(!/lane\.flow\.v|lane\.hist/.test(component), 'the BACI figure of the lane is not read to make the ratio');
});

test('every x of the real files is a number above zero with two decimals, on a series with each month of the base year', () => {
  const withX = rows.filter(({ s }) => s.x !== undefined);
  assert.ok(withX.length > 0, 'the real files hold series outside the band');
  assert.ok(withX.length < rows.length / 3, 'a ratio is the exception, not the rule');
  for (const { g, f, s } of withX) {
    assert.ok(isNum(s.x) && s.x > 0, `${g} ${s.r} ${s.p}`);
    assert.equal(Math.round(s.x * 100) / 100, s.x, `${g} ${s.r} ${s.p}: two decimals`);
    assert.notEqual(baseSum(s.v, f.from, f.base), null, `${g} ${s.r} ${s.p}: each month of the base year`);
  }
});

test('the x of a series is the declared base-year sum over the raw CEPII BACI sum of its pair, read here from the extract', () => {
  const withX = rows.filter(({ s }) => s.x !== undefined);
  const want = new Set(withX.map(({ g }) => g));
  const lines = zlib.gunzipSync(fs.readFileSync(path.join(repo, 'pipeline', 'cache', 'baci_flows.csv.gz'))).toString('utf8').split('\n');
  const col = Object.fromEntries(lines[0].split(',').map((n, i) => [n, i]));
  const yearly = new Map();
  for (const line of lines.slice(1)) {
    const c = line.split(',');
    if (!want.has(c[col.group]) || !c[col.t]) continue;
    const k = `${c[col.group]}|${c[col.year]}|${c[col.o]}|${c[col.d]}`;
    yearly.set(k, (yearly.get(k) ?? 0) + Number(c[col.t]) / 1000);
  }
  let checked = 0;
  for (const { g, f, s } of withX) {
    const dest = s.r === 'EU27' ? EU27 : [s.r];
    const raw = sum(dest.map((d) => yearly.get(`${g}|${f.base}|${s.p}|${d}`) ?? 0));
    assert.ok(raw >= 500, `${g} ${s.r} ${s.p}: the pairs of the comparison are those of 500 kt or more`);
    const declared = baseSum(s.v, f.from, f.base);
    // the months of the file are rounded to the decimals of the file: twelve months, half a unit each
    assert.ok(Math.abs(s.x - declared / raw) <= 0.005 + (12 * 0.5 * 10 ** -f.dec) / raw, `${g} ${s.r} ${s.p}: x ${s.x} against ${declared / raw}`);
    checked++;
  }
  assert.ok(checked > 0);
});

// ---- the commodity page's folded table "Latest months, as declared"

const commodities = Object.keys(LANE_GROUPS).filter((id) => shownGroups(index, LANE_GROUPS[id]).length > 0);
/** The bloc reporters of every group with a file: what the chips are made of. */
const blocs = index.groups.flatMap((g) => blocReporters(files[g]).map((rep) => ({ g, f: files[g], rep })));
/** The sum of the twelve months that end with the reporter's last month, recomputed here with Date and nothing of the module; null unless every month has a figure. */
const last12Of = (f, rep, v) => {
  const end = indexOf(f.from, rep.to);
  const months = v.slice(end - 11, end + 1);
  return end >= 11 && months.length === 12 && months.every(isNum) ? sum(months) : null;
};
const partialOf = (f, rep, v) => {
  const end = indexOf(f.from, rep.to);
  return sum(v.slice(Math.max(0, end - 11), end + 1).filter(isNum));
};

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

test('every table lists the bloc series of its reporter, with the sums recomputed here, ordered by the last twelve months and never summed over', () => {
  assert.ok(blocs.length > 0);
  let rowsChecked = 0;
  for (const { g, f, rep } of blocs) {
    const want = f.series.filter((s) => s.r === rep.r && s.f === rep.f);
    const rows = partnerRows(f, rep);
    assert.deepEqual([...rows.map((r) => r.p)].sort(), want.map((s) => s.p).sort(), `${g}: the rows are the series of the reporter`);
    assert.equal(new Set(rows.map((r) => r.p)).size, rows.length, `${g}: one row for each partner`);
    for (const r of rows) {
      const s = want.find((x) => x.p === r.p);
      const l = last12Of(f, rep, s.v);
      const b = (() => { const at = indexOf(f.from, `${f.base}-01`); const m = s.v.slice(at, at + 12); return m.length === 12 && m.every(isNum) ? sum(m) : null; })();
      if (l == null) assert.equal(r.l12, null, `${g} ${r.p}: a month missing gives no sum`);
      else near(r.l12.sum, l);
      if (b == null) assert.equal(r.base, null, `${g} ${r.p}: no sum for the base year`);
      else near(r.base, b);
      if (l != null && b != null && b > 0) near(r.change, (l / b - 1) * 100);
      else assert.equal(r.change, null, `${g} ${r.p}: no change without both sums`);
      const end = indexOf(f.from, rep.to);
      assert.equal(r.n12, s.v.slice(end - 11, end + 1).filter(isNum).length, `${g} ${r.p}: months with a figure`);
      // the 24-month line: the last two years to the reporter's last month, a month with no figure kept as null
      const lo = Math.max(0, end - 23);
      assert.deepEqual(r.trend, monthsFrom(f.from, end + 1).slice(lo).map((_, i) => (isNum(s.v[lo + i]) ? s.v[lo + i] : null)), `${g} ${r.p}: trend`);
      assert.equal(r.trendFrom, monthsFrom(f.from, end + 1)[lo]);
      rowsChecked++;
    }
    // order: the sums of twelve complete months first, largest first; then the partners with a month missing, by the months they have; ties by code
    const key = rows.map((r) => [r.l12 ? 1 : 0, r.l12 ? r.l12.sum : partialOf(f, rep, r.v), r.p]);
    for (let i = 1; i < key.length; i++) {
      const [a, b] = [key[i - 1], key[i]];
      assert.ok(a[0] > b[0] || (a[0] === b[0] && (a[1] > b[1] || (a[1] === b[1] && a[2] < b[2]))), `${g}: ${rows[i - 1].p} then ${rows[i].p} is not the order of the last twelve months`);
    }
    // the sum of the rows is not made: no row carries a total of partners
    assert.ok(!rows.some((r) => 'total' in r || 'sum' in r), `${g}: partners are not summed`);
  }
  assert.ok(rowsChecked > 0);
});

test('the rows are ordered by the last twelve months and not by the base year; a partner with a month missing has no sum and comes last', () => {
  const file = {
    from: '2024-01',
    base: 2024,
    series: [
      { r: 'EU27', f: 'M', p: 'AAA', v: [...Array(12).fill(100), ...Array(12).fill(1)] },
      { r: 'EU27', f: 'M', p: 'BBB', v: [...Array(12).fill(1), ...Array(12).fill(100)] },
      { r: 'EU27', f: 'M', p: 'CCC', v: [...Array(12).fill(50), ...Array(12).fill(50)] },
      { r: 'EU27', f: 'M', p: 'DDD', v: [...Array(12).fill(1), ...Array(12).fill(500).map((x, i) => (i === 4 ? null : x))] },
      { r: 'XXX', f: 'M', p: 'EEE', v: Array(24).fill(9999) },
    ],
  };
  const rows = partnerRows(file, { r: 'EU27', f: 'M', to: '2025-12' });
  assert.deepEqual(rows.map((r) => r.p), ['BBB', 'CCC', 'AAA', 'DDD']);
  const d = rows.find((r) => r.p === 'DDD');
  assert.equal(d.l12, null);
  assert.equal(d.n12, 11);
  assert.equal(d.change, null);
  assert.equal(rows.find((r) => r.p === 'BBB').change, (1200 / 12 - 1) * 100);
  assert.equal(rows.find((r) => r.p === 'AAA').base, 1200);
  // the same reporter with another last month reads other months
  assert.deepEqual(partnerRows(file, { r: 'EU27', f: 'M', to: '2024-12' }).map((r) => r.p), ['AAA', 'CCC', 'BBB', 'DDD']);
  // a reporter's series only
  assert.deepEqual(partnerRows(file, { r: 'XXX', f: 'M', to: '2025-12' }).map((r) => r.p), ['EEE']);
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
    assert.equal(
      text,
      `Pairs whose importer is a member state of the European Union and whose exporter is outside it are ${(c.v * 100).toFixed(1)} % of the ${new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(c.tot)} ${f.unit} that CEPII BACI records for ${label} in ${c.y}. The table gives the declarations of the importers; it covers no other pair.`,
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
      if (EU.has(row[at.d]) && !EU.has(row[at.o])) eu += row[at.kt];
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
  assert.match(coverText({ r: 'EU27', f: 'M', cover: { v: 0.206, y: 2031, tot: 2263.5 } }, 'x', 'Mt'), /are 20\.6 % of the 2,263\.5 Mt that CEPII BACI records for x in 2031\./);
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
  assert.match(part, /shownGroups\(ix, groups\)\.map\(\(g\) => loadOptional<LanesMonthlyFile>\(`\$\{FOLDER\}\/\$\{g\}\.json`\)\)/);
  assert.match(part, /loadOptional<LanesMonthlyIndex>\(`\$\{FOLDER\}\/index\.json`\)/);
  assert.match(part, /if \(!files\?\.length\) return null/);
  assert.match(part, /if \(!groupsShown\.length\) return null/);
  // the chips are component state and nothing else
  assert.match(component, /const \[at, setAt\] = useState\(0\)/);
  assert.match(component, /onClick=\{\(\) => setAt\(k\)\}/);
  assert.ok(!/hash|history\.|location|URLSearchParams|store|signal/.test(component.replace(/import [^;]*;/g, '').replace(/select\(\{ kind: 'country'/g, '')), 'no address and no store: the chips are state of the component');
  assert.ok(!/Placeholder|Skeleton|CsvAction|download/i.test(component));
});

test('the commodity block prints the definition, the coverage line, the source line with the date read and the disclaimer after the last source line', () => {
  assert.equal(MONTHLY_DEFINITION, "Each reporter declares its own trade: the figures are not reconciled with the other side's and are not added to the BACI flows.");
  assert.deepEqual(breaks(MONTHLY_DEFINITION), []);
  const part = component.slice(component.indexOf('export function CommodityMonthly'));
  assert.match(component, /\{MONTHLY_DEFINITION\}/);
  assert.match(component, /coverText\(\{ \.\.\.rep, cover \}, lowerName\(name\), m\.unit\)/);
  const group = component.slice(component.indexOf('function GroupMonthly'), component.indexOf('export function CommodityMonthly'));
  assert.match(group, /<SourcesLine\s+items=\{\[\{ s: rep\.s, y: `monthly, to \$\{monthLabel\(rep\.to\)\}` \}\]\}/);
  assert.match(group, /readText\(rep\.read\)/);
  assert.ok(group.indexOf('coverText') < group.indexOf('<SourcesLine'), 'the coverage line comes before the source line');
  assert.ok(part.lastIndexOf('MONTHLY_DISCLAIMER') > part.indexOf('groupsShown.map'), 'the disclaimer follows the groups and their source lines');
  assert.match(component, /title="Atlas calc: the share of the tonnes of the group in CEPII BACI/);
  for (const w of ['Last 12 months', 'as declared', 'Change', '24 months', 'no figure', 'of 12 months', 'Show fewer']) assert.ok(component.includes(w), w);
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
  assert.match(view, /<LaneSummary id=\{id\} color=\{color\} \/>\n\s*<CommodityMonthly id=\{id\} color=\{color\} \/>\n\s*\{\/\* the secondary blocks/);
});

test('the table is in its own classes, its base-year column goes to the row\'s title on a phone, and nothing in the stylesheet is a colour of its own', () => {
  assert.match(stylesheet, /\.mt-table\b/);
  assert.match(stylesheet, /\.mt-row\b/);
  assert.match(stylesheet, /@media \(max-width: 480px\) \{[\s\S]*\.mt-c-base \{\s*display: none;/);
  assert.match(component, /title=\{`\$\{name\}: \$\{baseText\}`\}/);
  assert.match(component, /<TrendLine vals=\{r\.trend\} at=\{r\.trend\.length - 1\} w=\{56\} title=\{trendTitle\(r, unit\)\} \/>/);
  assert.ok(!/EnergyMonthly|LaneTable/.test(component), 'the energy blocks and the lane table are not used');
});

test('the words of the commodity block type no month, no year and no count, and tell the visitor nothing to do', () => {
  const part = component.replace(/([A-Za-z])'([a-z])/g, '$1\u2019$2').slice(component.indexOf('function groupName'));
  const strings = [...part.matchAll(/(['"`])((?:\\.|(?!\1)[^\\])*)\1/g)].map((m) => m[2]).join(' | ');
  const libPart = lib.slice(lib.indexOf('export const MONTHLY_DEFINITION'));
  for (const text of [strings, libPart.replace(/\$\{[^}]*\}/g, '')]) {
    assert.ok(!/\b(19|20)\d\d\b/.test(text), 'a year is typed');
    assert.ok(!/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/.test(text.replace(/Atlas calc/g, '')), 'a month is typed');
    // the two windows of the method (the last twelve months, the line of two years) are the labels of the columns, not counts of the data
    assert.ok(!/\b\d+ (lanes?|groups?|series|partners?|rows?|months?|countries)\b/.test(text.replace(/\b(12|24) months\b/g, '')), 'a count is typed');
    for (const w of [/\bsee\b/i, /\bclick\b/i, /\bchoose\b/i, /\bselect\b/i, /\bestimate/i, /\btoday\b/i]) assert.ok(!w.test(text), String(w));
  }
  for (const t of ['Atlas calc: sum of the monthly figures of', 'so no sum is shown', 'Atlas calc: the last 12 months against']) assert.ok(part.includes(t), t);
  assert.deepEqual(breaks('Atlas calc: sum of the monthly figures of the reporter', { digits: true }), []);
});
