/**
 * The base of "Index to 100" (src/lib/priceBase.ts): `node web/scripts/price-base.test.mjs`.
 * Each series is rebased on its own first observation at or after the start of the window in view, a missing value and a zero are no base,
 * a series with none has none, and the sentence names the dates: one when they agree, else each with its series.
 * Worked on made series; on the published files against a plain loop of this test's own. No price and no date of a file is typed.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { baseIndexes, baseNote, baseValues, firstAtOrAfter, fmtObsDate, lowerBound } from '../src/lib/priceBase.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const month = (y, m) => Date.UTC(y, m, 1) / 1000;
const DAY = 86400;
const series = (name, freq, x, v) => ({ meta: { name, freq }, x, v });
const run = (from, y, m, n) => Array.from({ length: n }, (_, i) => month(y, m + i));
const all = (n) => Array(n).fill('index');

/** The same choice by a plain loop: the first observation at or after `from` that is a number and not zero. */
const plain = (s, from) => {
  for (let i = 0; i < s.x.length; i++) if (s.x[i] >= from && typeof s.v[i] === 'number' && s.v[i] !== 0) return i;
  return -1;
};

test('two series that start on different dates are each rebased where they start, and the sentence names both dates', () => {
  const a = series('Alpha', 'M', run(0, 2000, 0, 24), Array.from({ length: 24 }, (_, i) => 10 + i));
  const b = series('Beta', 'M', run(0, 2010, 4, 24), Array.from({ length: 24 }, (_, i) => 50 + i));
  const win = month(1990, 0);
  const bases = baseIndexes([a, b], win);
  assert.deepEqual(bases, [0, 0], 'each at its own first observation');
  assert.deepEqual(baseValues([a, b], bases, all(2)), [10, 50], 'a base of the second series is the second series\'s');
  assert.equal(baseNote([a, b], bases, all(2)), ' (Alpha Jan 2000, Beta May 2010)');
});

test('series that share the base observation give one date', () => {
  const a = series('Alpha', 'M', run(0, 2000, 0, 60), Array(60).fill(1));
  const b = series('Beta', 'M', run(0, 1995, 0, 120), Array(120).fill(2));
  const win = month(2002, 2);
  const bases = baseIndexes([a, b], win);
  assert.equal(a.x[bases[0]], month(2002, 2));
  assert.equal(b.x[bases[1]], month(2002, 2));
  assert.equal(baseNote([a, b], bases, all(2)), ' (Mar 2002)');
});

test('a series with no value on or after the start of the window has no base, no value to divide by, and no date in the sentence', () => {
  const a = series('Alpha', 'M', run(0, 2000, 0, 12), Array(12).fill(5));
  const b = series('Beta', 'M', run(0, 1990, 0, 60), Array(60).fill(7));
  const win = month(2003, 0);
  const bases = baseIndexes([a, b], win);
  assert.deepEqual(bases, [-1, -1], 'both end before the window starts');
  assert.deepEqual(baseValues([a, b], bases, all(2)), [null, null]);
  assert.equal(baseNote([a, b], bases, all(2)), '');
  const late = series('Gamma', 'M', run(0, 2010, 0, 12), Array(12).fill(3));
  const two = baseIndexes([a, late], month(2005, 0));
  assert.deepEqual(two, [-1, 0]);
  assert.deepEqual(baseValues([a, late], two, all(2)), [null, 3]);
  assert.equal(baseNote([a, late], two, all(2)), ' (Jan 2010)', 'the series with a base alone, named by its date only');
  // a value after the window start but all of them missing
  const holes = series('Delta', 'M', run(0, 2000, 0, 12), Array(12).fill(null));
  assert.deepEqual(baseIndexes([holes], month(2000, 0)), [-1]);
});

test('a first value of zero or a missing value is no base: the next one is', () => {
  const x = run(0, 2020, 0, 6);
  const z = series('Zed', 'M', x, [0, null, 0, 4, 8, 12]);
  const bases = baseIndexes([z], month(2020, 0));
  assert.deepEqual(bases, [3]);
  assert.deepEqual(baseValues([z], bases, ['index']), [4], 'divided by 4, never by 0');
  assert.equal(baseNote([z], bases, ['index']), ' (Apr 2020)');
  assert.equal(firstAtOrAfter(z, month(2020, 4)), 4);
  assert.equal(firstAtOrAfter(z, month(2021, 0)), -1);
  assert.equal(lowerBound(x, month(2020, 2)), 2);
  assert.equal(lowerBound(x, month(2020, 2) + 1), 3, 'the first at or after, not before');
});

test('one series alone names its date, a daily series names its day, an annual series its year', () => {
  const m = series('Solo', 'M', run(0, 2019, 5, 30), Array(30).fill(2));
  assert.equal(baseNote([m], baseIndexes([m], month(2020, 0)), ['index']), ' (Jan 2020)');
  const x = [0, 1, 2, 3].map((d) => Date.UTC(1986, 2, 3 + d) / 1000);
  const d = series('Daily', 'D', x, [null, 9, 9, 9]);
  const bases = baseIndexes([d], x[0]);
  assert.equal(x[bases[0]], Date.UTC(1986, 2, 4) / 1000);
  assert.equal(baseNote([d], bases, ['index']), ' (4 Mar 1986)');
  const a = series('Yearly', 'A', [Date.UTC(1999, 0, 1) / 1000, Date.UTC(2000, 0, 1) / 1000], [1, 2]);
  assert.equal(baseNote([a], baseIndexes([a], 0), ['index']), ' (1999)');
  assert.equal(fmtObsDate(Date.UTC(2008, 2, 14) / 1000, 'D'), '14 Mar 2008');
  assert.equal(fmtObsDate(Date.UTC(2008, 2, 14) / 1000, 'M'), 'Mar 2008');
});

