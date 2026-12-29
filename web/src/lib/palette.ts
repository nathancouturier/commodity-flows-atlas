/**
 * Every colour that carries a meaning in the code, typed once (the Nautical style). Values and functions of values, no value
 * import (a type import at most), so that a node test runs the file as it is. `styles/tokens.css` holds the same hues, inks,
 * surfaces and accent as custom properties (CSS cannot import TypeScript); scripts/palette.test.mjs compares them, and fails
 * when a hue of this file is typed again in another source file.
 */
import type { Family, FreightEvent, Segment } from '../types';
import type { StatusClass } from './infra';

/** The named hues of the codes. The names are conveniences; each hue says where it is used. */
export const HUES = {
  /** Ochre: Energy family, Tankers, market events, price series, the estimate ribbon */
  amber: '#ad6702',
  /** Blue: Metals family, Dry bulk, weather events, price series */
  lavender: '#3d5cc4',
  /** Green: Softs family, infrastructure events, price series */
  green: '#0d8a49',
  /** Teal-blue: Freight family, canal events, price series, the History bar's default; no longer the accent (`UI.accent`) */
  cyan: '#01859c',
  /** Container, policy events, price series */
  violet: '#7c4dcc',
  /** Chokepoint, conflict events */
  red: '#d43a5a',
  /** Alert, accident events */
  orange: '#c4501f',
  /** Gas carriers */
  teal: '#01877c',
  /** The "Other" series of the port and passage charts; no longer the axis colour */
  grey: '#53534d',
  /** `--positive` of tokens.css; no code of the map uses it */
  mint: '#1e8951',
} as const;

/** Flow and chip colour of each family (tokens.css: `--energy`, `--metals`, `--softs`, `--freight`). */
export const FAMILY_COLOR: Record<Family, string> = {
  energy: HUES.amber,
  metals: HUES.lavender,
  softs: HUES.green,
  freight: HUES.cyan,
};

/** Route line colours by vessel segment (freight layer). */
export const SEGMENT_COLOR: Record<Segment, string> = {
  dry: HUES.lavender,
  tanker: HUES.amber,
  gas: HUES.teal,
  container: HUES.violet,
};

/*
 * Dash patterns of the lines of the map, as MapLibre takes them: lengths in multiples of the line width, alternating
 * drawn and empty, so a rule on ratios holds at every width. A dash already means "overland, alternative or not operating"
 * (ALT_DASH, PIPELINE_DASH and the legend's overland swatch); the patterns of the vessel classes must not be read as any
 * of them, which `dashDistinct` checks and scripts/palette.test.mjs tests.
 */
/** Alternative routings of a selected route, the mixed lanes and the overland arcs. */
export const ALT_DASH: number[] = [2, 2];
/** Pipelines that are not operating. */
export const PIPELINE_DASH: number[] = [2.5, 2];

/**
 * The line of a freight route by vessel segment, which tells it from a lane of the same colour (Tankers and the Energy
 * lanes are one ochre, Dry bulk and the Metals lanes one blue). Dry bulk long dashes, Tankers dash and dot, Gas
 * carriers dots, Container short dashes far apart. An Atlas convention: a route drawn solid is a route of an unknown
 * class or the selected one. Container's is not the first thought, `[3, 2.5]`: it cannot be told from ALT_DASH.
 */
export const ROUTE_DASH: Record<Segment, number[]> = {
  dry: [6, 3],
  tanker: [6, 2, 1, 2],
  gas: [1, 2.2],
  container: [3, 6],
};

/** Every dash pattern the map draws, each with its name. A pattern typed anywhere else makes the palette test fail. */
export const DASH_VOCABULARY: { name: string; dash: number[] }[] = [
  { name: 'Alternative routing, mixed lane, overland arc', dash: ALT_DASH },
  { name: 'Pipeline not operating', dash: PIPELINE_DASH },
  { name: 'Dry bulk route', dash: ROUTE_DASH.dry },
  { name: 'Tankers route', dash: ROUTE_DASH.tanker },
  { name: 'Gas carriers route', dash: ROUTE_DASH.gas },
  { name: 'Container route', dash: ROUTE_DASH.container },
];

