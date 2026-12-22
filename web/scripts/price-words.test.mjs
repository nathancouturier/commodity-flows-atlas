/**
 * The words that say what a price is (src/lib/priceWords.ts): `node web/scripts/price-words.test.mjs`.
 * A series has a `kind` when it is not a quote: a unit value (an import or export value over a quantity) or a price index. For every series
 * WITHOUT a kind the words must be the ones the site printed before the module existed, so those words are written below from the old code
 * (an oracle) and compared with the module for every series of the index and every figure of figures.json: nothing else on the site moved.
 * For a series WITH a kind the words are the table of the design, and the nature words are said once in a tile. The series, their kinds and
 * their names are read from data/prices; no figure and no id of a series is typed here.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { fetchedSentence, lateLine, lateTitle, priceWords } from '../src/lib/priceWords.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const json = (rel) => JSON.parse(read(rel));
const index = json('../../data/prices/index.json');
const figures = json('../../data/prices/figures.json');
/** the series of the index that are not quotes, and the ones that are */
const kinded = index.filter((m) => m.kind);
const plain = index.filter((m) => !m.kind);

/** The words of the site before the module: typed in PriceFigure.tsx, annualWord (prices.ts) and monthlyWord (PriceDrawer.tsx). */
const old = {
  annual: (m) => (m.id === 'iron-ore-contract-a' ? 'annual contract price' : 'annual average'),
  monthly: (m) => (m.unit.startsWith('index') || /deviation/i.test(m.unit) ? 'monthly value' : 'monthly average'),
  lead: (m, closed) => (m.freq === 'A' ? 'Annual average' : closed ? 'Last price' : 'Latest price'),
  source: (m) => (m.freq === 'D' ? 'daily spot' : m.freq === 'A' ? 'calendar-year average' : 'monthly average'),
  tip: (m) => (m.freq === 'D' ? 'daily spot' : m.freq === 'A' ? old.annual(m) : 'monthly average'),
};

/** The table for a series with a kind (frequency of the series, then the words). The unit-value and index rows come from the design. */
const table = {
  'unit-value': {
    A: { lead: 'Annual value', tip: 'annual unit value', annual: 'annual unit value', nature: ['unit value', 'not a market price'] },
    M: { lead: 'Latest value', tip: 'monthly unit value', monthly: 'monthly unit value', nature: ['unit value', 'not a market price'] },
  },
  index: {
    A: { lead: 'Annual value', tip: 'annual value', annual: 'annual value', nature: ['price index', 'not a price in dollars'] },
    M: { lead: 'Latest value', tip: 'monthly value', monthly: 'monthly value', nature: ['price index', 'not a price in dollars'] },
  },
};
/** the nature words of a source line: the whole phrase, or what is left of it when the name already says the first part */
const natureLine = (kind, freq, name) => {
  const [first, rest] = table[kind][freq].nature;
  return name && name.toLowerCase().includes(first) ? rest : `${first}, ${rest}`;
};
/** the label of a key figure, composed as PriceFigure.tsx composes it from the words */
const label = (w, m, when) => `${m.freq === 'A' ? `${w.lead} ${when}` : w.lead} · ${m.freq === 'A' ? m.name.replace(/,? annual average$/, '') : m.name}`;
const count = (text, phrase) => text.toLowerCase().split(phrase).length - 1;

test('the index holds series of every case the module tells apart', () => {
  assert.ok(plain.some((m) => m.freq === 'D'), 'a daily quote');
  assert.ok(plain.some((m) => m.freq === 'M'), 'a monthly series');
  assert.ok(plain.some((m) => m.freq === 'A'), 'an annual series');
  assert.ok(plain.some((m) => m.id === 'iron-ore-contract-a'), 'the iron ore contract series');
  assert.ok(plain.some((m) => m.unit.startsWith('index')), 'an index with no kind');
  assert.ok(plain.some((m) => /deviation/i.test(m.unit)), 'a deviation with no kind');
  assert.ok(plain.some((m) => m.closed), 'a closed series');
  assert.ok(kinded.some((m) => m.kind === 'unit-value'), 'a unit value');
});

