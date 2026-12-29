/**
 * The section "Shipping companies" of a vessel class page (src/components/Companies.tsx), drawn from the published file
 * (data/freight/shipping-companies.json) in a document of a few lines: every company of the file stands on a class page, a charterer whose page names no
 * class with the kinds of ship it takes, the shipbrokers (SSY and BRS among them) on every page that has the section; a long list shows its first rows and
 * "Show all", and the whole list when a link names a company that is not among them; every row shows a source and a year.
 *
 * The names, the counts and the years are read from the file: a new entry changes nothing here.
 *
 *     node --test web/scripts/shipping-companies.test.mjs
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

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'shipping-companies-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const out = path.join(tmp, 'block.mjs');
await build({
  stdin: {
    contents: `
      export { ShippingCompaniesBlock, companySlug } from './components/Companies.tsx';
      export { companyFilter } from './lib/store.ts';
      export { sources, countries } from './lib/data.ts';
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
  define: { 'import.meta.env': '{"BASE_URL":"./","DEV":false,"MODE":"production"}' },
});

/** As much of a document as Preact needs to draw the section and as this test reads: elements, attributes, texts, one parent each, clicks. */
class El {
  constructor(name, data) {
    Object.assign(this, { nodeType: name ? 1 : 3, localName: name, data, childNodes: [], parentNode: null, style: { setProperty() {} }, attrs: {}, attributes: [], dataset: {}, onclick: null, on: {} });
  }
  get firstChild() { return this.childNodes[0] ?? null; }
  get nextSibling() { const l = this.parentNode?.childNodes ?? []; return l[l.indexOf(this) + 1] ?? null; }
  insertBefore(n, at) {
    n.parentNode?.removeChild(n);
    this.childNodes.splice(at ? this.childNodes.indexOf(at) : this.childNodes.length, 0, n);
    n.parentNode = this;
    return n;
  }
  appendChild(n) { return this.insertBefore(n, null); }
  removeChild(n) { this.childNodes.splice(this.childNodes.indexOf(n), 1); n.parentNode = null; return n; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(type, f) { this.on[type] = f; }
  removeEventListener(type) { delete this.on[type]; }
  closest() { return null; }
  click() { this.on.click.call(this, { type: 'click', preventDefault() {}, stopPropagation() {} }); }
  /** the elements under this one, in the order of the page */
  all() { return this.childNodes.flatMap((n) => (n.nodeType === 1 ? [n, ...n.all()] : [])); }
  get text() { return this.nodeType === 3 ? this.data : this.childNodes.map((n) => n.text).join(''); }
}
Object.assign(globalThis, {
  window: globalThis,
  document: {
    documentElement: new El('html'),
    createElement: (n) => new El(n),
    createElementNS: (_, n) => new El(n),
    createTextNode: (t) => new El('', t),
    addEventListener() {},
    querySelector: () => null,
    querySelectorAll: () => [],
    getElementById: () => null,
  },
  location: { hash: '', search: '', href: 'http://localhost/' },
  localStorage: { getItem: () => null, setItem() {} },
  matchMedia: () => ({ matches: false, addEventListener() {}, addListener() {} }),
  addEventListener() {},
  history: { replaceState() {}, pushState() {} },
  requestAnimationFrame: (f) => setTimeout(f, 0),
  cancelAnimationFrame: clearTimeout,
});
// the section alone is under test: the assets of the map, which its rows count too, are left out
globalThis.fetch = async (url) => {
  const at = path.join(DATA, String(url).replace(/^\.\/data\//, ''));
  if (/infrastructure/.test(at) || !fs.existsSync(at)) return { ok: false, status: 404 };
  const text = fs.readFileSync(at, 'utf8');
  return { ok: true, status: 200, json: async () => JSON.parse(text) };
};
const { ShippingCompaniesBlock, companySlug, companyFilter, sources, countries, h, render } = await import(out);
sources.value = Object.fromEntries(json('sources.json').map((x) => [x.id, x]));
countries.value = Object.fromEntries(json('countries/index.json').map((c) => [c.c, c]));

const shipping = json('freight/shipping-companies.json');
const classes = json('freight/vessel-classes.json');
const FIRST = 6;
const settle = async () => { for (let i = 0; i < 6; i++) await new Promise((ok) => setTimeout(ok, 0)); };
const has = (e, c) => String(e.class ?? e.className ?? e.attrs.class ?? '').split(' ').includes(c);

let root = null;
/** The section of a class page as it is drawn, opened, for a link that names `co` or none: its lists with their rows, and the button after each. */
async function drawn(v, co = null) {
  if (root) render(null, root); // the page before is left
  companyFilter.value = co;
  root = new El('div');
  render(h(ShippingCompaniesBlock, { v }), root);
  await settle();
  const section = root.all().find((e) => e.localName === 'section');
  if (!section) return null;
  if (!section.all().some((e) => has(e, 'co-group'))) section.all().find((e) => e.localName === 'button').click();
  await settle();
  const read = () => {
    const lists = [];
    for (const e of section.all()) {
      if (has(e, 'co-group')) lists.push({ title: e.all().find((x) => x.localName === 'h4').text, rows: e.all().filter((x) => has(x, 'co-row')).map(rowOf), button: null });
      if (has(e, 'act-btn')) lists.at(-1).button = e;
    }
    return lists;
  };
  return { read, lists: read() };
}
const rowOf = (e) => ({
  slug: e.attrs['data-co'] ?? e.dataset.co ?? e['data-co'],
  name: e.all().find((x) => has(x, 'row-title')).text.replace(/ ↗$/, ''),
  text: e.text,
  links: e.all().filter((x) => x.localName === 'a').map((x) => ({ text: x.text, href: x.attrs.href ?? x.href })),
});

const pages = new Map();
for (const v of classes) pages.set(v.id, await drawn(v));
/** The titles of the lists of a page that hold a company, all their rows shown. */
async function listsOf(v, name) {
  const page = await drawn(v, companySlug(name));
  return (page?.lists ?? []).filter((l) => l.rows.some((r) => r.name === name)).map((l) => l.title);
}

test('SSY and BRS stand on every class page that has the section, the page that the search opens for a shipbroker among them', async () => {
  const withSection = classes.filter((v) => pages.get(v.id));
  assert.ok(withSection.length > 10, 'class pages with the section');
  // the search opens a company of the list of the brokers on the first tanker class (src/lib/search.ts)
  assert.ok(withSection.some((v) => v.id === classes.find((c) => c.segment === 'tanker').id));
  for (const word of ['SSY', 'BRS']) {
    const broker = shipping.brokers.filter((c) => new RegExp(`\\b${word}\\b`).test(c.name));
    assert.equal(broker.length, 1, word);
    for (const v of withSection) assert.deepEqual(await listsOf(v, broker[0].name), ['Shipbrokers (all segments)'], `${word} on ${v.id}`);
  }
});

const SEGMENT = { dry: 'dry-bulk', tanker: 'tankers', gas: 'gas' };

test('every shipping company stands on a class page: with the classes its page names, else with its segment or its kinds of ship', async () => {
  for (const [seg, list] of Object.entries(shipping)) {
    if (seg === 'brokers' || seg === 'terminals') continue;
    for (const c of list) {
      const where = classes.filter((v) => (c.classes?.length ? c.classes.includes(v.id) : (c.ships ?? [seg]).includes(SEGMENT[v.segment])));
      assert.ok(where.length > 0, `${seg}/${c.name}: no class page lists it`);
      const v = where[0];
      const titles = await listsOf(v, c.name);
      const mine = titles.filter((t) => (seg === 'charterers') === /charterers/i.test(t));
      assert.equal(mine.length, 1, `${seg}/${c.name} on ${v.id}: ${titles.join(', ')}`);
      assert.equal(/classes not stated/.test(mine[0]), !c.classes?.length, `${seg}/${c.name} on ${v.id}: ${mine[0]}`);
    }
  }
  // a charterer of dry bulk ships only is not on the page of a tanker
  const dryOnly = shipping.charterers.filter((c) => c.ships?.join() === 'dry-bulk');
  assert.ok(dryOnly.length > 0);
  const tanker = pages.get(classes.find((v) => v.segment === 'tanker').id).lists.flatMap((l) => l.rows.map((r) => r.name));
  for (const c of dryOnly) assert.ok(!tanker.includes(c.name), c.name);
});

test('a list of more than six companies shows the first six and "Show all", which opens and folds it', async () => {
  let long = 0;
  for (const v of classes) {
    for (const l of pages.get(v.id)?.lists ?? []) {
      assert.ok(l.rows.length <= FIRST, `${v.id}, ${l.title}: ${l.rows.length} rows`);
      if (l.button) long++;
    }
  }
  assert.ok(long > 0, 'a folded list');
  const page = await drawn(classes.find((v) => v.segment === 'dry'));
  const at = page.lists.findIndex((l) => l.title.startsWith('Shipbrokers'));
  assert.equal(page.lists[at].button.text, `Show all (${shipping.brokers.length})`);
  page.lists[at].button.click();
  await settle();
  let now = page.read()[at];
  assert.deepEqual(now.rows.map((r) => r.name), shipping.brokers.map((c) => c.name), 'the brokers in the order of the file');
  assert.equal(now.button.text, 'Show fewer');
  now.button.click();
  await settle();
  now = page.read()[at];
  assert.deepEqual(now.rows.map((r) => r.name), shipping.brokers.slice(0, FIRST).map((c) => c.name));
});

test('a link that names a company among the folded rows shows the whole list; a company among the first rows leaves it folded', async () => {
  const v = classes.find((c) => c.segment === 'tanker');
  const brokers = async (c) => (await drawn(v, companySlug(c.name))).lists.find((l) => l.title.startsWith('Shipbrokers'));
  const last = await brokers(shipping.brokers.at(-1));
  assert.equal(last.rows.length, shipping.brokers.length);
  assert.equal(last.button, null);
  const first = await brokers(shipping.brokers[1]);
  assert.equal(first.rows.length, FIRST);
  assert.ok(first.button);
});

test('every row shows a source and a year: the line of its figure, or its page after its text', async () => {
  const rows = new Map();
  const listOf = (title, v) => (/charterers/i.test(title) ? 'charterers' : /shipbrokers/i.test(title) ? 'brokers' : /terminal/i.test(title) ? 'terminals' : SEGMENT[v.segment]);
  for (const v of classes) {
    const page = await drawn(v);
    if (!page) continue;
    for (const l of page.lists) if (l.button) l.button.click();
    await settle();
    for (const l of page.read()) for (const r of l.rows) rows.set(`${listOf(l.title, v)}/${r.name}`, r);
  }
  for (const [seg, list] of Object.entries(shipping)) {
    for (const c of list) {
      const r = rows.get(`${seg}/${c.name}`);
      assert.ok(r, `${seg}/${c.name} is drawn`);
      if (c.fig) {
        assert.ok(r.text.includes(`${c.fig.what}, ${c.fig.y} ·`), `${seg}/${c.name}: ${r.text}`);
        assert.ok(r.links.some((a) => a.href === c.fig.url && a.text), `${seg}/${c.name}: the page of the figure`);
      } else {
        const year = c.y ?? `read ${c.read.slice(0, 4)}`;
        const page = r.links.find((a) => a.href === c.url && !a.text.startsWith(c.name));
        assert.ok(page, `${seg}/${c.name}: its page after its text`);
        assert.ok(r.text.includes(`${page.text}, ${year}`), `${seg}/${c.name}: ${r.text}`);
      }
    }
  }
});
