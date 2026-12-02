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

test('no line of a country profile reads with a doubled full stop once its note and warning are joined', () => {
  const files = fs.readdirSync(profilesDir).filter((f) => f.endsWith('.json'));
  assert.ok(files.length > 100, `${files.length} profiles read`);
  let joined = 0;
  for (const f of files) {
    const p = JSON.parse(fs.readFileSync(path.join(profilesDir, f), 'utf8'));
    for (const list of ['exports', 'imports', 'production', 'consumption', 'reserves']) {
      for (const e of p[list] ?? []) {
        const s = joinRowNotes([e.n, e.warn]);
        assert.ok(!/\.\./.test(s.replace(/\.\.\./g, '')), `${f} ${list} ${e.k}: ${s.slice(0, 80)}`);
        if (e.n && e.warn) {
          joined++;
          // the join keeps both texts whole
          assert.ok(s.startsWith(e.n) && s.endsWith(e.warn), `${f} ${list} ${e.k}`);
        }
      }
    }
  }
  assert.ok(joined > 0, 'a profile has a line with both a note and a warning');
});

test('the view of a country joins the words under a line with this function', () => {
  const view = fs.readFileSync(path.join(here, '../src/components/views/CountryView.tsx'), 'utf8');
  assert.match(view, /import \{ joinRowNotes \} from '\.\/rowNote';/);
  assert.match(view, /const rowNote = \(x: \{ note: string \| null \}, e: ProfileEntry\) => joinRowNotes\(\[x\.note, e\.n, e\.warn\]\);/);
  assert.ok(!/\.filter\(Boolean\)\.join\('\. '\)/.test(view.slice(view.indexOf('const rowNote'), view.indexOf('const rowNote') + 300)), 'not the plain join');
});