test('for every series of the index without a kind, the words are the old ones', () => {
  for (const m of plain) {
    for (const closed of [false, true]) {
      const w = priceWords(m, { name: m.name, closed });
      const at = `${m.id}${closed ? ' (closed)' : ''}`;
      assert.equal(w.annual, old.annual(m), `${at} annual`);
      assert.equal(w.monthly, old.monthly(m), `${at} monthly`);
      assert.equal(w.lead, old.lead(m, closed), `${at} lead`);
      assert.equal(w.source, old.source(m), `${at} source`);
      assert.equal(w.tip, old.tip(m), `${at} tip`);
    }
    // the name does not change a quote's words
    assert.deepEqual(priceWords(m), priceWords(m, { name: m.name }), m.id);
  }
});

test('a World Bank index and a deviation keep their old words: "monthly value" in the drawer, "monthly average" on a key figure', () => {
  const indices = plain.filter((m) => m.unit.startsWith('index') || /deviation/i.test(m.unit));
  assert.ok(indices.length > 0);
  for (const m of indices) {
    const w = priceWords(m, { name: m.name });
    assert.equal(w.monthly, 'monthly value', m.id);
    if (m.freq === 'M') assert.equal(w.source, 'monthly average', `${m.id}: the key figure said so before`);
  }
});

test('for every figure of figures.json without a kind, the words are the old ones; the commodity pages read them', () => {
  const list = Object.values(figures);
  assert.ok(list.length > 0);
  assert.ok(list.some((m) => !m.kind), 'figures without a kind');
  for (const m of list.filter((x) => !x.kind)) {
    const w = priceWords(m, { name: m.name, closed: !!m.closed });
    assert.equal(w.lead, old.lead(m, !!m.closed), m.id);
    assert.equal(w.source, old.source(m), m.id);
    assert.equal(w.tip, old.tip(m), m.id);
  }
});

test('for every series with a kind, the words are the table', () => {
  for (const m of kinded) {
    const t = table[m.kind][m.freq];
    assert.ok(t, `${m.id}: the table holds ${m.kind} at ${m.freq}`);
    const w = priceWords(m, { name: m.name });
    assert.equal(w.lead, t.lead, `${m.id} lead`);
    assert.equal(w.source, natureLine(m.kind, m.freq, m.name), `${m.id} source`);
    assert.equal(w.tip, t.tip, `${m.id} tip`);
    if (m.freq === 'A') assert.equal(w.annual, t.annual, `${m.id} annual`);
    else assert.equal(w.monthly, t.monthly, `${m.id} monthly`);
    // a series that is not a quote is not an average, in any word
    for (const [part, text] of Object.entries(w)) assert.doesNotMatch(text, /average/i, `${m.id} ${part}: ${text}`);
  }
});

test('made metas of each case give the table\'s strings, the nature words once', () => {
  const made = (kind, freq, name) => ({ id: 'made', freq, unit: kind === 'index' ? 'index (1982 = 100)' : 'USD/t', kind, name });
  // an annual unit value whose name does not say it: the source line says it all
  let m = made('unit-value', 'A', 'Annual export figure of a mineral');
  let w = priceWords(m, { name: m.name });
  assert.deepEqual(w, { annual: 'annual unit value', monthly: 'monthly unit value', lead: 'Annual value', source: 'unit value, not a market price', tip: 'annual unit value' });
  assert.equal(label(w, m, '2025'), 'Annual value 2025 · Annual export figure of a mineral');
  // the metallurgical coal series, whose name says it (the EIA titles it an export price: the title is in its basis)
  m = made('unit-value', 'A', 'Metallurgical coal, US export unit value');
  w = priceWords(m, { name: m.name });
  assert.equal(w.source, 'not a market price');
  assert.equal(label(w, m, '2025'), 'Annual value 2025 · Metallurgical coal, US export unit value');
  assert.equal(count(`${label(w, m, '2025')} ${w.source}`, 'unit value'), 1, 'unit value is said once in the tile');
  // an annual unit value whose name already says it: the source line carries the rest
  m = made('unit-value', 'A', 'Bauxite, US import unit value, annual average');
  w = priceWords(m, { name: m.name });
  assert.equal(w.source, 'not a market price');
  assert.equal(label(w, m, '2025'), 'Annual value 2025 · Bauxite, US import unit value');
  assert.equal(count(`${label(w, m, '2025')} ${w.source}`, 'unit value'), 1, 'unit value is said once in the tile');
  // with no name given the whole phrase is said
  assert.equal(priceWords(m).source, 'unit value, not a market price');
  // a monthly index
  m = made('index', 'M', 'Steel mill products, producer price index');
  w = priceWords(m, { name: m.name });
  assert.deepEqual(w, { annual: 'annual value', monthly: 'monthly value', lead: 'Latest value', source: 'not a price in dollars', tip: 'monthly value' });
  assert.equal(label(w, m), 'Latest value · Steel mill products, producer price index');
  assert.equal(count(`${label(w, m)} ${w.source}`, 'price index'), 1, 'price index is said once in the tile');
  // a monthly index whose name does not say it
  m = made('index', 'M', 'Steel mill products, producer prices');
  assert.equal(priceWords(m, { name: m.name }).source, 'price index, not a price in dollars');
  // an annual index
  m = made('index', 'A', 'Steel mill products, producer price index, annual average');
  w = priceWords(m, { name: m.name });
  assert.deepEqual(w, { annual: 'annual value', monthly: 'monthly value', lead: 'Annual value', source: 'not a price in dollars', tip: 'annual value' });
  assert.equal(label(w, m, '2025'), 'Annual value 2025 · Steel mill products, producer price index');
  // a closed series keeps its place: "Last value"
  assert.equal(priceWords(made('index', 'M', 'x'), { closed: true }).lead, 'Last value');
  // the case of the name does not matter
  assert.equal(priceWords(made('unit-value', 'A', 'Sulphur UNIT VALUE'), { name: 'Sulphur UNIT VALUE' }).source, 'not a market price');
  // nothing about a made series without a kind moved
  const q = { id: 'made', freq: 'M', unit: 'USD/t' };
  assert.deepEqual(priceWords(q), { annual: 'annual average', monthly: 'monthly average', lead: 'Latest price', source: 'monthly average', tip: 'monthly average' });
});

