/**
 * The 12-month average of the price drawer: one definition that reads the same on a monthly and on a daily series. Pure (types only
 * are imported), so that a test loads it as it is (web/scripts/price-analysis.test.mjs). The drawer draws the result as a dashed line.
 */
import type { LoadedSeries } from './prices';

/** Monthly series: the months in the window. */
export const AVG_MONTHS = 12;
/** Daily series: the days in the window (a quote dated after `x - AVG_DAYS` days and up to `x`). */
export const AVG_DAYS = 365;
/** Daily series: the fewest quotes a window may hold for its mean to be drawn (about 80% of the trading days of a year). */
export const AVG_MIN_QUOTES = 200;

const DAY_S = 86400;

/** What the line and its switch are called. */
export const AVG_LABEL = `${AVG_MONTHS}-month average`;
/** The definition, in the words the drawer's switch and its "What the price measures" block use. */
export const AVG_DEFINITION = `mean of the last ${AVG_MONTHS} monthly values (daily series: of the quotes of the last ${AVG_DAYS} days, where there are at least ${AVG_MIN_QUOTES})`;
/** What a series with no average is: a statement, shown as the switch's title when every charted series is annual. */
export const AVG_NOT_ANNUAL = 'Not for annual series';

const monthOf = (t: number): number => {
  const d = new Date(t * 1000);
  return d.getUTCFullYear() * 12 + d.getUTCMonth();
};

/**
 * The average at every point of a series, null where it has none.
 * Monthly: the mean of the 12 values of the 12 consecutive calendar months ending at the point's month (a trailing window; a month
 * the series does not carry, or carries without a value, is a hole), so the first 11 months and every month whose window has a hole
 * have none. Nothing is interpolated.
 * Daily: the mean of the quotes dated after `x - 365 days` and up to `x`, at a day that has a quote; none when the window holds fewer
 * than 200 quotes.
 * Annual: null (the series is not offered an average).
 */
export function movingAverage12(x: number[], v: (number | null)[], freq: 'D' | 'M' | 'A'): (number | null)[] | null {
  if (freq === 'A') return null;
  const out: (number | null)[] = new Array(x.length).fill(null);
  if (freq === 'M') {
    // run = how many consecutive calendar months, ending at i, carry a value
    let run = 0;
    for (let i = 0; i < x.length; i++) {
      if (v[i] == null) {
        run = 0;
        continue;
      }
      run = i > 0 && v[i - 1] != null && monthOf(x[i]) === monthOf(x[i - 1]) + 1 ? run + 1 : 1;
      if (run < AVG_MONTHS) continue;
      let sum = 0;
      for (let k = i - AVG_MONTHS + 1; k <= i; k++) sum += v[k]!;
      out[i] = sum / AVG_MONTHS;
    }
    return out;
  }
  // daily: two pointers over the window (x[i] - 365 days, x[i]], the quotes counted as they enter and leave it
  let lo = 0;
  let n = 0;
  let sum = 0;
  for (let i = 0; i < x.length; i++) {
    if (v[i] != null) {
      n++;
      sum += v[i]!;
    }
    while (x[lo] <= x[i] - AVG_DAYS * DAY_S) {
      if (v[lo] != null) {
        n--;
        sum -= v[lo]!;
      }
      lo++;
    }
    if (v[i] != null && n >= AVG_MIN_QUOTES) out[i] = sum / n;
  }
  return out;
}

/**
 * The stretches of a monthly series over which its line is not drawn, as the chart takes them ([last point before, first point after], in
 * seconds): every month, or run of months, that has no value between two observations. A month the source gives no quotation for is
 * not a value and nothing is interpolated over it (a daily series has the same rule over more than a week, GAP_DAYS in lib/prices.ts).
 * The months are stamped on the first of the month: two consecutive ones are at most 31 days apart.
 */
export function monthGapsOf(x: number[], v: (number | null)[]): [number, number][] {
  const out: [number, number][] = [];
  let prev = -1;
  for (let i = 0; i < x.length; i++) {
    if (v[i] == null) continue;
    if (prev >= 0 && x[i] - x[prev] > 31 * DAY_S) out.push([x[prev], x[i]]);
    prev = i;
  }
  return out;
}

