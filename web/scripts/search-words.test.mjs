/**
 * The words the search knows besides the names printed on the site (src/lib/searchWords.ts): the French names of the countries against those that Node gives, a French
 * name for every commodity page, passage and kind of ship, no row left for a page that is gone, and the words of the trade with no page.
 *
 *     node --test web/scripts/search-words.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { isAsk, norm } from '../src/lib/searchMatch.ts';
import {
  ADJECTIVE, FRENCH_ASSET, FRENCH_COMMODITY, FRENCH_COUNTRY, FRENCH_KIND, FRENCH_PASSAGE, FRENCH_REGION, FRENCH_ROLE, FRENCH_SHIPPING, FRENCH_VESSEL,
  GROUP_WORDS, MARINE_FUEL, MORE_WORDS, NO_PAGE, PORT_NAMES, PRICE_WORDS, ROUTE_REGION, SHIP_WORDS, names,
} from '../src/lib/searchWords.ts';

const DATA = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data');
const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
const commodities = json('commodities/index.json');
const countries = json('countries/index.json');
const passages = json('freight/chokepoints.json');
const vessels = json('freight/vessel-classes.json');
const events = json('freight/events.json');
const prices = json('prices/index.json');
const groups = fs.readdirSync(path.join(DATA, 'freight/lanes')).filter((f) => f.endsWith('.json') && f !== 'index.json').map((f) => f.slice(0, -5));
const types = new Set(fs.readdirSync(path.join(DATA, 'infrastructure')).filter((f) => f.endsWith('.geojson')).flatMap((f) => json(`infrastructure/${f}`).features.map((x) => x.properties.type)));

/** The keys of the results the tables may name, as src/lib/search.ts writes them. */
const KEYS = new Set([
  ...commodities.map((c) => `commodity:${c.id}`),
  ...countries.map((c) => `country:${c.c}`),
  ...passages.map((c) => `chokepoint:${c.id}`),
  ...vessels.map((v) => `vessel:${v.id}`),
  ...events.map((e) => `event:${e.id}`),
  ...prices.filter((p) => !p.hidden && !p.realOf).map((p) => `price:${p.id}`),
]);
const sameKeys = (table, ids, what) => {
  assert.deepEqual(Object.keys(table).filter((k) => !ids.includes(k)), [], `${what}: rows for nothing in the atlas`);
  assert.deepEqual(ids.filter((k) => !table[k]), [], `${what}: no French name`);
};

test('every country is known by the French name that Node gives, accents apart', () => {
  const french = new Intl.DisplayNames(['fr'], { type: 'region', fallback: 'none' });
  assert.equal(french.of('DE'), 'Allemagne', 'this Node has the French names');
  const other = [];
  let read = 0;
  for (const c of countries) {
    const name = /^[A-Z]{2}$/.test(c.a2 ?? '') ? french.of(c.a2) : undefined;
    if (!name) continue;
    read++;
    const ours = [c.name, ...names(FRENCH_COUNTRY[c.c])].map(norm);
    // "R.A.S. chinoise de Hong Kong", "Myanmar (Birmanie)": the name without its qualifier
    if (!ours.includes(norm(name.replace('R.A.S. chinoise de ', '').replace(/ \(.*\)/, '')))) other.push(`${c.c} ${name}: ${ours.join(', ')}`);
  }
  assert.ok(read > 230, `${read} countries read`);
  // a later edition of the Unicode names may rename one or two: the table is hand-written and does not follow by itself
  assert.ok(other.length <= 3, other.join(' | '));
});

test('no row of the country table is for a code the atlas lacks, and none repeats the English name', () => {
  // the European Union has a page and is added to the list by the app (regionEntries of src/lib/data.ts)
  const byCode = new Map([...countries, { c: 'EU27', name: 'European Union (27)' }].map((c) => [c.c, c]));
  for (const [code, text] of Object.entries(FRENCH_COUNTRY)) {
    assert.ok(byCode.has(code), code);
    for (const n of names(text)) assert.notEqual(norm(n), norm(byCode.get(code).name), `${code}: ${n}`);
  }
});

test('every commodity page, passage, kind of ship, type of asset and shipping list has its French words', () => {
  sameKeys(FRENCH_COMMODITY, commodities.map((c) => c.id), 'commodities');
  sameKeys(FRENCH_PASSAGE, passages.map((c) => c.id), 'passages');
  sameKeys(SHIP_WORDS, [...new Set(vessels.map((v) => v.segment))], 'kinds of ship');
  sameKeys(FRENCH_ASSET, [...types], 'assets');
  sameKeys(FRENCH_SHIPPING, Object.keys(json('freight/shipping-companies.json')), 'shipping lists');
  for (const id of Object.keys(FRENCH_VESSEL)) assert.ok(vessels.some((v) => v.id === id), id);
  for (const w of Object.values(SHIP_WORDS)) assert.ok(names(w.en ?? w.whole).length && names(w.fr).length);
  for (const k of ['commodity', 'country', 'event', 'price']) assert.ok(FRENCH_KIND[k], k);
  const regions = new Set(countries.map((c) => c.region).filter(Boolean));
  for (const r of regions) assert.ok(r.split(' ').some((w) => FRENCH_REGION[w]) || /ocean|Antarctica/i.test(r), `${r}: no French word`);
  assert.deepEqual(Object.keys(FRENCH_REGION).filter((k) => !regions.has(k) && ![...regions].some((r) => r.split(' ').includes(k))), [], 'rows for no region');
  const roles = new Set(Object.values(json('commodities/companies.json')).flatMap((g) => Object.values(g)).flat().map((c) => c?.role));
  for (const r of Object.keys(FRENCH_ROLE)) assert.ok(roles.has(r), r);
});

