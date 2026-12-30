/**
 * The clock that tells a key from a click (src/lib/pageFocus.ts): `node web/scripts/page-focus.test.mjs`.
 * A page or a drawer opened by Enter or Space takes the focus; one opened by a click does not. The module is read with no window
 * (a listener is only added where there is one), then again with a window that keeps the listener it is given, and once in one bundle
 * with the store, which hears the same moves in the history.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';
import { fakePage } from './fake-page.mjs';

/**
 * A made clock: `performance.now()` reads a counter that the test advances by hand, so that no result depends on how long the machine
 * takes between two statements (a real sleep and a 10 ms window fail on a loaded runner). Returns [advance, restore].
 */
function madeClock(start = 1000) {
  const real = Object.getOwnPropertyDescriptor(globalThis, 'performance');
  let t = start;
  Object.defineProperty(globalThis, 'performance', { value: { now: () => t }, configurable: true, writable: true });
  return [
    (ms) => {
      t += ms;
    },
    () => Object.defineProperty(globalThis, 'performance', real),
  ];
}

test('with no window the module loads, and nothing counts as a key press', async () => {
  assert.equal(typeof globalThis.addEventListener, 'undefined');
  const m = await import('../src/lib/pageFocus.ts?bare');
  assert.equal(m.keyboardActivated(), false);
  assert.equal(m.peekPageFocus(), false);
});

test('peekPageFocus reads the wish of the search field without using it up; takePageFocus uses it up', async () => {
  const m = await import('../src/lib/pageFocus.ts?wish');
  const [advance, restore] = madeClock();
  try {
    m.wantPageFocus();
    assert.equal(m.peekPageFocus(), true);
    assert.equal(m.peekPageFocus(), true);
    assert.equal(m.takePageFocus(), true);
    assert.equal(m.peekPageFocus(), false);
    assert.equal(m.takePageFocus(), false);
    m.wantPageFocus(0);
    assert.equal(m.peekPageFocus(), false, 'a wish that has lapsed');
    // the wish lapses by itself, after its own length
    m.wantPageFocus(20000);
    advance(19999);
    assert.equal(m.peekPageFocus(), true, 'one millisecond before it lapses');
    advance(1);
    assert.equal(m.peekPageFocus(), false, 'when it lapses');
    assert.equal(m.takePageFocus(), false, 'a lapsed wish is not taken');
  } finally {
    restore();
  }
});

/** A window that keeps the listeners it is given by type, and a document whose focus the test moves. Returns [listeners, doc, restore]. */
function fakeWindow() {
  const listeners = {};
  const doc = { activeElement: 'opener' };
  globalThis.addEventListener = (type, fn, capture) => {
    (listeners[type] ??= []).push({ fn, capture });
  };
  globalThis.document = doc;
  return [
    listeners,
    doc,
    () => {
      delete globalThis.addEventListener;
      delete globalThis.document;
    },
  ];
}

test('Enter and Space count as a key press for as long as the Search\'s wish, other keys do not, and a made window is respected', async () => {
  const [listeners, , restoreWindow] = fakeWindow();
  const [advance, restore] = madeClock();
  try {
    const m = await import('../src/lib/pageFocus.ts?window');
    assert.equal(listeners.keydown?.length, 1, 'one key listener');
    assert.equal(listeners.keydown[0].capture, true, 'captured, so that a handler that stops the event is still counted');
    const press = listeners.keydown[0].fn;
    assert.equal(m.keyboardActivated(), false);
    press({ key: 'a' });
    press({ key: 'Tab' });
    assert.equal(m.keyboardActivated(), false);
    press({ key: 'Enter' });
    assert.equal(m.keyboardActivated(), true);
    assert.equal(m.keyboardActivated(0), false, 'a window of nothing');
    advance(30);
    assert.equal(m.keyboardActivated(10), false, 'older than the window asked for');
    // a view can arrive long after the key (its code loads, the machine is slow): the same bound as the Search's wish, 20 s
    advance(1500);
    assert.equal(m.keyboardActivated(), true, 'a view that arrives 1.5 s after the key still takes the focus');
    advance(10000);
    assert.equal(m.keyboardActivated(), true, 'ten seconds after');
    advance(20000 - 30 - 1500 - 10000 - 1);
    assert.equal(m.keyboardActivated(), true, 'one millisecond inside the bound');
    advance(1);
    assert.equal(m.keyboardActivated(), false, 'at the bound');
    press({ key: ' ' });
    assert.equal(m.keyboardActivated(10), true);
    advance(9);
    assert.equal(m.keyboardActivated(10), true);
    advance(1);
    assert.equal(m.keyboardActivated(10), false);
    // the Search's wish and the key have the same bound
    m.wantPageFocus();
    press({ key: 'Enter' });
    advance(19999);
    assert.equal(m.peekPageFocus(), true);
    assert.equal(m.keyboardActivated(), true);
    advance(1);
    assert.equal(m.peekPageFocus(), false);
    assert.equal(m.keyboardActivated(), false);
  } finally {
    restore();
    restoreWindow();
  }
});

