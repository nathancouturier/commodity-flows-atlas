/**
 * Tests of the opening (scripts/opening.mjs): `node --test web/scripts/opening.test.mjs`.
 *
 * The page is made as the build makes it, from the real index.html and the real tokens, and the script is taken out of that page and run as the browser would run it: alone, with a document
 * and a window and nothing else. The document, the window and the clock are small stand-ins (motion-stand-ins.mjs): timers, frames and animations move only when a test says so, so that every
 * rule is held to the millisecond. What only a browser shows (that the mark lands on the pixels of the bar's mark, what a screen reader reads) is not run in this file.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import { MARK_BOX, MARK_EVERY_MS, MARK_MOVES, MARK_MS, markSvg } from '../src/lib/brandMark.ts';
import { ACTS, OPENING, SLOW_FRAME_MS, SLOW_RUN } from '../src/lib/markRules.ts';
import { OPENING_TOKENS, applyOpening, coverHtml, coverStyle, opening, openingPlan, openingScript, runOpening } from './opening.mjs';
import { applyIntro, readTokens, siteName } from './site-build.mjs';
import { Clock, El, Target } from './motion-stand-ins.mjs';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (...p) => fs.readFileSync(path.join(WEB, ...p), 'utf8');

const tokens = readTokens(read('src', 'styles', 'tokens.css'), OPENING_TOKENS);
const before = applyIntro(read('index.html'), { tokens });
const page = applyOpening(before, { tokens });
const SCRIPT = /<script>(\(function runOpening[\s\S]*?)<\/script>/.exec(page)[1];
const count = (s, part) => s.split(part).length - 1;

// ---------------------------------------------------------------- the page

test('the build adds three things to the page, the style, the cover and its script, and changes nothing else', () => {
  const style = `<style>${coverStyle(tokens)}</style>`;
  const cover = coverHtml(siteName(before));
  const script = `<script>${openingScript(tokens)}</script>`;
  for (const part of [style, cover, script]) assert.equal(count(page, part), 1);
  assert.equal(page.replace(style, '').replace(`\n    ${cover}${script}`, ''), before);
  assert.ok(page.includes(`${style}</head>`), 'the style ends the head');
  assert.ok(page.includes(`<div id="app"></div>\n    ${cover}${script}`), 'the cover follows the element of the application, which stays empty');
  assert.ok(page.indexOf(script) < page.indexOf('<script type="module"'), 'before the script of the application');
});

test('the cover is hidden until its script shows it, and it is nothing to a pointer, to the focus, to a screen reader and to a printer', () => {
  const cover = coverHtml('N');
  assert.match(cover, /^<div id="opening" hidden aria-hidden="true">/);
  assert.doesNotMatch(cover, /<a\b|<button|<input|tabindex|contenteditable|autofocus/i);
  const css = coverStyle(tokens);
  assert.match(css, /#opening:not\(\[hidden\]\)\{position:fixed;inset:0;[^}]*pointer-events:none\}/, 'out of the flow, open to the pointer, and `hidden` is not overruled');
  assert.match(css, /@media \(prefers-reduced-motion:reduce\),print\{#opening:not\(\[hidden\]\)\{display:none\}\}/);
});

test('the name is the one of the page, the mark is the one of the module and the colours are those of the tokens', () => {
  const p = applyOpening(before.replace('property="og:site_name" content="Commodity Flows Atlas"', 'property="og:site_name" content="Trade &amp; more"'), { tokens });
  assert.ok(p.includes('<p>Trade &amp; more</p></div>'));
  assert.ok(page.includes(`<p>${siteName(before)}</p></div>`));
  assert.ok(coverHtml('N').includes(`<svg viewBox="${MARK_BOX}" width="${OPENING.markPx}" height="${OPENING.markPx}">${markSvg()}</svg>`));
  const other = Object.fromEntries(OPENING_TOKENS.map((t, i) => [t, `#00000${i + 1}`]));
  assert.ok(coverStyle(other).includes(`background:${other['--panel']}`) && coverStyle(other).includes(`color:${other['--ink-0']}`));
  const source = read('scripts', 'opening.mjs');
  assert.doesNotMatch(source, /#[0-9a-fA-F]{3}\b|#[0-9a-fA-F]{6}\b|rgba?\(/, 'no colour is typed');
  assert.doesNotMatch(source + page.slice(page.indexOf('<div id="opening"'), page.indexOf(SCRIPT) + SCRIPT.length), /https?:|src=|@import|url\(/, 'no address: the opening asks for no file');
  assert.doesNotMatch(coverStyle(tokens), / Variable\b/, 'and for no font of the application (each of them is a file, and its name ends in "Variable")');
  assert.doesNotMatch(source, new RegExp(siteName(before)), 'the name of the atlas is not typed');
});

test('a page without its head, its application or its name is refused, and the plugin then leaves it as it was and says so', async () => {
  assert.throws(() => applyOpening(before.replace('<div id="app"></div>', ''), { tokens }), /no element of the application|no head/);
  assert.throws(() => applyOpening(before.replace('</head>', ''), { tokens }));
  assert.throws(() => applyOpening(before.replace('og:site_name', 'og:other'), { tokens }), /og:site_name/);
  assert.throws(() => applyOpening(before));
  const lines = [];
  const good = opening({ tokensFile: path.join(WEB, 'src', 'styles', 'tokens.css'), log: (l) => lines.push(l) });
  assert.equal(good.transformIndexHtml.handler(before), page);
  assert.deepEqual(lines, []);
  const bad = '<html>nothing</html>';
  assert.equal(good.transformIndexHtml.handler(bad), bad);
  const none = opening({ tokensFile: path.join(os.tmpdir(), 'no-such-folder', 'tokens.css'), log: (l) => lines.push(l) });
  assert.equal(none.transformIndexHtml.handler(before), before);
  assert.equal(lines.length, 2);
  for (const l of lines) assert.match(l, /^::warning::opening: \S/);
});

test('the plugin works on the built page only, after the one that writes the words of the page', () => {
  const plugin = opening();
  assert.equal(plugin.apply, 'build');
  assert.equal(plugin.transformIndexHtml.order, 'post');
  assert.match(read('vite.config.ts'), /siteBuild\(\{ whileLoading: INTRO_WHILE_LOADING \}\), opening\(\)/);
});

test('the application tells the opening that it is there, in the frame that paints it, and does nothing else for it', () => {
  const main = read('src', 'main.tsx');
  assert.ok(main.includes("\nrequestAnimationFrame(() => document.getElementById('opening')?.dispatchEvent(new Event('ready')));\n"));
  assert.ok(main.indexOf("getElementById('opening')") > main.indexOf('render(<App />'), 'after the application is drawn');
  assert.equal(count(main, "getElementById('opening')"), 1);
});

// ---------------------------------------------------------------- the times

test('1.6 seconds: the mark is whole and the name is there before the flight, and the paper is gone when the mark lands', () => {
  const { flyAt, flight, name, nameOut, paperOut } = OPENING;
  assert.equal(flyAt + flight, 1600);
  assert.equal(OPENING.markPx, 104, 'the size that was chosen');
  assert.ok(MARK_MS <= flyAt && name.delay + name.ms <= flyAt);
  for (const out of [nameOut, paperOut]) assert.ok(out.delay + out.ms <= flight);
  assert.ok(OPENING.wordsAt > flyAt + flight && OPENING.wordsAt <= 8000, 'the words of the page come within a few seconds');
});

test('what moves changes the transform and the opacity, and the arc of the mark the dash of its line: nothing that the page is laid out by', () => {
  const plan = openingPlan(tokens);
  const others = (frames, also = []) => frames.flatMap((f) => Object.keys(f)).filter((k) => !['transform', 'opacity', 'offset', ...also].includes(k));
  assert.ok([...plan.moves.flatMap((m) => m[1]), ...plan.nameIn[0]].length > 12);
  for (const [part, frames] of plan.moves) assert.deepEqual(others(frames, part === 'mark-arc' ? ['strokeDasharray', 'strokeDashoffset'] : []), [], part);
  for (const [frames] of [plan.nameIn, plan.nameOut, plan.paperOut]) assert.deepEqual(others(frames), []);
  assert.deepEqual(plan.moves.map((m) => m[0]), MARK_MOVES.map((m) => m.part), 'the movement of the mark is the one of the module');
  assert.match(String(runOpening), /mark\.animate\(\[\{ transform: 'none' \}, \{ transform: way \}\]/, 'and the flight is a transform');
});

// ---------------------------------------------------------------- the stand-ins

const rect = (left, top, width) => ({ left, top, width, height: width });

/** The page as the script finds it: the cover, the empty application and the words in the `<noscript>`. `arrive()` is what the application does in the frame that paints it. */
function setting({ calm = false, visible = true, dots = 1, at = rect(668, 380.67, OPENING.markPx), seat = rect(19, 17.984, 24), app: started = true } = {}) {
  const clock = new Clock();
  const el = (box, parts) => new El(clock, box, parts);
  const pieces = Object.fromEntries(MARK_MOVES.map((m) => [`.${m.part}`, el()]));
  const [mark, paper, name] = [el(at, pieces), el(), el()];
  const cover = el(null, { svg: mark, i: paper, p: name });
  cover.hidden = true;
  const bar = el(seat);
  const app = el(null, {});
  const media = Object.assign(new Target(), { matches: calm });
  const added = [];
  const document = Object.assign(new Target(), {
    visibilityState: visible ? 'visible' : 'hidden',
    gone: false,
    getElementById: (id) => ({ app, opening: document.gone ? null : cover, intro: added.find((x) => x.id === 'intro') ?? null })[id] ?? null,
    querySelector: (s) => (s === 'body > noscript' ? { textContent: /<body>[\s\S]*?<noscript>([\s\S]*?)<\/noscript>/.exec(page)[1] } : null),
    createElement: (tag) => ({ tag, kids: [], appendChild(k) { this.kids.push(k); }, querySelector(s) { return s === '#intro' && this.innerHTML.includes('<div id="intro">') ? { id: 'intro', html: this.innerHTML, kids: [], appendChild(k) { this.kids.push(k); } } : null; } }),
    body: { appendChild: (x) => added.push(x) },
  });
  cover.remove = () => { document.gone = true; };
  const window = Object.assign(new Target(), {
    devicePixelRatio: dots,
    performance: { now: () => clock.now },
    matchMedia: (q) => { assert.equal(q, '(prefers-reduced-motion: reduce)'); return media; },
    setTimeout: (f, ms) => clock.timer(f, ms),
    setInterval: (f, ms) => clock.timer(f, ms, ms),
    clearInterval: (id) => clock.timers.delete(id),
    requestAnimationFrame: (f) => { clock.frames.set(++clock.id, f); return clock.id; },
  });
  const s = {
    clock, document, window, cover, mark, paper, name, bar, app, media, added, pieces,
    arrive(withBar = true) {
      app.firstChild = {};
      if (withBar) app.parts['.topbar .brand-mark'] = bar;
      // the event is not heard by a cover that has left the page: the application asks the document for it
      document.getElementById('opening')?.fire('ready');
    },
    flight: () => mark.played[0],
    /** The movement of each piece: the last one it was given (the arc gets another one for the flight). */
    drawn: () => Object.values(pieces).map((p) => p.played.at(-1)),
    /** Nothing of the opening is left: no cover, no listener but the one for a script that fails, and a bar whose mark is seen. */
    clean() {
      assert.ok(document.gone, 'the cover is gone');
      for (const [what, t] of Object.entries({ window, document, cover, media })) assert.deepEqual(t.heard.filter((h) => h.type !== 'error').map((h) => h.type), [], `no listener on the ${what}`);
      assert.ok(!bar.style.visibility, 'the mark of the bar is seen');
    },
    /** The same, now and later: no frame is asked for, and once the time of the words is over there is no timer and no listener either. */
    quiet() {
      s.clean();
      clock.to(clock.now + 16);
      assert.equal(clock.frames.size, 0, 'no frame is asked for');
      // the timer of the words finds the application and does nothing but stop to listen for its script
      clock.to(clock.now + OPENING.wordsAt);
      assert.equal(clock.timers.size, 0, 'no timer is left');
      assert.deepEqual(window.heard.map((h) => h.type), [], 'and no listener at all');
      s.clean();
    },
  };
  if (started) vm.runInNewContext(SCRIPT, { document, window });
  return s;
}

