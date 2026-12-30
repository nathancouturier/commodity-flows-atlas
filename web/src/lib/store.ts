/**
 * Global UI state, as Preact signals. Components read `.value` and re-render
 * automatically; the map subscribes with `effect()`.
 *
 * Every layer is drawn at the start; each one is a switch under "Map layers" (lib/layerRules.ts).
 */
import { signal, computed, batch, effect } from '@preact/signals';
import type { Family, InfraType } from '../types';
import { noteAct } from './announce';
import { LAYER_IDS, choiceOf, drawnLayers, layerRule, type LayerChoice, type LayerId, type LayerState } from './layerRules';
import { endKey } from './pageFocus';
import { parsePriceParams, writePriceParams, type PriceDrawerState, type PriceView } from './priceHash';

export type { PriceDrawerState, PriceView } from './priceHash';
export type { LayerId } from './layerRules';

export type FamilyFilter = Family | 'all';

export type Metric = 'none' | 'production' | 'reserves' | 'consumption' | 'exports' | 'imports';

export type Selection =
  | { kind: 'country'; id: string }
  | { kind: 'commodity'; id: string }
  | { kind: 'route'; id: string }
  | { kind: 'lane'; id: string }
  | { kind: 'chokepoint'; id: string }
  | { kind: 'infra'; id: string; layer: InfraType }
  | { kind: 'vessel'; id: string }
  | { kind: 'event'; id: string }
  /** a page that lists things and has no id of its own: `board:chokepoints` */
  | { kind: 'board'; id: string };

export const family = signal<FamilyFilter>('all');
export const commodity = signal<string | null>(null);
/** What the visitor chose with the switch of each layer; null until then, and the rule of the layer decides (lib/layerRules.ts). */
export const layerChoice = signal<LayerChoice>({ flows: null, routes: null, chokepoints: null, infrastructure: null });
/** The "Show all routes" switch: every freight route, whatever the commodity chosen. */
export const allRoutes = signal(false);
export const metric = signal<Metric>('none');
/** Infrastructure types the user switched off (empty = every type shown, the default). */
export const infraHidden = signal<Set<InfraType>>(new Set());
/** Infrastructure types that exist for the current tab / commodity (set by the infrastructure layer). */
export const infraAvailable = signal<Set<InfraType> | null>(null);
export const vesselClasses = signal<Set<string>>(new Set());
/** The company a page was opened for (`co=<slug>`, from the search): the page unfolds its companies and shows that row. */
export const companyFilter = signal<string | null>(null);
export const countryFilter = signal<string | null>(null);
export const year = signal<number | null>(null);
export const selection = signal<Selection | null>(null);
export const hovered = signal<{ x: number; y: number; html: string } | null>(null);
/** Side panel folded into its Controls button (desktop). Open on every load. */
export const panelCollapsed = signal(false);

export const detailOpen = computed(() => selection.value !== null);

const layerState = (): LayerState => ({ family: family.value, choice: layerChoice.value });
let drawnNow: Record<LayerId, boolean> | null = null;
/** The layers the map draws now. The same answer is the same object: a tab that changes no layer runs no reader again. */
export const layers = computed<Record<LayerId, boolean>>(() => {
  const next = drawnLayers(layerState());
  const same = drawnNow !== null && LAYER_IDS.every((id) => drawnNow![id] === next[id]);
  return same ? drawnNow! : (drawnNow = next);
});

/** Bottom-sheet snap heights of the side panel (tablet / phone layout). */
export type SheetSnap = 'peek' | 'half' | 'full';
export const sheetSnap = signal<SheetSnap>('half');

/** Chokepoints crossed by the lanes / routes kept on the map for a selected country (null = no country). */
export const laneVia = signal<Set<string> | null>(null);
export const routeVia = signal<Set<string> | null>(null);

/** Number of overland / pipeline flow arcs currently drawn (drives the legend). */
export const landFlowsShown = signal(0);
/**
 * What the map draws as lines, by set (`lanes`, `routes`, `land`): the distinct lines of the last data it drew, and the stamp
 * of that moment. `lineStamp` is, per set, the number of the last change that could move it (raised by components/Status.tsx):
 * a count that carries a lower stamp than a change was drawn before that change and is not used for it.
 */
export const lineCounts = signal<Record<string, { n: number; stamp: number; unknown?: number }>>({});
export const lineStamp = signal<Record<string, number>>({});
/** Small empty-state notice on the map (e.g. commodity without any mapped flows). */
export const mapNotice = signal<string | null>(null);
/** The map could not start (WebGL switched off or missing): the panels work without it. */
export const mapFailed = signal(false);

