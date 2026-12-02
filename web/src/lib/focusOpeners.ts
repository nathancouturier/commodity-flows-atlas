/**
 * The control that Escape gives the focus back to when it closes a page or a drawer (App.tsx keeps one per panel, in a map).
 * Two small rules, kept here with no import so that scripts/focus-openers.test.mjs runs them as they are.
 */

/**
 * Remembers `el` as the opener of the panel `key`, or forgets the panel's opener when `skipped`: a panel that something the hook does
 * not record opened (a marker of the map, nothing, the page itself) must not inherit the control that opened an earlier one.
 */
export function rememberOpener<T>(openers: Map<string, T>, key: string, el: T | null | undefined, skipped: boolean): void {
  if (el && !skipped) openers.set(key, el);
  else openers.delete(key);
}

/** Forgets the opener of `key` if it is still `el`: a panel that opened again meanwhile keeps the opener it has. */
export function forgetOpener<T>(openers: Map<string, T>, key: string, el: T | undefined): void {
  if (openers.get(key) === el) openers.delete(key);
}

/**
 * Whether the element that holds the focus is no opener to go back to: nothing holds it, the body does, or it is part of the map but not a
 * marker (the canvas and its buttons are not a useful target; a marker is a control that was pressed, so Escape goes back to it).
 */
export function skipsOpener(el: { closest(selector: string): unknown } | null | undefined, body: unknown): boolean {
  if (!el || el === body) return true;
  return !!el.closest('.map-root') && !el.closest('.cp');
}

/**
 * Whether `el` is inside a layer that closes on its own Escape and keeps the press for itself: the Search, the About window, an open Controls
 * dropdown. A popover of the price explorer (the series picker, the Units window) listens to Escape on the document, before everything else,
 * and leaves the press to such a layer when the focus is in it.
 */
export function holdsOwnEscape(el: { closest(selector: string): unknown } | null | undefined): boolean {
  return !!el?.closest?.('.search, dialog.about, details.dd[open]');
}