/** The Atlas's rule of distinct dash patterns, written once; two patterns are told apart when the counts of their elements differ, or: a difference of the dash share (drawn length over the period) of at least this. */
export const DASH_SHARE_GAP = 0.15;
/** A longer period at least this many times the shorter one. */
export const DASH_PERIOD_RATIO = 1.5;
/** The most of its length a dashed pattern may draw: more than this and the gaps are too short to see. */
export const DASH_MAX_SHARE = 0.85;

/** Whether a pattern has a gap: an even number of elements, each above 0, and at most DASH_MAX_SHARE of the length drawn. `[6, 0]` is a solid line. */
export function isDashed(a: number[]): boolean {
  if (a.length === 0 || a.length % 2 || !a.every((n) => Number.isFinite(n) && n > 0)) return false;
  const drawn = a.reduce((x, y, i) => (i % 2 ? x : x + y), 0);
  return drawn / a.reduce((x, y) => x + y, 0) <= DASH_MAX_SHARE;
}

function dashShape(a: number[]): { count: number; period: number; share: number } {
  const e = a.length % 2 ? [...a, ...a] : a; // an odd list is read twice, as the renderer does
  const period = e.reduce((x, y) => x + y, 0);
  const drawn = e.reduce((x, y, i) => (i % 2 ? x : x + y), 0);
  return { count: e.length, period, share: drawn / period };
}

/** Whether two dash patterns are told apart by the Atlas's rule (the same count of elements, then the shares, then the periods). */
export function dashDistinct(a: number[], b: number[]): boolean {
  const A = dashShape(a);
  const B = dashShape(b);
  if (A.count !== B.count) return true;
  if (Math.abs(A.share - B.share) >= DASH_SHARE_GAP - 1e-9) return true;
  return Math.max(A.period, B.period) / Math.min(A.period, B.period) >= DASH_PERIOD_RATIO - 1e-9;
}

/** Rings and badges of the assets whose status is not "operating". */
export const STATUS_COLOR: Record<Exclude<StatusClass, 'ok'>, string> = {
  damaged: '#d12e44',
  idle: '#9e6f01',
  construction: '#6a798d', // a slate; planned is the same slate, the ring (dashed, dotted) tells them apart
  planned: '#6a798d',
  closed: '#6e6e72',
};

/**
 * What the map draws over the base 28x28 icon of an asset whose status is not "operating": a ring, and for three of the
 * statuses a round badge at the top right ("!" damaged, two bars idle, a cross closed). Under construction is a dashed ring
 * and planned a dotted one. The strings are inserted before the closing `</svg>` of the icon; the legend draws the same
 * strings by `statusRingSvg`, so that the two cannot drift apart. The badge ink is white: the badge is a status colour with a white outline and a white glyph.
 */
export function statusDecoration(st: StatusClass): string {
  if (st === 'ok') return '';
  const c = STATUS_COLOR[st];
  const ink = BADGE_INK;
  if (st === 'planned') return `<circle cx="14" cy="14" r="12.9" fill="none" stroke="${c}" stroke-width="2.2" stroke-dasharray="0.1 3.2" stroke-linecap="round"/>`;
  if (st === 'construction') return `<circle cx="14" cy="14" r="12.9" fill="none" stroke="${c}" stroke-width="2.2" stroke-dasharray="3 2.4"/>`;
  if (st === 'closed')
    return (
      `<circle cx="14" cy="14" r="12.9" fill="none" stroke="${c}" stroke-width="1.6"/>` +
      `<circle cx="23" cy="5" r="4.6" fill="${c}" stroke="${ink}" stroke-width="1"/>` +
      `<path d="M21.2 3.2l3.6 3.6M24.8 3.2l-3.6 3.6" stroke="${ink}" stroke-width="1.4" stroke-linecap="round"/>`
    );
  const ring = `<circle cx="14" cy="14" r="12.9" fill="none" stroke="${c}" stroke-width="${st === 'damaged' ? 2.4 : 1.8}"/>`;
  const badge =
    `<circle cx="23" cy="5" r="4.6" fill="${c}" stroke="${ink}" stroke-width="1"/>` +
    (st === 'damaged'
      ? `<path d="M23 2.6v3M23 7.1v.3" stroke="${ink}" stroke-width="1.5" stroke-linecap="round"/>`
      : `<path d="M21.7 3.2v3.6M24.3 3.2v3.6" stroke="${ink}" stroke-width="1.4" stroke-linecap="round"/>`);
  return ring + badge;
}

