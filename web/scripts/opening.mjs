/**
 * The opening, written into the root page by the build: while the application loads, the mark draws itself on a sheet of paper with the name of the atlas under it, then flies to its place
 * in the top bar while the paper fades. 1.6 seconds in all.
 *
 * It starts before the application's own script has loaded, so it cannot be a part of the application. `applyOpening` puts three things into the page: the cover (`#opening`: the paper, the mark
 * and the name, with the attribute `hidden`), its style, and `runOpening`, a small script that shows the cover and takes it away. The application says one thing to it, the event `ready`
 * on the cover, in the frame that paints it (src/main.tsx). Nothing waits for the opening: the application, the map and the data load under it as they would without it.
 *
 * What holds:
 *  - a visitor without scripts has no cover (nothing takes `hidden` away), and neither has one whose device asks for less motion or whose tab is hidden;
 *  - the cover takes no click, no wheel and no touch, holds nothing that can take the focus and is hidden from screen readers. A press, a key, the wheel or a touch ends it at once and reaches
 *    the page. So do a tab that is hidden, a page that is left (so one that comes back from the browser's cache does not play it again) and three slow frames in a row;
 *  - before the application is there, nothing is under the cover: such an act then ends the movement only. The mark stands, whole, and the cover leaves without a flight when the page comes;
 *  - an application that does not start leaves the page to the words of `#intro` (scripts/site-build.mjs), which the page holds in its `<noscript>`: after `wordsAt`, or at once when its
 *    script cannot be fetched. With no cover (less motion, a hidden tab) the words come in the same way. An application that has drawn its page and broken before it could say so is
 *    shown after the same time: the cover never stays.
 *
 * The drawing and its movement come from src/lib/brandMark.ts, the times and the rules from src/lib/markRules.ts, the colours from src/styles/tokens.css and the name from the page's own
 * `og:site_name`: none of them is typed here. The functions are pure and importable by a node test; `opening()` is the Vite plugin, and like the others it never fails the build.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { EASE_OUT, EASE_SAME, MARK_BOX, MARK_EVERY_MS, MARK_MOVES, MARK_MS, markSvg } from '../src/lib/brandMark.ts';
import { ACTS, OPENING, SLOW_FRAME_MS, SLOW_RUN } from '../src/lib/markRules.ts';
import { TOKEN_NAMES, introStyle, readTokens, siteName } from './site-build.mjs';

/** The custom properties of `tokens.css` that the cover uses (the paper is the ground of the bar the mark flies to), with those of the words of `#intro`. */
export const OPENING_TOKENS = ['--panel', ...TOKEN_NAMES];

// the system's serifs: a web font would be one more request in front of the application's script, and its arrival would move the name
const SERIF = "'Iowan Old Style','Palatino Linotype',Georgia,serif";

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/** The element the opening is made of. It is one element, so taking it away ends everything. */
export function coverHtml(name) {
  const px = OPENING.markPx;
  return `<div id="opening" hidden aria-hidden="true"><i></i><svg viewBox="${MARK_BOX}" width="${px}" height="${px}">${markSvg()}</svg><p>${esc(name)}</p></div>`;
}

/** The style of the cover. Fixed and out of the flow, so nothing of the page moves when it comes or goes; never printed. */
export function coverStyle(tokens) {
  return [
    '#opening:not([hidden]){position:fixed;inset:0;z-index:100;display:grid;place-content:center;justify-items:center;gap:16px;overflow:hidden;pointer-events:none}',
    `#opening i{position:absolute;inset:0;background:${tokens['--panel']}}`,
    '#opening svg{position:relative;overflow:visible;transform-origin:0 0}',
    `#opening p{position:relative;margin:0;color:${tokens['--ink-0']};font:700 17px/1.1 ${SERIF};letter-spacing:.06em;text-transform:uppercase}`,
    '@media (prefers-reduced-motion:reduce),print{#opening:not([hidden]){display:none}}',
  ].join('');
}

/** The style that the words of `#intro` take with them when the application has not started: over the empty page, and under the application if it comes after all. */
export function wordsStyle(tokens) {
  return `#intro{position:fixed;inset:0;overflow:auto;background:${tokens['--land-0']}}#app{position:relative;z-index:1}#app:empty{pointer-events:none}${introStyle(tokens)}`;
}