/** Active country colouring, for the colour-ramp legend. Shares are 0..1 of the world total. */
export interface ChoroInfo {
  metric: string;
  unit: string;
  year: number | string;
  source: string;
  color: string;
  min: number;
  max: number;
  commodity: string;
}
export const choroInfo = signal<ChoroInfo | null>(null);

/** The visitor's switches as they were, to restore when leaving the Freight tab. */
let choiceBeforeFreight: LayerChoice | null = null;

/**
 * Switch the family tab. The Freight tab opens with its own rule (routes and chokepoints drawn, Physical flows not), whatever the switches
 * said; leaving it restores them.
 */
export function setFamily(next: FamilyFilter) {
  const was = family.value === 'freight';
  const to = next === 'freight';
  batch(() => {
    if (to && !was) {
      choiceBeforeFreight = layerChoice.value;
      layerChoice.value = { ...layerChoice.value, flows: null, routes: null, chokepoints: null };
    } else if (was && !to && choiceBeforeFreight) {
      layerChoice.value = choiceBeforeFreight;
      choiceBeforeFreight = null;
    }
    family.value = next;
  });
}

/** Turn a layer on or off (without `on`: the other way round from what is drawn now). */
export function toggleLayer(id: LayerId, on?: boolean) {
  const next = on ?? !layers.peek()[id];
  batch(() => {
    if (id === 'routes' && !next) allRoutes.value = false;
    layerChoice.value = { ...layerChoice.value, [id]: choiceOf(layerRule(layerState())[id], next) };
  });
}

/** The "Show all routes" switch; on, it brings the routes back when their own switch had put them away. */
export function setAllRoutes(on: boolean) {
  batch(() => {
    allRoutes.value = on;
    if (on && layerChoice.value.routes === false) layerChoice.value = { ...layerChoice.value, routes: null };
  });
}

export function toggleInSet<T>(sig: { value: Set<T> }, item: T) {
  const next = new Set(sig.value);
  if (next.has(item)) next.delete(item);
  else next.add(item);
  sig.value = next;
}

export function select(s: Selection | null) {
  selection.value = s;
  companyFilter.value = null;
}

/** A whole family (Freight, Energy, Metals, Softs or all): no commodity, no vessel-class filter, no page open. */
export function pickFamily(f: FamilyFilter) {
  setFamily(f);
  commodity.value = null;
  vesselClasses.value = new Set();
  select(null);
}

/**
 * A click on empty sea closes the page open. The commodity chosen goes with its own page, or by itself when no page is open, and the atlas is
 * whole again, as with the × of the Controls. A page opened over the map of the commodity (a country, a lane, a port) goes first and alone: the
 * visitor is back on that map, and the next click clears the commodity.
 */
export function clickEmptySea() {
  const page = selection.peek()?.kind;
  if (commodity.peek() && (!page || page === 'commodity')) pickFamily('all');
  else if (page) select(null);
}

// ---------------------------------------------------------------- URL hash sync
// The hash keeps the view shareable: #c=crude-oil&sel=country:SAU&m=production

const HASH_FAMILIES: readonly string[] = ['energy', 'metals', 'softs', 'freight'];
const HASH_METRICS: readonly string[] = ['production', 'reserves', 'consumption', 'exports', 'imports'];
const HASH_KINDS: readonly string[] = ['country', 'commodity', 'route', 'lane', 'chokepoint', 'infra', 'vessel', 'event', 'board'];

/** Route finder state of a link: `rf=<commodity>:<o|d>:<origin>-<destination>[:<group>]`. */
interface FinderState {
  commodity: string;
  from: 'o' | 'd';
  origin: string | null;
  dest: string | null;
  /** customs group, only for a commodity that has several (phosphate: rock, DAP, MAP...) */
  group: string | null;
}

/** The part of the view a link carries. */
interface HashState {
  family: FamilyFilter;
  commodity: string | null;
  metric: Metric;
  vessels: string[];
  year: number | null;
  selection: Selection | null;
  finder: FinderState | null;
  /** the price explorer, open as the link describes it; null = closed */
  prices: PriceDrawerState | null;
  /** the company a commodity, vessel-class or country page shows (`co=`) */
  company: string | null;
}

/** Route finder part of a link, null when it is absent or unreadable (ids are checked later, against the data). */
function parseFinder(raw: string | null): FinderState | null {
  const m = raw?.match(/^([a-z0-9-]+):([od]):([A-Z]{3})?-([A-Z]{3})?(?::([a-z0-9-]+))?$/);
  if (!m || (!m[3] && !m[4])) return null;
  return { commodity: m[1], from: m[2] as 'o' | 'd', origin: m[3] ?? null, dest: m[4] ?? null, group: m[5] ?? null };
}

