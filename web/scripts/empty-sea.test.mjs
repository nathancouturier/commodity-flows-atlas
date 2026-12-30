/**
 * What a click on empty sea takes away (`clickEmptySea` of src/lib/store.ts): `node --test web/scripts/empty-sea.test.mjs`.
 * The page open closes; the commodity chosen goes with its own page, or by itself when no page is open, and a page opened over its map goes
 * first and alone. The store of the site runs on a page of stand-ins; the map's controller, which needs the map library, is read as text.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { fakePage, inPage } from './fake-page.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');

/** The store as an address opens it, and what it writes in the history. */
async function openAt(hash) {
  const location = { hash, pathname: '/atlas/', search: '' };
  const written = [];
  const note = (how) => (_state, _title, url) => {
    written.push(`${how} ${url}`);
    location.hash = url.startsWith('#') ? url : '';
  };
  const history = { state: null, pushState: note('new'), replaceState: note('same') };
  const store = await inPage('lib/store.ts', fakePage(), { extra: { location, history } });
  const view = () => ({ family: store.family.value, commodity: store.commodity.value, page: store.selKey(store.selection.value) });
  /** The address after what was done, as the app writes it. */
  const address = async () => {
    store.writeHash();
    await Promise.resolve();
    return location.hash;
  };
  return { store, view, address, written };
}

const WHOLE = { family: 'all', commodity: null, page: '' };

test('the commodity goes with its own page in one click, and the address is that of the whole atlas', async () => {
  const s = await openAt('#f=energy&c=crude-oil&sel=commodity%3Acrude-oil');
  assert.deepEqual(s.view(), { family: 'energy', commodity: 'crude-oil', page: 'commodity:crude-oil' });
  await s.address();
  s.written.length = 0;
  s.store.clickEmptySea();
  assert.deepEqual(s.view(), WHOLE);
  assert.equal(await s.address(), '');
  assert.deepEqual(s.written, ['new /atlas/'], 'one entry in the history: Back returns to the commodity');
});

test('the commodity goes by itself when its page was closed before', async () => {
  const s = await openAt('#f=energy&c=crude-oil');
  s.store.clickEmptySea();
  assert.deepEqual(s.view(), WHOLE);
});

test('a page opened over the map of the commodity closes first, and the next click clears the commodity', async () => {
  for (const sel of ['country:SAU', 'lane:crude-oil:SAU-CHN', 'route:td3c', 'chokepoint:hormuz', 'infra:ras-tanura:port']) {
    const s = await openAt(`#f=energy&c=crude-oil&sel=${encodeURIComponent(sel)}`);
    assert.equal(s.view().page, sel);
    s.store.clickEmptySea();
    assert.deepEqual(s.view(), { family: 'energy', commodity: 'crude-oil', page: '' }, sel);
    s.store.clickEmptySea();
    assert.deepEqual(s.view(), WHOLE, sel);
  }
});

test('with no commodity chosen the page closes, and nothing else changes: a family, a vessel class and the switches of the layers stay', async () => {
  const country = await openAt('#sel=country%3ASAU');
  country.store.clickEmptySea();
  assert.deepEqual(country.view(), WHOLE);
  country.store.clickEmptySea();
  assert.deepEqual(country.view(), WHOLE);

  const metals = await openAt('#f=metals&sel=country%3ACHL');
  metals.store.toggleLayer('routes', false);
  metals.store.clickEmptySea();
  metals.store.clickEmptySea();
  assert.deepEqual(metals.view(), { family: 'metals', commodity: null, page: '' });
  assert.equal(metals.store.layers.value.routes, false);

  const capes = await openAt('#f=freight&v=capesize&sel=vessel%3Acapesize');
  capes.store.clickEmptySea();
  assert.deepEqual(capes.view(), { family: 'freight', commodity: null, page: '' });
  assert.deepEqual([...capes.store.vesselClasses.value], ['capesize']);
});

