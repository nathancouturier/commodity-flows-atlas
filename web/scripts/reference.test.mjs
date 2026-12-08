/**
 * The blocks of figures cited from a study group's press release (src/lib/reference.ts, src/components/views/ReferenceBlocks.tsx): which rows are shown at a
 * given day, the word each kind carries, the one computed row, and the source line. Every figure and every day is read from data/reference/metals.json; the clock
 * is an argument, so no real date is typed here. Each test names the change that it catches.   node --test web/scripts/reference.test.mjs
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { ageDays, citedRows, kindWord, kindWords, longDay, newestPeriod, ratioValue, refSource } from '../src/lib/reference.ts';
import { IMPERATIVE_STARTS, sentencesOf } from './text-rules.mjs';
import { namesHeldSource } from '../src/lib/pageFacts.ts';

const read = (rel) => readFileSync(new URL(rel, import.meta.url), 'utf8');
const file = JSON.parse(read('../../data/reference/metals.json'));
const index = JSON.parse(read('../../data/commodities/index.json'));
const DAY = 86400000;
/** the clock `days` after the day of the block's release (midnight UTC) */
const at = (block, days, extra = 0) => new Date(Date.parse(`${block.released}T00:00:00Z`) + days * DAY + extra);
const clone = (x) => JSON.parse(JSON.stringify(x));
const blocks = Object.entries(file.cited);

test('the file has blocks, each with rows, and every page that has one says so in its `has`', () => {
  assert.ok(blocks.length > 0);
  for (const [page, b] of blocks) {
    assert.ok(b.rows.length > 0, page);
    assert.ok(index.find((c) => c.id === page)?.has.includes('reference'), `${page}: has says reference`);
  }
  const flagged = index.filter((c) => c.has.includes('reference')).map((c) => c.id);
  assert.deepEqual(flagged.sort(), Object.keys(file.cited).sort());
});

test('a block is shown on its release day and up to its maxAgeDays, and hidden the day after (mutation: remove the age test)', () => {
  for (const [page, b] of blocks) {
    assert.ok(citedRows(b, at(b, 0)), `${page}: the day of the release`);
    assert.ok(citedRows(b, at(b, b.maxAgeDays - 1)), `${page}: younger than its age`);
    assert.ok(citedRows(b, at(b, b.maxAgeDays, DAY - 1)), `${page}: the last day of its age, to the last millisecond`);
    assert.equal(citedRows(b, at(b, b.maxAgeDays + 1)), null, `${page}: older than its age`);
    assert.equal(citedRows(b, at(b, b.maxAgeDays + 400)), null, `${page}: much older`);
  }
});

test('the age is the block\'s own: a block with a shorter age than another hides first (mutation: one age for every block)', () => {
  const ages = new Set(blocks.map(([, b]) => b.maxAgeDays));
  assert.ok(ages.size > 1, 'the blocks of the two groups keep different ages');
  const [short, long] = [Math.min(...ages), Math.max(...ages)];
  for (const [page, b] of blocks) {
    const clock = at(b, short + 1);
    assert.equal(citedRows(b, clock) === null, b.maxAgeDays === short, `${page} at ${short + 1} days`);
  }
  assert.ok(long > short);
});

test('ageDays counts whole days from the release day, and a clock before it is negative', () => {
  const [, b] = blocks[0];
  assert.equal(ageDays(b.released, at(b, 0)), 0);
  assert.equal(ageDays(b.released, at(b, 7, 12 * 3600000)), 7);
  assert.equal(ageDays(b.released, at(b, -1)), -1);
});

test('the word of a forecast is "forecast" and no word is "reported" (mutation: print "reported" for a forecast)', () => {
  assert.equal(kindWord('forecast'), 'forecast');
  assert.equal(kindWord('preliminary'), 'preliminary');
  assert.equal(kindWord('reported'), null);
  assert.equal(kindWord('headline'), null);
  assert.equal(kindWord(''), null);
  for (const [page, b] of blocks) {
    for (const r of b.rows) {
      const shown = citedRows(b, at(b, 0)).rows.find((x) => x.id === r.id);
      assert.ok(shown, `${page}/${r.id}`);
      assert.equal(kindWord(shown.kind), r.kind === 'forecast' ? 'forecast' : 'preliminary');
    }
    assert.ok(kindWords(b.rows).every((w) => w === 'forecast' || w === 'preliminary'));
    assert.equal(kindWords(b.rows).includes('forecast'), b.rows.some((r) => r.kind === 'forecast'));
  }
});

