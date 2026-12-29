/**
 * The movements that play once and stop: `node --test web/scripts/play-once.test.mjs`.
 *
 * The rules (src/lib/playRules.ts) are run as they are: when a movement may start, what the clock says of it, when frames that come slowly end
 * it. The part that touches the page (src/lib/playOnce.ts) is run on a page of stand-ins (fake-page.mjs): what ends a movement, and that
 * nothing is left of it afterwards, no frame, no timer and no listener.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SIGHT_WAIT_MS, SLOW_FRAMES, SLOW_FRAME_MS, START_WAIT_MS, askRun, mayStart, paceInOut, paceOut, paceShip, runFrame, unit } from '../src/lib/playRules.ts';
import { PRICE_LINE_MS } from '../src/lib/priceLine.ts';
import { LANE_MS, ROUTES_IN_MS, lanesMs } from '../src/map/laneDrawRules.ts';
import { PULSE, PULSE_WAIT_MS } from '../src/map/markerRules.ts';
import { VOYAGE } from '../src/map/voyageRules.ts';
import { fakePage, inPage } from './fake-page.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = path.join(here, '../src');
const read = (rel) => fs.readFileSync(path.join(src, rel), 'utf8');
const sourceFiles = (dir) =>
  fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? sourceFiles(path.join(dir, e.name)) : [path.join(dir, e.name)]));
const code = sourceFiles(src).filter((f) => /\.(ts|tsx)$/.test(f)).map((f) => [path.relative(src, f), fs.readFileSync(f, 'utf8')]);

/** Runs a movement of `ms` ms asked for at 0 over frames at these times: the moments it drew and the time at which it was over (null: not yet). */
function play(times, ms) {
  let run = askRun(0);
  const drawn = [];
  for (const t of times) {
    const f = runFrame(run, t, ms);
    run = f.run;
    if (f.over) return { drawn, over: t };
    drawn.push(f.at);
  }
  return { drawn, over: null };
}
const every = (step, until, from = step) => Array.from({ length: Math.ceil((until - from) / step) + 1 }, (_, i) => from + i * step);

// ---------------------------------------------------------------- the rules

test('a movement starts only on a device that does not ask for less motion and in a tab that is shown', () => {
  assert.equal(mayStart({ reduced: false, hidden: false }), true);
  assert.equal(mayStart({ reduced: true, hidden: false }), false);
  assert.equal(mayStart({ reduced: false, hidden: true }), false);
  assert.equal(mayStart({ reduced: true, hidden: true }), false);
});

test('a movement is timed by the clock: it ends at the same time with many frames and with few', () => {
  for (const step of [8, 16, 33, 60, 100]) {
    const { drawn, over } = play(every(step, 3000), 1000);
    // its clock starts with the first frame
    assert.ok(over >= step + 1000 && over < 2 * step + 1000, `frames of ${step} ms: over at ${over}`);
    assert.equal(drawn[0], 0);
    assert.ok(drawn.every((at, i) => at < 1000 && (i === 0 || at > drawn[i - 1])));
  }
});

test('three slow frames in a row end a movement at once, and two do not', () => {
  assert.equal(SLOW_FRAMES, 3);
  const slow = SLOW_FRAME_MS + 1;
  const quick = every(16, 160);
  assert.equal(play([...quick, 160 + slow, 160 + 2 * slow, 160 + 3 * slow], 60000).over, 160 + 3 * slow);
  // the first frame of a page that is busy is waited for, and the next ones count
  assert.equal(play([slow, 2 * slow, 3 * slow], 60000).over, null);
  assert.equal(play([slow, 2 * slow, 3 * slow, 4 * slow], 60000).over, 4 * slow);
  // a quick frame between them starts the count again
  assert.equal(play([...quick, 160 + slow, 160 + 2 * slow, 176 + 2 * slow, 176 + 3 * slow, 176 + 4 * slow], 60000).over, null);
  // a frame of exactly the limit is not a slow one
  assert.equal(play(every(SLOW_FRAME_MS, 3000), 60000).over, null);
});

