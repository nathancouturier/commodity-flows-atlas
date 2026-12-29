/**
 * The search field's index and what a result does. The index is built in the browser, the first time the field gets the
 * focus, from the catalogues the site loads anyway (commodities, countries, routes, chokepoints, vessel classes,
 * infrastructure) and small ones: the events, the price series, the ports of the lanes, the two company lists, the lanes with their
 * tonnage (searchTonnage.ts) and, when a country and a commodity are typed together, the pairs file of that commodity.
 *
 * A result does what the click on the map or on a list of the site does: the same selection, so the same link.
 * The names in French and the words of the trade with no page are in searchWords.ts; what a match is and the order of the results in searchMatch.ts.
 */
import { batch } from '@preact/signals';
import type { Chokepoint, Company, FreightEvent, Route, ShippingCompanies, VesselClass } from '../types';
import { commodities, commodityMeta, countries, countryName, isCountry, load, loadCatalogue } from './data';
import { FAMILY_LABEL } from './format';
import { GROUP_LABEL, LANE_GROUPS, SEGMENT_LABEL, finderCommodity, loadEvents, loadPairs, loadRoutes, loadChokepoints, loadVesselClasses, decodePairs, openVesselClass } from './freight';
import { isAnnualSeries, loadPriceIndex, openPrices, spreadMetas, FREQ_WORD, type PriceMeta } from './prices';
import {
  panelCollapsed, rfCommodity, rfDest, rfFrom, rfGroup, rfOrigin, routeFinderOpen, select, setFamily, family, commodity, vesselClasses, sheetSnap,
  companyFilter,
} from './store';
import { groupKinds, isAsk, isLink, madeOf, matchKind, nearest, norm, part, prepare, sought, tokens, unfinished, withCargoes, type FrenchWords, type KindGroup, type Matchable, type Part, type Searchable, type Tier } from './searchMatch';
import { assetMt, mtOf, passageMt, routeMt, SEARCH_FILE, vesselMt, type SearchFile } from './searchTonnage';
import { PRICE_WORDS, names, type SearchWords } from './searchWords';
import { loadInfra } from '../map/modules/infrastructure';
import { flyToWorld, isSheetLayout, isTabletLayout } from '../map/controller';
import { INFRA_META } from '../components/ui';
import { companySlug, loadAllCompanies, type CompanyMap } from '../components/Companies';
import { nameForms } from './companyAssets';
import { ownerText } from './infra';

export type Kind = 'commodity' | 'country' | 'lane' | 'route' | 'chokepoint' | 'vessel' | 'company' | 'infra' | 'port' | 'event' | 'price';

/** Every year an event spans, as text: "2024" finds an event that began in 2023 and ended in 2025. */
function eventYears(date: string, end?: string | null): string[] {
  const a = Number(date.slice(0, 4));
  const b = Number((end ?? date).slice(0, 4));
  const out: string[] = [];
  for (let y = a; y <= b && out.length < 60; y++) out.push(String(y));
  return out;
}

/** Kinds in the order the lists show them, with the words the site uses for them. */
export const KINDS: { kind: Kind; label: string; one: string }[] = [
  { kind: 'commodity', label: 'Commodities', one: 'commodity' },
  { kind: 'country', label: 'Countries', one: 'country' },
  { kind: 'lane', label: 'Lanes', one: 'lane' },
  { kind: 'route', label: 'Freight routes', one: 'freight route' },
  { kind: 'chokepoint', label: 'Chokepoints', one: 'chokepoint' },
  { kind: 'vessel', label: 'Vessel classes', one: 'vessel class' },
  { kind: 'company', label: 'Companies', one: 'company' },
  { kind: 'infra', label: 'Infrastructure', one: 'infrastructure asset' },
  { kind: 'port', label: 'Ports of the lanes', one: 'port of the lanes' },
  { kind: 'event', label: 'Events', one: 'event' },
  { kind: 'price', label: 'Price series', one: 'price series' },
];
const KIND_ORDER = Object.fromEntries(KINDS.map((k, i) => [k.kind, i])) as Record<Kind, number>;

export interface Item extends Matchable {
  /** `kind:id`, unique */
  key: string;
  kind: Kind;
  /** one line under the label: what it is, where, who runs it */
  sub: string;
  /** a code shown on the right (a route code, an ISO code) */
  badge?: string;
  open: () => void;
}

export interface Group {
  /** `near`: the pages nearest to a word that has none */
  kind: Kind | 'near';
  label: string;
  /** the items shown */
  items: Item[];
  /** how many items match (more than are shown when the group is cut) */
  total: number;
  /** how well its best item matches (see Tier): 4 is an exact name or code */
  tier: Tier;
}

// ---------------------------------------------------------------- opening what a result names

/** The commodity picked from the panel's list: its family follows, the filters of other tabs are dropped, the map frames the world. */
function openCommodity(id: string) {
  const meta = commodityMeta(id);
  if (!meta) return;
  batch(() => {
    if (family.peek() !== meta.family) setFamily(meta.family);
    vesselClasses.value = new Set();
    commodity.value = id;
    select({ kind: 'commodity', id });
  });
  flyToWorld(true);
}

/** The Route finder with one end of a question filled in: the link form `rf=<commodity>:<o|d>:<origin>-<destination>`. */
function openFinder(k: string, from: 'o' | 'd', iso: string) {
  batch(() => {
    rfCommodity.value = finderCommodity(k);
    rfFrom.value = from;
    rfOrigin.value = from === 'o' ? iso : null;
    rfDest.value = from === 'd' ? iso : null;
    rfGroup.value = null;
    routeFinderOpen.value = true;
    panelCollapsed.value = false;
    // phone: the controls are a sheet under the page; tablet: they are a column that the page folds. Either way the page gives way
    if (isSheetLayout() || isTabletLayout()) {
      select(null);
      sheetSnap.value = 'half';
    }
  });
}

// ---------------------------------------------------------------- the index

