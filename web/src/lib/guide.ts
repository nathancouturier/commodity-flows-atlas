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
  /** true when the entry is about any key, whichever it is: it lists none, and the file that hears the key compares none (guide-keys.test.mjs) */
  anyKey?: boolean;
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
        text: 'Search finds commodities, countries, lanes, freight routes, chokepoints, vessel classes, companies, infrastructure, ports of the lanes, events and price series. The French names of commodities, countries, chokepoints and vessel classes work too, with or without accents. Among results that match equally well, the largest tonnage comes first. When the atlas has no page for a word, a line above the results says so. With the field focused and empty it lists these kinds with their counts. It is a field at the top of a desktop screen and a button on a phone.',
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
        text: 'Switches turn layers of the map on and off, each with the description below. Every layer is on at the start.',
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
        text: 'A unit is a base, optionally followed by a symbol, or a word, that names what is counted: “kt Cu” counts copper in thousand tonnes and “Mt alumina” counts alumina in million tonnes. Uranium is written “tU”, tonnes of uranium, with no space.',
        covers: 'units:reading',
      },
      {
        id: 'units-prices',
        term: 'Reading a price unit',
        text: 'In the price explorer a unit is a currency, a slash and a quantity: “USD/bbl” is US dollars per barrel and “US cents/lb” is US cents per pound. An index states its base period in brackets, a real price states the year of its dollars in brackets, and a deviation names what it deviates from.',
        covers: 'units:prices',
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
        text: 'Clicking a lane, a route, an asset or a chokepoint opens its page, which replaces the page open before it. A click on empty sea closes the page open. When that page is the one of the commodity chosen, or when no page is open, the click also clears the commodity, and the map shows all of them again.',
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
        text: 'The address of the browser holds the view: the page open, the commodity or family, the colouring of the countries, the year, the vessel classes, the route finder’s question and, for the price explorer, the series charted, the period in view, the date looked up, the switches Index to 100, Real prices, Log scale and 12-month average, the unit chosen for a series and the currency. A link opens the same page and map; the layer switches and the About window are not part of it.',
        covers: 'page:link',
      },
      {
        id: 'page:source',
        term: 'Sources',
        text: 'A figure on a page has its source and its year in the line under it or under its block.',
        covers: 'page:source',
      },
      {
        id: 'page:folds',
        term: 'Folded blocks',
        text: 'The page of a commodity, and that of a passage that the atlas routes cargo through, begin with the key figures, the largest exporters and importers and the main lanes, or the main flows of a commodity with no lanes. The blocks under them are folded: the title of a folded block carries an arrow and is a button that opens and closes it. A note shared by several figures of a page is printed once.',
        covers: 'page:folds',
      },
      {
        id: 'page:monthly-lane',
        term: 'Latest months on a lane page',
        text: 'The block Latest months charts what the reporting country at an end of the lane declared in its customs statistics, month by month, to its latest month. A lane declared from one side has bars. A lane declared from both sides has a line for the importer and a dashed line for the exporter. The cells under each reporter are Last 12 months, the base year as the same reporter declared it, marked same source, and Change, the first against the second; each figure is the sum of the months of its window that have a record, and when a month of the window has none the cell says how many have one, under the figure, while a window with no record reads none recorded, never a zero. The change is given only when both windows have a month with a record, and its title says how many months each holds. The months with no quantity recorded are named by a line under the chart on a lane declared from one side, and on a lane declared from both sides by a line under the strip of each, which carries the reporter’s name. Where the base year as declared lies outside the usual range around the CEPII BACI figure of the pair, a line under the strip gives the ratio and does not establish why, or says what the warning on the pair says of that figure. The readout above the chart names the figure of each reporter for the month under the pointer or a touch, and for the latest month otherwise. A table of the months of the chart, with a column naming the months that have no quantity recorded, is held for a screen reader. Where the reporter’s exports count goods of foreign origin shipped out again, which the Census Bureau records apart, a line under the figures says that they are not counted and gives the year’s totals of those goods and of the domestic exports, to all destinations. A figure that is a volume converted to tonnes by the atlas is an Atlas estimate and is printed with its first digits only, and so is its change, which is computed from the sums before they are rounded. When the latest months cannot be loaded, the block says so. The figures are the reporter’s own: they are not reconciled with the other side’s and are not added to the yearly flow.',
        covers: 'page:monthly-lane',
      },
      {
        id: 'page:monthly-table',
        term: 'Latest months on a commodity page',
        text: 'The fold Latest months, as declared is closed on opening. For each customs group of the page it holds a table of the largest partners of the bloc, as the reporter declared them, with the columns Origin or Destination, 24 months, Last 12 months, the base year as declared (headed with the year and “same source” where the figures are Atlas estimates of a converted volume) and Change. The table of the bloc lists at most twelve origins, the largest of the Last 12 months among those whose imports reach 1 kt over the months of the file. A figure is the sum of the months with a record, with the count of its months that have a record under it when a month of the window has none; a window with no record at all reads none recorded, with no count under it, never a zero. A dagger beside a partner’s name marks a partner whose net weights UN Comtrade estimated in part, as the line under the table says. A double dagger beside the base-year figure marks a partner whose base-year figure lies outside the usual range around the CEPII BACI figure of the pair; the line under the table says so and that the atlas does not establish why, or what the warning on the pair says of that figure, and the hover text of the mark gives the figures. On a phone the base-year column is left out, and with it that mark and its line. Where the reporter’s exports count goods of foreign origin shipped out again, which the Census Bureau records apart, a line under the table says that they are not counted and gives the year’s totals of those goods and of the domestic exports, to all destinations. The rows run from the largest partner of the Last 12 months column down, those with no record after the others, and the table stops at the first rows until the Show all button, which counts the rows, lists every one and then reads Show fewer. A group with more than one reporter has a chip for each in the group Reporter, named by the reporter and by its flow, imports or exports; the chip pressed is the reporter whose declarations the table gives. When the latest months of a group cannot be loaded, the block says so and the other groups are still printed. The partners are never added together.',
        covers: 'page:monthly-table',
      },
      {
        id: 'page:monthly-country',
        term: 'Country names in the monthly blocks',
        text: 'In the block of a lane page the name of the reporting country, and in the table of a commodity page the name of each partner, is a button that opens the page of that country. That page replaces the page open before it, and the browser’s Back button returns to the page the name was in, with the fold closed again.',
        covers: 'page:monthly-country',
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
        text: 'The price explorer is a drawer along the bottom edge with a chart of the series chosen. A chip above the chart names each series with its unit as shown, and the chip of a series drawn against the right axis carries an R. The chip pressed marks the series that the Seasonal pattern fold describes, and the cross on a chip, present while another series is charted, removes its series. The Add series button opens a picker with a search field, up to a limit that the button shows when it is reached. A series in the picker’s list is added to the chart, and one already marked is removed. The group Spreads and ratios holds series that the atlas computes from published series, with the series and the operation in the line that describes them. The range buttons and a drag across the chart zoom it, and a double-click shows the whole series. The Date field and its Go button take a year, a quarter, a month or a day and read that date in the readout. The line under the chart names the source, and the information icon at its end opens the notes on the chart. The Full height button gives the explorer the room from the top bar to the bottom edge, and a second press gives its height back; a phone has no such button, as the explorer already takes that room. The Close price explorer button, at the top right, closes the drawer.',
        covers: 'prices:drawer',
      },
      {
        id: 'prices:stats',
        term: 'Statistics and readout',
        text: 'Beside the chart, the statistics give, for the range in view, the last value, the change since the start of the range, the low and the high, each with its date and in the unit as shown, and a row of them for each series when several are charted. A single series adds a Volatility tile, the annualised standard deviation of the log returns between consecutive observations, which reads a dash and says why when the range holds no figure. The Seasonal pattern fold, closed on opening, gives the index of each calendar month against the year’s level, and says when it has none, and why: for an annual series, for a deviation from a trend or an average, which crosses zero, for a range that is too short, for a monthly value at or below zero in or beside the range, or for a calendar month with too few usable values. A pointer or a touch over the line of the fold reads the index of the nearest month. The readout under it follows the pointer or the date typed in the Date field, and names for each series the date, the value and its source.',
        covers: 'prices:stats',
      },
      {
        id: 'prices:switches',
        term: 'Options',
        text: 'The Options button opens a window with the switches and, under them, the unit and the currency; the button is coloured while something in the window differs from how the explorer opens. Index to 100 gives every series the same value at the start of the range in view, names that date in the notes on the chart so that series in different units share one axis, and leaves the readout and the statistics in the native units. It is on by itself, and greyed, when the series have more units than the chart has axes, and greyed for a deviation from a trend. Log scale spaces the vertical axis by percentage change and is greyed while a charted value is zero or negative. Real prices replaces each series by its annual average in constant dollars of a base year, and is greyed unless every charted series has one; while it is on the 12-month average is greyed and the window offers no unit and no currency. 12-month average draws, as a dashed line for each series, the mean of its values over the twelve months ending at each date (for a daily series, over the 365 days ending there), and is greyed for annual series. Events shows or hides the markers of the freight and market events, and a marker opens the page of its event. The address carries every switch but Events.',
        covers: 'prices:switches',
      },
      {
        id: 'prices:units',
        term: 'Units',
        text: 'The Unit section of the Options window shows, for each charted series that has other units of its market, the unit as published and the alternatives; a choice converts the series and prints under the row the factor, with the source that gives it, and its kind, a definition or a convention, or for an assumption the sentence that says so. As published means the unit and the currency of the source, with no conversion by the atlas. A sentence takes the place of the Unit and Currency sections while Real prices is on, and when no charted series has another unit or a currency to offer, as a deviation from a trend has none. The window closes when the Price board opens. On a phone the window spans the drawer. The address carries the unit chosen for a series.',
        covers: 'prices:units',
      },
      {
        id: 'prices:currency',
        term: 'Currency',
        text: 'The Currency section of the Options window offers USD, as published, and EUR, CNY, JPY, INR, AUD and BRL. A code converts each monthly series in US dollars on the chart at the monthly average rates of the European Central Bank, with the sentence of the source under the codes; the line under the chart and the notes name the bank and say that the atlas modified the rates. A daily series, an annual series and a series whose unit is not a US dollar price stay as they are, and are listed under the codes as not converted. The codes are greyed while no charted series is a monthly price in US dollars. The address carries the currency.',
        covers: 'prices:currency',
      },
      {
        id: 'prices:board',
        term: 'Price board',
        text: 'The Price board button replaces the chart with a table of the daily and monthly series of the atlas. A row gives the unit and the frequency of a series, its last value with the date, its change over a week for a daily series, a month, a quarter, the year to date and a year, and a bar for where the last value stands between the low and the high of the last year. The family buttons narrow the table, the Sort by field and the column headings order it, and the name of a series opens that series alone on the chart, closes the board and, when it was chosen with Enter, gives the focus to the price explorer. The Back to chart button and the Close the price board button return to the chart. A line under the table says that annual series and series their publisher stopped are left out, and where they open.',
        covers: 'prices:board',
      },
      {
        id: 'prices:csv',
        term: 'CSV',
        text: 'The CSV button downloads the series charted, over the range in view, with the source and the licence of each, as published: never indexed and never converted. Where the licence of a source states no permission to reuse its data, the button leaves that series out and reads CSV with the number offered and the number charted. When no charted series may be offered, the button is greyed, and a line of the notes that begins No download names the source.',
        covers: 'prices:csv',
      },
      {
        id: 'prices:basis',
        term: 'What the price measures',
        text: 'Under the readout, the block What the price measures (What the series measures when a charted series is a unit value or an index, which is not a price) describes each charted series: what it is, the changes of basis that thin lines on the chart mark, the years whose monthly values are all identical that grey bands mark, and the months that the source estimates, amber bands. Where a price is quoted at a place that has a page of its own, a line Quoted at names the place, and its name opens the page of the asset. The notes on the chart give each series its source, unit, frequency and first and last month.',
        covers: 'prices:basis',
      },
      {
        id: 'prices:late',
        term: 'Late series',
        text: 'A series whose source has published nothing new by the date it is due is marked late: the line under the chart says “late: no new value yet”, and its row on the Price board and the key figure of its commodity page carry the word late. No scheduled job reads the monthly prices of the IMF: their line says when they were fetched and, once late, that they have not been fetched again since that day.',
        covers: 'prices:late',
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
          'In a Controls dropdown it folds that dropdown. A series picker, a window of the price explorer, the explorer itself or a page behind it stays open.',
          'Anywhere else it closes the layers one for each press, in this order: the series picker of the price explorer, its Options or notes window, the price board, the price explorer, the page, the History timeline.',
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
        text: 'A page opened with Enter on a Search result takes the focus to its heading once it has loaded, even when it loads late, so that the next Tab reads the page, and a price series chosen the same way takes the focus to the price explorer, whether the explorer was closed or already open. A page opened with Enter or Space on a chokepoint marker or on a row of another page, and the price explorer and the History timeline opened with Enter or Space on their buttons, take the focus when they arrive, even when they arrive late. None of them takes it if the focus has moved elsewhere in the meantime. A page, the price explorer or the timeline opened by a click does not move the focus.',
        covers: 'key:page-focus',
        keys: ['Enter', 'Space'],
      },
      {
        id: 'key:status',
        term: 'Status line',
        text: 'A line that is not drawn on the screen tells a screen reader what a choice did: the commodity or the family chosen, the Freight view, the vessel classes chosen, a country isolated or released, a change of the colouring of the countries, and a page that a click opened. It speaks after a click, after a press on the screen, after a move back or forward through the browser’s history and after Enter, Space, an arrow key or Escape, and only for a change that follows within a moment. It says nothing when the page loads, and nothing for the year, a hover, the closing of a page other than a country’s, a choice made in the price explorer, or a page opened with Enter or Space, whose heading takes the focus and is read.',
        covers: 'key:status',
        keys: ['Enter', 'Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Escape'],
      },
      {
        id: 'key:moving',
        term: 'While something moves',
        text: 'The mark of the atlas draws itself as the atlas opens, and again and again while a page loads. Other movements play once and stop: the lanes and the freight routes of the map are drawn from port to port when they first appear and when a commodity is chosen, the drawing of a ship runs a lane whose page opens, the passages with an active disruption pulse, and the lines of the price explorer are drawn from left to right. Any key ends a movement at once, as a click, a touch and the wheel do, and does what it does at any other time.',
        covers: 'key:moving',
        anyKey: true,
      },
    ],
  },
];