/**
 * The stretches over which the average's line is not drawn, as the chart takes them ([last point before, first point after], in
 * seconds): the stretches of the series itself (`base`: a daily series' own gaps) and every run of points between two averages that
 * has none, so that the line stops at a hole and is never joined across it. Sorted, overlaps merged.
 */
export function averageGaps(x: number[], avg: (number | null)[], base: [number, number][] = []): [number, number][] {
  const list = base.map((g) => [g[0], g[1]] as [number, number]);
  let prev = -1;
  for (let i = 0; i < x.length; i++) {
    if (avg[i] == null) continue;
    if (prev >= 0 && i > prev + 1) list.push([x[prev], x[i]]);
    prev = i;
  }
  list.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out: [number, number][] = [];
  for (const g of list) {
    const last = out[out.length - 1];
    if (last && g[0] < last[1]) last[1] = Math.max(last[1], g[1]);
    else out.push(g);
  }
  return out;
}

/** The id of the virtual series that holds an average (the readout and the chart name it; nothing else lists it). */
export const AVG_SUFFIX = ':avg12';

/**
 * The average of a series as a series of its own: the same timestamps, the same meta (so that its values print with the series'
 * decimals and its conversion), a name that says what it is. Null for an annual series and for a series with no value to average.
 */
export function averageOf(d: LoadedSeries): LoadedSeries | null {
  const avg = movingAverage12(d.x, d.v, d.meta.freq);
  if (!avg || !avg.some((a) => a != null)) return null;
  return {
    meta: { ...d.meta, id: d.meta.id + AVG_SUFFIX, name: `${d.meta.name}, ${AVG_LABEL}` },
    x: d.x,
    v: avg,
    gaps: averageGaps(d.x, avg, d.gaps),
  };
}

// ---------------------------------------------------------------- the seasonal pattern

/** A calendar month needs this many values (one a year) for its index to be drawn. */
export const SEASON_MIN_YEARS = 3;
/** A daily series is reduced to the means of the months that hold at least this many quotes; the other months are holes. */
export const SEASON_MIN_QUOTES = 10;
/** The ratio is made against the 2 x 12-month centred average: six months on each side of the month. */
const SEASON_SIDE = 6;
/** What the fold is called, and what it says of a series it cannot give a pattern for. */
export const SEASON_LABEL = 'Seasonal pattern';
export const SEASON_FEW = `Fewer than ${SEASON_MIN_YEARS} years in view`;
export const SEASON_NOT_ANNUAL = AVG_NOT_ANNUAL;
/** A deviation from a trend or an average (the drawer's `isDeviation`) crosses zero: a ratio to its level has no meaning. */
export const SEASON_NOT_DEVIATION = 'Not for a deviation from a trend or an average, which crosses zero';
/** A month in view, or within the six months on each side that the ratio reads, is at or below zero: the index would rest on the months above it only. */
export const SEASON_ZERO = 'A monthly value in view or within six months of it is at or below zero';
/** The window is long enough, but a calendar month has fewer usable months than the pattern needs. */
export const SEASON_GAPS = `A calendar month has fewer than ${SEASON_MIN_YEARS} usable values in view`;
/** The words of the caption's definition, written once for the fold and the text under it. */
export const SEASON_MEASURE = "index of each month against the year's level (100 = no seasonal effect)";

export interface SeasonalPattern {
  /** the index of each calendar month, January first, scaled to a mean of 100 */
  index: number[];
  /** the number of distinct calendar years that contributed a month */
  years: number;
  /** the first and the last of those years */
  first: number;
  last: number;
}

/** Why a series has no pattern over a window: the key of what the fold says. */
export type SeasonalNone = 'annual' | 'short' | 'zero' | 'gaps';
/** What the fold prints for each reason (statements; a deviation series is told by the drawer, which knows the unit). */
export const SEASON_NONE: Record<SeasonalNone, string> = {
  annual: SEASON_NOT_ANNUAL,
  short: SEASON_FEW,
  zero: SEASON_ZERO,
  gaps: SEASON_GAPS,
};
export type SeasonalReading = { pattern: SeasonalPattern; none?: undefined } | { pattern: null; none: SeasonalNone };

