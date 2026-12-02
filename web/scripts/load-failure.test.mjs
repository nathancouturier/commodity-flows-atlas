/**
 * What the atlas says when a part of it cannot be loaded and the page has not reloaded itself (src/lib/loadFailure.ts, read by the lazy
 * page views of DetailPanel.tsx and by AboutHost.tsx): `node --test web/scripts/load-failure.test.mjs`.
 * The guard against a reload loop (src/lib/reloadGuard.ts, tested in no-storage.test.mjs) is not changed; this adds the statement for the
 * case where it says no.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { LOAD_FAILED, loadFailed, loaded, onPreloadError } from '../src/lib/loadFailure.ts';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const srcRoot = path.join(here, '..', 'src');
const read = (rel) => fs.readFileSync(path.join(srcRoot, rel), 'utf8');
const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));

/** The handler's collaborators, made: the event and the page's own reload, each counted. */
function made() {
  const calls = { prevented: 0, reloads: 0 };
  return { calls, e: { preventDefault: () => calls.prevented++ }, reload: () => calls.reloads++ };
}

test('the sentence is a statement of fact that passes the text rules, and names the two causes it cannot tell apart', () => {
  assert.equal(LOAD_FAILED, "This part of the atlas could not be loaded: its file did not arrive, or the site's files have changed since this page was opened.");
  assert.deepEqual(breaks(LOAD_FAILED), []);
  assert.doesNotMatch(LOAD_FAILED, /reload|refresh|try again|click|press/i, 'no instruction, and no button to press');
});

test('a page that may reload does so once and says nothing; one that may not says so and does not reload', () => {
  loadFailed.value = false;
  for (const nav of [{ type: 'navigate' }, { type: 'back_forward' }, { type: 'prerender' }]) {
    const m = made();
    onPreloadError(m.e, nav, m.reload);
    assert.deepEqual(m.calls, { prevented: 1, reloads: 1 }, `${nav.type}: the event is cancelled and the page reloads once`);
    assert.equal(loadFailed.value, false, `${nav.type}: nothing is said, the page is about to be replaced`);
  }
  // the page is itself the result of a reload, or its navigation entry is missing: no reload, and the failure is recorded
  for (const nav of [{ type: 'reload' }, undefined, null]) {
    loadFailed.value = false;
    const m = made();
    onPreloadError(m.e, nav, m.reload);
    assert.deepEqual(m.calls, { prevented: 0, reloads: 0 }, `${JSON.stringify(nav)}: no reload, and the event is left alone`);
    assert.equal(loadFailed.value, true, `${JSON.stringify(nav)}: the failure is recorded`);
  }
});

test('no loop: a second failure on a page that a reload opened never reloads, whatever the number of failures', () => {
  loadFailed.value = false;
  const m = made();
  for (let i = 0; i < 5; i++) onPreloadError(m.e, { type: 'reload' }, m.reload);
  assert.equal(m.calls.reloads, 0);
});

test('a load that fails after the guard said no gives the statement in the module\'s place; a load that succeeds clears it', async () => {
  const FAILED = { default: 'the statement' };
  const GOOD = { default: 'the view' };
  loadFailed.value = false;
  // a failure that is not the guard's branch (a bug in the part) is thrown as before
  await assert.rejects(() => loaded(() => Promise.reject(new Error('bug')), FAILED), /bug/);
  assert.equal(loadFailed.value, false);
  // the guard said no: the statement stands in
  loadFailed.value = true;
  assert.equal(await loaded(() => Promise.reject(new Error('404')), FAILED), FAILED);
  assert.equal(loadFailed.value, true, 'it stays while nothing has loaded');
  // a later load that succeeds clears it, and gives the module
  assert.equal(await loaded(() => Promise.resolve(GOOD), FAILED), GOOD);
  assert.equal(loadFailed.value, false);
  // and with no failure recorded a good load changes nothing
  assert.equal(await loaded(() => Promise.resolve(GOOD), FAILED), GOOD);
  assert.equal(loadFailed.value, false);
});

test('main.tsx hands the event, the page\'s navigation entry and its reload to the handler, and nothing else decides', () => {
  const main = read('main.tsx');
  assert.match(main, /import \{ onPreloadError \} from '\.\/lib\/loadFailure';/);
  assert.match(main, /window\.addEventListener\('vite:preloadError', \(e\) =>\n\s+onPreloadError\(e, performance\.getEntriesByType\?\.\('navigation'\)\[0\] as PerformanceNavigationTiming \| undefined, \(\) => location\.reload\(\)\),\n\);/);
  const lib = read('lib/loadFailure.ts');
  assert.equal(lib.match(/shouldReload\(/g)?.length, 1, 'the guard is asked in one place');
  assert.match(lib, /import \{ shouldReload \} from '\.\/reloadGuard\.ts';/);
  assert.doesNotMatch(lib, /setTimeout|setInterval|localStorage|sessionStorage|fetch\(/, 'no timer, nothing stored, no request');
});

test('the two places that load a part of the atlas read the signal and print the sentence from the one constant', () => {
  const panel = read('components/DetailPanel.tsx');
  const about = read('components/AboutHost.tsx');
  // the page views: every one goes through the wrapper, which asks lib/loadFailure.ts; the statement is a status in the panel's own placeholder style
  assert.match(panel, /import \{ LOAD_FAILED, loaded \} from '\.\.\/lib\/loadFailure';/);
  assert.match(panel, /lazy\(\(\) => loaded\(load, \{ default: LoadFailed \}\)\)/);
  assert.equal(panel.match(/\blazy\(/g)?.length, 1, 'no view is lazy on its own: they all pass the wrapper');
  assert.equal(panel.match(/^const \w+View = view\(\(\) => import\('\.\/views\/\w+'\)\);$/gm)?.length, 11, 'the eleven views');
  const failed = panel.slice(panel.indexOf('function LoadFailed()'), panel.indexOf('/** A view that loads'));
  assert.match(failed, /role="status"/);
  assert.match(failed, /<Placeholder>\{LOAD_FAILED\}<\/Placeholder>/);
  assert.doesNotMatch(failed, /<button|onClick/, 'no button, no instruction');
  // not a lone placeholder of .panel-scroll: the tab title would then read "Unknown <kind>"
  assert.doesNotMatch(failed, /panel-scroll/);
  // the About window: where it never opened, the statement is the map notice's own element and style
  assert.match(about, /import \{ LOAD_FAILED, loadFailed \} from '\.\.\/lib\/loadFailure';/);
  assert.match(about, /setFailed\(loadFailed\.peek\(\)\)/);
  assert.match(about, /<div class="map-notice glass" role="status">\s+\{LOAD_FAILED\}\s+<\/div>/);
  assert.match(about, /loadFailed\.value = false;\n\s+setDialog/, 'a window that loads clears it');
  assert.match(about, /aboutTab\.value = null;/, 'the window stays closed so that the button can try again');
  // the sentence is typed once
  for (const f of walk(srcRoot).filter((x) => /\.tsx?$/.test(x))) {
    const rel = path.relative(srcRoot, f);
    if (rel === path.join('lib', 'loadFailure.ts')) continue;
    assert.ok(!fs.readFileSync(f, 'utf8').includes('files have changed since this page was opened'), `${rel} types the sentence`);
  }
});

test('the Guide gains nothing: the statement is not a control', () => {
  const guide = read('lib/guide.ts');
  assert.ok(!guide.includes('files have changed since this page was opened'));
});
