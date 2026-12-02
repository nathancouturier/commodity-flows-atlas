/**
 * The Guide of the About window: what the screen, the Controls panel, the legend and the units say, in plain indicative sentences. The module
 * imports nothing, so Node runs the TypeScript file as it is (the test reads it by its path). Each hand-written entry names what it describes in
 * `covers`; guide.test.mjs builds the list of what exists from the source files and requires an entry for each. The lists that the interface
 * already holds (the layers, the infrastructure types, the colour options, the families, the legend's own words) are not typed here: AboutGuide
 * prints them from the constants themselves.
 */

export interface GuideEntry {
  id: string;
  term: string;
  text: string;
  /** what the entry describes: `topbar:<label>`, `place:<name>`, `dropdown:<name>`, `legend:<name>` or `units:<name>` */
  covers?: string;
  /** the keys the entry describes (the keyboard section) */
  keys?: string[];
}

export interface GuideSection {
  id: string;
  title: string;
  entries: GuideEntry[];
}

export const GUIDE: GuideSection[] = [
  {
    id: 'screen',
    title: 'The screen',
    entries: [
      {
        id: 'topbar-name',
        term: 'Name',
        text: 'The name at the top left is a link to the address of the atlas. It returns to the opening view.',
        covers: 'topbar:name',
      },
      {
        id: 'topbar-search',
        term: 'Search',
        text: 'Search finds commodities, countries, freight routes, chokepoints, vessel classes, companies, infrastructure, ports of the lanes, events and price series. With the field focused and empty it lists these kinds with their counts. It is a field at the top of a desktop screen and a button on a phone.',
        covers: 'topbar:Search',
      },
      {
        id: 'topbar-prices',
        term: 'Prices',
        text: 'Prices opens the price explorer, which charts the price series of the atlas. The same button closes it.',
        covers: 'topbar:Prices',
      },
      {
        id: 'topbar-history',
        term: 'History',
        text: 'History opens the History timeline: a line of years with a tick for each event. The same button closes it.',
        covers: 'topbar:History',
      },
      {
        id: 'topbar-about',
        term: 'About',
        text: 'About opens this window.',
        covers: 'topbar:About',
      },
      {
        id: 'place-controls',
        term: 'Controls',
        text: 'Controls is the panel at the top left of a desktop screen. The commodity, the freight routes, the route finder, the layers and the colouring of the countries are chosen there. On a phone it is a bottom sheet.',
        covers: 'place:controls',
      },
      {
        id: 'place-legend',
        term: 'Legend',
        text: 'The legend is at the bottom left of a desktop screen and describes only what the map draws at that moment. On a phone its button sits at the top left and the legend is folded until it is opened.',
        covers: 'place:legend',
      },
      {
        id: 'place-map',
        term: 'Map',
        text: 'The map fills the screen. Its zoom buttons and the Reset view button are at the top right.',
        covers: 'place:map',
      },
      {
        id: 'place-page',
        term: 'Page',
        text: 'Choosing a commodity, a country, a route, a chokepoint, an asset or another item opens its page. On a desktop screen the page is on the right; on a phone it is a bottom sheet.',
        covers: 'place:page',
      },
    ],
  },
  {
    id: 'controls',
    title: 'Controls',
    entries: [
      {
        id: 'dropdown-commodities',
        term: 'All commodities',
        text: 'The commodities are listed by family. A family header shows the whole family on the map. A commodity draws its flows, colours the countries by one of its measures and opens its page.',
        covers: 'dropdown:All commodities',
      },
      {
        id: 'dropdown-freight',
        term: 'Routes by vessel class',
        text: 'Freight is listed here: the Freight header shows every route, each vessel class shows its routes, with those of the other classes of its family, and opens its page, and on the Freight view the Freight market now page is listed too.',
        covers: 'dropdown:Routes by vessel class',
      },
      {
        id: 'dropdown-finder',
        term: 'Route finder',
        text: 'For a commodity and a pair of countries, the route finder gives the typical vessel class, the chokepoints crossed and the routes on that corridor.',
        covers: 'dropdown:Route finder',
      },
      {
        id: 'dropdown-layers',
        term: 'Map layers',
        text: 'Switches turn layers of the map on and off, each with the description below.',
        covers: 'dropdown:Map layers',
      },
      {
        id: 'dropdown-infrastructure',
        term: 'Infrastructure types',
        text: 'A chip for each type of asset hides or shows that type on the map. The list is there only while the Infrastructure layer is on, and it holds the types recorded for the commodity or family chosen.',
        covers: 'dropdown:Infrastructure types',
      },
      {
        id: 'dropdown-colour',
        term: 'Colour countries by',
        text: 'The countries are painted by their share of the world total of the commodity chosen, for the measure picked here. The legend names the measure, its unit, the source and the year. While no commodity is chosen every option but Off is greyed, and an option for which the commodity has no free country-level data is greyed and marked “no data”.',
        covers: 'dropdown:Colour countries by',
      },
    ],
  },
  {
    id: 'legend',
    title: 'Legend',
    entries: [
      {
        id: 'legend-gap',
        term: 'Lanes with no figure',
        text: 'A note counts the lanes that are not drawn for the year shown.',
        covers: 'legend:gap',
      },
      {
        id: 'legend-ramp',
        term: 'Colour ramp',
        text: 'When the countries are coloured, the ramp runs from the lowest to the highest share of the world total. Its caption has the form below, so that the measure, its unit, the source and the year are always named.',
        covers: 'legend:ramp',
      },
      {
        id: 'legend-rings',
        term: 'Status rings',
        text: 'A ring around the icon of an asset marks a status other than operating. An asset with no ring is operating or has no stated status.',
        covers: 'legend:rings',
      },
      {
        id: 'legend-history',
        term: 'History line',
        text: 'While a year of the History timeline is open, the legend adds a line about the assets that are not open yet.',
        covers: 'legend:history',
      },
    ],
  },
  {
    id: 'units',
    title: 'Units',
    entries: [
      {
        id: 'units-reading',
        term: 'Reading a unit',
        text: 'A unit is a base, optionally followed by a symbol that names what is counted: “kt Cu” counts copper in thousand tonnes.',
        covers: 'units:reading',
      },
    ],
  },
];

