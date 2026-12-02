/**
 * The notes under the "Price history" button (src/lib/priceNotes.ts): `node web/scripts/price-notes.test.mjs`.
 * A note says what the page holds of a commodity's price. Each is checked against the index by a rule that reads the index, not a count:
 * a note names a commodity that has a listed series, "monthly" needs a monthly series of that commodity, "annual" an annual one, "No monthly
 * series" none, "No annual series" none. The note moved out of prices.ts, which re-exports it: one definition.
 * A commodity whose series is a unit value or an index (its `kind`, lib/priceWords.ts) never has its value called a price in a note, on the page
 * or in its file: the same rule reads the notes of data/commodities.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { PRICE_COVERAGE_NOTE } from '../src/lib/priceNotes.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const json = (rel) => JSON.parse(read(rel));
const index = json('../../data/prices/index.json');
const commodities = json('../../data/commodities/index.json');
const listed = index.filter((m) => !m.hidden);
const has = (k, freq) => listed.some((m) => m.k === k && m.freq === freq);

/** the claims of a note: the sentences that deny a frequency are taken out first, what is left says what the page has */
function claims(note) {
  const denied = {
    monthly: /\bNo monthly series\b/i.test(note),
    annual: /\bNo annual series\b/i.test(note),
  };
  const rest = note.replace(/\bNo (monthly|annual) series\b/gi, '');
  return { denied, monthly: /\bmonthly\b/i.test(rest), annual: /\bannual\b/i.test(rest) };
}

const kinded = new Set(listed.filter((m) => m.kind).map((m) => m.k));
/**
 * The words "price" and "prices" of a text, outside what may hold them: a denial ("not a market price", "not a price"), the name of an index
 * ("price index": priceWords.ts says "price index, not a price in dollars") and a passage in quotation marks, which keeps the words of its source.
 */
