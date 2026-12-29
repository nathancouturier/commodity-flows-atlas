/**
 * Tests of the trade names the search finds the commodity pages by (COMMODITY_ALIASES of src/lib/search.ts), with the matching of
 * src/lib/searchMatch.ts and the tonnage of src/lib/searchTonnage.ts: `node web/scripts/search-aliases.test.mjs`.
 * The list is read from the source file, so that the test follows the page ids and the order of data/commodities/index.json.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { groupKinds, matchKind, prepare, tokens } from '../src/lib/searchMatch.ts';
import { routeMt } from '../src/lib/searchTonnage.ts';
import { searchFileText } from './search-file.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = fs.readFileSync(path.join(here, '../src/lib/search.ts'), 'utf8');
const literal = src.slice(src.indexOf('const COMMODITY_ALIASES'), src.indexOf('const cap ='));
const ALIASES = new Function(`return ${literal.slice(literal.indexOf('= {') + 2, literal.lastIndexOf('};') + 1)}`)();
const index = JSON.parse(fs.readFileSync(path.join(here, '../../data/commodities/index.json'), 'utf8'));
/** The tonnage of each page, as the site has it. */
const MT = JSON.parse(searchFileText(path.join(here, '../../data'))).commodities;
const items = (Array.isArray(index) ? index : index.commodities).map((c) => ({
  kind: 'commodity',
  id: c.id,
  label: c.name,
  order: c.rank,
  mt: MT[c.id],
  d: prepare([c.name, ...(ALIASES[c.id] ?? [])], [c.id], [c.family, 'commodity']),
}));
const find = (q) => matchKind(tokens(q), items, 'commodity').map((m) => m.item.id);

test('"fertiliser" and "fertilizer" find sulphur with the other fertiliser pages', () => {
  for (const q of ['fertiliser', 'fertilizer']) {
    const ids = find(q);
    for (const id of ['urea', 'phosphate', 'potash', 'npk', 'sulphur']) assert.ok(ids.includes(id), `${q}: ${id} in ${ids}`);
  }
});

test('the trade names of scrap find the scrap page and nothing else', () => {
  for (const q of ['HMS', 'heavy melting scrap', 'shredded scrap']) assert.deepEqual(find(q).slice(0, 1), ['ferrous-scrap'], q);
});

test('"HBI" and "hot briquetted iron" find pig iron and DRI', () => {
  for (const q of ['HBI', 'hot briquetted iron']) assert.deepEqual(find(q).slice(0, 1), ['pig-iron'], q);
});

test('"DRI" finds pig iron and DRI, not the pulses or the corn page through "dried"', () => {
  assert.deepEqual(find('DRI'), ['pig-iron']);
  assert.deepEqual(find('direct reduced iron'), ['pig-iron']);
});

test('the pages that lost "dried" are still found by their other names', () => {
  assert.ok(find('dry beans').includes('pulses'));
  assert.ok(find('lentils').includes('pulses'));
  assert.ok(find('DDGS').includes('corn'));
  assert.ok(find('distillers grains').includes('corn'));
});

test('the commodity list (index.json rank) has sulphur before NPK, as the finder and LANE_GROUPS now have', () => {
  const rank = Object.fromEntries(items.map((i) => [i.id, i.order]));
  assert.ok(rank.sulphur < rank.npk);
  const freight = fs.readFileSync(path.join(here, '../src/lib/laneGroups.ts'), 'utf8');
  assert.ok(freight.indexOf("  sulphur: ['sulphur'],") < freight.indexOf("  npk: ['npk', 'npk-two-nutrient'],"));
});

// "DRI" is a whole word of the pig iron page's name and alias, and the beginning of "Dried"
const routes = JSON.parse(fs.readFileSync(path.join(here, '../../data/freight/routes.json'), 'utf8'));
const commodityName = Object.fromEntries((Array.isArray(index) ? index : index.commodities).map((c) => [c.id, c.name]));
// as search.ts makes a route item: the name, the ends and the cargo pages' names as secondary text, the tonnage of its latest year
const routeItems = routes.map((r) => ({
  kind: 'route',
  id: r.id,
  label: r.name,
  order: `${r.benchmark ? 0 : 1}${r.name}`,
  mt: routeMt(r),
  d: prepare([r.name], [], [r.from.region, r.to.region, ...r.from.ports, ...r.to.ports, 'freight route', ...r.cargoes.map((k) => commodityName[k] ?? k)], r.cargoes.map((k) => commodityName[k] ?? k)),
}));