test('a press of the pointer, a move in the history and an edited address end the key: a click, a link or a restored address never takes the focus', async () => {
  for (const type of ['pointerdown', 'popstate', 'hashchange']) {
    const [listeners, , restoreWindow] = fakeWindow();
    const [advance, restore] = madeClock();
    try {
      const m = await import(`../src/lib/pageFocus.ts?ends-${type}`);
      assert.equal(listeners[type]?.length, 1, `one ${type} listener`);
      assert.equal(listeners[type][0].capture, true, `${type} is heard before any handler can stop it`);
      listeners.keydown[0].fn({ key: 'Enter' });
      advance(5000);
      assert.equal(m.keyboardActivated(), true, 'five seconds after the key');
      listeners[type][0].fn({});
      assert.equal(m.keyboardActivated(), false, `after a ${type}`);
      // a key pressed after it counts again
      listeners.keydown[0].fn({ key: 'Enter' });
      assert.equal(m.keyboardActivated(), true);
    } finally {
      restore();
      restoreWindow();
    }
  }
});

test('a view that arrives after the focus has moved elsewhere is not given the focus', async () => {
  const [listeners, doc, restoreWindow] = fakeWindow();
  const [advance, restore] = madeClock();
  try {
    const m = await import('../src/lib/pageFocus.ts?moved');
    doc.activeElement = 'prices-button';
    listeners.keydown[0].fn({ key: 'Enter' });
    advance(8000);
    assert.equal(m.keyboardActivated(), true, 'the focus is where the key left it');
    doc.activeElement = 'search-field';
    assert.equal(m.keyboardActivated(), false, 'the visitor has gone elsewhere');
    doc.activeElement = 'prices-button';
    assert.equal(m.keyboardActivated(), true, 'and is back');
    // with nothing focused when the key was pressed there is nothing to compare with
    doc.activeElement = null;
    listeners.keydown[0].fn({ key: 'Enter' });
    doc.activeElement = 'anything';
    assert.equal(m.keyboardActivated(), true);
  } finally {
    restore();
    restoreWindow();
  }
});

test('a row that has left the document with its page has not moved the focus: the key still counts while nothing else holds it', async () => {
  const [listeners, doc, restoreWindow] = fakeWindow();
  const [advance, restore] = madeClock();
  doc.body = { isConnected: true };
  const hold = (el) => (doc.activeElement = el);
  /** Enter or Space on a row that holds the focus. */
  const press = (key) => {
    const row = hold({ isConnected: true });
    listeners.keydown[0].fn({ key });
    return row;
  };
  /** A page of another kind replaces the one that the row is on: the row leaves the document, and the focus falls to the body. */
  const leave = (row) => {
    row.isConnected = false;
    hold(doc.body);
  };
  try {
    const m = await import('../src/lib/pageFocus.ts?removed');
    for (const key of ['Enter', ' ']) {
      const row = press(key);
      assert.equal(m.keyboardActivated(), true, 'the row holds the focus');
      hold(doc.body);
      assert.equal(m.keyboardActivated(), false, 'the row has lost the focus and is still on its page: the focus has moved');
      leave(row);
      assert.equal(m.keyboardActivated(), true, 'the row has left with its page, and nothing else holds the focus');
      hold(null);
      assert.equal(m.keyboardActivated(), true, 'nor does the body');
      hold({ isConnected: true });
      assert.equal(m.keyboardActivated(), false, 'the visitor has gone elsewhere meanwhile');
    }
    // the bound is the one of every key: the code of the page can arrive late
    leave(press('Enter'));
    advance(19999);
    assert.equal(m.keyboardActivated(), true, 'one millisecond inside the bound');
    advance(1);
    assert.equal(m.keyboardActivated(), false, 'at the bound');
    // and what ends a key ends it for a row that has left: a click never gives the focus
    for (const type of ['pointerdown', 'popstate', 'hashchange']) {
      leave(press('Enter'));
      assert.equal(m.keyboardActivated(), true);
      listeners[type][0].fn({});
      assert.equal(m.keyboardActivated(), false, `after a ${type}`);
    }
  } finally {
    restore();
    restoreWindow();
  }
});

