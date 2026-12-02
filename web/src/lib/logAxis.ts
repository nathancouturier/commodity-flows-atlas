/**
 * The vertical axes of the price chart: when the logarithmic one can be used, where its ticks fall and how the ticks of either are written.
 * Pure, with no import, so that a test loads it as it is (web/scripts/log-axis.test.mjs).
 */

/**
 * A log axis needs every value above zero. The rule is on the whole series, never on the window in view, so that the switch
 * does not flip when the visitor zooms. A missing value (null, or NaN) is not a value.
 */
export function canLog(values: (number | null)[]): boolean {
  for (const v of values) if (v != null && !Number.isNaN(v) && !(v > 0)) return false;
  return true;
}

/** m times ten to the power e, computed so that 3 and e = -1 give 0.3 and not 0.30000000000000004. */
const scaled = (m: number, e: number): number => (e >= 0 ? m * 10 ** e : m / 10 ** -e);

function ticksAt(min: number, max: number, steps: number[]): number[] {
  const out: number[] = [];
  for (let e = Math.floor(Math.log10(min)); e <= Math.ceil(Math.log10(max)); e++) {
    for (const m of steps) {
      const t = scaled(m, e);
      if (t >= min && t <= max) out.push(t);
    }
  }
  return out;
}

/**
 * Evenly spaced ticks on a nice step (1, 2 or 5 times a power of ten) for a window so tight that no tick of the two sets above
 * falls in it (a drag-zoom to a few per cent): at least three, at most seven.
 */
function evenTicks(min: number, max: number): number[] {
  const raw = (max - min) / 3;
  if (!(raw > 0)) return [];
  const e = Math.floor(Math.log10(raw));
  const f = raw / 10 ** e;
  const m = f >= 5 ? 5 : f >= 2 ? 2 : 1;
  const out: number[] = [];
  let k = Math.ceil(min / scaled(m, e));
  while (scaled(k * m, e) < min) k++;
  for (; scaled(k * m, e) <= max; k++) out.push(scaled(k * m, e));
  return out;
}

/**
 * Ticks of a log axis in [min, max]: 1, 2 and 5 times a power of ten; when fewer than four fall in view (a window under about one
 * decade), 1, 1.5, 2, 3, 5 and 7 times a power of ten, so that a tight zoom still has labels; when even those leave fewer than two
 * (a window of a few per cent), evenly spaced ticks, so that the axis is never blank.
 */
export function logSplits(min: number, max: number): number[] {
  if (!(min > 0) || !(max >= min) || !Number.isFinite(max)) return [];
  const coarse = ticksAt(min, max, [1, 2, 5]);
  if (coarse.length >= 4) return coarse;
  const fine = ticksAt(min, max, [1, 1.5, 2, 3, 5, 7]);
  return fine.length >= 2 ? fine : evenTicks(min, max);
}

/**
 * A tick of a value axis written short: 1.2B, 3.4M, 15k (from ten thousand) or the plain number, with `more` decimals added to the
 * ones a wide axis needs (none from 10,000, one under 10, two under 1; the millions and billions have one).
 */
export function axisNum(v: number, more = 0): string {
  const a = Math.abs(v);
  if (a >= 1e9) return `${+(v / 1e9).toFixed(1 + more)}B`;
  if (a >= 1e6) return `${+(v / 1e6).toFixed(1 + more)}M`;
  if (a >= 1e4) return `${+(v / 1e3).toFixed(more)}k`;
  return String(+v.toFixed((a < 1 ? 2 : a < 10 ? 1 : 0) + more));
}

const SUFFIX: Record<string, number> = { k: 1e3, M: 1e6, B: 1e9 };
/** The number a label of `axisNum` stands for. */
function labelValue(s: string): number {
  return parseFloat(s) * (SUFFIX[s.slice(-1)] ?? 1);
}

/** How far a label may be from its tick, in parts of the tick: half a percent. */
const LABEL_TOLERANCE = 0.005;
const MORE_DIGITS = 6;

/**
 * The labels of an axis: `fmt` (given the tick and the decimals added so far) written with as few decimals as it takes for every label to be
 * its tick: no two labels the same and none more than half a percent from its tick. A tight window (5,000 values between 14,474 and
 * 14,508) is written 13.5k, 14k, 14.5k and not 14k, 14k, 15k. uPlot hands `null` ticks to `values` on a log axis: they stay `null`, and
 * the formatter is only given numbers.
 */
export function tickLabels(splits: (number | null)[], fmt: (v: number, more: number) => string): (string | null)[] {
  let labels: (string | null)[] = [];
  for (let more = 0; more <= MORE_DIGITS; more++) {
    labels = splits.map((v) => (v == null ? null : fmt(v, more)));
    const seen = new Set<string>();
    const faithful = splits.every((v, i) => {
      const l = labels[i];
      if (v == null || l == null) return true;
      if (seen.has(l)) return false;
      seen.add(l);
      return Math.abs(labelValue(l) - v) <= Math.abs(v) * LABEL_TOLERANCE;
    });
    if (faithful) break;
  }
  return labels;
}