test('the words of the customs groups are for groups with lanes, and the words added to one result are for a result that is there', () => {
  for (const g of Object.keys(GROUP_WORDS)) assert.ok(groups.includes(g), g);
  for (const [key, text] of Object.entries(MORE_WORDS)) {
    assert.ok(KEYS.has(key), key);
    assert.ok(names(text).length, key);
  }
});

test('the other names of a region are for a region that the freight routes have', () => {
  const regions = [...new Set(json('freight/routes.json').flatMap((r) => [r.from.region, r.to.region]))];
  for (const [region, w] of Object.entries(ROUTE_REGION)) {
    assert.ok(regions.some((r) => r.includes(region)), region);
    assert.ok(names(w.en).length + names(w.fr).length, region);
  }
});

test('the adjectives are those of countries of the atlas, and the other names of ports are for ports it has', () => {
  const codes = countries.map((c) => c.c);
  assert.deepEqual(Object.keys(ADJECTIVE).filter((c) => !codes.includes(c)), []);
  const ports = [...json('freight/ports.json').ports.map((p) => p.name), ...json('infrastructure/ports.geojson').features.map((f) => f.properties.name)];
  assert.deepEqual(Object.keys(PORT_NAMES).filter((p) => !ports.some((n) => n.includes(p))), []);
});

test('the marine fuels lead to a page that is there', () => {
  assert.ok(commodities.some((c) => c.id === MARINE_FUEL.page));
  for (const w of ['bunkers', 'bunker fuel', 'VLSFO', 'HSFO', 'MGO']) assert.ok(names(MARINE_FUEL.words).includes(w), w);
});

test('the words with no page: each has an English name, no word is given twice, and the pages named as the nearest are there, with a reason of two or three words', () => {
  const seen = new Map();
  for (const w of NO_PAGE) {
    const all = [...names(w.en), ...names(w.fr)];
    assert.ok(names(w.en).length, JSON.stringify(w));
    for (const n of all) {
      assert.ok(!seen.has(norm(n)), `${n}: also ${seen.get(norm(n))}`);
      seen.set(norm(n), names(w.en)[0]);
    }
    for (const [key, why] of Object.entries(w.near ?? {})) {
      assert.ok(KEYS.has(key), `${names(w.en)[0]}: ${key}`);
      assert.ok(why.split(' ').length <= 4, `${names(w.en)[0]}: ${why}`);
    }
  }
  for (const w of ['petcoke', 'petroleum coke', 'cement', 'clinker', 'ethanol', 'methanol', 'woodchips', 'wood pellets', 'salt']) assert.ok(seen.has(norm(w)), w);
});

test('no word with no page, and no word that need not be found, is the name of a page, a passage, a ship or a price series', () => {
  const named = new Map();
  const add = (label, words) => words.forEach((w) => named.set(norm(w), label));
  for (const c of commodities) add(c.name, [c.name, ...names(FRENCH_COMMODITY[c.id])]);
  for (const c of countries) add(c.name, [c.name, ...names(FRENCH_COUNTRY[c.c])]);
  for (const c of passages) add(c.name, [c.name, ...names(FRENCH_PASSAGE[c.id])]);
  for (const v of vessels) add(v.name, [v.name, ...names(FRENCH_VESSEL[v.id])]);
  for (const p of prices) add(p.name, [p.name]);
  for (const g of Object.values(GROUP_WORDS)) add('a customs group', [...names(g.en), ...names(g.fr)]);
  add('a marine fuel', names(MARINE_FUEL.words));
  add('an adjective', Object.values(ADJECTIVE).flat().flatMap(names));
  add('a port', Object.values(PORT_NAMES).flatMap(names));
  for (const w of NO_PAGE) for (const n of [...names(w.en), ...names(w.fr)]) assert.ok(!named.has(norm(n)), `${n}: ${named.get(norm(n))}`);
  for (const w of PRICE_WORDS) {
    assert.ok(!named.has(w), `${w}: ${named.get(w)}`);
    assert.equal(w, norm(w), 'compared with the typed words as they are');
  }
  assert.deepEqual([...named].filter(([n]) => n.split(' ').every(isAsk)), []);
});

test('the tables are plain text: no long dash, no empty name, no name twice in a row', () => {
  const src = fs.readFileSync(path.resolve(DATA, '../web/src/lib/searchWords.ts'), 'utf8');
  assert.ok(!/[\u2013\u2014]/.test(src));
  const rows = [FRENCH_COUNTRY, FRENCH_COMMODITY, FRENCH_PASSAGE, FRENCH_REGION, FRENCH_VESSEL, FRENCH_ASSET, FRENCH_SHIPPING, MORE_WORDS, PORT_NAMES, ...Object.values(SHIP_WORDS)].flatMap(Object.values);
  for (const r of [...rows, ...[GROUP_WORDS, ROUTE_REGION].flatMap(Object.values).flatMap((g) => [g.en, g.fr].filter(Boolean)), ...NO_PAGE.flatMap((w) => [w.en, w.fr].filter(Boolean)), MARINE_FUEL.words]) {
    const l = names(r).map(norm);
    assert.ok(l.length && l.every(Boolean), r);
    assert.equal(new Set(l).size, l.length, r);
    assert.equal(r.trim(), r);
  }
});
