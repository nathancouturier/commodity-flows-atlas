/**
 * The year "Data to ..." of a row of About > Sources that the status file does not date (src/lib/status.ts, loadVintages): read from
 * the figures of a few commodity files. The status module is bundled with esbuild (a dependency of vite) into a temporary folder,
 * and `fetch` is a stub that serves the file of data/ at each address, or a file made by the test.
 *
 *     node --test web/scripts/status-vintages.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));
const DATA = path.join(here, '../../data');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'status-vintages-'));
const out = path.join(tmp, 'status.mjs');
await build({
  entryPoints: [path.join(here, '../src/lib/status.ts')],
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: out,
  logLevel: 'error',
  nodePaths: [path.join(here, '../node_modules')],
});
let n = 0;
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));

/** loadVintages() of a fresh copy of the module (the data loader keeps each file it read), with `serve(address)` as the files. */
async function vintages(serve) {
  globalThis.fetch = async (url) => {
    const doc = serve(String(url).replace(/^\.\/data\//, ''));
    return doc === undefined ? { ok: false, status: 404 } : { ok: true, json: async () => doc };
  };
  return (await import(`${out}?n=${++n}`)).loadVintages();
}
const served = (p) => (fs.existsSync(path.join(DATA, p)) ? JSON.parse(fs.readFileSync(path.join(DATA, p), 'utf8')) : undefined);

test('the gas reserves list and the LNG terminals tracker have the year of their own figures', async () => {
  const v = await vintages(served);
  assert.equal(v['wikipedia-reserves-gas'], '2021');
  assert.equal(v['gem-ggit-lng'], 'Oct 2026');
});

test('periods compare by year, then month, never as strings', async () => {
  const latest = async (...periods) => {
    const tables = periods.map((y) => ({ y, s: 'made-up' }));
    return (await vintages((p) => (p === 'commodities/crude-oil.json' ? { tables } : undefined)))['made-up'];
  };
  for (const [periods, want] of [
    [['Oct 2026', 'Nov 2026'], 'Nov 2026'],
    [['Nov 2026', 'Oct 2026'], 'Nov 2026'],
    [['Nov 2026', '2027'], '2027'],
    [['2027', 'Nov 2026'], '2027'],
    [['2026', 'Jan 2026'], 'Jan 2026'],
    [['2025/26', '2025'], '2025/26'],
    [['2025', '2025/26'], '2025/26'],
    [['2025/26', '2026'], '2026'],
    // labels that are no period of a year or of a month are left to the figure itself
    [['1H25', 'FY2025', 'May and June 2026', 'Abc 2030', '2024'], '2024'],
  ]) {
    assert.equal(await latest(...periods), want, periods.join(' | '));
  }
});

test('every source of a reserves or capacity table of a commodity page has a year', async () => {
  const v = await vintages(served);
  const missing = [];
  let seen = 0;
  for (const name of fs.readdirSync(path.join(DATA, 'commodities'))) {
    if (!name.endsWith('.json') || name === 'index.json') continue;
    const doc = served(`commodities/${name}`);
    // the tables of the file itself and those it holds under `extra`
    for (const [key, table] of [...Object.entries(doc), ...(doc.extra ?? []).map((x) => [x.key, x.table])]) {
      if (!/^(.*-)?(reserves|capacity)$/.test(key) || !table?.s) continue;
      seen += 1;
      if (!v[table.s]) missing.push(`${name} ${key}: ${table.s}`);
    }
  }
  assert.ok(seen > 25, `${seen} reserves and capacity tables read`);
  assert.deepEqual(missing, []);
});
