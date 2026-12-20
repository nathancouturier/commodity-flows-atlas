/**
 * How the "What changed" list of the About window says what a source's data reach (dataToWords in src/lib/status.ts, mirrored by data_to_words in
 * pipeline/common/changes.py, tested in pipeline/tests/test_changes.py): a day and a month as dates, a year alone for a source kept by edition as its
 * edition, any other value, or none, as a new release. The shapes are the ones that data/_status/updates.json records.
 *
 *     node --test web/scripts/what-changed-words.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'what-changed-words-'));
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
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const { dataToWords } = await import(out);

test('a day, a month, a year alone, a value that is none of them and no value give each their words', () => {
  assert.equal(dataToWords('eia-spot', '2026-11-17'), 'data to 17 Nov 2026');
  assert.equal(dataToWords('bls', '2026-10'), 'data to Oct 2026');
  assert.equal(dataToWords('usgs-mcs', '2026'), 'the 2026 edition');
  assert.equal(dataToWords('usda-psd', '2027'), 'new release');
  assert.equal(dataToWords('bls', '2026'), 'new release');
  assert.equal(dataToWords('bls', '2026-13'), 'new release');
  assert.equal(dataToWords('bls', 'not a date'), 'new release');
  assert.equal(dataToWords('baci', null), 'new release');
  assert.equal(dataToWords('baci', undefined), 'new release');
});

test('every shape of data_to that the status file records has words, and a year alone never reads as a date that the data reach', () => {
  const doc = JSON.parse(fs.readFileSync(path.join(here, '../../data/_status/updates.json'), 'utf8'));
  const shapes = new Set();
  for (const [key, e] of Object.entries(doc.sources)) {
    const words = dataToWords(key, e.data_to);
    assert.ok(typeof words === 'string' && words.length > 0, key);
    if (/^\d{4}$/.test(String(e.data_to ?? ''))) {
      shapes.add('year');
      assert.ok(!words.startsWith('data to'), `${key}: ${words}`);
    } else if (/^\d{4}-\d{2}-\d{2}/.test(String(e.data_to ?? ''))) shapes.add('day');
    else if (/^\d{4}-\d{2}$/.test(String(e.data_to ?? ''))) shapes.add('month');
  }
  // A rule of the kinds of source that every job keeps, not a state that a monthly update moves: the annual job writes the largest marketing year of
  // the USDA file and the year of the USGS edition as a year alone (pipeline/annual/update_annual.py), the weekly jobs a day or a month. A new edition
  // changes the year, never its shape.
  assert.deepEqual([...shapes].sort(), ['day', 'month', 'year'], 'the status file records the three shapes');
});
