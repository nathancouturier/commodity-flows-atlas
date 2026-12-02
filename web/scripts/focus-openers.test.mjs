/**
 * The opener that Escape gives the focus back to (src/lib/focusOpeners.ts, used by useFocusReturn in src/App.tsx):
 * `node --test web/scripts/focus-openers.test.mjs`. A page that opens from somewhere the hook does not record (a marker of the map)
 * must not inherit the control that opened an earlier page.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { forgetOpener, holdsOwnEscape, rememberOpener, skipsOpener } from '../src/lib/focusOpeners.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');

test('a control that holds the focus when a panel opens is its opener', () => {
  const m = new Map();
  rememberOpener(m, 'detail', 'search-field', false);
  assert.equal(m.get('detail'), 'search-field');
  rememberOpener(m, 'detail', 'prices-button', false);
  assert.equal(m.get('detail'), 'prices-button', 'a later opening replaces it');
});

test('a panel opened from somewhere the hook skips has no opener, and drops the one an earlier panel left', () => {
  const m = new Map([['detail', 'search-field']]);
  // a marker of the map holds the focus (skipped), then nothing does, then the body
  rememberOpener(m, 'detail', 'marker', true);
  assert.equal(m.has('detail'), false, 'the marker is not recorded and the Search field of the page before is gone');
  m.set('detail', 'search-field');
  rememberOpener(m, 'detail', null, false);
  assert.equal(m.has('detail'), false, 'nothing holds the focus');
  m.set('detail', 'search-field');
  rememberOpener(m, 'detail', undefined, false);
  assert.equal(m.has('detail'), false);
  // another panel's entry is not touched
  const n = new Map([['prices', 'prices-button'], ['detail', 'x']]);
  rememberOpener(n, 'detail', 'marker', true);
  assert.equal(n.get('prices'), 'prices-button');
});

test('the focus is no opener when nothing holds it, the body does, or it is in the map and is not a marker', () => {
  const body = { closest: () => null };
  const el = (...inside) => ({ closest: (s) => (inside.includes(s) ? {} : null) });
  assert.equal(skipsOpener(null, body), true);
  assert.equal(skipsOpener(undefined, body), true);
  assert.equal(skipsOpener(body, body), true, 'the body');
  assert.equal(skipsOpener(el('.map-root'), body), true, 'the canvas or a button of the map');
  assert.equal(skipsOpener(el('.map-root', '.cp'), body), false, 'a marker of the map is a control that was pressed');
  assert.equal(skipsOpener(el(), body), false, 'a button of the page');
  assert.equal(skipsOpener(el('.cp'), body), false);
});

test('a closed panel\'s opener is forgotten only if it is still the one that was read', () => {
  const m = new Map([['detail', 'a']]);
  forgetOpener(m, 'detail', 'a');
  assert.equal(m.has('detail'), false);
  // the panel opened again between the close and the end of the task: its new opener stays
  const n = new Map([['detail', 'b']]);
  forgetOpener(n, 'detail', 'a');
  assert.equal(n.get('detail'), 'b');
  forgetOpener(n, 'prices', undefined);
  assert.equal(n.size, 1, 'no entry, nothing to forget');
});

test('the hook of App.tsx uses the rule: it records through rememberOpener and drops a closed panel at the end of the task', () => {
  const app = read('../src/App.tsx');
  const hook = app.slice(app.indexOf('function useFocusReturn()'), app.indexOf('function useEscape('));
  assert.match(app, /import \{ forgetOpener, rememberOpener, restoreFocus, skipsOpener \} from '\.\/lib\/focusOpeners';/);
  assert.match(hook, /rememberOpener\(openers, key, el, skipsOpener\(el, document\.body\)\);/);
  assert.doesNotMatch(hook, /openers\.set\(/, 'no entry is written except through the rule');
  // Escape closes the panel and reads its opener in the same task: the drop is a microtask
  assert.match(hook, /queueMicrotask\(\(\) => forgetOpener\(openers, key, el\)\);/);
  for (const [open, key] of [['s && !sel', 'detail'], ['p && !pd', 'prices'], ['t && !tl', 'history']]) {
    assert.ok(hook.includes(`if (${open}) grab('${key}');`), `${key}: grabbed when it opens`);
  }
  for (const [shut, key] of [['!s && sel', 'detail'], ['!p && pd', 'prices'], ['!t && tl', 'history']]) {
    assert.ok(hook.includes(`else if (${shut}) drop('${key}');`), `${key}: dropped when it closes`);
  }
  // the readers are unchanged: Escape reads the entry after it closed the panel
  assert.match(app, /select\(null\);\n\s+restoreFocus\('detail'\);/);
});

test('holdsOwnEscape: the Search, the About window and an open Controls dropdown keep their Escape; the explorer and the page do not', () => {
  // a made element that answers `closest` for the selector the module asks, with the classes of the places it is in
  const inside = (...places) => ({ closest: (sel) => (sel.split(',').map((x) => x.trim()).some((x) => places.includes(x)) ? {} : null) });
  assert.equal(holdsOwnEscape(inside('.search')), true);
  assert.equal(holdsOwnEscape(inside('dialog.about')), true);
  assert.equal(holdsOwnEscape(inside('details.dd[open]')), true);
  assert.equal(holdsOwnEscape(inside('.pd')), false, 'the explorer itself');
  assert.equal(holdsOwnEscape(inside()), false, 'the body');
  assert.equal(holdsOwnEscape(null), false);
  assert.equal(holdsOwnEscape(undefined), false);
  // the two popovers of the explorer ask it before they take the press, and the Units window also leaves it to the series picker when that is open
  const units = read('../src/components/PriceUnits.tsx');
  assert.match(units, /holdsOwnEscape\(e\.target as Element\)/);
  assert.match(units, /document\.querySelector\('\.pd-pop:not\(\.pdu-pop\)'\)/);
  assert.match(read('../src/components/PriceDrawer.tsx'), /holdsOwnEscape\(e\.target as Element\)/);
});
