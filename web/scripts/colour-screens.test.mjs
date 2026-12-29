/**
 * The colours of the atlas are held to a rule, and this test keeps them to it.
 *   node --test web/scripts/colour-screens.test.mjs
 *
 * What is measured: the colours that are on one screen, taken from `src/lib/palette.ts` and never typed here, are compared
 * with the distance and the simulations of `scripts/cvd.mjs`, and every data colour is compared with the drawn ocean and
 * land and the panel. The thresholds are the constants of `cvd.mjs`: the atlas's own rule, taken from a validator, not a standard.
 *
 *  1. the matrices of `cvd.mjs` are not mistyped (each row sums to 1) and the conversions give the values they must;
 *  2. screens: two colours of a screen are at least NORMAL_FLOOR apart for unsimulated vision and at least CVD_TARGET apart
 *     under each of protan, deutan and tritan, or the pair is in ALLOWED with a cue that does not rest on colour (`dash`,
 *     `glyph`, `label`, `place`) and a reason. A pair in ALLOWED that is already far enough apart fails: remove it. A cue of
 *     `dash` or `glyph` is backed by a test of `palette.test.mjs`, which this test checks is still there; a cue of `label`
 *     or `place` is a statement, so its entry names the places where it is true and the test reads them;
 *  3. contrast: every data colour is at least CONTRAST_MIN against the ocean, against the land and against the panel, and at
 *     least the figure of CONTRAST_FLOOR, which records what it was on the day, rounded down: a figure cannot go down
 *     (re-based by the Nautical release, see CONTRAST_FLOOR). The contrast of the
 *     land on the ocean and of the country outline is stated, not required: the look of the map is not decided here;
 *  4. the section of METHODOLOGY.md that describes all of this holds the thresholds, the dash rule and the figures of
 *     this test, so that the text cannot drift from the code.
 *
 * A colour that is added goes in `lib/palette.ts`; if it lands on a screen below the thresholds, it needs a cue and an
 * entry of ALLOWED, and if it is a new data colour, a line in CONTRAST_FLOOR.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { feature } from 'topojson-client';
import { ALT_DASH, C, UI, ON_NAVY, DASH_MAX_SHARE, DASH_PERIOD_RATIO, DASH_SHARE_GAP, EVENT_COLOR, FAMILY_COLOR, HUES, NEUTRAL_LINE, PIPELINE_COLOR, PIPELINE_DASH, PRICE_PALETTE, PW_COLORS, PW_DASH, ROUTE_DASH, SEGMENT_COLOR, STATUS_COLOR, dashDistinct, isDashed } from '../src/lib/palette.ts';
import { CONTRAST_MIN, CVD_FLOOR, CVD_TARGET, MATRICES, NORMAL_FLOOR, contrast, deltaE, simulate } from './cvd.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(here, '../src');
const ROOT = path.resolve(here, '../..');
const read = (p) => fs.readFileSync(p, 'utf8');
const src = (rel) => read(path.join(SRC, rel));
const KINDS = ['protan', 'deutan', 'tritan'];

// ---------------------------------------------------------------- 1. the helper

test('the matrices are not mistyped: each row sums to 1, and the conversions give the values they must', () => {
  assert.deepEqual(Object.keys(MATRICES).sort(), [...KINDS].sort());
  for (const [kind, m] of Object.entries(MATRICES)) {
    assert.equal(m.length, 3, `${kind} has three rows`);
    for (const [i, row] of m.entries()) {
      assert.equal(row.length, 3, `${kind} row ${i} has three entries`);
      assert.ok(row.every(Number.isFinite), `${kind} row ${i} is made of numbers`);
      assert.ok(Math.abs(row.reduce((a, b) => a + b, 0) - 1) < 1e-5, `${kind} row ${i} sums to 1 (a grey stays grey): a digit was changed by hand`);
    }
  }
  // the conversions, on colours that are not in the palette: white, black and a mid grey
  assert.equal(contrast('#ffffff', '#000000'), 21, 'WCAG: white on black is 21:1');
  assert.equal(contrast('#ffffff', '#ffffff'), 1);
  assert.ok(Math.abs(deltaE('#ffffff', '#000000') - 100) < 0.01, 'OKLab: white and black are 100 apart');
  assert.equal(deltaE('#336699', '#336699'), 0);
  for (const kind of KINDS) {
    const g = simulate('#808080', kind);
    assert.ok(g.every((x) => Math.abs(x - g[0]) < 1e-4), `${kind}: a grey stays grey`);
  }
});

// ---------------------------------------------------------------- 2. the screens

const named = (prefix, o, keys = Object.keys(o)) => Object.fromEntries(keys.map((k) => [`${prefix}:${k}`, o[k]]));

/** Colour groups, by what is drawn. A name is `group:key`. */
const G = {
  lane: named('lane', FAMILY_COLOR, Object.keys(FAMILY_COLOR).filter((f) => f !== 'freight')), // the lanes of the three commodity families
  accent: { 'accent:freight': FAMILY_COLOR.freight }, // the Freight family's colour (a lane, route or pipeline takes it never; the accent of the interface is `UI.accent`)
  route: named('route', SEGMENT_COLOR),
  pipeline: named('pipeline', PIPELINE_COLOR),
  status: named('status', STATUS_COLOR), // the ring and badge of an asset that is not operating
  marker: { chokepoint: HUES.red, alert: HUES.orange }, // the chokepoint's ring; the colour of a warning
  icon: named('icon', ON_NAVY, ['energy', 'metals', 'softs', 'freight']), // the on-navy colour of an asset's icon ring, which sits beside a status ring
  series: named('series', PW_COLORS),
  price: Object.fromEntries(PRICE_PALETTE.slice(0, 3).map((c, i) => [`price:${i + 1}`, c])), // the drawer charts three series at most, in this order
  event: named('event', EVENT_COLOR),
};

/**
 * The colours that are on one screen. Marks are compared with marks of their kind: lines with lines, points with points, a
 * ring with the icon it circles. A line and a point are told apart by their shape before their colour.
 */
const SCREENS = [
  { name: 'map lines', within: [G.lane, G.accent, G.route, G.pipeline] },
  { name: 'map points', within: [G.status, G.marker] },
  { name: 'map rings over icons', between: [G.status, G.icon] },
  { name: 'port and passage charts', within: [G.series] },
  { name: 'price drawer', within: [G.price] },
  { name: 'History bar and event pages', within: [G.event] },
];

const CUES = ['dash', 'glyph', 'label', 'place'];

/** How near to the products pipeline a route is said to run, and how far from one of its ends the nearest such route is allowed to be: the exception of the `place` cue between a Tankers route and that pipeline. */
const NEAR_KM = 11;
const ROUTE_END_REACH_KM = 30;

