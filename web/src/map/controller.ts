/**
 * Map controller: owns the MapLibre instance, the base layers, the flow overlay,
 * and generic helpers (camera moves, line/point layers) used by feature modules.
 */
import maplibregl, { type Map as MLMap, type MapMouseEvent, type GeoJSONSource, type LngLatBoundsLike, type ExpressionSpecification } from 'maplibre-gl';
import { feature } from 'topojson-client';
import type { FeatureCollection, Feature, LineString, Point } from 'geojson';
import { baseStyle } from './basemap';
import { WORLD_BOUNDS, MAX_ZOOM, SCALE_MIN_ZOOM, cameraLimits, canvasSizeOf, centerForPadding, firstViewState, paddingToClear } from './camera';
import { ResetViewControl } from './resetControl';
import { installLabels, orderNames } from './labels';
import { landFlowBefore, raiseSeaLines } from './labelRules';
import { FlowOverlay, type FlowPath } from './flowOverlay';
import { growLines } from './laneDrawing';
import { load, countryName, countries } from '../lib/data';
import { clickEmptySea, hovered, lineCounts, lineStamp, linkApplied, mapFailed, panelCollapsed, select, selection } from '../lib/store';
import { distinctLines } from '../lib/announce';
import { escapeHtml } from '../lib/format';
import { isSheetLayout, isTabletLayout } from '../lib/layoutQueries';
import { ALT_DASH, ROUTE_DASH, UI } from '../lib/palette';
import type { Segment } from '../types';
import type { LineLayerSpecification } from 'maplibre-gl';

export interface LineFeatureProps {
  id: string;
  color: string;
  /** 0..1 relative weight (width) */
  w: number;
  /** what a click selects */
  kind: 'lane' | 'route' | 'pipeline' | 'alt' | 'land';
  /** destination country selected by a click on an overland / pipeline arc */
  to?: string;
  /** an arc of a flow whose mode, sea or land, is not known */
  unknown?: true;
  /** softer dashed line (overland / pipeline arcs) */
  soft?: boolean;
  dim?: boolean;
  /** highlighted (selected) line: full opacity, wider line and casing, and the casing is navy */
  hl?: boolean;
  /** drawn dashed (alternative routing); no particles */
  dash?: boolean;
  /** vessel segment of a freight route: the dash pattern that tells it from a lane of the same colour (none: drawn solid) */
  pat?: Segment;
  label?: string;
}

/** Height of the side-panel sheet in its "peek" snap, px. */
export const SHEET_PEEK_PX = 96;
// the three layouts and their queries are in lib/layoutQueries.ts (the sheet layout is the phone's, not the tablet's)
export { isSheetLayout, isTabletLayout };

/** Padding that keeps a fitted area clear of the panels (measured from the real DOM). */
export function viewPadding(opts: { detail: boolean }): { top: number; bottom: number; left: number; right: number } {
  const H = window.innerHeight;
  if (isSheetLayout()) {
    // short screens (a phone held sideways): the detail sheet is a column on the right, the map keeps the left
    if (opts.detail && window.matchMedia('(max-height: 500px)').matches) {
      const w = document.querySelector('.detail-panel')?.getBoundingClientRect().width || 340;
      return { top: 64, bottom: 16, left: 16, right: w + 24 };
    }
    const sheet = document.querySelector('.side-panel')?.getBoundingClientRect();
    const sheetH = sheet ? H - sheet.top : SHEET_PEEK_PX;
    const bottom = opts.detail ? H * 0.6 + 16 : Math.min(sheetH + 12, H * 0.55);
    return { top: 64, bottom, left: 16, right: 16 };
  }
  const detailW = opts.detail ? (document.querySelector('.detail-panel')?.getBoundingClientRect().width || 400) + 12 : 0;
  if (isTabletLayout()) {
    // the legend lies along the bottom edge and is taller than on a desktop. The left edge comes from the folded state and
    // the column's CSS variables, not from the panel's rectangle: when a page closes the controls come back in a signal and
    // the camera moves before the column is drawn again, so the rectangle would still be the folded button's
    const dock = document.querySelector('.legend-dock')?.getBoundingClientRect().height ?? 0;
    const css = getComputedStyle(document.documentElement);
    const gap = parseFloat(css.getPropertyValue('--gap')) || 10;
    const panelW = parseFloat(css.getPropertyValue('--panel-w')) || 276;
    return { top: 80, bottom: Math.max(40, dock + 20), left: panelCollapsed.peek() ? 24 : gap + panelW + 24, right: 24 + detailW };
  }
  const panel = document.querySelector('.side-panel')?.getBoundingClientRect();
  const left = panelCollapsed.peek() ? 24 : (panel ? panel.right : 296) + 24;
  return { top: opts.detail ? 90 : 70, bottom: opts.detail ? 60 : 40, left, right: 24 + detailW };
}

