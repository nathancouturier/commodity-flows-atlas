/**
 * A page made of stand-ins, for the tests of the movements that play once (play-once, lane-drawing, lane-voyage and marker-rules .test.mjs): a
 * clock that the test turns by hand, the animation frames and the timers that hang on it, the listeners of the window, of the document and of
 * the setting for less motion. No global of node is replaced: `inPage` bundles a module of the site with esbuild (a dependency of vite) and
 * gives it the stand-ins as its own globals.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));

/** Something that is listened to: who listens to what, and how. */
export function target(rest = {}) {
  const heard = [];
  return {
    heard,
    addEventListener: (type, fn, options) => heard.push({ type, fn, options }),
    removeEventListener: (type, fn, options) => {
      const i = heard.findIndex((h) => h.type === type && h.fn === fn && !!h.options?.capture === !!(options?.capture ?? options));
      if (i >= 0) heard.splice(i, 1);
    },
    /** Tells every listener of `type`, as the page would. */
    fire(type, event = {}) {
      for (const h of heard.filter((x) => x.type === type)) h.fn({ type, ...event });
    },
    ...rest,
  };
}

/** A page at rest: shown, with no wish for less motion, its clock at 5,000 ms. `cover` is the sheet of the opening, while it lies over the page. */
export function fakePage() {
  let now = 5000;
  let ids = 0;
  const frames = new Map();
  const timers = new Map();
  const query = target({ matches: false });
  const document = target({ hidden: false, querySelector: (selector) => (selector === '#opening:not([hidden])' ? page.cover : null) });
  const setTimeout = (fn, ms) => (timers.set(++ids, { at: now + ms, fn }), ids);
  const clearTimeout = (id) => timers.delete(id);
  const window = target({ matchMedia: (q) => (/prefers-reduced-motion: reduce/.test(q) ? query : target({ matches: false })), setTimeout, clearTimeout });
  const requestAnimationFrame = (fn) => (frames.set(++ids, fn), ids);
  const cancelAnimationFrame = (id) => frames.delete(id);
  const due = () => [...timers].filter(([, t]) => t.at <= now).sort((a, b) => a[1].at - b[1].at);
  const page = {
    window,
    document,
    query,
    cover: null,
    frames,
    timers,
    now: () => now,
    globals: { window, document, performance: { now: () => now }, requestAnimationFrame, cancelAnimationFrame, setTimeout, clearTimeout },
    /** The clock goes on by `ms` without a frame: only the timers that are due run. */
    pass(ms) {
      now += ms;
      for (let list = due(); list.length; list = due()) {
        const [id, { fn }] = list[0];
        timers.delete(id);
        fn();
      }
    },
    /** The next frame comes `ms` after the last one. */
    frame(ms = 16) {
      page.pass(ms);
      const run = [...frames.values()];
      frames.clear();
      for (const fn of run) fn(now);
    },
    /** The listeners that are left on the page. */
    listeners: () => [window, document, query].reduce((n, t) => n + t.heard.length, 0),
  };
  return page;
}

/**
 * The exports of a module of web/src that touches the page, run on a page of stand-ins. `stubs` replaces modules it imports, by the path as it
 * is written in the import: each is the source of a module, which reads the globals of `extra` and may import from where `rel` does.
 */
export async function inPage(rel, page, { stubs = {}, extra = {} } = {}) {
  const { outputFiles } = await build({
    entryPoints: [path.join(here, '../src', rel)],
    bundle: true,
    write: false,
    format: 'iife',
    globalName: 'mod',
    logLevel: 'error',
    plugins: [
      {
        name: 'stubs',
        setup(b) {
          b.onResolve({ filter: /.*/ }, (a) => (a.path in stubs ? { path: a.path, namespace: 'stub' } : undefined));
          b.onLoad({ filter: /.*/, namespace: 'stub' }, (a) => ({ contents: stubs[a.path], loader: 'js', resolveDir: path.dirname(path.join(here, '../src', rel)) }));
        },
      },
    ],
  });
  const globals = { ...page.globals, ...extra };
  return new Function(...Object.keys(globals), `${outputFiles[0].text}\nreturn mod;`)(...Object.values(globals));
}

/**
 * A module of the map's layers on a page of stand-ins, with the store, the rules and the data files of the site: only the map is not there.
 * `stubs` stands in for what touches it, and `site` is what the stubs share with the test. A file of `made` is the test's own, and one that is
 * named in `late` comes when `arrive` is called. `settled` waits until what has been asked for is done, `catalogues` loads what the page loads
 * at its start (names, vessel classes, passages).
 */
