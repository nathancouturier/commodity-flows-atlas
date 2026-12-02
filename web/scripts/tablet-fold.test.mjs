/**
 * Tests of the fold of the controls on a tablet (src/lib/layoutQueries.ts `foldStep`, wired to the signals by
 * src/lib/tablet.ts) and of the layout predicates: `node --test web/scripts/tablet-fold.test.mjs`.
 * The pure module imports nothing, so it runs as it is; the wiring, which needs the signals, is checked as text here and in a browser.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { TABLET_QUERY, SHEET_QUERY, isTabletLayout, isSheetLayout, foldStep } from '../src/lib/layoutQueries.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, '..', rel), 'utf8');

/** A visitor's session: each event is applied to the state the fold keeps (before) and the signal it writes (collapsed). */
function session(start = { collapsed: false }) {
  let before = null;
  let collapsed = start.collapsed;
  const step = (open, isTablet = true) => {
    const next = foldStep({ open, isTablet, before, collapsed });
    before = next.before;
    collapsed = next.collapsed;
  };
  return {
    step,
    openPage: (isTablet) => step(true, isTablet),
    closePage: (isTablet) => step(false, isTablet),
    visitorFolds: () => { collapsed = true; },
    visitorOpens: () => { collapsed = false; },
    get collapsed() { return collapsed; },
    get before() { return before; },
  };
}

test('a page opens: the controls fold; the page closes: they return', () => {
  const s = session();
  assert.equal(s.collapsed, false);
  s.openPage();
  assert.equal(s.collapsed, true);
  assert.equal(s.before, false);
  s.closePage();
  assert.equal(s.collapsed, false);
  assert.equal(s.before, null);
});

test('the controls were folded by the visitor before the page: they stay folded when it closes', () => {
  const s = session({ collapsed: true });
  s.openPage();
  assert.equal(s.collapsed, true);
  assert.equal(s.before, true);
  s.closePage();
  assert.equal(s.collapsed, true);
  assert.equal(s.before, null);
});

test('the visitor opens the controls over the page and the page closes: they stay open', () => {
  const s = session();
  s.openPage();
  s.visitorOpens();
  s.closePage();
  assert.equal(s.collapsed, false);
  const f = session({ collapsed: true });
  f.openPage();
  f.visitorOpens();
  f.closePage();
  assert.equal(f.collapsed, false, 'folded before, opened over the page: still open');
});

test('the visitor folds the controls again over the page: the close gives back what they were before the page', () => {
  const s = session();
  s.openPage();
  s.visitorOpens();
  s.visitorFolds();
  s.closePage();
  assert.equal(s.collapsed, false);
});

test('opening a second page while one is open does not overwrite what was kept', () => {
  const s = session();
  s.openPage();
  s.openPage();
  assert.equal(s.before, false);
  s.closePage();
  assert.equal(s.collapsed, false);
  const f = session({ collapsed: true });
  f.openPage();
  f.openPage();
  f.closePage();
  assert.equal(f.collapsed, true);
});

test('not a tablet: nothing folds', () => {
  const s = session();
  s.openPage(false);
  assert.equal(s.collapsed, false);
  assert.equal(s.before, null);
  s.closePage(false);
  assert.equal(s.collapsed, false);
  const f = session({ collapsed: true });
  f.openPage(false);
  f.closePage(false);
  assert.equal(f.collapsed, true, 'a panel the visitor folded stays folded on a desktop or a phone');
});

test('a screen that becomes a tablet with a page open folds the controls, and gives them back when it stops being one', () => {
  const s = session();
  s.openPage(false); // a desktop or a phone with a page open: nothing folds
  assert.equal(s.collapsed, false);
  s.step(true, true); // the layout changes to a tablet, the page is still open
  assert.equal(s.collapsed, true);
  assert.equal(s.before, false);
  s.step(true, false); // and back
  assert.equal(s.collapsed, false);
  assert.equal(s.before, null);
  s.closePage(false);
  assert.equal(s.collapsed, false, 'a page that closes on a desktop leaves the controls as the visitor has them');
});