/** The ring and badge of a status on their own, as a small standalone image (the legend's key). */
export function statusRingSvg(st: StatusClass, opts: { size: number }): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28" width="${opts.size}" height="${opts.size}" aria-hidden="true">${statusDecoration(st)}</svg>`;
}

/** Pipeline lines by what they carry. */
export const PIPELINE_COLOR = {
  crude: '#6e4200',
  products: '#a16e03',
  gas: '#038779',
};

/** The seven kinds of freight event: ribbons, ticks and dots of the event pages, the History bar and the price drawer. */
export const EVENT_COLOR: Record<FreightEvent['kind'], string> = {
  conflict: HUES.red,
  canal: HUES.cyan,
  weather: HUES.lavender,
  policy: HUES.violet,
  accident: HUES.orange,
  market: HUES.amber,
  infrastructure: HUES.green,
};

/** Ship-type series of the port and passage charts. */
export const PW_COLORS: Record<'tanker' | 'dry' | 'container' | 'other', string> = { tanker: HUES.amber, dry: HUES.lavender, container: HUES.violet, other: HUES.grey };

/**
 * The stroke pattern, in px, of the one ship-type series that is dashed: Container, whose violet and the blue of
 * Dry bulk are one colour to a deuteranope. The other three series are solid.
 */
export const PW_DASH: { container: number[] } = { container: [6, 4] };

/**
 * The stroke pattern, in px, of the average line of a price chart: dashed, in the colour of its series. Kept out of the map's
 * DASH_VOCABULARY: it is drawn on a chart, never beside a route or a pipeline.
 */
export const AVERAGE_DASH: number[] = [4, 3];

/** Colours the price drawer gives its series, in the order it takes them (at most three at a time). */
export const PRICE_PALETTE: string[] = [HUES.cyan, HUES.amber, HUES.violet, HUES.green, HUES.lavender];

/** The line of a flow with no family (lanes, overland arcs) and the ribbon of a flagged year that is not an estimate. */
export const NEUTRAL_LINE = '#5c7088';

/** The surfaces of the drawn map. */
export const C = {
  ocean: '#c9dbe6',
  land: '#f6efdf',
  landHover: '#efe4cb',
  landSelected: '#e6d5ae',
  border: '#4a5f80',
  coast: '#2b4068', // drawn by no layer: the coast and the borders are one line (`border`)
  graticule: 'rgba(20, 38, 74, 0.13)',
};

/** The surfaces and inks that drawn code needs (cursor point, casing, disc, selected border, chart text, names). Compared with `--panel-solid`, `--panel-raised`, `--navy`, `--accent`, `--ink-1`, `--ink-2`. */
export const UI = { panel: '#fdfbf5', white: '#ffffff', navy: '#14264a', accent: '#0f6b7a', ink1: '#2b3d62', ink2: '#4a5b7c' } as const;

/** The fill of the opened asset's halo: the accent at 16 percent. */
export const ACCENT_FILL = 'rgba(15, 107, 122, 0.16)';