/** The bases of the units of the atlas. "thousand", "million" and "billion" are the standard expansions of k, M and b, not figures of a source. */
export const UNIT_BASE: Record<string, string> = {
  t: 'tonnes',
  kt: 'thousand tonnes',
  Mt: 'million tonnes',
  'kb/d': 'thousand barrels a day',
  bcm: 'billion cubic metres',
};

/** The symbol after a base: what is counted. */
export const UNIT_SYMBOL: Record<string, string> = {
  Cu: 'copper',
  Ni: 'nickel',
  Zn: 'zinc',
  Pb: 'lead',
  Mn: 'manganese',
  Mo: 'molybdenum',
  Li: 'lithium',
  Co: 'cobalt',
  Sn: 'tin',
  Ag: 'silver',
  Au: 'gold',
  U: 'uranium',
  S: 'sulphur',
  N: 'nitrogen',
  REO: 'rare-earth oxides',
  K2O: 'potassium oxide',
  KCl: 'potassium chloride',
  Cr2O3: 'chromium oxide',
};

/**
 * A unit as the atlas writes it, in a base and a symbol: "Mt" is a base, "kt Cu" a base and a symbol. "tU" is the one form with no space (tonnes of
 * uranium). Anything else is not a unit of the tables: null. The symbol is returned as written, whether or not UNIT_SYMBOL holds it.
 */
export function splitUnit(unit: string): { base: string; symbol: string | null } | null {
  if (unit === 'tU') return { base: 't', symbol: 'U' };
  const m = /^(t|kt|Mt|kb\/d|bcm)(?: (\S+))?$/.exec(unit);
  return m ? { base: m[1], symbol: m[2] ?? null } : null;
}