/**
 * The store of the site and the clock of the keys in one bundle, on a page of stand-ins. Its window calls the listeners in the order in
 * which they were added, captured or not: so does Chromium for the events of the window itself, `popstate` and `hashchange` among them.
 */
async function storeAndClock(page, location) {
  const { outputFiles } = await build({
    stdin: {
      contents: "export * as store from './lib/store'; export * as focus from './lib/pageFocus'; export { effect } from '@preact/signals';",
      resolveDir: path.join(path.dirname(fileURLToPath(import.meta.url)), '../src'),
    },
    bundle: true,
    write: false,
    format: 'iife',
    globalName: 'mod',
    logLevel: 'error',
  });
  const globals = { ...page.globals, addEventListener: page.window.addEventListener, location, history: { state: null, pushState() {}, replaceState() {} } };
  return new Function(...Object.keys(globals), `${outputFiles[0].text}\nreturn mod;`)(...Object.values(globals));
}

test('Back, Forward and an edited address end the key before the page that they bring is shown, whichever listener is called first', async () => {
  for (const type of ['popstate', 'hashchange']) {
    for (const reversed of [false, true]) {
      const page = fakePage();
      const { document, window } = page;
      document.body = { isConnected: true };
      const location = { hash: '#sel=country:FRA', pathname: '/', search: '' };
      const { store, focus, effect } = await storeAndClock(page, location);
      assert.equal(window.heard.filter((h) => h.type === type).length, 2, `the store and the clock both hear ${type}`);
      if (reversed) window.heard.reverse();

      const row = { isConnected: true };
      document.activeElement = row;
      // the panel, at each change of page: the one on screen leaves the document, its row with it, and the one that comes asks whether a key opened it
      const asked = [];
      let drawn = false;
      const stop = effect(() => {
        const { id } = store.selection.value;
        if (drawn) {
          row.isConnected = false;
          document.activeElement = document.body;
          asked.push([id, focus.keyboardActivated()]);
        }
        drawn = true;
      });

      window.fire('keydown', { key: 'Enter' });
      store.select({ kind: 'commodity', id: 'steel' });
      page.pass(3000);
      // Back: the browser changes the address, then calls the listeners
      location.hash = '#sel=country:FRA';
      window.fire(type);
      assert.deepEqual(asked, [['steel', true], ['FRA', false]], `${type}, the listeners ${reversed ? 'in the other order' : 'in the order in which they were added'}`);
      stop();
    }
  }
});

test('the callers ask the one clock: pages and drawers by keyboardActivated, the heading follows the focus it was asked at', () => {
  const read = (rel) => fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), rel), 'utf8');
  assert.match(read('../src/components/Timeline.tsx'), /opened && el && keyboardActivated\(\)/);
  assert.match(read('../src/components/PriceDrawer.tsx'), /if \(opened && keyboardActivated\(\)\) return focusWhenVisible\(el\);/);
  const panel = read('../src/components/DetailPanel.tsx');
  assert.match(panel, /focusHeading\.current = !!selKey && !stepping && \(asked \|\| keyboardActivated\(\)\);\n\s+keyHeld\.current = document\.activeElement;\n\s+fromSearch\.current = asked;/);
  assert.match(panel, /if \(!keyHeld\.current \|\| document\.activeElement === keyHeld\.current \|\| \(fromSearch\.current && idle\(\)\)\) \{\n\s+h\.tabIndex = -1;/);
});