test('a tablet that becomes a desktop with a page open gives back what the fold folded', () => {
  const s = session();
  s.openPage(true);
  assert.equal(s.collapsed, true);
  s.step(true, false); // rotation to a desktop width, the page is still open
  assert.equal(s.collapsed, false);
  assert.equal(s.before, null);
  s.closePage(false);
  assert.equal(s.collapsed, false, 'closing the page on the desktop never leaves a folded button');
  s.step(false, true); // and a rotation back, with no page: nothing folds
  assert.equal(s.collapsed, false);
});

test('a panel the visitor folded himself is never unfolded by a change of layout', () => {
  const s = session({ collapsed: true });
  s.openPage(true);
  s.step(true, false);
  assert.equal(s.collapsed, true);
  s.closePage(false);
  assert.equal(s.collapsed, true);
  const t = session();
  t.visitorFolds();
  t.step(false, false); // a desktop with no page: nothing changes
  t.step(false, true);
  t.step(false, false);
  assert.equal(t.collapsed, true);
  // folded by the fold, unfolded by the visitor over the page, then a desktop: still open; folded again by the visitor over the page: given back as before the page
  const u = session();
  u.openPage(true);
  u.visitorOpens();
  u.step(true, false);
  assert.equal(u.collapsed, false);
  const v = session();
  v.openPage(true);
  v.visitorOpens();
  v.visitorFolds();
  v.step(true, false);
  assert.equal(v.collapsed, false);
});

test('a desktop or a phone never folds the controls itself, whatever came before', () => {
  // every sequence of a page opening or closing and of a change of layout, up to six steps, from either state of the controls
  const events = [[true, true], [false, true], [true, false], [false, false]];
  let runs = 0;
  const check = (path, start) => {
    const s = session({ collapsed: start });
    let folded = false;
    for (const [open, tab] of path) {
      const was = s.collapsed;
      s.step(open, tab);
      if (!tab && s.collapsed && !was) folded = true;
      if (!tab) assert.equal(s.before, null, `no memory kept off a tablet: ${JSON.stringify(path)}`);
    }
    assert.equal(folded, false, `a desktop folded the controls: ${JSON.stringify(path)} from ${start}`);
    // with the page closed on a desktop, the controls are open unless the visitor had folded them before the first page
    const last = path[path.length - 1];
    if (!last[1] && !last[0] && !start) assert.equal(s.collapsed, false, `the controls are open: ${JSON.stringify(path)}`);
  };
  const seqs = (depth) => (depth === 0 ? [[]] : seqs(depth - 1).flatMap((p) => events.map((e) => [...p, e])));
  for (let d = 1; d <= 6; d++) for (const p of seqs(d)) for (const start of [false, true]) check(p, start), runs++;
  assert.ok(runs > 8000, 'the sequences were walked');
});

test('a step that changes nothing returns the same state', () => {
  assert.deepEqual(foldStep({ open: false, isTablet: true, before: null, collapsed: false }), { before: null, collapsed: false });
  assert.deepEqual(foldStep({ open: false, isTablet: true, before: null, collapsed: true }), { before: null, collapsed: true });
  assert.deepEqual(foldStep({ open: true, isTablet: true, before: false, collapsed: true }), { before: false, collapsed: true });
});

// ---------------------------------------------------------------- the predicates with a fake matchMedia

/** Evaluates the width and height features the atlas's queries use (clauses joined by "and", alternatives by commas). */
function fake(w, h) {
  const clause = (c) => {
    const m = /^\(\s*(min|max)-(width|height)\s*:\s*([\d.]+)px\s*\)$/.exec(c.trim());
    assert.ok(m, `a clause the evaluator knows: ${c}`);
    const v = m[2] === 'width' ? w : h;
    return m[1] === 'min' ? v >= Number(m[3]) : v <= Number(m[3]);
  };
  return (q) => ({ matches: q.split(',').some((alt) => alt.split(/\s+and\s+/).every(clause)) });
}