const COUNTRY_ALIASES: Record<string, string[]> = {
  USA: ['us', 'usa', 'america', 'united states of america'],
  GBR: ['uk', 'britain', 'great britain', 'england'],
  ARE: ['uae', 'emirates'],
  RUS: ['russian federation'],
  KOR: ['korea', 'republic of korea'],
  PRK: ['dprk'],
  CZE: ['czech republic'],
  TUR: ['turkiye'],
  MMR: ['burma'],
  CIV: ['ivory coast'],
  COD: ['drc', 'congo kinshasa', 'democratic republic of the congo'],
  COG: ['congo brazzaville', 'republic of the congo'],
  NLD: ['holland', 'the netherlands'],
  IRN: ['persia'],
  SWZ: ['swaziland'],
  MKD: ['macedonia'],
};

/**
 * Trade names of the products that a commodity page holds besides the one in its name (the fertiliser pages hold several customs groups). A name that several
 * pages have ("fertiliser", "grains") finds each of them, the largest tonnage first. The French names are in searchWords.ts.
 */
const COMMODITY_ALIASES: Record<string, string[]> = {
  'crude-oil': ['petroleum', 'crude', 'condensate'],
  // "gas oil" is not here but among the names found only whole (WHOLE_NAMES): its word "gas" would put this page above natural gas
  'refined-products': ['petroleum products', 'oil products', 'diesel', 'gasoil', 'gasoline', 'petrol', 'naphtha', 'jet fuel', 'kerosene', 'heating oil', 'fuel oil', 'ULSD', 'VGO', 'vacuum gasoil', 'lubricants', 'base oils'],
  lng: ['liquefied natural gas', 'liquid natural gas'],
  lpg: ['liquefied petroleum gas', 'propane', 'butane'],
  'thermal-coal': ['steam coal', 'lignite', 'brown coal', 'anthracite'],
  uranium: ['yellowcake', 'U3O8'],
  'iron-ore': ['iron ore fines', 'iron ore pellets', 'iron ore lump', 'iron ore concentrate'],
  // the page has a table of the exporters of tubes and pipes
  steel: ['steel products', 'HRC', 'hot rolled coil', 'CRC', 'cold rolled coil', 'rebar', 'billet', 'steel slab', 'steel plate', 'wire rod', 'stainless steel', 'steel pipes', 'steel tubes', 'steel mill', 'steelmaker', 'steelmaking', 'steelworks'],
  copper: ['copper concentrate', 'copper cathode', 'refined copper'],
  aluminium: ['aluminum', 'aluminium ingots'],
  nickel: ['NPI', 'ferronickel', 'nickel matte'],
  tin: ['cassiterite'],
  lithium: ['spodumene', 'lithium carbonate', 'lithium hydroxide'],
  'rare-earths': ['neodymium', 'NdPr', 'dysprosium', 'terbium', 'REE'],
  pgm: ['platinum', 'palladium', 'rhodium', 'PGM'],
  // no bare "CAN": it is the code of Canada, and it put this page and rapeseed above the country for "can"; "AN" is the usual short name of ammonium nitrate
  urea: ['ammonia', 'ammonium nitrate', 'AN', 'calcium ammonium nitrate', 'ammonium nitrate with limestone', 'UAN', 'urea ammonium nitrate', 'ammonium sulphate', 'ammonium sulfate', 'nitrogen fertiliser', 'nitrogen fertilizer', 'fertiliser', 'fertilizer'],
  // the five fertiliser pages have both spellings as a bare alias, so that "fertiliser" and "fertilizer" give the same pages in the same order
  phosphate: ['phosphate rock', 'DAP', 'diammonium phosphate', 'MAP', 'monoammonium phosphate', 'TSP', 'triple superphosphate', 'superphosphate', 'phosphoric acid', 'phosphate fertiliser', 'phosphate fertilizer', 'fertiliser', 'fertilizer'],
  potash: ['potassium chloride', 'muriate of potash', 'MOP', 'SOP', 'sulphate of potash', 'potassium sulphate', 'potassium sulfate', 'potassium fertiliser', 'potassium fertilizer', 'fertiliser', 'fertilizer'],
  sulphur: ['sulfur', 'brimstone', 'fertiliser', 'fertilizer'],
  // the grains and oilseeds (M-023): the pages hold the oils, meals and flour too
  wheat: ['wheat flour', 'flour', 'durum wheat', 'milling wheat', 'grains', 'cereals'],
  corn: ['maize', 'grains', 'cereals', 'distillers grains', 'DDGS', 'brewers grains', 'brewing dregs', 'distilling dregs'],
  barley: ['malting barley', 'feed barley', 'grains', 'cereals'],
  sorghum: ['milo', 'grain sorghum', 'grains', 'cereals'],
  rice: ['paddy', 'milled rice', 'grains', 'cereals'],
  soybeans: ['soybean', 'soya', 'soya beans', 'soy', 'oilseeds'],
  soymeal: ['soya meal', 'soy meal'],
  soyoil: ['soya oil', 'soy oil', 'vegetable oils'],
  'palm-oil': ['CPO', 'palm olein', 'vegetable oils'],
  coffee: ['arabica', 'robusta', 'coffee beans'],
  cocoa: ['cocoa beans'],
  cotton: ['raw cotton', 'cotton lint'],
  sugar: ['raw sugar', 'white sugar', 'cane sugar', 'beet sugar'],
  sunflower: ['oilseeds', 'vegetable oils', 'sunflower seed', 'sunflower oil', 'sunflower meal', 'safflower oil'],
  rapeseed: ['oilseeds', 'vegetable oils', 'rapeseed oil', 'canola oil', 'rapeseed meal', 'canola meal', 'colza', 'mustard oil'],
  // no alias with the word "dried": it would be found by "DRI", the direct-reduced iron of the pig iron page
  pulses: ['peas', 'chickpeas', 'lentils', 'beans', 'dry beans', 'dry peas', 'legumes', 'garbanzo'],
  npk: ['compound fertiliser', 'compound fertilizer', 'NPK', 'two-nutrient compound', 'NP fertiliser', 'PK fertiliser', 'ammonium phosphate nitrate', 'fertiliser', 'fertilizer'],
  // the metal bulks (A-010): the trade names of the raw materials of steel and of the ferro-alloys, as a buyer writes them
  'ferrous-scrap': ['scrap', 'steel scrap', 'iron scrap', 'metal scrap', 'ferrous waste', 'recycled steel', 'HMS', 'HMS 1&2', 'heavy melting scrap', 'shredded scrap'],
  'pig-iron': ['pig iron', 'DRI', 'HBI', 'hot briquetted iron', 'direct reduced iron', 'direct-reduced iron', 'sponge iron', 'spongy iron', 'spiegeleisen'],
  manganese: ['manganese ore'],
  chromium: ['chromite', 'chrome', 'chrome ore', 'chromium ore'],
  'ferro-alloys': ['ferroalloys', 'ferro alloys', 'FeCr', 'FeMn', 'SiMn', 'FeSi', 'FeMo', 'ferrochrome', 'ferrochromium', 'ferro-chromium', 'ferromanganese', 'ferro-manganese', 'silicomanganese', 'silico-manganese', 'ferrosilicon', 'ferro-silicon', 'ferromolybdenum', 'ferrovanadium', 'ferroniobium', 'ferrotungsten', 'ferrotitanium'],
  'met-coal': ['coke', 'metallurgical coke', 'semi-coke', 'coking coal', 'hard coking coal', 'HCC', 'PCI coal'],
  molybdenum: ['molybdenite', 'moly', 'molybdenum concentrate'],
  graphite: ['natural graphite', 'flake graphite'],
};

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const joinSub = (...p: (string | undefined | false)[]) => p.filter(Boolean).join(' · ');