let map: MLMap | null = null;
let overlay: FlowOverlay | null = null;
const readyCallbacks: Array<(m: MLMap) => void> = [];
let isReady = false;

export function getMap() {
  return map;
}

/** Run fn once the map style and base layers are ready. */
export function onMapReady(fn: (m: MLMap) => void) {
  if (isReady && map) fn(map);
  else readyCallbacks.push(fn);
}

/** Null when the map cannot start (no WebGL): the caller shows a message and the panels carry on. */
export function initMap(container: HTMLElement): MLMap | null {
  if (map) return map;
  const canvasSize = () => canvasSizeOf(container, window);
  const limits = cameraLimits(canvasSize);
  first = firstViewState(canvasSize);
  try {
    map = new maplibregl.Map({
      container,
      style: baseStyle(),
      center: [20, 22],
      zoom: 1.2,
      minZoom: limits.minZoom(),
      maxZoom: MAX_ZOOM,
      transformConstrain: (c, z) => {
        const r = limits.constrain(c.lng, c.lat, z);
        return { center: new maplibregl.LngLat(r.lng, r.lat), zoom: r.zoom };
      },
      renderWorldCopies: true,
      attributionControl: false,
      dragRotate: false,
      pitchWithRotate: false,
      fadeDuration: 0,
      // the library's own name for its canvas ("Map"), so that the three nested names do not read the same
      locale: { 'Map.Title': 'Map view' },
    });
    map.getCanvas().setAttribute('aria-describedby', 'map-summary');
  } catch (e) {
    // MapLibre throws when the browser gives it no WebGL context (switched off by policy, remote desktop)
    console.warn('the map could not start', e);
    map = null;
    mapFailed.value = true;
    return null;
  }
  map.on('movestart', () => first?.moveStart());
  // first-load framing: fit the trading world into the area the panels leave free; a link that opens a
  // page (a commodity above all, whose view does not move the map) keeps the world clear of that page too
  try {
    fitWorld(map, selection.peek() !== null, 0);
  } catch (e) {
    console.error('initial framing failed', e);
  }
  map.touchZoomRotate.disableRotation();
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
  map.addControl(new ResetViewControl(() => flyToWorld()), 'top-right');
  // under Mercator one pixel is a different length at each latitude: the bar reads the line through the middle of the
  // canvas, so it is only drawn from the zoom at which the view is narrow enough for that to be close (the control
  // stays mounted, the stylesheet shows it)
  map.addControl(new maplibregl.ScaleControl({ maxWidth: 100, unit: 'nautical' }), 'top-right');
  const syncScale = () => map!.getContainer().classList.toggle('scale-on', map!.getZoom() >= SCALE_MIN_ZOOM);
  map.on('zoom', syncScale);
  syncScale();
  // a phone turned on its side, a desktop window made narrower: the floor follows the canvas, and a camera that is
  // still where the atlas put it is put there again for the new canvas (once the visitor or a page moved it, a resize
  // leaves it alone)
  map.on('resize', () => {
    map!.setMinZoom(limits.minZoom());
    if (first?.resize()) fitWorld(map!, !!document.querySelector('.detail-panel.open'), 0);
  });
  // no attribution box on the map: Natural Earth and every data source are credited in the About / Sources window

  map.on('load', async () => {
    const m = map!;
    overlay = new FlowOverlay(m);
    installLabels(m);
    await loadCountries(m);
    wireCountryInteraction(m);
    isReady = true;
    readyCallbacks.splice(0).forEach((fn) => fn(m));
  });
  return map;
}

