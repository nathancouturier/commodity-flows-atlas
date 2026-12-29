/**
 * The price line, as values and pure functions: when the price window opens, the curves of its chart are drawn once from left to right, and
 * each last price beside them follows the end of its curve until it is the last price. The window (PriceDrawer.tsx) and the chart
 * (charts/TimeChart.tsx) carry it out. No import from the browser, so that a node test runs this file.
 */
import { paceOut, unit } from './playRules.ts';
import { lowerBound } from './priceBase.ts';
import { fixedDecimals } from './priceFormat.ts';

/** How long the curves take, ms. */
export const PRICE_LINE_MS = 1100;

/** The share of the plot, from its left edge, on which the curves are drawn `at` ms after the start: 0 to 1. */
export function lineShare(at: number): number {
  return paceOut(unit(at / PRICE_LINE_MS));
}

/**
 * The price at the end of the drawn part of a curve: the last observation of the window up to that place, or the first one while the curve
 * has not begun; null for a window without an observation. It is always a price of the series, never one between two of them, and at the
 * share 1 it is the last price of the window, over the same dates as the statistics.
 */
export function priceAtShare(s: { x: number[]; v: (number | null)[] }, win: { min: number; max: number }, share: number): number | null {
  const head = win.min + (win.max - win.min) * share;
  let price: number | null = null;
  for (let i = lowerBound(s.x, win.min - 1); i < s.x.length && s.x[i] <= win.max + 1; i++) {
    if (price != null && s.x[i] > head + 1) break;
    if (s.v[i] != null) price = s.v[i];
  }
  return price;
}

/** A price on the way to the last one, written with the decimals the last price is printed with (`last`): the figure keeps its form while it counts. */
export function countText(last: string, price: number): string {
  return fixedDecimals((last.split('.')[1] ?? '').length)(price);
}
