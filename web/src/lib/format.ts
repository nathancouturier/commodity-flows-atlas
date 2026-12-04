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
 * Choropleth: the weight of the family colour over white as a function of a country's share of the world total (0..1).
 * Shared by the map and the legend ramp.
 */
export const SHARE_STOPS: [number, number][] = [
  [0, 0.3],
  [0.005, 0.46],
  [0.05, 0.64],
  [0.15, 0.82],
  [0.35, 1],
];

/** The weight of the family colour (0..1) at a share, interpolated between the stops of SHARE_STOPS. */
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

/** The opaque colour of a country of this share: the family colour over white at the weight `shareOpacity(share)`, `#rrggbb`. */
export function rampColor(hex: string, share: number): string {
  const w = shareOpacity(share);
  return (
    '#' +
    [1, 3, 5]
      .map((i) =>
        Math.round(parseInt(hex.slice(i, i + 2), 16) * w + 255 * (1 - w))
          .toString(16)
          .padStart(2, '0'),
      )
      .join('')
  );
}
