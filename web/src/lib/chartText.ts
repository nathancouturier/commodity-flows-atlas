/**
 * What a chart says in words: one paragraph computed from the series the chart draws, over the window it shows, and from
 * nothing else. The number and date formats are the chart's own, passed in, so that the words and the readout of the chart
 * cannot disagree. No import at all: scripts/chart-text.test.mjs runs this file as it is, against every series file.
 */
export interface TextSeries {
  label: string;
  values: (number | null)[];
}

export interface TextInput {
  /** unix seconds, one per point */
  x: number[];
  series: TextSeries[];
  /** the first and last point described (inclusive indexes into `x`): the window the chart shows; default all */
  from?: number;
  to?: number;
  /** the series stack: the summary speaks of their total, with the last values of the parts */
  total?: boolean;
  /** per point of `x`: the value is an Atlas estimate */
  est?: boolean[];
  unit?: string;
  /** written before every date of the sentence ("week of ") */
  datePrefix?: string;
  /** per point of `x`: what a table says of that point (a year flagged as an estimate, a year with no figure); the table has a Note column only when a point has one */
  notes?: (string | undefined)[];
  /** the header of a table's first column (default "Date") */
  head?: string;
  /** a value of series `i`'s point, as the readout writes it */
  num: (v: number, i: number) => string;
  /** a total, as the readout writes it */
  numTotal: (v: number) => string;
  date: (t: number) => string;
}

export interface At {
  i: number;
  v: number;
}

export interface Facts {
  n: number;
  first?: At;
  last?: At;
  low?: At;
  high?: At;
}

const has = (v: number | null | undefined): v is number => v != null && !Number.isNaN(v);

/** The total of the series at each point; null where no series has a value (a total is never read as zero). */
export function sumSeries(series: TextSeries[]): (number | null)[] {
  const n = Math.max(0, ...series.map((s) => s.values.length));
  return Array.from({ length: n }, (_, i) => {
    let t = 0;
    let any = false;
    for (const s of series) {
      const v = s.values[i];
      if (has(v)) {
        t += v;
        any = true;
      }
    }
    return any ? t : null;
  });
}

/** Count, first, last, lowest and highest value of the points from..to (inclusive); of equal values the earliest is named. */
export function facts(values: (number | null)[], from = 0, to = values.length - 1): Facts {
  const f: Facts = { n: 0 };
  for (let i = Math.max(0, from); i <= Math.min(values.length - 1, to); i++) {
    const v = values[i];
    if (!has(v)) continue;
    f.n++;
    f.first ??= { i, v };
    f.last = { i, v };
    if (!f.low || v < f.low.v) f.low = { i, v };
    if (!f.high || v > f.high.v) f.high = { i, v };
  }
  return f;
}

/** The inclusive indexes of the first and last point with min <= x <= max (a second of tolerance, as the chart compares its scales), or null when none. */
export function windowOf(x: number[], min: number, max: number): [number, number] | null {
  let a = -1;
  let b = -1;
  for (let i = 0; i < x.length; i++) {
    if (x[i] >= min - 1 && x[i] <= max + 1) {
      if (a < 0) a = i;
      b = i;
    }
  }
  return a < 0 ? null : [a, b];
}

export function summary(inp: TextInput): string {
  const { x, series, num, numTotal, unit } = inp;
  const pre = inp.datePrefix ?? '';
  const date = (i: number) => `${pre}${inp.date(x[i])}`;
  const u = unit ? ` ${unit}` : '';
  const main = inp.total ? sumSeries(series) : series[0]?.values ?? [];
  const f = facts(main, inp.from ?? 0, inp.to ?? x.length - 1);
  if (!f.first || !f.last || !f.low || !f.high) return 'No values.';
  const write = (a: At) => (inp.total ? numTotal(a.v) : num(a.v, a.i));
  const at = (a: At) => `${write(a)}${u} (${date(a.i)})`;
  const from = inp.from ?? 0;
  const to = inp.to ?? x.length - 1;
  let flagged = 0;
  if (inp.est) for (let i = Math.max(0, from); i <= Math.min(main.length - 1, to); i++) if (inp.est[i] && has(main[i])) flagged++;
  const est = flagged ? ` ${flagged === 1 ? 'One of the values is an Atlas estimate.' : `${flagged} of the values are Atlas estimates.`}` : '';
  if (f.n === 1) return `One value: ${at(f.last)}.${est}`;
  const parts: string[] = [];
  if (inp.total && series.length > 1) {
    for (const s of series) {
      const v = s.values[f.last.i];
      if (has(v)) parts.push(`${s.label.toLowerCase()} ${num(v, f.last.i)}`);
    }
  }
  return [
    `${f.n} values, ${date(f.first.i)} to ${date(f.last.i)}.`,
    `Latest${inp.total ? ' total' : ''} ${at(f.last)}${parts.length ? `: ${parts.join(', ')}` : ''}.`,
    `Lowest ${at(f.low)}.`,
    `Highest ${at(f.high)}.`,
  ].join(' ') + est;
}