/** The bases of the units of the atlas. "thousand", "million" and "billion" are the standard expansions of k, M and b, not figures of a source. */
export const UNIT_BASE: Record<string, string> = {
  t: 'tonnes',
  kt: 'thousand tonnes',
  Mt: 'million tonnes',
  Mtpa: 'million tonnes a year',
  GW: 'gigawatts',
  'kb/d': 'thousand barrels a day',
  'mb/d': 'million barrels a day',
  bcm: 'billion cubic metres',
  'bcf/d': 'billion cubic feet a day',
  Gbbl: 'billion barrels',
};

/** The symbol after a base, or a word where the thing counted has no symbol ("alumina"): what is counted. */
export const UNIT_SYMBOL: Record<string, string> = {
  Cu: 'copper',
  Fe: 'iron',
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
  alumina: 'alumina (aluminium oxide)',
};

/** A base, then optionally one space and one symbol: made from the keys of UNIT_BASE, so a base added to the table is read at once. */
const UNIT_FORM = new RegExp(`^(${Object.keys(UNIT_BASE).sort((a, b) => b.length - a.length).map((k) => k.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')).join('|')})(?: (\\S+))?$`);

/**
 * A unit as the atlas writes it, in a base and a symbol: "Mt" is a base, "kt Cu" a base and a symbol. "tU" is the one form with no space (tonnes of
 * uranium). Anything else is not a unit of the tables: null. The symbol is returned as written, whether or not UNIT_SYMBOL holds it.
 */
