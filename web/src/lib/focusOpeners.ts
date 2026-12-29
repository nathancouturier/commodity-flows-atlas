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
 * dropdown. A popover of the price explorer (the series picker, the Options and notes windows) listens to Escape on the document, before everything else,
 * and leaves the press to such a layer when the focus is in it.
 */
export function holdsOwnEscape(el: { closest(selector: string): unknown } | null | undefined): boolean {
  return !!el?.closest?.('.search, dialog.about, details.dd[open]');
}

/**
 * Gives the focus back to the opener App.tsx recorded for the panel `key`, in the next frame, if it is still on the page. The opener map is
 * App's (`window.__focusOpeners`); a panel that was open at load has none and the focus stays where it is.
 */
export function restoreFocus(key: string): void {
  const el = ((globalThis as any).__focusOpeners as Map<string, HTMLElement> | undefined)?.get(key);
  if (el && el.isConnected) requestAnimationFrame(() => el.focus());
}
