/**
 * Plays a movement once and stops: the thin part that touches the page over the rules of `playRules.ts`. One chain of animation frames runs
 * while the movement waits to be seen and while it runs, and none afterwards. A movement ends at once, with its final state, at the first act
 * of the visitor (a click, the wheel, a touch, a key), when the tab is hidden, when the device starts to ask for less motion, when the page is
 * printed and when frames come slowly. The listeners only watch: no event is stopped and no focus is taken.
 */
import { SLOW_FRAME_MS, START_WAIT_MS, askRun, mayStart, runFrame } from './playRules';

const lessMotion = (): MediaQueryList => window.matchMedia('(prefers-reduced-motion: reduce)');

/** Whether a movement may start now (`mayStart`): the setting and the tab are read at each call. */
export function canPlay(): boolean {
  return mayStart({ reduced: lessMotion().matches, hidden: document.hidden });
}

/** The acts of the visitor that end a movement. A `scroll` event is not one of them: the page also scrolls its own panels. */
const ACTS = ['pointerdown', 'touchstart', 'wheel', 'keydown'] as const;

/** Calls `stop` at the first thing that ends a movement other than its own clock. Returns the function that stops watching. */
export function onInterruption(stop: () => void): () => void {
  const query = lessMotion();
  const watch = { capture: true, passive: true };
  const onHidden = () => {
    if (document.hidden) stop();
  };
  for (const act of ACTS) window.addEventListener(act, stop, watch);
  document.addEventListener('visibilitychange', onHidden);
  query.addEventListener('change', stop);
  window.addEventListener('beforeprint', stop);
  return () => {
    for (const act of ACTS) window.removeEventListener(act, stop, watch);
    document.removeEventListener('visibilitychange', onHidden);
    query.removeEventListener('change', stop);
    window.removeEventListener('beforeprint', stop);
  };
}

/** The sheet that the opening of the atlas lays over the page (`#opening`, taken away at its end): what moves under it is not seen. */
export const covered = (): boolean => document.querySelector('#opening:not([hidden])') !== null;

export interface Movement {
  /** how long it runs, ms */
  ms: number;
  /** whether what it moves on can be seen, looked at once a frame until it can: the clock starts then */
  inSight?: () => boolean;
  /** how long it waits for that at most, ms: `SIGHT_WAIT_MS`, or more for one that comes after another movement */
  wait?: number;
  /** draws the moment `at` ms after its start; never called before it starts, nor for the final state */
  draw?: (at: number) => void;
  /** puts the final state in place; called once, however the movement ends. `whole`: it ran for all its time */
  end: (whole: boolean) => void;
}

/**
 * Plays a movement: `draw` at each frame, then `end` once. Where it may not start, `end` is called at once and nothing else happens. While the
 * opening covers the page, or `inSight` says no, it waits; whatever ends a movement ends the wait too. Returns the function that ends it
 * before its time (a second call does nothing).
 */
export function playOnce({ ms, inSight, wait, draw, end }: Movement): () => void {
  if (!canPlay()) {
    end(false);
    return () => undefined;
  }
  let over = false;
  let raf = 0;
  let timer = 0;
  let unwatch = () => {};
  const finish = (whole: boolean) => {
    if (over) return;
    over = true;
    cancelAnimationFrame(raf);
    clearTimeout(timer);
    unwatch();
    end(whole);
  };
  const stop = () => finish(false);
  // a page that gives no frame at all ends it on time too
  const endInTime = () => {
    clearTimeout(timer);
    timer = window.setTimeout(stop, START_WAIT_MS + ms + SLOW_FRAME_MS);
  };
  let run = askRun(performance.now());
  const frame = () => {
    const f = runFrame(run, performance.now(), ms, run.start !== null || (!covered() && (inSight?.() ?? true)), wait);
    run = f.run;
    if (f.over) return finish(f.at >= ms);
    if (run.start === null) endInTime();
    else {
      try {
        draw?.(f.at);
      } catch (e) {
        // a movement that cannot be drawn leaves the final state, never a part of it
        console.warn('a movement was stopped', e);
        return stop();
      }
    }
    if (!over) raf = requestAnimationFrame(frame);
  };
  unwatch = onInterruption(stop);
  endInTime();
  raf = requestAnimationFrame(frame);
  return stop;
}