// ---------------------------------------------------------------- countries

async function loadCountries(m: MLMap) {
  try {
    const topo = await load<any>('geo/countries.topo.json');
    const fc = feature(topo, topo.objects.countries) as unknown as FeatureCollection;
    (m.getSource('countries') as GeoJSONSource).setData(fc);
  } catch (e) {
    console.error('countries failed to load', e);
  }
}

let hoverId: string | null = null;
let selectedCountry: string | null = null;

/** What floats over the map and closes at a press outside it: the list of the Search, the menus of the price drawer. */
const OPEN_LISTS = '.sr-pop.on, .pd-pop';

function wireCountryInteraction(m: MLMap) {
  // a press that closes such a list takes nothing else away; it is read at the press, because the list is gone by the click
  let closesAList = false;
  m.getCanvasContainer().addEventListener('pointerdown', () => { closesAList = !!document.querySelector(OPEN_LISTS); }, true);
  m.on('mousemove', 'land', (e) => {
    const f = e.features?.[0];
    const id = (f?.properties?.c as string) ?? null;
    if (id !== hoverId) {
      if (hoverId) m.setFeatureState({ source: 'countries', id: hoverId }, { hover: false });
      hoverId = id;
      if (id) m.setFeatureState({ source: 'countries', id }, { hover: true });
    }
    if (!lineHover() && !markerHover && id) {
      const extra = countryTooltipExtra?.(id) ?? '';
      hovered.value = { x: e.point.x, y: e.point.y, html: `<b>${escapeHtml(countryName(id))}</b>${extra}` };
    }
  });
  m.on('mouseleave', 'land', () => {
    if (hoverId) m.setFeatureState({ source: 'countries', id: hoverId }, { hover: false });
    hoverId = null;
    if (!lineHover() && !markerHover) hovered.value = null;
  });
  m.on('click', (e) => {
    // HTML markers (chokepoints, share labels) and lines take priority over countries
    if ((e.originalEvent.target as HTMLElement | null)?.closest?.('.cp, .share-label, .maplibregl-marker')) return;
    const hits = m.queryRenderedFeatures(e.point, { layers: interactiveLayers.filter((l) => m.getLayer(l)) });
    if (hits.length) return; // handled by the layer's own click handler
    const land = m.queryRenderedFeatures(e.point, { layers: ['land'] })[0];
    const id = land?.properties?.c as string | undefined;
    if (id && id !== '-99') select({ kind: 'country', id });
    // a click on empty sea closes the open page (and the map zooms back out), or clears the commodity; the second click of a double-click,
    // which zooms the map, takes nothing more away
    else if (e.originalEvent.detail < 2 && !closesAList) clickEmptySea();
  });

  // reflect selected country on the map
  selectionHighlight(m);
}

/** Optional hook so the choropleth module can append "Production: 12% · 2024" to the tooltip. */
export let countryTooltipExtra: ((iso3: string) => string) | null = null;
export function setCountryTooltipExtra(fn: ((iso3: string) => string) | null) {
  countryTooltipExtra = fn;
}

function selectionHighlight(m: MLMap) {
  const apply = () => {
    const s = selection.value;
    const id = s?.kind === 'country' ? s.id : null;
    if (selectedCountry && selectedCountry !== id) m.setFeatureState({ source: 'countries', id: selectedCountry }, { selected: false });
    if (id) m.setFeatureState({ source: 'countries', id }, { selected: true });
    selectedCountry = id;
  };
  selection.subscribe(apply);
}

// ---------------------------------------------------------------- flows (line sets)
//
// Feature modules each own a named "line set" (e.g. 'lanes', 'routes'): a GeoJSON source
// with casing / line / alt (dashed) / hit layers, plus a key in the particle overlay.
// Hover, tooltip and click handling is generic and driven by feature properties.

