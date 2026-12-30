/**
 * The lanes of a port page (portUses of src/lib/infra.ts) and the check of the index they come from (validate-ports.mjs): a page that is several ports of
 * the lanes, such as Los Angeles and Long Beach, has the largest lanes of all of them. `node --test web/scripts/port-uses.test.mjs`.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { validatePorts } from './validate-ports.mjs';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../data');
const src = fs.readFileSync(new URL('../src/lib/infra.ts', import.meta.url), 'utf8');
// the module imports the page's data loader: the function alone is read out of it, its types taken off
const body = /export function portUses\([^)]*\): \{[^}]*\} \{\n([\s\S]*?)\n\}/.exec(src)[1];
const portUses = new Function('file', 'key', 'locode', body);

const file = {
  ports: [
    { id: 'USLAX', g: ['steel'], lane: 'steel:BRA-USA', lanes: ['steel:BRA-USA'], asset: 'port:la-lb' },
    { id: 'USLGB', g: ['crude-oil'], lane: 'crude-oil:IRQ-USA', lanes: ['crude-oil:IRQ-USA'], asset: 'port:la-lb' },
    { id: 'IDTPP', g: ['steel'], lane: 'steel:CHN-IDN', asset: 'port:jakarta' },
    { id: 'XXOLD', g: ['corn'], lane: null },
  ],
  assets: { 'port:la-lb': { g: ['crude-oil', 'steel'], lanes: ['crude-oil:IRQ-USA', 'steel:BRA-USA'] } },
};

test('the lanes of a page that is several ports, of a page whose code is not that of the lanes, of a code alone, and of none', () => {
  assert.deepEqual(portUses(file, 'port:la-lb', 'USLAX'), { lanes: ['crude-oil:IRQ-USA', 'steel:BRA-USA'], groups: ['crude-oil', 'steel'] });
  assert.deepEqual(portUses(file, 'port:jakarta', 'IDJKT'), { lanes: ['steel:CHN-IDN'], groups: ['steel'] });
  assert.deepEqual(portUses(file, 'port:other', 'XXOLD'), { lanes: [], groups: ['corn'] });
  assert.deepEqual(portUses(file, 'port:nowhere'), { lanes: [], groups: [] });
  assert.deepEqual(portUses(null, 'port:la-lb', 'USLAX'), { lanes: [], groups: [] });
});

test('of the data: the first lane of a page with several ports is the largest of all of them, and every port page finds the lanes of its row', () => {
  const doc = JSON.parse(fs.readFileSync(path.join(root, 'freight/ports.json'), 'utf8'));
  const flow = (id) => {
    const d = JSON.parse(fs.readFileSync(path.join(root, `freight/lanes/${id.split(':')[0]}.json`), 'utf8'));
    return d.lanes.find((l) => l.id === id).flow.v / (d.unit === 'kt' ? 1e3 : 1);
  };
  assert.ok(Object.keys(doc.assets).includes('port:los-angeles-long-beach'));
  for (const [key, a] of Object.entries(doc.assets)) {
    const rows = doc.ports.filter((p) => p.asset === key);
    assert.ok(rows.length > 1, key);
    const best = Math.max(...rows.flatMap((p) => p.lanes ?? []).map(flow));
    assert.equal(flow(a.lanes[0]), best, `${key}: ${a.lanes[0]}`);
    assert.deepEqual([...a.lanes].sort((x, y) => flow(y) - flow(x)), a.lanes, key);
    assert.deepEqual(portUses(doc, key, rows[0].id).lanes, a.lanes);
  }
  for (const p of doc.ports.filter((x) => x.asset && x.lane)) assert.ok(portUses(doc, p.asset).lanes.length > 0, p.asset);
});

test('a page that lists as many lanes as the index keeps says that they are the largest, and one with fewer that they are all', () => {
  const most = Number(/export const PORT_LANES = (\d+);/.exec(src)[1]);
  const builder = fs.readFileSync(new URL('../../pipeline/freight/build_port_index.py', import.meta.url), 'utf8');
  assert.equal(most, Number(/^LANES_PER_PORT = (\d+)/m.exec(builder)[1]));
  const note = new Function('PORT_LANES', `return ${/export const portLanesNote = \(shown: number\) =>\n([\s\S]*?);\n/.exec(src)[1].replace(/^\s*/, '(shown) => ')}`)(most);
  assert.equal(note(4), "The atlas's lanes that load or discharge here, largest first (Atlas estimate of the typical ports of each pair).");
  assert.equal(note(5), "The five largest of the atlas's lanes that load or discharge here (Atlas estimate of the typical ports of each pair).");
  // of the data: the lists are cut there and nowhere else, and the pages of Roberts Bank and of Maputo find the lanes of the code that the lanes give them
  const doc = JSON.parse(fs.readFileSync(path.join(root, 'freight/ports.json'), 'utf8'));
  assert.equal(Math.max(...doc.ports.map((p) => p.lanes?.length ?? 0)), most);
  assert.ok(portUses(doc, 'port:roberts-bank').lanes.includes('coal:USA-JPN'));
  assert.ok(portUses(doc, 'port:maputo', 'MZMAP').lanes.includes('alumina:AUS-MOZ'));
});

/** The errors of the check on the data with the index changed. */
function errorsWith(mutate) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ports-'));
  try {
    fs.mkdirSync(path.join(dir, 'freight'));
    for (const f of ['countries', 'freight/lanes', 'freight/pairs']) fs.symlinkSync(path.join(root, f), path.join(dir, f));
    const doc = JSON.parse(fs.readFileSync(path.join(root, 'freight/ports.json'), 'utf8'));
    mutate(doc);
    fs.writeFileSync(path.join(dir, 'freight/ports.json'), JSON.stringify(doc));
    const errors = [];
    validatePorts(dir, errors);
    return errors;
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
const key = 'port:los-angeles-long-beach';

test('the check of the index refuses a page of several ports with no lanes of its own, one that is a single port, and a first lane that is that of none of them', () => {
  assert.deepEqual(errorsWith(() => {}), []);
  const has = (mutate, words) => assert.ok(errorsWith(mutate).some((e) => e.includes(words)), words);
  has((d) => delete d.assets, `assets "${key}": the port page of`);
  has((d) => (d.assets['port:jakarta'] = d.assets[key]), 'assets "port:jakarta" is not the port page of several ports');
  // a lane that exists and that is the first lane of neither port, whatever the year of the files puts first
  has((d) => {
    const firsts = d.ports.filter((p) => p.asset === key).map((p) => p.lanes?.[0]);
    d.assets[key].lanes.unshift(d.ports.flatMap((p) => p.lanes ?? []).find((l) => !firsts.includes(l)));
  }, `assets "${key}": its first lane is the first lane of none of`);
  has((d) => d.assets[key].lanes.push('steel:AAA-BBB'), `assets "${key}": lane "steel:AAA-BBB" does not exist`);
});
