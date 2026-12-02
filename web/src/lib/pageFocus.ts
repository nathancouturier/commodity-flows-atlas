/**
 * "The next page that opens takes the focus to its heading." Said by the search field when a result is chosen with
 * Enter: the page may open long after the key (the map and the lazy view are busy first), so a timing rule cannot tell
 * it from a click. The wish lapses after a while, so that a page opened later by a click does not take the focus.
 *
 * The other way to tell a key from a click: a page or a drawer opened from the keyboard (Enter or Space on a marker, a
 * button or a row) takes the focus, so that the next Tab reads it; a click leaves the focus where it is. A page or a drawer
 * can arrive long after the key (the first opening of a view loads its code, and a slow machine is busy first), so Enter or
 * Space holds good for as long as the Search's wish does (WISH_MS), and for that long only while nothing has ended it: a press
 * of the pointer, a move in the history and an edited address end it, and so does a focus that has moved elsewhere since the
 * key (the view that arrives is then not the one the key asked for). There is one clock, here, for the pages and the drawers.
 */
const WISH_MS = 20000;

let until = 0;

let lastActivation = -Infinity;
/** Where the focus was when Enter or Space was pressed: the key stands for a view only while the focus is still there. */
let heldBy: Element | null = null;
if (typeof addEventListener === 'function') {
  addEventListener(
    'keydown',
    (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        lastActivation = performance.now();
        heldBy = typeof document === 'undefined' ? null : document.activeElement;
      }
    },
    true,
  );
  for (const type of ['pointerdown', 'popstate', 'hashchange']) addEventListener(type, () => (lastActivation = -Infinity), true);
}

/** True when Enter or Space was pressed within the last `ms`, nothing has ended it since, and the focus is where it was. */
export function keyboardActivated(ms = WISH_MS): boolean {
  if (performance.now() - lastActivation >= ms) return false;
  return typeof document === 'undefined' || !heldBy || document.activeElement === heldBy;
}

/**
 * Gives `el` the focus in the first frame in which it can take it (a drawer that was closed is `visibility: hidden`
 * until it opens), for up to `ms`. Returns what cancels it.
 */
export function focusWhenVisible(el: HTMLElement, ms = 1000): () => void {
  const from = performance.now();
  let id = 0;
  const tick = () => {
    if (!el.isConnected) return;
    if (getComputedStyle(el).visibility === 'visible') el.focus({ preventScroll: true });
    else if (performance.now() - from < ms) id = requestAnimationFrame(tick);
  };
  id = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(id);
}

/** Whether the wish of the search field stands, without using it up (`takePageFocus` does that). */
export function peekPageFocus(): boolean {
  return performance.now() < until;
}

export function wantPageFocus(ms = WISH_MS): void {
  until = performance.now() + ms;
}

/** True once for the page that opens while the wish stands. */
export function takePageFocus(): boolean {
  const yes = performance.now() < until;
  until = 0;
  return yes;
}
