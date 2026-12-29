/**
 * When the two movements of the mark start, wait and stop: the opening (scripts/opening.mjs) and the waiting sign (lib/waiting.ts). How the mark moves is in lib/brandMark.ts.
 * Pure and import-free: the build, scripts/opening.test.mjs and scripts/waiting-sign.test.mjs run this file as it is.
 */

/** What a visitor does that ends a movement at once. The page hears each of them as if nothing moved: the listeners take nothing from it. */
export const ACTS = ['pointerdown', 'touchstart', 'wheel', 'keydown'];

/** A device is too slow for a movement when SLOW_RUN frames in a row take longer than SLOW_FRAME_MS each: the movement then ends at once. */
export const SLOW_FRAME_MS = 120;
export const SLOW_RUN = 3;

/** How many slow frames in a row there are once a frame has taken `ms`, after `run` of them. */
export function slowRun(run: number, ms: number): number {
  return ms > SLOW_FRAME_MS ? run + 1 : 0;
}

/**
 * The opening, in milliseconds from the first frame that shows the mark. The mark draws itself (MARK_MOVES) and the name comes under it; at `flyAt` the mark leaves for its place in
 * the top bar while the name and the paper fade, and the flight ends the opening: 1.6 seconds in all. A bar that is not there yet at `flyAt` is waited for, and the mark
 * then draws itself again every MARK_EVERY_MS. An application that has not started after `wordsAt` leaves the page to its words (the block `#intro` of scripts/site-build.mjs).
 */
export const OPENING = {
  markPx: 104,
  name: { delay: 420, ms: 420 },
  flyAt: 1120,
  flight: 480,
  nameOut: { delay: 0, ms: 160 },
  paperOut: { delay: 60, ms: 420 },
  wordsAt: 6000,
} as const;

/** The waiting sign shows after this long, so a page that arrives sooner does not flash it. */
export const SIGN_AFTER_MS = 150;

/**
 * Two signs are one wait when the second takes the place of the first this quickly: a page asks for its code and then for its figures, and each of the two waits draws a sign
 * of its own. The visitor sees one sign that goes on.
 */
export const SAME_WAIT_MS = 100;

/** When the wait of a sign that is put on the page at `now` began: with the wait before it, when that one left the page a moment ago, and otherwise now. */
export function waitSince(now: number, last: { since: number; left: number }): number {
  return now - last.left <= SAME_WAIT_MS ? last.since : now;
}

/** Where the sign of a wait that began at `since` is at `now`: how long until it shows, and once it shows the moment of its movement, which begins again `every` ms. */
export function signAt(now: number, since: number, every: number): { dueIn: number; at: number } {
  const shown = now - since - SIGN_AFTER_MS;
  return shown < 0 ? { dueIn: -shown, at: 0 } : { dueIn: 0, at: shown % every };
}

/** The same read the other way: when the wait began of a sign that is at the moment `at` of its movement. A sign that shows late, because the page is busy, is counted from what is seen of it. */
export function sinceShown(now: number, at: number): number {
  return now - SIGN_AFTER_MS - at;
}
