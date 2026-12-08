/**
 * The CSV of a ranked table (rankedCsv in src/lib/rankedCsv.ts), built from the real page files: the warning of the crude oil exporters table holds the
 * estimates that EIA bases on Vortexa tanker tracking data, which the registry (entry `eia-cab`), NOTICE.md and METHODOLOGY.md say are quoted singly in a
 * warning of the page and offered in no table or file. The CSV of that table carries the short form of the warning, and every other table keeps its own.
 *
 * The test types no figure and no sentence of the warning: it reads them from data/commodities/*.json and from data/sources.json.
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
await build({
  stdin: {
    contents: "export { rankedCsv, csvCaveat } from './lib/rankedCsv.ts'; export { sources } from './lib/data.ts';",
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
  define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}' },
  banner: {
    js: 'globalThis.window ??= globalThis; globalThis.document ??= { documentElement: { dataset: {} }, addEventListener() {}, querySelector() { return null; } }; globalThis.location ??= { hash: "", search: "" }; globalThis.localStorage ??= { getItem() { return null; }, setItem() {} }; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {}, addListener() {} }); globalThis.addEventListener ??= () => {};',
  },
});
const { rankedCsv, csvCaveat, sources } = await import(out);

const json = (rel) => JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
const registry = json('data/sources.json');
sources.value = Object.fromEntries(registry.map((s) => [s.id, s]));

// what the registry reserves, in the words of the entry that reserves it
const RESERVED = /Vortexa|tanker tracking/i;
const crude = json('data/commodities/crude-oil.json');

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
      if (warning) assert.ok(text.includes(warning), `${f}: the warning that holds no reserved text is kept`);
    }
  }
  assert.ok(tables > 20, `${tables} tables read`);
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
  assert.equal(csvCaveat({}), undefined);
});
