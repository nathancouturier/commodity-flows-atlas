/**
 * The mark of the atlas, "The dividers": the tool that measures a distance on a chart. Its two legs and the arc between them also draw the A of Atlas. The drawing and its movement are
 * written here and nowhere else: the top bar and the waiting sign (components/ui.tsx), the opening (scripts/opening.mjs) and the icons
 * (scripts/make-icons.mjs) take both from this file. public/404.html cannot import it, and scripts/brand-mark.test.mjs holds that copy to it.
 * Pure: the colours come from palette.ts and nothing of the browser is read, so a node test and the build run this file as it is.
 */
import { BRAND } from './palette.ts';

/** The box the mark is drawn in: the open dividers stand in its middle, 44 of the 64 units wide and almost as high as the box. */
export const MARK_BOX = '0 0 64 64';
export const MARK_SIZE = 64;

/** The hinge, in the middle of the head: the two legs turn about it and the pin grows on it. */
export const HINGE = { x: 32, y: 11.5 } as const;
const HEAD_R = 9;
const PIN_R = 4.2;

const WEST = 'M24.5 12H34L18.5 58L10 62L11.5 52Z';
const EAST = 'M39.5 12H30L45.5 58L54 62L52.5 52Z';
const ARC = 'M19.5 45.5C27.5 39 36.5 39 44.5 45.5';
const ARC_WIDTH = 5.6;

export interface MarkColours {
  leg: string;
  arc: string;
  pin: string;
}

const disc = (r: number) => `cx="${HINGE.x}" cy="${HINGE.y}" r="${r}"`;

/** The inside of the mark's `<svg viewBox="0 0 64 64">`. Nothing in it has an id, so one page can hold the mark more than once. */
export function markSvg(c: MarkColours = BRAND): string {
  return (
    `<path class="mark-west" d="${WEST}" fill="${c.leg}"/><path class="mark-east" d="${EAST}" fill="${c.leg}"/>` +
    `<path class="mark-arc" d="${ARC}" pathLength="1" fill="none" stroke="${c.arc}" stroke-width="${ARC_WIDTH}"/>` +
    `<circle ${disc(HEAD_R)} fill="${c.leg}"/><circle class="mark-pin" ${disc(PIN_R)} fill="${c.pin}"/>`
  );
}

/** What stands under the mark where the ground may be as dark as its legs (the icon of a browser's tab): the same shapes, `w` units wider on every side, and the room between the legs down to the arc. */
export function markEdge(colour: string, w: number): string {
  return (
    `<g fill="${colour}" stroke="${colour}" stroke-width="${2 * w}" stroke-linejoin="round"><path d="${WEST}"/><path d="${EAST}"/><circle ${disc(HEAD_R)}/>` +
    `<path d="M${HINGE.x} ${HINGE.y}L${ARC.slice(1)}Z" stroke="none"/><path d="${ARC}" fill="none" stroke-width="${ARC_WIDTH + 2 * w}"/></g>`
  );
}

/** One piece of the mark that moves: its class, its frames and its time in milliseconds. A frame changes the transform and the opacity; those of the arc change the dash of its line. */
export interface MarkMove {
  part: 'mark-pin' | 'mark-west' | 'mark-east' | 'mark-arc';
  frames: { transform?: string; opacity?: number; strokeDasharray?: string; strokeDashoffset?: number; offset?: number }[];
  ms: number;
  delay: number;
  easing: string;
}

/** The two easings of the brand's movements: one arrives fast and settles, the other starts and stops with the same calm. */
export const EASE_OUT = 'cubic-bezier(.2,.75,.25,1)';
export const EASE_SAME = 'cubic-bezier(.65,0,.35,1)';

// about the hinge, written so that no transform origin is needed: browsers do not agree on the box that an origin is read in inside an SVG
const onHinge = (f: string) => `translate(${HINGE.x}px,${HINGE.y}px) ${f} translate(${-HINGE.x}px,${-HINGE.y}px)`;
const turn = (degrees: number) => onHinge(`rotate(${degrees}deg)`);
const grow = (k: number) => onHinge(`scale(${k})`);
/** The arc with `left` of its length still to draw. The gap of the dash is longer than the line, so that no end of it shows before its time. */
const drawn = (left: number, opacity: number) => ({ strokeDasharray: '1 1.2', strokeDashoffset: left, opacity });

/**
 * How the mark draws itself: the pin comes, the closed legs open, a little too far and back, and the arc is drawn from one leg to the other.
 * Every piece ends on its place in the drawing (no transform, full opacity, the whole line), so a mark that never moved and a mark at rest are the same picture.
 */
export const MARK_MOVES: MarkMove[] = [
  { part: 'mark-pin', frames: [{ transform: grow(0) }, { transform: grow(1.25), offset: 0.6 }, { transform: grow(1) }], ms: 320, delay: 0, easing: EASE_OUT },
  { part: 'mark-west', frames: [{ transform: turn(-17) }, { transform: turn(4), offset: 0.7 }, { transform: turn(0) }], ms: 620, delay: 100, easing: EASE_SAME },
  { part: 'mark-east', frames: [{ transform: turn(17) }, { transform: turn(-4), offset: 0.7 }, { transform: turn(0) }], ms: 620, delay: 100, easing: EASE_SAME },
  { part: 'mark-arc', frames: [drawn(1, 0), { ...drawn(0.985, 1), offset: 0.015 }, drawn(0, 1)], ms: 300, delay: 620, easing: EASE_SAME },
];

/** The whole movement, from the first piece to the arc that is drawn, and how often a mark that waits begins it again. */
export const MARK_MS = Math.max(...MARK_MOVES.map((m) => m.delay + m.ms));
export const MARK_EVERY_MS = 1500;
