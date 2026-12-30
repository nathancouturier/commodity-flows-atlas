/**
 * The CSV of a ranked table (rankedCsv in src/lib/rankedCsv.ts), built from the real page files: the warning of the crude oil exporters table holds the
 * estimates that EIA bases on Vortexa tanker tracking data, which the registry (entry `eia-cab`), NOTICE.md and METHODOLOGY.md say are quoted singly in a
 * warning of the page and offered in no table or file. The CSV of that table carries the short form of the warning, and every other table keeps its own.
 *
 * The warnings and the row notes on a cargo that its importer declares twice (Morocco's sulphur and ammonia of 2024) quote what the two sides declare to UN Comtrade and what
 * two Moroccan publications say: a file leaves those sentences out (`forFile`) and keeps the others.
 *
 * The test types no figure and no sentence of the warning: it reads them from data/commodities/*.json and from data/sources.json.
 *
 * Also here, the world total of a table that takes it from a source (`worldSrc`, the apparent-consumption tables of the metals): the World row of
 * its CSV file and the words of the line under it (src/lib/worldTotal.ts), and that the table of the page (RankedBars in
 * src/components/ui.tsx) draws those words in its source line. Which table is a sum of the source's lines is read from the file.
 *
 *     node --test web/scripts/ranked-csv-caveat.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));
const web = path.resolve(here, '..');
const root = path.resolve(web, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ranked-csv-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'ranked-csv.mjs');
// ui.tsx alone gets hooks that keep nothing, so that a test can call RankedBars and read what it draws
const noHooks = {
  name: 'no-hooks',
  setup(bundle) {
    bundle.onResolve({ filter: /^preact\/hooks$/ }, (a) => (path.basename(a.importer) === 'ui.tsx' ? { path: 'hooks', namespace: 'no-hooks' } : undefined));
    bundle.onLoad({ filter: /.*/, namespace: 'no-hooks' }, () => ({
      contents: 'export const useState = (v) => [v, () => {}]; export const useEffect = () => {}; export const useLayoutEffect = () => {}; export const useRef = (v) => ({ current: v });',
      loader: 'js',
    }));
  },
};
await build({
  stdin: {
    contents:
      "export { rankedCsv, csvCaveat, forFile } from './lib/rankedCsv.ts'; export { pieces } from './lib/notesOnce.ts'; export { worldWords } from './lib/worldTotal.ts'; export { sources } from './lib/data.ts'; export { RankedBars, SourceLine } from './components/ui.tsx';",
    resolveDir: path.join(web, 'src'),
    loader: 'ts',
  },
  plugins: [noHooks],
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
  define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}' },
  banner: {
    js: 'globalThis.window ??= globalThis; globalThis.document ??= { documentElement: { dataset: {} }, addEventListener() {}, querySelector() { return null; } }; globalThis.location ??= { hash: "", search: "" }; globalThis.localStorage ??= { getItem() { return null; }, setItem() {} }; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {}, addListener() {} }); globalThis.addEventListener ??= () => {};',
  },
});
const { rankedCsv, csvCaveat, forFile, pieces, worldWords, sources, RankedBars, SourceLine } = await import(out);

const json = (rel) => JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
const registry = json('data/sources.json');
sources.value = Object.fromEntries(registry.map((s) => [s.id, s]));

// what the registry reserves, in the words of the entry that reserves it
const RESERVED = /Vortexa|tanker tracking/i;
const crude = json('data/commodities/crude-oil.json');
// the publications that a text on a cargo counted twice quotes in sentences of their own, with their registry entries: "no file and no download of these figures is offered"
const QUOTED = /UN Comtrade|Office des Changes|OCP S\.A\./;
const QUOTED_IDS = ['comtrade-mirror', 'office-des-changes', 'ocp-reference-document'];

test('the page warning of the crude oil exporters table holds the reserved estimates, and the table has a short form that does not', () => {
  const t = crude.exports;
  assert.match(t.caveat, RESERVED, 'the premise: the page warning cites the estimates');
  assert.ok(t.caveatShort && !RESERVED.test(t.caveatShort), 'the table has a short form without them');
  assert.match(registry.find((s) => s.id === 'eia-cab').licence, /the atlas offers none/, 'the registry says that no table or file of them is offered');
});

test('the CSV of the crude oil exporters table carries neither Vortexa nor tanker tracking, in any cell, and says why the table is not a clean ranking', () => {
  const { text } = rankedCsv(crude.exports, 'Top exporters');
  assert.doesNotMatch(text, RESERVED);
  assert.ok(text.includes(crude.exports.caveatShort), 'the world row carries the short form of the warning');
  assert.ok(!text.includes('Iran has no row'), 'and not the sentence that cites the estimates');
});