test('no string for a series with a kind contains "average", whatever the frequency, the name or the closing', () => {
  for (const kind of ['unit-value', 'index']) {
    for (const freq of ['D', 'M', 'A']) {
      for (const name of [undefined, 'a series', 'Bauxite, US import unit value, annual average', 'Steel, producer price index']) {
        for (const closed of [false, true]) {
          const w = priceWords({ id: 'made', freq, unit: 'USD/t', kind }, { name, closed });
          for (const [part, text] of Object.entries(w)) assert.doesNotMatch(text, /average/i, `${kind} ${freq} ${part}: ${text}`);
        }
      }
    }
  }
});

test('the first series of bauxite in figures.json reads the unit-value words', () => {
  const m = figures.bauxite;
  assert.ok(m, 'bauxite has a key figure');
  assert.equal(m.kind, 'unit-value');
  assert.equal(m.freq, 'A');
  const w = priceWords(m, { name: m.name, closed: !!m.closed });
  assert.equal(w.lead, 'Annual value');
  assert.equal(w.tip, 'annual unit value');
  assert.equal(w.annual, 'annual unit value');
  assert.equal(w.source, natureLine('unit-value', 'A', m.name));
  assert.match(w.source, /not a market price$/);
  assert.doesNotMatch(`${label(w, m, m.stats.last.t.slice(0, 4))} ${w.source}`, /average/i, 'the tile says no average');
  assert.equal(count(`${label(w, m, m.stats.last.t.slice(0, 4))} ${w.source}`, 'unit value'), 1);
});

test('the steel entries of the index are indices: their words are the table, whichever of them the page opens on', () => {
  const steel = index.filter((m) => m.k === 'steel');
  assert.ok(steel.length > 0, 'the steel page has a series');
  for (const m of steel) {
    assert.equal(m.kind, 'index', `${m.id} is an index, not a price in dollars`);
    const t = table.index[m.freq];
    const w = priceWords(m, { name: m.name });
    assert.equal(w.lead, t.lead, `${m.id} lead`);
    assert.equal(w.source, natureLine('index', m.freq, m.name), `${m.id} source`);
    assert.equal(w.tip, t.tip, `${m.id} tip`);
    assert.equal(m.freq === 'A' ? w.annual : w.monthly, m.freq === 'A' ? t.annual : t.monthly, `${m.id} drawer word`);
    // the name says "producer price index": the source line does not say it twice
    assert.match(m.name, /producer price index/i);
    assert.equal(w.source, 'not a price in dollars', m.id);
  }
  const first = figures.steel;
  assert.ok(first, 'the steel page has a key figure');
  assert.equal(first.id, steel[0].id, 'the key figure is the first series of the commodity');
  const w = priceWords(first, { name: first.name, closed: !!first.closed });
  const tile = `${label(w, first, first.stats.last.t.slice(0, 4))} ${w.source}`;
  assert.doesNotMatch(tile, /average|unit value/i, tile);
  assert.equal(count(tile, 'price index'), 1, tile);
});

