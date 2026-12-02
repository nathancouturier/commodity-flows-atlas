/**
 * Which data files the page asks for as soon as its own script runs, by the state the address starts it in. Pure, with no import, so
 * a node test can read it: the names of the asset files arrive as a parameter (lib/firstView.ts holds the real ones and the test
 * compares them with the module that draws the layer). Paths are relative to data/.
 */

/** The part of the starting state that decides what the first view draws (read from the store once the address is applied). */
export type StartState = {
  family: string;
  commodity: string | null;
  selection: boolean;
  year: number | null;
  /** how many vessel classes the address filters on */
  vessels: number;
  /** a Route finder question in the address */
  finder: boolean;
  /** the price drawer open in the address */
  prices: boolean;
};

/** The files of the map's base and the route lines: every starting state draws them (the routes layer is on by default). */
export const MAP_FILES: readonly string[] = ['geo/countries.topo.json', 'geo/seas.json', 'freight/routes.geo.json'];

/**
 * The lanes of the default view in one file. It is written by the build (scripts/site-build.mjs) into the build folder, not under data/:
 * the dev server and a build that could not write it answer with an error, and the layer then asks for the full lane files.
 */
export const LANE_OVERVIEW_FILE = 'freight/lanes-overview.json';

/**
 * Whether a page opened from a link (a commodity, a selection, a year...) is also asked for the map's base at the start. A page opened
 * from a link asks for its own data once the catalogue is in, and the files asked for before it share the connection with it: the map's
 * base has to be shown to be received no later than 0.3 s after what it was without, in the measure of every starting address, at both
 * sizes (web/scripts/first-view.cjs; METHODOLOGY.md, "The first view"). Set from that measure; see the verdict kept with it.
 */
export const OTHER_STARTS_ASK = false;

/** The default view: all families, no commodity, nothing selected, no past year, no vessel filter, no finder question, no price drawer. */
export function isDefaultStart(s: StartState): boolean {
  return s.family === 'all' && s.commodity === null && !s.selection && s.year === null && s.vessels === 0 && !s.finder && !s.prices;
}

/**
 * The files to ask for at the start, in the order to ask. The default view draws the lanes of the overview file and every asset
 * file, so it asks for them all, after the map's base. Any other starting state draws something else (a commodity's lanes, a selected
 * route...): the lane and asset files are left to the layers, as they were, and the map's base is asked for only when that is safe.
 */
export function firstViewFiles(s: StartState, infra: readonly string[]): string[] {
  if (!isDefaultStart(s)) return OTHER_STARTS_ASK ? [...MAP_FILES] : [];
  return [...MAP_FILES, LANE_OVERVIEW_FILE, ...infra.map((t) => `infrastructure/${t}.geojson`)];
}