test('on every commodity page, the CSV of a table never carries a warning that cites the reserved estimates, and keeps one that does not', () => {
  const dir = path.join(root, 'data', 'commodities');
  let tables = 0;
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json'))) {
    const page = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    for (const t of Object.values(page)) {
      if (!t || typeof t !== 'object' || !Array.isArray(t.rows) || typeof t.y !== 'number') continue;
      if (!t.rows.length || typeof t.rows[0].c !== 'string' || typeof t.rows[0].v !== 'number') continue;
      tables++;
      const { text } = rankedCsv(t, 'a table');
      const warning = t.caveat && !RESERVED.test(t.caveat) ? t.caveat : t.caveatShort;
      if (t.caveat && RESERVED.test(t.caveat)) assert.ok(!text.includes(t.caveat), f);
      if (warning && !QUOTED.test(warning)) assert.ok(text.includes(warning), `${f}: the warning that holds no reserved text is kept`);
      // a table of UN Comtrade's own figures (the tin ore that China declares) names its source in its own columns
      if (t.s !== 'comtrade') assert.doesNotMatch(text, QUOTED, f);
    }
  }
  assert.ok(tables > 20, `${tables} tables read`);
});

test('the CSV of the tables of a cargo counted twice says so on the total row and on the rows of its partners, without the sentences that quote other publications', () => {
  for (const id of QUOTED_IDS) assert.ok(registry.find((s) => s.id === id).licence.includes('(terms to be confirmed)'), `${id}: the registry has no permission for these figures`);
  assert.match(registry.find((s) => s.id === 'comtrade-mirror').licence, /No file and no download of these figures is offered/);
  const entries = Object.values(json('data/freight/caveats.json')).filter((e) => e.kind === 'counted-twice');
  const dir = path.join(root, 'data', 'commodities');
  const tables = fs.readdirSync(dir).filter((f) => f.endsWith('.json')).flatMap((f) => { const p = json(`data/commodities/${f}`); return [p.exports, p.imports, ...(p.extra ?? []).map((x) => x.table)]; }).filter(Boolean);
  let read = 0;
  for (const e of entries) {
    const [mine, theirs] = [e.text, e.partners].map((text) => tables.filter((t) => t.caveat === text));
    // the sugar tables are USDA's: the warning is on no table of the page
    assert.deepEqual([mine.length, theirs.length], e.group === 'sugar' ? [0, 0] : [1, 1], e.group);
    if (!mine.length) continue;
    for (const [t] of [mine, theirs]) {
      const { text } = rankedCsv(t, 'a table');
      const kept = pieces(t.caveat).filter((p) => !QUOTED.test(p.text));
      assert.ok(kept.length < pieces(t.caveat).length, 'the premise: the warning quotes one of them');
      assert.match(kept[0].text, /are probably counted twice/);
      for (const p of kept) assert.ok(text.includes(p.text.replace(/\.$/, '')), `${e.group}: "${p.text}"`);
    }
    const lines = rankedCsv(theirs[0], 'a table').text.split('\r\n');
    for (const r of theirs[0].rows.filter((x) => e.pairs[x.c]?.said || e.pairs[x.c]?.usdSaid)) {
      // the sentence of the row as the page has it: after another note it is a clause, with a small letter
      const opening = e.pairs[r.c].n.split(' (CEPII BACI). ')[0].slice(1);
      const said = pieces(r.n).filter((p) => p.text.includes(opening));
      assert.equal(said.length, 1, `${e.group} ${r.c}: ${r.n}`);
      assert.doesNotMatch(said[0].text, QUOTED);
      const line = lines.find((l) => l.split(',').includes(r.c));
      assert.ok(line.includes(said[0].text), `${e.group}: the row of ${r.c}`);
      assert.doesNotMatch(line, /[Cc]ounted once/, `${e.group}: what is counted once in the row of ${r.c} is a figure of UN Comtrade`);
      read++;
    }
  }
  assert.ok(!entries.length || read >= 20, `${read} rows of partners read`);
});

test('forFile takes out the sentences that quote one of these publications and nothing else', () => {
  assert.equal(forFile('Counted twice (CEPII BACI). In UN Comtrade, 2 Mt; OCP S.A. gives 1 Mt. The atlas keeps its figures; those of one seller match'), 'Counted twice (CEPII BACI). The atlas keeps its figures; those of one seller match');
  assert.equal(forFile('The Office des Changes counts them once'), '');
  // the estimates that EIA bases on tanker tracking data are of the same kind, in a note as in a warning (csvCaveat)
  assert.equal(forFile(`A figure of the EIA. ${'Vor' + 'texa'} data give 2 Mt. Another note`), 'A figure of the EIA. Another note');
  for (const t of ['A plain note. With two sentences; and a clause.', '']) assert.equal(forFile(t), t);
});

test('a table whose warning holds no reserved text keeps its warning whole, even when it has a short form (the LNG tables)', () => {
  const lng = json('data/commodities/lng.json').exports;
  assert.ok(lng.caveat && lng.caveatShort && !RESERVED.test(lng.caveat));
  assert.ok(rankedCsv(lng, 'Top exporters').text.includes(lng.caveat));
});

