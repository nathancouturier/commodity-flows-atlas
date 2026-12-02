/**
 * The hover texts of the infrastructure chips of the Controls panel ("Hide refineries", "Show LNG import"): the type's plural goes in the middle of
 * a sentence, so its first letter is lower case, except where the label starts with an acronym ("LNG export"). The components are read as text, and the
 * one-line function that makes the words is taken from the source and run, so that the test follows what the chips print.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const layers = read('../src/components/LayerSwitches.tsx');
const ui = read('../src/components/ui.tsx');

const infra = ui.slice(ui.indexOf('export const INFRA_META'), ui.indexOf('export const INFRA_ORDER'));
const plurals = [...infra.matchAll(/\bplural:\s*'([^']*)'/g)].map((m) => m[1]);

/** The function the chips use to put a plural in a sentence, taken from the source. */
function inSentence() {
  const m = /const inSentence = \(s: string\) => (\([^\n]*\));/.exec(layers);
  assert.ok(m, 'LayerSwitches.tsx has inSentence');
  return new Function('s', `return ${m[1].replace(/: string/g, '')};`);
}

test('the chips take their hover text through inSentence, and no chip title lower-cases the whole label', () => {
  assert.match(layers, /title=\{`\$\{on \? 'Hide' : 'Show'\} \$\{inSentence\(INFRA_META\[t\]\.plural\)\}`\}/, 'the title of a chip');
  assert.ok(!/plural\.toLowerCase\(\)/.test(layers), 'the whole label is not lower-cased');
});

test('each plural reads as a phrase in a hover text, and an acronym keeps its capitals', () => {
  assert.ok(plurals.length >= 8, 'the plurals were read from ui.tsx');
  const f = inSentence();
  for (const p of plurals) {
    const phrase = f(p);
    assert.equal(phrase.toLowerCase(), p.toLowerCase(), `${p}: only the case changes`);
    const acronym = /^[A-Z]{2}/.test(p);
    assert.equal(phrase, acronym ? p : p[0].toLowerCase() + p.slice(1), `${p}: ${phrase}`);
  }
  // the two that held an acronym read as the labels do
  assert.equal(`Hide ${f('LNG export')}`, 'Hide LNG export');
  assert.equal(`Show ${f('LNG import')}`, 'Show LNG import');
  assert.equal(`Hide ${f('Refineries')}`, 'Hide refineries');
  assert.equal(`Show ${f('Storage hubs')}`, 'Show storage hubs');
  assert.ok(plurals.includes('LNG export') && plurals.includes('LNG import'), 'the labels with an acronym are still there');
});