test('the metallurgical coal entry is an annual unit value whose last year, and only that, is estimated', () => {
  const coal = index.filter((m) => m.k === 'met-coal');
  assert.ok(coal.length > 0, 'the metallurgical coal page has a series');
  for (const m of coal) {
    assert.equal(m.kind, 'unit-value', `${m.id} is a unit value, not a quote`);
    assert.equal(m.freq, 'A');
    const w = priceWords(m, { name: m.name });
    const t = table['unit-value'].A;
    assert.equal(w.lead, t.lead, `${m.id} lead`);
    assert.equal(w.tip, t.tip, `${m.id} tip`);
    assert.equal(w.annual, t.annual, `${m.id} drawer word`);
    assert.equal(w.source, natureLine('unit-value', 'A', m.name), `${m.id} source`);
    assert.deepEqual(m.est, [[`${m.end}-01`, `${m.end}-12`]], `${m.id}: the last year of the series is estimated and no other`);
  }
  const first = figures['met-coal'];
  assert.ok(first, 'the page has a key figure');
  assert.equal(first.id, coal[0].id, 'the key figure is the first series of the commodity');
  assert.deepEqual(first.est, coal[0].est, 'the figures entry carries the estimate: the tile reads "estimated"');
  assert.equal(first.stats.last.t.slice(0, 4), first.end, 'the figure is the last year, the estimated one');
  const w = priceWords(first, { name: first.name, closed: !!first.closed });
  const year = first.stats.last.t.slice(0, 4);
  const tile = `${label(w, first, year)} ${w.source}`;
  // the name says it is a unit value, so the source line does not say it again (a name that does not say it would be followed by "unit value, not a market price")
  assert.equal(tile, `Annual value ${year} · ${first.name} not a market price`);
  assert.equal(count(tile, 'unit value'), 1, 'unit value is said once in the tile');
  assert.equal(count(tile, 'unit value'), 1, tile);
  assert.doesNotMatch(tile, /average|benchmark|quote/i, tile);
});

test('every figure that has a kind reads its table words, and the tile says the nature once', () => {
  const list = Object.values(figures).filter((m) => m.kind);
  assert.ok(list.length > 0);
  for (const m of list) {
    const w = priceWords(m, { name: m.name, closed: !!m.closed });
    const t = table[m.kind][m.freq];
    const tile = `${label(w, m, m.stats.last.t.slice(0, 4))} ${w.source}`;
    assert.equal(count(tile, t.nature[0]), 1, `${m.id}: "${t.nature[0]}" once in "${tile}"`);
    assert.match(tile, new RegExp(`${t.nature[1]}$`), m.id);
  }
});

test('the iron ore contract series keeps "annual contract price", and only it', () => {
  const contract = plain.filter((m) => old.annual(m) === 'annual contract price');
  assert.ok(contract.length > 0);
  for (const m of plain) assert.equal(priceWords(m).annual, old.annual(m), m.id);
  assert.equal(contract.length, plain.filter((m) => priceWords(m).annual === 'annual contract price').length);
});

