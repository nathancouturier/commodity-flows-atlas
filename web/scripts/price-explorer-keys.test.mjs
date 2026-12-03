/**
 * The keyboard and the focus of the price explorer's windows (source tests; the browser runs are the groups `escape`, `pricetool` and
 * `pricefocus` of scripts/guide-run.cjs): `node web/scripts/price-explorer-keys.test.mjs`.
 * The Units window takes the focus only where the visitor has not moved it; it closes with the row of buttons it hangs from; the
 * two small tables are asked for when the explorer opens; a row of the price board chosen with Enter gives the focus to the explorer;
 * and one Escape closes one layer when the explorer was open at load.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { restoreFocus } from '../src/lib/focusOpeners.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const units = read('../src/components/PriceUnits.tsx');
const drawer = read('../src/components/PriceDrawer.tsx');
const app = read('../src/App.tsx');

test('the Units window gives the focus to its first button only where the visitor has not moved it, by the rule of the pages', () => {
  assert.match(units, /import \{ focusIdle \} from '\.\.\/lib\/pageFocus';/, 'one rule: the pages\'');
  const effect = units.slice(units.indexOf('const ready = open'), units.indexOf('return (\n    <span class="pd-pick pd-units"'));
  assert.ok(effect.length > 100, 'the effect is found');
  assert.match(effect, /if \(!ready\) return;/);
  assert.match(effect, /if \(focusIdle\(\) \|\| a === button\.current \|\| pop\.current\?\.contains\(a\)\) pop\.current\?\.querySelector<HTMLElement>\('button'\)\?\.focus\(\{ preventScroll: true \}\);/, 'the Units button, the window, nothing or the body');
  assert.doesNotMatch(effect, /document\.body/, 'the rule of the body is the pages\', not a second copy');
  assert.equal(units.match(/\.focus\(/g)?.length, 2, 'two places give the focus: the first button when ready, the Units button when Escape closes');
});

test('the Units window closes when the board covers its row of buttons or the explorer closes, as it does when it has nothing to offer', () => {
  assert.match(units, /\/\*\* the row of buttons it hangs from is covered \(the price board\) or the explorer is closed: the window closes with it \*\/\s*\n\s*covered: boolean;/);
  assert.match(units, /useEffect\(\(\) => \{\s*if \(props\.disabled \|\| props\.covered\) setOpen\(false\);\s*\}, \[props\.disabled, props\.covered\]\);/);
  assert.match(drawer, /disabled=\{unitsDisabled\}\s*\n\s*covered=\{board \|\| !open\}/);
});

test('the two small tables are asked for when the explorer opens, and nowhere before it: the first view asks for neither', () => {
  assert.match(drawer, /useEffect\(\(\) => \{\s*if \(!open\) return;\s*setWantUnits\(true\);\s*setWantFx\(true\);\s*\}, \[open\]\);/);
  for (const f of ['../src/main.tsx', '../src/App.tsx', '../src/lib/store.ts', '../src/lib/data.ts', '../src/lib/view.ts']) assert.doesNotMatch(read(f), /price-tools\//, `${f} asks for neither table`);
  assert.equal(drawer.match(/price-tools\/units\.json/g)?.length, 1, 'one request for the units');
  assert.equal(drawer.match(/price-tools\/fx-monthly\.json/g)?.length, 1, 'one request for the rates');
  // the button is greyed, with its statement as its title, as soon as the table says there is nothing to offer
  assert.match(drawer, /const unitsDisabled = realOn \|\| \(!unitsOffered && !ccyAny\);/);
  assert.match(drawer, /'No charted series has another unit or another currency'/);
});

test('a row of the price board chosen with Enter closes the board and gives the focus to the explorer, by the rule of the Search\'s price results', () => {
  const row = drawer.slice(drawer.indexOf('<PriceBoard'), drawer.indexOf('</section>', drawer.indexOf('<PriceBoard')));
  assert.match(row, /const byKey = keyboardActivated\(\);/);
  assert.ok(row.indexOf('setBoard(false);') < row.indexOf('if (byKey && rootRef.current) focusWhenVisible(rootRef.current);'), 'after the board is told to close');
  assert.match(drawer, /import \{ focusIdle, focusWhenVisible, keyboardActivated, takePageFocus \} from '\.\.\/lib\/pageFocus';/);
  assert.match(drawer, /aria-label="Price explorer"\s*\n\s*aria-hidden=\{!open\}\s*\n\s*tabIndex=\{-1\}/, 'the region that takes the focus');
});

test('Escape in the explorer takes the press when it closes the explorer, so that the page behind it stays, and gives the focus back as App does', () => {
  const handler = drawer.slice(drawer.indexOf("if (e.key !== 'Escape' || e.defaultPrevented || (e.target as HTMLElement)?.closest?.('.pd-pop')) return;"), drawer.indexOf("window.addEventListener('keydown', onKey);"));
  assert.ok(handler.length > 200, 'the handler is found');
  // the board branch already took the press; the other branch takes it too
  assert.equal(handler.match(/e\.preventDefault\(\);/g)?.length, 2, 'both branches take the press');
  assert.match(handler, /\} else \{\s*\/\/[^\n]*\n\s*\/\/[^\n]*\n\s*e\.preventDefault\(\);\s*closePrices\(\);\s*restoreFocus\('prices'\);\s*\}/, 'taken before it closes, focus restored after');
  assert.match(drawer, /import \{ holdsOwnEscape, restoreFocus \} from '\.\.\/lib\/focusOpeners';/);
  // App.tsx leaves a press that was taken
  assert.match(app, /if \(e\.key !== 'Escape' \|\| e\.defaultPrevented\) return;/);
  assert.match(app, /close\(\);\s*else priceDrawer\.value = null;\s*restoreFocus\('prices'\);/);
  assert.doesNotMatch(app, /function restoreFocus/, 'one function, in the module both read');
});

test('restoreFocus gives the focus back in the next frame to the opener App recorded, and to nothing that is gone or was never recorded', () => {
  const calls = [];
  const frames = [];
  const saved = [globalThis.requestAnimationFrame, globalThis.__focusOpeners];
  globalThis.requestAnimationFrame = (f) => frames.push(f);
  try {
    const live = { isConnected: true, focus: () => calls.push('live') };
    const gone = { isConnected: false, focus: () => calls.push('gone') };
    globalThis.__focusOpeners = new Map([['prices', live], ['detail', gone]]);
    restoreFocus('prices');
    restoreFocus('detail');
    restoreFocus('history');
    assert.equal(frames.length, 1, 'one frame asked for: the connected opener');
    assert.deepEqual(calls, [], 'not in this task');
    frames[0]();
    assert.deepEqual(calls, ['live']);
    globalThis.__focusOpeners = undefined;
    restoreFocus('prices');
    assert.equal(frames.length, 1, 'no map, nothing asked');
  } finally {
    [globalThis.requestAnimationFrame, globalThis.__focusOpeners] = saved;
  }
});