/** Names found as a code is, whole or from their first two letters: a word of theirs is the name of another page or says nothing of this one ("green"), or they are no more than three letters ("GPL", LPG in French). */
const WHOLE_NAMES: Record<string, string[]> = {
  'refined-products': ['gas oil', 'marine gas oil', 'huiles de base'],
  lpg: ['GPL'],
  'palm-oil': ['crude palm oil', 'huile de palme brute'],
  'iron-ore': ['sinter feed', 'pellet feed'],
  nickel: ['nickel pig iron'],
  steel: ['fil machine', 'rond à béton', 'ronds à béton', 'fer à béton'],
  sugar: ['sucre brut'],
  coffee: ['green coffee', 'café vert'],
  cotton: ['coton brut'],
};
/** The customs groups of a page that holds several of its own, by their names: "nickel ore" and "minerai de nickel" find the page of nickel. */
const ownGroups = (k: string) => ((LANE_GROUPS[k] ?? []).length > 1 ? LANE_GROUPS[k].filter((g) => Object.values(LANE_GROUPS).filter((l) => l.includes(g)).length === 1) : []);

function make(kind: Kind, id: string, label: string, sub: string, d: Searchable, order: string | number, open: () => void, more: Pick<Item, 'badge' | 'mt' | 'by'> = {}): Item {
  return { key: `${kind}:${id}`, kind, label, sub, d, order, open, ...more };
}

const EMPTY = {};
/** The tables of searchWords.ts, which come with the search file. Without it a page is found by the English names only. */
let tables: SearchWords = {
  ADJECTIVE: EMPTY, FRENCH_ASSET: EMPTY, FRENCH_COMMODITY: EMPTY, FRENCH_COUNTRY: EMPTY, FRENCH_KIND: EMPTY, FRENCH_PASSAGE: EMPTY, FRENCH_REGION: EMPTY, FRENCH_ROLE: EMPTY,
  FRENCH_SHIPPING: EMPTY, FRENCH_VESSEL: EMPTY, GROUP_WORDS: EMPTY, MARINE_FUEL: { page: '', words: '', why: '' }, MORE_WORDS: EMPTY, NO_PAGE: [], PORT_NAMES: EMPTY,
  ROUTE_REGION: EMPTY, SHIP_WORDS: EMPTY,
};

const pageName = (k: string) => commodityMeta(k)?.name ?? k;
/** "Coal", "Copper concentrate": a customs group in the words of the lane page. */
const groupName = (g: string) => cap(GROUP_LABEL[g] ?? pageName(g));
/** The cargoes (commodity pages) and the countries an item is about, in English and in French: whole words that count as much as those of its name. */
const about = (pages: string[], places: string[] = []) => [...pages.map(pageName), ...places.map(countryName)];
const aboutFr = (pages: string[], places: string[] = []) => [...pages.flatMap((k) => names(tables.FRENCH_COMMODITY[k])), ...places.flatMap(countryFr)];
/** The French names of a customs group. */
const groupFr = (g: string) => names(tables.GROUP_WORDS[g]?.fr ?? tables.FRENCH_COMMODITY[g]);
/** The French names of a country, with its adjectives: "Chine", "Chinese", "chinois", "chinoise". */
const countryFr = (c: string) => [
  ...names(tables.FRENCH_COUNTRY[c]), ...names(tables.ADJECTIVE[c]?.[0]), ...names(tables.ADJECTIVE[c]?.[1]).flatMap((w) => (w.endsWith('e') ? w : [w, `${w}${w.endsWith('en') ? 'n' : ''}e`])),
];
/** "Asie" and "Asie du Sud-Est" for a country of South-Eastern Asia. */
const regionFr = (region = '') => [region, ...region.split(' ')].flatMap((r) => names(tables.FRENCH_REGION[r]));
/** "Anvers" for Antwerp and what stands there. */
const portNames = (name: string) => Object.keys(tables.PORT_NAMES).filter((p) => name.includes(p)).flatMap((p) => names(tables.PORT_NAMES[p]));
const moreWords = (key: string) => names(tables.MORE_WORDS[key]);
/** The other names of the regions at the two ends of a route. */
const regionWords = (r: Route, lang: 'en' | 'fr') => Object.entries(tables.ROUTE_REGION).flatMap(([region, w]) => (r.from.region.includes(region) || r.to.region.includes(region) ? names(w[lang]) : []));
/** The names of several words, found whole as a code is: "Amérique du Sud" is a region before it is a word of the United States and one of South Korea. */
const phrases = (list: string[]) => list.filter((n) => norm(n).includes(' '));

/** "Crude oil, Saudi Arabia to China": a lane in the words of its page, from the names of its cargo and countries. */
const laneName = (cargo: string, from: string, to: string) => `${cargo}, ${from} to ${to}`;
/** The same for a lane id `<group>:<origin>-<destination>`. */
function laneText(id: string): string {
  const [g, ends = ''] = id.split(':');
  const [o, d] = ends.split('-');
  return laneName(groupName(g), countryName(o), countryName(d));
}

