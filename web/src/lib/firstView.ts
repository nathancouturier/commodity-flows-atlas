/**
 * Asks for the first view's data files as soon as the page's own script runs, instead of when the map has loaded and its country shapes
 * are in (about three seconds later on a slow connection). It goes through `load()`, which keeps the answer: the layer that asks for the
 * same file later gets the same promise, so no file is asked for twice. Which files depends on the starting state (lib/firstViewPlan.ts).
 * It changes when a file is asked for, never which layer is drawn.
 */
import { load } from './data';
import { firstViewFiles, type StartState } from './firstViewPlan';
import { commodity, family, priceDrawer, rfDest, rfOrigin, routeFinderOpen, selection, vesselClasses, year } from './store';

/** The asset files (data/infrastructure/<name>.geojson), the names of `FILES` in map/modules/infrastructure.ts: a test compares the two. */
export const INFRA_FILES = ['mines', 'smelters', 'ports', 'fields', 'refineries', 'lng', 'pipelines', 'storage'];

/** The state the address put the store in, read without subscribing (the store applies the address when it is imported). */
function startState(): StartState {
  return {
    family: family.peek(),
    commodity: commodity.peek(),
    selection: selection.peek() !== null,
    year: year.peek(),
    vessels: vesselClasses.peek().size,
    finder: routeFinderOpen.peek() || rfOrigin.peek() !== null || rfDest.peek() !== null,
    prices: priceDrawer.peek() !== null,
  };
}

export function prefetchFirstView(): void {
  try {
    // every request is made now, none waits for another; a failure is left to the layer that asks for the file later (a failed load
    // is forgotten, so a layer asks again, except for the lane overview, which `loadFailed` tells the layer is down)
    for (const path of firstViewFiles(startState(), INFRA_FILES)) load<unknown>(path).catch(() => undefined);
  } catch {
    /* a prefetch never stops the page */
  }
}