test('the predicates follow the queries', () => {
  assert.equal(isTabletLayout(fake(820, 1180)), true);
  assert.equal(isSheetLayout(fake(820, 1180)), false, 'a tablet is not the sheet layout');
  assert.equal(isSheetLayout(fake(390, 844)), true);
  assert.equal(isTabletLayout(fake(390, 844)), false);
  assert.equal(isSheetLayout(fake(844, 390)), true, 'a phone held sideways');
  assert.equal(isTabletLayout(fake(844, 390)), false);
  assert.equal(isSheetLayout(fake(1440, 900)), false);
  assert.equal(isTabletLayout(fake(1440, 900)), false);
  assert.equal(isSheetLayout(fake(1024, 500)), true);
  assert.equal(isTabletLayout(fake(1024, 501)), true);
  assert.equal(isSheetLayout(fake(900, 500.5)), true, 'a fractional height between 500 and 501 is the phone, in the script as in the CSS');
  assert.equal(isTabletLayout(fake(900, 500.5)), false);
  assert.equal(isSheetLayout(fake(760, 1000)), true);
  assert.equal(isTabletLayout(fake(761, 1000)), true);
  assert.equal(isSheetLayout(fake(1025, 768)), false);
});

test('the predicates read matchMedia only when no function is given', () => {
  const asked = [];
  isTabletLayout((q) => (asked.push(q), { matches: false }));
  isSheetLayout((q) => (asked.push(q), { matches: false }));
  assert.deepEqual(asked, [TABLET_QUERY, SHEET_QUERY], 'the second predicate stops at the first false query');
  assert.equal(typeof window, 'undefined', 'this test runs without a window');
});

// ---------------------------------------------------------------- the wiring, as text

test('the effect hands the fold to foldStep and writes panelCollapsed', () => {
  const t = read('src/lib/tablet.ts');
  assert.match(t, /import \{[^}]*\beffect\b[^}]*\} from '@preact\/signals';/);
  assert.match(t, /import \{[^}]*\bpanelCollapsed\b[^}]*\} from '\.\/store';/);
  assert.match(t, /import \{[^}]*\bselection\b[^}]*\} from '\.\/store';/);
  assert.match(t, /import \{[^}]*\bfoldStep\b[^}]*\} from '\.\/layoutQueries';/);
  assert.match(t, /foldStep\(\{/);
  assert.match(t, /selection\.value/);
  assert.match(t, /panelCollapsed\.value\s*=/);
  assert.doesNotMatch(t, /localStorage|sessionStorage|indexedDB/, 'nothing is stored in the browser');
});

test('the effect reads the layout as a signal fed by matchMedia, and the controls with peek()', () => {
  const t = read('src/lib/tablet.ts');
  assert.match(t, /window\.matchMedia\(TABLET_QUERY\)/);
  assert.match(t, /addEventListener\('change'/);
  assert.match(t, /isTablet: tablet\.value/, 'the effect reads the signal, not a plain call');
  assert.doesNotMatch(t, /isTablet: isTabletLayout\(\)/);
  assert.match(t, /typeof window !== 'undefined'/, 'the module loads without a window');
  assert.match(t, /panelCollapsed\.peek\(\)/);
  // the only reads of panelCollapsed.value would make the effect depend on the controls it writes: it may assign and nothing else
  assert.doesNotMatch(t, /panelCollapsed\.value(?!\s*=[^=])/, 'panelCollapsed.value is assigned and never read');
  assert.doesNotMatch(t, /selection\.peek\(\)/, 'the page is a dependency of the effect');
});

// ---------------------------------------------------------------- the effect itself, run under Node with its imports rewritten

const signalsUrl = import.meta.resolve('@preact/signals');
const queriesUrl = pathToFileURL(path.join(here, '../src/lib/layoutQueries.ts')).href;
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'tablet-fold-'));
let loads = 0;