test('a series that is not rebased (it keeps its own unit, or is not drawn) is left out of the values and of the sentence', () => {
  const a = series('Alpha', 'M', run(0, 2000, 0, 12), Array(12).fill(5));
  const b = series('Beta', 'M', run(0, 2001, 0, 12), Array(12).fill(6));
  const c = series('Gamma', 'M', run(0, 2002, 0, 12), Array(12).fill(7));
  const bases = baseIndexes([a, b, c], 0);
  assert.deepEqual(baseValues([a, b, c], bases, ['index', 'own', 'off']), [5, null, null]);
  assert.equal(baseNote([a, b, c], bases, ['index', 'own', 'off']), ' (Jan 2000)');
  assert.equal(baseNote([a, b, c], bases, ['index', 'index', 'off']), ' (Alpha Jan 2000, Beta Jan 2001)');
  assert.equal(baseNote([a, b, c], bases, ['own', 'own', 'own']), '');
});

test('the mutation that takes the base of the first series for all of them is seen: the indexes, the values and the sentence differ', () => {
  // Alpha runs 2000 to 2003, Beta 2002 to 2005; the window starts in January 2002: Alpha's base is its 25th month, Beta's its first
  const a = series('Alpha', 'M', run(0, 2000, 0, 48), Array.from({ length: 48 }, (_, i) => 10 + i));
  const b = series('Beta', 'M', run(0, 2002, 0, 48), Array.from({ length: 48 }, (_, i) => 100 + i));
  const win = month(2002, 0);
  const right = baseIndexes([a, b], win);
  assert.deepEqual(right, [24, 0]);
  const wrong = [a, b].map(() => firstAtOrAfter(a, win));
  assert.deepEqual(wrong, [24, 24], 'what the mutation computes');
  assert.notDeepEqual(baseValues([a, b], wrong, all(2)), baseValues([a, b], right, all(2)));
  assert.equal(baseNote([a, b], right, all(2)), ' (Jan 2002)', 'both on the first month of the window');
  assert.equal(baseNote([a, b], wrong, all(2)), ' (Alpha Jan 2002, Beta Jan 2004)');
  assert.notEqual(baseNote([a, b], wrong, all(2)), baseNote([a, b], right, all(2)));
});

test('over the published files, the base of each series from several window starts is the plain loop\'s, and the sentence names those dates', () => {
  const ids = ['copper-m', 'brent-d', 'imf-molybdenum-m', 'gold-m', 'rice-thai25-m'];
  const files = ids.map((id) => {
    const f = JSON.parse(read(`../../data/prices/${id}.json`));
    const x = f.d ? f.d.map((d) => d * DAY) : f.v.map((_, i) => Date.UTC(Number(f.start.slice(0, 4)), Number(f.start.slice(5, 7)) - 1 + i, 1) / 1000);
    return series(id, f.freq, x, f.v);
  });
  for (const from of [0, month(1990, 0), month(2008, 5), month(2020, 0), month(2026, 9) + 1]) {
    const bases = baseIndexes(files, from);
    files.forEach((s, i) => assert.equal(bases[i], plain(s, from), `${s.meta.name} from ${from}`));
    const note = baseNote(files, bases, all(files.length));
    const dated = files.flatMap((s, i) => (bases[i] >= 0 ? [{ name: s.meta.name, t: s.x[bases[i]], label: fmtObsDate(s.x[bases[i]], s.meta.freq) }] : []));
    if (!dated.length) assert.equal(note, '');
    else if (dated.every((q) => q.t === dated[0].t)) assert.equal(note, ` (${dated[0].label})`);
    else for (const q of dated) assert.ok(note.includes(`${q.name} ${q.label}`), `${q.name} is named with its date`);
  }
  // whatever the published values are (a month without a quotation is a missing value, and a made series with a zero is tried above): a base is a number and not zero
  for (const s of files) {
    const at = baseIndexes([s], 0)[0];
    if (at >= 0) assert.ok(typeof s.v[at] === 'number' && s.v[at] !== 0, `${s.meta.name}: its base is never a zero or a missing value`);
  }
});

test('the drawer reads the base and its sentence from the module, and holds no second copy of the rule', () => {
  const drawer = read('../src/components/PriceDrawer.tsx');
  assert.match(drawer, /import \{ baseIndexes, baseNote as baseNoteOf, baseValues \} from '\.\.\/lib\/priceBase';/);
  assert.match(drawer, /const baseKey = idxOn && win \? baseIndexes\(data, win\.min\)\.join\(\) : '';/);
  assert.match(drawer, /const bases = baseKey \? baseValues\(data, baseKey\.split\(','\)\.map\(Number\), roles\) : null;/);
  assert.match(drawer, /const baseNote = useMemo\(\(\) => \(baseKey \? baseNoteOf\(data, baseKey\.split\(','\)\.map\(Number\), roles\) : ''\), \[baseKey, data, roleKey\]\);/);
  assert.doesNotMatch(drawer, /firstAtOrAfter/, 'the choice of the base is the module\'s');
  const prices = read('../src/lib/prices.ts');
  assert.match(prices, /export \{ firstAtOrAfter, fmtObsDate, lowerBound \};/, 'every importer keeps its import');
  assert.doesNotMatch(prices, /export function (firstAtOrAfter|lowerBound|fmtObsDate)/);
  const base = read('../src/lib/priceBase.ts');
  assert.doesNotMatch(base, /^import /m, 'no import: a test loads it as it is');
  assert.doesNotMatch(base, /localStorage|sessionStorage|indexedDB/);
});
