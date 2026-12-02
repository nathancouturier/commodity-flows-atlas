/**
 * The clock that tells a key from a click (src/lib/pageFocus.ts): `node web/scripts/page-focus.test.mjs`.
 * A page or a drawer opened by Enter or Space takes the focus; one opened by a click does not. The module is read with no window
 * (a listener is only added where there is one), then again with a window that keeps the listener it is given.
 */
import assert from 'node:assert/strict';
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

test('Enter and Space within 1.5 s count as a key press, other keys and a longer wait do not', async () => {
  const seen = [];
  globalThis.addEventListener = (type, fn, capture) => seen.push({ type, fn, capture });
  const [advance, restore] = madeClock();
  try {
    const m = await import('../src/lib/pageFocus.ts?window');
    assert.equal(seen.length, 1, 'one listener');
    assert.equal(seen[0].type, 'keydown');
    assert.equal(seen[0].capture, true, 'captured, so that a handler that stops the event is still counted');
    const press = seen[0].fn;
    assert.equal(m.keyboardActivated(), false);
    press({ key: 'a' });
    press({ key: 'Tab' });
    assert.equal(m.keyboardActivated(), false);
    press({ key: 'Enter' });
    assert.equal(m.keyboardActivated(), true);
    assert.equal(m.keyboardActivated(0), false, 'a window of nothing');
    advance(30);
    assert.equal(m.keyboardActivated(10), false, 'older than the window asked for');
    assert.equal(m.keyboardActivated(1500), true);
    advance(1469);
    assert.equal(m.keyboardActivated(), true, 'one millisecond inside the default window');
    advance(1);
    assert.equal(m.keyboardActivated(), false, 'at the end of the default window');
    press({ key: ' ' });
    assert.equal(m.keyboardActivated(10), true);
    advance(9);
    assert.equal(m.keyboardActivated(10), true);
    advance(1);
    assert.equal(m.keyboardActivated(10), false);
  } finally {
    restore();
    delete globalThis.addEventListener;
  }
});
