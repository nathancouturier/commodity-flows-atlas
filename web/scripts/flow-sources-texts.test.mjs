/**
 * The two interface texts that say where the flows between countries come from: the description of the "Physical flows" switch
 * (src/components/LayerSwitches.tsx) and the family "Trade flows between countries" of the Data freshness tab (src/components/AboutFresh.tsx).
 * Customs data (CEPII BACI) is not the source of every flow: the Metallurgical coal page lists flows from other sources. The condition is read
 * from the page file, so the tests hold for whatever the yearly jobs leave: if a source other than BACI or the atlas appears in its flows, both
 * texts must name the exception, and the freshness family must either follow the source's status key or say it is read by hand.
 * `node --test web/scripts/flow-sources-texts.test.mjs`
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (...p) => fs.readFileSync(path.join(here, '..', ...p), 'utf8');
const json = (...p) => JSON.parse(read('..', ...p));

/** Sources other than customs data and the atlas's own estimates that the flows of the Metallurgical coal page cite. */
const exporterSources = [...new Set((json('data', 'commodities', 'met-coal.json').flows ?? []).map((f) => f.s))].filter((s) => s !== 'baci' && s !== 'atlas').sort();
const registry = new Map(json('data', 'sources.json').map((s) => [s.id, s]));
const statusKeys = new Set(Object.keys(json('data', '_status', 'updates.json').sources));

test('the page of metallurgical coal cites sources of the registry for its flows', () => {
  for (const id of exporterSources) assert.ok(registry.has(id), id);
});

test('the description of the Physical flows switch: customs data, with the exception where the flows cite another source', () => {
  const m = /id: 'flows', label: 'Physical flows', desc: '([^']+)'/.exec(read('src', 'components', 'LayerSwitches.tsx'));
  assert.ok(m, 'the entry of the flows layer');
  const desc = m[1];
  if (!/customs data/i.test(desc)) return;
  if (exporterSources.length) assert.match(desc, /customs data;[^)]*metallurgical coal/i, `"${desc}" names customs data without the exception for ${exporterSources.join(', ')}`);
});

test('the family of the Data freshness tab that holds the BACI job: customs data, with the exception where the flows cite another source', () => {
  const src = read('src', 'components', 'AboutFresh.tsx');
  const m = /\{ name: '([^']+)', keys: \[([^\]]*)\](?:, byHand: \{ what: '([^']+)', ids: \[([^\]]*)\] \})? \}/.exec(src.split('\n').find((l) => l.includes("'baci'") && l.includes('name:')));
  assert.ok(m, 'the family of the baci key');
  const [, name, keysText, what, idsText] = m;
  const list = (t) => [...(t ?? '').matchAll(/'([^']+)'/g)].map((x) => x[1]);
  const keys = list(keysText);
  const byHand = list(idsText);
  assert.ok(keys.includes('baci'));
  if (!exporterSources.length) return;
  assert.match(name, /customs data/i, 'the family says that the job it follows is customs data');
  for (const id of exporterSources) {
    assert.ok(keys.includes(id) || byHand.includes(id), `${id} is neither a key of the family nor named as read by hand`);
    // a source with a status entry is followed by its key, not described as read by hand
    assert.ok(!(statusKeys.has(id) && byHand.includes(id) && !keys.includes(id)), `${id} has a status entry: add its key to the family`);
  }
  for (const id of byHand) assert.ok(exporterSources.includes(id) && registry.has(id), `${id} is named as read by hand but the page does not cite it`);
  if (byHand.length) assert.ok(what && /not customs data/.test(src) && /read by hand/.test(src), 'the sentence of the family says so');
  // the sentence states the fact and ends: it does not send the reader to another tab (the dates of the files are in the table of the Sources tab)
  const sentence = /\$\{f\.byHand\.what\} are not customs data[^`]*`/.exec(src);
  assert.ok(sentence, 'the sentence of the family is built from `what` and the sources it names');
  assert.match(sentence[0], /, read by hand\.`$/, 'the sentence ends after "read by hand"');
  assert.ok(!/\btab\b/i.test(sentence[0]), 'the sentence names no tab');
});