test('a row whose kind has no word, or whose figure is not a number, is not drawn (mutation: draw every row)', () => {
  const [, b] = blocks[0];
  const x = clone(b);
  x.rows[0].kind = 'reported';
  const kept = citedRows(x, at(x, 0));
  assert.equal(kept.rows.length, b.rows.length - 1);
  assert.ok(!kept.rows.some((r) => r.id === b.rows[0].id));
  const y = clone(b);
  y.rows[0].v = Number.NaN;
  assert.ok(!citedRows(y, at(y, 0)).rows.some((r) => r.id === b.rows[0].id));
});

test('a block with no kept row, no rows, or no block is null (mutation: draw an empty block)', () => {
  const [, b] = blocks[0];
  const x = clone(b);
  x.rows = x.rows.map((r) => ({ ...r, kind: 'reported' }));
  assert.equal(citedRows(x, at(x, 0)), null);
  const y = clone(b);
  y.rows = [];
  assert.equal(citedRows(y, at(y, 0)), null);
  assert.equal(citedRows(undefined, at(b, 0)), null);
  assert.equal(citedRows(null, at(b, 0)), null);
});

test('the ratio is computed from the two rows it names, to its digits (mutation: use the wrong pair)', () => {
  const withRatio = blocks.filter(([, b]) => b.ratio);
  assert.ok(withRatio.length > 0);
  for (const [page, b] of withRatio) {
    const [a, c] = b.ratio.of.map((id) => b.rows.find((r) => r.id === id));
    assert.ok(a && c, page);
    const want = Number((a.v / c.v).toPrecision(b.ratio.digits));
    assert.equal(ratioValue(b.rows, b.ratio), want);
    assert.notEqual(ratioValue(b.rows, { ...b.ratio, of: [b.ratio.of[1], b.ratio.of[0]] }), want, 'the divisor and the dividend are not interchangeable');
    const other = b.rows.find((r) => !b.ratio.of.includes(r.id));
    if (other) assert.notEqual(ratioValue(b.rows, { ...b.ratio, of: [b.ratio.of[0], other.id] }), want, 'another pair gives another value');
    assert.ok(Number.isFinite(want));
  }
});

test('the ratio disappears with either row it names, and the other rows stay (mutation: keep the ratio when a row is gone)', () => {
  for (const [page, b] of blocks.filter(([, x]) => x.ratio)) {
    assert.ok(citedRows(b, at(b, 0)).ratio, `${page}: both rows kept`);
    for (const id of b.ratio.of) {
      const x = clone(b);
      x.rows = x.rows.filter((r) => r.id !== id);
      const kept = citedRows(x, at(x, 0));
      assert.ok(!kept?.ratio, `${page}: without ${id}`);
      const y = clone(b);
      y.rows.find((r) => r.id === id).kind = 'reported';
      assert.ok(!citedRows(y, at(y, 0))?.ratio, `${page}: ${id} not drawn`);
    }
  }
  assert.equal(ratioValue([], { label: 'x', of: ['a', 'b'], digits: 2, n: 'x' }), null);
  const [, b] = blocks.find(([, x]) => x.ratio);
  const zero = clone(b);
  zero.rows.find((r) => r.id === zero.ratio.of[1]).v = 0;
  assert.equal(ratioValue(zero.rows, zero.ratio), null, 'a divisor that is not positive');
});

test('each row\'s printed number is the figure: `t` parses to `v` (mutation: type a figure in the file)', () => {
  for (const [page, b] of blocks) {
    for (const r of b.rows) {
      assert.equal(Number(r.t.replace(/,/g, '')), r.v, `${page}/${r.id}`);
      assert.ok(Number.isFinite(r.v));
    }
  }
});

