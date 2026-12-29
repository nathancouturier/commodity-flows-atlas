/**
 * What the polite status line says when a choice changes the view, and when it may say it. Pure and import-free, so that
 * scripts/announce.test.mjs runs this file as it is; the signals are read by components/Status.tsx.
 *
 * The line says only what is true of the view it speaks about. A count of lines is the number the map has drawn for that
 * very change: each change that can move a line set raises the stamp of that set (`moves`), the map copies the stamp into
 * the count it writes (`lineCounts`), and a sentence waits for a count that carries the stamp of its own change. If the
 * count does not arrive within SETTLE_CAP_MS, the sentence is spoken without it. A sentence prints its counts only when every count
 * it needs is known: a count that has arrived beside one that has not would read as the whole ("Natural gas: 0 seaborne lanes shown"
 * while its overland flows are not counted yet), so it prints none. Zero is a count; not known yet is not.
 */

/** How long a sentence waits for the counts, the colouring or the title it needs, before it is spoken without them. */
export const SETTLE_CAP_MS = 2000;

/** A page that a click or a link opened says so this long after, if the focus is still outside its panel. */
export const OPENED_AFTER_MS = 700;

/**
 * How long "Opened: <title>." waits for the title. A sentence of counts can be spoken without them, but this one has nothing to say
 * without the title, and the title comes only when the page's chunk and its file have loaded: on a slow link or a slow processor
 * that is more than SETTLE_CAP_MS after the click, and a cap of two seconds would drop the sentence for good. The visitor's next act
 * replaces the wait, as it replaces any other.
 */
export const OPENED_CAP_MS = 10_000;

/** How long a plan waits for what it needs before it is spoken with what there is (a sentence that waits for a title is not spoken without one). */
export function capOf(p: Plan): number {
  return p.kind === 'opened' ? OPENED_CAP_MS : SETTLE_CAP_MS;
}

/**
 * Whether a plan that was made at `since` is settled at `now`: everything it waits for is there (`complete`), or its cap is over.
 * `wait` is how long the caller waits before it asks again (0 when settled). Pure: the caller's clock only.
 */
export function settled(p: Plan, since: number, now: number, complete: boolean): { done: boolean; wait: number } {
  if (complete || now - since >= capOf(p)) return { done: true, wait: 0 };
  return { done: false, wait: since + capOf(p) - now };
}

/**
 * A change is a choice only when it follows an act of the visitor this closely (a press, a history move, Enter, Space, an arrow or
 * Escape). The slowest change that followed a real choice, measured on the dev build under load with every choice the line speaks
 * of, came well within it; the app's own changes at load (the default colouring when the catalogue
 * arrives) are told apart by their facts, not by this window.
 */
export const ACT_WINDOW_MS = 1500;

