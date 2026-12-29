/**
 * The rules of the HTML markers of the map (the passages and the percentage labels), as values and pure functions with no import, so that a
 * node test runs them. The styles hold the same sizes: a test compares them.
 */

/** Side of a passage marker's box in px, the area that answers a pointer or a finger. The ring drawn in it is 10 px, or 6 for a minor passage. */
export const PASSAGE_BOX = 24;

/**
 * How far, in px, the round tap area of a passage reaches past its box on a touch screen: 4 (32 px across) where the nearest other marker
 * leaves room, 0 where it does not. It is never smaller than the box: where two areas overlap, `nearestIndex` decides.
 */
export function tapReach(nearestPx: number): number {
  return Math.max(0, Math.min(4, nearestPx / 2 - PASSAGE_BOX / 2));
}

/** The point nearest to `x, y` (the first of two that are as near), or -1 when there is none. */
export function nearestIndex(points: readonly { x: number; y: number }[], x: number, y: number): number {
  let best = -1;
  let min = Infinity;
  points.forEach((p, i) => {
    const d = Math.hypot(p.x - x, p.y - y);
    if (d < min) {
      min = d;
      best = i;
    }
  });
  return best;
}

/**
 * The pulse of the passages under alert, once, when the passages first stand on the opening map: how long one ring takes to open, how many
 * rings follow each other on a marker, and how much later than the marker before it a marker starts, ms. The styles hold the first two.
 */
export const PULSE = { ms: 1500, rings: 2, step: 90 } as const;
/** The passages pulse after the lanes, which wait two seconds at most to be seen and are drawn in two: they wait this long at most, ms. After that they do not pulse. */
export const PULSE_WAIT_MS = 6000;

/** How long the pulse of `n` passages takes, from the first ring of the first one to the last ring of the last one, ms. */
export function pulseMs(n: number): number {
  return PULSE.ms * PULSE.rings + Math.max(0, n - 1) * PULSE.step;
}

/** The passages under alert: the ones that an alert of the site names (data/freight/alerts.json), whose page shows its banner. */
export function passagesUnderAlert(alerts: readonly { chokepoints: readonly string[] }[]): Set<string> {
  return new Set(alerts.flatMap((a) => a.chokepoints));
}

/** A label on the screen: its centre and its size, in px. */
export interface LabelBox {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** The clear space between two percentage labels, in px. */
export const LABEL_GAP = 2;

/**
 * Which percentage labels are shown, the largest share first in `boxes`: a label whose box would touch one already kept is left out. The map
 * asks again at every zoom, so the ones left out come back as the countries move apart.
 */
export function labelsThatFit(boxes: readonly LabelBox[], gap = LABEL_GAP): boolean[] {
  const kept: LabelBox[] = [];
  return boxes.map((b) => {
    const free = kept.every((k) => Math.abs(k.x - b.x) >= (k.w + b.w) / 2 + gap || Math.abs(k.y - b.y) >= (k.h + b.h) / 2 + gap);
    if (free) kept.push(b);
    return free;
  });
}
