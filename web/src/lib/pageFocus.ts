/**
 * "The next page that opens takes the focus to its heading." Said by the search field when a result is chosen with
 * Enter: the page may open long after the key (the map and the lazy view are busy first), so a timing rule cannot tell
 * it from a click. The wish lapses after a while, so that a page opened later by a click does not take the focus.
 *
 * The other way to tell a key from a click: a page or a drawer opened from the keyboard (Enter or Space on a marker, a
 * button or a row) takes the focus, so that the next Tab reads it; a click leaves the focus where it is. Enter or Space
 * within the last 1.5 s is what tells the two apart, since a selection can come from anywhere (Back, a pasted link, the
 * timeline). There is one clock, here, for the pages and the drawers.
 */
let until = 0;

let lastActivation = -Infinity;
if (typeof addEventListener === 'function') {
  addEventListener(
    'keydown',
    (e) => {
      if (e.key === 'Enter' || e.key === ' ') lastActivation = performance.now();
    },
    true,
  );
}

/** True when Enter or Space was pressed within the last `ms`. */
export function keyboardActivated(ms = 1500): boolean {
  return performance.now() - lastActivation < ms;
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

export function wantPageFocus(ms = 20000): void {
  until = performance.now() + ms;
}

/** True once for the page that opens while the wish stands. */
export function takePageFocus(): boolean {
  const yes = performance.now() < until;
  until = 0;
  return yes;
}
