/**
 * Tests of scripts/validate-owners.mjs: a company list and a site list may not name different owners for the same mine.
 * Each rule of the header of that file has a case that passes and a case that is refused; the last case runs the check on
 * the published lists.
 *
 *     node web/scripts/validate-owners.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { ownerConflicts, siteNames, validateOwners } from './validate-owners.mjs';

const data = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data');
const site = (o) => ({ id: 'x', type: 'mine', name: 'Collahuasi', k: ['copper'], operator: 'Anglo American (44%), Glencore (44%) and Mitsui & Co. (12%)', ...o });
const entry = (o) => ({ name: 'Glencore', detail: 'Mines in Chile', ...o });
const run = (c, sites = [site()], k = 'copper', opts = {}) => ownerConflicts({ [k]: { producers: [c] } }, sites, opts);

test('a company that names a mine is among its owners', () => {
  assert.deepEqual(run(entry({ detail: 'Collahuasi (Chile)' })), { problems: [], compared: 1 });
  const r = run(entry({ name: 'Teck Resources', detail: 'Collahuasi (Chile)' }));
  assert.equal(r.problems.length, 1);
  assert.match(r.problems[0], /"Teck Resources" names Collahuasi/);
});

test('the figure of an entry is read too, and a text that names no site compares nothing', () => {
  assert.equal(run(entry({ name: 'Teck Resources', detail: 'Mines in Chile', fig: { what: 'copper production', n: 'of which Collahuasi 100 kt' } })).problems.length, 1);
  assert.deepEqual(run(entry()), { problems: [], compared: 0 });
});

test('only the sites of the same commodity are compared', () => {
  assert.equal(run(entry({ name: 'Teck Resources', detail: 'Collahuasi (Chile)' }), [site()], 'zinc').compared, 0);
});

test('the parent of an entry may be the owner that the site names', () => {
  const s = site({ name: 'Las Bambas', operator: 'Minera Las Bambas S.A. (China Minmetals 62.5%, CITIC Metal 15%)' });
  assert.deepEqual(run(entry({ name: 'MMG', parent: 'China Minmetals (67.49%)', detail: 'Las Bambas (Peru)' }), [s]).problems, []);
  assert.equal(run(entry({ name: 'MMG', detail: 'Las Bambas (Peru)' }), [s]).problems.length, 1);
});

test('a share of the entry is one of the shares of the site; 100% is a basis', () => {
  assert.deepEqual(run(entry({ detail: '44% interest in Collahuasi' })).problems, []);
  assert.match(run(entry({ detail: '40% interest in Collahuasi' })).problems[0], /gives 40% for Collahuasi/);
  assert.match(run(entry({ detail: 'Collahuasi at 40%' })).problems[0], /gives 40%/);
  assert.deepEqual(run(entry({ detail: 'Collahuasi 500 kt at 100%; 22.5% of Antamina' })).problems, []);
});

test('a site the entry calls a former one may not name the company', () => {
  const niger = site({ name: 'SOMAIR (Arlit)', k: ['uranium'], operator: 'State of Niger (state company TSUMCO)' });
  const orano = { name: 'Orano', detail: 'SOMAIR (Niger), its former subsidiary, was nationalised in June 2025' };
  assert.deepEqual(run(orano, [niger], 'uranium'), { problems: [], compared: 1 });
  assert.match(run(orano, [{ ...niger, operator: 'Orano (63.4%) and Sopamin (36.6%)' }], 'uranium').problems[0], /calls SOMAIR \(Arlit\) a former site/);
  assert.match(run({ name: 'Orano', detail: 'SOMAIR (Niger)' }, [niger], 'uranium').problems[0], /does not name the company/);
  assert.deepEqual(run({ name: 'Orano', detail: 'Canada; SOMAIR (Niger) until 2025' }, [niger], 'uranium').problems, []);
});

test('a place and the former name of the company are not a site', () => {
  const s = site({ name: 'Adaro', k: ['copper'], operator: 'Another Co' });
  assert.equal(run(entry({ detail: 'formerly Adaro Energy' }), [s]).compared, 0);
  const boke = site({ name: 'Boké', operator: 'Another Co' });
  assert.equal(run(entry({ detail: 'the Boké region of Guinea' }), [boke]).compared, 0);
  assert.equal(run(entry({ detail: 'Boké (Guinea)' }), [boke]).problems.length, 1);
});

test('where several sites bear a name, one of them must name the company', () => {
  const two = [site({ id: 'a', name: 'Norte / Sur', operator: 'Glencore' }), site({ id: 'b', name: 'Norte', operator: 'Another Co' })];
  assert.deepEqual(run(entry({ detail: 'Norte' }), two).problems, []);
  assert.equal(run(entry({ name: 'Teck Resources', detail: 'Norte' }), two).problems.length, 1);
});

test('the names of a site: its name without its kind, the names in brackets, the company that runs it', () => {
  assert.deepEqual(siteNames(site({ name: 'Boké bauxite mine', operator: 'X' })), ['boke']);
  assert.deepEqual(siteNames(site({ name: 'Mount Whaleback (Newman)', operator: 'BHP' })), ['mount whaleback', 'newman']);
  assert.deepEqual(siteNames(site({ name: 'Pulau Bukom (Aster)', operator: 'Aster Chemicals and Energy (Chandra Asri 80%, Glencore 20%)' })), ['pulau bukom', 'aster chemicals and energy']);
  assert.deepEqual(siteNames(site({ name: 'Elkview', operator: 'Elk Valley Resources (Glencore 77%, Nippon Steel 20%, POSCO 3%)' })), ['elkview', 'elk valley resources']);
  assert.deepEqual(siteNames(site({ name: 'Chile', operator: 'X' }), new Set(['chile'])), []);
});

test('the published lists hold no conflict, and enough names are compared for the check to mean something', () => {
  const errors = [];
  const compared = validateOwners(data, errors);
  assert.deepEqual(errors, []);
  assert.ok(compared >= 60, `only ${compared} names of a site were found in the company lists`);
});

test('a folder without the company list is left to the other checks', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'owners-test-'));
  assert.equal(validateOwners(dir, []), 0);
  fs.rmSync(dir, { recursive: true });
});