test('"DRI": the routes that carry DRI come before the "Dried pulses" routes, which are still listed', () => {
  const found = matchKind(tokens('DRI'), routeItems, 'route');
  const ids = found.map((m) => m.item.label);
  const dried = ids.filter((l) => /^Dried /.test(l));
  const dri = found.filter((m) => !/^Dried /.test(m.item.label));
  assert.ok(dried.length >= 1, 'the Dried pulses routes are not hidden');
  assert.ok(dri.length >= 1 && dri.every((m) => m.whole), 'there are routes with DRI as a whole word');
  assert.ok(found.filter((m) => /^Dried /.test(m.item.label)).every((m) => !m.whole));
  assert.ok(ids.indexOf(dri.at(-1).item.label) < ids.indexOf(dried[0]), `${ids.join(' | ')}`);
});

test('a prefix of another word comes after every item that has the word whole, in every kind, and is not hidden', () => {
  const mk = (kind, label, names, extra = [], cargo = []) => ({ kind, id: label, label, order: label, d: prepare(names, [], extra, cargo) });
  const items = [
    mk('route', 'Dried pulses: A to B', ['Dried pulses: A to B'], ['Pulses'], ['Pulses']),
    mk('route', 'Pig iron: C to D', ['Pig iron: C to D'], ['Pig iron & DRI'], ['Pig iron & DRI']),
    mk('route', 'DRI: E to F', ['DRI: E to F']),
  ];
  assert.deepEqual(matchKind(tokens('dri'), items, 'route').map((m) => m.item.label), ['DRI: E to F', 'Pig iron: C to D', 'Dried pulses: A to B']);
  // no whole-word item: the order is the one of the tiers, as before
  assert.deepEqual(matchKind(tokens('drie'), items, 'route').map((m) => m.item.label), ['Dried pulses: A to B']);
  // the group is as good as its best item, so a whole word found only in the secondary text does not lower the group
  const g = groupKinds(tokens('dri'), items, 5);
  assert.equal(g[0].kind, 'route');
  assert.equal(g[0].tier, 3);
  assert.equal(g[0].total, 3);
});

// a whole word counts as a promotion only in the names, the codes, the cargoes and the countries of an item, not in its ports or regions
test('"chi": the routes named after China come before the route whose port is Ho Chi Minh City', () => {
  // no route of the site ends at Ho Chi Minh City since the ports of the lanes were read again (release 23): a made-up one stands for it
  const hcmc = { kind: 'route', id: 'made-up', label: 'Coal: A to B', order: '1Coal: A to B', d: prepare(['Coal: A to B'], [], ['A', 'B', 'Newcastle', 'Ho Chi Minh City', 'freight route', 'Coal'], ['Coal']) };
  const found = matchKind(tokens('chi'), [...routeItems, hcmc], 'route');
  assert.ok(found.length > 3);
  // "chi" begins a word of the name: "South China via Indonesia to South China"
  assert.ok(found.slice(0, 5).every((m) => /\bchi/i.test(m.item.label)), found.slice(0, 5).map((m) => m.item.label).join(' | '));
  const port = found.findIndex((m) => /ho chi minh/.test(m.item.d.x.join(' ')) && !/\bchi/i.test(m.item.label));
  // the route of the review is still listed, after every one of them
  assert.ok(port > 0, 'a route with the port is found');
  assert.equal(found[port].whole, false, 'a port does not make a whole-word match');
  assert.ok(found.slice(port).every((m) => !/\bchi/i.test(m.item.label)), found.map((m) => m.item.label).join(' | '));
});

test('a whole word of a cargo name still counts: "DRI" finds the routes of the pig iron cargo first', () => {
  const found = matchKind(tokens('dri'), routeItems, 'route');
  assert.equal(found[0].whole, true);
  assert.ok(found[0].item.d.k.some((k) => /dri/.test(k)));
});

// ---- queries on the catalogue and the aliases as the site builds them
const countries = JSON.parse(fs.readFileSync(path.join(here, '../../data/countries/index.json'), 'utf8'));
const countryItems = countries.map((c) => ({ kind: 'country', id: c.c, label: c.name, order: c.name, d: prepare([c.name], [c.c, c.a2 ?? ''], [c.region ?? '', 'country']) }));
const all = [...items, ...countryItems];
const groups = (q) => groupKinds(tokens(q), all, 6);

test('the trade abbreviations of the ferro-alloys find the ferro-alloys page', () => {
  for (const q of ['FeCr', 'FeMn', 'SiMn', 'FeSi', 'FeMo']) assert.deepEqual(find(q).slice(0, 1), ['ferro-alloys'], q);
});

test('"AN" finds the nitrogen page first, not the corn page through "brewing and distilling dregs"', () => {
  assert.deepEqual(find('AN').slice(0, 1), ['urea']);
  assert.equal(groups('AN')[0].items[0].id, 'urea');
  assert.ok(!ALIASES.corn.some((a) => /\band\b/.test(a)), 'no corn alias has the word "and"');
  assert.ok(ALIASES.corn.includes('brewing dregs') && ALIASES.corn.includes('distilling dregs'));
  assert.ok(find('dregs').includes('corn'));
});

