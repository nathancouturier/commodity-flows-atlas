/**
 * The section "Capacity, share of world" of a country page: its source line names Global Energy Monitor in full and says "data adapted" (the licence,
 * CC BY 4.0, asks for the credit and for the indication of a change; the atlas's lines are sums of the publisher's unit rows). The rows keep the short
 * name. The words come from src/lib/sourceCredit.ts, which the line of components/ui.tsx calls; the profile is the real file of Qatar.
 * The same files hold the order of the lines (in service before being built) and the note of Qatar's operating line.
 *
 *     node --test web/scripts/country-capacity.test.mjs
 *
 * Mutations caught: the short name "GEM" in the line, the words "data adapted" dropped, the year dropped, another source changed, the line no longer
 * written through `sourceCredit`, the construction line before the operating one, Ras Laffan's damage left off Qatar's operating line.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ADAPTED_SOURCE, sourceCredit } from '../src/lib/sourceCredit.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const profile = JSON.parse(fs.readFileSync(path.join(here, '../../data/countries/profiles/QAT.json'), 'utf8'));
const registry = JSON.parse(fs.readFileSync(path.join(here, '../../data/sources.json'), 'utf8'));
const lines = (profile.capacity ?? []).filter((e) => e.s === 'gem-ggit-lng');

test('the real profile of Qatar has LNG capacity lines of Global Energy Monitor, each with its year', () => {
  assert.ok(lines.length > 0);
  for (const e of lines) assert.ok(e.y, e.label);
});

test('the source line of the capacity section holds "Global Energy Monitor", the year and "data adapted", and not the abbreviation', () => {
  const years = [...new Set(lines.map((e) => String(e.y)))].sort();
  const { name, tail } = sourceCredit('gem-ggit-lng', 'GEM', years);
  const line = `Source: ${name}${tail}`;
  assert.match(line, /Global Energy Monitor/);
  assert.match(line, /adapted/);
  assert.equal(line, `Source: Global Energy Monitor, ${years.join(', ')}, data adapted`);
  assert.doesNotMatch(line, /\bGEM\b/);
  // the name is the registry's publisher
  assert.equal(registry.find((s) => s.id === 'gem-ggit-lng').publisher, ADAPTED_SOURCE['gem-ggit-lng']);
});

test('the profiles of Qatar and the United States print the operating line of each kind before the construction line', () => {
  for (const iso of ['QAT', 'USA']) {
    const p = JSON.parse(fs.readFileSync(path.join(here, `../../data/countries/profiles/${iso}.json`), 'utf8'));
    const labels = p.capacity.map((e) => e.label);
    const at = (l) => labels.indexOf(l);
    assert.ok(at('Liquefaction capacity (operating)') >= 0 && at('Liquefaction capacity (construction)') >= 0, iso);
    assert.ok(at('Liquefaction capacity (operating)') < at('Liquefaction capacity (construction)'), `${iso}: ${labels.join(', ')}`);
  }
});

test("Qatar's operating line names the damaged plant of the atlas's layer", () => {
  const line = lines.find((e) => e.label === 'Liquefaction capacity (operating)');
  assert.match(line.n ?? '', /Ras Laffan LNG.*damaged/);
});

test('the line of another source is what it was: the short name and the years', () => {
  assert.deepEqual(sourceCredit('baci', 'CEPII BACI', ['2024']), { name: 'CEPII BACI', tail: ' 2024' });
  assert.deepEqual(sourceCredit('baci', 'CEPII BACI', []), { name: 'CEPII BACI', tail: '' });
  assert.equal(sourceCredit('gem-ggit-lng', 'GEM', []).tail, ', data adapted');
});

test('the rows keep the short name, and the source line is written through sourceCredit', () => {
  const ui = fs.readFileSync(path.join(here, '../src/components/ui.tsx'), 'utf8');
  assert.match(ui, /'gem-ggit-lng': 'GEM'/);
  assert.match(ui, /import \{ sourceCredit \} from '\.\.\/lib\/sourceCredit'/);
  assert.match(ui, /const credit = sourceCredit\(e\.s, label, \[\.\.\.e\.ys\]\.sort\(\)\)/);
  assert.match(ui, /\{credit\.tail\}/);
  const view = fs.readFileSync(path.join(here, '../src/components/views/CountryView.tsx'), 'utf8');
  assert.match(view, /title="Capacity, share of world"[\s\S]{0,200}<EntryList key=\{id\} rows=\{p\.capacity!\}/);
});
