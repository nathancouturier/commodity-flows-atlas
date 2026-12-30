/**
 * The words under a line of a country's lists, joined (src/components/views/rowNote.ts): `node --test web/scripts/row-note.test.mjs`.
 * A text that already ends with a full stop is not followed by a second one, over a table of cases and over every line of every country profile.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { joinRowNotes } from '../src/components/views/rowNote.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const profilesDir = path.join(here, '../../data/countries/profiles');

test('a text is followed by a full stop and a space, unless it ends with a full stop, an exclamation mark or a question mark', () => {
  const cases = [
    [['A note', 'A warning.'], 'A note. A warning.'],
    [['A note.', 'A warning.'], 'A note. A warning.'],
    [['A note!', 'A warning.'], 'A note! A warning.'],
    [['A note?', 'A warning.'], 'A note? A warning.'],
    [['Words', 'A note.', 'A warning.'], 'Words. A note. A warning.'],
    [['Words.', 'A note.', 'A warning'], 'Words. A note. A warning'],
    [['Words', 'A note (see above)', 'A warning'], 'Words. A note (see above). A warning'],
    [['Only one.'], 'Only one.'],
    [['A note', null, 'A warning.'], 'A note. A warning.'],
    [[null, undefined, '', 'A warning.'], 'A warning.'],
    [[null, 'A note.', undefined], 'A note.'],
    [[], ''],
  ];
  for (const [texts, want] of cases) assert.equal(joinRowNotes(texts), want, JSON.stringify(texts));
});

// The reference join, written here without the function under test: each text is followed by a full stop and a space unless it ends with one of . ! ?, the last
// is left as it is. Over every line of every country profile the function gives what this gives, whatever the notes of the data hold (a note that holds ".." or
// "..." itself, or a data set with no line that has both a note and a warning, is a finding about the data and not about the join).
const reference = (texts) => {
  const parts = texts.filter(Boolean);
  return parts.map((t, i) => (i < parts.length - 1 && !/[.!?]$/.test(t) ? `${t}.` : t)).join(' ');
};

test('every line of a country profile reads, once its sentence on a pair, its note and its warning are joined, as the reference join gives', () => {
  const files = fs.readdirSync(profilesDir).filter((f) => f.endsWith('.json'));
  assert.ok(files.length > 0, 'profiles read');
  for (const f of files) {
    const p = JSON.parse(fs.readFileSync(path.join(profilesDir, f), 'utf8'));
    for (const list of ['exports', 'imports', 'production', 'consumption', 'reserves']) {
      for (const e of p[list] ?? []) {
        assert.equal(joinRowNotes([e.pair, e.n, e.warn]), reference([e.pair, e.n, e.warn]), `${f} ${list} ${e.k}`);
      }
    }
  }
});

test('the reference join agrees with the function over the table of cases', () => {
  for (const texts of [['A note', 'A warning.'], ['A note.', 'A warning.'], ['A note..', 'A warning.'], ['A note...', null], [null, 'W'], ['Words', 'A note (see above)', 'A warning'], [], [null, undefined, '']]) {
    assert.equal(joinRowNotes(texts), reference(texts), JSON.stringify(texts));
  }
});

test('the view of a country joins the words under a line with this function', () => {
  const view = fs.readFileSync(path.join(here, '../src/components/views/CountryView.tsx'), 'utf8');
  assert.match(view, /import \{ joinRowNotes \} from '\.\/rowNote';/);
  assert.match(view, /const rowNote = \(x: \{ note: string \| null; past: boolean \}, e: ProfileEntry\) => joinRowNotes\(\[x\.note, x\.past \? null : e\.pair, e\.n, e\.warn\]\);/);
  assert.ok(!/\.filter\(Boolean\)\.join\('\. '\)/.test(view.slice(view.indexOf('const rowNote'), view.indexOf('const rowNote') + 300)), 'not the plain join');
});
