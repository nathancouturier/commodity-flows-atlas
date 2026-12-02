/**
 * The Guide of the About window: what the screen, the Controls panel, the legend, the units, the map, the pages, Prices and History, the phone and
 * tablet layouts and the keyboard say, in plain indicative sentences. Each sentence about a gesture, a button or a layout was tried in the browser when it was written.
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
  /** what the entry describes: `topbar:<label>`, `place:<name>`, `dropdown:<name>`, `legend:<name>`, `units:<name>`, `map:<name>`, `page:<name>`, `prices:<name>`, `history:<name>`, `phone:<name>`, `tablet:<name>` or `key:<name>` */
  covers?: string;
  /** the keys the entry describes (the keyboard section), by the name a keydown event gives them: 'Escape', 'ArrowUp', 'Enter', '/'; the space bar is 'Space' */
  keys?: string[];
  /** true when no handler of the atlas holds these keys: the browser or the map library gives them (guide-keys.test.mjs checks every other key against the source) */
  native?: boolean;
  /** sentences printed as an ordered list under the text: what a key does first, second, and so on */
  steps?: string[];
}

/** How a key is written on its cap, when that differs from its name. */
export const KEY_CAP: Record<string, string> = {
  Escape: 'Esc',
  ArrowUp: '↑',
  ArrowDown: '↓',
  ArrowLeft: '←',
  ArrowRight: '→',
  PageUp: 'Page Up',
  PageDown: 'Page Down',
};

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
        text: 'Freight is listed here: the Freight header shows every route, and each vessel class shows its routes, with those of the other classes of its family, and opens its page. On the Freight view a row for the Freight market now page appears just below this dropdown.',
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
        text: 'While a year of the History timeline is open and the Infrastructure layer is on, the legend adds a line about the assets that are not open yet.',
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
        text: 'A unit is a base, optionally followed by a symbol that names what is counted: “kt Cu” counts copper in thousand tonnes. Uranium is written “tU”, tonnes of uranium, with no space.',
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
        text: 'The wheel zooms the map, and so does a double-click or, on a touch screen, a pinch. A double-click over a country also opens the page of the country, as a click does. The zoom buttons zoom in and out.',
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
        text: 'Clicking a country opens its page and isolates it: only its lanes, routes and assets stay drawn. The Close details button, or a click on empty sea, closes the page and returns the whole map.',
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
        text: 'The header of a page holds Copy link, which copies the address of the page, Copy citation, which copies the name of the page, the sources of the blocks open on it, its address and the date of access, and Report an error on this page, which opens a GitHub issue form with the address of the page. The Close details button closes the page.',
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
        text: 'The price explorer is a drawer along the bottom edge with a chart of the series chosen: the Add series button opens a picker with a search field, up to a limit that the button shows when it is reached. The range buttons and a drag across the chart zoom it, and a double-click shows the whole series. Under the chart are the last value, the change, the low and the high of the range shown, a readout that follows the pointer or the date typed in the Date field, and a note on what each price measures.',
        covers: 'prices:drawer',
      },
      {
        id: 'history:controls',
        term: 'History timeline',
        text: 'The History timeline is a bar along the bottom edge with a year slider and ticks for the events. The Play animation button steps through the years up to the last year of the flow data, and the Pause animation button stops it; the Previous event and Next event buttons step through the ticks and open the page of each event. It shares the bottom edge with the price explorer, and opening one closes the other.',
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
  {
    id: 'keyboard',
    title: 'Keyboard',
    entries: [
      {
        id: 'key:slash',
        term: 'Slash',
        text: 'The slash key moves the focus to the Search field from anywhere that is not a field itself, and on a phone it opens the search over the top of the screen. In a field it types a slash. It does nothing while the About window is open or with Control, Alt or Meta held.',
        covers: 'key:slash',
        keys: ['/'],
      },
      {
        id: 'key:escape',
        term: 'Escape',
        text: 'Escape closes one layer for each press and gives the focus back to the control that opened it, where there is one. Which layer closes depends on where the focus is.',
        covers: 'key:escape',
        keys: ['Escape'],
        steps: [
          'In the Search field it clears the field and the kind chosen, closes the list and leaves the field. A page or a price explorer behind it stays open. On a phone it closes the search from the field, from Cancel and from the kind chip alike.',
          'In the About window it closes the window and nothing behind it. On the Quality tab an open reason closes first and the window with the next press.',
          'In a Controls dropdown it folds that dropdown. A page or a price explorer behind it stays open.',
          'Anywhere else it closes the layers one for each press, in this order: the series picker of the price explorer, the price explorer, the page, the History timeline. With the price board open, the board closes first.',
        ],
      },
      {
        id: 'key:search',
        term: 'In the Search field',
        text: 'The down and up arrow keys move through the list. With a result active, Enter opens it: a kind lists its entries and any other result opens its page. Backspace in an empty field leaves the kind chosen and returns to the list of kinds.',
        covers: 'key:search',
        keys: ['ArrowDown', 'ArrowUp', 'Enter', 'Backspace', 'Escape'],
      },
      {
        id: 'key:about-tabs',
        term: 'In the About window',
        text: 'With the focus on a tab, the left and right arrow keys move to the previous and the next tab and wrap around at the ends, Home goes to the first tab and End to the last. Tab and Shift+Tab stay inside the window: from its last control the focus goes to its first, and the other way round.',
        covers: 'key:about-tabs',
        keys: ['ArrowLeft', 'ArrowRight', 'Home', 'End', 'Tab'],
      },
      {
        id: 'key:sheet',
        term: 'On a sheet handle',
        text: 'On a phone, with the focus on the handle of the Controls sheet or of a page, the up arrow key raises the sheet by one height and the down arrow key lowers it, between minimised, half height and full height, and it stops at each end.',
        covers: 'key:sheet',
        keys: ['ArrowUp', 'ArrowDown'],
      },
      {
        id: 'key:chokepoint',
        term: 'On a chokepoint marker',
        text: 'On a chokepoint marker of the map, Enter and Space both open its page, and the map moves to the passage. Space does not scroll the screen.',
        covers: 'key:chokepoint',
        keys: ['Enter', 'Space'],
      },
      {
        id: 'key:year',
        term: 'On the Year slider',
        text: 'The slider takes the keys a browser gives a range input: the left and down arrow keys set an earlier year and the right and up arrow keys a later one, Page Down and Page Up move by a larger step, Home sets the first year and End the last. The address holds the year set. Escape closes the timeline from the slider.',
        covers: 'key:year',
        keys: ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End'],
        native: true,
      },
      {
        id: 'key:map',
        term: 'On the map',
        text: 'With the map focused, the arrow keys pan it and the plus and minus keys zoom in and out. With Shift held, the left and right arrow keys rotate the map and the up and down arrow keys tilt it.',
        covers: 'key:map',
        keys: ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', '+', '-', 'Shift'],
        native: true,
      },
      {
        id: 'key:tab',
        term: 'Tab',
        text: 'Tab and Shift+Tab move the focus through the screen in this order: the link “Skip to controls”, the top bar, the Controls, the page and the price explorer or the timeline when they are open, the link “Skip map markers”, the map with its markers and, when the countries are coloured, the labels of their shares, the zoom buttons, the Reset view button and the legend. “Skip to controls” moves the focus to the Controls panel and “Skip map markers” moves it past the markers to the zoom buttons.',
        covers: 'key:tab',
        keys: ['Tab'],
      },
      {
        id: 'key:page-focus',
        term: 'Focus on a new page',
        text: 'A page opened with Enter on a Search result takes the focus to its heading once it has loaded, even when it loads late, so that the next Tab reads the page. A page opened with Enter or Space on a chokepoint marker, and the price explorer and the History timeline opened with Enter or Space on their buttons, take the focus when they arrive, even when they arrive late. None of them takes it if the focus has moved elsewhere in the meantime. A page, the price explorer or the timeline opened by a click does not move the focus.',
        covers: 'key:page-focus',
        keys: ['Enter', 'Space'],
      },
      {
        id: 'key:status',
        term: 'Status line',
        text: 'A line that is not drawn on the screen tells a screen reader what a choice did: the commodity or the family chosen, the Freight view, the vessel classes chosen, a country isolated or released, a change of the colouring of the countries, and a page that a click opened. It speaks after a click, after a press on the screen, after a move back or forward through the browser’s history and after Enter, Space, an arrow key or Escape, and only for a change that follows within a moment. It says nothing when the page loads, and nothing for the year, a hover, the closing of a page other than a country’s, or a page opened with Enter or Space, whose heading takes the focus and is read.',
        covers: 'key:status',
        keys: ['Enter', 'Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Escape'],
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