async function layerModule(rel, { page, site, stubs, hash = '', made = {}, late = [] }) {
  const waiting = new Map();
  const file = (url) => {
    const name = url.replace('./data/', '');
    const at = path.join(here, '../../data', name);
    const has = name in made || fs.existsSync(at);
    const answer = () => (has ? { ok: true, json: async () => made[name] ?? JSON.parse(fs.readFileSync(at, 'utf8')) } : { ok: false, status: 404 });
    return new Promise((done) => (late.includes(name) ? waiting.set(name, () => done(answer())) : done(answer())));
  };
  await inPage(rel, page, {
    stubs: {
      '../layers':
        "import * as store from '../../lib/store'; import * as freight from '../../lib/freight'; import { loadCatalogue } from '../../lib/data';" +
        'Object.assign(site, { store, freight, loadCatalogue }); export const registerLayerModule = (install) => install(site.map);',
      '../../styles/lane-engine.css': '',
      ...stubs,
    },
    extra: { site, fetch: file, location: { hash, pathname: '/', search: '' }, history: { state: null, pushState() {}, replaceState() {} } },
  });
  const settled = () => new Promise((done) => setTimeout(done, 20));
  const catalogues = () => Promise.all([site.loadCatalogue(), site.freight.loadFreightCatalogue()]).then(settled);
  return { page, store: site.store, freight: site.freight, settled, catalogues, arrive: (name) => waiting.get(name)() };
}

/**
 * The module of the lanes (src/map/modules/lanes.ts), as `layerModule` runs it. `log` is what it asks for, in order: `lines` (how many it puts
 * on the map) or `drawn` (the same, drawn from port to port), `ship` (the first and the last place of the lane it sends one along) and
 * `no ship` (the voyage ends). `words` is the text of the last ship, as it is at the moment.
 */
export async function lanesPage(options) {
  const site = { log: [] };
  const s = await layerModule('map/modules/lanes.ts', {
    ...options,
    page: fakePage(),
    site,
    stubs: {
      '../controller': "export const setLineSet = (_key, lines, grow) => site.log.push(`${grow ? 'drawn' : 'lines'} ${lines.length}`); export const flyToLine = () => {};",
      '../voyageShip': "export const sailLane = (g, text) => { site.text = text; site.log.push(`ship ${g[0]} to ${g[g.length - 1]}`); }; export const endVoyage = () => site.log.push('no ship');",
    },
  });
  return { ...s, log: site.log, words: () => site.text() };
}

/** An element as far as a marker needs one: its classes, its attributes, the variables of its style. */
function markerElement() {
  const classes = new Set();
  const own = target({
    attributes: {},
    variables: {},
    classList: { add: (c) => classes.add(c), remove: (c) => classes.delete(c), contains: (c) => classes.has(c), toggle: (c, on) => (on ? classes.add(c) : classes.delete(c)) },
    setAttribute: (name, value) => (own.attributes[name] = value),
    querySelector: () => ({ textContent: '' }),
  });
  own.style = { setProperty: (name, value) => (own.variables[name] = value) };
  Object.defineProperty(own, 'className', { set: (list) => list.split(' ').forEach((c) => classes.add(c)) });
  return own;
}

/**
 * The module of the passages (src/map/modules/chokepoints.ts), as `layerModule` runs it, on a page that is `hidden` or asks for less motion
 * (`reduced`) where the test says so. `alerts` are the alerts of the site for the time of the test, `map.land` says whether the land is drawn,
 * `map.drawing` whether lanes are being drawn and `map.routes` whether the lines of the routes are there. `pulsing` is every passage that
 * pulses at the moment, by its id, with the time after which its first ring opens.
 */
export async function passagesPage({ alerts, hidden = false, reduced = false, land = true, hash }) {
  const page = fakePage();
  page.document.hidden = hidden;
  page.query.matches = reduced;
  page.document.createElement = markerElement;
  const markers = [];
  const map = {
    land,
    drawing: false,
    routes: true,
    getSource: (source) => (source === 'ls-routes' ? {} : undefined),
    isSourceLoaded: (source) => (source === 'ls-routes' ? map.routes : source === 'countries' && map.land),
    getZoom: () => 1,
    on: () => {},
    getContainer: () => ({ classList: { toggle: () => {} } }),
    project: () => ({ x: 0, y: 0 }),
  };
  const s = await layerModule('map/modules/chokepoints.ts', {
    page,
    hash,
    made: { 'freight/alerts.json': alerts },
    site: { map, markers },
    stubs: {
      '../controller': 'export const setMarkerHover = () => {};',
      '../laneDrawing': 'export const lanesDrawing = () => site.map.drawing;',
      'maplibre-gl':
        'export default { Marker: class { constructor({ element }) { site.markers.push(element); } setLngLat(at) { this.at = at; return this; } addTo() { return this; } getLngLat() { return this.at; } } };',
    },
  });
  const pulsing = () =>
    Object.fromEntries(markers.filter((el) => el.classList.contains('cp-alert')).map((el) => [el.attributes['aria-describedby'].slice('cp-desc-'.length), el.variables['--cp-wait']]));
  return { ...s, map, markers, pulsing };
}
