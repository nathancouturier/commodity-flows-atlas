/**
 * The customs product groups of each atlas commodity and the names of the groups that a commodity page splits (the Route finder, the lane chips and
 * the route pages read them). Pure data with no import, so that the app (`freight.ts` re-exports both tables) and a node test or the page generator read
 * the same tables.
 */

/** Customs product groups with lanes, per atlas commodity id. */
export const LANE_GROUPS: Record<string, string[]> = {
  'crude-oil': ['crude-oil'],
  'refined-products': ['refined-products'],
  lng: ['lng'],
  lpg: ['lpg'],
  'thermal-coal': ['coal'],
  'met-coal': ['coal', 'coke'],
  'iron-ore': ['iron-ore'],
  steel: ['steel'],
  copper: ['copper-ore', 'copper-refined'],
  aluminium: ['aluminium'],
  bauxite: ['bauxite', 'alumina'],
  nickel: ['nickel-ore', 'nickel-int', 'nickel-fe'],
  lithium: ['spodumene', 'lithium'],
  zinc: ['zinc-ore', 'zinc-metal'],
  lead: ['lead-ore', 'lead-metal'],
  tin: ['tin-metal', 'tin-ore'],
  cobalt: ['cobalt'],
  'rare-earths': ['rare-earths'],
  manganese: ['manganese'],
  chromium: ['chromium-ore'],
  'ferro-alloys': ['ferro-chromium', 'ferro-manganese', 'silico-manganese', 'ferro-silicon'],
  'ferrous-scrap': ['ferrous-scrap'],
  'pig-iron': ['pig-iron', 'dri'],
  wheat: ['wheat'],
  corn: ['corn'],
  soybeans: ['soybeans'],
  soymeal: ['soymeal'],
  soyoil: ['soyoil'],
  rice: ['rice'],
  sugar: ['sugar'],
  coffee: ['coffee'],
  cocoa: ['cocoa'],
  cotton: ['cotton'],
  'palm-oil': ['palm-oil'],
  rapeseed: ['rapeseed', 'rapeseed-oil', 'rapeseed-meal'],
  barley: ['barley'],
  sorghum: ['sorghum'],
  sunflower: ['sunflower-seed', 'sunflower-oil', 'sunflower-meal'],
  pulses: ['pulses'],
  potash: ['potash', 'potassium-sulphate'],
  phosphate: ['phosphate-rock', 'dap', 'monoammonium-phosphate', 'superphosphates', 'phosphoric-acid'],
  urea: ['urea', 'ammonia', 'ammonium-nitrate', 'ammonium-nitrate-limestone', 'uan', 'ammonium-sulphate'],
  sulphur: ['sulphur'],
  npk: ['npk', 'npk-two-nutrient'],
};

/** Product names of the commodities that have two customs groups (the Route finder tells them apart). */
export const GROUP_LABEL: Record<string, string> = {
  'phosphate-rock': 'Phosphate rock',
  dap: 'DAP',
  'monoammonium-phosphate': 'MAP',
  superphosphates: 'Superphosphates',
  'phosphoric-acid': 'Phosphoric acid',
  potash: 'Potassium chloride',
  'potassium-sulphate': 'Potassium sulphate (SOP)',
  urea: 'Urea',
  ammonia: 'Ammonia',
  'ammonium-nitrate': 'Ammonium nitrate',
  'ammonium-nitrate-limestone': 'Ammonium nitrate with limestone',
  npk: 'NPK (three nutrients)',
  'npk-two-nutrient': 'Two-nutrient compounds',
  uan: 'UAN solution',
  'ammonium-sulphate': 'Ammonium sulphate',
  rapeseed: 'Rapeseed',
  'rapeseed-oil': 'Rapeseed, canola & mustard oil',
  'rapeseed-meal': 'Rapeseed meal',
  'sunflower-seed': 'Sunflower seed',
  'sunflower-oil': 'Sunflower & safflower oil',
  'sunflower-meal': 'Sunflower meal',
  coke: 'Coke and semi-coke',
  'pig-iron': 'Pig iron',
  dri: 'Direct-reduced iron & spongy iron',
  'chromium-ore': 'Chromium ore',
  'ferrous-scrap': 'Ferrous scrap',
  'ferro-chromium': 'Ferro-chromium',
  'ferro-manganese': 'Ferro-manganese',
  'silico-manganese': 'Silico-manganese',
  'ferro-silicon': 'Ferro-silicon',
  'copper-ore': 'Copper concentrate',
  'copper-refined': 'Refined copper',
  bauxite: 'Bauxite',
  alumina: 'Alumina',
  'nickel-ore': 'Nickel ore',
  'nickel-int': 'Nickel intermediates',
  'nickel-fe': 'Ferro-nickel & NPI',
  spodumene: 'Spodumene concentrate (Atlas estimate)',
  lithium: 'Lithium carbonate & hydroxide',
  'zinc-ore': 'Zinc concentrate',
  'zinc-metal': 'Unwrought zinc',
  'lead-ore': 'Lead concentrate',
  'lead-metal': 'Unwrought lead',
  'tin-metal': 'Unwrought tin',
  'tin-ore': 'Tin concentrate',
};

/**
 * The name of a customs group that is named by itself, away from its commodity page: its product name, or "Coal (all types)" for the group of the two coal pages, because the customs codes
 * do not separate thermal from metallurgical coal. Undefined for a group that is the whole of its commodity, which then has the name of the commodity. Coal is not in GROUP_LABEL: the names
 * of that table tell apart the groups of one page.
 */
export const groupTitle = (g: string): string | undefined => (g === 'coal' ? 'Coal (all types)' : GROUP_LABEL[g]);

/**
 * The trade that a share of a route is a share of: the customs group `g` that was counted (alumina and DAP are not bauxite and phosphate rock), else the commodity, of which `name` is the
 * name. The shares of both coal pages are computed on all coal; coke has its own group.
 */
export const shareOf = (k: string, g: string | undefined, name: string): string =>
  (k === 'thermal-coal' || k === 'met-coal') && g !== 'coke' ? groupTitle('coal')! : (g && GROUP_LABEL[g]) || name;