/**
 * lib/tablet.ts as it is, with its three imports pointed at a stub store (two signals), the real layoutQueries (wrapped to count the
 * calls of foldStep) and the real signals, and a fake window and document: the effect, the media query listener and the focus run for real.
 */
async function loadFold({ tablet = false, page = false } = {}) {
  const id = ++loads;
  fs.writeFileSync(path.join(tmpDir, `store${id}.mjs`), `import { signal } from '${signalsUrl}';\nexport const panelCollapsed = signal(false);\nexport const selection = signal(${page ? '{ kind: "commodity", id: "x" }' : 'null'});\n`);
  fs.writeFileSync(path.join(tmpDir, `queries${id}.mjs`), `import { foldStep as real } from '${queriesUrl}';\nexport { TABLET_QUERY } from '${queriesUrl}';\nexport const calls = { n: 0 };\nexport function foldStep(a) { calls.n++; return real(a); }\n`);
  const src = read('src/lib/tablet.ts')
    .replace("'@preact/signals'", `'${signalsUrl}'`)
    .replace("'./store'", `'./store${id}.mjs'`)
    .replace("'./layoutQueries'", `'./queries${id}.mjs'`);
  fs.writeFileSync(path.join(tmpDir, `tablet${id}.ts`), src);
  const listeners = [];
  const mql = {
    matches: tablet,
    addEventListener: (type, fn) => type === 'change' && listeners.push(fn),
    removeEventListener: (type, fn) => listeners.splice(listeners.indexOf(fn), 1),
  };
  const asked = [];
  globalThis.window = { matchMedia: (q) => (asked.push(q), mql) };
  const head = { name: 'panel-head', focus() { globalThis.document.activeElement = head; }, closest: () => null };
  const body = { name: 'body', closest: () => null };
  globalThis.document = { body, activeElement: body, querySelector: (q) => (q === '.side-panel .panel-head' ? head : null) };
  const store = await import(pathToFileURL(path.join(tmpDir, `store${id}.mjs`)).href);
  const queries = await import(pathToFileURL(path.join(tmpDir, `queries${id}.mjs`)).href);
  const mod = await import(pathToFileURL(path.join(tmpDir, `tablet${id}.ts`)).href);
  const stop = mod.startTabletFold();
  return {
    ...store, calls: queries.calls, asked, head, body, listeners, stop,
    layout: (isTablet) => { mql.matches = isTablet; for (const fn of [...listeners]) fn(); },
    openPage: () => { store.selection.value = { kind: 'commodity', id: 'x' }; },
    closePage: () => { store.selection.value = null; },
    focusInControls: () => {
      const el = { name: 'row', closest: (s) => (s === '#controls-body' ? {} : null) };
      globalThis.document.activeElement = el;
      return el;
    },
    get active() { return globalThis.document.activeElement; },
  };
}
const tick = () => new Promise((r) => queueMicrotask(r));

test('run: the layout changes with a page open (a tablet becomes a desktop, a desktop becomes a tablet)', async () => {
  const a = await loadFold({ tablet: true, page: true });
  assert.deepEqual(a.asked, [TABLET_QUERY]);
  assert.equal(a.panelCollapsed.value, true, 'loaded as a tablet with a page: folded');
  a.layout(false);
  assert.equal(a.panelCollapsed.value, false, 'a desktop reached by a rotation does not keep the tablet\'s fold');
  a.closePage();
  assert.equal(a.panelCollapsed.value, false);
  a.layout(true);
  assert.equal(a.panelCollapsed.value, false, 'a tablet with no page: nothing folds');
  a.openPage();
  assert.equal(a.panelCollapsed.value, true);
  a.stop();
  const b = await loadFold({ tablet: false, page: true });
  assert.equal(b.panelCollapsed.value, false, 'a desktop loaded with a page: the controls are open');
  b.layout(true);
  assert.equal(b.panelCollapsed.value, true, 'a desktop with a page becomes a tablet: folded');
  b.layout(false);
  assert.equal(b.panelCollapsed.value, false);
  b.closePage();
  assert.equal(b.panelCollapsed.value, false);
  b.stop();
});