test('"can": Canada comes first, the nitrogen page has no bare "CAN" alias, "calcium ammonium nitrate" is kept', () => {
  assert.ok(!ALIASES.urea.includes('CAN'));
  assert.deepEqual(find('calcium ammonium nitrate').slice(0, 1), ['urea']);
  for (const q of ['can', 'CAN']) {
    const g = groups(q);
    assert.equal(g[0].kind, 'country', q);
    assert.equal(g[0].items[0].id, 'CAN', q);
  }
});

test('"fertiliser" and "fertilizer" give the same pages in the same order', () => {
  assert.deepEqual(find('fertiliser'), find('fertilizer'));
  assert.deepEqual(find('fertiliser').slice(0, 5).sort(), ['npk', 'phosphate', 'potash', 'sulphur', 'urea']);
});

/** The pages that hold a trade name, the largest tonnage first. */
const holding = (name) => items.filter((i) => ALIASES[i.id]?.includes(name)).sort((a, b) => b.mt - a.mt).map((i) => i.id);

test('"fertiliser" and "fertilizer" give the five pages in the order of their tonnage, and the trade names keep their own page', () => {
  const pages = holding('fertiliser');
  assert.deepEqual([...pages].sort(), ['npk', 'phosphate', 'potash', 'sulphur', 'urea']);
  assert.deepEqual(holding('fertilizer'), pages);
  for (const id of pages) assert.ok(MT[id] > 0, `${id}: no tonnage`);
  for (const q of ['fertiliser', 'fertilizer']) assert.deepEqual(find(q).slice(0, 5), pages, q);
  for (const [q, id] of [['potash', 'potash'], ['DAP', 'phosphate'], ['sulfur', 'sulphur'], ['NPK', 'npk']]) assert.deepEqual(find(q).slice(0, 1), [id], q);
  // without a query the list keeps the order of the catalogue
  assert.deepEqual(matchKind([], items, 'commodity').map((m) => m.item.id), [...items].sort((a, b) => a.order - b.order).map((i) => i.id));
});

test('the order comes from the tonnage of the items: the matcher names no commodity', () => {
  const matcher = fs.readFileSync(path.join(here, '../src/lib/searchMatch.ts'), 'utf8');
  for (const { id } of items) assert.ok(!matcher.includes(`'${id}'`), `${id} is named in searchMatch.ts`);
  // the same pages with the figures turned round come in the other order
  const turned = items.map((i) => ({ ...i, mt: 1 / i.mt }));
  assert.deepEqual(matchKind(tokens('fertiliser'), turned, 'commodity').slice(0, 5).map((m) => m.item.id), holding('fertiliser').reverse());
});

test('a name that several pages have gives the largest first: grains, oilseeds, vegetable oils', () => {
  for (const q of ['grains', 'cereals', 'oilseeds', 'vegetable oils']) {
    const pages = holding(q);
    assert.ok(pages.length >= 3, q);
    assert.deepEqual(find(q).slice(0, pages.length), pages, q);
  }
});

test('"sulfate" and "sulphate" give the same pages in the same order, and SOP the potash page', () => {
  assert.deepEqual(find('sulfate'), find('sulphate'));
  // the two pages that hold a sulphate, the larger first
  const pages = ['urea', 'potash'].sort((a, b) => MT[b] - MT[a]);
  for (const q of ['sulfate', 'sulphate', 'sulfa']) assert.deepEqual(find(q).slice(0, 2), pages, q);
  for (const q of ['potassium sulphate', 'potassium sulfate', 'SOP']) assert.deepEqual(find(q).slice(0, 1), ['potash'], q);
});

test('every beginning of "fertiliser" and "fertilizer" of four letters or more, and the plural, gives the pages in that same order', () => {
  for (const q of ['fert', 'ferti', 'fertil', 'fertilis', 'fertiliser', 'fertilisers', 'fertiliz', 'fertilizer', 'fertilizers']) assert.deepEqual(find(q).slice(0, 5), holding('fertiliser'), q);
});

test('the other queries of the review keep their first page: HMS, moly, sulfur, canola oil, lentils', () => {
  assert.deepEqual(find('HMS').slice(0, 1), ['ferrous-scrap']);
  assert.deepEqual(find('moly').slice(0, 1), ['molybdenum']);
  assert.deepEqual(find('sulfur').slice(0, 1), ['sulphur']);
  assert.deepEqual(find('canola oil').slice(0, 1), ['rapeseed']);
  assert.deepEqual(find('lentils').slice(0, 1), ['pulses']);
  assert.deepEqual(find('DRI'), ['pig-iron']);
});
