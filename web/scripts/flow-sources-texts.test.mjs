/**
 * The three texts that say where the flows between countries come from: the description of the "Physical flows" switch
 * (src/components/LayerSwitches.tsx), the family "Trade flows between countries" of the Data freshness tab (src/components/AboutFresh.tsx)
 * and the description of the Dataset in the structured data of the root document (web/index.html).
 * Customs data (CEPII BACI) is not the source of every flow: the Metallurgical coal page lists flows from other sources. The condition is read
 * from the page file, so the tests hold for whatever the yearly jobs leave: if a source other than BACI or the atlas appears in its flows, each
 * text must name the exception, and the freshness family must either follow the source's status key or say it is read by hand.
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

/** The description of the Dataset of the structured data of a document (any `application/ld+json` block, a graph or a single node), or null. */
function datasetDescription(html) {
  for (const m of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
    const doc = JSON.parse(m[1]);
    const node = [doc, ...(Array.isArray(doc['@graph']) ? doc['@graph'] : [])].find((n) => n && (n['@type'] === 'Dataset' || (Array.isArray(n['@type']) && n['@type'].includes('Dataset'))));
    if (node) return String(node.description ?? '');
  }
  return null;
}

/**
 * The places where a description names customs data (BACI) without the exception: each mention of BACI must stand in a parenthesis that names
 * metallurgical coal. With no source other than BACI and the atlas in the flows of the page there is nothing to name, and nothing to check.
 */
function flowsWithoutException(description, others) {
  if (!others.length) return [];
  const bad = [];
  for (const m of description.matchAll(/BACI/g)) {
    const open = description.lastIndexOf('(', m.index);
    const close = description.indexOf(')', m.index);
    const group = open >= 0 && close > m.index && !description.slice(open, m.index).includes(')') ? description.slice(open, close + 1) : '';
    if (!/metallurgical coal/i.test(group)) bad.push(`BACI at ${m.index} is not in a parenthesis that names metallurgical coal: "${description.slice(Math.max(0, m.index - 30), m.index + 40)}"`);
  }
  return bad;
}

test('the description of the Dataset of the root document: customs data, with the exception where the flows cite another source', () => {
  const description = datasetDescription(read('index.html'));
  assert.ok(description, 'the root document has a Dataset in its structured data');
  assert.deepEqual(flowsWithoutException(description, exporterSources), [], `the Dataset names customs data without the exception for ${exporterSources.join(', ')}`);
});

test('the check of the Dataset sees the exception removed and a page with none to name, on copies of the text in memory', () => {
  const html = read('index.html');
  const description = datasetDescription(html);
  assert.ok(description && /BACI/.test(description), 'the description names BACI');
  const others = ['eia-coal'];
  // as the document is, when it names the exception: nothing is wrong
  const named = description.replace(/\(CEPII BACI[^)]*\)/, '(CEPII BACI; metallurgical coal: EIA and the Queensland Government)');
  assert.deepEqual(flowsWithoutException(named, others), []);
  // the exception removed: it fails
  const removed = named.replace(/CEPII BACI; metallurgical coal: [^)]*/, 'CEPII BACI');
  assert.ok(!/metallurgical coal/i.test(removed.slice(removed.indexOf('BACI') - 20, removed.indexOf('BACI') + 20)));
  assert.equal(flowsWithoutException(removed, others).length, 1, 'the exception removed');
  // the name stands somewhere else in the text, not by BACI: it fails
  assert.equal(flowsWithoutException('Flows (CEPII BACI), and metallurgical coal from EIA.', others).length, 1, 'the name is not in the parenthesis of BACI');
  // a second mention of BACI without the exception: it fails
  assert.equal(flowsWithoutException(`${named} Trade is customs data (BACI).`, others).length, 1, 'a second mention');
  // no other source in the flows of the page: it passes
  assert.deepEqual(flowsWithoutException(removed, []), [], 'exporterSources empty');
  // a document with the node in a graph, as a single node, in a second block, or none
  const block = (o) => `<script type="application/ld+json">${JSON.stringify(o)}</script>`;
  assert.equal(datasetDescription(block({ '@type': 'Dataset', description: 'a' })), 'a');
  assert.equal(datasetDescription(block({ '@graph': [{ '@type': 'WebSite' }, { '@type': 'Dataset', description: 'b' }] })), 'b');
  assert.equal(datasetDescription(block({ '@type': 'WebSite' }) + block({ '@graph': [{ '@type': 'Dataset', description: 'c' }] })), 'c');
  assert.equal(datasetDescription(block({ '@type': 'WebSite' })), null);
});
