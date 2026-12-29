/**
 * Tests of what stands where something is on its way: `node --test web/scripts/waiting-sign.test.mjs`.
 *
 * A page on its way shows the mark, which draws itself again and again (lib/waiting.ts); a block of a page that is open shows grey lines that do not move. The rules of time are pure
 * (lib/markRules.ts) and are run as they are. `startSign` is run on small stand-ins for the page, the frames and the clock (motion-stand-ins.mjs), so that when it shows, when it moves and what
 * is left of it are held to the millisecond. Where each of the two stands is read as text.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MARK_EVERY_MS, MARK_MOVES, MARK_MS } from '../src/lib/brandMark.ts';
import { ACTS, SAME_WAIT_MS, SIGN_AFTER_MS, SLOW_FRAME_MS, SLOW_RUN, signAt, sinceShown, slowRun, waitSince } from '../src/lib/markRules.ts';
import { Clock, El, Target } from './motion-stand-ins.mjs';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (...p) => fs.readFileSync(path.join(WEB, ...p), 'utf8');

// ---------------------------------------------------------------- the rules of time

test('a sign shows after its delay and then stands in the movement at the moment its wait has reached', () => {
  assert.ok(SIGN_AFTER_MS >= 100 && SIGN_AFTER_MS <= 250, 'long enough that a quick page does not flash it, short enough that a click seems answered');
  assert.deepEqual(signAt(1000, 1000, 1500), { dueIn: SIGN_AFTER_MS, at: 0 });
  assert.deepEqual(signAt(1000 + SIGN_AFTER_MS - 1, 1000, 1500), { dueIn: 1, at: 0 });
  assert.deepEqual(signAt(1000 + SIGN_AFTER_MS, 1000, 1500), { dueIn: 0, at: 0 });
  assert.deepEqual(signAt(1000 + SIGN_AFTER_MS + 1600, 1000, 1500), { dueIn: 0, at: 100 });
  for (const at of [0, 100, 1499]) assert.deepEqual(signAt(5000, sinceShown(5000, at), 1500), { dueIn: 0, at }, 'and a wait can be read from the moment of its sign');
});

test('a sign that follows another one at once goes on with its wait, and one that comes later begins its own', () => {
  assert.equal(waitSince(5000, { since: 4200, left: 5000 }), 4200);
  assert.equal(waitSince(5000 + SAME_WAIT_MS, { since: 4200, left: 5000 }), 4200);
  assert.equal(waitSince(5001 + SAME_WAIT_MS, { since: 4200, left: 5000 }), 5001 + SAME_WAIT_MS);
  assert.equal(waitSince(20, { since: -Infinity, left: -Infinity }), 20, 'the first one');
});

test('slow frames are counted in a row', () => {
  let run = 0;
  const counts = [130, 130, 16, 130, 130, 130].map((ms) => (run = slowRun(run, ms)));
  assert.deepEqual(counts, [1, 2, 0, 1, 2, 3]);
  assert.equal(slowRun(2, SLOW_FRAME_MS), 0, 'a frame of the limit is not slow');
});

// ---------------------------------------------------------------- the sign on a page

const GLOBALS = ['window', 'document', 'performance', 'requestAnimationFrame', 'cancelAnimationFrame'];
let runs = 0;

/** Runs `body` with a page of stand-ins in the place of the browser's, and a module of its own: the wait before is remembered between the signs of one page only. */
async function onPage(o, body) {
  const kept = GLOBALS.map((g) => [g, Object.getOwnPropertyDescriptor(globalThis, g)]);
  const clock = new Clock();
  clock.now = 10_000;
  const media = Object.assign(new Target(), { matches: !!o.calm });
  const page = { clock, media, opening: !!o.opening };
  const set = {
    window: Object.assign(new Target(), { matchMedia: (q) => { assert.equal(q, '(prefers-reduced-motion: reduce)'); return media; }, setTimeout: (f, ms, ...a) => clock.timer(() => f(...a), ms), clearTimeout: (id) => clock.timers.delete(id) }),
    document: Object.assign(new Target(), { hidden: !!o.hidden, getElementById: (id) => (id === 'opening' && page.opening ? {} : null) }),
    performance: { now: () => clock.now },
    requestAnimationFrame: (f) => { clock.frames.set(++clock.id, f); return clock.id; },
    cancelAnimationFrame: (id) => clock.frames.delete(id),
  };
  for (const g of GLOBALS) Object.defineProperty(globalThis, g, { value: set[g], configurable: true, writable: true });
  Object.assign(page, { window: set.window, document: set.document });
  try {
    const { startSign } = await import(`../src/lib/waiting.ts?page=${++runs}`);
    page.sign = () => {
      const pieces = MARK_MOVES.map((m) => [`.${m.part}`, new El(clock)]);
      const box = new El(clock, null, { svg: new El(clock, null, Object.fromEntries(pieces)) });
      const end = startSign(box);
      const played = () => pieces.map(([, e]) => e.played);
      return {
        end,
        shown: () => box.dataset.on !== undefined,
        /** how often the movement has begun */
        begun: () => played()[0].length,
        /** the pieces that an animation still holds: none of them, and the mark is the whole mark */
        held: () => played().flat().filter((a) => a.playState !== 'idle').length,
        moving: () => played().flat().filter((a) => a.playState === 'running').length,
        /** how far the movement is: the time of the arc, the piece that ends last */
        moment: () => played().at(-1).at(-1).currentTime,
        timings: () => played().map((l) => [l.at(-1).timing.delay, l.at(-1).timing.duration, l.at(-1).timing.easing]),
      };
    };
    page.pass = (ms, frameMs) => clock.to(clock.now + ms, frameMs);
    await body(page);
  } finally {
    for (const [g, d] of kept) if (d) Object.defineProperty(globalThis, g, d); else delete globalThis[g];
  }
}

