/**
 * The words that say where a figure comes from and when: the routing network behind a distance, the speed behind laden days.
 * Pure text from the registry entry and the vessel class (no signal, no component, no import but types), so that a node test
 * loads it as it is: `web/scripts/provenance.test.mjs`.
 *
 * An entry that is not there is a registry that has not loaded yet: the text then says what it can and prints no year. An entry
 * that is there without a `released` date is a registry that lacks it: the text says `year not stated`, and the validator refuses
 * such a registry before it is published.
 */
import type { PageRef, PortRef, PortRole, Route, Source } from '../types';

/** The part of a registry entry that names an edition. */
export type Edition = Pick<Source, 'version' | 'released'>;

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

/** "2026-03-15" -> "15 March 2026"; anything that is not a day is returned as it is. */
export function longDate(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return m && Number(m[2]) >= 1 && Number(m[2]) <= 12 ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]} ${m[1]}` : iso;
}

/** The year of the release date of an edition ("2026-03-15" -> 2026), null when the entry has none or it is not an ISO day. */
export function editionYear(src: Pick<Source, 'released'> | null | undefined): number | null {
  const m = /^(\d{4})-\d{2}-\d{2}$/.exec(src?.released ?? '');
  return m ? Number(m[1]) : null;
}

/**
 * The routing edition as one phrase: `SeaRoute 1.6.0 · 2026`. With no entry (the registry has not loaded) `SeaRoute`; with an entry
 * and no date `SeaRoute 1.6.0 · year not stated`; with no version `SeaRoute · 2026`.
 */
export function editionText(src: Edition | null | undefined): string {
  if (!src) return 'SeaRoute';
  const y = editionYear(src);
  return `SeaRoute${src.version ? ` ${src.version}` : ''} · ${y ?? 'year not stated'}`;
}

/** The line under a list of distances that have no tile of their own: `Distances: Atlas estimate · SeaRoute 1.6.0 · 2026` (the lane table's note). */
export function distancesNote(src: Edition | null | undefined): string {
  return `Distances: Atlas estimate · ${editionText(src)}`;
}

/** The sub-line of a distance tile: `Atlas estimate · SeaRoute 1.6.0 · 2026`, with ` · main ports` where the lane has port options. */
export function routingSub(src: Edition | null | undefined, opts: { mainPorts?: boolean } = {}): string {
  return `Atlas estimate · ${editionText(src)}${opts.mainPorts ? ' · main ports' : ''}`;
}

/**
 * The tooltip of a distance tile. The date is the one the package's changelog gives for the version: the package states none for
 * the network itself, and the sentence says so.
 */
export function routingTitle(src: Edition | null | undefined, ports = 'the typical ports'): string {
  const what = `Sea route between ${ports} on the SeaRoute network`;
  const tail = 'Atlas estimate: schematic, not for navigation.';
  if (!src) return `${what}. ${tail}`;
  const date = src.released ? longDate(src.released) : null;
  const ed = `searoute${src.version ? ` ${src.version}` : ''}`;
  const dated = date ? `its changelog dates ${src.version ? 'this release' : 'the release'} ${date}; ` : '';
  return `${what} (${ed}; ${dated}the package states no date for the network itself). ${tail}`;
}

/** The sub-line of a laden-days tile: `at 12 kn · Atlas assumption · 2026`; the year is the one the class's speed was set (`speed.y`). */
export function ladenSub(kn: number | string, y: number | string | null | undefined): string {
  return `at ${kn} kn · Atlas assumption · ${y ?? 'year not stated'}`;
}

/**
 * The `distance_source` cell of the lane CSV: the network, the package version and the date of its changelog (both from the
 * registry entry), and what the atlas did to it. With no entry the cell still names the network and the estimate.
 */
export function distanceSourceCell(src: Edition | null | undefined): string {
  const version = src?.version ? `, searoute ${src.version}` : '';
  const date = src?.released ? ` (changelog of ${longDate(src.released)})` : '';
  return `SeaRoute network${version}${date}; Atlas estimate`;
}

/**
 * What the closing line of a route page without a Baltic definition prints after its source. The year, in this order: the customs
 * year the corridor's ports, class and distance were chosen from (`shareCommodity`), the last year of its history, the date the page
 * named by the line gives as its own (`pageDate`: a route whose source is one news item; never the date of an event its notes tell),
 * and, for a route of the atlas with none of them, the routing edition the distance rests on. A route never loses its line: with none
 * of these it has the source alone. With no registry entry (not loaded yet) the edition prints no year; an entry without a release
 * date says `year not stated`.
 *
 * `fmtDate` writes the ISO day of `pageDate` as the page writes dates (`3 Dec 2025`); the default leaves it as it is.
 */
export function routeLineYear(
  r: Pick<Route, 's' | 'pageDate' | 'shareCommodity' | 'history'>,
  edition: Edition | null | undefined,
  fmtDate: (iso: string) => string = (iso) => iso,
): { y?: number | string; n?: string } {
  if (r.shareCommodity?.y != null) return { y: r.shareCommodity.y };
  const last = r.history?.[r.history.length - 1];
  if (last) return { y: last.y };
  if (r.pageDate) return { y: fmtDate(r.pageDate) };
  if (r.s === 'atlas' && edition) {
    return { y: editionYear(edition) ?? 'year not stated', n: `distance on SeaRoute${edition.version ? ` ${edition.version}` : ''}` };
  }
  // an atlas route while the registry has not loaded: the line says where the distance comes from and no year yet
  return r.s === 'atlas' ? { n: 'distance on SeaRoute' } : {};
}

/**
 * `Port pages read in November 2026`, or `... in November and December 2026`, or null. The month is the one written into the lane file's header, or
 * the port's own (`read`) when its page was read in another; the line is printed only when at least one of the ports shown names a page (`s` set):
 * nothing was read for a lane whose two ports are not known. `fmtMonth` writes "2026-11" as the window writes months (`monthYear` of lib/infra.ts).
 */
export function portsReadLine(
  month: string | undefined,
  refs: ReadonlyArray<{ s?: string | null; read?: string } | null | undefined>,
  fmtMonth: (m: string) => string,
): string | null {
  const months = [...new Set(refs.flatMap((p) => (p?.s ? [p.read ?? month ?? ''] : [])))].filter((m) => /^\d{4}-(0[1-9]|1[0-2])$/.test(m)).sort();
  if (!months.length) return null;
  // the year is written once for the months of one year
  const words = months.map((m, i) => (months[i + 1]?.slice(0, 4) === m.slice(0, 4) ? fmtMonth(m).replace(/ \d{4}$/, '') : fmtMonth(m)));
  return `Port pages read in ${words.length > 1 ? `${words.slice(0, -1).join(', ')} and ${words[words.length - 1]}` : words[0]}`;
}

/**
 * What "Port not known" at one end of a lane or pair, or at both, means for its line and its distance: one sentence for the page, or null. `part`: another port of the
 * same end is known (the Pacific coast of a country whose Caribbean port no page names), and the sentence is about a part of the trade.
 */
export function unknownPortNote(load: boolean, discharge: boolean, part = false): string | null {
  if (!load && !discharge) return null;
  const trade = part ? 'a part of this trade' : 'this trade';
  const what = load && discharge ? `names the ports of ${trade}: its line starts and ends` : `names the ${load ? 'loading' : 'discharge'} port of ${trade}: its line ${load ? 'starts' : 'ends'}`;
  return `No page that the atlas has read ${what} at a point on the coast, and the distance is approximate.`;
}

/**
 * The record of a port for one end of a lane: its own page and basis in that role. A port used at both ends of the lanes of a file keeps one record
 * for each role where they differ (`as`); the record without a role is the weaker of the two.
 */
export function portAs<P extends Partial<PortRef>>(p: P | null | undefined, role: PortRole): P | null | undefined {
  const own = p?.as?.[role];
  return own ? { ...p!, url: undefined, read: undefined, ...own } : p;
}

/**
 * Where the "Port pages read" line goes: `transit` (directly under the "Sea via" sentence) when the only page named is a transit port's,
 * `ports` (under the load and discharge rows) otherwise, so that the line is never printed under rows that both say "Port not known"
 * while the page it dates is in the sentence above.
 */
export function portsReadPlace(
  ports: ReadonlyArray<{ s?: string | null } | null | undefined>,
  transits: ReadonlyArray<{ s?: string | null } | null | undefined>,
): 'transit' | 'ports' {
  return !ports.some((p) => !!p?.s) && transits.some((p) => !!p?.s) ? 'transit' : 'ports';
}

/** "2026-11" -> "November 2026"; anything that is not a month is returned as it is. */
function monthYear(ym: string): string {
  const m = /^(\d{4})-(\d{2})$/.exec(ym);
  return m && Number(m[2]) >= 1 && Number(m[2]) <= 12 ? `${MONTHS[Number(m[2]) - 1]} ${m[1]}` : ym;
}

/**
 * When a page named by a block of sentences is from, in the words the block prints: `2014` (a year the document carries),
 * `published 17 September 2014`, `updated 3 March 2026` (dates the page states) or `read November 2026` (a page that carries no
 * date: the month it was read). A ref with none of the four says `year not stated`; the validator refuses such a file. A ref
 * with several is read in that order: the validator refuses it too.
 */
export function pageDateText(p: Pick<PageRef, 'y' | 'published' | 'updated' | 'read'>): string {
  if (p.y != null) return String(p.y);
  if (p.published) return `published ${longDate(p.published)}`;
  if (p.updated) return `updated ${longDate(p.updated)}`;
  if (p.read) return `read ${monthYear(p.read)}`;
  return 'year not stated';
}

/**
 * The same date as one token for the citation (`data-srcs`): `2014`, `2014-09-17`, `2026-03-03`, `read 2026-11`. The citation keeps such a
 * token whole (lib/years.ts), where the words above would be cut to their year. A page that carries no date is cited with the word `read`
 * in front of the month, as the page's line says it ("read November 2026"): a bare `2026-11` would read as a version or an issue.
 */
export function pageDateToken(p: Pick<PageRef, 'y' | 'published' | 'updated' | 'read'>): string | null {
  if (p.y == null && !p.published && !p.updated && p.read) return `read ${p.read}`;
  const t = p.y != null ? p.y : p.published ?? p.updated;
  return t != null && t !== '' ? String(t) : null;
}

/**
 * The year printed with a figure of a vessel class (a size band, a typical size, a standard vessel). A record whose page carries no date
 * has `read` ("YYYY-MM", the month the atlas read the page) and prints `read 2026`: a reading year is never printed as the year of the
 * figure, so a record that also has `y` still prints the `read` form (the validator refuses such a record). A record with `y` prints the
 * year, one with neither or with a `read` that is not a month prints `year not stated`.
 */
export function figureYear(f: { y?: number | string | null; read?: string | null }): string {
  if (f.read) {
    const m = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(f.read);
    return m ? `read ${m[1]}` : 'year not stated';
  }
  return f.y != null && f.y !== '' ? String(f.y) : 'year not stated';
}
