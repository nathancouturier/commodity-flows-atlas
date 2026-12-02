/**
 * The Guide of the About window: what the screen, the Controls panel, the legend, the units, the map, the pages, Prices and History, and the phone and
 * tablet layouts say, in plain indicative sentences. Each sentence about a gesture, a button or a layout was tried in the browser when it was written.
 * The module
 * imports nothing, so Node runs the TypeScript file as it is (the test reads it by its path). Each hand-written entry names what it describes in
 * `covers`; guide.test.mjs builds the list of what exists from the source files and requires an entry for each. The lists that the interface
 * already holds (the layers, the infrastructure types, the colour options, the families, the legend's own words) are not typed here: AboutGuide
 * prints them from the constants themselves.
 */

export interface GuideEntry {
  id: string;
  term: string;
  text: string;
  /** what the entry describes: `topbar:<label>`, `place:<name>`, `dropdown:<name>`, `legend:<name>`, `units:<name>`, `map:<name>`, `page:<name>`, `prices:<name>`, `history:<name>`, `phone:<name>` or `tablet:<name>` */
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
  {
    id: 'map',
    title: 'On the map',
    entries: [
      {
        id: 'map:pan',
        term: 'Panning',
        text: 'Dragging the map with the mouse pans it, and so does dragging with one finger.',
        covers: 'map:pan',
      },
      {
        id: 'map:zoom',
        term: 'Zooming',
        text: 'The wheel zooms the map, and so does a double-click or, on a touch screen, a pinch. The zoom buttons zoom in and out.',
        covers: 'map:zoom',
      },
      {
        id: 'map:reset',
        term: 'Reset view',
        text: 'The Reset view button, under the zoom buttons, returns the map to the whole trading world.',
        covers: 'map:reset',
      },
      {
        id: 'map:scale',
        term: 'Scale bar',
        text: 'A scale bar in nautical miles appears under the Reset view button when the map is zoomed in far enough.',
        covers: 'map:scale',
      },
      {
        id: 'map:rotation',
        term: 'Rotation and tilt',
        text: 'Dragging with the mouse does not rotate or tilt the map, and twisting a pair of fingers does not rotate it. Dragging up or down with a pair of fingers tilts it, and so do the arrow keys held with Shift when the map is focused, which also rotate it. The Reset view button removes a rotation but leaves a tilt.',
        covers: 'map:rotation',
      },
      {
        id: 'map:country',
        term: 'Country',
        text: 'Clicking a country opens its page and isolates it: only its lanes, routes and assets stay drawn. Close details, or a click on empty sea, closes the page and returns the whole map.',
        covers: 'map:country',
      },
      {
        id: 'map:click',
        term: 'Clicking',
        text: 'Clicking a lane, a route, an asset or a chokepoint opens its page, which replaces the page open before it.',
        covers: 'map:click',
      },
      {
        id: 'map:hover',
        term: 'Tooltips',
        text: 'Hovering over a country, a lane, a route, an asset or a chokepoint shows a tooltip that names it and carries the source and the year of any figure it states. On a touch screen a tap does what a click does and shows no tooltip.',
        covers: 'map:hover',
      },
    ],
  },
  {
    id: 'pages',
    title: 'Pages',
    entries: [
      {
        id: 'page:actions',
        term: 'Page actions',
        text: 'The header of a page holds Copy link, which copies the address of the page, Copy citation, which copies the name of the page with the sources of the blocks open on it and its address, and Report an error on this page, which opens a GitHub issue form with the address of the page. Close details closes the page.',
        covers: 'page:actions',
      },
      {
        id: 'page:link',
        term: 'Address',
        text: 'The address of the browser holds the view: the page open, the commodity or family, the colouring of the countries, the year, the vessel classes, the route finder’s question and the price series charted. A link opens the same page and map; the layer switches and the About window are not part of it.',
        covers: 'page:link',
      },
      {
        id: 'page:source',
        term: 'Sources',
        text: 'A figure on a page has its source and its year in the line under it or under its block.',
        covers: 'page:source',
      },
    ],
  },
  {
    id: 'prices-history',
    title: 'Prices and History',
    entries: [
      {
        id: 'prices:drawer',
        term: 'Price explorer',
        text: 'The price explorer is a drawer along the bottom edge with a chart of the series chosen: Add series opens a picker with a search field, up to a limit that the button shows when it is reached. The range buttons and a drag across the chart zoom it, and a double-click shows the whole series. Under the chart are the last value, the change, the low and the high of the range shown, a readout that follows the pointer or the date typed in the Date field, and a note on what each price measures.',
        covers: 'prices:drawer',
      },
      {
        id: 'history:controls',
        term: 'History timeline',
        text: 'The History timeline is a bar along the bottom edge with a year slider and ticks for the events. Play animation steps through the years up to the last year of the flow data, and Pause animation stops it; Previous event and Next event step through the ticks and open the page of each event. It shares the bottom edge with the price explorer, and opening one closes the other.',
        covers: 'history:controls',
      },
      {
        id: 'history:year',
        term: 'Year',
        text: 'The Year slider sets the year the lanes show, and the address then holds it. The width of a lane is on the same scale for every year, as the hover text of the legend’s width key says. Closing the timeline removes the year, and the lanes return to the latest.',
        covers: 'history:year',
      },
    ],
  },
  {
    id: 'devices',
    title: 'Phone and tablet',
    entries: [
      {
        id: 'phone:sheets',
        term: 'Sheets',
        text: 'On a phone the Controls and the page are bottom sheets. A tap on the handle of a sheet cycles it through minimised, half height and full height, and a drag on the handle steps it. A page opens at half height over the Controls sheet, which comes back when the page closes and folds to its handle while the History timeline is open.',
        covers: 'phone:sheets',
      },
      {
        id: 'phone:charts',
        term: 'Charts on a phone',
        text: 'On a touch screen a tap on the price chart reads the value at that point in the readout.',
        covers: 'phone:charts',
      },
      {
        id: 'tablet:columns',
        term: 'Tablet',
        text: 'On a tablet the Controls are a column at the left and the page a column at the right, as on a desktop, and the legend starts open along the bottom edge. One page is open at a time, and while it is open the Controls fold into their button at the top left, which unfolds them again.',
        covers: 'tablet:columns',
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
