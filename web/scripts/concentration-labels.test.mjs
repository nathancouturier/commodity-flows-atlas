/**
 * The row labels of the Concentration block (shortKey in src/components/views/MetalFigures.tsx), read for the real file of the LNG page: its rows
 * carry different labels, and a capacity table keeps its status ("Liquefaction capacity (operating)", "(construction)") in the label, because the
 * mouse-over title, which also says it, is not there on a phone.
 * (The met-coal page has two rows of the same label already, its two coke tables; this test does not cover it.)
 * The block is bundled with esbuild (a dependency of vite) into a temporary folder, with its stylesheets left out.
 *
 *     node --test web/scripts/concentration-labels.test.mjs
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
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'conc-labels-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'metal-figures.mjs');
await build({
  stdin: {
    contents: "export { shortKey } from './components/views/MetalFigures.tsx';",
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
const { shortKey } = await import(out);

const dir = path.join(root, 'data', 'commodities');
const pages = fs
  .readdirSync(dir)
  .filter((f) => f.endsWith('.json') && f !== 'index.json')
  .map((f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')))
  .filter((d) => d && d.concentration);

test('no two rows of the Concentration block of the LNG page carry the same label', () => {
  const lng = pages.find((d) => d.id === 'lng');
  const labels = Object.keys(lng.concentration).map((k) => shortKey(lng, k));
  assert.equal(new Set(labels).size, labels.length, labels.join(' | '));
});

test('the four LNG capacity rows keep their status in the label', () => {
  const lng = pages.find((d) => d.id === 'lng');
  const keys = Object.keys(lng.concentration).filter((k) => k.endsWith('-capacity'));
  assert.equal(keys.length, 4);
  for (const k of keys) {
    const t = lng.extra.find((e) => e.key === k).title;
    // the status is the bracket of the table's own title, read from it
    const status = t.match(/\((operating|construction)\)/)[1];
    const label = shortKey(lng, k);
    assert.ok(label.endsWith(`(${status})`), `${k}: ${label}`);
    assert.ok(!/ — /.test(label), `${k}: ${label}`);
  }
});
