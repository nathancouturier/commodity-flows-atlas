/** The figures a study group's press release gives for the world (data/reference/metals.json, built from pipeline/commodities/cited_totals.json): which
 *  rows of a block are still shown, the word each carries, and the one computed row. No runtime import (`node --test` loads this file as it is) and no clock:
 *  `now` is an argument. Nothing here is stored in the browser. */

/** One cited figure: the value is the number the release prints (`t` is its text, "12.40"), `y` its period, `kind` what the publisher calls it. */
export interface CitedRow {
  id: string;
  label: string;
  v: number;
  t?: string;
  u: string;
  y: string;
  s: string;
  kind: string;
  n?: string;
}

/** A row computed from two rows of the same block: the first over the second, to `digits` significant digits. Arithmetic of two published figures, no estimate. */
export interface CitedRatio {
  label: string;
  of: [string, string];
  digits: number;
  n: string;
}

export interface CitedBlock {
  title: string;
  s: string;
  /** the day of the release (YYYY-MM-DD) */
  released: string;
  url: string;
  /** the block stops being shown this many days after `released` */
  maxAgeDays: number;
  note?: string;
  rows: CitedRow[];
  ratio?: CitedRatio;
}

export interface ReferenceFile {
  version: number;
  cited: Record<string, CitedBlock>;
}

const DAY = 86400000;
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

/** What each publisher sells, said beside the extracts (by registry id). */
const SOLD: Record<string, string> = {
  icsg: 'the Bulletin is sold',
  ilzsg: 'the Bulletin and Data Spreadsheet are sold by subscription',
};

/** The words of a kind, printed on every row so that a forecast is never read as production. Null for a kind the block does not draw. */
export function kindWord(kind: string): string | null {
  return kind === 'preliminary' ? 'preliminary' : kind === 'forecast' ? 'forecast' : null;
}

/** Whole days from the day of the release (UTC midnight) to `now`; negative before it. */
export function ageDays(released: string, now: Date): number {
  return Math.floor((now.getTime() - Date.parse(`${released}T00:00:00Z`)) / DAY);
}

/** "23 November 2026" for "2026-11-23". */
export function longDay(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
}

/** The value of the first row of `ratio.of` over the second, to `ratio.digits` significant digits; null when a row is missing or the divisor is not positive. */
export function ratioValue(rows: CitedRow[], ratio: CitedRatio): number | null {
  const [a, b] = ratio.of.map((id) => rows.find((r) => r.id === id));
  if (!a || !b || !Number.isFinite(a.v) || !Number.isFinite(b.v) || !(b.v > 0)) return null;
  return Number((a.v / b.v).toPrecision(ratio.digits));
}

/** The block as it is drawn at `now`: its rows while the release is no older than `maxAgeDays` (the block's own age applies to its rows), without a row whose
 *  kind has no word or whose figure is not finite; the ratio only when both rows it names are kept. Null when no row is left: nothing is drawn and nothing says so. */
export function citedRows(block: CitedBlock | null | undefined, now: Date): CitedBlock | null {
  if (!block || !Array.isArray(block.rows)) return null;
  if (!(ageDays(block.released, now) <= block.maxAgeDays)) return null;
  const rows = block.rows.filter((r) => kindWord(r.kind) !== null && Number.isFinite(r.v));
  if (!rows.length) return null;
  const { ratio, ...rest } = block;
  const kept = ratio && ratio.of.every((id) => rows.some((r) => r.id === id)) && ratioValue(rows, ratio) !== null ? { ratio } : {};
  return { ...rest, rows, ...kept };
}

/** The newest period of a set of rows: the one with the latest year ("Jan-Sep 2026" over "2025"), the first of equals. */
export function newestPeriod(rows: CitedRow[]): string {
  const year = (p: string) => Math.max(0, ...(p.match(/(?<!\d)(?:19|20)\d\d(?!\d)/g) ?? []).map(Number));
  return rows.reduce((best, r) => (year(r.y) > year(best) ? r.y : best), rows[0]?.y ?? '');
}

/** The kind words of the rows, once each ("preliminary", "forecast"). */
export function kindWords(rows: CitedRow[]): string[] {
  return [...new Set(rows.map((r) => kindWord(r.kind)).filter((w): w is string => w !== null))];
}

/** The `s`, `y` and `n` of the block's source line: the newest period, and the release with what the publisher sells. */
export function refSource(file: ReferenceFile | null | undefined, page: string): { s: string; y: string; n: string } | null {
  const b = file?.cited?.[page];
  if (!b || !b.rows?.length) return null;
  const sold = SOLD[b.s];
  return { s: b.s, y: newestPeriod(b.rows), n: `press release of ${longDay(b.released)}, extracts${sold ? ` (${sold})` : ''}` };
}
