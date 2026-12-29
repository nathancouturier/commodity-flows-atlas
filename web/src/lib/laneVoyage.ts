/**
 * The voyage of a lane in figures, as text: its distance, its laden days and the speed they rest on. The lane's page and the ship that runs
 * the lane once on the map both print them from here, so that the two always say the same. Pure (the formatter and types only), so that a
 * node test runs it: `web/scripts/lane-voyage.test.mjs`.
 */
import type { Lane } from '../types';
import { fmt } from './figureText.ts';

export interface VoyageFigures {
  /** the distance in nautical miles, "11,690" */
  nm: string;
  /** the laden days, "44.3"; null when the page prints none */
  days: string | null;
  /** the assumed laden speed of the primary vessel class in knots, "11"; null when it has none, or before the catalogue has loaded */
  kn: string | null;
}

/** The figures of a lane at the laden speed of its primary vessel class. `noSpeed`: the catalogue is there and has no speed for the class, so there are no days either. */
export function voyageFigures(lane: Pick<Lane, 'distanceNm' | 'days'>, speed: { v: number } | undefined, noSpeed: boolean): VoyageFigures {
  return {
    nm: fmt(lane.distanceNm),
    days: lane.days != null && !noSpeed ? fmt(lane.days) : null,
    kn: speed ? fmt(speed.v) : null,
  };
}