/** What `runOpening` is given: the movement as the arguments of `Element.animate`, the times and the limits. */
export function openingPlan(tokens) {
  const timing = (t, easing) => ({ duration: t.ms, delay: t.delay, easing, fill: 'both' });
  return {
    moves: MARK_MOVES.map((m) => [m.part, m.frames, timing(m, m.easing)]),
    markMs: MARK_MS,
    every: MARK_EVERY_MS,
    nameIn: [[{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], timing(OPENING.name, EASE_OUT)],
    nameOut: [[{ opacity: 1 }, { opacity: 0 }], timing(OPENING.nameOut, EASE_OUT)],
    paperOut: [[{ opacity: 1 }, { opacity: 0 }], timing(OPENING.paperOut, 'ease-out')],
    flyAt: OPENING.flyAt,
    flight: timing({ ms: OPENING.flight, delay: 0 }, EASE_SAME),
    acts: ACTS,
    slowMs: SLOW_FRAME_MS,
    slowRun: SLOW_RUN,
    wordsAt: OPENING.wordsAt,
    words: wordsStyle(tokens),
  };
}

/**
 * The script of the opening. It runs in the page, as the page is read and before the application's script; the build writes its text into the document, so it uses its three arguments and nothing
 * else of this file, and only words of the language that every browser of the last years knows: one that cannot run the application still has to come to the words of `#intro`.
 */
export function runOpening(document, window, plan) {
  const app = document.getElementById('app');
  const cover = document.getElementById('opening');
  const mark = cover.querySelector('svg');
  const paper = cover.querySelector('i');
  const name = cover.querySelector('p');
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const heard = [];
  let drawn = []; // the movement of the mark, one animation for each piece
  let nameIn = null;
  let beat = 0; // the timer that begins the movement again
  let began = 0; // the first frame that shows the mark
  let last = 0;
  let slow = 0;
  let still = false;
  let over = false;
  let bar = null; // the mark of the top bar, not seen while the mark of the cover flies to it

  function hear(target, type, fn) {
    target.addEventListener(type, fn, { capture: true, passive: true });
    heard.push(() => target.removeEventListener(type, fn, { capture: true }));
  }

  function end() {
    if (over) return;
    over = true;
    window.clearInterval(beat);
    heard.forEach((off) => off());
    if (bar) bar.style.visibility = '';
    cover.remove();
  }

  // an act of the visitor, or a device that is too slow: the page is shown at once. Before the application is there, there is no page: the mark stands and waits for it
  function stop() {
    if (app.firstChild) return end();
    still = true;
    window.clearInterval(beat);
    drawn.concat(nameIn).forEach((a) => a.finish());
  }

  // one look at the clock per frame, from the first one to the last: also while the mark rests before it begins again, because a page that starts slowly is seen then too
  function watch(t) {
    if (over || still) return;
    if (!began) {
      began = t;
      beat = window.setInterval(() => drawn.forEach((a) => a.play()), plan.every);
    }
    slow = last && t - last > plan.slowMs ? slow + 1 : 0;
    last = t;
    if (slow >= plan.slowRun) stop();
    else window.requestAnimationFrame(watch);
  }

  function fly() {
    if (over) return;
    const seat = app.querySelector('.topbar .brand-mark');
    const to = seat && seat.getBoundingClientRect();
    if (!to || !to.width) return end();
    window.clearInterval(beat);
    // a mark at rest is painted on whole pixels, a mark in flight is not: it leaves from the pixel it stands on, so it lands on the pixel it aims at
    const dots = window.devicePixelRatio || 1;
    const whole = (v) => Math.round(v * dots) / dots;
    const rest = mark.getBoundingClientRect();
    const from = { left: whole(rest.left), top: whole(rest.top), width: rest.width };
    mark.style.left = `${from.left - rest.left}px`;
    mark.style.top = `${from.top - rest.top}px`;
    // a mark that is drawing itself again is whole before it lands. The page makes its map meanwhile: what turns and what fades a browser can carry on by itself, the line of the arc it
    // cannot. So the arc, the last of the pieces, keeps its time and fades in
    const at = Math.max.apply(null, drawn.map((a) => a.currentTime));
    if (at < plan.markMs) {
      const arc = plan.moves[plan.moves.length - 1];
      drawn.pop().cancel();
      drawn.push(mark.querySelector(`.${arc[0]}`).animate([{ opacity: 0 }, { opacity: 1 }], arc[2]));
      drawn[drawn.length - 1].currentTime = at;
      drawn.forEach((a) => (a.playbackRate = Math.max(1, (plan.markMs - at) / (plan.flight.duration * 0.8))));
    }
    bar = seat;
    bar.style.visibility = 'hidden';
    name.animate(plan.nameOut[0], plan.nameOut[1]);
    paper.animate(plan.paperOut[0], plan.paperOut[1]);
    const way = `translate(${to.left - from.left}px,${to.top - from.top}px) scale(${to.width / from.width})`;
    mark.animate([{ transform: 'none' }, { transform: way }], plan.flight).onfinish = end;
    // the clock ends the flight if the frames do not
    window.setTimeout(end, plan.flight.duration + 60);
  }

  // the time of the application is over, or its script cannot be fetched: nothing waits for it any more. A page that is there is shown, if a flight does not do so already, and the empty
  // page is left to its words
  function words() {
    window.removeEventListener('error', failed, true);
    if (!bar) end();
    if (app.firstChild) return;
    const kept = document.querySelector('body > noscript');
    if (!kept || document.getElementById('intro')) return;
    const box = document.createElement('div');
    box.innerHTML = kept.textContent;
    const intro = box.querySelector('#intro');
    if (!intro) return;
    const style = document.createElement('style');
    style.textContent = plan.words;
    intro.appendChild(style);
    document.body.appendChild(intro);
  }
  function failed(e) {
    if (e.target && e.target.type === 'module') words();
  }
  window.setTimeout(words, plan.wordsAt);
  window.addEventListener('error', failed, true);

  if (calm.matches || document.visibilityState !== 'visible') return end();
  plan.acts.forEach((act) => hear(window, act, stop));
  hear(document, 'visibilitychange', () => document.visibilityState !== 'visible' && end());
  hear(window, 'pagehide', end);
  hear(window, 'resize', () => bar && end());
  hear(calm, 'change', () => calm.matches && end());
  // told in the frame that paints the page for the first time. A flight that is due begins in that very frame: a timer would wait until the page has made its map. What flies and fades are
  // whole elements, by transform and opacity, which a browser can carry on by itself while the script of the page is busy
  hear(cover, 'ready', () => {
    const left = began ? plan.flyAt - (window.performance.now() - began) : plan.flyAt;
    if (still) end();
    else if (left > 0) window.setTimeout(fly, left);
    else fly();
  });
  drawn = plan.moves.map((m) => mark.querySelector(`.${m[0]}`).animate(m[1], m[2]));
  nameIn = name.animate(plan.nameIn[0], plan.nameIn[1]);
  // last: a browser that lacks one of the words above has no cover, and no opening
  cover.hidden = false;
  window.requestAnimationFrame(watch);
}

/** The text of the script element: the function above and its plan. No `<` of the plan can end the element. */
export function openingScript(tokens) {
  return `(${runOpening})(document,window,${JSON.stringify(openingPlan(tokens)).replace(/</g, '\\u003c')})`;
}

const APP = '<div id="app"></div>';

/** The page with the opening in it: the style at the end of the head, the cover and its script right after the element of the application. Throws when a part of the page is missing. */
export function applyOpening(html, { tokens, name } = {}) {
  if (!tokens) throw new Error('no tokens');
  if (html.split(APP).length !== 2 || !/<\/head>/i.test(html)) throw new Error('the page has no head or no element of the application');
  const cover = `${coverHtml(name ?? siteName(html))}<script>${openingScript(tokens)}</script>`;
  return html.replace(/<\/head>/i, () => `<style>${coverStyle(tokens)}</style></head>`).replace(APP, () => `${APP}\n    ${cover}`);
}

/** The Vite plugin; it stands after `siteBuild()`, whose `#intro` it relies on. Builds only: the dev server shows the application without an opening. On any exception, a warning line and the page as it was. */
export function opening({ tokensFile, log = console.log } = {}) {
  let root = process.cwd();
  return {
    name: 'opening',
    apply: 'build',
    configResolved(config) {
      root = config.root;
    },
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        try {
          return applyOpening(html, { tokens: readTokens(readFileSync(tokensFile ?? path.join(root, 'src', 'styles', 'tokens.css'), 'utf8'), OPENING_TOKENS) });
        } catch (e) {
          log(`::warning::opening: ${e instanceof Error ? e.message : String(e)}`);
          return html;
        }
      },
    },
  };
}
