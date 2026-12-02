/**
 * The logarithmic vertical axis of the price chart: when it can be used, where its ticks fall and how they are written.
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

/** uPlot hands `null` ticks to `values` on a log axis: they stay `null`, and the formatter is only given numbers. */
export function tickLabels(splits: (number | null)[], fmt: (v: number) => string): (string | null)[] {
  return splits.map((v) => (v == null ? null : fmt(v)));
}
