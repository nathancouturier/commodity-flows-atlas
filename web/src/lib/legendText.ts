/**
 * The words of the map legend, in one place: Legend.tsx prints them and the Guide describes them in the same words, so that no sentence is
 * typed twice. The module imports nothing, so Node runs the TypeScript file as it is (the test reads it by its path).
 * Not here: the legend button's own title and label (a control, not content), the values the legend computes (numbers, sources, colours)
 * and the segment names of the freight routes (SEGMENT_LABEL in lib/freight.ts).
 */
export const LEGEND = {
  // the blocks and entries of the legend
  lanes: 'Seaborne lanes',
  routes: 'Freight routes',
  chokepoint: 'Chokepoint',
  seaAndOverland: 'Sea and overland',
  overland: 'Overland / pipeline',
  seaOrLand: 'Sea or land not known',

  // the width key of the lanes: with a scale it reads "Width", three references, the unit and "a year"; without one "Width = volume"
  widthIsVolume: 'Width = volume',
  width: 'Width',
  perYear: 'a year',

  // the widths of the freight routes
  benchmark: 'Benchmark',
  other: 'Other',
  generated: 'Atlas corridor (generated)',
  fixedWidth: '(fixed width)',

  // the country colours: the swatch of the shares under the floor
  under: 'under',

  // the status keys of the infrastructure assets, and the dashed pipeline
  statusDamaged: 'Damaged',
  statusIdle: 'Idle / suspended',
  statusPlanned: 'Planned',
  statusConstruction: 'Under construction',
  statusClosed: 'Closed',
  dashedPipeline: 'Dashed pipeline = not operating',

  // the line shown while a year of History is open
  historyNote: 'History: dimmed = not open yet; no opening year = drawn at every year',

  // the titles (tooltips) of the entries
  widthRule: 'Lane width follows the square root of the annual volume',
  overlandTitle: 'Customs flows by land or pipeline, drawn between country anchor points (no route geometry)',
  seaOrLandTitle:
    "Trade between two mainland countries of the European Union in a cargo that Eurostat's port statistics do not cover: the arc joins the two countries and is not a route. The tonnage is the customs total for all modes. It is not in the seaborne totals.",
  gapTitle: 'Hidden as unreliable (the declared value does not fit the tonnage) or no customs record for that year',
  routesWidthTitle:
    "Freight routes have a fixed width: it does not show a volume. Benchmark routes are drawn thicker than the other routes, and the atlas's generated corridors (built from the customs pairs table, not market benchmarks) thinner still.",
  historyTitle:
    'History: an asset whose opening year is known is dimmed before it opens. Many assets have no opening year in the data, and those are drawn at every year.',
} as const;

/**
 * The title of "Sea and overland": three variants by what the map draws. `lanes` is true when mixed lanes are drawn, `arcs` when mixed arcs are.
 * With no lane the arc is all there is; with lanes and arcs the line is the sea route where the atlas has one and an arc otherwise.
 */
export function mixedTitle(lanes: boolean, arcs: boolean): string {
  if (!lanes) {
    return 'Trade that moves both by sea and overland, with no source for the split: the arc joins the two countries and is not a route. The tonnage is the customs total for all modes. It is not in the seaborne totals.';
  }
  if (arcs) {
    return 'Trade that moves both by sea and overland, with no source for the split: the line is the sea route where the atlas has one, otherwise an arc between the two countries that is not a route. The tonnage is the customs total for all modes. It is not in the seaborne totals.';
  }
  return 'Trade that moves both by sea and overland, with no source for the split: the line is the sea route and the tonnage is the customs total for all modes. It is not in the seaborne totals.';
}

/** The title of the width key when the legend has a scale: the rule, then the maximum of the whole series (`maxText` is already formatted). */
export function laneScaleTitle(maxText: string, unit: string): string {
  return `${LEGEND.widthRule}. The scale is the same for every year: the full width is ${maxText} ${unit}, the largest lane of the whole series.`;
}

/** The note about the lanes with no figure for the year: "1 lane has no figure for 2019, not drawn", "3 lanes have no figure for 2019, not drawn". */
export function gapText(n: number, year: number | string): string {
  return `${n} lane${n === 1 ? ' has' : 's have'} no figure for ${year}, not drawn`;
}

/** The caption under the colour ramp. */
export function rampCaption(metric: string, unit: string, source: string, year: number | string): string {
  return `Share of world ${metric} (${unit}) · ${source}, ${year}`;
}
