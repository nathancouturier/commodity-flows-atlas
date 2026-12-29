/**
 * The rules of the ship that runs a selected lane once, as values and pure functions: which lanes have one, what its label says, where it is
 * at a time, how it lies on the line and where the label stands. `voyageShip.ts` carries them out on the map. The ship is a drawing, never a
 * position, and its label says so. No import from the browser, so that a node test runs this file.
 */
import type { VoyageFigures } from '../lib/laneVoyage';
import { paceShip, unit } from '../lib/playRules.ts';
import type { ScreenPath } from './copies';

/** The parts of the movement one after the other, ms: the ship lies at the loading port and the label names the voyage, it runs, it lies at the discharge port and the label gives the figures, both fade. */
export const VOYAGE = { name: 700, run: 3000, rest: 2000, fade: 400 } as const;
export const VOYAGE_MS = VOYAGE.name + VOYAGE.run + VOYAGE.rest + VOYAGE.fade;

/** What the label says under its first line the whole time. */
export const DRAWING_WORDS = 'Drawing, not a live position';

/** What the label says: the voyage, the days at sea to count and the figures at the end. */
export interface VoyageText {
  name: string;
  days: number;
  end: string;
}

/**
 * The text of a voyage, or null for a lane that has no ship: one whose route is not drawn, one that goes only partly by sea (`mixed`), and one
 * without days at sea or without the speed they rest on. The figures are the ones of the lane's page (`voyageFigures`), word for word.
 */
export function voyageText(v: { cargo: string; from: string; to: string; mixed: boolean; points: number; days: number | null | undefined; figures: VoyageFigures }): VoyageText | null {
  const { nm, days, kn } = v.figures;
  if (v.mixed || v.points < 2 || v.days == null || !(v.days > 0) || days === null || kn === null) return null;
  return {
    name: `${v.cargo}, ${v.from} to ${v.to}`,
    days: v.days,
    end: `${nm} nm, ${days} ${days === '1' ? 'day' : 'days'} at ${kn} knots`,
  };
}

/** Where the movement is `at` ms after its start: the share of the lane behind the ship, and how much of the drawing shows (1, less while it fades in and out). */
export function voyageAt(at: number): { share: number; opacity: number } {
  return {
    share: paceShip(unit((at - VOYAGE.name) / VOYAGE.run)),
    opacity: Math.min(unit(at / 200), unit((VOYAGE_MS - at) / VOYAGE.fade)),
  };
}

/** The first line of the label `at` ms after the start: the voyage, then the day at sea from the first on, then the figures. */
export function voyageLabel(text: VoyageText, at: number): string {
  if (at < VOYAGE.name) return text.name;
  if (at >= VOYAGE.name + VOYAGE.run) return text.end;
  return `Day ${Math.max(1, Math.round(text.days * voyageAt(at).share))}`;
}

/** The part of the map that no panel covers, in px of the map. */
export interface Area {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/**
 * What a box that is drawn over an area leaves free of it, in one piece: the part above the box or the part below it, whichever is higher.
 * A box that does not reach into the area takes nothing from it.
 */
export function clearOf(area: Area, box: Area): Area {
  if (box.left >= area.right || box.right <= area.left || box.top >= area.bottom || box.bottom <= area.top) return area;
  return box.top - area.top > area.bottom - box.bottom ? { ...area, bottom: box.top } : { ...area, top: box.bottom };
}

/** Whether the whole path lies in the free part of the map, give or take `slack` px: where it does not, the ship would run under a panel and is not drawn. */
export function pathFits({ xs, ys }: ScreenPath, area: Area, slack: number): boolean {
  return xs.every((x) => x >= area.left - slack && x <= area.right + slack) && ys.every((y) => y >= area.top - slack && y <= area.bottom + slack);
}

/** The point `d` px along a path, held to its ends. */
function pointAt({ xs, ys, cum, len }: ScreenPath, d: number): { x: number; y: number } {
  const to = Math.min(len, Math.max(0, d));
  let i = 1;
  while (i < cum.length - 1 && cum[i] < to) i++;
  const f = (to - cum[i - 1]) / (cum[i] - cum[i - 1] || 1);
  return { x: xs[i - 1] + (xs[i] - xs[i - 1]) * f, y: ys[i - 1] + (ys[i] - ys[i - 1]) * f };
}

/** The ship at a share of its path: its place, and its turn in degrees along the line between a point `reach` px behind it and one as far ahead, so that it turns through a corner and does not jump. */
export function shipAt(path: ScreenPath, share: number, reach: number): { x: number; y: number; turn: number } {
  const d = path.len * share;
  const [a, b] = [pointAt(path, d - reach), pointAt(path, d + reach)];
  return { ...pointAt(path, d), turn: (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI };
}

/** The share of the free width from which the label stands on the left of the ship. */
export const TAG_FLIP = 0.6;
/** The clear space between the ship's middle and its label, and between the label and the edge of the free part of the map or the zoom buttons, px. */
export const TAG_GAP = { ship: 24, edge: 8 } as const;
/** The height that the label takes, its two lines and the clear space above and under them, px: where the Legend leaves less, there is no ship. */
export const TAG_ROOM = 60;

/**
 * The top left corner of the label of a ship: beside it at the same height, on its right until `TAG_FLIP` of the free width and then on its
 * left, and always whole in the free part of the map. `buttons` is where the zoom buttons stand at the right edge of it: the label keeps to
 * their left.
 */
export function tagAt(ship: { x: number; y: number }, tag: { w: number; h: number }, area: Area, buttons?: Area | null): { x: number; y: number } {
  const right = ship.x <= area.left + (area.right - area.left) * TAG_FLIP;
  const hold = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y = hold(ship.y - tag.h / 2, area.top + TAG_GAP.edge, area.bottom - TAG_GAP.edge - tag.h);
  const beside = buttons && y < buttons.bottom && y + tag.h > buttons.top;
  const end = beside ? Math.min(area.right, buttons.left) : area.right;
  return { x: hold(right ? ship.x + TAG_GAP.ship : ship.x - TAG_GAP.ship - tag.w, area.left + TAG_GAP.edge, end - TAG_GAP.edge - tag.w), y };
}
