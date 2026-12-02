/**
 * The clock that tells a key from a click (src/lib/pageFocus.ts): `node web/scripts/page-focus.test.mjs`.
 * A page or a drawer opened by Enter or Space takes the focus; one opened by a click does not. The module is read with no window
 * (a listener is only added where there is one), then again with a window that keeps the listener it is given.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';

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

test('the callers ask the one clock: pages and drawers by keyboardActivated, the heading follows the focus it was asked at', () => {
  const read = (rel) => fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), rel), 'utf8');
  for (const f of ['../src/components/PriceDrawer.tsx', '../src/components/Timeline.tsx']) assert.match(read(f), /opened && el && keyboardActivated\(\)/, f);
  const panel = read('../src/components/DetailPanel.tsx');
  assert.match(panel, /focusHeading\.current = !!selKey && !stepping && \(asked \|\| keyboardActivated\(\)\);\n\s+keyHeld\.current = asked \? null : document\.activeElement;/);
  assert.match(panel, /if \(!keyHeld\.current \|\| document\.activeElement === keyHeld\.current\) \{\n\s+h\.tabIndex = -1;/);
});
