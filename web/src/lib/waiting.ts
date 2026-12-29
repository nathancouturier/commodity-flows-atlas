/**
 * Moves the sign of a page on its way (`Skeleton page` in components/ui.tsx): the mark draws itself, and again every MARK_EVERY_MS, until the page is there and takes the sign away.
 * The rules are in lib/markRules.ts and the movement in lib/brandMark.ts; this file only touches the page.
 */
import { MARK_EVERY_MS, MARK_MOVES } from './brandMark.ts';
import { ACTS, SLOW_RUN, signAt, sinceShown, slowRun, waitSince } from './markRules.ts';

/** The wait that goes on, or the last one: when it began, and when its sign left the page. */
const wait = { since: -Infinity, left: -Infinity };

/**
 * Starts the sign in `box`, which holds the mark, and returns what ends it. The sign shows once it is due (`data-on`) and then stands, whole, for as long as it is on the page.
 * What moves is the mark alone, and nothing of the page changes its place for it. A movement ends at once, with the mark whole, when the visitor acts, when the tab is hidden and when the device asks for less motion;
 * the next one begins at the next beat, if nothing speaks against it. Under reduced motion, in a hidden tab and while the opening is on the page none begins, and after slow frames none
 * begins any more. A frame is asked for only while the mark moves.
 */
export function startSign(box: HTMLElement): () => void {
  const mark = box.querySelector('svg')!;
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  let moves: Animation[] = [];
  let timer = 0;
  let frame = 0;
  let slow = false;

  // a mark without an animation is the whole mark: every piece moves to its place in the drawing
  const rest = () => {
    cancelAnimationFrame(frame);
    for (const m of moves) m.cancel();
    moves = [];
  };
  const draw = (at: number) => {
    rest();
    if (slow || calm.matches || document.hidden || document.getElementById('opening')) return;
    moves = MARK_MOVES.map((m) => {
      const a = mark.querySelector(`.${m.part}`)!.animate(m.frames, { duration: m.ms, delay: m.delay, easing: m.easing, fill: 'both' });
      a.currentTime = at;
      return a;
    });
    let last = 0;
    let run = 0;
    const watch = (t: number) => {
      run = last ? slowRun(run, t - last) : 0;
      last = t;
      if (run >= SLOW_RUN) {
        slow = true;
        rest();
      } else if (moves.some((m) => m.playState !== 'finished')) frame = requestAnimationFrame(watch);
    };
    frame = requestAnimationFrame(watch);
  };
  const beat = (at: number) => {
    // a timer comes late while the page is busy: a sign that takes the place of this one goes on from what is seen here
    wait.since = sinceShown(performance.now(), at);
    draw(at);
    timer = window.setTimeout(beat, MARK_EVERY_MS - at, 0);
  };
  const show = (at: number) => {
    box.dataset.on = '';
    beat(at);
  };

  const now = performance.now();
  wait.since = waitSince(now, wait);
  const { dueIn, at } = signAt(now, wait.since, MARK_EVERY_MS);
  if (dueIn > 0) timer = window.setTimeout(show, dueIn, 0);
  else show(at);

  const onHidden = () => document.hidden && rest();
  const onCalm = () => calm.matches && rest();
  for (const act of ACTS) window.addEventListener(act, rest, { capture: true, passive: true });
  document.addEventListener('visibilitychange', onHidden);
  calm.addEventListener('change', onCalm);
  return () => {
    rest();
    window.clearTimeout(timer);
    for (const act of ACTS) window.removeEventListener(act, rest, { capture: true });
    document.removeEventListener('visibilitychange', onHidden);
    calm.removeEventListener('change', onCalm);
    wait.left = performance.now();
  };
}