/** The text variant of each hue: 4.5:1 on the panel, on white, on its own 12 percent tint and on the hover fill. A family colour set as TEXT takes its ink. */
export const INK = {
  energy: '#985a02',
  metals: '#3d5cc4',
  softs: '#01793e',
  freight: '#017387',
  chokepoint: '#c4294e',
  alert: '#b54209',
  positive: '#027943',
  violet: '#7b4ccb',
  teal: '#04766c',
  grey: '#53534d',
} as const;

/** The ink of a LINE colour of this module. An unknown colour (a CSS `var(...)` string, say) is returned unchanged. */
const INK_OF: Record<string, string> = {
  [HUES.amber]: INK.energy,
  [HUES.lavender]: INK.metals,
  [HUES.green]: INK.softs,
  [HUES.cyan]: INK.freight,
  [HUES.red]: INK.chokepoint,
  [HUES.orange]: INK.alert,
  [HUES.mint]: INK.positive,
  [HUES.violet]: INK.violet,
  [HUES.teal]: INK.teal,
  [HUES.grey]: INK.grey,
  [NEUTRAL_LINE]: NEUTRAL_LINE,
};
export function inkOf(colour: string): string {
  return INK_OF[colour.toLowerCase()] ?? colour;
}

/** Ring and glyph colours on the navy disc of an asset marker and on a pressed (navy) chip: 4.5:1 or more on `UI.navy`. For the navy only. */
export const ON_NAVY = {
  energy: '#ffb547',
  metals: '#9db7ff',
  softs: '#7ee0a1',
  freight: '#3ee6ff',
  violet: '#c7a3ff',
  teal: '#7ef0d8',
  chokepoint: '#ff8fa3',
  alert: '#ff9b78',
  neutral: '#c8d4e2',
  off: '#9aa6bd',
} as const;

const ON_NAVY_OF: Record<string, string> = {
  [HUES.amber]: ON_NAVY.energy,
  [HUES.lavender]: ON_NAVY.metals,
  [HUES.green]: ON_NAVY.softs,
  [HUES.cyan]: ON_NAVY.freight,
  [HUES.red]: ON_NAVY.chokepoint,
  [HUES.orange]: ON_NAVY.alert,
  [HUES.violet]: ON_NAVY.violet,
  [HUES.teal]: ON_NAVY.teal,
};
/** The ON_NAVY colour of a LINE colour of this module; the mint, the greys and an unknown colour give `ON_NAVY.neutral`. */
export function onNavyOf(colour: string): string {
  return ON_NAVY_OF[colour.toLowerCase()] ?? ON_NAVY.neutral;
}

/** The ink of the badge of a status ring (outline and glyph), on the status fill. */
export const BADGE_INK = '#ffffff';

/** The mark of the brand (lib/brandMark.ts draws it): the legs and the head of the dividers, the arc between the legs and the pin of the hinge. `public/404.html` copies them. Not data colours. */
export const BRAND = { leg: '#14264a', arc: '#0a8fa8', pin: '#f0a53a' } as const;
/** The same mark on a ground of `UI.navy`, for the icon of a home screen: cream legs, a lighter arc, the same pin. */
export const BRAND_ON_NAVY = { leg: '#fdfbf5', arc: '#4cc3d9', pin: '#f0a53a' } as const;

/** The share of navy in a bead: a bead is its line's colour darkened by this much. */
export const BEAD_MIX = 0.6;

const BEADS = new Map<string, string>();
/** The colour of a particle on a line of this colour: `BEAD_MIX` of `UI.navy` over it, in sRGB, `#rrggbb`. Memoised: the draw loop asks once per path per frame. */
export function beadOf(colour: string): string {
  const hit = BEADS.get(colour);
  if (hit) return hit;
  const ch = (h: string, i: number) => parseInt(h.slice(i, i + 2), 16);
  const out =
    '#' +
    [1, 3, 5]
      .map((i) =>
        Math.round(ch(UI.navy, i) * BEAD_MIX + ch(colour, i) * (1 - BEAD_MIX))
          .toString(16)
          .padStart(2, '0'),
      )
      .join('');
  BEADS.set(colour, out);
  return out;
}