/** Nothing of a sign is left: no timer, no frame, no listener, no piece that an animation holds. */
function gone(p, s) {
  assert.equal(p.clock.timers.size, 0);
  assert.equal(p.clock.frames.size, 0);
  for (const t of [p.window, p.document, p.media]) assert.equal(t.heard.length, 0);
  assert.equal(s.held(), 0);
}

test('a page that is there sooner than the delay never shows the sign', () =>
  onPage({}, (p) => {
    const s = p.sign();
    p.pass(SIGN_AFTER_MS - 1);
    assert.equal(s.shown(), false);
    assert.equal(s.begun(), 0);
    s.end();
    gone(p, s);
    p.pass(5000);
    assert.equal(s.shown(), false, 'nor later');
  }));

test('a page that takes longer shows it, and the mark draws itself again and again until the page is there', () =>
  onPage({}, (p) => {
    const s = p.sign();
    p.pass(SIGN_AFTER_MS);
    assert.equal(s.shown(), true);
    assert.deepEqual(s.timings(), MARK_MOVES.map((m) => [m.delay, m.ms, m.easing]), 'by the movement of the mark');
    p.pass(MARK_EVERY_MS - 1);
    assert.equal(s.begun(), 1);
    p.pass(1);
    assert.equal(s.begun(), 2);
    p.pass(2 * MARK_EVERY_MS + 400);
    assert.equal(s.begun(), 4);
    assert.ok(s.moving() > 0);
    s.end();
    gone(p, s);
    p.pass(5000);
    assert.equal(s.begun(), 4, 'it stops with the wait');
  }));

test('a frame is asked for only while the mark moves', () =>
  onPage({}, (p) => {
    const s = p.sign();
    p.pass(SIGN_AFTER_MS + 500);
    assert.equal(p.clock.frames.size, 1);
    p.pass(MARK_MS - 500 + 20);
    assert.equal(s.moving(), 0);
    assert.equal(p.clock.frames.size, 0, 'none while it rests between two movements');
    p.pass(MARK_EVERY_MS - MARK_MS);
    assert.equal(p.clock.frames.size, 1);
    s.end();
    gone(p, s);
  }));

