/**
 * The rule that a method note is printed once on a page (src/lib/notesOnce.ts): how a note is cut in sentences, when two of them say the same, and
 * what several figures share. `node --test web/scripts/notes-once.test.mjs`.
 */
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { isSentence, joined, pieceKey, pieces, splitNotes } from '../src/lib/notesOnce.ts';

const texts = (t, opts) => pieces(t, opts).map((p) => p.text);

test('a note is cut at a semicolon, at a middle dot and after a full stop, never inside brackets', () => {
  assert.deepEqual(texts('CEPII BACI 2024, gross weight (HS 2601; 2602); world = sum of all reported flows · shares of the world. The rest is estimated'), [
    'CEPII BACI 2024, gross weight (HS 2601; 2602)', 'world = sum of all reported flows', 'shares of the world', 'The rest is estimated',
  ]);
});

test('a full stop inside an abbreviation, a number or a name does not end a sentence', () => {
  for (const t of ['i.e. 76.8 million USD per tonne', 'exports of the Dem. Rep. of the Congo', 'table No. 2 of the report', 'pigs, incl. HBI and DRI', 'J. Smith and Co. Ltd. of London']) assert.deepEqual(texts(t), [t], t);
  // a full stop before a small letter does not cut either: the next words belong to the sentence
  assert.deepEqual(texts('1.5% above that sum. see the table'), ['1.5% above that sum. see the table']);
});

test('a colon cuts only where it is asked for', () => {
  const t = 'the rounded world total is 1.5% above that sum: shares are computed on the sum';
  assert.deepEqual(texts(t), [t]);
  assert.deepEqual(texts(t, { colon: true }), ['the rounded world total is 1.5% above that sum', 'shares are computed on the sum']);
});

test('the pieces written again give the note back', () => {
  for (const t of ['a first clause; a second one · a third one. Then a sentence', 'only one', 'One. Two; three']) assert.equal(joined(pieces(t)), t);
  assert.equal(joined(pieces('a rule: 4 Mt', { colon: true })), 'a rule: 4 Mt');
  // a piece that has no text leaves no separator behind
  assert.equal(joined([{ text: 'one', sep: '' }, { text: ' ', sep: '; ' }, { text: 'two', sep: '; ' }]), 'one; two');
});

test('two sentences say the same when only the first capital or the final stop differs', () => {
  assert.equal(pieceKey('EU counted as one entity.'), pieceKey('EU counted as one entity'));
  assert.equal(pieceKey('The rest of the world'), pieceKey('the rest of the world.'));
  // an acronym is not a capital letter: it stays
  assert.notEqual(pieceKey('EU counted as one entity'), pieceKey('eU counted as one entity'));
  assert.notEqual(pieceKey('exports of 2023'), pieceKey('exports of 2024'));
});

test('six words make a sentence; a shorter piece may be said again', () => {
  assert.equal(isSentence('it is not established here'), false);
  assert.equal(isSentence('world is the sum of all flows'), true);
});

const WORLD = 'world = sum of all reported flows in the extract';
const EU = 'EU counted as one entity (intra-EU trade excluded)';

test('a sentence that two notes hold is taken out of both and returned once, with the notes it stands in', () => {
  const { own, shared } = splitNotes([`Exports, gross weight; ${WORLD}; ${EU}`, `Imports, gross weight; ${WORLD}; ${EU}`, 'Production of the mines']);
  assert.deepEqual(own, ['Exports, gross weight', 'Imports, gross weight', 'Production of the mines']);
  // neighbours of the same notes stay together
  assert.deepEqual(shared, [{ text: `${WORLD}; ${EU}`, at: [0, 1] }]);
});

test('sentences that are not in the same notes are returned apart', () => {
  const { own, shared } = splitNotes([`${WORLD}; ${EU}`, WORLD, EU]);
  assert.deepEqual(own, ['', '', '']);
  assert.deepEqual(shared, [{ text: WORLD, at: [0, 1] }, { text: EU, at: [0, 2] }]);
});

test('a few words that follow the shared sentence in every note go with it, others stay', () => {
  const s = 'the declaration of the exporter may be incomplete for the year';
  const same = splitNotes([`Exports; ${s}; not established here`, `Imports; ${s}; not established here`]);
  assert.deepEqual(same.shared, [{ text: `${s}; not established here`, at: [0, 1] }]);
  assert.deepEqual(same.own, ['Exports', 'Imports']);
  const other = splitNotes([`Exports; ${s}; about 4 Mt`, `Imports; ${s}; about 9 Mt`]);
  assert.deepEqual(other.shared, [{ text: s, at: [0, 1] }]);
  assert.deepEqual(other.own, ['Exports; about 4 Mt', 'Imports; about 9 Mt']);
});

test('a clause that speaks of the sentence before it stays with it, and goes with a shared one', () => {
  const it = 'it is not established here, and the atlas has no free source to measure it';
  const apart = [`cargoes declared under Oman may account for part of this volume; ${it}`, `cargoes declared under Yemen may account for part of this volume; ${it}`];
  assert.deepEqual(splitNotes(apart), { own: apart, shared: [] });
  const s = 'a change in the recorded origin of the cargoes is a plausible cause';
  assert.deepEqual(splitNotes([`Exports; ${s}; ${it}`, `Imports; ${s}; ${it}`]), { own: ['Exports', 'Imports'], shared: [{ text: `${s}; ${it}`, at: [0, 1] }] });
});

test('what is printed elsewhere is only taken out', () => {
  const { own, shared } = splitNotes([`Exports; ${WORLD}`, `Imports; ${WORLD}`], { skip: (x) => x === WORLD });
  assert.deepEqual(own, ['Exports', 'Imports']);
  assert.deepEqual(shared, []);
});

test('what follows a sentence that was taken out starts a sentence or a clause of its own', () => {
  const { own } = splitNotes([`Exports; ${WORLD}; Belarus is missing`, `Imports; ${WORLD}; belarus is missing here`]);
  assert.deepEqual(own, ['Exports. Belarus is missing', 'Imports; belarus is missing here']);
});

test('an empty note is an empty note', () => {
  assert.deepEqual(splitNotes([undefined, null, '']), { own: ['', '', ''], shared: [] });
});