function finderHash(): string | null {
  const o = rfOrigin.value;
  const d = rfDest.value;
  if (!o && !d) return null;
  return `${rfCommodity.value}:${rfFrom.value}:${o ?? ''}-${d ?? ''}${rfGroup.value ? ':' + rfGroup.value : ''}`;
}

/**
 * The view a hash describes. A key the hash does not carry is at its default, and so is a key whose value
 * the atlas cannot read (an unknown tab, colouring or kind of page). Ids are checked later, against the
 * catalogues, by the code that owns them.
 */
function parseHash(hash: string): HashState {
  const p = new URLSearchParams(hash.replace(/^#/, ''));
  const f = p.get('f');
  const m = p.get('m');
  const y = p.get('y');
  let sel: Selection | null = null;
  const raw = p.get('sel');
  if (raw) {
    // ids may contain ':' (lane ids are "<group>:<o>-<d>"); only infra selections carry a trailing layer
    const i = raw.indexOf(':');
    const kind = raw.slice(0, i);
    let id = raw.slice(i + 1);
    let layer: string | undefined;
    if (kind === 'infra') {
      const j = id.lastIndexOf(':');
      layer = j > 0 ? id.slice(j + 1) : '';
      id = j > 0 ? id.slice(0, j) : '';
    }
    if (i > 0 && id && HASH_KINDS.includes(kind) && layer !== '') sel = { kind, id, layer } as Selection;
  }
  return {
    family: f && HASH_FAMILIES.includes(f) ? (f as FamilyFilter) : 'all',
    commodity: p.get('c') || null,
    metric: m && HASH_METRICS.includes(m) ? (m as Metric) : 'none',
    vessels: (p.get('v') ?? '').split(',').filter(Boolean),
    year: y && /^\d{4}$/.test(y) ? Number(y) : null,
    selection: sel,
    finder: parseFinder(p.get('rf')),
    prices: parsePriceParams(p),
    company: sel && (sel.kind === 'commodity' || sel.kind === 'vessel' || sel.kind === 'country') ? p.get('co') || null : null,
  };
}

/** What tells one page from another, as the address writes it. An asset has its layer in it: the port and the refinery of Ras Tanura share an id. */
export const selKey = (s: Selection | null) => (s ? (s.kind === 'infra' ? `${s.kind}:${s.id}:${s.layer}` : `${s.kind}:${s.id}`) : '');

/**
 * Set each time an address is applied to the open atlas. `own` is true for Back or Forward to a view the
 * atlas wrote itself (restored as it was), false for a link that came from outside (pasted or edited
 * address, bookmark), which is treated like a fresh load of that link.
 */
export const linkApplied = signal<{ own: boolean } | null>(null);

/** Put the whole view in the state a link describes, in one go (nothing is written to the address meanwhile). */
function applyHash(st: HashState) {
  batch(() => {
    // a shared Freight-tab link opens with its routes and chokepoints visible; leaving the tab restores the layers
    setFamily(st.family);
    commodity.value = st.commodity;
    metric.value = st.metric;
    const vc = vesselClasses.peek();
    if (vc.size !== st.vessels.length || st.vessels.some((v) => !vc.has(v))) vesselClasses.value = new Set(st.vessels);
    year.value = st.year;
    // the timeline is what sets a year: a link with #y=2016 opens it, a link without closes it
    historyOpen.value = st.year != null;
    if (selKey(st.selection) !== selKey(selection.peek())) selection.value = st.selection;
    companyFilter.value = st.company;
    // a link without a finder question leaves the finder's commodity alone (it follows the panel's) and empties the question
    if (st.finder) {
      rfCommodity.value = st.finder.commodity;
      // a link that brings a question shows it, even when it is pasted into the open atlas
      routeFinderOpen.value = true;
    }
    rfFrom.value = st.finder?.from ?? 'o';
    rfOrigin.value = st.finder?.origin ?? null;
    rfDest.value = st.finder?.dest ?? null;
    rfGroup.value = st.finder?.group ?? null;
    // the price explorer: a link with `p` opens it as described, one without closes it (as for the timeline)
    if (st.prices) priceDrawer.value = { ...st.prices, nonce: --linkNonce };
    else if (priceDrawer.peek()) priceDrawer.value = null;
  });
}
/** Nonces of the requests that come from an address count down, those of openPrices() count up: they never collide. */
let linkNonce = 0;

function currentHash(): string {
  const p = new URLSearchParams();
  if (family.value !== 'all') p.set('f', family.value);
  if (commodity.value) p.set('c', commodity.value);
  if (metric.value !== 'none') p.set('m', metric.value);
  if (vesselClasses.value.size) p.set('v', [...vesselClasses.value].join(','));
  if (year.value) p.set('y', String(year.value));
  const s = selection.value;
  if (s) p.set('sel', selKey(s));
  if (s && companyFilter.value) p.set('co', companyFilter.value);
  const rf = finderHash();
  if (rf) p.set('rf', rf);
  if (priceDrawer.value) {
    writePriceParams(p, priceSeries.value, priceView.value);
  }
  // the question reads as written (`rf=coal:o:AUS-CHN`): its ids hold only letters, digits and hyphens; so do the series of `p` and `pu`,
  // apart from the colon of a spread (`spread:brent-wti-d`)
  const h = p.toString().replace(/(^|&)(rf|p|pu)=[^&]*/g, (m) => m.replace(/%3A/gi, ':').replace(/%2C/gi, ','));
  return h ? `#${h}` : '';
}

/** Page (selection) shown by the history entry the address is on. */
let entrySel = '';
/** State of the history entries the atlas writes, to tell them from the addresses that come from outside. */
const OWN_ENTRY = { atlas: true };
let writePending = false;

/**
 * Mirror the view in the address. Opening or closing a page adds a history entry, so Back returns to the
 * page before; everything else (tab, commodity, colouring, year) updates the current entry. The write
 * waits for the end of the current task, so one action that changes several signals makes one entry.
 */
export function writeHash() {
  if (writePending) return;
  writePending = true;
  queueMicrotask(() => {
    writePending = false;
    const h = currentHash();
    const sel = selKey(selection.peek());
    if (h !== location.hash) {
      const url = h || location.pathname + location.search;
      if (sel !== entrySel) history.pushState(OWN_ENTRY, '', url);
      else history.replaceState(OWN_ENTRY, '', url);
    }
    entrySel = sel;
  });
}

/**
 * A link pasted into the address bar, an edited hash, Back or Forward: show exactly the view the address
 * describes. pushState and replaceState fire neither event, so the atlas's own writes do not come back here.
 */
function onNavigate() {
  if (location.hash === currentHash()) return;
  // a move in the history ends an Enter or a Space pressed before it: the page that it brings does not take the focus
  endKey();
  // it is an act of the visitor: the status line must know of it before it judges the change that this causes
  noteAct(performance.now());
  const st = parseHash(location.hash);
  entrySel = selKey(st.selection);
  applyHash(st);
  linkApplied.value = { own: history.state?.atlas === true };
}

// ---------------------------------------------------------------- route finder (side panel)
// Kept in the store so the choice survives switching tabs.
export const routeFinderOpen = signal(false);
export const rfCommodity = signal<string>('coal');
export const rfOrigin = signal<string | null>(null);
export const rfDest = signal<string | null>(null);
/** Which end the finder starts from: the origin (default) or the destination. */
export const rfFrom = signal<'o' | 'd'>('o');
/** Customs group of the question, for a commodity with two (null = the larger one). In the address (`rf=`) only. */
export const rfGroup = signal<string | null>(null);

// ---------------------------------------------------------------- price explorer & history timeline
export const priceDrawer = signal<PriceDrawerState | null>(null);
/** What the open drawer shows beyond its series (the drawer writes it, the address carries it): period, date looked up, flags. */
export const priceView = signal<PriceView | null>(null);
/** Selected price series ids (max 3), in display order. */
export const priceSeries = signal<string[]>([]);
/** History timeline open (drives `year` while open). */
export const historyOpen = signal(false);

// ---------------------------------------------------------------- start
// Last, because the view a link describes touches signals declared all over this file.
{
  const st = parseHash(location.hash);
  entrySel = selKey(st.selection);
  applyHash(st);
  window.addEventListener('popstate', onNavigate);
  window.addEventListener('hashchange', onNavigate);
  // the finder's question is part of the address; the first run (the link just applied) writes nothing
  let first = true;
  effect(() => {
    void [rfCommodity.value, rfFrom.value, rfOrigin.value, rfDest.value, rfGroup.value];
    if (first) first = false;
    else writeHash();
  });
  // the price explorer is part of the address too: open or closed, its series, period, date and flags
  let firstPrices = true;
  effect(() => {
    void [priceDrawer.value !== null, priceSeries.value, priceView.value];
    if (firstPrices) firstPrices = false;
    else writeHash();
  });
}