test('a gap without a frame counts as the slow frames it had the time for: one as long as three of them ends a movement at once', () => {
  const quick = every(16, 160);
  const whole = SLOW_FRAMES * SLOW_FRAME_MS;
  assert.equal(play([...quick, 160 + whole], 60000).over, 160 + whole);
  assert.equal(play([...quick, 159 + whole, 175 + whole], 60000).over, null);
  // two at once and then one more
  assert.equal(play([...quick, 160 + 2 * SLOW_FRAME_MS, 161 + whole], 60000).over, 161 + whole);
  // before the first frame the wait at the start is not held against the device
  assert.equal(play([START_WAIT_MS + whole - 1, START_WAIT_MS + whole + 15], 60000).over, null);
  assert.equal(play([START_WAIT_MS + whole], 60000).over, START_WAIT_MS + whole);
});

test('a page that is busy at the start does not make a movement end late', () => {
  const first = START_WAIT_MS + 300;
  const run = runFrame(askRun(0), first, 1000);
  assert.equal(run.run.start, START_WAIT_MS);
  assert.deepEqual([run.at, run.over], [300, false]);
  assert.equal(runFrame(run.run, START_WAIT_MS + 1000, 1000).over, true);
});

test('a movement whose place cannot be seen waits: its clock starts with the first frame that shows it, and not after two seconds', () => {
  assert.equal(SIGHT_WAIT_MS, 2000);
  let run = askRun(0);
  // slow frames of a page that opens are not held against it
  for (const t of [16, 400, 800, 1200]) {
    const f = runFrame(run, t, 1000, false);
    assert.deepEqual([f.at, f.over, f.run.start], [0, false, null], `at ${t}`);
    run = f.run;
  }
  const first = runFrame(run, 1216, 1000);
  assert.deepEqual([first.at, first.over, first.run.start], [0, false, 1216]);
  // it has its whole time then, and what is seen once is not asked for again
  assert.equal(runFrame(first.run, 1300, 1000, false).at, 84);
  assert.equal(runFrame({ ...first.run, last: 2200 }, 2215, 1000).over, false);
  assert.equal(runFrame({ ...first.run, last: 2200 }, 2216, 1000).over, true);
  // a page that is busy when it can be seen at last does not make it end late
  assert.equal(runFrame(run, 1200 + START_WAIT_MS + 100, 1000).at, 100);
  assert.equal(runFrame(run, SIGHT_WAIT_MS - 1, 1000, false).over, false);
  assert.equal(runFrame(run, SIGHT_WAIT_MS, 1000, false).over, true);
  // one that comes after another movement says how long it waits
  assert.equal(runFrame(run, SIGHT_WAIT_MS, 1000, false, 6000).over, false);
  assert.equal(runFrame(run, 6000, 1000, false, 6000).over, true);
});

test('a pace leaves from 0, comes to 1 and never goes back', () => {
  for (const pace of [paceInOut, paceShip, paceOut]) {
    assert.equal(pace(0), 0);
    assert.equal(pace(1), 1);
    for (let i = 1; i <= 200; i++) assert.ok(pace(i / 200) > pace((i - 1) / 200), `${pace.name} at ${i / 200}`);
  }
  // slow at both ends for a lane and for the ship, slow at the end alone for the price line
  assert.ok(paceInOut(0.1) < 0.1 && paceInOut(0.9) > 0.9 && paceShip(0.1) < 0.1 && paceShip(0.9) > 0.9 && paceOut(0.1) > 0.1);
  assert.deepEqual([unit(-1), unit(0.25), unit(Infinity)], [0, 0.25, 1]);
});

// ---------------------------------------------------------------- on the page

/** A movement of 1,000 ms that runs on a new page: what it drew, how often it ended, and the function that ends it. */
async function started(change = () => {}, inSight, wait) {
  const page = fakePage();
  change(page);
  const { playOnce } = await inPage('lib/playOnce.ts', page);
  const seen = { drawn: [], ends: 0 };
  const how = [];
  const stop = playOnce({ ms: 1000, inSight, wait, draw: (at) => seen.drawn.push(at), end: (whole) => (seen.ends++, how.push(whole)) });
  return { page, seen, stop, how };
}
/** Nothing of a movement is left on the page: no frame that waits, no timer and no listener. */
function atRest(page, why) {
  assert.deepEqual([page.frames.size, page.timers.size, page.listeners()], [0, 0, 0], why);
}

test('a movement draws at each frame, ends once with its final state and leaves nothing on the page', async () => {
  const { page, seen, stop, how } = await started();
  assert.equal(seen.drawn.length, 0, 'nothing is drawn before the first frame');
  for (let i = 0; i < 100; i++) page.frame(16);
  assert.equal(seen.ends, 1);
  assert.deepEqual(how, [true], 'it is told that the movement ran for all its time');
  assert.equal(seen.drawn[0], 0);
  assert.ok(seen.drawn.length > 60 && seen.drawn.at(-1) < 1000);
  atRest(page, 'after the end');
  stop();
  assert.equal(seen.ends, 1, 'a movement that is over does not end again');
});

