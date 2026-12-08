/**
 * The "Calendar years" lines of a passage page (ChokepointView.tsx, web/src/lib/calendarYears.ts): each of the last three full years keeps its
 * "N transits · X Mt" line and gains a second, muted line with the Mt by ship type read from `annual.vol` of the passage's weekly file:
 * "tankers A · dry bulk B · containers C · other D Mt", at three significant digits like the page's other tonnages. A file without `annual.vol`
 * prints the first line only. `node --test web/scripts/calendar-years.test.mjs`
 *
 * Mutation caught: tanker and dry bulk swapped in the helper (the made file below has two different values for them, and the helper's source,
 * swapped in a temporary copy, prints another text).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { calendarYearLines, mt3 } from '../src/lib/calendarYears.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const dir = path.join(here, '../../data/freight/portwatch');
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.json'));

/** The text a visitor should read, written here from the file's own lists, apart from the helper. */
const three = new Intl.NumberFormat('en-US', { maximumSignificantDigits: 3 });
const expectedSplit = (a, i) => `tankers ${three.format(a.vol.tanker[i])} · dry bulk ${three.format(a.vol.dry[i])} · containers ${three.format(a.vol.container[i])} · other ${three.format(a.vol.other[i])} Mt`;

/** A made file: five years, the four types all different, the total their sum. */
const made = () => {
  const vol = { tanker: [10, 11, 123.456, 1234.5, 0.5], dry: [20, 21, 22.22, 2345.67, 0.25], container: [30, 31, 3.333, 345.6, 0.125], other: [1, 1.5, 0.0123, 4.5678, 0.0625] };
  vol.total = vol.tanker.map((_, i) => vol.tanker[i] + vol.dry[i] + vol.container[i] + vol.other[i]);
  return { years: [2021, 2022, 2023, 2024, 2025], transits: [100, 200, 300, 400, 500], mt: vol.total.map((t) => Math.round(t * 10) / 10), vol };
};

test('a made file: the last three years, newest first, the second line from annual.vol at three significant digits', () => {
  const a = made();
  const lines = calendarYearLines(a);
  assert.deepEqual(lines.map((l) => l.y), [2025, 2024, 2023]);
  assert.deepEqual(lines.map((l) => l.n), [500, 400, 300]);
  assert.equal(lines[0].split, 'tankers 0.5 · dry bulk 0.25 · containers 0.125 · other 0.0625 Mt');
  assert.equal(lines[1].split, 'tankers 1,230 · dry bulk 2,350 · containers 346 · other 4.57 Mt');
  assert.equal(lines[2].split, 'tankers 123 · dry bulk 22.2 · containers 3.33 · other 0.0123 Mt');
  for (const l of lines) assert.equal(l.split, expectedSplit(a, a.years.indexOf(l.y)));
  assert.equal(mt3(1234.5), '1,230', 'the helper prints a tonnage as the page does');
});

test('the four types of each year sum to the total within the tolerance of validate-data.mjs (0.5% plus 0.01 Mt)', () => {
  const a = made();
  a.years.forEach((_, i) => {
    const sum = a.vol.tanker[i] + a.vol.dry[i] + a.vol.container[i] + a.vol.other[i];
    assert.ok(Math.abs(sum - a.vol.total[i]) <= 0.005 * a.vol.total[i] + 0.01, `year ${a.years[i]}`);
  });
  // the same rule on the published files, for the three years the page prints; the rule is read from validate-data.mjs, not retyped
  assert.match(read('./validate-data.mjs'), /Math\.abs\(sum - total\) > 0\.005 \* total \+ 0\.01/);
  let n = 0;
  for (const f of files) {
    const a = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')).annual;
    if (!a?.vol) continue;
    for (const l of calendarYearLines(a)) {
      const i = a.years.indexOf(l.y);
      const sum = a.vol.tanker[i] + a.vol.dry[i] + a.vol.container[i] + a.vol.other[i];
      assert.ok(Math.abs(sum - a.vol.total[i]) <= 0.005 * a.vol.total[i] + 0.01, `${f} ${l.y}`);
      assert.equal(l.split, expectedSplit(a, i), `${f} ${l.y}: the printed text is the file's lists`);
      n++;
    }
  }
  assert.ok(n > 0, 'at least one published file has annual.vol');
});

test('a file without annual.vol, or with a list that does not cover a year, prints the first line only', () => {
  const a = made();
  delete a.vol;
  const lines = calendarYearLines(a);
  assert.deepEqual(lines.map((l) => [l.y, l.n, l.mt]), [[2025, 500, a.mt[4]], [2024, 400, a.mt[3]], [2023, 300, a.mt[2]]]);
  for (const l of lines) assert.equal(l.split, undefined);
  const short = made();
  short.vol.dry = short.vol.dry.slice(0, 4); // the last year has no dry bulk value
  assert.equal(calendarYearLines(short)[0].split, undefined);
  assert.equal(typeof calendarYearLines(short)[1].split, 'string');
  assert.deepEqual(calendarYearLines(undefined), []);
});

test('the page prints the first line as before and the second line under it, muted and small, only when there is one', () => {
  const view = read('../src/components/views/ChokepointView.tsx');
  assert.match(view, /const lastYears = calendarYearLines\(pw\?\.annual\);/);
  assert.match(view, /\{r\.n\.toLocaleString\('en-US'\)\} transits · \{fmtNum\(r\.mt\)\} Mt/);
  assert.match(view, /\{r\.split && <span class="muted small num" style=\{\{ display: 'block' \}\}>\{r\.split\}<\/span>\}/);
  assert.match(view, /import \{ calendarYearLines, mt3 \} from '\.\.\/\.\.\/lib\/calendarYears';/);
  assert.doesNotMatch(view, /new Intl\.NumberFormat\('en-US', \{ maximumSignificantDigits: 3 \}\)/, 'the three-digit rule is written once, in the helper');
  // the helper has no import: a node test (this one) imports it as it is
  assert.doesNotMatch(read('../src/lib/calendarYears.ts'), /^import /m);
});

test('mutation: tanker and dry bulk swapped in the helper print another text, so this file fails on it', async () => {
  const src = read('../src/lib/calendarYears.ts');
  const swapped = src.replace("['tankers', 'tanker'],\n  ['dry bulk', 'dry'],", "['tankers', 'dry'],\n  ['dry bulk', 'tanker'],");
  assert.notEqual(swapped, src, 'the mutation applies');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'calendar-years-'));
  try {
    const file = path.join(tmp, 'calendarYears.ts');
    fs.writeFileSync(file, swapped);
    const mutant = await import(pathToFileURL(file).href);
    const a = made();
    assert.notEqual(mutant.calendarYearLines(a)[1].split, calendarYearLines(a)[1].split);
    assert.notEqual(mutant.calendarYearLines(a)[1].split, expectedSplit(a, 3));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});