test('the source line names the group, the newest period and the release date', () => {
  for (const [page, b] of blocks) {
    const s = refSource(file, page);
    assert.equal(s.s, b.s);
    const years = b.rows.map((r) => Math.max(...r.y.match(/(?<!\d)\d{4}(?!\d)/g).map(Number)));
    const best = b.rows.find((r, i) => years[i] === Math.max(...years));
    assert.equal(s.y, best.y, `${page}: the newest period`);
    assert.equal(s.y, newestPeriod(b.rows));
    const [y, m, d] = b.released.split('-').map(Number);
    const long = new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
    assert.equal(longDay(b.released), long);
    assert.ok(s.n.startsWith(`press release of ${long}, extracts`), s.n);
    assert.match(s.y, /(?<!\d)\d{4}(?!\d)/, 'a year, for the provenance check');
  }
  assert.equal(refSource(file, 'no-such-page'), null);
  assert.equal(refSource(null, 'copper'), null);
});

test('every sentence the blocks print starts with something other than an order (IMPERATIVE_STARTS of text-rules.mjs)', () => {
  const texts = [];
  for (const [, b] of blocks) {
    texts.push(b.title, b.note, refSource(file, Object.keys(file.cited)[0])?.n);
    for (const r of b.rows) texts.push(r.label, r.n, `${r.y} · ${kindWord(r.kind)}`);
    if (b.ratio) texts.push(b.ratio.label, b.ratio.n);
  }
  let n = 0;
  for (const t of texts.filter(Boolean)) {
    for (const s of sentencesOf(t)) {
      n++;
      const first = /^[A-Za-z]+/.exec(s)?.[0];
      assert.ok(!IMPERATIVE_STARTS.includes(first), `"${s}" starts with an order`);
    }
  }
  assert.ok(n > 0);
});

test('neither new file stores anything in the browser, reads the clock or imports more than a type (mutation: read the clock inside)', () => {
  const ts = read('../src/lib/reference.ts');
  const tsx = read('../src/components/views/ReferenceBlocks.tsx');
  const css = read('../src/styles/reference.css');
  for (const [name, src] of [['reference.ts', ts], ['ReferenceBlocks.tsx', tsx], ['reference.css', css]]) assert.doesNotMatch(src, /localStorage|sessionStorage|indexedDB/, name);
  assert.doesNotMatch(ts, /new Date\(\s*\)|Date\.now\(|performance\.now/, 'reference.ts takes `now` as an argument');
  for (const line of ts.split('\n').filter((l) => /^\s*import\b/.test(l))) assert.match(line, /^\s*import type\b/, `no runtime import in reference.ts: ${line}`);
});

test('the block asks for the file only on a page whose `has` says reference, and sits first among the blocks of the metals page (mutation: ask on every page)', () => {
  const tsx = read('../src/components/views/ReferenceBlocks.tsx');
  assert.equal(tsx.split("loadOptional<ReferenceFile>('reference/metals.json')").length - 1, 1, 'one place asks for the file');
  assert.match(tsx, /includes\('reference'\)/);
  assert.match(tsx, /if \(has\) loadReference\(\)/, 'the request is made only when `has` says so');
  assert.match(tsx, /longDay\(block\.released\)\} release: \$\{block\.note\}/, 'the note line names the day of the release (a line of the page holds a year)');
  const mf = read('../src/components/views/MetalFigures.tsx');
  assert.match(mf, /import \{ ReferenceBlocks \} from '\.\/ReferenceBlocks';/);
  assert.match(mf, /<>\s*<ReferenceBlocks id=\{id\} \/>/, 'the first child of the fragment');
});

test('the block carries no button, no download and no control of its own (the CSV action is not used)', () => {
  const tsx = read('../src/components/views/ReferenceBlocks.tsx');
  assert.doesNotMatch(tsx, /CsvAction|<button|onClick|download/i);
});

test('a static page never names the two groups: the pattern of held-back names holds both, by initials and by name (mutation: remove them from the pattern)', () => {
  const sources = JSON.parse(read('../../data/sources.json'));
  for (const id of new Set(blocks.map(([, b]) => b.s))) {
    const s = sources.find((x) => x.id === id);
    assert.ok(s, id);
    assert.equal(namesHeldSource(s.publisher), true, `${id}: its publisher`);
    assert.equal(namesHeldSource(s.name), true, `${id}: its name`);
    assert.equal(namesHeldSource(`${id.toUpperCase()}: a figure of the release`), true, `${id}: its initials`);
  }
  assert.equal(namesHeldSource('Copper is refined in China, Chile and Japan.'), false, 'a sentence about the metal alone is not held back');
});
