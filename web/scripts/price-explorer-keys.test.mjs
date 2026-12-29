/**
 * The keyboard and the focus of the price explorer's windows (source tests; the browser runs are the groups `escape`, `pricetool` and
 * `pricefocus` of scripts/guide-run.cjs): `node web/scripts/price-explorer-keys.test.mjs`.
 * A window (Options, the notes) takes the focus only where the visitor has not moved it; it closes with the row of buttons it hangs from; the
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
const pop = read('../src/components/PricePop.tsx');
const drawer = read('../src/components/PriceDrawer.tsx');
const app = read('../src/App.tsx');

test('a window gives the focus to its first control, or to itself when it holds none, only where the visitor has not moved it, by the rule of the pages', () => {
  assert.match(pop, /import \{ focusIdle \} from '\.\.\/lib\/pageFocus';/, 'one rule: the pages\'');
  const effect = pop.slice(pop.indexOf('const ready = open'), pop.indexOf('return (\n    <span class="pd-pick pd-popper"'));
  assert.ok(effect.length > 100, 'the effect is found');
  assert.match(effect, /if \(!ready\) return;/);
  assert.match(effect, /if \(focusIdle\(\) \|\| a === button\.current \|\| pop\.current\?\.contains\(a\)\) \(pop\.current\?\.querySelector<HTMLElement>\('button:not\(:disabled\)'\) \?\? pop\.current\)\?\.focus\(\{ preventScroll: true \}\);/, 'its button, the window, nothing or the body');
  assert.doesNotMatch(effect, /document\.body/, 'the rule of the body is the pages\', not a second copy');
  assert.equal(pop.match(/\.focus\(/g)?.length, 2, 'two places give the focus: the window when it is placed, its button when Escape closes it');
  assert.match(pop, /role="dialog"\s*\n\s*aria-label=\{props\.name\}\s*\n\s*tabIndex=\{-1\}/, 'the window can take the focus');
});

test('one window at a time, which closes when the board covers the row of buttons or the explorer closes', () => {
  assert.match(drawer, /const \[pop, setPop\] = useState<'options' \| 'notes' \| null>\(null\);/);
  assert.match(drawer, /useEffect\(\(\) => \{\s*if \(board \|\| !open\) setPop\(null\);\s*\}, \[board, open\]\);/);
  for (const w of ['options', 'notes']) assert.match(drawer, new RegExp(`open=\\{pop === '${w}'\\}\\s*\\n\\s*onToggle=\\{\\(on\\) => setPop\\(on \\? '${w}' : null\\)\\}`), w);
});

test('the button of the options shows, while its window is closed, that something in it differs from how the explorer opens', () => {
  assert.match(drawer, /const optionsOn = \(indexed && !allDeviation\) \|\| !showEvents \|\| realOn \|\| logOn \|\| avgOn \|\| Object\.keys\(unitsOn\)\.length > 0 \|\| ccyOn;/);
  assert.match(drawer, /active=\{optionsOn\}/);
  assert.match(pop, /data-active=\{props\.active \? 'true' : undefined\}/);
  assert.match(read('../src/styles/drawers.css'), /\.pd-opts-btn\[data-active\] \{/);
});

test('the full height button is a toggle that a closed explorer forgets, and a phone, whose explorer already has that height, has none', () => {
  assert.match(drawer, /class="pd-close pd-size"\s*\n\s*aria-label="Full height"\s*\n\s*aria-pressed=\{tall\}/);
  assert.match(drawer, /if \(open\) return;\s*setBoard\(false\);\s*setTall\(false\);/);
  assert.match(drawer, /\$\{tall \? ' pd-full' : ''\}/);
  const css = read('../src/styles/drawers.css');
  assert.match(css, /\.app \.pd\.pd-full \{\s*top: calc\(var\(--top-h\) \+ var\(--gap\) \* 2\);/, 'from the top bar down');
  assert.match(css, /@media \(max-width: 760px\), \(max-height: 500px\) \{\s*\.pd-size \{\s*display: none;/);
});

test('the two small tables are asked for when the explorer opens, and nowhere before it: the first view asks for neither', () => {
  assert.match(drawer, /useEffect\(\(\) => \{\s*if \(!open\) return;\s*setWantUnits\(true\);\s*setWantFx\(true\);\s*\}, \[open\]\);/);
  for (const f of ['../src/main.tsx', '../src/App.tsx', '../src/lib/store.ts', '../src/lib/data.ts', '../src/lib/view.ts']) assert.doesNotMatch(read(f), /price-tools\//, `${f} asks for neither table`);
  assert.equal(drawer.match(/price-tools\/units\.json/g)?.length, 1, 'one request for the units');
  assert.equal(drawer.match(/price-tools\/fx-monthly\.json/g)?.length, 1, 'one request for the rates');
  // the window says so in a sentence as soon as the table says there is nothing to offer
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