test('a click, a key, the wheel or a touch ends the movement at once, with the mark whole; while the page is still on its way, the next one begins at its time', async () => {
  for (const act of ACTS) {
    await onPage({}, (p) => {
      const s = p.sign();
      p.pass(SIGN_AFTER_MS + 300);
      assert.deepEqual(p.window.heard.filter((h) => h.type === act).map((h) => [h.capture, h.passive]), [[true, true]], 'nothing is taken from the page');
      p.window.fire(act);
      assert.equal(s.held(), 0);
      assert.equal(p.clock.frames.size, 0);
      p.pass(MARK_EVERY_MS - 301);
      assert.equal(s.begun(), 1);
      p.pass(1);
      assert.equal(s.begun(), 2);
      s.end();
      gone(p, s);
    });
  }
  assert.doesNotMatch(read('src', 'lib', 'waiting.ts'), /preventDefault|stopPropagation|\.focus\(/);
});

test('with less motion the mark stands: shown in its time, whole, and it follows the setting when that changes', () =>
  onPage({ calm: true }, (p) => {
    const s = p.sign();
    p.pass(SIGN_AFTER_MS + 2 * MARK_EVERY_MS);
    assert.equal(s.shown(), true, 'the wait is still said');
    assert.equal(s.begun(), 0);
    assert.equal(p.clock.frames.size, 0);
    p.media.matches = false;
    p.media.fire('change');
    p.pass(MARK_EVERY_MS + 300);
    assert.ok(s.moving() > 0);
    p.media.matches = true;
    p.media.fire('change');
    assert.equal(s.held(), 0, 'at once');
    const n = s.begun();
    p.pass(3 * MARK_EVERY_MS);
    assert.equal(s.begun(), n);
    s.end();
    gone(p, s);
  }));

test('nothing moves in a hidden tab, and a tab that comes back shows a whole mark, never a half of one', () =>
  onPage({}, (p) => {
    const s = p.sign();
    p.pass(SIGN_AFTER_MS + 300);
    p.document.hidden = true;
    p.document.fire('visibilitychange');
    assert.equal(s.held(), 0);
    p.pass(2 * MARK_EVERY_MS);
    assert.equal(s.begun(), 1);
    p.document.hidden = false;
    p.document.fire('visibilitychange');
    assert.equal(s.held(), 0, 'whole until the next movement');
    p.pass(MARK_EVERY_MS);
    assert.equal(s.begun(), 2);
    s.end();
    gone(p, s);
  }));

test('under the opening the sign stands still: one mark moves at a time', () =>
  onPage({ opening: true }, (p) => {
    const s = p.sign();
    p.pass(SIGN_AFTER_MS + MARK_EVERY_MS + 100);
    assert.equal(s.begun(), 0);
    p.opening = false;
    p.pass(MARK_EVERY_MS);
    assert.equal(s.begun(), 1);
    s.end();
    gone(p, s);
  }));

test('three slow frames in a row end the movement for good, two do not', () =>
  onPage({}, (p) => {
    assert.equal(SLOW_RUN, 3);
    const slow = SLOW_FRAME_MS + 5;
    const s = p.sign();
    p.pass(SIGN_AFTER_MS);
    p.pass(16);
    p.pass(2 * slow, slow);
    p.pass(16);
    p.pass(2 * slow, slow);
    assert.ok(s.held() > 0, 'twice two');
    p.pass(slow, slow);
    assert.equal(s.held(), 0, 'the third in a row');
    p.pass(4 * MARK_EVERY_MS);
    assert.equal(s.begun(), 1);
    assert.equal(s.shown(), true, 'the sign itself stays');
    s.end();
    gone(p, s);
  }));

test('a page that waits for its code and then for its figures shows one sign that goes on', () =>
  onPage({}, (p) => {
    const first = p.sign();
    p.pass(SIGN_AFTER_MS + 400);
    first.end();
    p.pass(20);
    const second = p.sign();
    assert.equal(second.shown(), true, 'at once');
    assert.equal(second.moment(), 420, 'at the moment the movement had reached');
    p.pass(MARK_EVERY_MS - 420);
    assert.equal(second.begun(), 2, 'and it begins again when the first would have');
    second.end();
    p.pass(SAME_WAIT_MS + 1);
    const other = p.sign();
    assert.equal(other.shown(), false, 'another page, a wait of its own');
    other.end();
    gone(p, other);
  }));

test('a sign that shows or begins again late, because the page is busy, hands what is seen of it to the next one', () =>
  onPage({}, (p) => {
    const first = p.sign();
    p.clock.now += SIGN_AFTER_MS + 300; // no timer is heard meanwhile
    p.pass(320);
    assert.equal(first.moment(), 320, 'it began when it was shown');
    first.end();
    const second = p.sign();
    assert.equal(second.moment(), 320, 'and the next one is where it was');
    p.clock.now += MARK_EVERY_MS;
    p.pass(96);
    assert.equal(second.begun(), 2);
    second.end();
    const third = p.sign();
    assert.equal(third.moment(), 96);
    third.end();
    gone(p, third);
  }));

// ---------------------------------------------------------------- where they stand

const views = fs.readdirSync(path.join(WEB, 'src', 'components', 'views')).filter((f) => f.endsWith('.tsx'));
const signs = (text) => text.match(/<Skeleton\b[^>]*\bpage\b[^>]*>/g) ?? [];

test('a page has one sign: the panel while the code of a page is on its way, and each page for its own figures', () => {
  assert.match(read('src', 'components', 'DetailPanel.tsx'), /<Suspense fallback=\{<div style=\{\{ padding: '18px' \}\}><Skeleton page lines=\{6\} \/><\/div>\}>/);
  assert.equal(signs(read('src', 'components', 'DetailPanel.tsx')).length, 1);
  const with1 = views.filter((f) => signs(read('src', 'components', 'views', f)).length === 1).sort();
  assert.deepEqual(with1, ['BoardView.tsx', 'ChokepointView.tsx', 'CommodityView.tsx', 'CountryView.tsx', 'EventView.tsx', 'FreightNowView.tsx', 'InfraView.tsx', 'LaneView.tsx', 'RouteView.tsx', 'VesselView.tsx']);
  for (const f of views) assert.ok(signs(read('src', 'components', 'views', f)).length <= 1, f);
  for (const f of ['Coverage.tsx', 'AboutDialog.tsx']) assert.equal(signs(read('src', 'components', f)).length, 0, `${f}: a block of an open window`);
  const ui = read('src', 'components', 'ui.tsx');
  assert.equal(ui.split('<WaitingSign ').length, 2, 'one way to a sign');
  assert.match(ui, /if \(props\.page\) return <WaitingSign /, 'and it is the word `page`');
  assert.match(ui.match(/function WaitingSign[\s\S]*?\n\}/)[0], /\n  useLayoutEffect\(\(\) => startSign\(box\.current!\), \[\]\);\n/, 'started once, when the page holds it, and ended by what `startSign` gives back, when it leaves');
});

