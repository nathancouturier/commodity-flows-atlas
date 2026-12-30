/**
 * What the pages say of a cargo that a country probably declares twice (kind "counted-twice" of data/freight/caveats.json, check K15), read from the blocks as they are drawn with
 * the files of data/: the lines of a country in the latest year and in a past one, its suppliers and customers, the totals of all goods, the largest changes, the concentration,
 * and the CSV file of a passage. No long sentence stands twice on a country page. The texts themselves are tested in caveats.test.mjs, the static pages in page-facts.test.mjs.
 *
 * The blocks are bundled with esbuild (a dependency of vite) with hooks that keep nothing: a component is called, and every fold is open.
 *
 *     node --test web/scripts/twice-blocks.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.resolve(web, '../data');
const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'twice-blocks-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'blocks.mjs');
/** Hooks without a renderer: a state keeps its first value, except that a fold (a state that starts false) is open; an effect does not run. */
const HOOKS =
  'export const useState = (v) => { const x = typeof v === "function" ? v() : v; return [x === false ? true : x, () => {}]; };' +
  'export const useEffect = () => {}; export const useLayoutEffect = () => {}; export const useRef = (v) => ({ current: v }); export const useMemo = (f) => f(); export const useCallback = (f) => f;';
await build({
  stdin: {
    contents: `
      export { EntryList, PartnerTable } from './components/views/CountryView.tsx';
      export { BasketBlock, GapNotes, TwiceNote } from './components/views/CountryBlocks.tsx';
      export { LargestChanges } from './components/views/CommodityView.tsx';
      export { ConcentrationBlock } from './components/views/MetalFigures.tsx';
      export { flowsCsv } from './components/views/ChokepointView.tsx';
      export { commodity, year } from './lib/store.ts';
      export { commodities, countries, sources } from './lib/data.ts';
      export { LANE_GROUPS, decodePairs } from './lib/freight.ts';`,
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
  banner: {
    js: 'globalThis.window ??= globalThis; globalThis.document ??= { documentElement: { dataset: {} }, addEventListener() {}, querySelector() { return null; } }; globalThis.location ??= { hash: "", search: "" }; globalThis.localStorage ??= { getItem() { return null; }, setItem() {} }; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {}, addListener() {} }); globalThis.addEventListener ??= () => {};',
  },
  plugins: [
    {
      name: 'open-folds',
      setup(b) {
        b.onResolve({ filter: /^preact\/hooks$/ }, (a) => (a.importer.includes(`${path.sep}src${path.sep}`) ? { path: 'hooks', namespace: 'hooks' } : undefined));
        b.onLoad({ filter: /.*/, namespace: 'hooks' }, () => ({ contents: HOOKS, loader: 'js' }));
      },
    },
  ],
});
const m = await import(out);
m.sources.value = Object.fromEntries(json('sources.json').map((s) => [s.id, s]));
m.countries.value = Object.fromEntries(json('countries/index.json').map((c) => [c.c, c]));
m.commodities.value = json('commodities/index.json');

/** The text of a drawn tree, one line for each element that has text of its own: components are called with their props. */
function text(node) {
  if (node == null || typeof node === 'boolean') return '';
  if (Array.isArray(node)) return node.map(text).join('');
  if (typeof node !== 'object') return String(node);
  if (typeof node.type === 'function') return text(node.type({ ...node.props }));
  const inner = text(node.props?.children);
  return typeof node.type === 'string' && /^(?:div|p|li|button|section|h\d|tr|table|small)$/.test(node.type) ? `\n${inner}\n` : inner;
}
const draw = (block, props) => text(block(props)).split('\n').map((x) => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
/** A block in a History year (null: the latest). */
function inYear(y, f) {
  m.year.value = y;
  try {
    return f();
  } finally {
    m.year.value = null;
  }
}

const caveats = json('freight/caveats.json');
const TWICE = Object.values(caveats).filter((e) => e.kind === 'counted-twice');
const LATEST = json('freight/lanes/sulphur.json').y;
const years = json('countries/years.json');
const profile = (c) => ({ ...json(`countries/profiles/${c}.json`), years });
const all = fs.readdirSync(path.join(DATA, 'countries/profiles')).map((f) => f.slice(0, -5));
const own = [...new Set(TWICE.map((e) => e.o ?? e.d))];
const partners = all.filter((c) => { const p = profile(c); return [...(p.exports ?? []), ...(p.imports ?? [])].some((x) => x.pair); });
const SAYS = /probably counted|probably too high|counted once/i;
const lists = (p) => ['exports', 'imports'].flatMap((k) => draw(m.EntryList, { rows: p[k] ?? [], p, showUsd: true, all: true }));

test('the premise: the atlas has such cargoes, their country and their partners', () => {
  assert.ok(years && Object.keys(years).length > 0, 'the years of the lines are read');
  if (!TWICE.length) return;
  assert.deepEqual(own, ['MAR']);
  assert.ok(partners.length > 40, `${partners.length} partners`);
});

test('the lines of the country say what is counted once in the latest year, and nothing of it in a past year, whose figures are not in question', () => {
  for (const c of own) {
    const p = profile(c);
    const lines = [...p.exports, ...p.imports].filter((x) => x.once);
    const now = lists(p).filter((x) => SAYS.test(x));
    assert.equal(now.length, lines.length, now.join('\n'));
    for (const x of now) assert.match(x, /probably counted twice(?: in part)?: .*counted once/);
    // the latest year chosen by its number: a line of a USDA season (sugar) shows an earlier season, without the customs value
    assert.equal(inYear(LATEST, () => lists(p).filter((x) => SAYS.test(x))).length, lines.filter((x) => x.y === LATEST).length);
    for (const y of [LATEST - 1, LATEST - 9]) assert.deepEqual(inYear(y, () => lists(p).filter((x) => SAYS.test(x))), [], `${c} in ${y}`);
  }
});

test('the line of a partner has the sentence on its pair in the latest year alone', () => {
  let read = 0;
  for (const c of partners) {
    const p = profile(c);
    const mine = [...(p.exports ?? []), ...(p.imports ?? [])].filter((x) => x.pair);
    const now = lists(p);
    for (const x of mine) {
      read++;
      assert.equal(now.filter((t) => t.includes(x.pair)).length, 1, `${c}: ${x.pair}`);
    }
    assert.deepEqual(inYear(LATEST - 1, () => lists(p).filter((x) => SAYS.test(x))), [], `${c} in ${LATEST - 1}`);
  }
  assert.ok(!TWICE.length || read > 90, `${read} lines`);
});

test('no sentence on such a cargo stands twice on a country page, whatever commodity is chosen: the note, the suppliers and customers, the lines, the notes under them, all goods', () => {
  const pages = [...new Set(TWICE.map((e) => m.commodities.value.find((k) => m.LANE_GROUPS[k.id]?.includes(e.group)).id))];
  const pairs = Object.fromEntries(pages.map((k) => [k, m.LANE_GROUPS[k].flatMap((g) => (fs.existsSync(path.join(DATA, `freight/pairs/${g}.json`)) ? m.decodePairs(json(`freight/pairs/${g}.json`)) : []))]));
  let seen = 0;
  for (const c of [...own, ...partners]) {
    const p = profile(c);
    const fixed = [...draw(m.TwiceNote, { p }), ...lists(p), ...draw(m.GapNotes, { p }), ...draw(m.BasketBlock, { p })];
    for (const k of pages) {
      m.commodity.value = k;
      const table = (side) => draw(m.PartnerTable, { title: 'x', side, id: c, rows: pairs[k], caveats, twoGroups: m.LANE_GROUPS[k].length > 1, src: { s: 'baci', y: LATEST } });
      const page = [...fixed, ...table('d'), ...table('o')];
      m.commodity.value = null;
      // sentences, not the few words of a row: two partners may have the same figure
      const long = page.flatMap((x) => x.split(/(?<=[a-z).])\. (?=[A-Z])| · /)).filter((x) => x.length > 70 && (SAYS.test(x) || /UN Comtrade/.test(x)));
      seen += long.length;
      assert.deepEqual(long.filter((x, i) => long.indexOf(x) !== i), [], `${c} with ${k}`);
    }
  }
  assert.ok(!TWICE.length || seen > 500, `${seen} sentences read`);
});

test('the totals of all goods of the country have one line above them, for the year that they show, and no other country has it', () => {
  for (const c of all) {
    const p = profile(c);
    const said = p.basket ? draw(m.BasketBlock, { p }).filter((x) => /goods in inward processing/.test(x)) : [];
    assert.deepEqual(said, own.includes(c) && p.basket ? [p.twice.goods] : [], c);
    if (!said.length) continue;
    const at = draw(m.BasketBlock, { p });
    assert.equal(at.indexOf(said[0]), at.findIndex((x) => /^Exports\b/.test(x)) - 1, 'above the first list');
    assert.match(said[0], /^The two totals below, .+ probably too high: .+ Counted once, the exports are [\d.]+ bn USD and the imports [\d.]+ bn USD in .+ declaration to UN Comtrade\.$/);
    for (const [side, v] of [['exports', /exports are ([\d.]+) bn/.exec(said[0])[1]], ['imports', /imports ([\d.]+) bn/.exec(said[0])[1]]]) assert.ok(Number(v) < p.basket[side].total && Number(v) > p.basket[side].total / 2, `${side}: ${v} of ${p.basket[side].total}`);
    // totals of another year than the reading have no line
    assert.deepEqual(draw(m.BasketBlock, { p: { ...p, basket: { ...p.basket, y: p.basket.y + 1 } } }).filter((x) => /inward processing/.test(x)), []);
  }
  // the key figure whose share is of that total points to the line
  assert.match(fs.readFileSync(path.join(web, 'src/components/views/CountryView.tsx'), 'utf8'), /note=\{missNote \?\? \(goodsNote\(p\) \? 'The share is of a total that is probably too high \(see All goods below\)' : undefined\)\}/);
});

test('the largest changes say that part of the rises is a second count on the page whose two tables hold one, for that year alone, and nothing on any other page', () => {
  const rises = /^Part of the rises of (\d{4}) is probably the same cargo counted twice: see the warnings under the tables above\.$/;
  let pages = 0;
  for (const { id } of m.commodities.value) {
    const file = path.join(DATA, `commodities/history/${id}.json`);
    if (!fs.existsSync(file)) continue;
    const data = json(`commodities/${id}.json`);
    const props = { hist: json(`commodities/history/${id}.json`), data };
    const drawn = draw(m.LargestChanges, props);
    if (!drawn.length) continue;
    pages++;
    const marked = ['exports', 'imports'].filter((k) => data[k]?.twice);
    const said = drawn.filter((x) => rises.test(x));
    assert.equal(said.length, marked.length ? 1 : 0, id);
    assert.ok(!drawn.some((x) => /warning under the tables/.test(x)), `${id}: a warning of another kind says nothing of the changes`);
    if (!marked.length) continue;
    assert.equal(rises.exec(said[0])[1], String(LATEST));
    assert.deepEqual(inYear(LATEST - 1, () => draw(m.LargestChanges, props)).filter((x) => rises.test(x)), [], 'another year');
    // the premise, on the figures: the partners whose pair is too high are among the rises, and so is the country
    const e = TWICE.find((x) => m.LANE_GROUPS[id].includes(x.group));
    const names = [e.o ?? e.d, ...Object.entries(e.pairs).filter(([, x]) => x.said).map(([c]) => c)].map((c) => m.countries.value[c].name);
    const up = drawn.filter((x) => names.some((n) => x.startsWith(`${n}+`)));
    assert.ok(up.length >= 3, drawn.join('\n'));
  }
  assert.ok(pages > 20, `${pages} pages`);
});

test('the concentration marks each table that holds a cargo twice, with one sentence, and no other', () => {
  let marked = 0;
  for (const { id } of m.commodities.value) {
    const d = json(`commodities/${id}.json`);
    if (!d.concentration) continue;
    const table = (k) => (k === 'exports' || k === 'imports' ? d[k] : d.extra?.find((e) => e.key === k)?.table);
    const keys = Object.keys(d.concentration).filter((k) => table(k)?.twice);
    const drawn = draw(m.ConcentrationBlock, { d });
    const stars = drawn.filter((x) => / \*/.test(x) && !x.startsWith('*'));
    assert.equal(stars.length, keys.length, `${id}: ${stars.join(' | ')}`);
    const note = drawn.filter((x) => x.startsWith('* '));
    assert.deepEqual(note, keys.length ? [`* The table of ${LATEST} probably holds one cargo twice: counted once, the shares and the index would differ, and the first country could be another.`] : [], id);
    marked += keys.length;
  }
  // the tables of the seven cargoes that are of the customs file (sugar: USDA)
  assert.equal(marked, TWICE.filter((e) => e.group !== 'sugar').length * 2);
});

test('the CSV file of a passage has the first sentence on such a pair in a column of its own, and no figure of UN Comtrade', () => {
  const read = (csv) => {
    const rows = csv.trim().split('\r\n').map((l) => [...l.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map((x) => (x[1] ?? x[2]).replaceAll('""', '"')));
    return rows.slice(1).map((r) => Object.fromEntries(rows[0].map((h, i) => [h, r[i]])));
  };
  let noted = 0;
  for (const f of fs.readdirSync(path.join(DATA, 'freight/chokepoint-lanes'))) {
    const id = f.slice(0, -5);
    const doc = json(`freight/chokepoint-lanes/${f}`);
    const csv = m.flowsCsv(doc, id, id, true, caveats);
    assert.doesNotMatch(csv, /UN Comtrade|Office des Changes|OCP/, id);
    const rows = read(csv);
    const flows = doc.chokepoints[id] ?? [];
    assert.equal(rows.length, flows.length, id);
    flows.forEach(([g, o, d], i) => {
      const e = TWICE.find((x) => x.group === g && (x.o === o || x.d === d));
      const x = e?.pairs[e.o ? d : o];
      const n = x?.said && doc.groups[g].y === e.y ? `${x.n.split(' (CEPII BACI). ')[0]} (CEPII BACI)` : '';
      assert.equal(rows[i].note, n, `${id}: ${g} ${o}-${d}`);
      if (n) noted++;
    });
    assert.ok(read(m.flowsCsv(doc, id, id, true, null)).every((r) => r.note === ''), `${id}: without the file of the warnings`);
  }
  assert.ok(!TWICE.length || noted > 50, `${noted} rows with a note`);
});