function priceWordsOf(text) {
  return (
    text
      .replace(/(["\u201c])[^"\u201d]*["\u201d]/g, ' ')
      .replace(/\bnot a (market )?price\b/gi, ' ')
      .replace(/\bprice index\b/gi, ' ')
      .match(/\bprices?\b/gi) ?? []
  );
}

test('there are notes, and each is a sentence', () => {
  assert.ok(Object.keys(PRICE_COVERAGE_NOTE).length > 0);
  for (const [k, note] of Object.entries(PRICE_COVERAGE_NOTE)) assert.match(note, /^[A-Z].*\.$/, k);
});

test('every note is for a commodity of the atlas that has at least one listed series', () => {
  const ids = new Set(commodities.map((c) => c.id));
  for (const k of Object.keys(PRICE_COVERAGE_NOTE)) {
    assert.ok(ids.has(k), `${k} is a commodity of data/commodities/index.json`);
    assert.ok(listed.some((m) => m.k === k), `${k} has a listed price series`);
  }
});

test('a note that says monthly has a monthly series, one that says annual an annual one', () => {
  for (const [k, note] of Object.entries(PRICE_COVERAGE_NOTE)) {
    const c = claims(note);
    if (c.monthly) assert.ok(has(k, 'M'), `${k}: the note says monthly, the index holds no monthly series of it`);
    if (c.annual) assert.ok(has(k, 'A'), `${k}: the note says annual, the index holds no annual series of it`);
  }
});

test('a note that says "No monthly series" or "No annual series" is right: the index holds none', () => {
  for (const [k, note] of Object.entries(PRICE_COVERAGE_NOTE)) {
    const c = claims(note);
    if (c.denied.monthly) assert.ok(!has(k, 'M'), `${k}: the note says no monthly series, the index holds one`);
    if (c.denied.annual) assert.ok(!has(k, 'A'), `${k}: the note says no annual series, the index holds one`);
  }
});

test('the rule reads the notes: it finds the three kinds of claim in the notes as they stand, and refuses a made one', () => {
  const all = Object.values(PRICE_COVERAGE_NOTE).map(claims);
  assert.ok(all.some((c) => c.monthly), 'a note says monthly');
  assert.ok(all.some((c) => c.annual), 'a note says annual');
  assert.ok(all.some((c) => c.denied.monthly), 'a note says no monthly series');
  // a made note that contradicts the index is refused by the same functions
  const k = commodities.map((c) => c.id).find((id) => listed.some((m) => m.k === id) && !has(id, 'M'));
  if (k) assert.ok(claims('Monthly price (World Bank): made.').monthly && !has(k, 'M'));
  assert.deepEqual(claims('Annual average price of chromite ore. No monthly series.'), { denied: { monthly: true, annual: false }, monthly: false, annual: true });
});

test('the note is defined once: prices.ts re-exports it and holds no second definition', () => {
  const prices = read('../src/lib/prices.ts');
  const notes = read('../src/lib/priceNotes.ts');
  assert.match(prices, /export \{ PRICE_COVERAGE_NOTE \} from '\.\/priceNotes';/);
  assert.doesNotMatch(prices, /PRICE_COVERAGE_NOTE\s*(:|=)/, 'prices.ts does not define the object');
  assert.doesNotMatch(prices, /Platinum monthly \(World Bank\)/, 'prices.ts holds none of the notes');
  assert.equal(notes.match(/export const PRICE_COVERAGE_NOTE\b/g)?.length, 1, 'priceNotes.ts defines it once');
  assert.doesNotMatch(read('../src/components/views/CommodityView.tsx'), /priceNotes/, 'the importers did not change');
  assert.doesNotMatch(read('../src/components/PriceDrawer.tsx'), /priceNotes/, 'the importers did not change');
});

test('priceNotes.ts imports nothing, stores nothing and holds no colour', () => {
  const notes = read('../src/lib/priceNotes.ts');
  assert.doesNotMatch(notes, /^\s*import\s/m, 'a pure module: node loads it as it is');
  assert.doesNotMatch(notes, /localStorage|sessionStorage|indexedDB|location\.|#[0-9a-fA-F]{3,8}\b/);
});

test('the commodities whose series is a unit value or an index are commodities of the atlas', () => {
  assert.ok(kinded.size > 0, 'the index tags a series that is not a quote');
  for (const k of kinded) assert.ok(commodities.some((c) => c.id === k), `${k} is a commodity of the atlas`);
});

test('a note of a commodity whose series is a unit value or an index does not call the value a price', () => {
  for (const [k, note] of Object.entries(PRICE_COVERAGE_NOTE)) {
    if (kinded.has(k)) assert.deepEqual(priceWordsOf(note), [], `${k}: the note calls a value a price: ${note}`);
  }
  // the rule sees the word and lets the denials, the index name and a quotation through
  assert.deepEqual(priceWordsOf('Annual average price of elemental sulphur.'), ['price']);
  assert.deepEqual(priceWordsOf('The only prices on the page are two.'), ['prices']);
  assert.deepEqual(priceWordsOf('A unit value, not a market price. An index, not a price in dollars. A producer price index.'), []);
  assert.deepEqual(priceWordsOf('The file says "Price, average unit value" and the page says price.'), ['price']);
});

// A data check: it starts from the committed files, which the yearly job rebuilds from the literals of pipeline/commodities/build_commodities.py.
// The job cannot change these sentences without the code, except in a passage a note quotes from a source: a quotation is left out above.
test('the notes of the pages of those commodities (data/commodities) do not call the value a price', () => {
  for (const k of kinded) {
    const file = path.join(here, `../../data/commodities/${k}.json`);
    if (!fs.existsSync(file)) continue;
    const notes = JSON.parse(fs.readFileSync(file, 'utf8')).notes ?? [];
    assert.ok(Array.isArray(notes), `${k}: notes is a list`);
    for (const n of notes) assert.deepEqual(priceWordsOf(n), [], `${k}: a note of the page calls a value a price: ${n.slice(0, 120)}`);
  }
});