test('the switches of the layers and the year stay when the commodity is cleared, as with the × of the Controls', async () => {
  const s = await openAt('#f=energy&c=coal&y=2019&sel=commodity%3Acoal');
  s.store.toggleLayer('infrastructure', false);
  s.store.clickEmptySea();
  assert.deepEqual(s.view(), WHOLE);
  assert.equal(s.store.layers.value.infrastructure, false);
  assert.equal(s.store.year.value, 2019);
  // one function for the two of them
  const panel = src('components/SidePanel.tsx');
  assert.match(panel, /import \{[^}]*\bpickFamily,[^}]*\} from '\.\.\/lib\/store';/);
  assert.match(panel, /onClear=\{current \|\| commodityFamily \? \(\) => pick\('all'\) : undefined\}/);
  assert.match(src('lib/store.ts'), /if \(commodity\.peek\(\) && \(!page \|\| page === 'commodity'\)\) pickFamily\('all'\);/);
});

test('the map asks for it only where nothing is under the pointer, and not at the second click of a double-click', () => {
  const c = src('map/controller.ts');
  const from = c.indexOf('function wireCountryInteraction(');
  const handler = c.slice(c.indexOf("m.on('click', (e) => {", from), c.indexOf('selectionHighlight(m);', from));
  const order = ["closest?.('.cp, .share-label, .maplibregl-marker')) return;", 'if (hits.length) return;', "if (id && id !== '-99') select({ kind: 'country', id });", 'else if (e.originalEvent.detail < 2 && !closesAList) clickEmptySea();'];
  let at = 0;
  for (const step of order) {
    const next = handler.indexOf(step, at);
    assert.ok(next >= 0, `${step}: missing, or out of its order`);
    at = next + step.length;
  }
  assert.equal(c.split('clickEmptySea()').length, 2, 'one place asks for it');
});

test('a click that closes the list of the Search or a menu of the prices takes nothing else away', () => {
  const c = src('map/controller.ts');
  assert.match(c, /const OPEN_LISTS = '\.sr-pop\.on, \.pd-pop';/);
  // read at the press and in its capture phase: the Search closes at the loss of the focus, and the menus at the same press, on the document
  assert.match(c, /m\.getCanvasContainer\(\)\.addEventListener\('pointerdown', \(\) => \{ closesAList = !!document\.querySelector\(OPEN_LISTS\); \}, true\);/);
  // the names are those that the components draw, and an open list alone has them
  assert.ok(src('components/Search.tsx').includes("class={`sr-pop${open ? ' on' : ''}`}"));
  assert.match(src('components/PriceDrawer.tsx'), /\{open && \(\s*<div class="pd-pop" role="dialog"/);
  assert.match(src('components/PricePop.tsx'), /class=\{`pd-pop pdo-pop /);
  for (const file of ['components/PriceDrawer.tsx', 'components/PricePop.tsx']) assert.ok(src(file).includes("document.addEventListener('pointerdown', down);"), `${file}: closes at a press outside it`);
});

test('the empty part of the box around the legend lets the click through to the map, at every width', () => {
  const css = src('styles/app.css').replace(/\/\*[\s\S]*?\*\//g, '');
  const at = css.search(/\.legend-dock \{\s*pointer-events: none;\s*\}\s*\.legend-dock > \* \{\s*pointer-events: auto;\s*\}/);
  assert.ok(at > 0, 'the box lets the pointer through, and the button and the legend keep theirs');
  assert.equal(css.slice(0, at).split('{').length, css.slice(0, at).split('}').length, 'outside any @media rule');
  for (const file of fs.readdirSync(path.join(here, '../src/styles')).filter((f) => f.endsWith('.css'))) {
    for (const [, selectors, body] of src(`styles/${file}`).replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
      if (/\.legend-dock\s*(,|$)/.test(selectors.trim())) assert.ok(!/pointer-events: auto/.test(body), `${file}: ${selectors.trim()}`);
    }
  }
});

test('the Guide says it', async () => {
  const { GUIDE } = await import('../src/lib/guide.ts');
  const { text } = GUIDE.flatMap((s) => s.entries).find((e) => e.id === 'map:click');
  assert.ok(text.includes('A click on empty sea closes the page open.'));
  assert.ok(text.includes('When that page is the one of the commodity chosen, or when no page is open, the click also clears the commodity'));
});
