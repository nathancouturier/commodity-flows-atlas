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
 * key (the view that arrives is then not the one the key asked for). A row leaves the document with its page when a page of another
 * kind opens, and the focus is then on nothing: it has not moved elsewhere, and the key still counts while nothing else has taken it.
 * There is one clock, here, for the pages and the drawers.
 *
 * What the Search's wish is for: the page of a result, and the price explorer for a price series. The view that opens takes the wish
 * (`takePageFocus`), and gives the focus only while it is free (`focusIdle(true)`): nothing holds it, or the Search does, the field having
 * closed with the choice. A focus that the visitor has moved since is left where it is.
 */
const WISH_MS = 20000;

let until = 0;

let lastActivation = -Infinity;
/**
 * Where the focus was when Enter or Space was pressed: the key stands for a view only while the focus is still there, or while nothing
 * holds it because this element has left the document.
 */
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

/**
 * True when Enter or Space was pressed within the last `ms`, nothing has ended it since, and the focus has not moved elsewhere: it is
 * where it was, or the element that held it has left the document (a row, with the page that another one replaces) and nothing else has it.
 */
export function keyboardActivated(ms = WISH_MS): boolean {
  if (performance.now() - lastActivation >= ms) return false;
  if (typeof document === 'undefined' || !heldBy || document.activeElement === heldBy) return true;
  return !heldBy.isConnected && focusIdle();
}

/**
 * Ends the key. The store calls it before it applies the address of a move in the history, or an edited one: its listener can be called
 * before the one above (Chromium calls the listeners of the window in the order in which they were added, captured or not), and the page
 * of that address would pass for the one that the key opened.
 */
export function endKey(): void {
  lastActivation = -Infinity;
}

/**
 * Gives `el` the focus in the first frame in which it can take it (a drawer that was closed is `visibility: hidden`
 * until it opens), for up to `ms`. Returns what cancels it.
 */
export function focusWhenVisible(el: HTMLElement, ms = 1000, still?: () => boolean): () => void {
  const from = performance.now();
  let id = 0;
  const tick = () => {
    if (!el.isConnected) return;
    // `still`: the visitor has not moved the focus since the view was asked for
    if (still && !still()) return;
    if (getComputedStyle(el).visibility === 'visible') el.focus({ preventScroll: true });
    else if (performance.now() - from < ms) id = requestAnimationFrame(tick);
  };
  id = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(id);
}

/**
 * Whether the focus is free for a view that was asked for: nothing holds it, or the body does. With `fromSearch`, the Search holds it too:
 * a result closes the field (and the phone's overlay), which leaves the focus nowhere, but a focus that is still in the field is the field's.
 */
export function focusIdle(fromSearch = false): boolean {
  const a = document.activeElement;
  return !a || a === document.body || (fromSearch && !!a.closest('.search'));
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