test('the sign takes the room of the lines it stands for, from the start', () => {
  const css = read('src', 'styles', 'app.css');
  const line = Number(/\n\.skeleton \{\s*height: (\d+)px;/.exec(css)[1]);
  const ui = read('src', 'components', 'ui.tsx').match(/export function Skeleton[\s\S]*?\n\}/)[0];
  const gap = Number(/gap: '(\d+)px'/.exec(ui)[1]);
  const [, step, less] = /<WaitingSign height=\{lines \* (\d+) - (\d+)\} \/>/.exec(ui).map(Number);
  assert.deepEqual([step, less], [line + gap, gap], 'n lines and the n - 1 gaps between them');
  // the mark, the gap under it and one line of words fit in the smallest of these rooms
  const rule = css.match(/\n\.waiting \{[\s\S]*?\}/)[0];
  const [top, between, mark] = [/padding-top: (\d+)px/.exec(rule), /gap: (\d+)px/.exec(rule), /\n\.waiting \.brand-mark \{\s*width: (\d+)px/.exec(css)].map((m) => Number(m[1]));
  const fewest = Math.min(...[...views.map((f) => ['views', f]), ['DetailPanel.tsx']].flatMap((p) => signs(read('src', 'components', ...p))).map((s) => Number(/lines=\{(\d+)\}/.exec(s)[1])));
  assert.ok(top + mark + between + 20 <= fewest * step - less, `${top} + ${mark} + ${between} + 20 in ${fewest * step - less}`);
});

test('a sign that is not due is not seen and not read, and nothing of it takes a click', () => {
  const css = read('src', 'styles', 'app.css');
  assert.match(css, /\n\.waiting:not\(\[data-on\]\) \{\s*visibility: hidden;\s*\}/);
  assert.match(css.match(/\n\.waiting \{[\s\S]*?\}/)[0], /pointer-events: none/);
  assert.match(read('src', 'components', 'ui.tsx'), /<BrandMark \/>\s*<span>Loading the page<\/span>/, 'the wait is said in words');
});

test('the grey lines of a block do not move, and no style sheet moves the sign', () => {
  const dir = path.join(WEB, 'src', 'styles');
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.css'))) {
    const css = read('src', 'styles', f);
    assert.doesNotMatch(css, /shimmer/, f);
    for (const m of css.matchAll(/([^{}]*\.(?:skeleton|waiting)\b[^{}]*)\{([^{}]*)\}/g)) assert.doesNotMatch(m[2], /animation|transition/, `${f}: ${m[1].trim()}`);
  }
});

test('the run that reads the pages in a browser waits for both', () => {
  assert.ok(read('scripts', 'check-provenance.mjs').includes("d.querySelector('.skeleton, .waiting')"));
});
