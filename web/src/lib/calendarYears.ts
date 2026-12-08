/** The "Calendar years" lines of a passage page: the last three full years, newest first, each with its transits and total Mt (PortWatch's, from `annual`)
 * and, when the file has `annual.vol`, a second line with the Mt by ship type. No import: scripts/calendar-years.test.mjs runs this file as it is. */

/** The one rule for the atlas's own tonnages on the passage page (estimates, cargo rows and the yearly volumes by ship type): three significant digits. */
const nf3 = new Intl.NumberFormat('en-US', { maximumSignificantDigits: 3 });
export const mt3 = (v: number): string => nf3.format(v);

export interface AnnualPortwatch {
  years: number[];
  transits: number[];
  mt: number[];
  vol?: { tanker: number[]; dry: number[]; container: number[]; other: number[]; total: number[] };
}

export interface CalendarYearLine {
  y: number;
  n: number;
  mt: number;
  /** "tankers A · dry bulk B · containers C · other D Mt"; absent when the file has no `annual.vol` (or a list that does not cover the year) */
  split?: string;
}

/** The ship types of the second line, in the order they are printed, with the key of `annual.vol` each reads. */
export const SPLIT_TYPES: [label: string, key: 'tanker' | 'dry' | 'container' | 'other'][] = [
  ['tankers', 'tanker'],
  ['dry bulk', 'dry'],
  ['containers', 'container'],
  ['other', 'other'],
];

export function calendarYearLines(annual: AnnualPortwatch | undefined, last = 3): CalendarYearLine[] {
  if (!annual) return [];
  const lines = annual.years.map((y, i): CalendarYearLine => {
    const v = annual.vol;
    const parts = v ? SPLIT_TYPES.map(([label, key]) => [label, v[key]?.[i]] as const) : [];
    const whole = parts.length === SPLIT_TYPES.length && parts.every(([, x]) => typeof x === 'number' && Number.isFinite(x));
    return {
      y,
      n: annual.transits[i],
      mt: annual.mt[i],
      ...(whole ? { split: `${parts.map(([label, x]) => `${label} ${mt3(x as number)}`).join(' · ')} Mt` } : {}),
    };
  });
  return lines.slice(-last).reverse();
}
