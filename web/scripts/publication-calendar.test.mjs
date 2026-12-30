/**
 * The publication calendar of the tab "Data freshness" (Calendar in src/components/AboutFresh.tsx), on the published registry (data/sources.json) and
 * the published digest (data/_status/changes.json): the two bulk files of the FAO are read by the monthly job, on the day of its next run, and
 * not by hand. That the job list of the digest holds every file that the job downloads is tested where the job's reading is run
 * (pipeline/tests/test_fetch_external.py). The component is bundled with esbuild (a dependency of vite) into a temporary folder and called; what it
 * draws is read from the nodes it returns, never from its source text.
 *
 *     node --test web/scripts/publication-calendar.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const json = (f) => JSON.parse(fs.readFileSync(path.resolve(web, '../data', f), 'utf8'));

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'publication-calendar-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'calendar.mjs');
await build({
  stdin: {
    contents: "export { Calendar } from './components/AboutFresh.tsx'; export { sources } from './lib/data.ts';",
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
const { Calendar, sources } = await import(out);
const registry = json('sources.json');
sources.value = Object.fromEntries(registry.map((s) => [s.id, s]));
const changes = json('_status/changes.json');

/** Every element of a returned tree, and the text that a node draws. */
const elements = (n) => (Array.isArray(n) ? n.flatMap(elements) : n?.props ? [n, ...elements(n.props.children)] : []);
const textOf = (n) => (Array.isArray(n) ? n.map(textOf).join('') : n?.props ? textOf(n.props.children) : typeof n === 'string' || typeof n === 'number' ? String(n) : '');
/** What the calendar says of a source: the texts of its cells "Read by" and "Next check". */
function said(id) {
  const row = elements(Calendar({ changes })).find((e) => e.props['data-source'] === id);
  return ['Read by', 'Next check'].map((label) => textOf(elements(row).find((e) => e.props['data-label'] === label)));
}

test('the two bulk files of the FAO are read by the monthly job, on the day of its next run, and not by hand', (t) => {
  const { name, runs } = changes.jobs.find((j) => j.id === 'update-annual');
  // the entries of the registry whose text names such a file
  const files = registry.filter((s) => /_E_All_Data_\(Normalized\)\.zip/.test(s.access)).map((s) => s.id);
  assert.deepEqual(files.sort(), ['faostat', 'faostat-rfb']);
  let now;
  t.mock.method(Date, 'now', () => Date.parse(now));
  for (const [day, month] of [['2026-12-30', 'Jan 2027'], ['2027-01-31', 'Feb 2027']]) {
    now = `${day}T12:00:00Z`;
    for (const id of files) assert.deepEqual(said(id), [name + runs[0].text, `${runs[0].dom} ${month}`], `${id}, seen on ${day}`);
  }
});
