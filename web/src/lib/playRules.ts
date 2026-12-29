/**
 * The rules of the movements that play once and stop (the lines drawn from port to port, the ship of a selected lane, the passages under
 * alert, the price line), as values and pure functions: when one may start, what the clock says of it at each frame, when it is over, and
 * the pace of a movement. `playOnce.ts` carries them out on the page. No import, so that a node test runs this file as it is.
 */

/** A frame that comes more than this many ms after the one before it is a slow one (an Atlas convention: eight frames a second). A longer gap is as many slow frames as it had the time for. */
export const SLOW_FRAME_MS = 120;
/** This many slow frames in a row, or one gap as long as all of them, end a movement at once: on a slow device what it leads to comes before the movement. */
export const SLOW_FRAMES = 3;
/** The clock of a movement starts with its first frame, and at the latest this many ms after it was asked for or could last not be seen: a page that is busy at the start does not make it end late. Until then no frame is a slow one. */
export const START_WAIT_MS = 200;
/** A movement waits this long at most until what it moves on can be seen (the land of the map, a page that the opening covers), ms. After that its final state comes without it. */
export const SIGHT_WAIT_MS = 2000;

/** Whether a movement may start: never for a visitor whose device asks for less motion, and never in a tab that is not shown. */
export function mayStart(s: { reduced: boolean; hidden: boolean }): boolean {
  return !s.reduced && !s.hidden;
}

/** What a movement holds between two frames, times in ms of one clock: when it was asked for, when its clock started (null: not yet), when its last frame came (at first when it was asked for) and how many slow ones came in a row. */
export interface Run {
  asked: number;
  start: number | null;
  last: number;
  slow: number;
}

/** A movement asked for at `now`, which has drawn nothing yet. */
export function askRun(now: number): Run {
  return { asked: now, start: null, last: now, slow: 0 };
}

/**
 * One frame, at the time `now`, of a movement of `ms` ms: the run after it, how long it has run (0 to `ms`) and whether it is over. The time
 * comes from the clock and never from the number of frames, so that a movement with few frames ends as early as one with many. `inSight`:
 * whether what it moves on can be seen; until then its clock does not start, and it is over after `wait` ms.
 */
export function runFrame(run: Run, now: number, ms: number, inSight = true, wait = SIGHT_WAIT_MS): { run: Run; at: number; over: boolean } {
  if (run.start === null && !inSight) return { run: { ...run, last: now }, at: 0, over: now - run.asked >= wait };
  const start = run.start ?? Math.min(now, run.last + START_WAIT_MS);
  const gap = now - Math.max(run.last, start);
  const slow = gap > SLOW_FRAME_MS ? run.slow + Math.floor(gap / SLOW_FRAME_MS) : 0;
  const at = Math.min(ms, Math.max(0, now - start));
  return { run: { asked: run.asked, start, last: now, slow }, at, over: at >= ms || slow >= SLOW_FRAMES };
}

/** A number held between 0 and 1. */
export const unit = (x: number): number => Math.min(1, Math.max(0, x));

/** The pace of a line that is drawn: slow at both ends and fast between them (cubic). 0 gives 0, 1 gives 1. */
export function paceInOut(x: number): number {
  return x < 0.5 ? 4 * x * x * x : 1 - 4 * (1 - x) * (1 - x) * (1 - x);
}

/** The pace of the ship: slow at both ends, more even between them than `paceInOut` (quadratic). 0 gives 0, 1 gives 1. */
export function paceShip(x: number): number {
  return x < 0.5 ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);
}

/** The pace of the price line: fast at the start, slow at the end (quadratic). 0 gives 0, 1 gives 1. */
export function paceOut(x: number): number {
  return 1 - (1 - x) * (1 - x);
}
