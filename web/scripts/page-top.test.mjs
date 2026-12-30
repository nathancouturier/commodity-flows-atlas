/**
 * Every page of the panel opens at its top, whatever page was open before it and wherever its text was left (src/components/DetailPanel.tsx). A page that follows
 * one of its kind is drawn in the same element, and that element stays where it was left until something writes its scroll: the panel does, once for every kind.
 * A link that names a company (`co=`) still opens on the row of the company, and a page opened with Enter still gives its title the focus.
 *
 * The panel is the site's own, with its views and the files of data/, drawn in a document of a few lines; the pages are opened through the address, as a link, a
 * bookmark or Back does.
 *
 *     node --test web/scripts/page-top.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.resolve(web, '../data');
const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
const src = (f) => fs.readFileSync(path.join(web, 'src', f), 'utf8');

// ---------------------------------------------------------------- the panel, and the files it asks for
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'page-top-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'panel.mjs');
await build({
  stdin: {
    contents: `
      export { DetailPanel } from './components/DetailPanel.tsx';
      export { loadCatalogue } from './lib/data.ts';
      export { selection } from './lib/store.ts';
      export { h, render } from 'preact';`,
    resolveDir: path.join(web, 'src'),
    loader: 'ts',
  },
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: out,
  logLevel: 'error',
  jsx: 'automatic',
  jsxImportSource: 'preact',
  loader: { '.css': 'empty' },
  absWorkingDir: web,
  nodePaths: [path.join(web, 'node_modules')],
  define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}', __BUILD_COMMIT__: '""', __BUILD_DATE__: '""', __RELEASE_NUMBER__: '""', __RELEASE_DATE__: '""' },
  // the library of the charts never arrives: this document has no canvas, and the page around a chart does not wait for it
  plugins: [
    {
      name: 'no-charts',
      setup(b) {
        b.onResolve({ filter: /^uplot/ }, () => ({ path: 'uplot', namespace: 'never' }));
        b.onLoad({ filter: /.*/, namespace: 'never' }, () => ({ contents: 'await new Promise(() => {});' }));
      },
    },
  ],
});
globalThis.fetch = async (url) => {
  const at = path.join(DATA, String(url).replace(/^\.\/data\//, ''));
  if (!fs.existsSync(at)) return { ok: false, status: 404 };
  const text = fs.readFileSync(at, 'utf8');
  return { ok: true, status: 200, json: async () => JSON.parse(text) };
};

// ---------------------------------------------------------------- a document of a few lines
/** The height of the text that the panel shows, and of one line of it: every text of a page is a line of its own. */
const VIEW = 400;
const LINE = 10;
/** Who watches the page (a MutationObserver), told once the task that changed it is done; `changes` counts what changed. */
const watchers = [];
let changes = 0;
let telling = false;
function changed() {
  changes++;
  if (telling) return;
  telling = true;
  queueMicrotask(() => {
    telling = false;
    for (const f of watchers) f();
  });
}
/** As much of an element as Preact needs to draw the panel, and as the panel and this test read. */
class El {
  #data;
  #scroll = 0;
  constructor(name, data) {
    Object.assign(this, { nodeType: name ? 1 : 3, localName: name, childNodes: [], parentNode: null, style: { setProperty() {} }, attributes: [], dataset: {}, attrs: {}, onclick: null, on: {}, clientWidth: 0, scrollWidth: 0 });
    this.#data = data;
  }
  get data() { return this.#data; }
  set data(v) { this.#data = v; changed(); }
  get firstChild() { return this.childNodes[0] ?? null; }
  get nextSibling() { const l = this.parentNode?.childNodes ?? []; return l[l.indexOf(this) + 1] ?? null; }
  get isConnected() { return this === document || !!this.parentNode?.isConnected; }
  insertBefore(n, at) {
    n.parentNode?.removeChild(n);
    this.childNodes.splice(at ? this.childNodes.indexOf(at) : this.childNodes.length, 0, n);
    n.parentNode = this;
    changed();
    return n;
  }
  appendChild(n) { return this.insertBefore(n, null); }
  removeChild(n) { this.childNodes.splice(this.childNodes.indexOf(n), 1); n.parentNode = null; changed(); return n; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k] ?? null; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(type, f) { this.on[type] = f; }
  removeEventListener(type) { delete this.on[type]; }
  click() { this.on.click.call(this, { type: 'click', preventDefault() {}, stopPropagation() {} }); }
  focus() { focused = this; }
  get textContent() { return this.nodeType === 3 ? String(this.data) : this.childNodes.map((n) => n.textContent).join(''); }
  /** the elements under this one, in the order of the page */
  all() { return this.childNodes.flatMap((n) => (n.nodeType === 1 ? [n, ...n.all()] : [])); }
  /** `name.class[attribute="value"]:only-child`, with any of the four, after the same for its parent and ` > ` */
  matches(selector) {
    const [own, parent] = selector.split(' > ').reverse();
    const part = /^([a-z]\w*)?(?:\.([\w-]+))?(?:\[([\w-]+)="([^"]*)"\])?(:only-child)?$/.exec(own);
    assert.ok(part, `this document does not read the selector ${selector}`);
    const [, name, cls, attr, value, only] = part;
    if (name && name !== this.localName) return false;
    if (cls && !(this.attrs.class ?? '').split(' ').includes(cls)) return false;
    if (attr && this.attrs[attr] !== value) return false;
    if (only && this.parentNode.childNodes.length > 1) return false;
    return !parent || this.parentNode.matches(parent);
  }
  querySelectorAll(selector) { return this.all().filter((e) => e.matches(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }
  closest(selector) { return this.matches(selector) ? this : (this.parentNode?.closest(selector) ?? null); }
  /** where the text was put last: nothing brings it back to its top on its own */
  get scrollTop() { return this.#scroll; }
  set scrollTop(v) { this.#scroll = Math.max(0, v); }
  get lines() { return this.nodeType === 3 ? [this] : this.childNodes.flatMap((n) => n.lines); }
  get offsetHeight() { return LINE * this.lines.length; }
  get clientHeight() { return this.matches('.panel-scroll') ? VIEW : this.offsetHeight; }
  /** from the top of the text that the panel shows */
  getBoundingClientRect() {
    const page = this.closest('.panel-scroll');
    const top = page === this ? 0 : LINE * page.lines.indexOf(this.lines[0]) - page.scrollTop;
    return { top, bottom: top + this.offsetHeight };
  }
}
/** What took the focus last, and what the window listens to. */
let focused = null;
const heard = {};
const tell = (type, event) => heard[type].forEach((f) => f({ type, ...event }));
const document = Object.assign(new El('#document'), {
  title: '',
  body: new El('body'),
  createElement: (n) => new El(n),
  createElementNS: (_, n) => new El(n),
  createTextNode: (t) => new El('', t),
  getElementById: () => null,
});
document.documentElement = document.appendChild(new El('html'));
document.documentElement.appendChild(document.body);
// what leaves the page loses the focus to the body
Object.defineProperty(document, 'activeElement', { get: () => (focused?.isConnected ? focused : document.body) });
const goTo = (_, __, url) => { location.hash = url.startsWith('#') ? url : ''; };
Object.assign(globalThis, {
  window: globalThis,
  document,
  location: { hash: '', search: '', pathname: '/', href: 'http://localhost/' },
  history: { state: null, pushState: goTo, replaceState: goTo },
  localStorage: { getItem: () => null, setItem() {} },
  // the mark of a page on its way does not move for a visitor who asks for less motion
  matchMedia: (q) => ({ matches: /reduced-motion/.test(q), addEventListener() {}, removeEventListener() {}, addListener() {} }),
  addEventListener: (type, f) => (heard[type] ??= []).push(f),
  removeEventListener() {},
  requestAnimationFrame: (f) => setTimeout(f, 0),
  cancelAnimationFrame: clearTimeout,
  MutationObserver: class { constructor(f) { watchers.push(f); } observe() {} disconnect() {} },
});

const { DetailPanel, loadCatalogue, selection, h, render } = await import(out);
await loadCatalogue();
const root = document.body.appendChild(new El('div'));
render(h(DetailPanel), root);

const text = () => root.querySelector('.panel-scroll');
const title = () => root.querySelector('.detail-title');
/** Until the page is drawn: nothing of it is on its way any more, and nothing of it changes for a few frames. */
async function drawn() {
  for (let i = 0, was = -1; i < 500; i++) {
    for (let n = 0; n < 6; n++) await new Promise((ok) => setTimeout(ok, 0));
    if (was === changes && text() && !root.querySelector('.skeleton')) return;
    was = changes;
  }
  assert.fail(`${location.hash} is not drawn`);
}
/** Opens the page of an address (`country:CHE&co=glencore`): where its text stands in the first frame, once the page is drawn. */
async function open(address) {
  location.hash = `#sel=${address}`;
  tell('hashchange');
  // the promises that the change of the address settles draw the page: no frame comes before them
  for (let i = 0; i < 20; i++) await null;
  const first = text()?.scrollTop ?? 0;
  await drawn();
  return first;
}

// ---------------------------------------------------------------- the pages
const assets = ['mines', 'smelters', 'ports', 'fields', 'refineries', 'lng', 'pipelines', 'storage'].flatMap((f) => json(`infrastructure/${f}.geojson`).features.map((x) => x.properties));
/** Pages of every kind that an address can name (HASH_KINDS in src/lib/store.ts), in the order in which they are opened. */
const PAGES = {
  country: ['SAU', 'USA', 'EU27'],
  // the last with a company that no page lists
  commodity: ['crude-oil', 'copper', 'tin&co=nobody'],
  route: ['C3', 'C5'],
  lane: json('freight/lanes/crude-oil.json').lanes.slice(0, 2).map((l) => l.id),
  chokepoint: ['hormuz', 'panama'],
  vessel: ['capesize', 'panamax'],
  event: json('freight/events.json').slice(0, 2).map((e) => e.id),
  board: ['chokepoints', 'freight-now'],
  // two of each type of asset
  infra: [...new Set(assets.map((a) => a.type))].flatMap((type) => assets.filter((a) => a.type === type).slice(0, 2).map((a) => `${a.id}:${type}`)),
};
/** Opens the pages one after the other, twice, and leaves the text of each lower down: which of them did not open at its top. */
async function lowerDown(pages) {
  const list = [];
  for (const p of [...pages, ...pages]) {
    const first = await open(p);
    if (first || text().scrollTop) list.push(`${p} at ${first}, then ${text().scrollTop}`);
    text().scrollTop = 600;
  }
  return list;
}

test('every kind of page opens at its top after another page of its kind, on a first visit and on a second', async () => {
  const kinds = /const HASH_KINDS[^=]*= \[([^\]]*)\]/.exec(src('lib/store.ts'))[1].match(/\w+/g);
  assert.deepEqual(Object.keys(PAGES).sort(), kinds.sort(), 'the kinds of page of the atlas');
  assert.ok(PAGES.infra.length > 12, 'the types of asset');
  for (const [kind, ids] of Object.entries(PAGES)) assert.deepEqual(await lowerDown(ids.map((id) => `${kind}:${id}`)), [], kind);
});

test('the port and the refinery of a place can share an id: they are two pages, and each opens at its top', async () => {
  const twins = assets.filter((a) => assets.some((b) => b.id === a.id && b.type !== a.type)).sort((a, b) => a.id.localeCompare(b.id));
  assert.ok(twins.length > 1, 'assets that share an id');
  assert.deepEqual(await lowerDown(twins.map((a) => `infra:${a.id}:${a.type}`)), []);
});

test('a link that names a company opens on its row, on a first visit and on a second, and the page that follows opens at its top', async () => {
  for (const walk of [
    ['country:CHE&co=glencore', 'country:SAU'],
    // the page that follows can name the same company: its row is looked for again
    ['commodity:copper&co=glencore', 'commodity:zinc&co=glencore', 'commodity:tin'],
    ['vessel:capesize&co=clarksons', 'vessel:panamax&co=clarksons', 'vessel:handysize'],
  ])
    for (const address of [...walk, ...walk]) {
      await open(address);
      if (!address.includes('&co=')) {
        assert.equal(text().scrollTop, 0, address);
        text().scrollTop = 600;
        continue;
      }
      const row = root.querySelector('.co-hit')?.getBoundingClientRect();
      assert.ok(row, `${address}: the page lists the company`);
      assert.ok(row.top >= 0 && row.bottom <= VIEW, `${address}: its row is in view, not from ${row.top} to ${row.bottom}`);
      assert.ok(text().scrollTop > VIEW, `${address}: the row stands far below the top of the page`);
    }
});

test('a page opened with Enter from a link to a page of its kind takes the focus to its title and opens at its top; with a click the focus stays off the title', async () => {
  // no key on a view: the title stays the same element from one page to the next of its kind, and keeps the focus it holds when Back brings the page before
  const counted = json('freight/routes.json').find((r) => r.shareOn);
  assert.ok(counted, 'a route whose flow is counted on another route');
  for (const [from, link, to] of [
    ['country:DEU', 'European Union', 'country:EU27'],
    ['country:EU27', 'Germany', 'country:DEU'],
    ['commodity:nickel', 'Ferro-alloys', 'commodity:ferro-alloys'],
    ['vessel:panamax', 'Benchmarks', 'vessel:kamsarmax'],
    ['chokepoint:singapore', 'Strait of Malacca', 'chokepoint:malacca'],
    [`route:${counted.id}`, 'Open the Atlas corridor', `route:${counted.shareOn}`],
  ])
    for (const by of ['Enter', 'click']) {
      await open(from);
      text().scrollTop = 600;
      const button = text().querySelectorAll('button').find((b) => b.textContent.startsWith(link));
      assert.ok(button, `${from}: a link "${link}"`);
      button.focus();
      if (by === 'Enter') tell('keydown', { key: 'Enter' });
      else tell('pointerdown');
      button.click();
      await drawn();
      const at = `${from}, "${link}", ${by}`;
      assert.equal(`${selection.peek().kind}:${selection.peek().id}`, to, at);
      assert.equal(document.activeElement === title(), by === 'Enter', `${at}: the focus is on ${document.activeElement.localName} "${document.activeElement.textContent.slice(0, 40)}"`);
      assert.equal(text().scrollTop, 0, at);
    }
});
