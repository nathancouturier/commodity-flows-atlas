/** Number and figure formatting helpers. */
import { sourceLabel } from './data';

// the pure functions that write a figure live in figureText.ts, which the static pages load too
export { fmt, sig2, fmtEst, fmtFlow, atlasKind, pctText, pct, fig, FAMILY_LABEL } from './figureText';
export type { AtlasKind } from './figureText';

/** "Source name, 2024" — used under every figure. */
export function cite(f: { s: string; y: number | string } | undefined): string {
  if (!f) return '';
  return `${sourceLabel(f.s)}, ${f.y}`;
}

export { FAMILY_COLOR } from './palette';

/** Touch-first device (phones, tablets): hints talk about taps instead of mouse and keys. */
export const TOUCH = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;

export function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);
}

/**
 * Choropleth opacity as a function of a country's share of the world total (0..1).
 * Shared by the map style (paint expression) and the colour-ramp legend.
 */
export const SHARE_STOPS: [number, number][] = [
  [0, 0],
  [0.005, 0.18],
  [0.05, 0.42],
  [0.15, 0.68],
  [0.35, 0.9],
];

export function shareOpacity(v: number): number {
  const s = SHARE_STOPS;
  if (v <= s[0][0]) return s[0][1];
  for (let i = 1; i < s.length; i++) {
    if (v <= s[i][0]) {
      const [x0, y0] = s[i - 1];
      const [x1, y1] = s[i];
      return y0 + ((v - x0) / (x1 - x0)) * (y1 - y0);
    }
  }
  return s[s.length - 1][1];
}