test('a click, a touch, the wheel and a key end a movement at once, without being stopped themselves', async () => {
  for (const act of ['pointerdown', 'touchstart', 'wheel', 'keydown']) {
    const { page, seen, how } = await started();
    const listener = page.window.heard.find((h) => h.type === act);
    assert.deepEqual(listener?.options, { capture: true, passive: true }, `${act}: heard before the page, and never held back`);
    page.frame();
    page.frame();
    page.window.fire(act, {
      preventDefault: () => assert.fail(`${act} is stopped`),
      stopPropagation: () => assert.fail(`${act} is kept from the page`),
    });
    assert.equal(seen.ends, 1, act);
    assert.deepEqual(how, [false], act);
    atRest(page, act);
  }
});

test('a tab that is hidden, a device that starts to ask for less motion and a page that is printed end a movement at once', async () => {
  const hidden = await started();
  hidden.page.frame();
  hidden.page.document.fire('visibilitychange');
  assert.equal(hidden.seen.ends, 0, 'the tab is still shown');
  hidden.page.document.hidden = true;
  hidden.page.document.fire('visibilitychange');
  assert.equal(hidden.seen.ends, 1);
  atRest(hidden.page, 'a hidden tab');

  const less = await started();
  less.page.frame();
  less.page.query.matches = true;
  less.page.query.fire('change');
  assert.equal(less.seen.ends, 1);
  atRest(less.page, 'less motion');

  const print = await started();
  print.page.frame();
  print.page.window.fire('beforeprint');
  assert.equal(print.seen.ends, 1);
  atRest(print.page, 'a page that is printed');
});

test('a movement waits while the opening covers the page or its place is not drawn, draws nothing meanwhile and then has its whole time', async () => {
  let land = false;
  for (const [why, change, show] of [
    ['the opening', (p) => (p.cover = {}), (p) => (p.cover = null)],
    ['the land', () => (land = false), () => (land = true)],
  ]) {
    const { page, seen } = await started(change, () => land || why === 'the opening');
    for (let i = 0; i < 100; i++) page.frame(16);
    assert.deepEqual(seen, { drawn: [], ends: 0 }, why);
    show(page);
    for (let i = 0; i < 62; i++) page.frame(16);
    assert.deepEqual([seen.drawn[0], seen.ends], [0, 0], why);
    page.frame(16);
    page.frame(16);
    assert.equal(seen.ends, 1, why);
    atRest(page, why);
  }
});

test('the wait has an end, and what ends a movement ends the wait before it', async () => {
  const never = () => false;
  const late = await started(undefined, never);
  for (let ms = 0; ms < SIGHT_WAIT_MS - 16; ms += 16) late.page.frame(16);
  assert.equal(late.seen.ends, 0);
  late.page.frame(16);
  assert.deepEqual([late.seen, late.how], [{ drawn: [], ends: 1 }, [false]], 'its final state, without the movement');
  atRest(late.page);
  // one that comes after another movement waits as long as it says
  const after = await started(undefined, never, 6000);
  for (let ms = 0; ms < 6000 - 16; ms += 16) after.page.frame(16);
  assert.equal(after.seen.ends, 0);
  after.page.frame(16);
  assert.deepEqual(after.seen, { drawn: [], ends: 1 });
  atRest(after.page);
  // a page that gives no frame any more
  const still = await started(undefined, never);
  still.page.frame();
  still.page.pass(START_WAIT_MS + 1000 + SLOW_FRAME_MS);
  assert.equal(still.seen.ends, 1);
  atRest(still.page);
  for (const [why, act] of [
    ['a press', (p) => p.window.fire('pointerdown')],
    ['a print', (p) => p.window.fire('beforeprint')],
    ['a hidden tab', (p) => ((p.document.hidden = true), p.document.fire('visibilitychange'))],
    ['less motion', (p) => p.query.fire('change')],
  ]) {
    const { page, seen } = await started(undefined, never);
    page.frame();
    act(page);
    assert.deepEqual(seen, { drawn: [], ends: 1 }, why);
    atRest(page, why);
  }
});