/**
 * One item per lane that has a page, with its tonnage of the latest year. A lane is found by the names of its cargo and of the countries at its two ends, so
 * those of each group and of each country are made ready once.
 */
function laneItems(lanes: SearchFile['lanes']): Item[] {
  const alias = (k: string) => COMMODITY_ALIASES[k] ?? [];
  const french = (k: string) => names(tables.FRENCH_COMMODITY[k]);
  // a name that several pages have ("fertiliser", "engrais") is as good for the groups of a page with several as for those of a page with one
  const having = new Map<string, number>();
  for (const c of commodities.value) for (const n of new Set([...alias(c.id), ...french(c.id)])) having.set(n, (having.get(n) ?? 0) + 1);
  const shared = (of: (k: string) => string[], pages: string[]) => pages.flatMap(of).filter((n) => having.get(n)! > 1);
  const cargo = (g: string): Searchable => {
    const pages = Object.keys(LANE_GROUPS).filter((k) => LANE_GROUPS[k].includes(g));
    const own = tables.GROUP_WORDS[g];
    if (!own) return prepare([groupName(g), ...pages.flatMap((k) => [pageName(k), ...alias(k)])], [], [], [], { n: pages.flatMap(french), x: ['lane'] });
    return prepare([groupName(g), ...names(own.en)], [], pages.flatMap((k) => [pageName(k), ...alias(k)]), shared(alias, pages), {
      n: names(own.fr),
      k: shared(french, pages),
      x: [...pages.flatMap(french), 'lane'],
    });
  };
  const ends = new Map<string, Part>();
  const end = (c: string): Part => {
    let d = ends.get(c);
    if (!d) ends.set(c, (d = part(prepare([countryName(c), ...(COUNTRY_ALIASES[c] ?? [])], [c], [], [], { n: countryFr(c) }))));
    return d;
  };
  const out: Item[] = [];
  for (const [g, from] of Object.entries(lanes)) {
    const k = part(cargo(g));
    const kName = groupName(g);
    for (const [o, to] of Object.entries(from)) {
      const a = end(o);
      const oName = countryName(o);
      for (const [d, mt] of Object.entries(to)) {
        const id = `${g}:${o}-${d}`;
        const b = end(d);
        out.push(make('lane', id, laneName(kName, oName, countryName(d)), '', madeOf(`${k.n[0]} ${a.n[0]} to ${b.n[0]}`, [k, a, b]), -mt, () => select({ kind: 'lane', id }), { mt }));
      }
    }
  }
  return out;
}

let indexPromise: Promise<Item[]> | null = null;
/** Every item. Built once; a file that cannot be loaded leaves its kind out, the others still work. */
export function loadIndex(): Promise<Item[]> {
  if (!indexPromise) {
    indexPromise = build().catch((e) => {
      indexPromise = null;
      throw e;
    });
  }
  return indexPromise;
}

interface PortIndex {
  /** `asset`: the port asset of the infrastructure layer the row is (`port:busan`); `aka`: the names of that asset the routes and the trade engine use */
  ports: { id: string; name: string; c: string; n: number; g: string[]; lane: string | null; asset?: string; aka?: string[] }[];
}

/** A shipping segment in the words of the site (the first one is printed), and the kind of vessel class page that lists those of its companies that name no class. */
const SHIP_SEGMENT: Record<string, { word: string; classSegment?: string }> = {
  'dry-bulk': { word: 'dry bulk', classSegment: 'dry' },
  tankers: { word: 'tankers', classSegment: 'tanker' },
  gas: { word: 'gas carriers', classSegment: 'gas' },
  charterers: { word: 'charterer' },
  brokers: { word: 'shipbroking, shipbroker, broker', classSegment: 'tanker' },
  terminals: { word: 'liquid bulk terminals', classSegment: 'tanker' },
};

/** "SSY" for Simpson Spence Young, "MOL" for Mitsui O.S.K. Lines: the first letters of a name of three words or more, the short name of most shipping companies. */
function initials(name: string): string[] {
  const words = name.replace(/\([^)]*\)/g, ' ').split(' ').map(norm).filter((w) => w && !['and', 'of', 'the'].includes(w));
  return words.length > 2 ? [words.map((w) => w[0]).join('')] : [];
}

/** What a shipping company is found by besides its names. A bracket that says no more than one of these is no name of its own: "Affinity (Shipping)". */
const SHIPPING_WORDS = ['shipping', 'company'];

/**
 * One item per company of the two lists, with the commodities (or shipping segments) it stands under. It opens the page
 * that lists it: the commodity page of its first commodity, or the vessel class page of its first class (of its segment's
 * first class when the page read names none), with the companies unfolded on its row (`co=` in the link). A charterer that names
 * no class is on no such page: the page of its country, which lists the companies with their head office there, opens.
 */