const interactiveLayers: string[] = [];
const lineSets = new Set<string>();
/** Hit layers currently under the pointer (so the country tooltip yields to line tooltips). */
const hoverLayers = new Set<string>();
const lineHover = () => hoverLayers.size > 0;

export function registerInteractiveLayer(id: string) {
  if (!interactiveLayers.includes(id)) interactiveLayers.push(id);
}

/**
 * True while the pointer is over an HTML marker that shows its own tooltip (chokepoints): the map layers
 * underneath (countries, lines, icons) then leave the tooltip alone.
 */
let markerHover = false;
export function setMarkerHover(on: boolean) {
  markerHover = on;
}
export function isMarkerHover() {
  return markerHover;
}

/** Icon layers drawn over the lines: under the pointer they keep the tooltip (see the line hover). */
const pointLayers: string[] = [];
export function registerPointLayer(id: string) {
  if (!pointLayers.includes(id)) pointLayers.push(id);
}

/** True when an HTML marker (chokepoint, share label) or an icon sits under the pointer. */
function markerOrIconUnder(m: MLMap, e: MapMouseEvent): boolean {
  if ((e.originalEvent.target as HTMLElement | null)?.closest?.('.cp, .share-label, .maplibregl-marker')) return true;
  const ids = pointLayers.filter((l) => m.getLayer(l));
  return ids.length > 0 && m.queryRenderedFeatures(e.point, { layers: ids }).length > 0;
}

/** The hit layer of every line set, in the order the sets were created (not the order they are drawn in). */
const lineHitLayers: string[] = [];

/**
 * The hit layer of the line set that is drawn topmost under the pointer, or null. Every hit layer has its own handlers and MapLibre calls
 * them all, one after the other, in the order they were registered, which is the order the files arrived in: only the topmost set answers.
 */
function topLineHit(m: MLMap, e: MapMouseEvent): string | null {
  const ids = lineHitLayers.filter((l) => m.getLayer(l));
  return m.queryRenderedFeatures(e.point, { layers: ids })[0]?.layer.id ?? null;
}