test('csvCaveat: the short form, or nothing where the table has none or its short form is reserved too', () => {
  const cited = `a warning that cites Iran's exports on ${'Vor' + 'texa'} data`;
  assert.equal(csvCaveat({ caveat: cited, caveatShort: 'short' }), 'short');
  assert.equal(csvCaveat({ caveat: cited }), undefined);
  assert.equal(csvCaveat({ caveat: cited, caveatShort: 'on tanker tracking data' }), undefined);
  assert.equal(csvCaveat({ caveat: 'plain', caveatShort: 'short' }), 'plain');
  assert.equal(csvCaveat({ caveat: 'Counted twice. In UN Comtrade, 2 Mt' }), 'Counted twice');
  assert.equal(csvCaveat({}), undefined);
});

/** The records of a CSV text of this module: no cell of the World row holds a line break. */
function worldRow(text) {
  const lines = text.replace(/\r\n$/, '').split('\r\n');
  const cells = (line) => [...line.matchAll(/("(?:[^"]|"")*"|[^,]*)(,|$)/g)].slice(0, -1).map((m) => (m[1].startsWith('"') ? m[1].slice(1, -1).replaceAll('""', '"') : m[1]));
  const head = cells(lines[0].replace(/^\uFEFF/, ''));
  const row = lines.map(cells).find((c) => c[3] === 'WLD');
  return Object.fromEntries(head.map((h, i) => [h, row[i]]));
}
/** A figure as the pages print it: a comma between thousands, at most one decimal from 10 up. */
const printed = (v) => v.toLocaleString('en-US', { maximumFractionDigits: 1 });

/** The World row and the words of a table with a source of its world, against the fields of the table itself. */
function checkWorld(t, where) {
  const row = worldRow(rankedCsv(t, 'Apparent consumption').text);
  const words = worldWords(t);
  assert.equal(row.value, String(t.world), `${where}: the value the file holds, not rounded again`);
  assert.equal(row.estimate, '', `${where}: not an estimate of the atlas`);
  assert.equal(row.unit, t.u);
  const src = registry.find((s) => s.id === t.worldSrc);
  assert.ok(row.source.startsWith(src.name), `${where}: ${row.source}`);
  assert.equal(row.licence, src.licence, where);
  assert.ok(words.startsWith(`world ${printed(t.world)} ${t.u}`), `${where}: ${words}`);
  for (const text of [row.note, words]) assert.equal(text.includes("sum of USGS's lines"), t.worldSum === true, `${where}: ${text}`);
  assert.equal(row.source.endsWith('; sum made by the atlas'), t.worldSum === true, `${where}: ${row.source}`);
  assert.ok(row.note.startsWith(t.worldSum ? "sum of USGS's lines, the base of the shares" : "USGS's world total, the base of the shares"), `${where}: ${row.note}`);
  if (t.worldSum) assert.ok(!words.includes("USGS's world total"), `${where}: a sum is not presented as USGS's total: ${words}`);
  if (t.worldPublished != null) for (const text of [row.note, words]) assert.ok(text.includes(`USGS publishes ${printed(t.worldPublished)} ${t.u}`), `${where}: ${text}`);
}

const CONSUMPTION = ['bauxite', 'copper', 'aluminium', 'steel'];

test('the World row and the line of each apparent-consumption table say whose figure the world is, and a sum says that it is a sum', () => {
  for (const id of CONSUMPTION) {
    const t = json(`data/commodities/${id}.json`).consumption;
    assert.equal(t.worldSrc, 'usgs-mcs', id);
    checkWorld(t, id);
  }
});

test('a made table whose world is a sum is never presented as the total of the source, with or without a published total; one with a total is', () => {
  const t = json('data/commodities/steel.json').consumption;
  const sum = { ...t, world: 1234, worldSum: true, worldPublished: 1300 };
  checkWorld(sum, 'a sum');
  assert.equal(worldWords(sum), `world 1,234 ${t.u}, the sum of USGS's lines (USGS publishes 1,300 ${t.u})`);
  const none = { ...sum };
  delete none.worldPublished;
  checkWorld(none, 'a sum, no published total');
  assert.equal(worldWords(none), `world 1,234 ${t.u}, the sum of USGS's lines`);
  const total = { ...none };
  delete total.worldSum;
  checkWorld(total, 'a published total');
  assert.equal(worldWords(total), `world 1,234 ${t.u} (USGS's world total)`);
});

/** The words that the table of the page gives to its source line, read from the nodes that RankedBars returns. */
function lineUnder(data) {
  const find = (n) => (Array.isArray(n) ? n.map(find).find(Boolean) : n && typeof n === 'object' && n.props ? (n.type === SourceLine ? n : find(n.props.children)) : undefined);
  return find(RankedBars({ data })).props.n;
}

test('the line under a table with a source of its world is drawn with those words, and without the clause of the other tables', () => {
  const steel = json('data/commodities/steel.json').consumption;
  const made = { ...steel, world: 1234, worldSum: true, worldPublished: 1300 };
  for (const t of [...CONSUMPTION.map((id) => json(`data/commodities/${id}.json`).consumption), made]) {
    const n = lineUnder(t);
    assert.ok(`${n} · `.startsWith(`${t.u} · ${worldWords(t)} · `), n);
    assert.doesNotMatch(n, /the source publishes/);
  }
});