test('the Search\'s page is held back like the others: the focus is recorded for it too, and only the Search and the body count as "not moved"', () => {
  const panel = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '../src/components/DetailPanel.tsx'), 'utf8');
  // the focus is recorded in the task that renders the page (a layout effect), not after the next paint, which a busy map puts off by more than a second:
  // a Tab pressed meanwhile would be taken for where the focus was when the page was asked
  assert.match(panel, /useLayoutEffect\(\(\) => \{\n\s+\/\/ the previous \/ next event buttons/);
  // the focus is recorded whoever asked: no "asked ? null :" that would let the Search's page ignore a Tab pressed meanwhile
  assert.doesNotMatch(panel, /keyHeld\.current = asked/);
  assert.match(panel, /keyHeld\.current = document\.activeElement;/);
  // what counts as "the visitor has not moved the focus": nothing focused, the body, and for the Search's page the Search itself (not the phone's Search button:
  // a result closes the overlay and leaves the focus on the body, so a focus on that button is a Tab of the visitor)
  assert.match(panel, /const idle = \(\) => focusIdle\(fromSearch\.current\);/);
  // the loading heading replaced by the page's own: the same rule
  assert.match(panel, /if \(next && idle\(\)\) \{\n\s+next\.tabIndex = -1;/);
  // the classes it names are the Search's own
  const search = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '../src/components/Search.tsx'), 'utf8');
  assert.match(search, /<div class=\{`search\$\{over \? ' over' : ''\}`\}/);
  assert.doesNotMatch(panel, /search-tool/, 'the phone\'s Search button is not "still in the Search": a Tab from the body lands on it');
  // an Enter that waited for the index: the wish is made only if the focus is still in the Search or on nothing when the result comes
  assert.match(search, /if \(opts\[0\]\.page && focusIdle\(true\)\) wantPageFocus\(\);\n\s+opts\[0\]\.run\(\);/);
  // an Enter on a result of the list makes the wish at once, with the focus in the field
  assert.match(search, /if \(opts\[active\]\.page\) wantPageFocus\(\);\n\s+opts\[active\]\.run\(\);/);
});

test('focusIdle: nothing or the body is free; the Search is free only for a view the Search asked for; anything else is the visitor\'s', async () => {
  const [, doc, restoreWindow] = fakeWindow();
  globalThis.document.body = 'body';
  try {
    const m = await import('../src/lib/pageFocus.ts?idle');
    const inside = (cls) => ({ closest: (sel) => (sel === '.search' ? (cls === 'search' ? {} : null) : null) });
    doc.activeElement = null;
    assert.equal(m.focusIdle(), true, 'nothing holds the focus');
    doc.activeElement = 'body';
    assert.equal(m.focusIdle(), true, 'the body does');
    doc.activeElement = inside('search');
    assert.equal(m.focusIdle(), false, 'the Search holds it and nothing asked for a view');
    assert.equal(m.focusIdle(true), true, 'the Search holds it and the Search asked: the field is closing');
    doc.activeElement = inside('skip-link');
    assert.equal(m.focusIdle(true), false, 'a Tab has moved it to a control of the page');
  } finally {
    restoreWindow();
  }
});

test('focusWhenVisible gives up when the focus is no longer free, and does not give up when no guard is passed', () => {
  const read = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '../src/lib/pageFocus.ts'), 'utf8');
  assert.match(read, /export function focusWhenVisible\(el: HTMLElement, ms = 1000, still\?: \(\) => boolean\)/);
  assert.match(read, /if \(still && !still\(\)\) return;/);
});

test('a price series chosen with Enter in the Search asks for the explorer\'s focus with the same wish as a page: the explorer takes it in the task of the request, open or not', () => {
  const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), '../src');
  const drawer = fs.readFileSync(path.join(dir, 'components/PriceDrawer.tsx'), 'utf8');
  assert.match(drawer, /useLayoutEffect\(\(\) => \{\n\s+askedBySearch\.current = !!req && takePageFocus\(\);\n\s+\}, \[reqKey\]\);/, 'the wish is taken when the request arrives');
  assert.match(drawer, /if \(askedBySearch\.current\) \{\n\s+askedBySearch\.current = false;\n\s+return focusWhenVisible\(el, 1000, \(\) => focusIdle\(true\)\);\n\s+\}/, 'and gives the focus only while it is free');
  assert.match(drawer, /\}, \[open, reqKey\]\);/, 'also when the explorer is already open');
  // the Search makes the wish for every result that opens a page, a price series included (its item has no `page` flag of its own)
  const search = fs.readFileSync(path.join(dir, 'components/Search.tsx'), 'utf8');
  assert.match(search, /!it\.key\.startsWith\('route:finder-'\),\n\s+\);/, 'every result but a Route finder question asks');
  assert.match(search, /if \(opts\[active\]\.page\) wantPageFocus\(\);/);
  // a click makes no wish: the click handler of a row never calls wantPageFocus
  assert.doesNotMatch(search, /onClick=\{[^}]*wantPageFocus/);
});