test('a pointer that moves and a panel that scrolls end nothing', async () => {
  const { page, seen } = await started();
  page.frame();
  for (const type of ['pointermove', 'mousemove', 'scroll', 'resize', 'keyup', 'pointerup']) {
    assert.equal(page.window.heard.some((h) => h.type === type), false, type);
    page.window.fire(type);
  }
  assert.equal(seen.ends, 0);
});

test('where a movement may not start its final state is there at once, and nothing runs', async () => {
  for (const change of [(p) => (p.query.matches = true), (p) => (p.document.hidden = true)]) {
    const { page, seen, how } = await started(change);
    assert.deepEqual([seen, how], [{ drawn: [], ends: 1 }, [false]]);
    atRest(page);
  }
});

test('frames that come slowly end a movement, and so does a page that gives no frame at all', async () => {
  const slow = await started();
  slow.page.frame();
  for (let i = 0; i < SLOW_FRAMES; i++) slow.page.frame(SLOW_FRAME_MS + 30);
  assert.deepEqual([slow.seen.ends, slow.how], [1, [false]]);
  assert.ok(slow.page.now() - 5000 < 1000, 'long before its time');
  atRest(slow.page);

  const none = await started();
  none.page.pass(START_WAIT_MS + 1000 + SLOW_FRAME_MS - 1);
  assert.equal(none.seen.ends, 0);
  none.page.pass(1);
  assert.equal(none.seen.ends, 1);
  atRest(none.page);
});

test('a movement that cannot be drawn leaves its final state', async (t) => {
  t.mock.method(console, 'warn', () => {});
  const page = fakePage();
  const { playOnce } = await inPage('lib/playOnce.ts', page);
  let ends = 0;
  playOnce({ ms: 1000, draw: () => { throw new Error('no canvas'); }, end: () => ends++ });
  page.frame();
  assert.equal(ends, 1);
  atRest(page);
});

// ---------------------------------------------------------------- on the site

test('every movement that plays once goes through playOnce', () => {
  const callers = code.filter(([f, t]) => f !== 'lib/playOnce.ts' && /\bplayOnce\(/.test(t)).map(([f]) => f).sort();
  assert.deepEqual(callers, ['components/PriceDrawer.tsx', 'map/laneDrawing.ts', 'map/modules/chokepoints.ts', 'map/voyageShip.ts']);
  // none of them runs a chain of frames of its own (the window of the prices asks for one frame, for a focus)
  for (const f of callers) assert.doesNotMatch(read(f), /requestAnimationFrame\((?!\(\) => rootRef\.)|setInterval/, f);
});

test('the setting for less motion and the hidden tab are read in one place for all of them', () => {
  for (const f of ['components/PriceDrawer.tsx', 'map/laneDrawing.ts', 'map/modules/chokepoints.ts', 'map/voyageShip.ts']) {
    assert.match(read(f), /\bcanPlay\(\)/, `${f} asks before it changes anything`);
    assert.doesNotMatch(read(f), /matchMedia|document\.hidden/, f);
  }
});

test('METHODOLOGY gives the times of the movements as the code has them', () => {
  const md = fs.readFileSync(path.join(here, '../../METHODOLOGY.md'), 'utf8').replace(/\s+/g, ' ');
  const s = (ms) => `${ms / 1000} seconds`;
  for (const sentence of [
    `each lane is drawn from its loading port to its discharge port in ${s(LANE_MS)}, the largest first, and the whole set in ${s(lanesMs(10_000))} at most`,
    `a small ship runs it once, in ${s(VOYAGE.run)}, after the camera has arrived`,
    `pulse ${['', 'once', 'twice'][PULSE.rings]}, once, when the passages first stand on the opening map`,
    `its curves are drawn from left to right in ${s(PRICE_LINE_MS)}`,
    `After ${['', 'one second', 'two seconds'][SIGHT_WAIT_MS / 1000]} of waiting the final state comes without the movement`,
    `they come in when the lanes are drawn, in ${s(ROUTES_IN_MS)}`,
    `The passages also wait while lanes are drawn and the routes come in, ${['', '', '', '', '', '', 'six'][PULSE_WAIT_MS / 1000]} seconds in all at most`,
    `${['', '', '', 'three'][SLOW_FRAMES]} frames in a row of more than ${SLOW_FRAME_MS} milliseconds`,
  ])
    assert.ok(md.includes(sentence), sentence);
});