function companyItems(map: CompanyMap | null, shipping: ShippingCompanies | null, vessels: VesselClass[] | null, pages: Map<string, Searchable>, volumes?: SearchFile['volumes']): Item[] {
  const found = new Map<string, { c: Company; k: string[]; seg: string[]; classes: string[]; mt: Record<string, number> }>();
  const entry = (c: Company) => {
    let e = found.get(c.name);
    if (!e) found.set(c.name, (e = { c, k: [], seg: [], classes: [], mt: {} }));
    return e;
  };
  for (const [k, groups] of Object.entries(map ?? {}))
    for (const list of [groups.producers, groups.processors, groups.traders])
      for (const c of list ?? []) {
        const e = entry(c);
        if (!e.k.includes(k)) e.k.push(k);
        const mt = mtOf(c.fig, volumes);
        if (mt) e.mt[k] = Math.max(e.mt[k] ?? 0, mt);
      }
  for (const [seg, list] of Object.entries(shipping ?? {}))
    for (const c of list ?? []) {
      const e = entry(c);
      if (!e.seg.includes(seg)) e.seg.push(seg);
      for (const v of c.classes ?? []) if (!e.classes.includes(v)) e.classes.push(v);
    }
  const out: Item[] = [];
  for (const { c, k, seg, classes, mt } of found.values()) {
    const kNames = k.map(pageName);
    const segWords = seg.map((s) => names(SHIP_SEGMENT[s]?.word ?? s)[0]);
    const what = [kNames.length > 3 ? `${kNames.slice(0, 3).join(', ')} and ${kNames.length - 3} more` : kNames.join(', '), segWords.length ? `shipping: ${segWords.join(', ')}` : '']
      .filter(Boolean)
      .join('; ');
    const vclass = classes[0] ?? vessels?.find((v) => seg.some((s) => SHIP_SEGMENT[s]?.classSegment === v.segment))?.id;
    const slug = companySlug(c.name);
    const open = () =>
      batch(() => {
        if (k.length) openCommodity(k[0]);
        else if (vclass) openVesselClass(vclass);
        else if (c.hq && isCountry(c.hq)) select({ kind: 'country', id: c.hq });
        else return;
        companyFilter.value = slug;
      });
    out.push(
      make(
        'company', slug, c.name, joinSub('Company', c.hq ? countryName(c.hq) : '', what),
        prepare(
          [c.name, ...nameForms(c.name).filter((n) => !SHIPPING_WORDS.includes(norm(n))), ...(seg.length ? initials(c.name) : [])], [],
          [c.role, ...(c.role.includes('shipowner') ? ['owner'] : []), ...(seg.length ? SHIPPING_WORDS : ['company'])],
          [...about(k, c.hq ? [c.hq] : []), ...seg.flatMap((s) => names(SHIP_SEGMENT[s]?.word ?? s))],
          { k: [...aboutFr(k, c.hq ? [c.hq] : []), ...seg.flatMap((s) => names(tables.FRENCH_SHIPPING[s])), ...names(tables.FRENCH_ROLE[c.role])], x: names(tables.FRENCH_KIND.company) },
        ),
        c.name, open,
        // the figure of the cargo that is searched counts ("copper": the largest copper producer first, those with no copper figure last), else the largest one
        { mt: Math.max(0, ...Object.values(mt)), by: k.filter((x) => pages.has(x)).map((x) => ({ d: pages.get(x)!, mt: mt[x] ?? 0 })) },
      ),
    );
  }
  return out;
}

/** Lets the page answer a key or a tap between two parts of the index, which takes a slow phone a second to make. */
const turn = () => new Promise<void>((ok) => setTimeout(ok));

/** A file of the index did not load: a text that nothing matches may have a page all the same. */
export let partial = false;