test('run: a panel the visitor folded stays folded across the layouts', async () => {
  const a = await loadFold({ tablet: true });
  a.panelCollapsed.value = true;
  a.openPage();
  a.layout(false);
  assert.equal(a.panelCollapsed.value, true);
  a.closePage();
  assert.equal(a.panelCollapsed.value, true);
  a.layout(true);
  assert.equal(a.panelCollapsed.value, true);
  a.stop();
});

test('run: the effect does not depend on the controls it writes', async () => {
  const a = await loadFold({ tablet: true, page: true });
  const n = a.calls.n;
  a.panelCollapsed.value = false;
  a.panelCollapsed.value = true;
  assert.equal(a.calls.n, n, 'a toggle of the Controls button does not run the fold again');
  a.layout(false);
  assert.equal(a.calls.n, n + 1, 'a change of layout does');
  a.stop();
});

test('run: stopping the fold removes the listener', async () => {
  const a = await loadFold({ tablet: true });
  assert.equal(a.listeners.length, 1);
  a.stop();
  assert.equal(a.listeners.length, 0);
});

test('run: a focus inside the folded column goes to the Controls button, after the opener has been remembered', async () => {
  const a = await loadFold({ tablet: true });
  const row = a.focusInControls();
  a.openPage();
  assert.equal(a.panelCollapsed.value, true);
  assert.equal(a.active, row, 'not at once: the effect that remembers the opener reads the focus first');
  await tick();
  assert.equal(a.active, a.head, 'the focus is on the Controls button');
  a.stop();
});

test('run: the focus is moved only when it was inside the folded column and nothing took it since', async () => {
  const a = await loadFold({ tablet: true });
  const outside = { name: 'search', closest: () => null };
  globalThis.document.activeElement = outside;
  a.openPage();
  await tick();
  assert.equal(a.active, outside, 'a focus outside the column stays');
  a.closePage();
  a.focusInControls();
  a.openPage();
  const heading = { name: 'heading', closest: () => null };
  globalThis.document.activeElement = heading; // the page took the focus before the microtask
  await tick();
  assert.equal(a.active, heading, 'the page\'s heading keeps the focus it took');
  a.closePage();
  const kept = a.focusInControls();
  a.layout(false);
  await tick();
  assert.equal(a.active, kept, 'unfolding moves nothing');
  a.stop();
});

test('the run tests leave no file and no global behind', () => {
  delete globalThis.window;
  delete globalThis.document;
  fs.rmSync(tmpDir, { recursive: true, force: true });
  assert.equal(fs.existsSync(tmpDir), false);
});

test('the query module imports nothing and nothing stores the fold', () => {
  const q = read('src/lib/layoutQueries.ts');
  assert.doesNotMatch(q, /^\s*import\s/m);
  assert.doesNotMatch(q, /localStorage|sessionStorage/);
});

test('main starts the fold before the catalogue loads', () => {
  const m = read('src/main.tsx');
  assert.match(m, /import \{ startTabletFold \} from '\.\/lib\/tablet';/);
  const call = m.search(/^startTabletFold\(\);/m);
  assert.ok(call > 0, 'main.tsx calls startTabletFold()');
  assert.ok(call < m.indexOf('loadCatalogue()'), 'the call comes before loadCatalogue()');
  assert.ok(call < m.indexOf('render('), 'the call comes before the first render');
});