/** Where a statement is true: a file of `src` and what it holds, or a check of the data. */
const FILE = (rel, re, says) => ({ says, ok: () => re.test(src(rel)) });
const EV = {
  laneLegend: FILE('components/Legend.tsx', /background: FAMILY_COLOR\[f\] \}\} \/>\s*\{FAMILY_LABEL\[f\]\}/, 'the legend names each family beside its lane colour (components/Legend.tsx)'),
  laneHover: FILE('map/modules/lanes.ts', /commodityMeta\(lane\.k\)\?\.name/, 'the hover of a lane names its commodity (map/modules/lanes.ts)'),
  routeLegend: FILE('components/Legend.tsx', /<RouteSwatch segment=\{s\} \/>\s*\{SEGMENT_LABEL\[s\]\}/, 'the legend names each vessel class beside its swatch (components/Legend.tsx)'),
  routeHover: FILE('map/modules/routes.ts', /vesselName\(r\.vclass\)/, 'the hover of a route names its vessel class (map/modules/routes.ts)'),
  pipelineHover: FILE('map/modules/infrastructure.ts', /label: f\.p\.name/, 'the hover of a pipeline names it (map/modules/infrastructure.ts)'),
  productsOnLand: {
    says: 'every products pipeline of data/infrastructure/pipelines.geojson (Colonial) lies on land, read against the country shapes of data/geo/countries.topo.json; a Tankers route is a sea route',
    ok: () => {
      const products = PIPELINES.filter((f) => f.properties.product === 'products');
      return products.length > 0 && products.every((f) => seaShare(f) <= LAND_SEA_SHARE);
    },
  },
  routesMeetColonialAtItsEnds: {
    says: `every hand-written route of data/freight/routes.geo.json that comes within ${NEAR_KM} km of the products pipeline does so within ${ROUTE_END_REACH_KM} km of the pipeline's first end, and none does near its last end; every generated corridor (drawn by the yearly build, so its ends are not fixed) that comes near the line does so only within ${ROUTE_END_REACH_KM} km of one of its own two ends, so that none runs beside the line away from its ends; and at least one hand-written Tankers route does come near, which is what makes the two ambers meet there`,
    ok: () => ROUTES_AT_COLONIAL.some((r) => !r.generated && r.segment === 'tanker') && ROUTES_AT_COLONIAL.every(meetsColonialAtItsEnds),
  },
  pipelineNotInLegend: FILE('components/Legend.tsx', /^(?![\s\S]*PIPELINE_COLOR)[\s\S]*LEGEND\.dashedPipeline/, 'the legend does not key the colours of the pipelines: it holds the overland item and the note on a dashed pipeline only (components/Legend.tsx)'),
  noFreightCommodity: {
    says: 'no commodity of the atlas is of the Freight family, so no lane takes the accent (data/commodities)',
    ok: () => {
      const dir = path.join(ROOT, 'data/commodities');
      const families = new Set();
      for (const n of fs.readdirSync(dir).filter((f) => f.endsWith('.json'))) {
        const j = JSON.parse(read(path.join(dir, n)));
        for (const x of Array.isArray(j) ? j : (j.commodities ?? [])) if (x?.family) families.add(x.family);
      }
      return families.size > 0 && !families.has('freight');
    },
  },
  statuses: { says: 'the five status rings differ in something that is not their colour (the test "cues exist for statuses" of palette.test.mjs)', ok: () => read(path.join(here, 'palette.test.mjs')).includes("test('cues exist for statuses") },
  alertNotOnMap: {
    says: 'the alert colour is the colour of a word or a badge on a page (styles/views.css, tables-by-year.css), and no file of map/ draws it',
    ok: () => {
      const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
      const mapFiles = walk(path.join(SRC, 'map')).filter((f) => /\.tsx?$/.test(f));
      return mapFiles.length > 0 && mapFiles.every((f) => !new RegExp(`HUES\\.orange|--alert|${HUES.orange}`, 'i').test(read(f))) && /\.badge-warn \{ color: var\(--alert-ink\)/.test(src('styles/views.css'));
    },
  },
  eventPage: FILE('components/views/EventView.tsx', /EVENT_KIND_LABEL\[ev\.kind\]/, 'the page of an event shows its kind as a word in a badge (components/views/EventView.tsx)'),
  eventList: FILE('components/EventList.tsx', /title=\{EVENT_KIND_LABEL\[e\.kind\]\}/, 'the dot of an event in a list carries its kind as a title (components/EventList.tsx)'),
  priceKinds: FILE('components/PriceDrawer.tsx', /EVENT_KINDS\.map\(\(k\) => \(\s*<span key=\{k\} style=\{\{ '--c': EVENT_COLOR\[k\] \}\}>\s*<i \/>\s*\{k\}/, 'the price drawer lists the seven kinds by name beside their colour (components/PriceDrawer.tsx)'),
  priceChip: FILE('components/PriceDrawer.tsx', /<span class="pd-chip-name" title=\{d\.meta\.name\}>/, 'the price drawer names each charted series beside its colour (components/PriceDrawer.tsx)'),
};

/** The country shapes the map draws, and the pipelines of the data: which of them lie at sea is read from the two, never typed. */
const LAND = (() => {
  const topo = JSON.parse(read(path.join(ROOT, 'data/geo/countries.topo.json')));
  const rings = [];
  for (const f of feature(topo, topo.objects.countries).features) {
    for (const poly of f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates) {
      const xs = poly[0].map((p) => p[0]);
      const ys = poly[0].map((p) => p[1]);
      rings.push({ poly, box: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] });
    }
  }
  return rings;
})();
const inRing = (x, y, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > y !== r[j][1] > y && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
  return c;
};
const onLand = (x, y) => LAND.some(({ poly, box }) => x >= box[0] && x <= box[2] && y >= box[1] && y <= box[3] && inRing(x, y, poly[0]) && !poly.slice(1).some((h) => inRing(x, y, h)));
const km = (a, b) => {
  const t = Math.PI / 180;
  const h = Math.sin(((b[1] - a[1]) * t) / 2) ** 2 + Math.cos(a[1] * t) * Math.cos(b[1] * t) * Math.sin(((b[0] - a[0]) * t) / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
};
/** The share of a line, sampled every 10 km along its segments, that lies outside every country shape. */
const seaShare = (f) => {
  const c = f.geometry.coordinates;
  let n = 0;
  let sea = 0;
  for (let i = 0; i < c.length - 1; i++) {
    const k = Math.max(1, Math.ceil(km(c[i], c[i + 1]) / 10));
    for (let s = 0; s <= k; s++) {
      n++;
      if (!onLand(c[i][0] + ((c[i + 1][0] - c[i][0]) * s) / k, c[i][1] + ((c[i + 1][1] - c[i][1]) * s) / k)) sea++;
    }
  }
  return sea / n;
};
const PIPELINES = JSON.parse(read(path.join(ROOT, 'data/infrastructure/pipelines.geojson'))).features;
/** The country shapes are coarse: a line on land may show a few samples at sea along a coast. A pipeline is at sea when more than this of it is. */
const LAND_SEA_SHARE = 0.05;
const SUBSEA_SEA_SHARE = 0.25;
const SUBSEA = PIPELINES.filter((f) => seaShare(f) >= SUBSEA_SEA_SHARE);

/**
 * Where a route of the freight layer comes within `NEAR_KM` of the products pipeline (Colonial), read from `data/freight/routes.geo.json` and the
 * pipeline's line: each route is sampled every 5 km, and a sample is near when it is within `NEAR_KM` of a leg of the line (a plane around the
 * sample, longitudes scaled by the cosine of its latitude). The routes that are near (the alternative routing of a route is the route's own),
 * their vessel segment, how far the farthest near sample of each is from the first end of the line and how far the nearest is from the other, and how far
 * the farthest near sample is from the nearer of the route's own two ends.
 */
const COLONIAL = PIPELINES.filter((f) => f.properties.product === 'products').map((f) => f.geometry.coordinates);
const SEGMENT_OF = Object.fromEntries((() => { const v = JSON.parse(read(path.join(ROOT, 'data/freight/vessel-classes.json'))); return Array.isArray(v) ? v : Object.values(v).find(Array.isArray); })().map((v) => [v.id, v.segment]));
const ROUTE_LIST = (() => { const r = JSON.parse(read(path.join(ROOT, 'data/freight/routes.json'))); return Array.isArray(r) ? r : r.routes; })();
const ROUTE_CLASS = Object.fromEntries(ROUTE_LIST.map((r) => [r.id, r.vclass]));
/** The routes the yearly build draws from the customs pairs (`generated: true`): which of them exist, and in which class, is not fixed. */
const ROUTE_GENERATED = Object.fromEntries(ROUTE_LIST.map((r) => [r.id, Boolean(r.generated)]));
const distToLeg = (p, a, b) => {
  const k = Math.cos((p[1] * Math.PI) / 180);
  const [ax, ay, bx, by] = [(a[0] - p[0]) * k, a[1] - p[1], (b[0] - p[0]) * k, b[1] - p[1]];
  const len2 = (bx - ax) ** 2 + (by - ay) ** 2;
  const t = len2 ? Math.max(0, Math.min(1, -(ax * (bx - ax) + ay * (by - ay)) / len2)) : 0;
  return Math.hypot(ax + t * (bx - ax), ay + t * (by - ay)) * 111.2;
};
const ROUTES_AT_COLONIAL = (() => {
  const line = COLONIAL[0];
  const ends = [line[0], line[line.length - 1]];
  const out = [];
  for (const f of JSON.parse(read(path.join(ROOT, 'data/freight/routes.geo.json'))).features) {
    if (f.properties.id.includes(':alt')) continue;
    const c = f.geometry.coordinates;
    const near = [];
    for (let i = 0; i < c.length - 1; i++) {
      const n = Math.max(1, Math.ceil(km(c[i], c[i + 1]) / 5));
      for (let j = 0; j <= n; j++) {
        const q = [c[i][0] + ((c[i + 1][0] - c[i][0]) * j) / n, c[i][1] + ((c[i + 1][1] - c[i][1]) * j) / n];
        if (q[1] < 28 || q[1] > 42 || q[0] < -97 || q[0] > -72) continue;
        if (line.slice(1).some((b, k) => distToLeg(q, line[k], b) <= NEAR_KM)) near.push(q);
      }
    }
    if (near.length) out.push({ id: f.properties.id, generated: ROUTE_GENERATED[f.properties.id], segment: SEGMENT_OF[ROUTE_CLASS[f.properties.id]], fromFirstEnd: Math.max(...near.map((q) => km(q, ends[0]))), fromLastEnd: Math.min(...near.map((q) => km(q, ends[1]))), fromOwnEnds: Math.max(...near.map((q) => Math.min(km(q, c[0]), km(q, c[c.length - 1])))) });
  }
  return out;
})();

/**
 * What holds of a route near the products pipeline whatever the yearly build leaves. A hand-written route meets the line at its first end only. A generated
 * corridor is drawn from the customs pairs and ends at a port: it must come near the line only within reach of one of its own two ends, wherever along the line
 * that end is (it must not run along it).
 */
function meetsColonialAtItsEnds(r) {
  return r.generated ? r.fromOwnEnds <= ROUTE_END_REACH_KM : r.fromFirstEnd <= ROUTE_END_REACH_KM && r.fromLastEnd > ROUTE_END_REACH_KM;
}

/** Proofs for the cue `dash`: a function that is true when the two marks of the pair are drawn with patterns that differ. */
const SOLID = [1, 0]; // a lane, and a pipeline that is operating
const dashRouteRoute = (x, y) => () => isDashed(ROUTE_DASH[x]) && isDashed(ROUTE_DASH[y]) && dashDistinct(ROUTE_DASH[x], ROUTE_DASH[y]);
const dashLaneRoute = (x) => () => isDashed(ROUTE_DASH[x]) && dashDistinct(SOLID, ROUTE_DASH[x]) && dashDistinct(ALT_DASH, ROUTE_DASH[x]); // a solid lane, or a mixed lane or overland arc drawn ALT_DASH
const dashPipelineRoute = (x) => () => isDashed(ROUTE_DASH[x]) && dashDistinct(SOLID, ROUTE_DASH[x]) && isDashed(PIPELINE_DASH) && dashDistinct(PIPELINE_DASH, ROUTE_DASH[x]); // an operating pipeline is solid, one that is not operating is PIPELINE_DASH
const dashChart = (x, y) => () => Boolean(PW_DASH[x]) !== Boolean(PW_DASH[y]);

/** The test of `palette.test.mjs` that backs each cue that is built, by the beginning of its title. */
const BACKED_BY = { dash: ['cues exist for routes', 'cues exist for charts'], glyph: ['cues exist for statuses'] };

const SEA_LAND = 'the products pipeline lies on land and a Tankers route at sea, except at the port where routes end beside an end of the pipeline, where the hover names each: the pipeline by its name, a route by its vessel class';
const HOVER_ONLY = 'the word is in the hover of a pipeline only: the legend does not key the colours of the pipelines';
const ACCENT = 'the freight colour is the colour of the Freight family on the pages and of the infrastructure keys; it is the colour of no lane, route or pipeline';
const WORDS_LANE = 'a lane is named by its commodity in its hover and its family in the legend';
const KIND_WORDS = 'the kind of an event is a word on its page and in the lists of events and in the price drawer; the tick of the History bar gives the date and the title, not the kind';

/**
 * The pairs that fall under a threshold on a screen, each with its cue and its reason. An entry is
 * [screen, a, b, cue, reason, evidence (a list of EV keys, for `label` and `place`) or proof (a function, for `dash`)].
 */
const ALLOWED = [
  // ---- map lines
  ['map lines', 'lane:energy', 'route:tanker', 'dash', 'one amber: a Tankers route is drawn dash and dot, an Energy lane solid (a mixed lane or an overland arc is [2, 2])', dashLaneRoute('tanker')],
  ['map lines', 'lane:metals', 'route:dry', 'dash', 'one lavender: a Dry bulk route is drawn in long dashes, a Metals lane solid (a mixed lane or an overland arc is [2, 2])', dashLaneRoute('dry')],
  ['map lines', 'lane:metals', 'route:container', 'dash', 'a Container route is drawn in short dashes far apart, a Metals lane solid or [2, 2]', dashLaneRoute('container')],
  ['map lines', 'route:dry', 'route:container', 'dash', 'the Dry bulk and Container patterns differ by the rule of dashDistinct, and the deuteranope sees one colour', dashRouteRoute('dry', 'container')],
  ['map lines', 'lane:softs', 'route:dry', 'dash', 'a Dry bulk route is dashed, a Softs lane solid or [2, 2]; the two differ only under tritanopia', dashLaneRoute('dry')],
  ['map lines', 'lane:softs', 'route:gas', 'dash', 'a Gas carriers route is drawn in dots, a Softs lane solid or [2, 2]', dashLaneRoute('gas')],
  ['map lines', 'lane:energy', 'pipeline:products', 'label', `two ambers; ${HOVER_ONLY}; the hover of a pipeline names it, the hover of a lane names its commodity`, ['pipelineHover', 'laneHover', 'pipelineNotInLegend']],
  ['map lines', 'route:tanker', 'pipeline:products', 'place', `two ambers; ${SEA_LAND}`, ['productsOnLand', 'routesMeetColonialAtItsEnds', 'routeHover', 'pipelineHover']],
  ['map lines', 'lane:metals', 'lane:softs', 'label', `the two differ only under tritanopia; ${WORDS_LANE}`, ['laneLegend', 'laneHover']],
  ['map lines', 'lane:energy', 'lane:softs', 'label', `the two differ only under protanopia and deuteranopia; ${WORDS_LANE}`, ['laneLegend', 'laneHover']],
  ['map lines', 'lane:metals', 'route:gas', 'dash', 'a blue and a teal, close under tritanopia: a Gas carriers route is drawn in dots, a Metals lane solid or [2, 2]', dashLaneRoute('gas')],
  ['map lines', 'lane:softs', 'route:tanker', 'dash', 'a green and an ochre, one colour to a protanope and a deuteranope: a Tankers route is drawn dash and dot, a Softs lane solid or [2, 2]', dashLaneRoute('tanker')],
  ['map lines', 'route:dry', 'route:gas', 'dash', 'a blue and a teal, close under tritanopia: the Dry bulk and Gas carriers patterns differ by the rule of dashDistinct', dashRouteRoute('dry', 'gas')],
  ['map lines', 'lane:metals', 'pipeline:gas', 'label', `the two differ only under tritanopia; ${HOVER_ONLY}; the hover of a pipeline names it, ${WORDS_LANE}`, ['pipelineHover', 'laneHover', 'pipelineNotInLegend']],
  ['map lines', 'lane:softs', 'pipeline:products', 'label', `a pale amber and a green, one colour to a protanope; ${HOVER_ONLY}; the hover of a pipeline names it, a lane is named by its commodity`, ['pipelineHover', 'laneHover', 'pipelineNotInLegend']],
  ['map lines', 'lane:softs', 'pipeline:gas', 'label', `two greens; ${HOVER_ONLY}; the hover of a pipeline names it, ${WORDS_LANE}`, ['pipelineHover', 'laneHover', 'pipelineNotInLegend']],
  ['map lines', 'lane:metals', 'accent:freight', 'place', ACCENT, ['noFreightCommodity']],
  ['map lines', 'lane:softs', 'accent:freight', 'place', ACCENT, ['noFreightCommodity']],
  ['map lines', 'accent:freight', 'route:dry', 'place', ACCENT, ['noFreightCommodity']],
  ['map lines', 'accent:freight', 'route:gas', 'place', ACCENT, ['noFreightCommodity']],
  ['map lines', 'accent:freight', 'pipeline:gas', 'place', ACCENT, ['noFreightCommodity']],
  ['map lines', 'route:dry', 'pipeline:gas', 'dash', 'lavender and teal, close under tritanopia; some of the gas pipelines lie at sea, where Dry bulk routes run along them, so the place does not tell them apart: a Dry bulk route is drawn in long dashes, a pipeline that is operating solid and one that is not operating dashed with its own pattern', dashPipelineRoute('dry')],
  ['map lines', 'route:gas', 'pipeline:gas', 'dash', 'two teals; some of the gas pipelines lie at sea, where Gas carriers routes run along them, so the place does not tell them apart: a Gas carriers route is drawn in dots, a pipeline that is operating solid and one that is not operating dashed with its own pattern', dashPipelineRoute('gas')],
  // ---- map points
  ['map points', 'status:damaged', 'status:idle', 'glyph', 'a ring with a round badge holding an exclamation mark against a ring with a round badge holding two bars (deuteranopia 3.7)', ['statuses']],
  ['map points', 'status:idle', 'status:closed', 'glyph', 'a ring with a badge holding two bars against a ring with a badge holding a cross', ['statuses']],
  ['map points', 'status:idle', 'chokepoint', 'glyph', 'the ring of an idle asset sits on an icon and carries a round badge, the chokepoint is a round marker with no icon and no badge', ['statuses']],
  ['map points', 'status:idle', 'alert', 'place', 'the alert colour is not drawn on the map: it colours a word or a badge on a page, which carries its words', ['alertNotOnMap']],
  ['map points', 'status:construction', 'status:planned', 'glyph', 'one slate: the ring of an asset under construction is dashed, the ring of a planned asset is dotted', ['statuses']],
  ['map points', 'status:construction', 'status:closed', 'glyph', 'a dashed slate ring with no badge against a continuous grey ring with a cross badge', ['statuses']],
  ['map points', 'status:damaged', 'chokepoint', 'glyph', 'one red: the ring of a damaged asset sits on an icon and carries a round badge, the chokepoint is a round marker with no icon and no badge', ['statuses']],
  ['map points', 'status:closed', 'chokepoint', 'glyph', 'a grey ring with a cross badge, on an icon, against a round marker with no icon and no badge', ['statuses']],
  ['map points', 'status:planned', 'status:closed', 'glyph', 'a dotted ring with no badge against a continuous ring with a cross badge', ['statuses']],
  ['map points', 'status:damaged', 'alert', 'place', 'the alert colour is not drawn on the map: it colours a word or a badge on a page, which carries its words', ['alertNotOnMap']],
  ['map points', 'chokepoint', 'alert', 'place', 'the alert colour is not drawn on the map: it colours a word or a badge on a page, which carries its words', ['alertNotOnMap']],
  // ---- map rings over icons
  // ---- charts
  ['port and passage charts', 'series:dry', 'series:container', 'dash', 'the Container series has a dashed edge and a dashed sample in the readout, the Dry bulk series is solid; the deuteranope sees one colour', dashChart('dry', 'container')],
  // ---- price drawer
  // ---- History bar and event pages
  ['History bar and event pages', 'event:conflict', 'event:accident', 'label', KIND_WORDS, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:canal', 'event:infrastructure', 'label', KIND_WORDS, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:canal', 'event:weather', 'label', KIND_WORDS, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:weather', 'event:policy', 'label', `one colour to a deuteranope; ${KIND_WORDS}`, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:weather', 'event:infrastructure', 'label', KIND_WORDS, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:accident', 'event:market', 'label', KIND_WORDS, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:conflict', 'event:market', 'label', `deuteranopia 6.2; ${KIND_WORDS}`, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:conflict', 'event:infrastructure', 'label', `deuteranopia 4.2; ${KIND_WORDS}`, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:accident', 'event:infrastructure', 'label', `deuteranopia 6.7; ${KIND_WORDS}`, ['eventPage', 'eventList', 'priceKinds']],
  ['History bar and event pages', 'event:market', 'event:infrastructure', 'label', `protanopia 6.3; ${KIND_WORDS}`, ['eventPage', 'eventList', 'priceKinds']],
].map(([screen, a, b, cue, reason, proof]) => ({ screen, a, b, cue, reason, proof }));

const pairsOf = (screen) => {
  const pairs = [];
  const cross = (A, B) => {
    for (const a of Object.keys(A)) for (const b of Object.keys(B)) pairs.push([a, b, A[a], B[b]]);
  };
  if (screen.between) cross(...screen.between);
  if (screen.within) {
    const all = Object.assign({}, ...screen.within);
    const names = Object.keys(all);
    for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) pairs.push([names[i], names[j], all[names[i]], all[names[j]]]);
  }
  return pairs;
};

const measure = (ca, cb) => {
  const [protan, deutan, tritan] = KINDS.map((k) => deltaE(ca, cb, k));
  const normal = deltaE(ca, cb);
  return { normal, protan, deutan, tritan, worst: Math.min(protan, deutan, tritan), ok: normal >= NORMAL_FLOOR && Math.min(protan, deutan, tritan) >= CVD_TARGET };
};
const key = (screen, a, b) => `${screen}|${[a, b].sort().join('|')}`;
const f1 = (x) => x.toFixed(1);

test('screens: every pair is far enough apart, or listed with a cue that does not rest on colour', () => {
  const allowed = new Map(ALLOWED.map((e) => [key(e.screen, e.a, e.b), e]));
  assert.equal(allowed.size, ALLOWED.length, 'no pair twice');
  const seen = new Set();
  for (const screen of SCREENS) {
    assert.ok(pairsOf(screen).length > 0, `${screen.name} holds colours`);
    for (const [a, b, ca, cb] of pairsOf(screen)) {
      const k = key(screen.name, a, b);
      seen.add(k);
      const m = measure(ca, cb);
      const entry = allowed.get(k);
      const figures = `${f1(m.normal)} normal, ${f1(m.protan)} protan, ${f1(m.deutan)} deutan, ${f1(m.tritan)} tritan`;
      if (!m.ok) {
        assert.ok(entry, `${screen.name}: ${a} and ${b} are too close (${figures}; ${NORMAL_FLOOR} and ${CVD_TARGET} are needed): change a colour in lib/palette.ts, or add an entry to ALLOWED with a cue (${CUES.join(', ')}) and its reason`);
      } else {
        assert.ok(!entry, `${screen.name}: ${a} and ${b} are far enough apart (${figures}): remove them from ALLOWED, the list cannot rot`);
      }
    }
  }
  for (const k of allowed.keys()) assert.ok(seen.has(k), `${k} is not a pair of its screen: remove it from ALLOWED`);
});

test('screens: each allowed pair names a cue of the closed list, a reason, and the place where the cue is true', () => {
  const palette = read(path.join(here, 'palette.test.mjs'));
  for (const e of ALLOWED) {
    const what = `${e.screen}: ${e.a} and ${e.b}`;
    assert.ok(CUES.includes(e.cue), `${what}: the cue is one of ${CUES.join(', ')}`);
    assert.ok(e.reason.length > 30, `${what}: a reason in words`);
    if (e.cue === 'dash') {
      assert.equal(typeof e.proof, 'function', `${what}: a dash cue is proved by the module's patterns`);
      assert.ok(e.proof(), `${what}: the two marks are drawn with patterns that differ (lib/palette.ts)`);
    } else {
      assert.ok(Array.isArray(e.proof) && e.proof.length > 0, `${what}: a ${e.cue} cue names the places where it is true`);
      for (const id of e.proof) {
        assert.ok(EV[id], `${what}: ${id} is a known place`);
        assert.ok(EV[id].ok(), `${what}: not true any more: ${EV[id].says}`);
      }
    }
    // a cue that is built is backed by the test that builds it: the test is still in palette.test.mjs
    if (BACKED_BY[e.cue]) {
      const titles = BACKED_BY[e.cue].filter((t) => palette.includes(`test('${t}`));
      assert.ok(titles.length > 0, `${what}: the ${e.cue} cue rests on a test of palette.test.mjs ("${BACKED_BY[e.cue].join('" or "')}") that is not there any more`);
      if (e.cue === 'dash') {
        const chart = e.screen === 'port and passage charts';
        assert.ok(palette.includes(`test('${chart ? 'cues exist for charts' : 'cues exist for routes'}`), `${what}: the dash test of ${chart ? 'the charts' : 'the routes'} is not in palette.test.mjs`);
      }
    }
  }
  assert.ok(CVD_FLOOR < CVD_TARGET, 'the floor lies under the target');
});

test('screens: the figures of every pair under a threshold are printed', (t) => {
  const rows = [];
  for (const screen of SCREENS) {
    for (const [a, b, ca, cb] of pairsOf(screen)) {
      const m = measure(ca, cb);
      if (!m.ok) rows.push(`${screen.name}: ${a} / ${b}: ${f1(m.normal)} / ${f1(m.protan)} / ${f1(m.deutan)} / ${f1(m.tritan)}${m.worst < CVD_FLOOR ? ' (under the floor)' : ''}`);
    }
  }
  t.diagnostic(`normal / protan / deutan / tritan, OKLab distance x 100 (thresholds ${NORMAL_FLOOR} and ${CVD_TARGET}, floor ${CVD_FLOOR}); ${rows.length} pairs under them`);
  for (const screen of SCREENS) {
    const mine = rows.filter((r) => r.startsWith(`${screen.name}: `));
    if (mine.length) t.diagnostic(mine.map((r) => r.slice(screen.name.length + 2)).join('; '));
  }
});

test('the gas pipelines that lie at sea are the reason the gas pairs rest on the dash and not on the place', (t) => {
  assert.ok(PIPELINES.length > 20, 'the pipelines were read');
  assert.ok(SUBSEA.length > 0, 'some pipelines of the data lie at sea (read against the country shapes): if none does, the place cue may be used again');
  t.diagnostic(`${SUBSEA.length} of ${PIPELINES.length} pipelines lie at sea for ${SUBSEA_SEA_SHARE * 100}% or more of their line: ${SUBSEA.map((f) => `${f.properties.name} (${f.properties.product}, ${(seaShare(f) * 100).toFixed(0)}%)`).join('; ')}`);
  assert.ok(SUBSEA.some((f) => f.properties.product === 'gas'), 'a gas pipeline lies at sea');
  // the pairs of a gas pipeline with a route of a vessel class rest on the dash, never on the place
  for (const e of ALLOWED.filter((x) => (x.a === 'pipeline:gas' && x.b.startsWith('route:')) || (x.b === 'pipeline:gas' && x.a.startsWith('route:')))) {
    assert.equal(e.cue, 'dash', `${e.a} and ${e.b} rest on the dash: a gas pipeline can lie at sea, where a route runs along it`);
  }
  // a cue that says "on land" is true only where the data says it
  for (const e of ALLOWED.filter((x) => x.cue === 'place' && /on land/.test(x.reason))) {
    assert.ok(e.proof.includes('productsOnLand'), `${e.a} and ${e.b}: "on land" is read from the data`);
    assert.ok(!/gas/.test(`${e.a} ${e.b}`), `${e.a} and ${e.b}: no gas pipeline is said to lie on land`);
  }
});

test('isDashed: a pattern with a gap, and a solid line written as a pattern is not one', () => {
  for (const d of [ALT_DASH, PIPELINE_DASH, ...Object.values(ROUTE_DASH), PW_DASH.container]) assert.ok(isDashed(d), `${JSON.stringify(d)} is dashed`);
  for (const d of [[], [6], [6, 0], [1, 0], [3, 0], [0, 3], [6, -1], [6, 2, 1], [6, NaN], [18, 2], [DASH_MAX_SHARE * 10, (1 - DASH_MAX_SHARE) * 10 - 0.01]]) assert.equal(isDashed(d), false, `${JSON.stringify(d)} is not`);
  assert.ok(isDashed([DASH_MAX_SHARE * 10, (1 - DASH_MAX_SHARE) * 10 + 0.01]));
  assert.equal(dashDistinct(SOLID, [6, 0]), true, 'the rule of dashDistinct alone takes [6, 0] for a pattern: isDashed is what rejects it');
});

// ---------------------------------------------------------------- 3. contrast

/**
 * The contrast of every data colour against the drawn ocean, the drawn land and the panel, as measured when this test was
 * rewritten, rounded down to one decimal: [on the ocean, on the land, on the panel]. A colour may not fall under its figures.
 * Re-based by the Nautical release: the figures of the dark style (for instance amber 11.3, 10.1) no longer exist; a figure
 * cannot go down from here.
 */
const CONTRAST_FLOOR = {
  'HUES.amber': [3.1, 3.8, 4.3],
  'HUES.lavender': [4.1, 5.1, 5.7],
  'HUES.green': [3.1, 3.8, 4.2],
  'HUES.cyan': [3.0, 3.7, 4.1],
  'HUES.violet': [3.8, 4.8, 5.3],
  'HUES.red': [3.2, 4.0, 4.4],
  'HUES.orange': [3.2, 4.0, 4.4],
  'HUES.teal': [3.1, 3.8, 4.2],
  'HUES.grey': [5.4, 6.7, 7.4],
  'HUES.mint': [3.1, 3.8, 4.2],
  'STATUS_COLOR.damaged': [3.5, 4.3, 4.8],
  'STATUS_COLOR.idle': [3.1, 3.8, 4.2],
  'STATUS_COLOR.construction': [3.1, 3.8, 4.2], // planned is the same slate
  'STATUS_COLOR.closed': [3.5, 4.4, 4.9],
  'PIPELINE_COLOR.crude': [6.0, 7.5, 8.3],
  'PIPELINE_COLOR.products': [3.1, 3.8, 4.2],
  'PIPELINE_COLOR.gas': [3.1, 3.8, 4.2],
  NEUTRAL_LINE: [3.5, 4.4, 4.9],
  ACCENT: [4.3, 5.3, 5.9],
};

/** Every data colour of the module, by the name of its first appearance. */
function dataColours() {
  const out = new Map();
  const collections = [
    ['HUES', HUES],
    ['STATUS_COLOR', STATUS_COLOR],
    ['PIPELINE_COLOR', PIPELINE_COLOR],
    ['NEUTRAL_LINE', { '': NEUTRAL_LINE }],
    ['ACCENT', { '': UI.accent }],
    ['FAMILY_COLOR', FAMILY_COLOR],
    ['SEGMENT_COLOR', SEGMENT_COLOR],
    ['EVENT_COLOR', EVENT_COLOR],
    ['PW_COLORS', PW_COLORS],
    ['PRICE_PALETTE', PRICE_PALETTE],
  ];
  for (const [coll, o] of collections) for (const [k, v] of Object.entries(o)) if (!out.has(v)) out.set(v, k === '' ? coll : `${coll}.${k}`);
  return out;
}
const lowestOf = (surface) => {
  let low = null;
  for (const [hex, label] of dataColours()) {
    const r = contrast(hex, surface);
    if (!low || r < low.r) low = { label, hex, r };
  }
  return low;
};

test('contrast: every data colour keeps its contrast on the ocean, on the land and on the panel, and none is under the minimum', () => {
  const colours = dataColours();
  for (const [hex, label] of colours) {
    const floor = CONTRAST_FLOOR[label];
    assert.ok(floor, `${label} is a data colour with no line in CONTRAST_FLOOR: record its contrast on the ocean, on the land and on the panel, rounded down to one decimal`);
    for (const [i, [surface, name]] of [[C.ocean, 'ocean'], [C.land, 'land'], [UI.panel, 'panel']].entries()) {
      const r = contrast(hex, surface);
      assert.ok(r >= CONTRAST_MIN, `${label} on the ${name} is ${r.toFixed(2)}:1, under the minimum of ${CONTRAST_MIN.toFixed(1)}:1`);
      assert.ok(r >= floor[i], `${label} on the ${name} is ${r.toFixed(2)}:1, under the ${floor[i]}:1 it had: a figure cannot go down`);
    }
  }
  for (const label of Object.keys(CONTRAST_FLOOR)) assert.ok([...colours.values()].includes(label), `${label} is in CONTRAST_FLOOR and is no data colour of the module any more: remove the line`);
});

/** The contrast of the surfaces of the map, stated and not required: the look of the map is not decided here. */
const STATED = () => ({
  landOnOcean: contrast(C.land, C.ocean),
  borderOnOcean: contrast(C.border, C.ocean),
  borderOnLand: contrast(C.border, C.land),
  coastOnOcean: contrast(C.coast, C.ocean),
});

test('contrast: the land on the ocean and the country outline are stated, and nothing is required of them', (t) => {
  const s = STATED();
  for (const v of Object.values(s)) assert.ok(Number.isFinite(v) && v >= 1 && v <= 21);
  const lo = lowestOf(C.ocean);
  const ll = lowestOf(C.land);
  t.diagnostic(
    `land on ocean ${s.landOnOcean.toFixed(2)}:1; country outline (C.border) ${s.borderOnOcean.toFixed(2)}:1 on the ocean and ${s.borderOnLand.toFixed(2)}:1 on the land; C.coast, drawn by no layer, ${s.coastOnOcean.toFixed(2)}:1 on the ocean; ` +
      `lowest data colour ${lo.label} ${lo.r.toFixed(2)}:1 on the ocean, ${ll.label} ${ll.r.toFixed(2)}:1 on the land`,
  );
});

// ---------------------------------------------------------------- 4. the text

const md = read(path.join(ROOT, 'METHODOLOGY.md'));
const TITLE = 'Colours and the cues that do not rest on colour';
const heading = md.match(new RegExp(`^## \\d+\\. ${TITLE}$`, 'm'));
const section = heading ? md.slice(heading.index + heading[0].length).split(/^## /m)[0].replace(/\s+/g, ' ') : '';
const num = (s) => Number(s);

test('METHODOLOGY holds a section on the colours, and it says what the code does', () => {
  assert.ok(heading, `METHODOLOGY.md has a section titled "${TITLE}"`);
  assert.match(section, /not a standard/, 'the thresholds are called the atlas\'s own rule, not a standard');
  assert.match(section, /Machado, Oliveira & Fernandes \(2009\)/, 'the model of the simulation is named as the validator names it');
  assert.match(section, /severity 1\.0/);
  assert.match(section, /a model of colour vision, not a measure of any person's/, 'the simulation is a model');
  assert.match(section, /OKLab/);
  assert.match(section, /web\/src\/lib\/palette\.ts/, 'the module is named');
  assert.match(section, /web\/scripts\/colour-screens\.test\.mjs/, 'the test is named');
  assert.doesNotMatch(section, /\bowner (decided|accepted|chose|approved|agreed)\b/i, 'no sentence says that the owner decided or accepted anything');
  // the cues that the test knows are the ones the text names
  for (const cue of CUES) assert.ok(section.includes(`\`${cue}\``), `the section names the cue ${cue}`);
});

test('METHODOLOGY states the thresholds, the dash rule and the figures that the code holds', () => {
  const m = section.match(
    /at least (\d+(?:\.\d+)?) apart for unsimulated vision and at least (\d+(?:\.\d+)?) apart under each of the three simulations; a pair between (\d+(?:\.\d+)?) and (\d+(?:\.\d+)?) is accepted only with a second cue; a data colour must reach a contrast ratio of (\d+\.\d+):1/,
  );
  assert.ok(m, 'the section states the five thresholds in the sentence the test reads');
  assert.equal(num(m[1]), NORMAL_FLOOR, 'the unsimulated floor');
  assert.equal(num(m[2]), CVD_TARGET, 'the target under each simulation');
  assert.equal(num(m[3]), CVD_FLOOR, 'the floor under the target');
  assert.equal(num(m[4]), CVD_TARGET, 'the band reaches up to the target');
  assert.equal(num(m[5]), CONTRAST_MIN, 'the contrast minimum');
  assert.equal(m[5], CONTRAST_MIN.toFixed(1), 'the minimum is written with one decimal');

  const dash = section.match(/shares of the drawn length differ by at least (\d+\.\d+), or the longer period is at least (\d+(?:\.\d+)?) times the shorter/);
  assert.ok(dash, 'the section states the rule that tells two dash patterns apart');
  assert.equal(num(dash[1]), DASH_SHARE_GAP);
  assert.equal(num(dash[2]), DASH_PERIOD_RATIO);

  const pat = section.match(/dashed with (\d+) px drawn and (\d+) px empty/);
  assert.ok(pat, 'the section states the pattern of the Container series');
  assert.deepEqual([num(pat[1]), num(pat[2])], PW_DASH.container);

  const gap = section.match(/an even number of elements, each above 0, with at most (\d+\.\d+) of the length drawn/);
  assert.ok(gap, 'the section states what a pattern with a gap is');
  assert.equal(num(gap[1]), DASH_MAX_SHARE);
  const wide = section.match(/the same pattern, (\d+) px wide/);
  assert.ok(wide, 'the section states the width of the sample of the readout');
  assert.match(src('styles/timechart.css'), new RegExp(`\\.tc-item svg\\.tc-dash \\{\\s*width: ${wide[1]}px;`), 'the css gives the sample that width');

  const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
  const sea = section.match(/(\w+) of the (\d+) pipelines of `data\/infrastructure\/pipelines\.geojson` lie at sea for a quarter or more of their line, read against the country shapes the map draws, and all \w+ carry gas/);
  assert.ok(sea, 'the section says how many pipelines lie at sea');
  assert.equal(SUBSEA_SEA_SHARE, 0.25, 'a quarter');
  assert.equal(sea[1].toLowerCase(), WORDS[SUBSEA.length], 'the number of pipelines at sea, as the data and the country shapes give it');
  assert.equal(num(sea[2]), PIPELINES.length, 'of the pipelines of the file');
  assert.ok(SUBSEA.every((f) => f.properties.product === 'gas'), 'all of them carry gas');

  const s = STATED();
  const stated = section.match(/[Tt]he land is (\d+\.\d+):1 on the ocean; the country outline is (\d+\.\d+):1 on the ocean and (\d+\.\d+):1 on the land/);
  assert.ok(stated, 'the section states the contrast of the land and of the outline');
  assert.equal(stated[1], s.landOnOcean.toFixed(2));
  assert.equal(stated[2], s.borderOnOcean.toFixed(2));
  assert.equal(stated[3], s.borderOnLand.toFixed(2));

  const low = section.match(/the lowest, the Freight family colour, is (\d+\.\d+):1 on the ocean and (\d+\.\d+):1 on the land/);
  assert.ok(low, 'the section names the lowest data colour');
  assert.equal(lowestOf(C.ocean).label, 'HUES.cyan', 'the lowest data colour on the ocean is the Freight family colour');
  assert.equal(lowestOf(C.land).label, 'HUES.cyan', 'the lowest data colour on the land is the Freight family colour');
  assert.equal(low[1], contrast(HUES.cyan, C.ocean).toFixed(1));
  assert.equal(low[2], contrast(HUES.cyan, C.land).toFixed(1));
});

// The sentences of section 16 that say which cue a kind of pair rests on are read against ALLOWED, so that neither can change alone.
/** The marks of the sentence that lists them, as the ids of ALLOWED. */
const SENTENCE_MARKS = { 'Gas carriers': 'route:gas', 'the freight cyan': 'accent:freight', Softs: 'lane:softs', 'the gas pipeline': 'pipeline:gas' };

test('METHODOLOGY states the cue of each pair of the Gas carriers route, the freight cyan, Softs and the gas pipeline, and it is the cue of every entry of ALLOWED of that kind', () => {
  const m = section.match(/(Gas carriers, [^:`]+): `(\w+)` for a route against a lane and for a route against a gas pipeline, `(\w+)` for the freight cyan, `(\w+)` otherwise\./);
  assert.ok(m, 'the section states the cue of each kind of pair of the Gas carriers route, the freight cyan, Softs and the gas pipeline');
  const [, list, routeCue, accentCue, otherCue] = m;
  const marks = list.split(/, | and /).map((n) => {
    assert.ok(SENTENCE_MARKS[n], `"${n}" is a mark of the sentence the test can read`);
    return SENTENCE_MARKS[n];
  });
  assert.equal(new Set(marks).size, marks.length, 'no mark twice');
  const kind = (e) => {
    if ([e.a, e.b].includes('accent:freight')) return 'accent';
    const k = [e.a, e.b].map((id) => id.split(':')[0]).sort().join(' and ');
    return k === 'lane and route' ? 'route against a lane' : k === 'pipeline and route' ? 'route against a gas pipeline' : 'other';
  };
  const cueOf = { accent: accentCue, 'route against a lane': routeCue, 'route against a gas pipeline': routeCue, other: otherCue };
  const entries = ALLOWED.filter((e) => marks.includes(e.a) && marks.includes(e.b));
  // every pair of the marks the sentence lists is an entry, and every kind of pair it speaks of has one (a check that passes on nothing proves nothing)
  for (let i = 0; i < marks.length; i++) for (let j = i + 1; j < marks.length; j++) assert.ok(entries.some((e) => [e.a, e.b].sort().join() === [marks[i], marks[j]].sort().join()), `${marks[i]} and ${marks[j]} are an entry of ALLOWED`);
  assert.deepEqual([...new Set(entries.map(kind))].sort(), Object.keys(cueOf).sort(), 'every kind of pair the sentence speaks of is in ALLOWED');
  for (const e of entries) assert.equal(e.cue, cueOf[kind(e)], `${e.a} and ${e.b} (${kind(e)}): the section says ${cueOf[kind(e)]}, ALLOWED has ${e.cue}`);
});

test('METHODOLOGY gives the routes that meet the products pipeline as the data and the line give them', () => {
  // only the hand-written routes are counted: the generated corridors are rebuilt from the customs pairs every year, so their number is not a figure the text may keep
  const m = section.match(/at the pipeline's (\w+) end, where (\d+) hand-written routes \((\d+) of them Tankers routes\) come within (\d+) km of the line and none does anywhere else along it, and except where a generated corridor, which the yearly build draws \(their number depends on that build\), comes within (\d+) km of the line: it does so only within (\d+) km of one of its own two ends and never runs along it/);
  assert.ok(m, 'the section says where and how many hand-written routes come within reach of the products pipeline');
  assert.equal(COLONIAL.length, 1, 'the one products pipeline');
  const port = JSON.parse(read(path.join(ROOT, 'data/infrastructure/ports.geojson'))).features.find((f) => f.properties.name === m[1]);
  assert.ok(port, `${m[1]} is a port of data/infrastructure/ports.geojson`);
  assert.ok(km(COLONIAL[0][0], port.geometry.coordinates) < ROUTE_END_REACH_KM, `${m[1]} is within ${ROUTE_END_REACH_KM} km of the first end of the line`);
  const hand = ROUTES_AT_COLONIAL.filter((r) => !r.generated);
  assert.equal(num(m[2]), hand.length, 'the hand-written routes within reach of the line');
  assert.equal(num(m[3]), hand.filter((r) => r.segment === 'tanker').length, 'of which Tankers routes');
  assert.equal(num(m[4]), NEAR_KM);
  assert.equal(num(m[5]), NEAR_KM, 'the distance from the line that a generated corridor is judged at');
  assert.equal(num(m[6]), ROUTE_END_REACH_KM, 'the reach of a generated corridor from its own ends');
  assert.ok(EV.routesMeetColonialAtItsEnds.ok(), 'the hand-written routes at the first end of the line, a generated corridor near its own ends');
});

/** What each kind of `place` entry of ALLOWED is called in the definition of `place`, and which entries it is. */
const PLACE_MARKS = {
  'the products pipeline': (e) => [e.a, e.b].includes('pipeline:products'),
  'the freight cyan': (e) => [e.a, e.b].includes('accent:freight'),
  'the alert colour': (e) => [e.a, e.b].includes('alert'),
};

test('METHODOLOGY defines `place` by what ALLOWED uses it for: the products pipeline, the freight cyan and the alert colour, and nothing else', () => {
  const def = section.match(/`place`: (.+?)\. A `dash` or `glyph` cue is backed/);
  assert.ok(def, 'the section defines `place`');
  const entries = ALLOWED.filter((e) => e.cue === 'place');
  assert.ok(entries.length > 0);
  for (const e of entries) {
    const marks = Object.keys(PLACE_MARKS).filter((n) => PLACE_MARKS[n](e));
    assert.ok(marks.length > 0, `${e.a} and ${e.b} rest on \`place\` and the definition has no name for that kind of pair: write it in section 16 and in PLACE_MARKS`);
    for (const n of marks) assert.ok(def[1].includes(n), `the definition of \`place\` leaves out ${n}`);
  }
  for (const n of Object.keys(PLACE_MARKS)) {
    assert.ok(entries.some(PLACE_MARKS[n]), `no entry of ALLOWED rests on \`place\` for ${n}: take it out of PLACE_MARKS`);
    assert.ok(def[1].includes(n), `the definition of \`place\` leaves out ${n}`);
  }
  assert.ok(def[1].includes('the alert colour is drawn on no map mark'), 'the clause of the alert colour, in the section\'s words');
});

test('METHODOLOGY says the container routes are fewer than those of each class the legend names, as the data has them, and the legend does not name the class', () => {
  // no number: the container routes are all generated corridors, which the yearly build can add, drop or reclassify
  const count = (seg) => ROUTE_LIST.filter((r) => SEGMENT_OF[r.vclass] === seg).length;
  const legend = src('components/Legend.tsx').match(/const SEGMENTS: Segment\[\] = \[((?:'\w+',? ?)+)\];/);
  assert.ok(legend, 'the legend lists the classes of the routes');
  const named = [...legend[1].matchAll(/'(\w+)'/g)].map((x) => x[1]);
  assert.deepEqual(named, ['dry', 'tanker', 'gas'], 'the legend of the routes lists three classes, and Container is not one');
  assert.match(section, /The Container class is drawn on fewer routes than any of the three classes the legend names/, 'the section says the Container class has fewer routes than each class of the legend');
  for (const seg of named) assert.ok(count('container') < count(seg), `fewer container routes (${count('container')}) than ${seg} routes (${count(seg)}) in data/freight/routes.json`);
});
