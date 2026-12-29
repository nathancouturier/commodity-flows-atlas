/**
 * The gap row of a ranked table: a table that lists a part of its source's rows (its total is its own, or the atlas cites the first rows only) has one name and one reason
 * on the page, in the tooltip and in the CSV; a world table keeps its words.
 */
import assert from 'node:assert/strict';
import test from 'node:test';
import { gapLabel, gapNote, gapTitle } from '../src/lib/gapRow.ts';

const own = { shareOf: "Australia's LNG exports", norank: true };
const first = { partial: true };
const world = { norank: true };
const ranked = {};

test('a table with its own total: the same name on the page and in the CSV', () => {
  assert.equal(gapLabel(own), 'Countries not listed');
  assert.equal(gapLabel(own, true), 'Countries not listed');
  assert.equal(gapLabel({ shareOf: "China's declared imports" }, true), gapLabel({ shareOf: "China's declared imports" }));
});

test('a table with its own total: the reason is the rows it does not list, not places and regions', () => {
  const t = gapTitle(own, 'total', false);
  assert.equal(t, 'The total minus the rows listed: the part of it that the table does not list by country, and rounding');
  assert.ok(!/places and regions/.test(t));
  assert.ok(/"Other countries" line/.test(gapTitle(own, 'total', true)));
});

test('a ranking of the first rows of a world table (the ten largest LNG exporters of GIIGNL): the rest of the world total is countries not listed', () => {
  assert.equal(gapLabel(first), 'Countries not listed');
  assert.equal(gapLabel(first, true), 'Countries not listed');
  assert.equal(gapTitle(first, 'world total', false), 'The world total minus the rows listed: the part of it that the table does not list by country, and rounding');
  assert.equal(gapNote(first).slice(1), gapTitle(first, 'world total', false).slice(1), 'the CSV gives the same reason');
  // the source does give the other countries: the row never says that it does not
  for (const t of [gapLabel(first), gapLabel(first, true), gapNote(first), gapTitle(first, 'world total', false)]) assert.ok(!/places and regions|Not given/.test(t), t);
});

test('a world table keeps its words', () => {
  assert.equal(gapLabel(world), 'Countries not listed');
  assert.equal(gapLabel(world, true), 'Not given by country');
  assert.equal(gapLabel(ranked), 'Not given by country');
  assert.equal(gapLabel({ norank: true, scope: 'EU' }), 'Not given by country');
  assert.equal(gapTitle(ranked, 'world total', false), 'The world total minus the countries listed: places and regions the source does not give as a country of the atlas, and rounding');
});

test('the page and the CSV take their words from the same functions', async () => {
  const { readFileSync } = await import('node:fs');
  for (const file of ['../src/components/ui.tsx', '../src/lib/rankedCsv.ts']) {
    const src = readFileSync(new URL(file, import.meta.url), 'utf8');
    assert.ok(src.includes('gapLabel('), file);
    assert.ok(!src.includes("'Not given by country'") && !src.includes("'Countries not listed'"), `${file} words the row on its own`);
  }
  assert.ok(readFileSync(new URL('../src/components/ui.tsx', import.meta.url), 'utf8').includes('gapTitle('));
});

test('the CSV note gives the same reason as the tooltip', () => {
  assert.equal(gapNote(own), 'the total minus the rows listed: the part of it that the table does not list by country, and rounding');
  assert.equal(gapNote(own).slice(1), gapTitle(own, 'total', false).slice(1));
  assert.equal(gapNote(ranked), 'the world total minus the countries listed');
});
