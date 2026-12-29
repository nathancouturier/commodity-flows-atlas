/**
 * Which layers the map draws, by what is chosen: a rule for each layer, which the visitor's own switch overrides. Pure, with no import, so
 * that a node test reads the rules as they are (the store holds the state and publishes the answer as `layers`).
 *
 * The opening view holds the largest seaborne lanes and the passages only (owner's choice of 29 December 2026, in place of every layer): the
 * freight routes come with a commodity, a country, the Freight tab or a vessel class, and the assets with a commodity, a country or from
 * `INFRA_MINZOOM`.
 */

/** Layers that can be toggled. */
export type LayerId = 'flows' | 'routes' | 'chokepoints' | 'infrastructure';

/** What the visitor chose with each switch: null until it is used, and the rule decides. */
export type LayerChoice = Record<LayerId, boolean | null>;

export const LAYER_IDS: readonly LayerId[] = ['flows', 'routes', 'chokepoints', 'infrastructure'];

/** The zoom from which the assets are drawn with nothing chosen: a region fills the screen there, and its icons stand apart. */
export const INFRA_MINZOOM = 3;

/** The part of the view that decides what is drawn. */
export interface LayerState {
  /** the family tab */
  family: string;
  commodity: string | null;
  /** the map is isolated on a country (its page is open) */
  country: boolean;
  /** how many vessel classes are chosen */
  vessels: number;
  /** the camera is at `INFRA_MINZOOM` or closer */
  zoomedIn: boolean;
  /** the "Show all routes" switch */
  allRoutes: boolean;
  choice: LayerChoice;
}

/** What each layer does until its switch is used. */
export function layerRule(s: Omit<LayerState, 'choice'>): Record<LayerId, boolean> {
  const freight = s.family === 'freight';
  const chosen = s.commodity !== null || s.country;
  return {
    // the Freight tab is about routes, and the lanes would bury them
    flows: !freight,
    routes: chosen || freight || s.vessels > 0 || s.allRoutes,
    chokepoints: true,
    infrastructure: chosen || s.zoomedIn,
  };
}

/** The layers the map draws: the visitor's switch where it was used, the rule elsewhere. */
export function drawnLayers(s: LayerState): Record<LayerId, boolean> {
  const rule = layerRule(s);
  return {
    flows: s.choice.flows ?? rule.flows,
    routes: s.choice.routes ?? rule.routes,
    chokepoints: s.choice.chokepoints ?? rule.chokepoints,
    infrastructure: s.choice.infrastructure ?? rule.infrastructure,
  };
}

/** What a switch leaves behind: its answer, or null when that is what the rule does anyway (the layer then follows the rule again). */
export function choiceOf(rule: boolean, on: boolean): boolean | null {
  return on === rule ? null : on;
}