async function build(): Promise<Item[]> {
  if (!commodities.value.length) await loadCatalogue();
  const opt = <T,>(p: Promise<T>): Promise<T | null> =>
    p.catch(() => {
      partial = true;
      return null;
    });
  const [routes, cps, vessels, events, prices, infra, ports, cos, tonnage] = await Promise.all([
    opt<Route[]>(loadRoutes()),
    opt<Chokepoint[]>(loadChokepoints()),
    opt<VesselClass[]>(loadVesselClasses()),
    opt<FreightEvent[]>(loadEvents()),
    opt<PriceMeta[]>(loadPriceIndex()),
    opt(loadInfra()),
    opt(load<PortIndex>('freight/ports.json')),
    opt(loadAllCompanies()),
    // without it the search has no lanes and no French names, and the commodities, the countries and the ports have no tonnage to stand in the order of
    opt(load<SearchFile>(SEARCH_FILE)),
  ]);
  if (tonnage?.words) setTables(tonnage.words);
  const out: Item[] = [];
  const vesselName = (id: string) => vessels?.find((v) => v.id === id)?.name ?? id;
  const cpName = (id: string) => cps?.find((c) => c.id === id)?.name ?? id;

  const pages = new Map<string, Searchable>();
  for (const c of commodities.value) {
    const own = ownGroups(c.id);
    const whole = WHOLE_NAMES[c.id] ?? [];
    const all = [c.name, ...(COMMODITY_ALIASES[c.id] ?? []), ...own.flatMap((g) => [groupName(g).replace(/ \(.*\)/, ''), ...names(tables.GROUP_WORDS[g]?.en)]), ...(c.id === tables.MARINE_FUEL.page ? names(tables.MARINE_FUEL.words) : [])];
    const d = prepare(
      all.filter((n) => !whole.includes(n)), [c.id, ...whole], [FAMILY_LABEL[c.family], 'commodity'], [],
      { n: [...names(tables.FRENCH_COMMODITY[c.id]), ...own.flatMap((g) => names(tables.GROUP_WORDS[g]?.fr))], x: names(tables.FRENCH_KIND.commodity) },
    );
    pages.set(c.id, d);
    out.push(make('commodity', c.id, c.name, FAMILY_LABEL[c.family], d, c.rank, () => openCommodity(c.id), { mt: tonnage?.commodities[c.id] }));
  }
  const classNames = new Set(vessels?.map((v) => norm(v.name)));
  for (const c of Object.values(countries.value)) {
    // "MR" is the name of a tanker class before it is the short code of Mauritania
    const a2 = (c as { a2?: string }).a2 ?? '';
    const region = regionFr(c.region);
    const d = prepare([c.name, ...(COUNTRY_ALIASES[c.c] ?? [])], [c.c, classNames.has(norm(a2)) ? '' : a2, ...phrases(region)], [c.region ?? '', 'country'], [], { n: countryFr(c.c), x: [...region, ...names(tables.FRENCH_KIND.country)] });
    out.push(make('country', c.c, c.name, c.region ?? 'Country', d, c.name, () => select({ kind: 'country', id: c.c }), { badge: c.c, mt: tonnage?.countries[c.c] }));
  }
  await turn();
  const lanes = laneItems(tonnage?.lanes ?? {});
  out.push(...lanes);
  await turn();
  // a short code that two routes share (C14 and C14_182, C10_14 and C10_182) would be one badge on both: those show their full id
  const shortCodes = new Map<string, number>();
  for (const r of routes ?? []) if (r.benchmark) shortCodes.set(r.id.split('_')[0], (shortCodes.get(r.id.split('_')[0]) ?? 0) + 1);
  for (const r of routes ?? []) {
    const code = r.benchmark ? r.id.split('_')[0] : '';
    const badge = code && (shortCodes.get(code) ?? 0) > 1 && r.id !== code ? r.id : code;
    const kindText = r.benchmark ? 'Benchmark route' : 'Atlas corridor';
    const ends = (r.ends ?? []).flatMap((c) => c ?? []);
    const [regionEn, regionFrench] = [regionWords(r, 'en'), regionWords(r, 'fr')];
    out.push(
      make(
        // an ended route says so: "C10" finds the ended C10_14 and the C10_182 that replaced it, with the same badge
        'route', r.id, r.name, joinSub(kindText, vesselName(r.vclass), r.discontinued ? 'ended' : ''),
        prepare(
          [r.name], [...(code ? [r.id, code] : []), ...phrases([...regionEn, ...regionFrench])], [r.from.region, r.to.region, ...regionEn, ...r.from.ports, ...r.to.ports, 'freight route', kindText], [...about(r.cargoes, ends), vesselName(r.vclass)],
          { k: aboutFr(r.cargoes, ends), x: [...names(tables.FRENCH_KIND.route), ...regionFrench] },
        ),
        `${r.benchmark ? 0 : 1}${r.name}`, () => select({ kind: 'route', id: r.id }), { badge: badge || undefined, mt: routeMt(r) },
      ),
    );
  }
  await turn();
  for (const c of cps ?? []) {
    out.push(
      make('chokepoint', c.id, c.name, cap(c.kind), prepare([c.name, ...moreWords(`chokepoint:${c.id}`)], [c.id], ['chokepoint'], [c.kind], { n: names(tables.FRENCH_PASSAGE[c.id]) }), c.name, () => select({ kind: 'chokepoint', id: c.id }), { mt: passageMt(c) }),
    );
  }
  for (const v of vessels ?? []) {
    const ship = tables.SHIP_WORDS[v.segment];
    const segment = SEGMENT_LABEL[v.segment] ?? cap(v.segment);
    out.push(
      make('vessel', v.id, v.name, segment, prepare([v.name, ...moreWords(`vessel:${v.id}`)], [v.id, ...names(ship?.whole)], ['vessel class', 'ship'], [segment], { n: [...names(tables.FRENCH_VESSEL[v.id]), ...names(ship?.en), ...names(ship?.fr)], x: names(tables.FRENCH_KIND.vessel) }), v.name, () => openVesselClass(v.id), { mt: vesselMt(v) }),
    );
  }
  for (const v of companyItems(cos?.map ?? null, cos?.shipping ?? null, vessels, pages, tonnage?.volumes)) out.push(v);
  await turn();
  // the names the routes and the trade engine use for a port asset ("Pusan" for Busan, "Odessa" for Odesa)
  const akaOf = new Map<string, string[]>();
  for (const p of ports?.ports ?? []) if (p.asset) akaOf.set(p.asset, [...(akaOf.get(p.asset) ?? []), ...(p.aka ?? [p.name])]);
  for (const f of infra ?? []) {
    const p = f.p;
    const type = INFRA_META[p.type]?.label ?? p.type;
    const at = [p.c, ...(p.cs ?? [])];
    // a port whose page speaks of the fuel sold to ships there is found by the words for it
    const bunkers = p.type === 'port' && /bunker/i.test(p.note ?? '') ? ['bunkers', 'bunker fuel', 'bunkering'] : [];
    out.push(
      make(
        'infra', `${p.id}:${p.type}`, p.name, joinSub(type, countryName(p.c), ownerText(p)),
        withCargoes(prepare([p.name, ...(akaOf.get(`${p.type}:${p.id}`) ?? []), ...(p.type === 'port' ? [`Port of ${p.name}`] : []), ...bunkers], [p.id], [p.operator ?? ''], [...about(p.k, at), type], {
          n: [...(p.type === 'port' ? [`port de ${p.name}`] : []), ...portNames(p.name), ...(bunkers.length ? ['soutes'] : [])],
          k: [...aboutFr(p.k, at), ...names(tables.FRENCH_ASSET[p.type])],
          x: ['infrastructure asset'],
        }), p.k.map((k) => [...about([k]), ...aboutFr([k])])),
        p.name, () => select({ kind: 'infra', id: p.id, layer: p.type }), { mt: assetMt(p, tonnage) },
      ),
    );
  }
  await turn();
  // a port the infrastructure layer has (Port Hedland) is found as that asset; the lanes' ports it lacks (Jurong) are found here,
  // and each says what it opens: the largest lane that uses it, or the page of its country. A port that would open nothing is not listed.
  const portAssets = new Map<string, string[]>();
  for (const f of infra ?? []) if (f.p.type === 'port') portAssets.set(f.p.c, [...(portAssets.get(f.p.c) ?? []), norm(f.p.name)]);
  const laneMt = new Map(lanes.map((l) => [l.key, l.mt]));
  for (const p of ports?.ports ?? []) {
    const n = norm(p.name);
    if (p.asset) continue; // the same place as a port asset (its locode): found as the asset
    if (portAssets.get(p.c)?.some((a) => a === n || a.startsWith(`${n} `))) continue;
    if (!p.lane && !isCountry(p.c)) continue;
    out.push(
      make(
        'port', p.id, p.name, joinSub('Port', countryName(p.c), p.lane ? `opens ${laneText(p.lane)}` : `opens the page of ${countryName(p.c)}`),
        withCargoes(prepare([p.name, `Port of ${p.name}`], [p.id], [], [countryName(p.c), ...p.g.map(groupName)], { n: [`port de ${p.name}`, ...portNames(p.name)], k: [...aboutFr([], [p.c]), ...p.g.flatMap(groupFr)], x: ['port of the lanes'] }),
          p.g.map((g) => [groupName(g), ...groupFr(g)])), p.name,
        // the tonnage of the lane it opens
        () => (p.lane ? select({ kind: 'lane', id: p.lane }) : select({ kind: 'country', id: p.c })), { badge: p.id, mt: laneMt.get(`lane:${p.lane}`) },
      ),
    );
  }
  for (const e of events ?? []) {
    const k = e.commodities ?? [];
    const at = [...(e.countries ?? []).map(countryName), ...(e.chokepoints ?? []).map(cpName)];
    const french: FrenchWords = { k: aboutFr(k), x: [...aboutFr([], e.countries ?? []), ...(e.chokepoints ?? []).flatMap((c) => names(tables.FRENCH_PASSAGE[c])), ...names(tables.FRENCH_KIND.event)] };
    out.push(
      make(
        'event', e.id, e.title, joinSub(cap(e.kind), e.end ? `${e.date} to ${e.end}` : e.date), prepare([e.title, ...moreWords(`event:${e.id}`)], [e.id], [e.id, ...eventYears(e.date, e.end), e.kind, 'event', ...at], about(k), french),
        // newest first
        -Date.parse(e.date.length === 4 ? `${e.date}-01-01` : e.date.length === 7 ? `${e.date}-01` : e.date), () => select({ kind: 'event', id: e.id }),
      ),
    );
  }
  if (prices) {
    for (const m of [...prices.filter((x) => !x.hidden && !x.realOf), ...spreadMetas(prices)]) {
      const k = commodityMeta(m.k)?.name;
      out.push(
        make(
          'price', m.id, m.name, joinSub(k, m.unit, FREQ_WORD[m.freq], `${m.start.slice(0, 4)} to ${m.end.slice(0, 4)}`),
          // "copper price" is the name people give a series, not the spread or the ratio of two of them, which come after both
          prepare([m.name, ...(m.spread ? [] : [`${m.name} price`]), ...moreWords(`price:${m.id}`)], [m.id], [m.unit, FREQ_WORD[m.freq], 'price', ...(m.spread ? ['spread'] : [])], k ? [k] : [], {
            k: [...names(tables.FRENCH_COMMODITY[m.k]), ...(m.spread ? [] : names(tables.FRENCH_KIND.price))],
            x: [...names(tables.FRENCH_KIND.price), 'price series'],
          }),
          // the price of a year is not the current one: after those of a day or a month
          `${isAnnualSeries(m) ? 1 : 0}${m.name}`,
          () => openPrices({ commodity: m.k === 'index' || m.k === 'freight' ? null : m.k, series: [m.id] }), { mt: m.spread ? undefined : tonnage?.commodities[m.k] },
        ),
      );
    }
  }
  return out;
}