/**
 * The paragraph of a chart that draws several series that are not stacked and are told apart by their labels (the two declarations of a lane): the words
 * of `summary` for each series by itself, led by its label, in the order of the series. A series is never added to another or compared with it.
 */
export function summaryEach(inp: TextInput): string {
  return inp.series.map((s) => `${s.label}: ${summary({ ...inp, series: [s], total: false })}`).join(' ');
}

/** The most rows a table behind a chart may have: a table of more is not an equivalent anyone navigates (the weekly and the price charts are not offered one). */
export const MAX_TABLE_ROWS = 160;

export interface TextTable {
  head: string[];
  rows: string[][];
}

/**
 * Every point of the window as a row, oldest first: the date, one value per series ("—" where it has none), the total of a stack,
 * and a Note column when some point has a note. The values are written with the chart's own formats. Null when the window has no
 * point or more than MAX_TABLE_ROWS.
 */
export function tableOf(inp: TextInput): TextTable | null {
  const { x, series, num, numTotal } = inp;
  const from = Math.max(0, inp.from ?? 0);
  const to = Math.min(x.length - 1, inp.to ?? x.length - 1);
  if (to < from || to - from + 1 > MAX_TABLE_ROWS) return null;
  const sum = inp.total ? sumSeries(series) : [];
  const note = (i: number) => inp.notes?.[i] ?? '';
  let withNote = false;
  for (let i = from; i <= to; i++) if (note(i)) withNote = true;
  const head = [inp.head ?? 'Date', ...series.map((s) => s.label), ...(inp.total ? ['Total'] : []), ...(withNote ? ['Note'] : [])];
  const rows: string[][] = [];
  for (let i = from; i <= to; i++) {
    const row = [inp.date(x[i])];
    for (const s of series) {
      const v = s.values[i];
      row.push(has(v) ? num(v, i) : '—');
    }
    if (inp.total) {
      const t = sum[i];
      row.push(has(t) ? numTotal(t) : '—');
    }
    if (withNote) row.push(note(i));
    rows.push(row);
  }
  return { head, rows };
}

/** What the price chart shows, as the accessible name of its image needs it. */
export interface PriceChartFacts {
  /** the series as drawn: its name, the unit and currency as shown (`EUR/lb`), and its role: drawn in its own unit, drawn as an index, or not drawn (a deviation that no axis can hold) */
  series: { name: string; unit: string; role: 'own' | 'index' | 'off' }[];
  /** the lines are real prices (annual, constant dollars) */
  real: boolean;
  /** the vertical axis is logarithmic */
  log: boolean;
  /** each series has its 12-month average drawn dashed */
  average: boolean;
  /** the period in view, as the chart writes its dates ("Mar 2006 to Oct 2026"), when it is known */
  period?: string;
}

/**
 * The name of the price chart: the series, each with its unit and currency as shown, then what changes how the lines are to be read (indexed,
 * real, log scale, with the averages) and the period in view. It is what the chart is, not what it says: the summary of the weekly charts
 * (`summary`) is not made for several series in several units.
 */
export function priceChartName(f: PriceChartFacts): string {
  const part = (s: PriceChartFacts['series'][number]) => (s.role === 'off' ? `${s.name}, not drawn` : s.role === 'index' ? `${s.name}, ${s.unit}, indexed` : `${s.name}, ${s.unit}`);
  const words = [
    `Price chart: ${f.series.map(part).join('; ')}.`,
    f.series.some((s) => s.role === 'index') ? 'Lines indexed to 100 at the start of the period in view.' : '',
    f.real ? 'Real prices, annual, in constant 2010 US dollars.' : '',
    f.log ? 'Logarithmic scale.' : '',
    f.average ? 'Dashed lines: the 12-month average of each series.' : '',
    f.period ? `${f.period}.` : '',
  ];
  return words.filter(Boolean).join(' ');
}