export function splitUnit(unit: string): { base: string; symbol: string | null } | null {
  if (unit === 'tU') return { base: 't', symbol: 'U' };
  const m = UNIT_FORM.exec(unit);
  return m ? { base: m[1], symbol: m[2] ?? null } : null;
}

/** The quantity after the slash of a price unit of the price explorer ("USD/bbl"): the standard expansion of the symbol, not a figure of a source. */
export const PRICE_PER: Record<string, string> = {
  bbl: 'barrel',
  bu: 'bushel',
  dmtu: 'dry metric ton unit',
  'dry t': 'dry tonne',
  g: 'gram',
  gal: 'gallon',
  kg: 'kilogram',
  lb: 'pound',
  MMBtu: 'million British thermal units',
  mtu: 'metric ton unit',
  MWh: 'megawatt hour',
  'short ton': 'short ton',
  t: 'tonne',
  'troy oz': 'troy ounce',
};

/** A unit of a price series: a currency (USD, US cents), a slash and a quantity, with `(…dollars)` after it for a real price. Null for an index, a deviation and the other units that carry no quantity. */
export function splitPriceUnit(unit: string): { money: string; per: string } | null {
  const m = /^(USD|US cents)\/(.+?)(?: \(\d{4} dollars\))?$/.exec(unit);
  return m ? { money: m[1], per: m[2] } : null;
}