function ensureLineSet(m: MLMap, key: string) {
  if (lineSets.has(key)) return;
  lineSets.add(key);
  const src = `ls-${key}`;
  const hit = `${src}-hit`;
  const isDim: ExpressionSpecification = ['boolean', ['get', 'dim'], false];
  const isHl: ExpressionSpecification = ['boolean', ['get', 'hl'], false];
  const isSoft: ExpressionSpecification = ['boolean', ['get', 'soft'], false];
  const isHover: ExpressionSpecification = ['boolean', ['feature-state', 'hover'], false];
  // 0 while the lines of the set are drawn from port to port (laneDrawing.ts): these are out of sight then
  const shown: ExpressionSpecification = ['-', 1, ['number', ['feature-state', 'away'], 0]];
  m.addSource(src, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
  // the overland flows lie under the icons and over the names: when the icons are there already they are added under them (see `NAME_STACK`)
  const before = key === 'land' ? landFlowBefore(m) : undefined;
  const add = (spec: LineLayerSpecification) => m.addLayer(spec, before);
  // the casing is a white edge under the line, so that two crossing colours stay apart on the sea and on the land;
  // the selected line has a navy edge instead, opaque at every zoom: every other line stays at full strength, and the width
  // alone did not tell it. Freight routes overlap heavily at world zoom: their casing fades in between zoom 2 and 3
  const casingOp: ExpressionSpecification = ['case', isDim, 0, isHl, 1, isHover, 0.75, 0.55];
  // a selected line is wider; a hovered one a little (the opacity does not tell it any more: a line at rest is opaque)
  const hlK: ExpressionSpecification = ['case', isHl, 1.3, 1];
  const hoverK: ExpressionSpecification = ['case', isHl, 1.3, isHover, 1.15, 1];
  add({
    id: `${src}-casing`,
    type: 'line',
    source: src,
    filter: ['!', ['boolean', ['get', 'dash'], false]],
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: {
      'line-color': ['case', isHl, UI.navy, UI.white],
      'line-opacity': key === 'routes' ? ['interpolate', ['linear'], ['zoom'], 2, ['*', shown, ['case', isHl, 1, ['*', casingOp, 0.2]]], 3, ['*', shown, casingOp]] : ['*', shown, casingOp],
      'line-width': ['*', ['interpolate', ['linear'], ['get', 'w'], 0, 3.8, 1, 7.5], hlK],
      'line-blur': 0.5,
    },
  });
  const linePaint: NonNullable<LineLayerSpecification['paint']> = {
    'line-color': ['get', 'color'],
    'line-opacity': ['*', shown, ['case', isHover, 1, isHl, 1, isDim, 0.1, 1]],
    'line-width': ['*', ['interpolate', ['linear'], ['get', 'w'], 0, 0.8, 1, 4.5], hoverK],
  };
  // the routes that carry a pattern are drawn by the next layer: round caps would stretch every dash by the line's width
  const notDashed: ExpressionSpecification = ['!', ['boolean', ['get', 'dash'], false]];
  add({
    id: `${src}-line`,
    type: 'line',
    source: src,
    filter: key === 'routes' ? ['all', notDashed, ['!', ['has', 'pat']]] : notDashed,
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: linePaint,
  });
  if (key === 'routes') {
    // one dash pattern per vessel segment (a multiple of the line's width, so it holds at every width)
    const dashOf = ['match', ['get', 'pat'], ...Object.entries(ROUTE_DASH).flatMap(([seg, d]) => [seg, ['literal', d]]), ['literal', [1, 0]]] as unknown as ExpressionSpecification;
    add({
      id: `${src}-pat`,
      type: 'line',
      source: src,
      filter: ['all', notDashed, ['has', 'pat']],
      layout: { 'line-cap': 'butt', 'line-join': 'round' },
      paint: { ...linePaint, 'line-dasharray': dashOf },
    });
  }
  // alternative routings are always dashed
  add({
    id: `${src}-alt`,
    type: 'line',
    source: src,
    filter: ['boolean', ['get', 'dash'], false],
    layout: { 'line-cap': 'butt', 'line-join': 'round' },
    paint: {
      'line-color': ['get', 'color'],
      'line-opacity': ['*', shown, ['case', isHover, 1, isDim, 0.1, 1]],
      // a soft dashed line (overland and pipeline arcs, a mixed lane that is not selected) is told by its width
      'line-width': ['*', ['interpolate', ['linear'], ['get', 'w'], 0, 1.2, 1, 3], ['case', isSoft, 0.8, 1]],
      'line-dasharray': ALT_DASH,
    },
  });
  add({
    id: hit,
    type: 'line',
    source: src,
    paint: { 'line-color': '#000', 'line-opacity': 0, 'line-width': 14 },
  });
  registerInteractiveLayer(hit);
  lineHitLayers.push(hit);
  // routes lie over lanes whichever file arrived first
  raiseSeaLines(m);
  orderNames(m);

  let hoverFeature: string | number | undefined;
  const unhover = () => {
    if (hoverFeature !== undefined) m.setFeatureState({ source: src, id: hoverFeature }, { hover: false });
    hoverFeature = undefined;
  };
  m.on('mousemove', hit, (e) => {
    const f = e.features?.[0];
    if (!f) return;
    if (markerOrIconUnder(m, e) || topLineHit(m, e) !== hit) {
      // the marker or icon on top owns the tooltip, and of the lines under the pointer the one drawn on top
      unhover();
      hoverLayers.delete(hit);
      return;
    }
    hoverLayers.add(hit);
    m.getCanvas().style.cursor = 'pointer';
    if (f.id !== hoverFeature) {
      unhover();
      hoverFeature = f.id;
      if (f.id !== undefined) m.setFeatureState({ source: src, id: f.id }, { hover: true });
    }
    hovered.value = { x: e.point.x, y: e.point.y, html: (f.properties?.label as string) ?? '' };
  });
  m.on('mouseleave', hit, () => {
    hoverLayers.delete(hit);
    m.getCanvas().style.cursor = '';
    unhover();
    if (!lineHover() && !markerHover) hovered.value = null;
  });
  m.on('click', hit, (e) => {
    const p = e.features?.[0]?.properties as LineFeatureProps | undefined;
    if (!p) return;
    // an icon or a marker under the pointer opens its own page (its handler), as it owns the hover; of two lines the top one opens
    if (markerOrIconUnder(m, e) || topLineHit(m, e) !== hit) return;
    if (p.kind === 'route' || p.kind === 'alt') select({ kind: 'route', id: p.id.replace(/:alt$/, '') });
    else if (p.kind === 'lane') select({ kind: 'lane', id: p.id });
    else if (p.kind === 'land' && p.to) select({ kind: 'country', id: p.to });
  });
}

/** The number of lines each set holds on the map. */
const lineTotals = new Map<string, number>();

/**
 * Replace the lines (and animated particles) of one named line set.
 * Each feature's `id` must be unique; tooltips come from `label` (HTML, already escaped).
 * Pass an empty array to hide the set. `grow` draws the lines from their first point to their last, once (laneDrawing.ts).
 */
export function setLineSet(key: string, features: Feature<LineString, LineFeatureProps>[], grow = false) {
  onMapReady((m) => {
    ensureLineSet(m, key);
    const reach = growLines(m, `ls-${key}`, features, lineTotals.get(key) ?? 0, grow);
    lineTotals.set(key, features.length);
    const fc: FeatureCollection<LineString, LineFeatureProps> = {
      type: 'FeatureCollection',
      features: features.map((f, i) => ({ ...f, id: i + 1 })),
    };
    (m.getSource(`ls-${key}`) as GeoJSONSource).setData(fc);
    const kind = key === 'lanes' ? 'lane' : key === 'routes' ? 'route' : 'land';
    // peek: a layer module calls this inside its effect, which must not depend on the counts it writes
    lineCounts.value = { ...lineCounts.peek(), [key]: { n: distinctLines(features, kind), stamp: lineStamp.peek()[key] ?? 0, ...(key === 'land' ? { unknown: distinctLines(features.filter((f) => f.properties.unknown), kind) } : {}) } };
    // feature ids are re-assigned: drop any stale hover tooltip from the previous data
    if (lineHover()) {
      hoverLayers.clear();
      hovered.value = null;
    }
    const paths: FlowPath[] = features.flatMap((f, i) =>
      f.properties.dash
        ? []
        : [{
            id: f.properties.id,
            coords: f.geometry.coordinates as [number, number][],
            color: f.properties.color,
            weight: f.properties.w,
            dim: f.properties.dim,
            reach: reach && (() => reach(i)),
          }],
    );
    overlay?.setPaths(key, paths);
  });
}

// ---------------------------------------------------------------- camera

/**
 * A fit adds the padding it is given to the one the camera already has, and a camera move that is given a `padding`
 * keeps it (`fitBounds` itself leaves none behind): a padding left by a page would make the next fit give up with a
 * warning. Every fit of the controller starts from none.
 */
function clearPadding(m: MLMap) {
  const zero = paddingToClear(m.getPadding());
  if (zero) m.setPadding(zero);
}

/** Whether the camera is still where the atlas put it (a resize then fits the first view again); see `firstViewState`. */
let first: ReturnType<typeof firstViewState> | null = null;

/**
 * Where the first view is centred on a tablet whose free width cannot hold the whole frame (Europe, Africa, the Middle East
 * and India in view; the Pacific and Japan are cut): the middle of the Americas-to-Japan frame, an Atlas convention (tried
 * by hand at 768 and 820 px wide), longitude then latitude.
 */
const TABLET_FIRST_CENTRE: [number, number] = [12.5, 10];

/**
 * The library works out the centre of a fit for the zoom the fit asks for; when the map's lowest zoom is higher (a narrow
 * free area on a portrait tablet) it then keeps that centre and takes the zoom the map allows, and the frame lands off-centre.
 * Here the centre is worked out again for the zoom the map holds, with the same padding (never given to the camera: a padding
 * left on it breaks the next fit). Returns whether it moved the camera.
 */
function fitTabletWorld(m: MLMap, padding: ReturnType<typeof viewPadding>, duration: number): boolean {
  if (!isTabletLayout()) return false;
  const zoom = m.getMinZoom();
  const asked = m.cameraForBounds(WORLD_BOUNDS, { padding, maxZoom: 2.4 })?.zoom;
  if (asked === undefined || asked >= zoom) return false;
  // the bearing goes back to north, as `fitBounds` does on the other layouts; the pitch is left as it is, as there
  m.flyTo({ center: centerForPadding(TABLET_FIRST_CENTRE, zoom, padding), zoom, bearing: 0, duration });
  return true;
}

function fitWorld(m: MLMap, detail: boolean, duration: number) {
  clearPadding(m);
  const padding = viewPadding({ detail });
  const fit = () => {
    if (!fitTabletWorld(m, padding, duration)) m.fitBounds(WORLD_BOUNDS, { padding, maxZoom: 2.4, duration });
  };
  if (first) first.fit(fit);
  else fit();
}

export function flyToBounds(b: LngLatBoundsLike, maxZoom = 5, detail = true) {
  const m = map;
  if (!m) return;
  clearPadding(m);
  m.fitBounds(b, {
    padding: viewPadding({ detail }),
    maxZoom,
    duration: 1600,
  });
}

/** Back to the whole trading world (used when a commodity is picked, so its producers are visible). */
export function flyToWorld(detail = !!document.querySelector('.detail-panel.open')) {
  const m = map;
  if (!m) return;
  // a camera that drifted onto a wrapped copy of the world would fly to the Pacific-centred copy
  const c = m.getCenter();
  if (c.lng < -180 || c.lng > 180) m.jumpTo({ center: c.wrap() });
  fitWorld(m, detail, 1400);
}

// Closing a selection (close button, Escape, tab change) zooms back out to the world view.
let hadSelection = selection.peek() !== null;
selection.subscribe((s) => {
  if (hadSelection && s === null) {
    // an action can close a selection and open another in one go: only zoom out if it stays closed
    const zoomOut = () => {
      if (selection.peek() === null) flyToWorld(false);
    };
    // on a tablet the legend is a column beside the page and a bar along the bottom without it: its height, which the
    // padding reads, is the old one until the page has been drawn again, so the camera waits for that frame
    if (isTabletLayout()) requestAnimationFrame(zoomOut);
    else queueMicrotask(zoomOut);
  }
  hadSelection = s !== null;
});

// A commodity link applied to the open atlas (pasted address, Back, Forward) shows the world beside its
// page, as a fresh load does; the other pages move the map themselves.
linkApplied.subscribe((link) => {
  if (link && selection.peek()?.kind === 'commodity') flyToWorld(true);
});

export function flyToCountry(iso3: string) {
  const c = countries.value[iso3];
  if (!c) return;
  const bb = c.bb;
  if (bb) flyToBounds([[bb[0], bb[1]], [bb[2], bb[3]]], 4.5);
  else map?.flyTo({ center: c.at, zoom: 3.5, duration: 1600 });
}

export function flyToLine(coords: [number, number][]) {
  if (!coords.length) return;
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (const [x, y] of coords) {
    w = Math.min(w, x); e = Math.max(e, x);
    s = Math.min(s, y); n = Math.max(n, y);
  }
  flyToBounds([[w, s], [e, n]], 5);
}

// ---------------------------------------------------------------- point layers helper

export function pointCollection<P>(items: { at: [number, number]; props: P }[]): FeatureCollection<Point, P> {
  return {
    type: 'FeatureCollection',
    features: items.map((it) => ({ type: 'Feature', properties: it.props, geometry: { type: 'Point', coordinates: it.at } })),
  };
}
