/**
 * Which layers the map draws: a rule for each layer, which the visitor's own switch overrides. Pure, with no import, so that a node test reads
 * the rules as they are (the store holds the state and publishes the answer as `layers`).
 *
 * Every layer is drawn by default (owner's choice, confirmed on 29 December 2026). The one exception is the Freight tab, which leaves the
 * lanes out.
 */

/** Layers that can be toggled. */
export type LayerId = 'flows' | 'routes' | 'chokepoints' | 'infrastructure';

/** What the visitor chose with each switch: null until it is used, and the rule decides. */
export type LayerChoice = Record<LayerId, boolean | null>;

export const LAYER_IDS: readonly LayerId[] = ['flows', 'routes', 'chokepoints', 'infrastructure'];

/** The part of the view that decides what is drawn. */
export interface LayerState {
  /** the family tab */
  family: string;
  choice: LayerChoice;
}

/** What each layer does until its switch is used. */
export function layerRule(s: Pick<LayerState, 'family'>): Record<LayerId, boolean> {
  return {
    // the Freight tab is about routes, and the lanes would bury them
    flows: s.family !== 'freight',
    routes: true,
    chokepoints: true,
    infrastructure: true,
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