// ---------------------------------------------------------------- searching

const PER_GROUP = 5;

/** The items of each kind, put apart once for each index. */
const byKind = new WeakMap<Item[], Map<Kind, Item[]>>();
function ofKind(items: Item[], kind: Kind): Item[] {
  let m = byKind.get(items);
  if (!m) {
    byKind.set(items, (m = new Map(KINDS.map((k) => [k.kind, []]))));
    for (const it of items) m.get(it.kind)!.push(it);
  }
  return m.get(kind) ?? [];
}

/** The first result of a kind whose name or code is typed, whole or in part: no wrong letter, no word found inside another ("canal" is not "canola"). */
const best = (q: string[], items: Item[], kind: Kind): { item: Item; s: number } | undefined => matchKind(q, ofKind(items, kind), kind, new Set(q)).find((m) => m.tier >= 3);

/**
 * "japan crude", "soy brazil": the words split in two, one half a country and the other a commodity. Returns the two
 * items, the best split. Each half has to name its object, whole or in part (a word of the name or its beginning). The words that
 * need not be found are left out first: the "de" of "exportations de blé" is not the code of Germany.
 */
export function countryAndCommodity(query: string, items: Item[]): { country: Item; commodity: Item } | null {
  const q = sought(tokens(query));
  if (q.length < 2) return null;
  let found: { country: Item; commodity: Item; s: number } | null = null;
  for (let i = 1; i < q.length; i++) {
    for (const [a, b] of [[q.slice(0, i), q.slice(i)], [q.slice(i), q.slice(0, i)]]) {
      const c = best(a, items, 'country');
      const k = c && best(b, items, 'commodity');
      if (c && k && (!found || c.s + k.s > found.s)) found = { country: c.item, commodity: k.item, s: c.s + k.s };
    }
  }
  return found;
}

/** The words of the trade with no page (searchWords.ts), by the text typed for them: what the line calls the word, and the pages that help. */
const ABSENT = new Map<string, { say: string; near: Record<string, string> }>();
/** The words of the marine fuels. */
let fuels: string[] = [];
/** The names of the regions, those of several words. */
let regions: string[] = [];
function setTables(w: SearchWords): void {
  tables = w;
  regions = Object.entries(w.FRENCH_REGION).flatMap(([region, more]) => [region, ...names(more)]).map(norm).filter((r) => r.includes(' '));
  for (const { en, fr, near = {} } of w.NO_PAGE) {
    for (const n of names(fr)) ABSENT.set(norm(n), { say: names(en)[0], near });
    for (const n of names(en)) ABSENT.set(norm(n), { say: n, near });
  }
  fuels = [...names(w.MARINE_FUEL.words), 'marine gas oil'].map(norm);
}
/** The word of the table that a run of typed words is, with or without its plural "s" ("car" is on its way to Caribbean, not the one of "cars"). */
const absent = (run: string[]) => {
  const t = run.join(' ');
  return ABSENT.get(t) ?? (t.length > 3 ? ABSENT.get(`${t}s`) : undefined) ?? (t.endsWith('s') ? ABSENT.get(t.slice(0, -1)) : undefined);
};
/** The one word of the table that the typed text, of four letters or more, begins. */
function absentBegun(q: string[]) {
  const t = q.join(' ');
  if (t.length < 4) return undefined;
  const found = [...ABSENT].filter(([w]) => w.startsWith(t)).map(([, a]) => a);
  return new Set(found.map((a) => a.near)).size === 1 ? found[0] : undefined;
}
/** The longest run of words of the query that the table has, with the other words. */
function absentIn(q: string[]) {
  for (let n = q.length - 1; n > 0; n--)
    for (let i = 0; i + n <= q.length; i++) {
      const word = absent(q.slice(i, i + n));
      if (word) return { word, others: [...q.slice(0, i), ...q.slice(i + n)] };
    }
  return undefined;
}

export interface Found {
  groups: Group[];
  /** the word the atlas has no page for, as the line above the results prints it; null when there is nothing to say */
  none: string | null;
}

const group = (g: Pick<KindGroup<Item>, 'kind' | 'items' | 'total' | 'tier'>): Group => ({ kind: g.kind as Kind, label: KINDS[KIND_ORDER[g.kind as Kind]].label, items: g.items, total: g.total, tier: g.tier });