/**
 * The seasonal pattern of a monthly or daily series over a window, or null (`seasonalReading` says why).
 * A daily series is first reduced to monthly means over the months with at least 10 quotes. For each month t whose first day lies in
 * the window `win` (seconds), the ratio to the centred 2 x 12-month average is r(t) = 100 v(t) / C(t), with
 * C(t) = (v(t-6) / 2 + v(t-5) + ... + v(t+5) + v(t+6) / 2) / 12 read from the series' own months, which may lie outside the window.
 * A month is left out when one of those 13 values is missing, or when its calendar year is one of `annualRuns` (years of twelve
 * identical monthly values). The index of a calendar month is the mean of its ratios; the twelve are then multiplied by 100 over
 * their own mean. The method assumes the seasonal effect is stable over the window.
 * There is no pattern for an annual series ('annual'); for a window whose first days of a month number fewer than 36, which is shorter
 * than three years ('short'); when a monthly value (the mean of a daily series' month) in the window or in the six months on each
 * side of it is at or below zero ('zero': the ratio has no meaning there, and leaving those months out would leave an index that rests
 * on the months above zero only); and when a calendar month has fewer than three usable months ('gaps').
 */
export function seasonalReading(
  x: number[],
  v: (number | null)[],
  freq: 'D' | 'M' | 'A',
  annualRuns: [number, number][] | undefined,
  win: { min: number; max: number },
): SeasonalReading {
  if (freq === 'A') return { pattern: null, none: 'annual' };
  // the first day of a month lies in the window when it is not before win.min and not after win.max (a second's margin)
  const first0 = monthOf(win.min - 1);
  const first = Date.UTC(Math.floor(first0 / 12), first0 % 12, 1) / 1000 < win.min - 1 ? first0 + 1 : first0;
  const last = monthOf(win.max + 1);
  if (last - first + 1 < 12 * SEASON_MIN_YEARS) return { pattern: null, none: 'short' };
  // the monthly values, by month number (year * 12 + month)
  const sum = new Map<number, number>();
  const count = new Map<number, number>();
  for (let i = 0; i < x.length; i++) {
    const q = v[i];
    if (q == null) continue;
    const k = monthOf(x[i]);
    sum.set(k, (sum.get(k) ?? 0) + q);
    count.set(k, (count.get(k) ?? 0) + 1);
  }
  const mv = new Map<number, number>();
  for (const [k, s] of sum) {
    const n = count.get(k)!;
    if (freq === 'D' && n < SEASON_MIN_QUOTES) continue;
    mv.set(k, s / n);
  }
  for (let k = first - SEASON_SIDE; k <= last + SEASON_SIDE; k++) if (!((mv.get(k) ?? 1) > 0)) return { pattern: null, none: 'zero' };
  const ratios: number[][] = Array.from({ length: 12 }, () => []);
  const years = new Set<number>();
  for (const t of mv.keys()) {
    if (t < first || t > last) continue;
    const year = Math.floor(t / 12);
    if (annualRuns?.some((r) => year >= r[0] && year <= r[1])) continue;
    let c = 0;
    let whole = true;
    for (let k = -SEASON_SIDE; k <= SEASON_SIDE; k++) {
      const q = mv.get(t + k);
      if (q == null) {
        whole = false;
        break;
      }
      c += k === -SEASON_SIDE || k === SEASON_SIDE ? q / 2 : q;
    }
    if (!whole) continue;
    ratios[t % 12].push((100 * mv.get(t)!) / (c / 12));
    years.add(year);
  }
  if (ratios.some((r) => r.length < SEASON_MIN_YEARS)) return { pattern: null, none: 'gaps' };
  const raw = ratios.map(mean);
  const scale = 100 / mean(raw);
  const ys = [...years];
  return { pattern: { index: raw.map((q) => q * scale), years: years.size, first: Math.min(...ys), last: Math.max(...ys) } };
}

/** The pattern, or null where `seasonalReading` gives none. */
export function seasonalPattern(
  x: number[],
  v: (number | null)[],
  freq: 'D' | 'M' | 'A',
  annualRuns: [number, number][] | undefined,
  win: { min: number; max: number },
): SeasonalPattern | null {
  return seasonalReading(x, v, freq, annualRuns, win).pattern;
}

const mean = (a: number[]): number => a.reduce((s, q) => s + q, 0) / a.length;

// ---------------------------------------------------------------- the volatility of the window