const WHOLE = (s) => s.drawn().every((a) => a.currentTime === a.length) && s.name.played[0].currentTime === s.name.played[0].length;

// ---------------------------------------------------------------- the opening

test('the script uses the document and the window it is given and nothing else, in words that a browser too old for the application reads too', () => {
  const s = setting();
  assert.equal(s.cover.hidden, false, 'it ran in a world that holds only the two');
  assert.doesNotMatch(SCRIPT, /\?\.|\?\?|\basync\b|\bawait\b|\bimport\b|\*\*/, 'no word of the newer language');
  assert.doesNotMatch(SCRIPT, /preventDefault|stopPropagation|stopImmediate|\.focus\(|scrollTo|localStorage|cookie/, 'it takes nothing from the page');
});

test('with the application there in time: the mark draws itself, the name comes, the mark flies at 1,120 ms and all is over at 1,600 ms', () => {
  const s = setting();
  s.clock.to(16); // the first frame that shows the mark
  assert.deepEqual(s.drawn().map((a) => [a.timing.delay, a.timing.duration]), MARK_MOVES.map((m) => [m.delay, m.ms]));
  assert.deepEqual([s.name.played[0].timing.delay, s.name.played[0].timing.duration], [OPENING.name.delay, OPENING.name.ms]);
  s.clock.to(700);
  s.arrive();
  s.clock.to(16 + OPENING.flyAt - 1);
  assert.equal(s.mark.played.length, 0, 'not before its time');
  assert.ok(WHOLE(s), 'the mark is whole and the name is there');
  s.clock.to(16 + OPENING.flyAt);
  assert.equal(s.flight().timing.duration, OPENING.flight);
  assert.equal(s.bar.style.visibility, 'hidden', 'the place in the bar is empty while the mark flies to it');
  for (const e of [s.paper, s.name]) assert.equal(e.played.at(-1).frames.map((f) => f.opacity).join(' to '), '1 to 0', 'the paper and the name fade meanwhile');
  s.clock.to(16 + OPENING.flyAt + OPENING.flight - 1);
  assert.ok(!s.document.gone);
  s.clock.to(16 + OPENING.flyAt + OPENING.flight);
  s.quiet();
});

test('the flight ends on the mark of the bar: the same box, at both sizes of the bar, on every kind of screen', () => {
  for (const [at, seat, dots] of [
    [rect(668, 380.67, 104), rect(19, 17.984, 24), 1], // a desktop
    [rect(908.5, 470.17, 104), rect(19, 17.984, 24), 2], // a dense screen
    [rect(154, 387.33, 104), rect(19, 21, 28), 1], // a phone
    [rect(128, 300.41, 104), rect(19.4, 20.6, 28), 3],
  ]) {
    const s = setting({ at, seat, dots });
    s.clock.to(100);
    s.arrive();
    s.clock.to(1200);
    const [, x, y, k] = /^translate\((-?[\d.e-]+)px,(-?[\d.e-]+)px\) scale\(([\d.]+)\)$/.exec(s.flight().frames[1].transform);
    // the mark is first put on the pixel it is painted on, then moved from its own corner (transform-origin 0 0)
    const from = [at.left + parseFloat(s.mark.style.left), at.top + parseFloat(s.mark.style.top)];
    for (const v of from) assert.ok(Math.abs(v * dots - Math.round(v * dots)) < 1e-6, 'it leaves from a whole pixel');
    for (const [i, v] of [0, 1].map((i) => [i, from[i] - [at.left, at.top][i]])) assert.ok(Math.abs(v) <= 0.5 / dots + 1e-9, `less than half a pixel away (${i})`);
    assert.ok(Math.abs(from[0] + Number(x) - seat.left) < 1e-6 && Math.abs(from[1] + Number(y) - seat.top) < 1e-6 && Math.abs(at.width * Number(k) - seat.width) < 1e-6);
  }
  assert.match(coverStyle(tokens), /#opening svg\{position:relative;overflow:visible;transform-origin:0 0\}/);
});

test('an application that comes late is waited for: the mark draws itself again every 1.5 s, and flies as soon as the bar is there', () => {
  const s = setting();
  s.clock.to(16 + 2 * MARK_EVERY_MS + 200);
  assert.ok(s.drawn().every((a) => a.plays === 3), 'drawn, and twice again');
  assert.equal(s.mark.played.length, 0);
  assert.ok(!WHOLE(s), 'in the middle of its movement');
  s.arrive();
  assert.equal(s.mark.played.length, 1, 'at once, in the frame that paints the page: a timer would wait until the map is made');
  s.clock.to(s.clock.now + OPENING.flight * 0.85);
  assert.ok(WHOLE(s), 'and it is whole before it lands');
  s.clock.to(s.clock.now + OPENING.flight);
  s.quiet();
});

test('a flight that begins before the mark is whole needs nothing from the page, which makes its map meanwhile: the arc is not drawn any more, it fades in at its time', () => {
  const s = setting();
  s.clock.to(16 + MARK_EVERY_MS + 200);
  s.arrive();
  const [line, fade, ...more] = s.pieces['.mark-arc'].played;
  assert.deepEqual([line.playState, more.length], ['idle', 0], 'the line is the whole line');
  assert.equal(JSON.stringify(fade.frames), '[{"opacity":0},{"opacity":1}]');
  assert.deepEqual(fade.timing, line.timing);
  assert.equal(new Set(s.drawn().map((a) => `${a.currentTime} ${a.rate}`)).size, 1, 'in step with the legs');
  // what a browser carries on by itself while the script of the page is busy
  const others = [...s.clock.moving].flatMap((a) => a.frames).flatMap(Object.keys).filter((k) => !['transform', 'opacity', 'offset'].includes(k));
  assert.deepEqual([s.clock.moving.size >= MARK_MOVES.length + 1, others], [true, []]);
  s.clock.to(s.clock.now + OPENING.flight - 1);
  assert.ok(!s.document.gone && WHOLE(s), 'whole just before it lands');
  s.clock.to(s.clock.now + 100);
  s.quiet();
  // a mark that is whole when it leaves has nothing to end
  const w = setting();
  w.clock.to(700);
  w.arrive();
  w.clock.to(1200);
  assert.deepEqual([w.mark.played.length, w.pieces['.mark-arc'].played.length], [1, 1]);
});

test('a mark that would draw itself again in the middle of its flight does not: it leaves whole and stays whole', () => {
  const s = setting();
  s.clock.to(16 + 2 * MARK_EVERY_MS - 200); // at rest, and 200 ms before it begins again
  assert.ok(WHOLE(s));
  s.arrive();
  assert.equal(s.mark.played.length, 1);
  s.clock.to(s.clock.now + OPENING.flight - 1);
  assert.ok(!s.document.gone && WHOLE(s), 'just before it lands');
  assert.ok(s.drawn().every((a) => a.plays === 2));
  s.clock.to(s.clock.now + 100);
  s.quiet();
});

test('a page without the bar, or with a bar that is not shown, has no flight: the cover leaves at its time', () => {
  for (const [withBar, seat] of [[false, rect(19, 18, 24)], [true, rect(0, 0, 0)]]) {
    const s = setting({ seat });
    s.clock.to(300);
    s.arrive(withBar);
    s.clock.to(1200);
    assert.equal(s.mark.played.length, 0);
    s.quiet();
  }
});

test('the clock ends the flight when its end is not told', () => {
  const s = setting();
  s.clock.to(300);
  s.arrive();
  s.clock.to(1200);
  s.flight().onfinish = null;
  s.clock.to(1200 + OPENING.flight + 100);
  s.quiet();
});

// ---------------------------------------------------------------- who has no opening

test('no opening for a device that asks for less motion and none in a hidden tab: the cover is taken away unseen', () => {
  for (const o of [{ calm: true }, { visible: false }]) {
    const s = setting(o);
    assert.equal(s.cover.hidden, true, 'it was never shown');
    assert.equal([...Object.values(s.pieces), s.name, s.mark, s.paper].flatMap((e) => e.played).length, 0, 'nothing moved');
    s.arrive();
    s.quiet();
  }
});

test('a click, a key, the wheel or a touch once the page is there: the cover is gone at once, in the flight as before it', () => {
  assert.deepEqual([...ACTS].sort(), ['keydown', 'pointerdown', 'touchstart', 'wheel']);
  for (const act of ACTS) for (const when of [900, 1400]) {
    const s = setting();
    s.clock.to(600);
    s.arrive();
    s.clock.to(when);
    assert.equal(s.bar.style.visibility === 'hidden', when > OPENING.flyAt + 16);
    const ears = s.window.heard.filter((h) => h.type === act);
    assert.deepEqual(ears.map((h) => [h.capture, h.passive]), [[true, true]], 'heard before the page, without a hand on the event');
    s.window.fire(act);
    s.quiet();
  }
});

test('the same acts before the page is there: the movement ends, the mark stands whole, and the cover leaves without a flight when the page comes', () => {
  for (const act of ACTS) {
    const s = setting();
    s.clock.to(500);
    s.window.fire(act);
    assert.ok(!s.document.gone, 'there is nothing to show yet');
    assert.ok(WHOLE(s));
    s.clock.to(4000);
    assert.ok(s.drawn().every((a) => a.plays === 1), 'and nothing moves again');
    assert.equal(s.clock.frames.size, 0, 'no frame is asked for while it stands');
    s.arrive();
    assert.equal(s.mark.played.length, 0);
    s.quiet();
  }
});

test('three slow frames in a row end the opening, two do not, and a fast one between them starts the count again', () => {
  const slow = SLOW_FRAME_MS + 1;
  const after = (frames, there) => {
    const s = setting();
    s.clock.to(16);
    if (there) s.arrive();
    for (const ms of frames) s.clock.to(s.clock.now + ms, ms);
    return s;
  };
  assert.equal(SLOW_RUN, 3);
  after([slow, slow, slow], true).quiet();
  for (const frames of [[slow, slow], [slow, slow, 16, slow, slow], [SLOW_FRAME_MS, SLOW_FRAME_MS, SLOW_FRAME_MS, SLOW_FRAME_MS]]) assert.ok(!after(frames, true).document.gone, frames.join(' '));
  // before the page is there, the mark stands and waits for it, as after an act
  const s = after([slow, slow, slow], false);
  assert.ok(!s.document.gone && WHOLE(s));
  s.clock.to(4000);
  assert.ok(s.drawn().every((a) => a.plays === 1));
  s.arrive();
  assert.equal(s.mark.played.length, 0, 'no flight on a device that is too slow for it');
  s.quiet();
});

test('a tab that is hidden, a page that is left and a device that begins to ask for less motion end it at once, at any moment', () => {
  const ends = {
    'the tab is hidden': (s) => { s.document.visibilityState = 'hidden'; s.document.fire('visibilitychange'); },
    'the page is left': (s) => s.window.fire('pagehide'),
    'less motion': (s) => { s.media.matches = true; s.media.fire('change'); },
  };
  for (const [what, act] of Object.entries(ends)) for (const [when, there] of [[300, false], [900, true], [1400, true]]) {
    const s = setting();
    s.clock.to(200);
    if (there) s.arrive();
    s.clock.to(when);
    act(s);
    assert.ok(s.document.gone, `${what} at ${when} ms`);
    if (!there) s.arrive();
    s.quiet();
  }
});

test('a window that changes its size ends a flight, whose goal has moved, and nothing before it', () => {
  const s = setting();
  s.clock.to(300);
  s.window.fire('resize');
  assert.ok(!s.document.gone);
  s.arrive();
  s.clock.to(1300);
  s.window.fire('resize');
  s.quiet();
});

// ---------------------------------------------------------------- the words of the page

test('an application that has not started after a few seconds leaves the page to its words, those of the <noscript>, with the style that shows them', () => {
  for (const o of [{}, { calm: true }, { visible: false }]) {
    const s = setting(o);
    s.clock.to(OPENING.wordsAt - 100);
    assert.deepEqual(s.added, []);
    s.clock.to(OPENING.wordsAt);
    assert.equal(s.added.length, 1);
    assert.ok(s.document.gone, 'the cover does not stand over them');
    const [intro] = s.added;
    assert.ok(intro.html.includes(`<h1>${siteName(before)}</h1>`));
    assert.deepEqual(intro.kids.map((k) => k.tag), ['style'], 'the style is a part of the block: it leaves with it when the application comes after all');
    const css = intro.kids[0].textContent;
    assert.match(css, /#intro\{position:fixed;inset:0;overflow:auto;background:#/, 'over the empty page, and it scrolls');
    assert.match(css, /#app\{position:relative;z-index:1\}#app:empty\{pointer-events:none\}/, 'under an application that comes late');
    s.quiet();
  }
});

test('an application that draws its page and breaks before it has said so is shown when its time is over: the cover never stays', () => {
  for (const act of [null, 'keydown']) {
    const s = setting();
    s.clock.to(500);
    if (act) s.window.fire(act); // the mark stands, or draws itself again and again
    s.app.firstChild = {}; // the page is there, and `ready` never comes
    s.clock.to(OPENING.wordsAt - 100);
    assert.ok(!s.document.gone);
    s.clock.to(OPENING.wordsAt);
    assert.deepEqual(s.added, [], 'no words over a page that is there');
    s.quiet();
  }
  // a page that comes just before that time still has its flight, whole
  const s = setting();
  s.clock.to(OPENING.wordsAt - 200);
  s.arrive();
  s.clock.to(OPENING.wordsAt - 200 + OPENING.flight - 1);
  assert.ok(!s.document.gone && s.mark.played.length === 1);
  s.clock.to(OPENING.wordsAt - 200 + OPENING.flight + 16);
  assert.ok(s.document.gone);
  s.quiet();
});

test('the words come at once when a script of the application cannot be fetched, and once only', () => {
  const s = setting();
  s.clock.to(400);
  s.window.fire('error', { target: { type: 'module' } });
  assert.equal(s.added.length, 1);
  s.window.fire('error', { target: { type: 'module' } });
  s.clock.to(OPENING.wordsAt + 100);
  assert.equal(s.added.length, 1);
  s.quiet();
});

test('the words stay away while the application runs, and an error of something else does not bring them', () => {
  const s = setting();
  s.clock.to(400);
  s.window.fire('error', { target: { type: 'image/png' } });
  s.window.fire('error', { target: null });
  s.window.fire('error', {});
  assert.deepEqual(s.added, []);
  s.arrive();
  s.window.fire('error', { target: { type: 'module' } });
  s.clock.to(OPENING.wordsAt + 100);
  assert.deepEqual(s.added, []);
});
