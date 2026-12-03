/**
 * What the page says of the price series it has and does not have, one sentence a commodity, under the "Price history" button and in the
 * price drawer. A sentence is a statement of what the page holds, made of facts the sources state: the test that reads this file checks each
 * one against the index (a note that says "monthly" needs a monthly series of that commodity, one that says "No monthly series" none).
 *
 * Pure, with no import, so that a node test can load it; lib/prices.ts re-exports it, so the importers did not change.
 */

/** Commodities whose price series cover only part of what the page describes. */
export const PRICE_COVERAGE_NOTE: Record<string, string> = {
  pgm: 'Platinum monthly (World Bank). Palladium monthly (IMF). Rhodium: annual average price only (USGS).',
  uranium: 'Monthly price of uranium (IMF): the Nuexco restricted price.',
  cobalt: 'Monthly LME spot price (IMF, dollars per tonne). Annual averages in dollars per pound: US spot of cathode and LME cash (USGS).',
  steel: 'Producer price index of steel mill products, annual (USGS, United States): an index with a base, not a price in dollars. The sources the atlas reads give no steel series in dollars. No monthly series.',
  'met-coal': 'Annual unit value of the metallurgical coal the United States exports (EIA), all destinations and terminals together. The sources the atlas reads give no benchmark quotation of metallurgical coal.',
  // the metals pages: USGS annual averages, each one product of a page that holds more
  chromium: 'Annual average price of chromite ore (USGS, United States salient statistics). No monthly series.',
  'ferro-alloys': 'Annual average prices (USGS, United States salient statistics): ferro-chromium, per pound of chromium content, and 75% ferrosilicon, in US cents per pound of silicon. No free series for the other alloys.',
  'ferrous-scrap': 'Annual average price of No. 1 heavy melting scrap only, one grade of the scrap the tables count (USGS, United States). No monthly series.',
  molybdenum: 'Monthly price of roasted molybdenum concentrate, LME spot price (IMF, dollars per tonne). Annual average price of molybdic oxide (57% molybdenum content), in dollars per kilogram: USGS does not say whether the kilogram is of the oxide or of the molybdenum in it (United States).',
  graphite: 'Annual average import unit values of three kinds of natural graphite (USGS, United States): flake, lump and chip, and amorphous. No monthly series.',
  // the fertiliser pages hold more products than the Pink Sheet prices (M-022): the note says which ones have a free series
  phosphate: 'Monthly prices (World Bank): phosphate rock, DAP and TSP (triple superphosphate only; the superphosphate tables hold single and triple together, HS 310310). No free series for MAP or phosphoric acid.',
  urea: 'Monthly price (World Bank): urea. Annual average price of ammonia, free on board Gulf Coast, in US dollars per short ton (USGS, United States). No free series for ammonium nitrate, UAN or ammonium sulphate.',
  sulphur: 'Annual unit value of elemental sulphur, free on board mine or plant (USGS, United States). No monthly series.',
  potash: 'Monthly price (World Bank): potassium chloride only. No free series for potassium sulphate.',
  // the oilseed pages hold the seed, the oil and the meal (M-023): the price is the oil's
  rapeseed: 'Monthly price (World Bank): rapeseed oil only, the price of the oil and not of the seed. No free series for rapeseed seed or meal.',
  sunflower: 'Monthly price (World Bank): sunflower oil only, the price of the oil and not of the seed. No free series for sunflower seed or meal.',
};