/** The line of a result that a marine fuel leads to says what the page holds: it names no grade of fuel. */
function sayWhy(g: Group, all: string): Group {
  if (g.kind !== 'commodity' || all.length < 3 || !fuels.some((w) => w.startsWith(all))) return g;
  return { ...g, items: g.items.map((it) => (it.key === `commodity:${tables.MARINE_FUEL.page}` ? { ...it, sub: joinSub(it.sub, tables.MARINE_FUEL.why) } : it)) };
}

/** The line on a trade word with no page: first the pages nearest to it, each with its reason, then `rest`. */
function without(a: { say: string; near: Record<string, string> }, items: Item[], rest: Group[]): Found {
  const near = Object.entries(a.near).flatMap(([key, why]) => items.filter((it) => it.key === key).map((it) => ({ ...it, sub: cap(why) })));
  const first: Group[] = near.length ? [{ kind: 'near', label: near.length > 1 ? 'Nearest pages' : 'Nearest page', items: near, total: near.length, tier: 4 }] : [];
  return { groups: [...first, ...rest], none: a.say };
}

/**
 * The groups of results for a query. `scope`: one kind, every match of it (the list of a kind): all of the group that the list of every kind shows the first of.
 * With no query and no scope the result is empty: the field then shows the kinds with their counts (`counts`). The order of the groups is
 * `groupKinds`'s (searchMatch.ts).
 */
export function search(query: string, items: Item[], scope: Kind | null): Found {
  if (!scope) return answer(query, items, PER_GROUP);
  if (!tokens(query).length) return { groups: [group({ kind: scope, items: matchKind([], items, scope).map((m) => m.item), total: ofKind(items, scope).length, tier: 1 })], none: null };
  const { groups, none } = answer(query, items, Infinity);
  const of = groups.filter((g) => g.kind === scope);
  return { groups: of, none: of.length ? none : null };
}

/**
 * The groups, each with its `per` best results. The words the atlas has no page for are named (`none`): a trade word of the table, with the pages nearest to it, or
 * any text that nothing holds as it is typed. The words found nowhere are named, or the whole text when each of its words is found but not together. After the line
 * come the results for what a wrong letter is taken for ("strait of hormus"), else those that hold the most of the words ("freight rates").
 */
function answer(query: string, all: Item[], per: number): Found {
  const q = tokens(query);
  // no lane holds a region: the words of "South America" would be found apart, in the United States and in South Korea
  const items = regions.some((r) => ` ${q.join(' ')} `.includes(` ${r} `)) ? all.filter((it) => it.kind !== 'lane') : all;
  const find = (words: string[], least = 0) => groupKinds(words, items, per, least).map((g) => sayWhy(group(g), words.join(' ')));
  const text = query.trim();
  const typed = text.split(/\s+/);
  const quoted = (words: string[]) => `“${words.join(' ')}”`;
  // nothing typed, or nothing the index is written with (another alphabet)
  if (!q.length) return { groups: [], none: text ? quoted(typed) : null };
  // the results that hold the word itself follow the line ("ro-ro" is not twice the code of Romania), its words in their order when some link the others
  const whole = absent(q);
  if (whole) return without(whole, items, q.some((t) => t.length > 2) ? find(q, q.some(isLink) ? 4.5 : 4) : []);
  const groups = find(q);
  if (groups.length && groups[0].tier > 1) return { groups, none: null };
  const begun = absentBegun(q);
  if (begun) return without(begun, items, []);
  const named = typed.filter((w) => !tokens(w).every(isAsk));
  if (named.length && named.length < typed.length) {
    const found = answer(named.join(' '), items, per);
    return found.none === quoted(named) ? { ...found, none: quoted(typed) } : found;
  }
  const subject = (words: string[]) => words.filter((t) => !PRICE_WORDS.includes(t));
  const part = absentIn(q);
  if (part) {
    const others = subject(part.others);
    return without(part.word, items, others.every(isLink) ? [] : find(others, 2));
  }
  if (!groups.length && !q.every(isAsk) && unfinished(q)) return answer(text.slice(0, -q.at(-1)!.length), items, per);
  const near = nearest(subject(q), items, per);
  const lost = typed.filter((w) => tokens(w).length && tokens(w).every((t) => near.unknown.includes(t)));
  return { groups: groups.length && (near.mistyped || !near.groups.length) ? groups : near.groups.map(group), none: quoted(lost.length ? lost : typed) };
}

export function counts(items: Item[]): { kind: Kind; label: string; one: string; n: number }[] {
  const n = new Map<Kind, number>();
  for (const it of items) n.set(it.kind, (n.get(it.kind) ?? 0) + 1);
  return KINDS.map((k) => ({ ...k, n: n.get(k.kind) ?? 0 })).filter((k) => k.n > 0);
}

/**
 * The lanes between a country and a commodity: the Route finder questions the pairs table allows, "into" the country
 * (it is the destination of a recorded pair) and "out of" it (the origin). Empty when the commodity has no lanes.
 */
export async function finderQuestions(country: Item, k: Item): Promise<Item[]> {
  const kid = k.key.slice(k.kind.length + 1);
  const iso = country.key.slice(country.kind.length + 1);
  const groups = LANE_GROUPS[kid] ?? [];
  const files = (await Promise.all(groups.map((g) => loadPairs(g).catch(() => null)))).filter((f) => !!f);
  const pairs = files.flatMap((f) => decodePairs(f!));
  const out: { kt: number; item: Item }[] = [];
  for (const [from, side] of [['d', 'into'], ['o', 'out of']] as const) {
    const mine = pairs.filter((p) => (from === 'd' ? p.d : p.o) === iso && p.kt > 0);
    if (!mine.length) continue;
    const n = mine.length;
    out.push({
      kt: mine.reduce((a, p) => a + p.kt, 0),
      item: make(
        'route', `finder-${kid}-${from}-${iso}`, `${k.label} ${side} ${country.label}`, `Route finder · ${n} recorded ${n === 1 ? 'pair' : 'pairs'} of the latest year`,
        prepare([`${k.label} ${side} ${country.label}`]), 0, () => openFinder(kid, from, iso),
      ),
    });
  }
  // the direction that carries more tonnes first
  return out.sort((a, b) => b.kt - a.kt).map((x) => x.item);
}