/** The fewest log returns a window may hold for its volatility to be given. */
export const VOL_MIN_RETURNS = 12;
/** The periods of a year the returns are annualised with: 12 months, and 252 trading days (an Atlas convention). */
export const VOL_MONTHLY_PERIODS = 12;
export const VOL_DAILY_PERIODS = 252;
/** A daily return is not made across more days than the chart joins (GAP_DAYS in lib/prices.ts): the stretch is a break, not a long return. */
export const VOL_MAX_GAP_DAYS = 7;
/** What the tile is called, what it counts in, and what it says when it has no figure (statements, never an instruction). */
export const VOL_LABEL = 'Volatility';
export const VOL_UNIT = 'a year';
export const VOL_NOTE_FEW = `fewer than ${VOL_MIN_RETURNS} returns`;
export const VOL_NOTE_NONE = 'not for this series';
export const VOL_NOTE_ZERO = 'a price in view is at or below zero';
/** The tile's title: the definition in one sentence. */
export const VOL_TITLE = `Standard deviation of the log returns between consecutive observations in the visible window, annualised (${VOL_MONTHLY_PERIODS} monthly or ${VOL_DAILY_PERIODS} daily periods a year)`;

export interface Volatility {
  /** percent a year */
  value: number;
  /** the number of log returns used */
  n: number;
  /** seconds of the first and of the last observation used */
  first: number;
  last: number;
}

/**
 * The volatility of a series over the window `win` (seconds), or null.
 * The log returns ln(v(t) / v(t-1)) are taken between consecutive observations that both lie in the window: a null value breaks the
 * chain, so does a month the series does not carry (monthly) or a stretch of more than 7 days without a quote (daily); nothing is
 * filled in. The volatility is the sample standard deviation (n - 1) of those returns times the square root of 12 (monthly) or
 * of 252 (daily), times 100. Null for an annual series, for a window that holds a value at or below zero (a log return of it does not
 * exist) and for fewer than 12 returns.
 */
export function volatility(x: number[], v: (number | null)[], freq: 'D' | 'M' | 'A', win: { min: number; max: number }): Volatility | null {
  if (freq === 'A') return null;
  const lo = win.min - 1;
  const hi = win.max + 1;
  const r: number[] = [];
  let first: number | null = null;
  let last = 0;
  for (let i = 0; i < x.length; i++) {
    if (x[i] < lo) continue;
    if (x[i] > hi) break;
    const q = v[i];
    if (q == null) continue;
    if (!(q > 0)) return null;
    if (i === 0 || x[i - 1] < lo) continue;
    const p = v[i - 1];
    if (p == null) continue;
    const joined = freq === 'M' ? monthOf(x[i]) === monthOf(x[i - 1]) + 1 : x[i] - x[i - 1] <= VOL_MAX_GAP_DAYS * DAY_S;
    if (!joined || !(p > 0)) continue;
    first ??= x[i - 1];
    last = x[i];
    r.push(Math.log(q / p));
  }
  if (r.length < VOL_MIN_RETURNS) return null;
  const m = mean(r);
  const sd = Math.sqrt(r.reduce((s, q) => s + (q - m) * (q - m), 0) / (r.length - 1));
  return { value: 100 * sd * Math.sqrt(freq === 'M' ? VOL_MONTHLY_PERIODS : VOL_DAILY_PERIODS), n: r.length, first: first!, last };
}

/**
 * What the tile shows for a series over the window: the volatility, and where it has none, the statement that says why. A deviation
 * (it crosses zero) is told by the caller, which knows the series' unit.
 */
export function volatilityOf(d: LoadedSeries, win: { min: number; max: number }, deviation: boolean): { vol: Volatility | null; note: string } {
  if (deviation || d.meta.freq === 'A') return { vol: null, note: VOL_NOTE_NONE };
  const vol = volatility(d.x, d.v, d.meta.freq, win);
  if (vol) return { vol, note: '' };
  const lo = win.min - 1;
  const hi = win.max + 1;
  const zero = d.x.some((t, i) => t >= lo && t <= hi && d.v[i] != null && !(d.v[i]! > 0));
  return { vol: null, note: zero ? VOL_NOTE_ZERO : VOL_NOTE_FEW };
}

/** The figure of the tile: the nearest percent, and one decimal below 10 percent ("23%", "8.4%"). */
export function fmtVolatility(value: number): string {
  const r = Math.round(value * 10) / 10;
  return r < 10 ? `${r.toFixed(1)}%` : `${Math.round(value).toLocaleString('en-US')}%`;
}
