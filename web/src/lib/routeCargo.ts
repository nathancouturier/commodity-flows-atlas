/**
 * Which commodity a freight route carries. Pure, with no import but the table of the customs groups, so that the map, the pages and a node
 * test read the same rule.
 */
import type { Route } from '../types';
import { LANE_GROUPS } from './laneGroups.ts';

/** The customs groups of a commodity that are not its own id (pipeline/freight/build_freight.py, GROUPS_OF). */
const GROUPS_OF: Record<string, string[]> = {
  'thermal-coal': ['coal'],
  'met-coal': ['coal'],
  copper: ['copper-ore'],
  nickel: ['nickel-ore'],
  phosphate: ['phosphate-rock', 'dap'],
  lithium: ['spodumene'],
};

/** The customs groups a route carries: those its corridor names, else those of its cargoes. A lane id starts with its group. */
export function routeGroups(r: Pick<Route, 'corridor' | 'cargoes'>): string[] {
  const out = new Set<string>();
  for (const c of r.corridor ?? []) {
    if (c.g) out.add(c.g);
    for (const g of c.gs ?? []) out.add(g);
  }
  if (!out.size) for (const k of r.cargoes) for (const g of GROUPS_OF[k] ?? [k]) out.add(g);
  return [...out];
}

/**
 * Whether a route is drawn when a commodity is chosen: its cargoes name the commodity, or a customs group of the route is one of the
 * commodity's. The two coals share a customs group, so a coal route answers to both.
 */
export function routeCarries(r: Pick<Route, 'corridor' | 'cargoes'>, commodity: string): boolean {
  if (r.cargoes.includes(commodity)) return true;
  const own = LANE_GROUPS[commodity] ?? [];
  return routeGroups(r).some((g) => own.includes(g));
}