test('the controller and the finder use the predicates of the query module', () => {
  const c = read('src/map/controller.ts');
  assert.match(c, /from '\.\.\/lib\/layoutQueries';/);
  assert.match(c, /export \{ isSheetLayout, isTabletLayout \};/);
  assert.doesNotMatch(c, /SHEET_BP|sheetQuery|window\.matchMedia\(sheet/);
  const s = read('src/lib/search.ts');
  assert.match(s, /if \(isSheetLayout\(\) \|\| isTabletLayout\(\)\) \{\s*select\(null\);/);
});

// ---------------------------------------------------------------- the camera of the tablet, as text

test('a passage page on a tablet frames the passage with the tablet padding of the controller', () => {
  const v = read('src/components/views/ChokepointView.tsx');
  assert.match(v, /import \{[^}]*\bgetMap\b[^}]*\} from '\.\.\/\.\.\/map\/controller';/);
  assert.match(v, /import \{[^}]*\bisTabletLayout\b[^}]*\} from '\.\.\/\.\.\/map\/controller';/);
  assert.match(v, /import \{[^}]*\bviewPadding\b[^}]*\} from '\.\.\/\.\.\/map\/controller';/);
  assert.match(v, /isTabletLayout\(\)\s*\?\s*viewPadding\(\{ detail: true \}\)\s*:\s*passagePadding\(window\.innerWidth, window\.innerHeight\)/);
  assert.match(v, /centerForPadding\(cp\.at, zoom, pad\)/);
  const flight = v.slice(v.indexOf('getMap()?.flyTo({'), v.indexOf('}, [cp]);'));
  assert.ok(flight.length > 20, 'the flight was found');
  assert.doesNotMatch(flight, /\bpadding\s*[:,]/, 'the flight leaves no padding on the camera');
});

test('the first view of a tablet is centred again when the fit asks for a zoom the map refuses', () => {
  const c = read('src/map/controller.ts');
  const tablet = c.slice(c.indexOf('function fitTabletWorld('), c.indexOf('function fitWorld('));
  const fit = c.slice(c.indexOf('function fitWorld('), c.indexOf('export function flyToBounds('));
  assert.match(c, /const TABLET_FIRST_CENTRE: \[number, number\] = \[12\.5, 10\];/);
  assert.match(tablet, /if \(!isTabletLayout\(\)\) return false;/, 'only in the tablet layout');
  assert.match(tablet, /m\.cameraForBounds\(WORLD_BOUNDS, \{ padding, maxZoom: 2\.4 \}\)/);
  assert.match(tablet, /asked >= zoom\) return false/, 'only when the asked zoom is under the one the map holds');
  assert.match(tablet, /m\.getMinZoom\(\)/);
  assert.match(tablet, /centerForPadding\(TABLET_FIRST_CENTRE, zoom, padding\)/);
  // Reset view must turn a rotation back to north on a tablet as `fitBounds` does elsewhere, with the same centre and zoom as before
  assert.match(tablet, /m\.flyTo\(\{ center: centerForPadding\(TABLET_FIRST_CENTRE, zoom, padding\), zoom, bearing: 0, duration \}\);/);
  assert.doesNotMatch(tablet, /\bpitch\b\s*:/, 'the tilt is left as on the other layouts');
  assert.doesNotMatch(tablet, /\b(flyTo|jumpTo|easeTo)\(\{[^}]*\bpadding\s*[:,]/, 'no padding on a camera call');
  assert.match(fit, /if \(!fitTabletWorld\(m, padding, duration\)\) m\.fitBounds\(WORLD_BOUNDS, \{ padding, maxZoom: 2\.4, duration \}\);/, 'every other view keeps the plain fit');
  // "Reset view" and the closing of a page reach it through fitWorld, as the first load does
  assert.match(c, /fitWorld\(m, detail, 1400\)/);
  assert.match(c, /fitWorld\(map, selection\.peek\(\) !== null, 0\)/);
});

test('a closing page waits for its frame on a tablet, where the legend changes size with it', () => {
  const c = read('src/map/controller.ts');
  const at = c.indexOf('if (hadSelection && s === null)');
  const block = c.slice(at, c.indexOf('hadSelection = s !== null;', at));
  assert.match(block, /if \(isTabletLayout\(\)\) requestAnimationFrame\(zoomOut\);\s*else queueMicrotask\(zoomOut\);/);
});
