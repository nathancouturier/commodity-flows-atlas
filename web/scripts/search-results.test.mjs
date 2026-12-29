/**
 * What the search answers, on the atlas's own data: src/lib/search.ts bundled with esbuild (a dependency of vite) into a temporary folder and its files read from data/.
 * Among equal matches the largest tonnage comes first and an exact name before it; a French name finds the English page; a word of the trade goes to the page or the
 * series that holds it, or the line says that there is none; a shipping company opens a page that shows it (the block of the page is drawn, in a document of a few lines).
 *
 * The expected orders are worked out from the files, so that a new year of data changes nothing here.
 *
 *     node --test web/scripts/search-results.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';
import { nameForms } from '../src/lib/companyAssets.ts';
import { SEARCH_FILE, mtOf } from '../src/lib/searchTonnage.ts';
import {
  ADJECTIVE, FRENCH_COMMODITY, FRENCH_COUNTRY, FRENCH_PASSAGE, FRENCH_REGION, FRENCH_VESSEL, MARINE_FUEL, NO_PAGE, PORT_NAMES, ROUTE_REGION, SHIP_WORDS, names,
} from '../src/lib/searchWords.ts';
import { searchFileText } from './search-file.mjs';

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.resolve(web, '../data');
const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));

// ---------------------------------------------------------------- the module, and the files it asks for
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'search-results-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'search.mjs');
await build({
  stdin: {
    contents: `
      export * from './lib/search.ts';
      export { matchKind, tokens } from './lib/searchMatch.ts';
      export { selection, companyFilter } from './lib/store.ts';
      export { loadVesselClasses } from './lib/freight.ts';
      export { ShippingCompaniesBlock, companySlug } from './components/Companies.tsx';
      export { h, render } from 'preact';`,
    resolveDir: path.join(web, 'src'),
    loader: 'ts',
  },
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: out,
  logLevel: 'error',
  jsx: 'automatic',
  jsxImportSource: 'preact',
  loader: { '.css': 'empty' },
  absWorkingDir: web,
  nodePaths: [path.join(web, 'node_modules')],
  define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}', __BUILD_COMMIT__: '""', __BUILD_DATE__: '""', __RELEASE_NUMBER__: '""', __RELEASE_DATE__: '""' },
});

/** As much of a document as Preact needs to draw a block and as this test reads: elements with their attributes, texts, one parent each. */
class El {
  constructor(name, data) {
    Object.assign(this, { nodeType: name ? 1 : 3, localName: name, data, childNodes: [], parentNode: null, style: { setProperty() {} }, attrs: {}, attributes: [], dataset: {} });
  }
  get firstChild() { return this.childNodes[0] ?? null; }
  get nextSibling() { const l = this.parentNode?.childNodes ?? []; return l[l.indexOf(this) + 1] ?? null; }
  insertBefore(n, at) {
    n.parentNode?.removeChild(n);
    this.childNodes.splice(at ? this.childNodes.indexOf(at) : this.childNodes.length, 0, n);
    n.parentNode = this;
    return n;
  }
  appendChild(n) { return this.insertBefore(n, null); }
  removeChild(n) { this.childNodes.splice(this.childNodes.indexOf(n), 1); n.parentNode = null; return n; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener() {}
  removeEventListener() {}
  closest() { return null; }
  /** the elements under this one */
  all() { return this.childNodes.flatMap((n) => (n.nodeType === 1 ? [n, ...n.all()] : [])); }
  get text() { return this.nodeType === 3 ? this.data : this.childNodes.map((n) => n.text).join(''); }
}
Object.assign(globalThis, {
  window: globalThis,
  document: {
    documentElement: new El('html'),
    createElement: (n) => new El(n),
    createElementNS: (_, n) => new El(n),
    createTextNode: (t) => new El('', t),
    addEventListener() {},
    querySelector: () => null,
    querySelectorAll: () => [],
    getElementById: () => null,
  },
  location: { hash: '', search: '', href: 'http://localhost/' },
  localStorage: { getItem: () => null, setItem() {} },
  matchMedia: () => ({ matches: false, addEventListener() {}, addListener() {} }),
  addEventListener() {},
  history: { replaceState() {}, pushState() {} },
  requestAnimationFrame: (f) => setTimeout(f, 0),
  cancelAnimationFrame: clearTimeout,
});
const searchText = searchFileText(DATA);
/** The files a copy of the site has in place of those of data/, by path; null for one that is missing. */
let changed = {};
globalThis.fetch = async (url) => {
  const file = String(url).replace(/^\.\/data\//, '');
  const at = path.join(DATA, file);
  const text = file in changed ? changed[file] && JSON.stringify(changed[file]) : file === SEARCH_FILE ? searchText : fs.existsSync(at) ? fs.readFileSync(at, 'utf8') : null;
  return text == null ? { ok: false, status: 404 } : { ok: true, status: 200, json: async () => JSON.parse(text) };
};
/** A fresh copy of the module, with `files` in place of those of data/, its index and a way to ask it. */
let copies = 0;
async function site(files = {}) {
  const lib = await import(`${out}?${copies++}`);
  changed = files;
  const items = await lib.loadIndex();
  const ask = (q, scope = null) => lib.search(q, items, scope);
  const group = (q, kind) => ask(q).groups.find((g) => g.kind === kind);
  return { lib, items, ask, group, first: (q) => ask(q).groups[0]?.items[0], labels: (q, kind) => (group(q, kind)?.items ?? []).map((i) => i.label) };
}
const atlas = await site();
const { items, ask, group, first, labels } = atlas;
const byKey = new Map(items.map((i) => [i.key, i]));
const idOf = (i) => i.key.slice(i.kind.length + 1);
const plain = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');

/** Every lane of the lane files with its tonnage. */
const lanes = fs.readdirSync(path.join(DATA, 'freight/lanes')).filter((f) => f.endsWith('.json') && f !== 'index.json')
  .flatMap((f) => { const file = json(`freight/lanes/${f}`); return file.lanes.map((l) => ({ ...l, g: file.group, mt: mtOf({ v: l.flow.v, u: file.unit ?? 'Mt' }) })); });

// ---------------------------------------------------------------- the order

test('"iron ore", "china", "australia china", "coal", "wheat": the page first, then the largest lanes of the lane files', () => {
  const cargo = (word) => (l) => new RegExp(`\\b${word}\\b`, 'i').test(byKey.get(`lane:${l.id}`).label.split(', ')[0]);
  const between = (a, b) => (l) => [l.o, l.d].sort().join() === [a, b].sort().join();
  for (const [q, page, holds] of [
    ['iron ore', 'commodity:iron-ore', cargo('iron ore')],
    ['china', 'country:CHN', (l) => l.o === 'CHN' || l.d === 'CHN'],
    ['australia china', null, between('AUS', 'CHN')],
    ['coal', 'commodity:thermal-coal', cargo('coal')],
    ['wheat', 'commodity:wheat', cargo('wheat')],
  ]) {
    if (page) assert.equal(first(q).key, page, q);
    else assert.equal(ask(q).groups[0].kind, 'lane', q);
    const g = group(q, 'lane');
    const largest = lanes.filter(holds).sort((a, b) => b.mt - a.mt);
    // the lanes of a cargo that is near to it come after them ("coal": those of coke)
    assert.ok(g.total >= largest.length && g.items.length === 5, q);
    // two lanes of the same tonnage (three digits) may stand in either order
    const mt = Object.fromEntries(largest.map((l) => [`lane:${l.id}`, l.mt]));
    g.items.forEach((it, i) => assert.ok(Math.abs(mt[it.key] - largest[i].mt) <= 0.006 * largest[i].mt, `${q}: ${it.label} at place ${i + 1}, ${largest[i].id} expected`));
  }
  assert.equal(first('australia china').label, 'Iron ore, Australia to China');
  // "nickel pig iron" is a name of nickel, whose ore is a cargo too
  assert.deepEqual(labels('iron ore', 'commodity'), ['Iron ore']);
  assert.ok(!ask('iron ore', 'lane').groups[0].items.some((i) => i.key.startsWith('lane:nickel')));
  assert.equal(first('nickel pig iron').key, 'commodity:nickel');
});

test('in the whole list of a kind, of two results that match equally well the larger tonnage comes first', () => {
  let pairs = 0;
  for (const q of ['iron ore', 'china', 'australia china', 'coal', 'wheat', 'brazil', 'crude oil', 'copper', 'minerai de fer', 'engrais', 'suez', 'indonesia coal', 'oil price']) {
    for (const kind of ['commodity', 'country', 'lane', 'route', 'chokepoint', 'vessel', 'company', 'infra', 'port', 'price']) {
      const l = atlas.lib.matchKind(atlas.lib.tokens(q), items, kind);
      for (let i = 1; i < l.length; i++) {
        assert.ok(l[i - 1].cls >= l[i].cls, `${q}, ${kind}: ${l[i - 1].item.label}, ${l[i].item.label}`);
        if (l[i].cls < 2 || l[i - 1].cls !== l[i].cls) continue;
        assert.ok(l[i - 1].mt >= l[i].mt, `${q}, ${kind}: ${l[i - 1].item.label} ${l[i - 1].mt}, ${l[i].item.label} ${l[i].mt}`);
        if (l[i - 1].mt > l[i].mt) pairs++;
      }
    }
  }
  assert.ok(pairs > 500, `${pairs} pairs ordered by tonnage`);
});

test('the name of a result finds it first among those of its kind, whatever its tonnage', () => {
  const other = [];
  for (const it of items) {
    if (it.kind === 'lane') continue;
    const g = group(it.label, it.kind);
    // two ports or two assets may have one name
    const same = ['infra', 'port', 'route', 'event', 'price'].includes(it.kind) ? g?.items[0].label === it.label : g?.items[0].key === it.key;
    if (!same || g.tier !== 4) other.push(it.key);
  }
  assert.deepEqual(other, []);
  // an exact code or name leads the whole list, before larger things that hold the word; "MR" is the tanker class, not the short code of Mauritania
  for (const [q, key] of [
    ['C14', 'route:C14'], ['Kumba Iron Ore', 'company:kumba-iron-ore'], ['Panama Canal', 'chokepoint:panama'], ['tin', 'commodity:tin'], ['jpn', 'country:JPN'], ['MR', 'vessel:mr'],
  ]) assert.equal(first(q).key, key, q);
});

test('a country and a cargo typed together give the pair of their pages, whatever links or asks; a linking word is not the code of a country', () => {
  const pair = (q) => { const p = atlas.lib.countryAndCommodity(q, items); return p && [p.country.key, p.commodity.key].join(' '); };
  for (const [q, c, k] of [
    ['japan crude', 'JPN', 'crude-oil'], ['soy brazil', 'BRA', 'soybeans'], ['wheat exports from russia', 'RUS', 'wheat'], ['exportations de blé de la Russie', 'RUS', 'wheat'],
    ["cacao de Côte d'Ivoire", 'CIV', 'cocoa'], ['trinidad and tobago ammonia', 'TTO', 'urea'], ['coal in', 'IND', 'thermal-coal'],
  ]) assert.equal(pair(q), `country:${c} commodity:${k}`, q);
  for (const q of ['exportations de blé', 'producteurs de cuivre', "le marché de l'acier", 'trade in coal', 'exports in wheat', 'largest exporters of coal', 'wheat', 'japan']) assert.equal(pair(q), null, q);
});

test('a price: the series of the largest trade first, the current ones before those of a year, a spread or a ratio of two series after both', () => {
  const metas = json('prices/index.json');
  for (const [q, k] of [
    ['wheat price', 'wheat'], ['coal price', 'thermal-coal'], ['iron ore price', 'iron-ore'], ['prix du blé', 'wheat'], ['oil price', 'crude-oil'],
    ['wheat', 'wheat'], ['coal', 'thermal-coal'], ['iron ore', 'iron-ore'], ['gas', 'natural-gas'],
  ]) {
    const l = group(q, 'price').items.map(idOf);
    const meta = metas.find((m) => m.id === l[0]);
    assert.equal(meta?.k, k, `${q}: ${l[0]}`);
    assert.notEqual(meta.freq, 'A', q);
    const spread = l.findIndex((id) => id.startsWith('spread:'));
    assert.ok(spread < 0 || l.slice(spread).every((id) => id.startsWith('spread:')), `${q}: ${l}`);
  }
  assert.equal(first('copper price').key, 'price:copper-m');
});

test('no result prints a tonnage: a figure would need its source and its year beside it', () => {
  for (const it of items) for (const s of [it.label, it.sub, it.badge ?? '']) assert.doesNotMatch(s, /\d[\d.,\s]*(Mt|kt|Mtpa|million tonnes|tonnes)\b/i, `${it.key}: ${s}`);
  assert.ok(items.filter((i) => i.kind === 'lane').every((i) => i.sub === ''));
});

test('the lanes are a kind of the list, the largest first with nothing typed, and each opens its page', () => {
  const kind = atlas.lib.counts(items).find((k) => k.kind === 'lane');
  assert.equal(kind.n, lanes.length);
  const all = ask('', 'lane').groups[0].items;
  assert.equal(all.length, lanes.length);
  for (let i = 1; i < all.length; i++) assert.ok(all[i - 1].mt >= all[i].mt);
  all[0].open();
  assert.deepEqual(atlas.lib.selection.value, { kind: 'lane', id: idOf(all[0]) });
  // a linking word between two countries is the direction of the lane
  assert.match(labels('china to australia', 'lane')[0], /, China to Australia$/);
  assert.match(labels('australia to china', 'lane')[0], /, Australia to China$/);
});

test('the name of a kind of the list finds its results, in the singular and in the plural, letter by letter', () => {
  const n = new Map(atlas.lib.counts(items).map((k) => [k.kind, k.n]));
  for (const { kind, label, one } of atlas.lib.KINDS) {
    for (const q of [label, one, label.toLowerCase()]) {
      const r = ask(q);
      assert.equal(r.none, null, q);
      assert.equal(r.groups.find((g) => g.kind === kind)?.total, n.get(kind), q);
    }
    for (let i = 1; i < label.length; i++) assert.equal(ask(label.slice(0, i)).none, null, label.slice(0, i));
  }
  // beside a cargo: its lanes, its companies, its assets of a type
  assert.equal(group('coal lanes', 'lane').total, group('coal', 'lane').total);
  assert.equal(group('coal companies', 'company').total, group('coal', 'company').total);
  const refineries = json('infrastructure/refineries.geojson').features.map((f) => f.properties.name);
  assert.ok(labels('oil refineries', 'infra').length && labels('oil refineries', 'infra').every((l) => refineries.includes(l)));
  // two letters are not on their way to every lane
  assert.ok(group('la', 'lane').total < n.get('lane') / 10);
});

test('without the file that the build makes the search works by the English names: no lanes, the kinds in their own order', async () => {
  const bare = await site({ [SEARCH_FILE]: null });
  assert.equal(bare.items.filter((i) => i.kind === 'lane').length, 0);
  assert.equal(bare.items.length, items.length - lanes.length);
  assert.equal(bare.first('iron ore').key, 'commodity:iron-ore');
  assert.equal(bare.first('Morocco').key, 'country:MAR');
  assert.equal(bare.first('gasoil').key, 'commodity:refined-products');
  for (const q of ['zzzzzz', 'petcoke']) assert.equal(bare.ask(q).none, `“${q}”`);
  // "blé" has a page: the line then says that a part of the index is missing, not that the atlas has no page
  assert.deepEqual([bare.lib.partial, atlas.lib.partial], [true, false]);
  assert.match(fs.readFileSync(path.join(web, 'src/components/Search.tsx'), 'utf8'), /lib\?\.partial\s+\? `Nothing matches \$\{none\}: a part of the search index did not load\.`/);
});

test('the script of the site does not carry the tables of words: they come with the file', () => {
  const script = fs.readFileSync(out, 'utf8');
  assert.ok(script.includes('ivory coast'), 'the names in search.ts are there');
  for (const w of ['Arabie saoudite', 'minerai de fer', 'cement clinker', 'Anvers']) {
    assert.ok(!script.includes(w), w);
    assert.ok(searchText.includes(w), w);
  }
});

// ---------------------------------------------------------------- the French names

test('the French words of the trade find the English page, with and without accents', () => {
  for (const [q, key] of [
    ['minerai de fer', 'commodity:iron-ore'], ['charbon', 'commodity:thermal-coal'], ['charbon à coke', 'commodity:met-coal'], ['blé', 'commodity:wheat'],
    ['pétrole brut', 'commodity:crude-oil'], ['gaz naturel liquéfié', 'commodity:lng'], ['GNL', 'commodity:lng'], ['cuivre', 'commodity:copper'], ['maïs', 'commodity:corn'],
    ['Maroc', 'country:MAR'], ['Allemagne', 'country:DEU'], ["Côte d'Ivoire", 'country:CIV'], ['États-Unis', 'country:USA'],
    ["détroit d'Ormuz", 'chokepoint:hormuz'], ['Ormuz', 'chokepoint:hormuz'], ['canal de Suez', 'chokepoint:suez'], ['superpétrolier', 'vessel:vlcc'],
  ]) for (const t of [q, plain(q), q.toUpperCase(), plain(q).toLowerCase()]) assert.equal(first(t)?.key, key, t);
  // a kind of ship finds its classes and no other
  const classes = json('freight/vessel-classes.json');
  for (const [segment, w] of Object.entries(SHIP_WORDS)) for (const q of [w.en, w.fr, w.whole].flatMap(names)) {
    const r = ask(q, 'vessel');
    assert.deepEqual([r.none, ask(q).groups[0].kind], [null, 'vessel'], q);
    assert.deepEqual(r.groups[0].items.map(idOf).filter((id) => classes.find((v) => v.id === id).segment !== segment), [], q);
  }
  // cargo and countries in one text
  assert.equal(first('charbon australie japon').label, 'Coal, Australia to Japan');
});

test('the name of a kind of ship finds its classes before an owner that is called by it ("Safe Bulkers", "Star Bulk Carriers")', async () => {
  const shipping = json('freight/shipping-companies.json');
  const words = Object.values(SHIP_WORDS).flatMap((w) => [...names(w.en).flatMap((n) => [n, `${n}s`]), ...names(w.whole)]);
  const owners = words.map((w) => ({ name: `Safe ${w}`, hq: 'GBR', role: 'shipowner', own: 'listed', s: 'wikipedia', url: 'https://en.wikipedia.org/wiki/Bulk_carrier', read: '2026-12' }));
  const s = await site({ 'freight/shipping-companies.json': { ...shipping, 'dry-bulk': [...shipping['dry-bulk'], ...owners] } });
  for (const w of words) {
    assert.ok(s.group(w, 'company').total, w);
    assert.equal(s.ask(w).groups[0].kind, 'vessel', w);
  }
});

test('every French name of the tables finds its page first, or is shared by several pages that all come first', () => {
  const tables = [['commodity', FRENCH_COMMODITY], ['country', FRENCH_COUNTRY], ['chokepoint', FRENCH_PASSAGE], ['vessel', FRENCH_VESSEL]];
  let n = 0;
  for (const [kind, table] of tables) {
    for (const [id, text] of Object.entries(table)) {
      for (const w of names(text)) {
        n++;
        const l = atlas.lib.matchKind(atlas.lib.tokens(w), items, kind);
        const sharing = Object.values(table).filter((t) => names(t).some((x) => plain(x).toLowerCase() === plain(w).toLowerCase())).length;
        assert.ok(l.slice(0, sharing).some((m) => m.item.key === `${kind}:${id}`), `${w}: ${l.slice(0, 4).map((m) => m.item.key)}`);
        assert.equal(ask(w).groups[0].kind, kind, w);
      }
    }
  }
  assert.ok(n > 300, `${n} names`);
});

test('the adjective of a country finds the country and its lanes, in English and in French, and a port is found by its other names', () => {
  for (const [c, words] of Object.entries(ADJECTIVE)) for (const w of words.flatMap(names)) {
    assert.equal(first(w)?.key, `country:${c}`, w);
    assert.equal(ask(w).none, null, w);
  }
  for (const [q, same] of [
    ['australian coal', 'australia coal'], ['chinese steel', 'china steel'], ['Norwegian gas', 'norway gas'],
    ['blé russe', 'russia wheat'], ['charbon australien', 'australia coal'], ['bauxite guinéenne', 'guinea bauxite'], ['acier chinois', 'china steel'],
  ]) {
    assert.equal(ask(q).none, null, q);
    assert.ok(labels(q, 'lane').length, q);
    assert.deepEqual([...labels(q, 'lane')].sort(), [...labels(same, 'lane')].sort(), q);
  }
  for (const [port, words] of Object.entries(PORT_NAMES)) for (const w of names(words)) {
    const r = ask(w);
    assert.equal(r.none, null, w);
    assert.ok(r.groups[0].items.some((i) => i.label.includes(port)), `${w}: ${r.groups[0].items.map((i) => i.label)}`);
  }
});

test('the results are printed in English', () => {
  const french = new Set([FRENCH_COMMODITY, FRENCH_COUNTRY, FRENCH_PASSAGE].flatMap((t) => Object.values(t)).flatMap(names));
  const english = new Set([...json('commodities/index.json'), ...json('countries/index.json'), ...json('freight/chokepoints.json')].map((x) => x.name));
  for (const it of items) if (['commodity', 'country', 'chokepoint', 'lane'].includes(it.kind)) assert.ok(english.has(it.label) || !french.has(it.label), it.label);
});

// ---------------------------------------------------------------- the words of the trade

test('the everyday name of a cargo, a ship or a price finds the page or the series that holds it', () => {
  for (const [key, words] of Object.entries({
    'commodity:steel': 'rebar, HRC, billets, steel plate, steel pipes, stainless steel, steel mills, steelmaking, sidérurgie, billettes, rond à béton, fil machine',
    'commodity:iron-ore': 'iron ore pellets, sinter feed, iron ores',
    'commodity:copper': 'copper ore, copper cathode, concentré de cuivre',
    'commodity:nickel': 'nickel ore, NPI, minerai de nickel',
    'commodity:zinc': 'zinc ore, refined zinc',
    'commodity:manganese': 'manganese ore',
    'commodity:ferrous-scrap': 'scrap, HMS 1&2, ferraille',
    'commodity:met-coal': 'coking coal, coke',
    'commodity:sugar': 'raw sugar, white sugar, sucre brut',
    'commodity:cotton': 'raw cotton, coton brut',
    'commodity:cocoa': 'cocoa beans, fèves de cacao',
    'commodity:coffee': 'coffee beans, arabica, green coffee, café vert',
    'commodity:palm-oil': 'crude palm oil, CPO, huile de palme brute',
    'commodity:refined-products': 'diesel, jet fuel, naphtha, gas oil, ULSD, lubricants, lubrifiants, base oils, huiles de base',
    'commodity:urea': 'ammonia, UAN',
    'commodity:corn': 'maize, DDGS',
    'vessel:supramax': 'handymax',
    'vessel:vlcc': 'very large crude carrier',
    'vessel:vloc': 'very large ore carrier',
    'price:idx-timber-m': 'wood, logs, lumber',
    'price:fish-meal-m': 'fishmeal',
  }))
    for (const w of names(words)) {
      const r = ask(w);
      assert.equal(r.none, null, w);
      assert.equal(r.groups[0].items[0].key, key, w);
    }
});

test('a region of the freight routes is found by the short names that charterers use, in French, and in one word or two', () => {
  const routes = json('freight/routes.json');
  for (const [region, w] of Object.entries(ROUTE_REGION)) {
    const there = routes.filter((r) => [r.from.region, r.to.region].some((x) => x.includes(region))).map((r) => `route:${r.id}`);
    for (const q of [...names(w.en), ...names(w.fr)]) {
      assert.equal(ask(q).none, null, q);
      const found = atlas.lib.matchKind(atlas.lib.tokens(q), items, 'route').map((m) => m.item.key);
      assert.deepEqual(there.filter((k) => !found.includes(k)), [], q);
      // a name of several words stands before its words apart: "Amérique du Sud" is not the United States and South Korea
      if (/[ -]/.test(q)) assert.ok(there.includes(found[0]), `${q}: ${found[0]}`);
    }
  }
  for (const [one, two] of [['southeast asia', 'South-East Asia'], ['northwest europe', 'North-West Europe']]) {
    assert.equal(ask(one).none, null);
    assert.deepEqual(ask(one), ask(two));
  }
  // what the site prints on such a route, and the group of the series made of two others in the price drawer
  assert.equal(group('benchmark routes', 'route').total, routes.filter((r) => r.benchmark).length);
  const spreads = items.filter((i) => i.key.startsWith('price:spread:')).length;
  for (const q of ['spread', 'spreads']) assert.equal(group(q, 'price').total, spreads, q);
  assert.match(labels('brent wti spread', 'price')[0], /^Brent minus WTI/);
});

test('a region of the country list is found by its other names, in English and in French, and its words are not those of the two countries of a lane', () => {
  const called = json('countries/index.json').map((c) => [`country:${c.c}`, [c.region ?? '', ...(c.region ?? '').split(' ')].flatMap((r) => names(FRENCH_REGION[r]))]);
  for (const q of new Set(Object.values(FRENCH_REGION).flatMap(names))) {
    const there = called.filter(([, regions]) => regions.includes(q)).map(([key]) => key);
    const found = atlas.lib.matchKind(atlas.lib.tokens(q), items, 'country').map((m) => m.item.key);
    assert.ok(there.length && there.every((k) => found.includes(k)), q);
    assert.equal(ask(q).none, null, q);
    // a name of several words: the countries of the region first, and no lane
    if (!/[ -]/.test(q)) continue;
    assert.deepEqual(found.slice(0, there.length).sort(), there.sort(), q);
    for (const t of [q, `soybeans ${q}`]) assert.equal(group(t, 'lane'), undefined, t);
  }
  for (const region of Object.keys(FRENCH_REGION).filter((r) => r.includes(' '))) assert.equal(group(region, 'lane'), undefined, region);
  assert.equal(first('Amérique du Sud').key, 'country:BRA');
  // the names of countries that are close to those of a region keep their lanes
  for (const q of ['south africa', 'Afrique du Sud', 'south korea', 'coal south africa']) assert.ok(group(q, 'lane').total > 0, q);
});

test('the marine fuels go to the page of the oil products, whose line says what it holds', () => {
  const page = `commodity:${MARINE_FUEL.page}`;
  for (const q of ['bunkers', 'bunker fuel', 'VLSFO', 'HSFO', 'MGO', 'soutes']) {
    const r = ask(q);
    assert.equal(r.none, null, q);
    assert.equal(r.groups[0].items[0].key, page, q);
    assert.ok(r.groups[0].items[0].sub.endsWith(MARINE_FUEL.why), `${q}: ${r.groups[0].items[0].sub}`);
  }
  // the page under another name keeps its own line
  assert.ok(!group('diesel', 'commodity').items.find((i) => i.key === page).sub.includes(MARINE_FUEL.why));
});

test('a word of the trade with no page: the line names it, the nearest pages follow with their reason, and no page is given for it', () => {
  for (const w of NO_PAGE) {
    const near = Object.entries(w.near ?? {});
    for (const t of [...names(w.en), ...names(w.fr)]) {
      const named = items.filter((i) => ['commodity', 'vessel', 'price'].includes(i.kind) && [...i.d.n, ...i.d.c, ...i.d.f].includes(atlas.lib.tokens(t).join(' ')));
      assert.deepEqual(named.map((i) => i.key), [], `${t} is the name of a page`);
      for (const q of new Set([t, plain(t), t.toUpperCase()])) {
        const r = ask(q);
        assert.equal(r.none, names(w.fr).includes(t) ? names(w.en)[0] : t, q);
        if (near.length) {
          assert.equal(r.groups[0].kind, 'near', q);
          assert.equal(r.groups[0].label, near.length > 1 ? 'Nearest pages' : 'Nearest page');
          assert.deepEqual(r.groups[0].items.map((i) => [i.key, i.sub.toLowerCase()]), near.map(([k, why]) => [k, why.toLowerCase()]), q);
        } else assert.ok(r.groups.every((g) => g.kind !== 'near'), q);
      }
    }
  }
  assert.equal(ask('petcoke').none, 'petcoke');
  assert.equal(ask('cement').none, 'cement');
  // on the way to the word, and with a country beside it: the results are those of the country
  assert.equal(ask('petc').none, 'petcoke');
  const r = ask('petcoke india');
  assert.equal(r.none, 'petcoke');
  assert.deepEqual(r.groups.slice(0, 2).map((g) => g.items[0].key), [ask('petcoke').groups[0].items[0].key, 'country:IND']);
});

test('any other word without a result gets the same line, and the words that do find something keep their results', () => {
  for (const q of ['zzzzzz', 'xqwv qqq', '日本語', '?']) assert.deepEqual(ask(q), { groups: [], none: `“${q}”` });
  const r = ask('Australia zzzzzz');
  assert.equal(r.none, '“zzzzzz”');
  assert.equal(r.groups[0].items[0].key, 'country:AUS');
  // nothing typed says nothing, and a list of one kind has its own message (components/Search.tsx)
  assert.deepEqual(ask('  '), { groups: [], none: null });
  assert.deepEqual(ask('zzzzzz', 'route'), { groups: [], none: null });
  const page = fs.readFileSync(path.join(web, 'src/components/Search.tsx'), 'utf8');
  assert.ok(page.includes('`No page for ${none} in the atlas.`'));
  assert.ok(page.includes('<div class="sr-msg">{message}</div>') && page.includes("const status = [message, found].filter(Boolean).join(' ');"), 'the line is on the screen and in the text read aloud');
});

test('a question on a cargo or a country finds its pages and its lanes; the line names the words that nothing holds, and the results are those of the others', () => {
  const answer = (q) => { const r = ask(q); return [r.none, r.groups[0]?.kind ?? null, r.groups[0]?.items[0].key ?? null]; };
  // the exports, the trade, the production: on the page of every cargo and country, whatever other result has the word ("Metallurgical coal, US export unit value")
  assert.deepEqual(answer('iron ore exports australia'), [null, 'lane', first('iron ore australia').key]);
  const russian = lanes.filter((l) => l.g === 'wheat' && [l.o, l.d].includes('RUS')).sort((a, b) => b.mt - a.mt)[0];
  assert.deepEqual(answer('wheat exports russia'), [null, 'lane', `lane:${russian.id}`]);
  for (const q of ['coal', 'coal exports', 'coal trade', 'largest coal exporters', 'world coal trade', 'exportations de charbon', 'coal production', 'coal stocks']) assert.deepEqual(answer(q), [null, 'commodity', 'commodity:thermal-coal'], q);
  assert.deepEqual(answer('lng trade'), [null, 'commodity', 'commodity:lng']);
  assert.deepEqual(answer('wheat ending stocks'), [null, 'commodity', 'commodity:wheat']);
  assert.deepEqual(answer('Suez canal traffic'), [null, 'chokepoint', 'chokepoint:suez']);
  // a name that holds such a word is still found first
  assert.match(ask('trade war').groups[0].items[0].label, /trade war/i);
  assert.equal(ask('china grain reserves').groups[0].items[0].key, first('sinograin').key);
  // a word that nothing holds, a wrong letter, words that no result holds together, a price with no series
  assert.deepEqual(answer('steel zzzzzz'), ['“zzzzzz”', 'commodity', 'commodity:steel']);
  assert.deepEqual(answer('strait of hormus'), ['“hormus”', 'chokepoint', 'chokepoint:hormuz']);
  assert.deepEqual(answer('VLSFO price'), ['“VLSFO price”', 'commodity', `commodity:${MARINE_FUEL.page}`]);
  assert.equal(ask('copper scrap').none, '“copper scrap”');
  assert.deepEqual(ask('copper scrap').groups[0].items.map((i) => i.key).sort(), ['commodity:copper', 'commodity:ferrous-scrap']);
  // the price of a cargo with no page is no other result
  assert.deepEqual(ask('cement price'), { groups: [], none: 'cement' });
  assert.deepEqual(ask('petcoke price').groups.map((g) => g.kind), ['near']);
  // nor is a port of both coke and crude oil
  assert.deepEqual(ask('coke de pétrole').groups.map((g) => g.kind), ['near']);
  // nothing is said of a text that is on its way to a name of the atlas, whatever the letters of its last word
  const begun = new Set(items.filter((it) => ['commodity', 'country', 'chokepoint', 'vessel'].includes(it.kind)).flatMap((it) => [...it.label].map((_, i) => it.label.slice(0, i + 1))));
  assert.deepEqual([...begun].filter((t) => /(^|\W)\w{1,3}$/.test(t) && ask(t).none), []);
  const french = [FRENCH_COMMODITY, FRENCH_COUNTRY, FRENCH_PASSAGE, FRENCH_VESSEL].flatMap((t) => Object.values(t).flatMap(names));
  assert.deepEqual([...new Set(french.flatMap((w) => [1, 2, 3].map((n) => w.slice(0, n))))].filter((t) => ask(t).none), []);
});

test('"Show all": the whole list of a kind holds as many results as the short one says, in the same order, under the same line', () => {
  let lists = 0;
  for (const q of ['china', 'coal', 'vraquier', 'port', 'price', 'petcoke india', 'cement prices turkey', 'iron ore exports australia', 'steel zzzzzz', 'hormus', 'VLSFO prices rotterdam', 'strait hormuz trade', 'copper scrap', 'trade', 'coal fro']) {
    const short = ask(q);
    for (const g of short.groups) {
      if (g.kind === 'near') continue;
      const long = ask(q, g.kind);
      lists++;
      assert.equal(long.none, short.none, `${q}, ${g.kind}`);
      assert.equal(long.groups[0]?.items.length, g.total, `${q}, ${g.kind}`);
      assert.deepEqual(long.groups[0].items.slice(0, g.items.length).map((i) => i.key), g.items.map((i) => i.key), `${q}, ${g.kind}`);
    }
  }
  assert.ok(lists > 50, `${lists} lists`);
});

// ---------------------------------------------------------------- the shipping companies

/** The first letters of a name, as the trade shortens it: "Simpson Spence Young" is SSY. */
const initials = (name) => plain(name).replace(/\([^)]*\)/g, ' ').split(/\s+/).filter((w) => /^[a-z0-9]/i.test(w) && !/^(and|of|the)$/i.test(w)).map((w) => w[0]).join('');
/** The rows of the shipping block of a vessel class page once its files are there: the slug of each company, and whether it is the one the link names. */
async function rowsOf(lib, vesselId) {
  const v = (await lib.loadVesselClasses()).find((x) => x.id === vesselId);
  const root = new El('main');
  lib.render(lib.h(lib.ShippingCompaniesBlock, { v }), root);
  for (let i = 0; i < 100 && !root.all().some((e) => e.attrs['data-co']); i++) await new Promise((r) => setTimeout(r, 5));
  const rows = root.all().filter((e) => e.attrs['data-co']).map((e) => ({ co: e.attrs['data-co'], hit: / co-hit\b/.test(e.attrs.class ?? ''), text: e.text }));
  lib.render(null, root);
  return rows;
}
/** Opens the company found for a text and says why its page does not show it; '' when it does. */
async function fault(s, c, q) {
  const { lib } = s;
  const it = s.group(q, 'company')?.items[0];
  if (it?.label !== c.name) return `"${q}" finds ${it?.label ?? 'no company'}, not ${c.name}`;
  lib.selection.value = null;
  it.open();
  const sel = lib.selection.value;
  if (lib.companyFilter.value !== lib.companySlug(c.name)) return `${c.name}: the page is not opened on its row`;
  if (sel?.kind === 'vessel') {
    const row = (await rowsOf(lib, sel.id)).find((r) => r.co === lib.companySlug(c.name));
    return row?.hit && row.text.includes(c.name) ? '' : `${c.name}: not on the page of ${sel.id}`;
  }
  if (sel?.kind === 'commodity') return Object.values(json('commodities/companies.json')[sel.id] ?? {}).flat().some((x) => x.name === c.name) ? '' : `${c.name}: not on the page of ${sel.id}`;
  // the page of a country lists the companies with their head office there
  return sel?.kind === 'country' && sel.id === c.hq ? '' : `${c.name}: opens ${JSON.stringify(sel)}`;
}

const shipping = json('freight/shipping-companies.json');

test('every shipping company of the file is found by its name and opens a page that shows it', async () => {
  for (const c of Object.values(shipping).flat()) assert.equal(await fault(atlas, c, c.name), '');
});

test('the panel is scrolled to the row of the company, not the screen around it', () => {
  const src = fs.readFileSync(path.join(web, 'src/components/Companies.tsx'), 'utf8').replace(/\/\/.*/g, '');
  // scrollIntoView moves every box around the row: the top bar left the screen, and the bottom of it stayed empty
  assert.doesNotMatch(src, /scrollIntoView/);
  assert.match(src, /const panel = row\?\.closest\('\.panel-scroll'\);/);
});

/** The short names of a company: what is in brackets (but for a word of the trade), a word in capitals, the name without "Group", the first letters of a name of three words or more. */
const shortNames = (name) => [...nameForms(name).filter((n) => n !== name && !/^(shipping|company)$/i.test(n)), ...(name.match(/\b[A-Z]{3,}\b/g) ?? []), ...(initials(name).length > 2 ? [initials(name)] : [])];

test('any shipbroker of the file is found by its name and its short name, and the page that opens shows it', async () => {
  for (const c of shipping.brokers) for (const q of [c.name, ...shortNames(c.name)]) assert.equal(await fault(atlas, c, q), '');
});

test('SSY and BRS: found when the file has them, and said to have no page when it does not', () => {
  for (const q of ['SSY', 'BRS']) {
    const listed = Object.values(shipping).flat().find((c) => shortNames(c.name).includes(q));
    if (listed) assert.equal(first(q)?.label, listed.name, q);
    else assert.equal(ask(q).none, `“${q}”`);
  }
});

test('a broker added to the file is found by its short name, however its name is written there', async () => {
  const entry = { hq: 'GBR', role: 'shipbroker', own: 'private', s: 'wikipedia', url: 'https://en.wikipedia.org/wiki/Shipbroking', read: '2026-12' };
  // the file may have the same company already, under another form of its name: the made one stands in its place
  const same = (a, b) => [a, ...shortNames(a)].some((n) => [b, ...shortNames(b)].includes(n));
  const add = async (list, made) => site({
    'freight/shipping-companies.json': Object.fromEntries(Object.entries(shipping).map(([k, l]) => [k, [...l.filter((c) => !made.some((m) => same(m.name, c.name))), ...(k === list ? made : [])]])),
  });
  for (const [ssy, brs] of [
    ['SSY', 'BRS'],
    ['Simpson Spence Young (SSY)', 'BRS (Barry Rogliano Salles)'],
    ['SSY (Simpson, Spence & Young)', 'BRS Shipbrokers'],
    ['Simpson Spence Young', 'Barry Rogliano Salles'],
  ]) {
    const made = [ssy, brs].map((name) => ({ ...entry, name }));
    const s = await add('brokers', made);
    for (const [q, c] of [['SSY', made[0]], ['ssy', made[0]], ['BRS', made[1]], ['brs', made[1]], [ssy, made[0]], [brs, made[1]]]) {
      assert.equal(s.first(q)?.label, c.name, q);
      assert.equal(await fault(s, c, q), '');
    }
  }
  // a bracket that only says the trade is no short name: "shipping" is as much a word of the other names, and the largest of them comes first
  const bracket = { ...entry, name: 'Example (Shipping)' };
  const s = await add('brokers', [bracket]);
  for (const q of ['Example', 'example shipping', 'Example (Shipping)']) assert.equal(await fault(s, bracket, q), '', q);
  assert.notEqual(s.first('shipping').label, bracket.name);
  // what the trade calls them, in one word
  for (const q of ['broker', 'brokers', 'shipbrokers', 'courtiers maritimes']) {
    const r = s.ask(q);
    assert.deepEqual([r.none, r.groups[0].kind, r.groups[0].total], [null, 'company', shipping.brokers.length + 1], q);
  }
  // the owners and the charterers too, whether or not the file names their classes
  for (const [list, more] of [['dry-bulk', {}], ['dry-bulk', { classes: ['handysize'] }], ['charterers', {}], ['charterers', { classes: ['panamax'] }]]) {
    const c = { ...entry, role: 'charterer', name: 'Example Ocean Transport', ...more };
    const s = await add(list, [c]);
    for (const q of [c.name, 'EOT']) assert.equal(await fault(s, c, q), '', list);
  }
});
