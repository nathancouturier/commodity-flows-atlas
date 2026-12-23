/**
 * Nothing is stored in the browser, and the address is written by one file. This is a rule of the owner, made enforceable: the list of exceptions
 * is empty, and an entry in it needs the owner's word.
 *
 *     node --test web/scripts/no-storage.test.mjs
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { shouldReload } from '../src/lib/reloadGuard.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.resolve(here, '..');
const srcRoot = path.join(webRoot, 'src');

// file (relative to web/src) -> the words it may hold, with the reason. An entry needs the owner's word: the list is empty.
const ALLOWED = {};

const STORES = ['localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'caches.open', 'caches.match', 'navigator.serviceWorker', 'window.name'];
const ADDRESS = ['location.hash', 'history.pushState', 'history.replaceState'];
const ADDRESS_FILE = 'lib/store.ts';

const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
const files = walk(srcRoot).filter((f) => /\.tsx?$/.test(f)).map((f) => path.relative(srcRoot, f).split(path.sep).join('/'));

/** The code of a file without its comments (a string that holds `//` is not cut: the scan only needs the words, so a rare miss in a string is harmless). */
export function code(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`\\])\/\/.*$/gm, '$1');
}
const holds = (text, word) => new RegExp(word.replace(/[.]/g, '\\.') + '(?![A-Za-z0-9_$])').test(text);
const src = (rel) => fs.readFileSync(path.join(srcRoot, rel), 'utf8');

test('the list of exceptions is empty', () => {
  assert.deepEqual(Object.keys(ALLOWED), [], 'an exception needs the owner\'s word');
});

test('the scan sees the source files', () => {
  assert.ok(files.length > 50 && files.includes('main.tsx') && files.includes(ADDRESS_FILE), `${files.length} files`);
});

test('no file of web/src uses a browser storage, a cookie, a cache, a service worker or window.name', () => {
  const found = [];
  for (const f of files) {
    const text = code(src(f));
    for (const w of STORES) if (holds(text, w) && !(ALLOWED[f] ?? []).includes(w)) found.push(`${f}: ${w}`);
  }
  assert.deepEqual(found, []);
});

test('no file but lib/store.ts reads or writes the address', () => {
  const found = [];
  for (const f of files) {
    if (f === ADDRESS_FILE) continue;
    const text = code(src(f));
    for (const w of ADDRESS) if (holds(text, w)) found.push(`${f}: ${w}`);
  }
  assert.deepEqual(found, []);
});

test('the scan finds a use in a made file and ignores a comment', () => {
  assert.ok(holds(code('const a = sessionStorage.getItem("x");'), 'sessionStorage'));
  assert.ok(holds(code('x(window.name)'), 'window.name'));
  assert.ok(!holds(code('// sessionStorage was here\nconst a = 1;'), 'sessionStorage'));
  assert.ok(!holds(code('/* localStorage */ const a = 1;'), 'localStorage'));
  assert.ok(!holds(code('const a = windowname;'), 'window.name'));
  assert.ok(holds(code('const a = location.hash;'), 'location.hash'));
});

test('the page ships no service worker', () => {
  const found = [];
  const publicDir = path.join(webRoot, 'public');
  // data/ is a symlink to the repository's data: it holds no script, and following it would scan files that are not the site's code
  const list = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.name === 'data' ? [] : e.isDirectory() ? list(path.join(dir, e.name)) : [path.join(dir, e.name)]));
  for (const f of list(publicDir)) if (/sw\.js|service-worker/i.test(path.basename(f))) found.push(path.relative(webRoot, f));
  assert.deepEqual(found, []);
  assert.doesNotMatch(fs.readFileSync(path.join(webRoot, 'index.html'), 'utf8'), /serviceWorker/);
});

test('the guard against a reload loop asks the navigation entry and fails closed', () => {
  assert.equal(shouldReload(undefined), false, 'no entry');
  assert.equal(shouldReload(null), false, 'no entry');
  assert.equal(shouldReload({ type: 'reload' }), false, 'the page is itself a reload');
  assert.equal(shouldReload({ type: 'navigate' }), true);
  assert.equal(shouldReload({ type: 'back_forward' }), true);
  assert.equal(shouldReload({ type: 'prerender' }), true);
});

test('main.tsx reloads through the handler that asks shouldReload, with no timer and no load listener', () => {
  const main = code(src('main.tsx'));
  const handler = code(src('lib/loadFailure.ts'));
  assert.match(main, /import \{ onPreloadError \} from '\.\/lib\/loadFailure';/);
  assert.match(main, /onPreloadError\(e, performance\.getEntriesByType\?\.\('navigation'\)\[0\] as PerformanceNavigationTiming \| undefined, \(\) => location\.reload\(\)\)/);
  assert.match(handler, /import \{ shouldReload \} from '\.\/reloadGuard\.ts';/);
  assert.match(handler, /if \(!shouldReload\(nav\)\) \{\n\s+loadFailed\.value = true;\n\s+return;\n\s+\}\n\s+e\.preventDefault\(\);\n\s+reload\(\);/);
  assert.equal((handler.match(/shouldReload\(/g) ?? []).length, 1);
  assert.doesNotMatch(main, /shouldReload/, 'main.tsx does not decide');
  assert.equal((main.match(/'vite:preloadError'/g) ?? []).length, 1);
  assert.equal((main.match(/location\.reload\(\)/g) ?? []).length, 1);
  assert.doesNotMatch(main, /setTimeout|setInterval/);
  assert.doesNotMatch(handler, /setTimeout|setInterval/);
  assert.doesNotMatch(main, /addEventListener\(\s*'load'/);
});

test('reloadGuard.ts has no import and touches no storage', () => {
  const g = code(src('lib/reloadGuard.ts'));
  assert.doesNotMatch(g, /^\s*import\b/m);
  for (const w of STORES) assert.ok(!holds(g, w), w);
});
