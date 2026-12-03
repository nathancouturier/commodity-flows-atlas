/**
 * The base of "Index to 100": for each charted series the observation it is rebased on, the values it is divided by, and the sentence
 * that names the base dates. Pure (no import), so that a test loads it as it is (web/scripts/price-base.test.mjs); the drawer draws the
 * chart and prints the sentence. The date and index helpers it needs are here too, and lib/prices.ts exports them as before.
 */

/** First index with x >= t. */
export function lowerBound(x: number[], t: number): number {
  let lo = 0;
  let hi = x.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (x[mid] < t) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

/** Index of the first non-null observation, other than zero, with x >= t (-1 when none): a zero cannot be a base. */
export function firstAtOrAfter(s: { x: number[]; v: (number | null)[] }, t: number): number {
  for (let i = lowerBound(s.x, t); i < s.x.length; i++) if (s.v[i] != null && s.v[i] !== 0) return i;
  return -1;
}

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** An observation's date as the drawer writes it: "2026", "Mar 2008" or "14 Mar 2008". */
export function fmtObsDate(t: number, freq: 'D' | 'M' | 'A'): string {
  const d = new Date(t * 1000);
  const y = d.getUTCFullYear();
  if (freq === 'A') return String(y);
  return freq === 'M' ? `${MON[d.getUTCMonth()]} ${y}` : `${d.getUTCDate()} ${MON[d.getUTCMonth()]} ${y}`;
}

/** The part of a series the base needs. */
export interface BaseSeries {
  x: number[];
  v: (number | null)[];
  meta: { name: string; freq: 'D' | 'M' | 'A' };
}

/**
 * The base of each series: the index of its first observation at or after the start of the visible window `from` (seconds) that is not
 * missing and not zero; each series has its own, so a series that starts later is rebased where it starts. -1 for a series with no such
 * observation (it has no line in an indexed chart).
 */
export function baseIndexes(data: BaseSeries[], from: number): number[] {
  return data.map((d) => firstAtOrAfter(d, from));
}

/** The value each series is divided by (the base observation), null for a series with no base or one that is not rebased (`roles` other than 'index'). */
export function baseValues(data: BaseSeries[], bases: number[], roles: string[]): (number | null)[] {
  return data.map((d, i) => (bases[i] >= 0 && roles[i] === 'index' ? d.v[bases[i]]! : null));
}

/**
 * The dates the index is 100 at, as the tail of the drawer's sentence: one date when every rebased series starts on the same observation
 * time, else each with its series name; nothing when no series is rebased on an observation.
 */
export function baseNote(data: BaseSeries[], bases: number[], roles: string[]): string {
  const at = data.flatMap((d, i) => (roles[i] === 'index' && bases[i] >= 0 ? [{ name: d.meta.name, t: d.x[bases[i]], label: fmtObsDate(d.x[bases[i]], d.meta.freq) }] : []));
  if (!at.length) return '';
  return ` (${at.every((a) => a.t === at[0].t) ? at[0].label : at.map((a) => `${a.name} ${a.label}`).join(', ')})`;
}