/** The keys that make a choice: Enter and Space press a control, the arrows move in a list, Escape closes a page or an isolation. */
const ACT_KEYS = new Set(['Enter', ' ', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Escape']);

/** Whether a key press is an act that can make a choice (Tab, Shift, a letter and the others are not). */
export function isActKey(key: string): boolean {
  return ACT_KEYS.has(key);
}

/** Whether `now` is within the window of the visitor's last act (`lastAct` is -Infinity before any). */
export function followsAct(lastAct: number, now: number): boolean {
  return now - lastAct < ACT_WINDOW_MS;
}

/**
 * When the visitor last acted, for the whole page: the status line notes the presses, clicks and keys it hears, and the store notes a
 * move in the history (Back, Forward, an edited address) before it applies the address, so that the line knows of the act when it judges
 * the change that the move causes. -Infinity before any act, which is why nothing is said when the first address is applied at load
 * (that one is not applied through a move).
 */
let lastActAt = -Infinity;

/** Notes an act of the visitor at `now`. */
export function noteAct(now: number): void {
  lastActAt = now;
}

/** The time of the last act noted, -Infinity if none. */
export function lastAct(): number {
  return lastActAt;
}

/** The line sets whose size a sentence can print: `lanes` (seaborne), `routes` (freight) and `land` (overland and pipeline flows). */
export type LineKey = 'lanes' | 'routes' | 'land';

/** What a sentence waits for: the count of a line set, the colouring that loaded, the title of the page that opened. */
export type Need = LineKey | 'colour' | 'title';

/** The part of the view that decides what is said. Ids are compared; names are printed (a name can load after its id). */
export interface ViewFacts {
  /** the family tab: 'all', 'energy', 'metals', 'softs' or 'freight' */
  family: string;
  /** its name as the panel prints it ("All commodities", "Energy") */
  familyLabel: string;
  /** the commodities of the family in the catalogue (all of them for 'all'); 0 while the catalogue is loading */
  familyCount: number;
  commodity: string | null;
  commodityName: string | null;
  /** the measure the countries are coloured by: 'none' (off), 'production', 'reserves', ... */
  measure: string;
  /** what the colouring that is drawn shows, null while one loads or when none is drawn (not the same as off) */
  colour: { commodity: string; metric: string; year: string | number; source: string } | null;
  /** ids of the vessel classes chosen, sorted */
  vessels: string[];
  /** what the sentence calls them */
  vesselNames: string[];
  /** the length of the vessel class list; 0 while it loads */
  vesselClassCount: number;
  /** the page that is open, `kind:id`, or '' */
  page: string;
  pageKind: string | null;
  /** the country the map is isolated on (a country page is an isolation), by id and by name */
  isolated: string | null;
  isolatedName: string | null;
  /** the title of the open page, null while it loads */
  title: string | null;
  /** the year of the History bar: it moves lines, and its caption says it */
  year: number | null;
  /** the layers the map draws */
  flows: boolean;
  routes: boolean;
  /** the "Show all routes" switch: with a commodity chosen it moves the routes */
  allRoutes: boolean;
  chokepoints: boolean;
  infrastructure: boolean;
}

export type Kind = 'vessels' | 'freight' | 'isolated' | 'released' | 'colour' | 'colour-off' | 'commodity' | 'family' | 'opened';

export interface Plan {
  kind: Kind;
  needs: Need[];
}

/** What is known of a line set: the distinct lines drawn, and the number of the last change that could move it when they were drawn. */
export interface Entry {
  n: number;
  stamp: number;
  /** of the set `land`: the flows whose mode, sea or land, is not known */
  unknown?: number;
}

/** `unknown`: of the flows of `land`, those whose mode is not known (none when the caller does not say). */
export type Counts = Partial<Record<LineKey, number | null>> & { unknown?: number };

/**
 * The part of the view that each line set depends on: the signals that the effect of `map/modules/lanes.ts` reads
 * (Physical flows, family, commodity, vessel classes, selection, year), that of `routes.ts` (vessel classes, the
 * Freight routes switch, "Show all routes", commodity, selection) and that of `landflows.ts` (Physical flows, commodity, year, selection). A source
 * test keeps this table and those three files in step: when a module reads something else, the table is revised,
 * never the test.
 */
export const MOVES = {
  vessels: ['lanes', 'routes'],
  page: ['lanes', 'routes', 'land'],
  commodity: ['lanes', 'routes', 'land'],
  family: ['lanes'],
  year: ['lanes', 'land'],
  flows: ['lanes', 'land'],
  routes: ['routes'],
  allRoutes: ['routes'],
} as const satisfies Record<string, readonly LineKey[]>;

const sameList = (p: readonly string[], q: readonly string[]) => p.length === q.length && p.every((v, i) => v === q[i]);

/** The line sets that the change from `a` to `b` can move; none for the first facts. */
export function moves(a: ViewFacts | null, b: ViewFacts): LineKey[] {
  if (!a) return [];
  const hit = new Set<LineKey>();
  const add = (field: keyof typeof MOVES) => MOVES[field].forEach((k) => hit.add(k));
  if (!sameList(a.vessels, b.vessels)) add('vessels');
  if (a.page !== b.page) add('page');
  if (a.commodity !== b.commodity) add('commodity');
  if (a.family !== b.family) add('family');
  if (a.year !== b.year) add('year');
  if (a.flows !== b.flows) add('flows');
  if (a.routes !== b.routes) add('routes');
  if (a.allRoutes !== b.allRoutes) add('allRoutes');
  return [...hit];
}

/**
 * The number of lines the map draws in a set: distinct ids of the features of that kind. A mixed lane is drawn dashed and counts
 * once; the alternative routings of a selected lane carry the lane's id (kind `lane`) and the `alt` features of a route carry
 * `<id>:alt` (kind `alt`), so neither is counted again. Routes that were discontinued are not drawn, and so are not counted.
 */
export function distinctLines(features: readonly { properties: { id: string; kind?: string } }[], kind: string): number {
  const ids = new Set<string>();
  for (const f of features) if (f.properties.kind === kind) ids.add(f.properties.id.replace(/:alt$/, ''));
  return ids.size;
}

/** The count of an entry when it was written for this change or a later one; null for a count that predates it. */
export function usable(entry: Entry | undefined, stamp: number): number | null {
  return entry && entry.stamp >= stamp ? entry.n : null;
}

/** Whether lanes.ts draws any lanes on a view: Physical flows on, and a commodity or a family tab that is not Freight. */
export function lanesDrawn(b: ViewFacts): boolean {
  return b.flows && (b.commodity != null || b.family !== 'freight');
}

/** Whether landflows.ts can draw overland and pipeline flows on a view: Physical flows on, and a commodity chosen. */
export function landDrawn(b: ViewFacts): boolean {
  return b.flows && b.commodity != null;
}

/** The lines a view's lane sets need counted: the seaborne lanes, and the overland / pipeline flows where they can be drawn. */
const flowNeeds = (b: ViewFacts): LineKey[] => (landDrawn(b) ? ['lanes', 'land'] : ['lanes']);

const LANE_WORD = 'seaborne lane';
const LAND_WORD = 'overland or pipeline flow';
const UNKNOWN_WORD = ['flow with sea or land not known', 'flows with sea or land not known'] as const;

const sameColourOf = (b: ViewFacts) => b.colour != null && b.colour.metric === b.measure && b.colour.commodity === b.commodityName;

/** Whether the colouring that is drawn is the one the measure and the commodity of these facts ask for (not the one before a change). */
export function colourLoaded(b: ViewFacts): boolean {
  return b.measure !== 'none' && sameColourOf(b);
}

/**
 * The sentence a change calls for, as a kind and what it must wait for, or null when nothing is worth saying. The first match
 * of the list wins. A year alone says nothing (the History caption says it); the Search, the Route finder, the price readout
 * and the copy buttons speak for themselves and are not repeated.
 */
export function plan(a: ViewFacts | null, b: ViewFacts): Plan | null {
  if (!a) return null;
  // a vessel class chosen, or the classes cleared on the Freight view (cleared anywhere else, the next rule that matches speaks)
  if (!sameList(a.vessels, b.vessels)) {
    if (b.vessels.length) return { kind: 'vessels', needs: ['routes'] };
    if (b.family === 'freight') return { kind: 'freight', needs: ['routes'] };
  }
  // a country isolated (a country page is one: it is not also "opened"), or released
  if (a.isolated !== b.isolated) {
    if (b.isolated) return { kind: 'isolated', needs: lanesDrawn(b) ? [...flowNeeds(b), 'routes'] : ['routes'] };
    if (!b.page) return { kind: 'released', needs: [] };
  }
  // the colouring: another measure for the same commodity (a new commodity says itself first). A commodity of a link has no name
  // until the catalogue arrives, and the app then colours it by its default measure: that is not a choice
  if (a.commodity === b.commodity && a.measure !== b.measure) {
    if (b.measure === 'none') return { kind: 'colour-off', needs: [] };
    if (b.commodity != null && a.commodityName != null) return { kind: 'colour', needs: ['colour'] };
  }
  // a commodity chosen or cleared; a family header that clears the commodity is a family
  if (a.commodity !== b.commodity && (b.commodity != null || a.family === b.family)) return { kind: 'commodity', needs: flowNeeds(b) };
  if (a.family !== b.family) return b.family === 'freight' ? { kind: 'freight', needs: ['routes'] } : { kind: 'family', needs: [] };
  // a page that opened: spoken only if nothing else did, and (by the caller) only when the keyboard did not open it
  if (a.page !== b.page && b.page) return { kind: 'opened', needs: ['title'] };
  return null;
}

const n = (k: number, one: string, many = `${one}s`) => `${k} ${k === 1 ? one : many}`;
const end = (s: string) => (s.endsWith('.') ? s : `${s}.`);
/** "a, b and c" */
const list = (parts: string[]) => (parts.length > 1 ? `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}` : (parts[0] ?? ''));

/** The arcs in words: the overland or pipeline flows, then those whose mode is not known, each when there are any. */
function landWords(land: number | null, unknown = 0): string[] {
  if (land == null) return [];
  return [...(land > unknown ? [n(land - unknown, LAND_WORD)] : []), ...(unknown > 0 ? [n(unknown, ...UNKNOWN_WORD)] : [])];
}

/**
 * What a sentence and the map's description call the lines the Legend names "Seaborne lanes", "Overland / pipeline" and "Sea or land
 * not known": the seaborne lanes always (when counted), the others when there are any. '' when the lanes were not counted.
 */
function flowWords(lanes: number | null, land: number | null, unknown = 0): string[] {
  const out: string[] = [];
  if (lanes != null) out.push(n(lanes, LANE_WORD));
  out.push(...landWords(land, unknown));
  return out;
}

/** The counts a plan's sentence may print: all that it needs, or none (a count with one missing beside it would read as the whole). */
function wholeCounts(p: Plan, counts: Counts): Counts {
  return p.needs.every((k) => (k === 'colour' || k === 'title') || counts[k] != null) ? counts : {};
}

/** The sentence of a plan, for the facts `b` and the counts that are usable; '' when it would say something untrue or empty. */
export function render(p: Plan | null, b: ViewFacts, counts: Counts = {}): string {
  if (!p) return '';
  const whole = wholeCounts(p, counts);
  const lanes = whole.lanes ?? null;
  const routes = whole.routes ?? null;
  const land = whole.land ?? null;
  const unknown = land == null ? 0 : (whole.unknown ?? 0);
  switch (p.kind) {
    case 'vessels':
      return `Routes by vessel class: ${b.vesselNames.join(', ')}.${routes != null ? ` ${n(routes, 'route')} shown.` : ''}`;
    case 'freight': {
      const body = [b.vesselClassCount > 0 ? n(b.vesselClassCount, 'vessel class', 'vessel classes') : '', routes != null ? `${n(routes, 'route')} shown` : '']
        .filter(Boolean)
        .join(', ');
      return body ? `Freight view: ${body}.` : 'Freight view.';
    }
    case 'isolated': {
      const who = b.isolatedName ?? b.isolated ?? '';
      if (!who) return '';
      // with no commodity the lanes are the largest of each commodity group: the sentence says so and counts only the routes;
      // with none drawn it says that there are none
      const top = lanesDrawn(b) && b.commodity == null && lanes != null && lanes > 0;
      const parts = [
        ...(lanesDrawn(b) && lanes != null ? (top ? ['the largest lanes of each commodity group'] : flowWords(lanes, land, unknown)) : []),
        ...(routes != null ? [n(routes, 'route')] : []),
      ];
      return parts.length ? `${who} isolated: ${list(parts)} ${top ? 'are ' : ''}shown.` : `${who} isolated.`;
    }
    case 'released':
      return 'All countries shown.';
    case 'colour':
      // a colouring that has not loaded is not described: it may never load (a measure without a table)
      return colourLoaded(b) && b.colour ? end(`${b.colour.commodity}: countries coloured by ${b.measure}, ${b.colour.year}, ${b.colour.source}`) : '';
    case 'colour-off':
      return 'Country colours off.';
    case 'commodity': {
      const name = b.commodity == null ? 'All commodities' : (b.commodityName ?? b.commodity);
      if (lanes == null) return `${name}.`;
      // with nothing drawn the sentence says so, as the Legend would show an empty map
      if (lanes === 0 && land === 0) return `${name}: no ${LANE_WORD}s and no ${LAND_WORD}s shown.`;
      return `${name}: ${list(flowWords(lanes, land, unknown))} shown.`;
    }
    case 'family':
      return b.familyCount > 0 ? `${b.familyLabel}: ${n(b.familyCount, 'commodity', 'commodities')}.` : `${b.familyLabel}.`;
    case 'opened':
      return b.title ? end(`Opened: ${b.title}`) : '';
  }
}

/**
 * What a plan can say now: the counts that carry the stamp it required, and whether everything it waits for is there.
 * `required` is the stamp of each line set when the plan was made (after the change had raised it).
 */
export function gather(p: Plan, b: ViewFacts, entries: Record<string, Entry>, required: Record<string, number>): { counts: Counts; complete: boolean } {
  const counts: Counts = {};
  let complete = true;
  for (const need of p.needs) {
    if (need === 'lanes' || need === 'routes' || need === 'land') {
      const k = usable(entries[need], required[need] ?? 0);
      counts[need] = k;
      if (need === 'land' && k != null) counts.unknown = entries.land?.unknown ?? 0;
      if (k == null) complete = false;
    } else if (need === 'colour') {
      if (!colourLoaded(b)) complete = false;
    } else if (!b.title) complete = false;
  }
  return { counts, complete };
}

/** The sentence for the change from `a` to `b` with the counts given; '' for the first facts and for a change that says nothing. */
export function say(a: ViewFacts | null, b: ViewFacts, counts: Counts = {}): string {
  return render(plan(a, b), b, counts);
}

/**
 * The paragraph that names what the map draws, read once when the canvas takes the focus (`aria-describedby`): facts only, each
 * sentence when it applies. A count is printed only when the caller passes one that is usable for the view as it is now
 * (`usable`): while a layer loads, the words stand without the number. It is recomputed with every signal it reads, the year
 * included, and is not a live region.
 */
export function describe(b: ViewFacts, counts: Counts = {}): string {
  const lanes = counts.lanes ?? null;
  const routes = counts.routes ?? null;
  const land = counts.land ?? null;
  const out = [end(b.commodity == null ? b.familyLabel : (b.commodityName ?? b.commodity))];
  if (b.isolated) out.push(`${b.isolatedName ?? b.isolated} isolated.`);
  // the colouring that is drawn, in the words of the status line
  if (colourLoaded(b) && b.colour) out.push(end(`Countries coloured by ${b.measure}, ${b.colour.year}, ${b.colour.source}`));
  if (b.year != null) out.push(`Flows for ${b.year}.`);
  // with a country isolated and no commodity the lanes are the largest of each commodity group, not the country's own
  const top = b.isolated != null && lanesDrawn(b) && b.commodity == null && lanes != null && lanes > 0;
  const drawn = [
    b.flows ? (lanes == null ? `${LANE_WORD}s` : top ? 'the largest lanes of each commodity group' : n(lanes, LANE_WORD)) : '',
    ...(b.flows ? landWords(land, counts.unknown) : []),
    b.routes ? (routes == null ? 'routes' : n(routes, 'route')) : '',
    b.chokepoints ? 'chokepoints' : '',
    b.infrastructure ? 'infrastructure' : '',
  ].filter(Boolean);
  out.push(drawn.length ? `Drawn: ${drawn.join(', ')}.` : 'No layer is drawn.');
  return out.join(' ');
}

/**
 * Whether a page's heading is still the id of the page: the views print the id while they load, and a name is not known yet.
 * The comparison is exact: the id is printed as it is, and a real name differs from its id at least by its capital (most commodities
 * and many vessel classes have a name that is their id but for the case, so a comparison that ignored the case would hide them).
 */
export function titleIsId(title: string, id: string): boolean {
  return title === id;
}

/**
 * What the status line says for a change from `a` to `b` when the visitor last acted at `lastAct` and it is `now` (one clock, the
 * caller's): nothing unless the change follows an act within ACT_WINDOW_MS, else what `plan` makes of it. Pure: no browser needed.
 */
export function announced(a: ViewFacts | null, b: ViewFacts, lastAct: number, now: number): Plan | null {
  return followsAct(lastAct, now) ? plan(a, b) : null;
}

/** The note a chokepoint's hover card prints for a passage that the selected lane may use: the description holds the same words. */
export const MAY_USE_NOTE = 'A passage the selected lane may use, not on every option';

/** What the hover card of a chokepoint says besides its name. A part that is not given is left out, and with none the text is empty. */
export interface ChokepointParts {
  /** the selected lane may use this passage, though not on every option */
  may?: boolean;
  /** the name of a counter that covers only part of the passage */
  label?: string | null;
  /** the figure, its unit, its source's name and its year or period, as the card prints them */
  value?: string | null;
  unit?: string | null;
  source?: string | null;
  year?: string | null;
  /** what the count misses at this passage, one sentence with its full stop */
  ais?: string | null;
}

/** The words after the unit of a PortWatch count: it holds the ships whose AIS signal was received, not every ship. */
export const SEEN_ON_AIS = 'seen on AIS';

/** The description of a chokepoint marker: what its hover card says besides its name, as text. A figure needs all four of its parts. */
export function chokepointDescription(p: ChokepointParts): string {
  const figure = p.value && p.unit && p.source && p.year ? `${p.value} ${p.unit} · ${p.source} · ${p.year}` : '';
  return [p.may ? MAY_USE_NOTE : '', p.label ?? '', figure, figure && p.ais ? p.ais : ''].filter(Boolean).join('. ');
}
