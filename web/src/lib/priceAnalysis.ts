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
