/**
 * The atlas's own country names: every code of the NAME_FIX table of pipeline/geo/build_countries.mjs has exactly that name in
 * data/countries/index.json, which is what the search, the map names and the country pages display:
 * `node --test web/scripts/country-names.test.mjs`. The table is read out of the builder's source; the builder itself reads
 * raw/ and is not run here.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const text = (rel) => fs.readFileSync(path.join(repo, rel), 'utf8');

function nameFix() {
  const src = text('pipeline/geo/build_countries.mjs');
  const literal = /const NAME_FIX = \{([^}]*)\};/.exec(src);
  assert.ok(literal, 'the NAME_FIX table is in the builder');
  const entries = [...literal[1].matchAll(/\b([A-Z]{3}):\s*(?:'([^']*)'|"([^"]*)")/g)];
  return Object.fromEntries(entries.map((m) => [m[1], m[2] ?? m[3]]));
}

const fix = nameFix();
const index = new Map(JSON.parse(text('data/countries/index.json')).map((c) => [c.c, c.name]));

test('the table is read whole: one entry per code, none lost to the pattern', () => {
  const body = /const NAME_FIX = \{([^}]*)\};/.exec(text('pipeline/geo/build_countries.mjs'))[1];
  const codes = [...body.matchAll(/\b([A-Z]{3}):/g)].map((m) => m[1]);
  assert.ok(codes.length > 0);
  assert.deepEqual(Object.keys(fix).sort(), [...new Set(codes)].sort());
});

test('every code of the table has exactly its name in the country index', () => {
  for (const [code, name] of Object.entries(fix)) {
    assert.ok(index.has(code), `${code} is in the index`);
    assert.equal(index.get(code), name, code);
  }
});

test('São Tomé and Príncipe carries the accent of Príncipe, in the table and in the index', () => {
  assert.ok(fix.STP?.includes('Príncipe'), 'the table names STP with the accent');
  assert.ok(index.get('STP')?.includes('Príncipe'), 'the index names STP with the accent');
});