test('the components read the module: no word that says what a price is is typed in PriceFigure.tsx, prices.ts or the drawer', () => {
  const fig = read('../src/components/PriceFigure.tsx');
  assert.match(fig, /from '\.\.\/lib\/priceWords'/);
  assert.match(fig, /priceWords\(/);
  // the strings that were typed there are the module's
  for (const s of ['daily spot', 'monthly average', 'calendar-year average', 'Latest price', 'Last price', 'Annual average']) {
    assert.doesNotMatch(fig.replace(/\/\*[\s\S]*?\*\//g, ''), new RegExp(`['\`"]${s}`), `PriceFigure.tsx types '${s}'`);
    assert.doesNotMatch(fig.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, ''), new RegExp(`${s}[^a-z]`), `PriceFigure.tsx prints '${s}'`);
  }
  assert.doesNotMatch(fig, /annualWord/, 'the key figure no longer has a branch of its own');
  const prices = read('../src/lib/prices.ts');
  assert.match(prices, /import \{ priceWords, type PriceKind \} from '\.\/priceWords';/);
  assert.match(prices, /export function annualWord\(m: [^)]*\): string \{\s*return priceWords\([^)]*\)\.annual;\s*\}/);
  assert.doesNotMatch(prices.replace(/\/\*[\s\S]*?\*\//g, ''), /annual contract price|'annual average'/, 'annualWord holds no word of its own');
  const drawer = read('../src/components/PriceDrawer.tsx');
  const code = drawer.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  assert.match(code, /const monthlyWord = \(m: PriceMeta\) => priceWords\(m\)\.monthly;/);
  assert.match(code, /annualWord\(d\.meta\)/, 'the lookup row says the annual word through annualWord, which is priceWords');
  for (const s of ['monthly average', 'monthly value', 'annual average', 'annual contract price']) assert.ok(!code.includes(`'${s}'`), `the drawer types '${s}'`);
});

test('the module is pure: no import, no storage, no location, no colour', () => {
  for (const rel of ['../src/lib/priceWords.ts', '../src/lib/priceNotes.ts']) {
    const src = read(rel);
    assert.doesNotMatch(src, /^\s*import\s/m, `${rel} imports nothing, so that node loads it as it is`);
    assert.doesNotMatch(src, /localStorage|sessionStorage|indexedDB|location\.|#[0-9a-fA-F]{3,8}\b/, rel);
  }
});

test('a series that no scheduled job reads says the day it was fetched, and when late that it was not fetched again since; every other keeps its words', () => {
  assert.equal(lateLine(false), '');
  assert.equal(lateLine(true), ' · late: no new value yet');
  assert.equal(lateTitle('Oct 2026'), 'No value since Oct 2026: this series is late');
  const day = '1 Dec 2026';
  assert.equal(lateLine(false, day), ' · fetched on 1 Dec 2026; no scheduled job reads it');
  assert.equal(lateLine(true, day), ' · late: not fetched again since 1 Dec 2026; no scheduled job reads it');
  assert.equal(lateTitle('Oct 2026', day), 'No value since Oct 2026: this series is late, not fetched again since 1 Dec 2026; no scheduled job reads it');
  for (const words of [lateLine(true, day), lateTitle('Oct 2026', day)]) assert.ok(!words.includes('no new value yet'), words);
  assert.equal(fetchedSentence('IMF', ['cobalt', 'palladium', 'uranium'], day, 'Oct 2026'), 'No scheduled job reads the IMF monthly prices of cobalt, palladium and uranium: they were fetched on 1 Dec 2026 and run to Oct 2026.');
  assert.equal(fetchedSentence('IMF', ['cobalt'], day, 'Oct 2026'), 'No scheduled job reads the IMF monthly prices of cobalt: they were fetched on 1 Dec 2026 and run to Oct 2026.');
});

test('the series that carry the day they were fetched are those of the IMF, and the About window reads it from the index and types no date', () => {
  const unread = index.filter((m) => m.read);
  assert.ok(unread.length > 0, 'the IMF prices say when they were fetched');
  for (const m of unread) assert.match(m.read, /^\d{4}-\d{2}-\d{2}$/, m.id);
  assert.deepEqual(unread.map((m) => m.id).sort(), index.filter((m) => m.s === 'imf-pcps').map((m) => m.id).sort());
  const dialog = read('../src/components/AboutDialog.tsx');
  assert.match(dialog, /loadPriceIndex\(\)\.then\(\(idx\) => live && setUnread\(idx\.filter\(\(m\) => m\.read\)\)/);
  assert.match(dialog, /fetchedSentence\(shortSource\(list\[0\]\.s\), list\.map\(\(m\) => m\.name\.split\(','\)\[0\]\.toLowerCase\(\)\), fmtDate\(list\[0\]\.read\), fmtDate\(list\[0\]\.end\)\)/);
  assert.match(dialog, /<Calendar changes=\{props\.changes\} fetched=\{Object\.fromEntries\(unread\.map\(\(m\) => \[m\.s, m\.read!\]\)\)\} \/>/);
  const calendar = read('../src/components/AboutFresh.tsx');
  assert.match(calendar, /fetched\[s\.id\] \? `No scheduled job: fetched on \$\{fmtDate\(fetched\[s\.id\]\)\}` : 'No scheduled job: read when the entry is added or revised'/);
});
