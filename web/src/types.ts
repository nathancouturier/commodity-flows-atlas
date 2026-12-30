/**
 * Data model for Commodity Flows Atlas.
 *
 * Every number shown in the UI must be traceable to a source and a year.
 * The canonical data lives in /data (repo root) and is served at ./data/.
 * See docs/DATA_MODEL.md for the full description of each file.
 */

export type Family = 'energy' | 'metals' | 'softs' | 'freight';

/** ISO 3166-1 alpha-3 country code, or a region code such as "EU27" / "WLD". */
export type Iso3 = string;

/** A sourced, dated figure. */
export interface Fig {
  /** value */
  v: number;
  /** unit, e.g. "Mt", "kb/d", "bcm", "%" */
  u: string;
  /** reference year (number) or period label such as "2024/25" or "2025-Q2" */
  y: number | string;
  /** source id, key into sources.json */
  s: string;
  /** optional note (method, discrepancy, scope) */
  n?: string;
  /** the figure is an Atlas estimate (computed by the atlas, not converted): printed with two significant digits */
  est?: boolean;
  /** the same quantity in a second unit, printed in brackets: an Atlas conversion (`s` is `atlas`), its factor is in `n` */
  alt?: { v: number; u: string; s: string; y: number | string; n: string };
}

/** Entry of data/sources.json */
export interface Source {
  id: string;
  name: string;
  publisher: string;
  url: string;
  licence: string;
  /** human-readable update cadence, e.g. "annual (January)" */
  update: string;
  /** what the source feeds; an entry whose use says that no value is stored or shown is a publisher the atlas only links to */
  use?: string;
  /** a package version, written by the builder (`eurostat-searoute`) */
  version?: string;
  /** the date a release states in its own changelog or title page, "YYYY-MM-DD" (`eurostat-searoute`) */
  released?: string;
  /** the date a page says it was last updated, "YYYY-MM-DD" */
  pageUpdated?: string;
  /** the citation the publisher's terms ask for, built by the registry's writer from facts the repository records; absent when a fact its format needs is recorded nowhere */
  cite?: string;
}

/** A ranked country table (production, reserves, exports...). Shares are computed against `world`. */
export interface Ranked {
  y: number | string;
  /** USDA PSD: what the market year is in USDA's words (the newest one is its forecast, the one before its estimate) */
  yk?: 'forecast' | 'estimate';
  /** USDA PSD: the month of the report that last revised the year, "2026-11" */
  rel?: string;
  s: string;
  u: string;
  /** world total in the same unit, if known (from the same source) */
  world?: number;
  /** `name`: the source's entity of a past year when it is not the usual one (tableAt: "EU-25") */
  /** `floor`: the row's figure is a sum that leaves something out, so it is a lower bound (the row is printed with "≥") */
  rows: { c: Iso3; v: number; n?: string; est?: boolean; conv?: boolean; floor?: boolean; name?: string; usd?: number; uv?: number; s?: string }[];
  /** the total the shares are of, when it is not the world's ("China's declared imports", "Australia's exports"); absent: the world */
  shareOf?: string;
  /** the source lists more countries than the table, which cites its first rows only (GIIGNL's ten largest LNG exporters) */
  partial?: boolean;
  /** the sources of a table whose rows come from different ones (each row names its own in `s`); the table's `s` is the first */
  srcs?: string[];
  /** what the atlas converted in this table (a row with `conv` is an Atlas conversion of the source's figure), and `convWorld`: the world total too */
  conv?: string;
  convWorld?: boolean;
  /** the whole table is an Atlas estimate (rows without `est` too); a table of source `atlas` whose note does not start "Atlas estimate" is a conversion */
  est?: boolean;
  /** the source's own "Other countries" line, in the same unit: its own row, "Other countries (as published)" */
  other?: number;
  /** the countries the table names beyond its first `from` rows: `v` is their sum in table units, `n` names them */
  hidden?: { v: number; k: number; from: number; n: string };
  /** the world total the source publishes, when `world` (the sum the shares use) differs from it */
  worldPublished?: number;
  /** the source of `world` where the table only takes it (the apparent-consumption tables: source `atlas`, world of `usgs-mcs`): the figure is
   * printed as the file holds it. `worldSum`: it is the sum of that source's lines, not the total the source publishes */
  worldSrc?: string;
  worldSum?: true;
  /** `EU`: a table of the European Union's member states, whose `world` is the total of the 27 (shares are of the EU, not of the world) */
  scope?: 'EU';
  /** a scope table: the name of the scope, for a total row or a column of the table ("EU member states"); `world` is the scope's total */
  scopeLabel?: string;
  /** a scope table: the world total of the same source and year, the base of the map colours of the member states */
  worldAll?: number;
  /** a scope table that does not paint the map: another basis than the USDA table (paddy against milled rice, beet against sugar), or another
   * definition (customs trade includes trade between members): the member states keep the value of USDA's row for the European Union */
  noMap?: boolean;
  /** a scope table of customs trade: the total of the 27 member states and the part of it inside the EU and outside it */
  split?: { total: number; intra: number; extra: number };
  /** the USDA trade table of a crop: what the customs data say of the 27 members together, inside the EU and outside it */
  eu?: { y: number; s: string; u: string; total: number; intra: number; extra: number };
  n?: string;
  /** what the tonnage measures when it is not the finished commodity, e.g. "ores and concentrates, gross weight" */
  basis?: string;
  /** warning that applies to the whole table (trade hubs, unit mismatch); also part of `n` */
  caveat?: string;
  /** the caveat in a few words (country profiles; a past-year table when the caveat holds for other years only) */
  caveatShort?: string;
  /** the years the caveat holds for, when not every year of the table's series (a past-year table: tableAt) */
  caveatYears?: number[];
  /** the year in which the table holds a cargo that customs data probably count twice (check K15): `caveat` says which, and `rows` the partners whose own figure is too high */
  twice?: number;
  /** the part of the caveat that holds in the other years */
  caveatPast?: string;
  /** the order of the rows is not a world ranking (a source that understates some countries): country profiles print no rank */
  norank?: boolean;
  /** customs tables of the metals pages: the value of the whole table (USD) and its unit value (USD per tonne); a row has its own `usd` and `uv`, none where its tonnage is mostly estimated */
  usd?: number;
  uv?: number;
}

/** A sanctions designation of a company, from the authority's own notice (pipeline/companies/README.md). */
export interface CompanySanction {
  by: 'OFAC' | 'EU' | 'UK';
  /** YYYY or YYYY-MM */
  since: string;
  url: string;
}

/** One comparable figure of a company for the commodity (or the fleet) it stands under. */
export interface CompanyFig {
  v: number;
  /** a unit only (Mt, kt, t, kb/d, Mboe/d, bcm, Mtpa, Mt/y, ships, Mdwt, Mcbm, TEU) */
  u: string;
  /** what is counted and on which basis ("copper production, own mines", "fleet, owned and chartered-in") */
  what: string;
  /** the year the figure refers to (a fiscal year: the calendar year in which it ends) */
  y: number;
  s: string;
  url: string;
  /** a conversion or a basis, as the page states it */
  n?: string;
}

export type CompanyOwn = 'state' | 'state-listed' | 'listed' | 'private' | 'cooperative';

export interface Company {
  name: string;
  /** headquarters country */
  hq?: Iso3;
  /** e.g. "producer", "refiner", "smelter", "trader", "shipowner" */
  role: string;
  own?: CompanyOwn;
  /** the controlling shareholder or parent as the page states it */
  parent?: string;
  /** the page that states the parent or its share, when it is not the entry's own page */
  parentUrl?: string;
  detail?: string;
  fig?: CompanyFig;
  sanction?: CompanySanction | CompanySanction[];
  s?: string;
  /** the year the entry's facts refer to (not the year of reading) */
  y?: number;
  /** source page */
  url?: string;
  /** YYYY-MM: the month the page was read */
  read?: string;
  /** commodity id(s) the company is listed for (country profiles) */
  k?: string | string[];
  /** shipping companies: the vessel classes it operates */
  classes?: string[];
  /** charterers whose page names no class: the kinds of ship they take (`dry-bulk`, `tankers`, `gas`) */
  ships?: string[];
  /** country pages: the shipping segments a shipping company is listed under */
  seg?: string[];
}

/** data/freight/shipping-companies.json: shipping companies by segment. */
export type ShippingCompanies = Partial<Record<'dry-bulk' | 'tankers' | 'gas' | 'charterers' | 'brokers' | 'terminals', Company[]>>;

/** A bilateral physical trade flow. */
export interface Flow {
  /** origin country */
  o: Iso3;
  /** destination country */
  d: Iso3;
  v: number;
  u: string;
  y: number | string;
  s: string;
  /** how the flow moves: `sea` includes cargo that sails through a foreign port (`transit`); `mixed` = by sea and overland, split not known unless `seaShare` gives it;
   * `unknown` = sea or land not known (two mainland countries of the EU and a cargo that Eurostat's port statistics do not cover) */
  mode?: 'sea' | 'land' | 'mixed' | 'pipeline' | 'unknown';
  /** sea through a foreign port (landlocked end), mode `sea` only */
  transit?: LaneTransit;
  /** the tonnage is an Atlas estimate (computed from the declared value), source id `atlas` */
  est?: boolean;
  /** the estimate is made from a volume in the United States' own export statistics, not from the declared value */
  estBy?: 'volume';
  /** share by sea (0 to 1) of a mixed flow whose split by mode a source measures for the year `y` (the note gives the source and says what the other part is) */
  seaShare?: number;
  /** the estimate was above the customs gross weight and is capped there: `v` is the cap, printed as it is */
  cap?: boolean;
  /** declared customs value of the flow (USD) and its unit value (USD per tonne; none where the tonnage is an Atlas estimate from the value) */
  usd?: number;
  uv?: number;
  /** lane id in freight/lanes (sea geometry), when available */
  lane?: string;
  /** id in data/freight/caveats.json: a reporting gap or relabelled origin that applies to this flow */
  caveat?: string;
  n?: string;
}

export interface CommodityMeta {
  id: string;
  name: string;
  family: Family;
  /** short one-line description */
  blurb: string;
  /** main physical unit */
  unit: string;
  hs?: string[];
  /** price series ids available for this commodity */
  prices?: string[];
  /** which panels/layers have data */
  has: Array<'production' | 'reserves' | 'consumption' | 'exports' | 'imports' | 'flows' | 'infrastructure' | 'prices' | 'companies' | 'history' | 'reference'>;
  /** display order inside its family */
  rank: number;
  /** sub-heading in the commodity list ("Fertilisers"), shown before the first commodity that has it */
  sub?: string;
}

export interface CommodityData {
  id: string;
  summary: Partial<Record<'production' | 'exports' | 'reserves' | 'consumption' | 'seaborne', Fig>>;
  /** KPI labels that replace the default wording, e.g. seaborne: "Seaborne trade (all coal)" */
  kpis?: Partial<Record<'production' | 'exports' | 'reserves' | 'consumption' | 'seaborne', string>>;
  /** section titles that replace the default wording, e.g. flows: "Main flows — all coal, customs data 2024" */
  labels?: Partial<Record<'production' | 'reserves' | 'consumption' | 'exports' | 'imports' | 'flows', string>>;
  production?: Ranked;
  /** additional ranked tables (refined copper, alumina, USDA ending stocks...) */
  extra?: { key: string; title: string; table: Ranked }[];
  /** USDA PSD crops: the balance of the estimate year and the forecast year side by side (CropBalance.tsx) */
  balance?: CropBalance;
  /** an exporter whose customs record is below USDA's figure (Russian grain): a visible note beside the flows (AgriBlocks.tsx) */
  gaps?: { o: Iso3; text: string; s: string; y: number }[];
  /** refinery / smelter output by country */
  refinery?: Ranked;
  reserves?: Ranked;
  consumption?: Ranked;
  exports?: Ranked;
  imports?: Ranked;
  flows?: Flow[];
  /** one short sentence per source of a list of flows that come from several sources: what each figure counts (printed in the footer of the block) */
  flowDefs?: string[];
  companies?: { producers?: Company[]; processors?: Company[]; traders?: Company[] };
  /** the United States as the USGS file states it: apparent consumption and net import reliance (published figures) */
  us?: UsFigures;
  /** concentration of each table that has a world total, by table key (production, exports, an extra table's key...) */
  concentration?: Record<string, Concentration>;
  /** products of this page that are on another commodity page: one line each, "See <page> for <text>." with a link (`k`: the other page) */
  see?: { k: string; text: string }[];
  notes?: string[];
  discrepancies?: string[];
}

export interface UsFigures {
  s: string;
  consumption?: { label: string; u: string; vals: { y: number; v: number; est: boolean }[]; n?: string }[];
  reliance?: { what: string; pct: string; y: number; src?: string; srcYears?: string; n?: string }[];
}

/** Share of the first country, of the first three and Herfindahl index (0 to 10,000) of a table, on the table's world total. `cov`: share of the total the countries cover; `eq`: number of equal-sized countries with the same index. */
export interface Concentration {
  top1: { c: Iso3; p: number };
  top3: number;
  hhi: number;
  eq: number | null;
  k: number;
  cov: number;
  est?: boolean;
}

/** One line of a crop balance: `v` is the value of each year of `years`; a line with source `atlas` is arithmetic on two USDA figures of the same year (`n` says which) */
export interface CropBalanceRow {
  k: string;
  label: string;
  u: string;
  v: number[];
  sub?: boolean;
  s?: string;
  n?: string;
}

/** The balance of a USDA PSD crop for the estimate year and the forecast year (pipeline/commodities/build_commodities.py, Psd.balance). */
export interface CropBalance {
  s: string;
  years: { y: string; yk: 'forecast' | 'estimate' | null; rel: string }[];
  rows: CropBalanceRow[];
  n: string;
}

/** One table of a commodity by country and year (pipeline/commodities/history.py); the last year is the table of the page. */
export interface HistTable {
  u: string;
  s: string;
  years: number[];
  /** how each year is printed when it is not the year itself (USDA PSD market years, "2010/11") */
  labels?: string[];
  /** world total per year, the basis of the shares */
  world: number[];
  /** years (indexes) whose world total holds a tenth or more of Atlas estimates */
  worldEst?: number[];
  /** the published world total per year, where the shares rest on the sum of the lines */
  pub?: number[];
  /** the source's own "Other countries" line per year (USGS) */
  other?: (number | null)[];
  /** what each year is, in the words the source supports (USGS MCS: "as published in USGS MCS 2026") */
  yl?: string[];
  /** USDA PSD: "forecast" for the newest market year, "estimate" for the one before, null for the others */
  kinds?: ('forecast' | 'estimate' | null)[];
  /** one value per year; null = no figure that year */
  c: Record<Iso3, (number | null)[]>;
  /** years (indexes) in which the source's value is far out of line with the years around it: kept, not ranked or drawn */
  out?: Record<Iso3, number[]>;
  /** years (indexes) whose world total holds such a value */
  worldOut?: number[];
  /** the name of a row in the years where the source's entity is another one (USDA PSD's European Union); null = its usual name */
  cl?: Record<Iso3, (string | null)[]>;
  /** years (indexes) at which the series of a row breaks (its entity changes): no line and no change across them */
  brk?: Record<Iso3, number[]>;
  /** the years whose total, and the figures of a country and of its partners in it, probably hold one cargo twice (check K15; year indexes) */
  twice?: number[];
  /** notes on the series as a whole (first year of a rule, change of membership or coverage, a country that split) */
  n?: string[];
  /** years (indexes) in which the row is mostly an Atlas estimate */
  est?: Record<Iso3, number[]>;
  /** years (indexes) in which the value is the source's own estimate */
  srcEst?: Record<Iso3, number[]>;
  /** years (indexes) in which the value is the atlas's conversion of the source's figure, and the years whose world total is one */
  conv?: Record<Iso3, number[]>;
  convWorld?: number[];
  /** years (indexes) in which the source's "Other countries" line is itself marked as an estimate */
  otherEst?: number[];
}

/** data/commodities/history/<id>.json: `t` is keyed by table (production, exports... or the key of an extra table). */
export interface CommodityHistory {
  id: string;
  t: Record<string, HistTable>;
}

/** A month of a monthly series ("YYYY-MM") with its figure. */
export interface MonthlyPoint {
  v: number;
  m: string;
}

/**
 * One monthly series of data/commodities/monthly/<id>.json (EIA International, pipeline/commodities/monthly.py): the last months
 * (`v`, oldest first, null where the source gives none), the average of the baseline year (`b`), the lowest month and the latest month of
 * the year of the latest month (`lo`, `la`) and the change of the latest month against `b`, in per cent (`p`). All are arithmetic on
 * published monthly figures.
 */
export interface MonthlyRow {
  /** ISO3 of a country, or the code of a group the source publishes (OECD, OEEU) */
  c?: Iso3 | string;
  /** name of a group; a country is named by `c` */
  name?: string;
  v: (number | null)[];
  b: number | null;
  lo: MonthlyPoint;
  la: MonthlyPoint;
  p?: number;
  /** stocks: the end of the year before the latest month, the same month a year before, and the days of cover */
  end?: MonthlyPoint;
  ya?: MonthlyPoint;
  cover?: number;
  cons?: number;
  /** imports by origin: the EIA code of the origin (PERG = the Persian Gulf) */
  o?: string;
}

/**
 * One origin of the imports by origin. EIA leaves a month out when it has no figure (and says nowhere that it means no imports), so
 * `v` holds null there and: `la` is null when the table's month has no figure (`last` is then the latest figure before it); `lo` is null
 * when a month of the year so far has none (`miss` counts them); `b` is null when a month of the baseline year has none (`nb` counts the
 * months that have one).
 */
export interface ImportRow extends Omit<MonthlyRow, 'lo' | 'la'> {
  lo: MonthlyPoint | null;
  la: MonthlyPoint | null;
  last?: MonthlyPoint;
  miss?: number;
  nb?: number;
}

/** A block of monthly rows: `from` to `to` ("YYYY-MM") are the months of `v`. */
export interface MonthlyBlock {
  u: string;
  from: string;
  to: string;
  baseYear?: number;
  rows: MonthlyRow[];
  world?: MonthlyRow | null;
  /** the Gulf producers added up, month by month (only the months in which all of them have a figure) */
  gulf?: (MonthlyRow & { members: string[] }) | null;
}

/** data/commodities/monthly/<id>.json, loaded by the commodity page on demand. */
export interface CommodityMonthly {
  id: string;
  s: string;
  production?: MonthlyBlock;
  consumption?: MonthlyBlock;
  ngl?: MonthlyBlock;
  imports?: { u: string; importers: { id: string; name: string; from: string; to: string; rows: ImportRow[] }[] };
  stocks?: MonthlyBlock & { withheld: string[] };
  /** what the EIA file does not hold month by month, in words for the page */
  gaps?: string[];
}

/** A product of data/commodities/products/<id>.json; `g` is the atlas's grouping ("clean", "dirty", "gas" or "other"), not a source's. */
export interface ProductDef {
  k: string;
  name: string;
  g: string;
}

/** A country of the demand table: its figure of each product (kb/d), `null` where EIA has no series for it. */
export interface DemandRow {
  c: string;
  v: Record<string, number | null>;
  /** what a figure of the row leaves out, by column: a column that adds several EIA series, one of which is below zero */
  n?: Record<string, string>;
}

/** Demand by product, the 25 largest consumers and the world: the columns `cols` of every row, the EIA series each column adds in `series`. */
export interface DemandBlock {
  s: string;
  y: number;
  u: string;
  cols: string[];
  series: Record<string, string[]>;
  n: string;
  world: Record<string, number | null>;
  rows: DemandRow[];
}

/** data/commodities/products/<id>.json, loaded by the commodity page on demand. */
export interface ProductsFile {
  id: string;
  grouping: string;
  products: ProductDef[];
  demand?: DemandBlock;
}

/** data/commodities/coal/blocks.json (pipeline/commodities/coal_blocks.py), loaded by the two coal pages on demand. Every block may be missing. */
export interface CoalTypesRow {
  c: Iso3;
  all: number;
  thermal: number;
  met: number;
  share: number;
}
export interface CoalTypesBlock {
  y: number;
  s: string;
  u: string;
  world: { all: number; met: number };
  rows: CoalTypesRow[];
  n: string;
}
/** A pair row: a figure is `null` when the source has no row of that kind for the destination. */
export interface CoalPairRow {
  d: Iso3;
  met: number | null;
  thermal: number | null;
}
export interface CoalPairGroup {
  id: string;
  s: string;
  y: number;
  u: string;
  title: string;
  labels: { thermal: string; met: string };
  def: string;
  rows: CoalPairRow[];
  n?: string;
  check?: { text: string; within: number; of: number; tolerance: number };
  compare?: string;
}
export interface CoalPairsBlock {
  min: number;
  groups: CoalPairGroup[];
}
export interface CoalPortRow {
  p: string;
  met: number | null;
  thermal: number | null;
  all: number;
  /** the row that holds the districts not listed: how many */
  count?: number;
  other?: boolean;
}
export interface CoalPortGroup {
  id: string;
  s: string;
  y: number;
  u: string;
  title: string;
  def: string;
  labels: { thermal: string; met: string };
  rows: CoalPortRow[];
  n?: string;
}
export interface CoalPortsBlock {
  y: number;
  groups: CoalPortGroup[];
  nsw?: { text: string; url: string; label: string };
}
export type CoalRank = 'anthracite' | 'bituminous' | 'subbituminous' | 'lignite' | 'metallurgical';
export interface CoalRankRow {
  c: Iso3;
  all: number;
  anthracite: number | null;
  bituminous: number | null;
  subbituminous: number | null;
  lignite: number | null;
  metallurgical: number | null;
  /** a row whose ranks do not add up to its production within 0.5% */
  n?: string;
}
export interface CoalRankBlock {
  y: number;
  s: string;
  u: string;
  ranks: CoalRank[];
  world: Record<string, number | null>;
  rows: CoalRankRow[];
  n: string;
}
export interface CoalBlocksFile {
  id: string;
  types?: CoalTypesBlock;
  pairs?: CoalPairsBlock;
  ports?: CoalPortsBlock;
  rank?: CoalRankBlock;
  grades?: { text: string; credit: string; s: string; y: number };
}

export interface CountryMeta {
  c: Iso3;
  name: string;
  /** label anchor [lon, lat] */
  at: [number, number];
  /** bounding box [west, south, east, north]; east may exceed 180 for antimeridian countries */
  bb?: [number, number, number, number];
  region: string;
}

/**
 * A country's profile, data/countries/profiles/<ISO3>.json, generated by pipeline/commodities/build_profiles.py. A country
 * of the index without data has only `c` and `none` (what it is, and why it has no data).
 */
export interface CountryProfile {
  c: Iso3;
  /** the exact words for a territory that has no data */
  none?: string;
  exports: ProfileEntry[];
  imports: ProfileEntry[];
  /** production lines, refinery output and the extra production tables */
  production: ProfileEntry[];
  consumption?: ProfileEntry[];
  reserves?: ProfileEntry[];
  /** ending stocks (USDA PSD) and generating capacity (EIA nuclear), from the extra tables of the commodity files */
  stocks?: ProfileEntry[];
  capacity?: ProfileEntry[];
  /** headings of the raw-material chapters outside the atlas catalogue (HS4, CEPII BACI) */
  other?: ProfileEntry[];
  basket?: ProfileBasket;
  balance?: ProfileBalance[];
  freight?: ProfileFreight;
  /** caveats of the trade-flow engine for this origin: exports that customs data miss, trade hubs */
  gaps?: { id: string; k: string; g: string; kind: string; text: string }[];
  /**
   * the cargoes of the country that the customs file probably holds twice in the year `y`: one text for all of them, what UN Comtrade holds of each (read on the day `read`), and why.
   * `goods`: the line above the two lists of all goods, whose totals hold other goods in the same way
   */
  twice?: { y: number; read: string; text: string; rows: TwiceRow[]; notes: string[]; goods?: string };
  infra?: string[];
  /** headquarters in the country */
  companies?: Company[];
  /** operators of the assets of the infrastructure layer in the country, with the assets */
  operators?: { name: string; assets: string[] }[];
  /** catalogue commodities in which the country ranks in the world top 10 of production, exports or imports */
  top10?: number;
  /** EU member state: the code of the EU aggregate (USDA PSD gives one row for the Union) */
  eu?: string;
  /** the EU aggregate: its member states */
  members?: Iso3[];
  /** the customs data have no code of their own for this entry of the index */
  noCode?: string;
  /** the years of each series the lines point to (`hk`), with the world total of each year: data/countries/years.json, one
   * file for every country, attached by the loader (lib/data.ts loadProfile) */
  years?: Record<string, { y: number[]; l?: string[]; w: (number | null)[] }>;
}

/** A cargo of `CountryProfile.twice`: its page (`k`), its name and, in Mt, what the country declares to UN Comtrade, the same counted once, and what the partners and the country declare on the pairs that both declare. */
export interface TwiceRow {
  side: 'exports' | 'imports';
  g: string;
  k: string;
  label: string;
  declared: number;
  once: number;
  theirs: number;
  own: number;
}

/** Largest exports and imports at HS4, every chapter, latest BACI year. */
export interface ProfileBasket {
  y: number;
  s: string;
  /** what the source line adds: the heading that the atlas names itself (HS 8525) */
  n?: string;
  exports?: { total: number; rows: BasketRow[] };
  imports?: { total: number; rows: BasketRow[] };
}

export interface BasketRow {
  hs4: string;
  label: string;
  /** bn USD */
  usd: number;
  /** of the country's total merchandise exports (or imports) */
  share: number;
  /** atlas commodity of the heading, when it maps to one */
  k?: string;
  /** the first parts of its six-digit descriptions, when the name lists several (the archive gives no four-digit wording) */
  d?: string;
}

export interface ProfilePartners {
  rows: { c: Iso3; share: number; est?: boolean }[];
  /** number of partners */
  n: number;
  /** Herfindahl index of the partner shares, 0 to 10,000 */
  hhi: number;
  g: string;
  y: number;
  s: string;
  est?: boolean;
  estShare?: number;
  /** of `estShare`, the part made from a volume in the United States' own export statistics (the rest is from the declared value) */
  estVolShare?: number;
  /** "declared value" when the shares are of value, not tonnes (precious metals) */
  basis?: string;
}

/** One traded product of a commodity in a country: net position, partners, import dependence, hub label. */
export interface ProfileBalance {
  k: string;
  /** table key of the exports side (exports, refined-exports...) */
  t: string;
  label?: string;
  net?: { v: number; exp: number | null; imp: number | null; u: string; y: number | string; s: string; est?: boolean; n?: string };
  customers?: ProfilePartners;
  suppliers?: ProfilePartners;
  /** imports over consumption, same unit and year */
  dep?: { v: number; y: number | string; s: string; u: string; imp: number; cons: number };
  /** derived label: exports and imports both large, and no line in a production table that lists every producing country */
  hub?: { exp: number; imp: number; prodS: string; prodY: number | string };
}

/** A passage of a country's seaborne tonnes: "at least" and "up to" shares; `capped`: no "up to" is printed, because the
 * passage's page caps its own for this cargo at IMF PortWatch (`high` is then `low`). All the cargoes together are never capped. */
export interface Passage {
  id: string;
  low: number;
  high: number;
  capped?: boolean;
}

export interface FreightProduct {
  g: string;
  k: string;
  kt: number;
  /** shares of the tonnes by mode */
  modes: Partial<Record<'sea' | 'transit' | 'mixed' | 'land' | 'unknown', number>>;
  est?: boolean;
  /** kt of `kt` that are an Atlas estimate from the declared value, when only a part of the group's tonnes is */
  estKt?: number;
  /** of `estKt`, the kt made from a volume in the United States' own export statistics (the rest is from the declared value) */
  estVolKt?: number;
  /** kt of `kt` that the atlas adds from the importer's own declaration (not in the customs file), and the source id of that figure */
  added?: { kt: number; s: string };
  /** `atlas` when the tonnes of the whole group are an Atlas estimate (spodumene); absent when they are the block's source */
  s?: string;
  seaKt?: number;
  unrouted?: number;
  ports?: { name: string; c: Iso3; share: number; basis?: string }[];
  /** share of the seaborne tonnes whose assumed route has to cross (`low`) or may cross (`high`) each passage */
  via?: Passage[];
  /** the passages that enough of these tonnes may cross to be listed, and for which the page has no share to print (the cap of `Passage`): the most tonnes first */
  viaMay?: string[];
}

export interface ProfileFreight {
  y: number;
  s: string;
  /** what a port's percentage is (an allocation by the atlas's rules); the block prints it before the figures */
  note?: string;
  exports: FreightProduct[];
  imports: FreightProduct[];
  /** `mixed`: the share by sea and overland, split not known; `unknown`: the share whose mode, sea or land, is not known */
  exportsTotal?: { kt: number; sea: number; mixed: number; unknown?: number; seaKt?: number; via?: Passage[] };
  importsTotal?: { kt: number; sea: number; mixed: number; unknown?: number; seaKt?: number; via?: Passage[] };
}

export interface ProfileEntry {
  /** commodity id */
  k: string;
  /** label for non-catalogue commodities */
  label?: string;
  v: number;
  u: string;
  /** share of world total, 0..1 */
  share?: number;
  /** world rank */
  rank?: number;
  y: number | string;
  s: string;
  n?: string;
  /** the tonnage is an Atlas estimate (source `atlas`): printed with two significant digits and marked */
  est?: boolean;
  /** trade value in bn USD, when known */
  usd?: number;
  /** source id and year of `usd` (the tonnage may come from another source and year) */
  usdS?: string;
  usdY?: number | string;
  /** what the tonnage measures, e.g. "ores and concentrates, gross weight", "contained cobalt" */
  basis?: string;
  /** warning carried from the commodity table (trade hubs, gross weight against contained metal) */
  warn?: string;
  /** the customs figures of the line are probably counted twice (`CountryProfile.twice`): the tonnage and the value counted once, `part` where the line does not hold the whole twice */
  once?: { v?: number; usd?: number; part?: boolean };
  /** the line holds the trade with a country that probably declares it twice: the sentence on that pair, about the latest year alone */
  pair?: string;
  /** a table of part of the world (the EU member states): its name */
  scope?: string;
  /** reserves over production of the same source and unit (years), and the year of that production */
  rp?: number;
  rpY?: number | string;
  /** key of the series in `CountryProfile.years`; the country's value and world rank by year */
  hk?: string;
  hv?: (number | null)[];
  hr?: (number | null)[];
  /** years (indexes) mostly an Atlas estimate, out of line (not ranked), at which the series breaks, the source's own estimate */
  hest?: number[];
  hout?: number[];
  hbrk?: number[];
  hsrc?: number[];
  /** the line is the atlas's conversion of the source's figure; years (indexes) in which it is */
  conv?: boolean;
  hconv?: number[];
  /** the row's name in the years its entity is another one (USDA PSD's European Union) */
  hcl?: (string | null)[];
}

/** One marketing year of a pace file: `w` is the weekly inspections for export in thousand tonnes, week 1 ending on the Thursday `first`, one value
 * for each Thursday up to `through` of the file (or up to the year's last Thursday when the year is `done`); a week with no inspection of the grain is 0. */
export interface PaceYear {
  /** "2025/26" */
  y: string;
  /** the code of the files, "2526" */
  k: string;
  /** the first Thursday on or after the first day of the marketing year (YYYY-MM-DD) */
  first: string;
  w: number[];
  /** `through` is on or after the year's last Thursday */
  done: boolean;
}

/** data/commodities/pace/<page>.json (pipeline/season/pace.py, from the caches of pipeline/season/fgis.py): the weekly inspections of one grain by
 * marketing year, and the share of each calendar month. */
export interface PaceFile {
  /** the page id, as the file name */
  id: string;
  /** registry id of the source */
  s: string;
  grain: string;
  /** unit of `w`, "kt" */
  u: string;
  /** decimals of a weekly value */
  dp: number;
  /** the latest Thursday of the latest file, all grains (YYYY-MM-DD) */
  through: string;
  /** the day the files were read */
  read: string;
  /** the text of the listing page for the latest year's file, as the page gave it */
  listed: string;
  my: PaceYear[];
  /** the mean share of each calendar month (per cent, twelve values summing to 100) over the complete years `from` to `to` of the monthly cache */
  months?: { from: number; to: number; v: number[]; n: string };
  n: string;
}

// ---------------------------------------------------------------- freight

export type Segment = 'dry' | 'tanker' | 'gas' | 'container';

export interface VesselClass {
  id: string;
  name: string;
  segment: Segment;
  /** deadweight range in tonnes (or cbm for gas carriers, see unit) */
  /** typicalS: source id of the typical size when it is not the class's own source (the atlas, for a convention) */
  /** s, url, y, n: the page and year of the band (`atlas` for an Atlas convention) and what it says; typicalUrl, typicalY: the same for the typical size.
   *  A page that carries no date has `read` ("YYYY-MM", the month the atlas read it) in place of `y`, and `typicalRead` in place of `typicalY`: exactly one of the two.
   *  own: the one end of the band that is the atlas's own where `s` is a page (a band that is the atlas's as a whole has `s` atlas). */
  size: {
    min: number; max: number; typical: number; typicalS?: string; typicalUrl?: string; typicalY?: number; typicalRead?: string; u: 'dwt' | 'cbm' | 'teu';
    s?: string; url?: string; y?: number; read?: string; own?: 'lower' | 'upper'; n?: string;
  };
  dims?: { loa?: number; beam?: number; draft?: number; s?: string };
  /** standard vessel of the class as a page describes it: metres, knots, tonnes of fuel a day; n names the fuel and the wording */
  std?: VesselStd;
  /** a class without its own benchmark routes: the class whose benchmarks apply */
  bench?: { id: string; n: string };
  /** UNCTADstat ship type of the class (data/freight/fleet.json); null when UNCTADstat does not single out its kind of ship */
  fleetType?: string | null;
  cargoes: string[];
  /** the product of a cargo page when only one group of the page sails in this class (urea page -> "Ammonia" on a gas carrier) */
  cargoLabels?: Record<string, string>;
  constraints: string[];
  /** the pages the constraints rest on, each with the date it carries or the month it was read */
  constraintsSrc?: PageRef[];
  canals: { suez: string; panama: string };
  /** the pages of each canal's statement; a page of source `atlas` (label "Atlas rules") stands for a statement of how the Atlas rules treat the class; absent for "No restriction applied by the Atlas rules" */
  canalsSrc?: { suez?: PageRef[]; panama?: PageRef[] };
  fleet?: Fig;
  routes: string[];
  notes?: string;
  s: string;
  /** typical laden speed, knots (Atlas assumption, see speedNote): laden days = distance / (speed x 24) */
  speedKn?: number;
  speedNote?: string;
  /** the same speed as a figure: an assumed laden service speed, `s` is `atlas`; the builder writes it for every class and the validator requires it */
  speed: Fig;
}

export interface VesselStd {
  dwt?: number;
  loa?: number;
  beam?: number;
  draught?: number;
  cubic?: number;
  speed?: { laden?: number; ballast?: number };
  cons?: { laden?: number; ballast?: number };
  /** the other speeds for which the page gives the fuel, fastest first: each row has a laden and a ballast speed (kn) and the tonnes a day of each */
  more?: { speed: { laden: number; ballast: number }; cons: { laden: number; ballast: number } }[];
  /** the page `more` was read on, when it is another one than that of the record */
  moreSrc?: { s: string; url: string; read: string };
  n: string;
  s: string;
  url?: string;
  /** the year of the figures; a page that carries no date has `read` ("YYYY-MM") instead (a std with speed and fuel too: the calculator prints `read 2026`). */
  y?: number;
  read?: string;
}

/** data/freight/fleet.json: world fleet by UNCTADstat ship type, latest year and the last years */
export interface FleetFile {
  s: string;
  url: string;
  y: number;
  types: { name: string; ships: Fig | null; dwt: Fig | null; age: Fig | null; hist: { years: number[]; ships: (number | null)[]; dwt: (number | null)[] } }[];
}

/** A port up a river that the sea network does not follow (pipeline/freight/river_legs.py): every distance through it includes the leg. */
export interface PortRiver {
  river: string;
  /** where the sea route of the atlas joins the river */
  mouth: string;
  km: number;
  /** the leg in nautical miles, included in the distances; the line is drawn straight from the port to the mouth */
  nm: number;
  s: string;
  url: string;
  /** the sentence the pages print */
  n: string;
}

export interface PortRef {
  id: string;
  name: string;
  c: Iso3;
  at: [number, number];
  /** freight zone id, see data/freight/zones.json; null for a port outside the zone table */
  zone?: string | null;
  /** source id and page of the gateway row (typical ports are an Atlas assumption); null when no page was read */
  s?: string | null;
  url?: string;
  /**
   * why the atlas uses this port: "page names the cargo", "page names the cargo in the other direction",
   * "page names the plant, not the cargo" or "general port of the country"; "port not known" for an end that no page names a port for
   */
  basis?: string;
  /** no page read names the port of this end: `at` is only the point of the coast that the line is drawn to (its id starts with "?") */
  unknown?: true;
  /** the month the page was read, when it is not the file's `portsRead` */
  read?: string;
  /** set for a port up a river: the distance of every lane through it includes the leg */
  river?: PortRiver;
  /** a port that loads some lanes of the file and discharges others, where the page or the basis is not the same: the record of each role (portAs) */
  as?: Record<PortRole, Pick<PortRef, 'basis' | 's' | 'url' | 'read'>>;
}

/** The end of a lane that a port serves. */
export type PortRole = 'load' | 'discharge';

export interface AltRouting {
  /** e.g. "Avoiding Suez Canal and Bab el-Mandeb (via Cape of Good Hope)" */
  label: string;
  avoids?: string[];
  via: string[];
  distanceNm: number;
  /** extra laden days vs the main routing (negative = the alternative is shorter) */
  extraDays: number;
  when?: string;
  /** dated notes that apply to this alternative (the Red Sea diversion for a Suez routing) */
  status?: StatusNote[];
}

export interface Route {
  id: string;
  name: string;
  /** true for Baltic Exchange benchmark routes */
  benchmark: boolean;
  /** an Atlas corridor generated from the customs pairs table (never a benchmark): ports, class, distance and passages are those of its largest pair */
  generated?: boolean;
  discontinued?: string;
  /** ISO day the page named by `s` gives as its own publication date, for a route whose source is one news item: the date of the page, never of an event its notes tell */
  pageDate?: string;
  roundVoyage?: boolean;
  /** "typical laden leg" when a time-charter trip is drawn as its laden leg */
  drawnAs?: string;
  /** set when the line, distance and days are borrowed from another route (the benchmark has no fixed ports) */
  standIn?: string;
  /** the largest recorded pair of the corridor as the Route finder runs it, when its ports are not the route's own (distance in nm); a null name is a port that is not known */
  finder?: { g: string; o: string; d: string; mt: number; y: number; from: string | null; to: string | null; nm: number };
  /** the ports of the route that are up a river: the distance includes the leg and the line is drawn straight from the port to the mouth */
  rivers?: (PortRiver & { port: string })[];
  vclass: string;
  cargoes: string[];
  /** why the cargoes are typical of the class and not those of the benchmark's definition */
  cargoNote?: string;
  /** `assets`: for each port, the infrastructure asset it is ("port:primorsk"), or null */
  from: { region: string; ports: string[]; assets?: (string | null)[] };
  to: { region: string; ports: string[]; assets?: (string | null)[] };
  parcel?: number;
  /** upper end when the definition gives two cargo sizes (160,000 or 170,000 t) */
  parcelMax?: number;
  parcelUnit?: 't' | 'cbm';
  /** a benchmark's published definition (Baltic Exchange), read by hand */
  definition?: BenchmarkDefinition;
  distanceNm: number;
  /** laden voyage days at the class's typical laden speed */
  days: number;
  speedKn: number;
  /** chokepoint ids crossed, in order */
  via: string[];
  /** route end points [lon, lat] */
  a: [number, number];
  b: [number, number];
  /** bilateral flows this route represents: commodity id, origin and destination ISO3 lists */
  corridor?: { k: string; /** customs group, named by a generated corridor */ g?: string; /** customs groups of an entry that has no `g` (the groups of its commodity) */ gs?: string[]; o: string[]; d: string[] }[];
  /** country (ISO3) of each end of the drawn leg: load area, discharge area */
  ends?: [string | null, string | null];
  /** share of each cargo's seaborne trade carried on this corridor */
  shares?: { k: string; g?: string; f: Fig }[];
  shareCommodity?: Fig;
  /** why the route has no corridor share (shown as "n/a") */
  shareNa?: string;
  /** the generated corridor that counts this route's flow, when shareNa says so (linked from the page) */
  shareOn?: string;
  /** share of the vessel size class's tonne-mile demand (Atlas estimate); only for classes whose cargo base the atlas covers */
  shareClass?: Fig;
  alt?: AltRouting;
  /** passages only some options cross: lists of which one is used (parallel straits), or one passage the route may avoid */
  viaAlt?: string[][];
  /** every alternative; `alt` is the first */
  alts?: AltRouting[];
  /** why no alternative is shown */
  altNote?: string;
  /** active disruptions touching this route */
  status?: StatusNote[];
  /** annual corridor volumes, all cargoes of the corridor */
  history?: { y: number; v: number }[];
  historyUnit?: string;
  historySrc?: string;
  /** e.g. "Isolated customs outlier removed for 2016" */
  historyNote?: string;
  notes?: string;
  s: string;
}

/** A Baltic benchmark as its definition gives it; index values are proprietary and never shown. */
export interface BenchmarkDefinition {
  /** the code as published (BLNG1-174, S1B_63) */
  code: string;
  vessel?: string;
  /** cargo and quantity as defined; absent when the definition names none */
  cargo?: string;
  /** load and discharge ports, or delivery and redelivery areas when `tc` */
  load?: string;
  discharge?: string;
  /** a time-charter trip or round voyage */
  tc?: boolean;
  /** duration as defined, e.g. "35-45 days" */
  duration?: string;
  state: 'active' | 'suspended' | 'ended';
  /** ISO date: when it went live, or when it ended */
  stateDate?: string;
  stateNote: string;
  stateUrl: string;
  /** the benchmark that replaced an ended one */
  replacedBy?: string;
  index?: BenchmarkIndex[];
  /** the page of the definition, and the month it was read */
  doc: string;
  url: string;
  read: string;
  /** the year of that document, shown with the figures taken from it */
  y?: number;
}

/** An index or average this benchmark belongs to, with its weight. */
export interface BenchmarkIndex {
  id: string;
  name: string;
  /** weight in %, null when the index gives none */
  w: number | null;
  equal?: boolean;
  /** built on the time-charter equivalent of the route */
  tce?: boolean;
  /** every member; `in`: the atlas has it */
  members: { r: string; w?: number; in: boolean }[];
  /** weight (%) of the members the atlas has */
  covered?: number;
  since?: string;
  note?: string;
  /** the page that the note names, when it is another one than `url` (source id, name, address, month read) */
  noteSrc?: { s: string; name: string; url: string; read: string };
  url: string;
  doc: string;
}

/** A short dated status line on a lane or route, linked to an event. */
export interface StatusNote {
  text: string;
  event?: string;
}

/** Comparison of one passage's traffic over the last days with the same days a year earlier and the 2023 average (IMF PortWatch). */
export interface AlertMeasure {
  chokepoint: string;
  name: string;
  /** last day observed (ISO date) */
  to: string;
  /** length of the window, days */
  days: number;
  yearAgoTo: string;
  refYear: number;
  /** vessel transits over the window, the same days a year earlier, and the average of the reference year scaled to the same length */
  transits: { now: number | null; yearAgo: number | null; avg2023: number | null };
  /** PortWatch's estimated trade volume of those vessels, Mt */
  mt: { now: number | null; yearAgo: number | null; avg2023: number | null };
  /** per cent against the same days a year earlier and against the reference year (negative: fewer) */
  gapYear: number | null;
  gap2023: number | null;
  gapMtYear: number | null;
  gapMt2023: number | null;
  s: string;
  /** the oil flow through the passage (EIA): the latest quarter and the period the alert compares it with; `name` when the EIA's row is not the passage alone */
  flow?: { k: string; name?: string; now: Fig; ref: Fig };
  /** what the count misses at this passage, one sentence: printed wherever its PortWatch count is */
  ais?: string;
}

/** data/freight/alerts.json entry: an active disruption (text by hand, figures and lists from the data: build_alerts.py). */
export interface Alert {
  id: string;
  title: string;
  /** "YYYY-MM" */
  since: string;
  /** from the transits against the 2023 average; null when no figure exists */
  severity: 'low' | 'medium' | 'high' | null;
  /** the rule behind the severity, in words (title attribute) */
  severityNote: string;
  text: string;
  /** date the text was checked against its source (ISO); absent when it was not */
  checked?: string;
  /** the passage and the gap (per cent against the reference year) that decided the severity */
  decidedBy?: { chokepoint: string; name: string; gap: number; refYear: number };
  chokepoints: string[];
  measures: AlertMeasure[];
  /** commodities and countries derived from the chokepoint estimates and lanes */
  commodities: string[];
  countries: Iso3[];
  exporters: Iso3[];
  importers: Iso3[];
  /** how the lists are derived */
  derived: string;
  /** countries added (or lists replaced) by hand, with the reason */
  override?: { commodities?: string[]; countries?: Iso3[]; addCountries?: Iso3[]; reason: string };
  /** the main event of the alert: the source of `src` and `also` */
  event: string;
  /** all the events of the alert, the main one first */
  events: string[];
  /** source URL */
  src: string;
  /** other pages that support the text */
  also?: { label: string; url: string }[];
}

export interface ChokepointTypeNote {
  name: string;
  y: number;
  /** the atlas's "at least" tonnage of the type (Mt) */
  low: number;
  /** PortWatch's volume of the type in the year (Mt), when it has one */
  ref: number | null;
  /** PortWatch's best full year since 2019 for the type (Mt) and its year */
  best: number;
  bestY: number | string;
  cmp: 'above' | 'near';
  regime: 'sub' | 'whole' | 'none' | null;
  capped: number;
  groups: number;
  /** the line the page prints, and the reason (folded) */
  line: string;
  n: string;
}

/**
 * A page a block of sentences rests on, and when: `s` is the registry id, `url` the page's own address (not the registry's general one),
 * `label` a short name for the link. Exactly one of `y` (a year the document carries), `published` and `updated` ("YYYY-MM-DD", a date the page
 * states) and `read` ("YYYY-MM", the month it was read, for a page that carries no date).
 */
export interface PageRef {
  s: string;
  url: string;
  label?: string;
  y?: number;
  published?: string;
  updated?: string;
  read?: string;
}

/**
 * A dated sentence of the atlas about a page of an authority (data/freight/passage-notices.json, written by pipeline/freight/build_passage_notices.py): what the
 * page said on the date it carries, with its address. `link` records say what a page holds and carry no figure.
 */
export interface PassageNotice {
  kind: 'statistics' | 'operations' | 'listing' | 'season' | 'link';
  text: string;
  page: PageRef;
}

/** The notices of the passage pages, by passage id (newest first, at most six each); a passage with none has no key. */
export type PassageNotices = Record<string, PassageNotice[]>;

export interface Chokepoint {
  id: string;
  name: string;
  kind: 'strait' | 'canal' | 'cape' | 'channel' | 'passage';
  at: [number, number];
  limits?: string;
  /** the pages the sentences of `limits` rest on, each with its own address and the date it carries or was read: a passage with `limits` has them */
  limitsSrc?: PageRef[];
  /** the pages the sentences of `summary` rest on (a summary that states more than the atlas's own data has them), printed under it */
  summarySrc?: PageRef[];
  traffic?: Fig;
  /** PortWatch's estimated trade volume of the vessels counted, last 28 days (Mt/day) */
  trafficVol?: Fig;
  /** a passage many ships cross with AIS off: `text` is printed wherever its PortWatch count is, `why` once on its page with the pages it rests on */
  ais?: { text: string; why: string; src: PageRef[] };
  /** reference traffic figure from the operator (e.g. Panama Canal Authority fiscal-year transits) */
  trafficRef?: Fig;
  /** typical extra distance and days of the main alternative route on mapped lanes (Atlas estimate) */
  detour?: { nm: number; days: number; lanes: number; y: number | string; s: string; n?: string };
  /** published commodity flows through the chokepoint; k may be a commodity id or "petroleum-liquids" */
  shares?: { k: string; f: Fig }[];
  /**
   * Atlas estimates: share of the seaborne trade of a lane group whose route has to cross it (`f`, "at least") and may cross it (`hi`, "up to"); `mt` = [at least, up to] in Mt.
   * `once`: the "at least" share with each cargo of the trade that customs data probably count twice counted once (`v`, %), and the countries whose cargo among what crosses here
   * is one (`of`; none where the seaborne total alone holds it)
   */
  estimates?: { k: string; p?: string; f: Fig; hi?: Fig; mt?: [number, number]; once?: { v: number; of?: Iso3[] } }[];
  /**
   * What the atlas's own tonnage of a ship type says against IMF PortWatch's volume of the same ships, once for the passage and not
   * in each estimate. Present for the types whose "at least" tonnage is above that volume or within 85% of it. `line` is the line the
   * page prints, `n` the reason (folded); `regime` is how the "up to" figures of the type are capped ("sub": PortWatch's volume less
   * the other groups, "whole": the whole volume, "none": not capped); `capped` of the `groups` of the type carry a capped figure.
   */
  typeNotes?: Partial<Record<'dry' | 'tanker' | 'cargo', ChokepointTypeNote>>;
  /** a route of similar length around this passage that the atlas does not count as a choice (or counts as one), one sentence */
  parallelNote?: string;
  /** `src`: the pages the figures of `note` rest on (printed under the box) */
  alternatives?: { label: string; extraNm?: number; extraDays?: number; note?: string; src?: PageRef[] }[];
  events?: string[];
  portwatch?: string;
  /** PortWatch's own name for the counter behind `traffic` and the weekly series (e.g. "Oresund Strait") */
  portwatchName?: string;
  /** label of the series when the counter covers only part of the chokepoint */
  portwatchLabel?: string;
  /** what PortWatch does or does not count here */
  portwatchNote?: string;
  /** chokepoint id whose PortWatch series is shown on this page, under that chokepoint's own name */
  seriesFrom?: string;
  /** related chokepoint ids offered as links */
  seeAlso?: string[];
  summary: string;
  s: string;
}

/** data/freight/port-traffic/<PortWatch port id>.json — weekly sums of PortWatch's daily port calls and estimated tonnes (pipeline/freight/portwatch_ports.py) */
export interface PortTraffic {
  id: string;
  /** PortWatch's own name of the port */
  name: string;
  s: string;
  /** the last day of data when the file was written, ISO date */
  y: string;
  /** the Monday of the first week, ISO date */
  start: string;
  step: 'week';
  /** the unit of the tonnes (thousand tonnes) */
  u: string;
  dp: number;
  /** per ship type, one value per week from `start` (null: a week PortWatch did not give whole) */
  calls: PortTrafficTypes;
  exports: PortTrafficTypes;
  imports: PortTrafficTypes;
}
export interface PortTrafficTypes {
  tanker: (number | null)[];
  dry: (number | null)[];
  container: (number | null)[];
  other: (number | null)[];
}
/** data/freight/port-traffic/index.json: the ports that have no file (`none`: PortWatch returned no row; `pending`: not read yet) */
export interface PortTrafficIndex {
  checked: string;
  none: string[];
  pending?: string[];
}

/** data/freight/portwatch/<id>.json — weekly averages of daily transits since 2019 */
export interface PortwatchSeries {
  id: string;
  s: string;
  /** last date in the data */
  y: string;
  unit: string;
  /** first week start, ISO date */
  start: string;
  step: 'week';
  tanker: number[];
  dry: number[];
  container: number[];
  other: number[];
  total: number[];
  /** PortWatch's name for the counter */
  name?: string;
  /** PortWatch's estimated trade volume of the transiting vessels (tonnes of cargo, not deadweight), Mt per day */
  vol?: { unit: string; tanker: number[]; dry: number[]; container: number[]; other: number[]; total: number[] };
  /** complete calendar years: transits and estimated trade volume (Mt), the sums of the daily values; `vol` is the volume by vessel type
   * (to the tonne, one value per year; `total` is `mt` before its rounding to 0.1; container and other are the cargo ships together) */
  annual?: { years: number[]; transits: number[]; mt: number[]; vol?: { tanker: number[]; dry: number[]; container: number[]; other: number[]; total: number[] } };
  headline?: Fig;
  headlineVol?: Fig;
  /** the last `days` days against the same days a year earlier and the average of `refYear` scaled to the same length (transits; Mt of estimated trade volume) */
  compare?: {
    to: string;
    days: number;
    yearAgoTo: string;
    refYear: number;
    transits: { now: number | null; yearAgo: number | null; avg2023: number | null };
    mt: { now: number | null; yearAgo: number | null; avg2023: number | null };
  };
}

/** data/freight/chokepoint-lanes.json — mapped lanes that cross each chokepoint (from the lanes' `via`). */
export interface ChokepointLanes {
  s: string;
  y: number | string;
  unit: string;
  n?: string;
  /** lane group -> commodity id, label, year, customs source and seaborne trade of the group (Mt) */
  groups: Record<string, { k: string; label: string | null; y: number; s: string; seaborne: number }>;
  /**
   * chokepoint id -> [group, origin ISO3, destination ISO3, Mt, certain, whole], largest first; certain is 1 when the passage is in the pair's `via`, 0 when it is one of several it may
   * use; whole, only on a row that is a part of its pair (a trade of the United States counted by coast), is the tonnage of the pair, Mt
   */
  chokepoints: Record<string, [string, string, string, number, (0 | 1)?, number?][]>;
}

/** One part of a trade of the United States: its coast (the Atlantic one with the Gulf, the Great Lakes and the Caribbean), its share, the passages it has to cross and those it may cross. */
export interface CoastPart {
  c: 'atlantic' | 'pacific';
  w: number;
  via: string[];
  alt: string[];
  /** the partner has ports on this ocean too, and no page read names one for the cargo: the way of the part starts or ends on the other ocean, and it only may cross what that way has to cross */
  partnerCoast?: true;
}

export interface FreightEvent {
  id: string;
  date: string;
  end?: string;
  title: string;
  kind: 'conflict' | 'canal' | 'weather' | 'policy' | 'accident' | 'market' | 'infrastructure';
  chokepoints?: string[];
  routes?: string[];
  /** commodity, country and asset ids the event's own text names */
  commodities?: string[];
  countries?: Iso3[];
  assets?: string[];
  summary: string;
  impact?: string;
  src: string;
  /** other pages that support the text */
  also?: { label: string; url: string }[];
  /** date the text was checked against its source (ISO); absent when it was not */
  checked?: string;
  /** price series (ids of data/prices/index.json) to read for a commodity when the catalogue has several markets, e.g. { "natural-gas": "ttf-m" } */
  series?: Record<string, string>;
}

/** Sea through a foreign port: the landlocked end's cargo sails from (or to) this port. */
export interface LaneTransit {
  port: string;
  /** country of the port */
  c: Iso3;
  s: string;
  url?: string;
  /** what the page names: the cargo, or the port in general (one of the bases of PortRef) */
  basis?: string;
  /** the month its page was read (YYYY-MM) when it is not the file's `portsRead` */
  read?: string;
  /** the end has no coast at all (adjacency data); false: it has one and still ships through this foreign port (DR Congo) */
  landlocked?: boolean;
}

/** One load and discharge port pair of a lane whose ports are not decided by a rule (a coast option). */
export interface LaneOption {
  load: string;
  discharge: string;
  nm: number;
  days: number;
  via: string[];
  /** lists of passages of which this voyage crosses one, or may cross the only one; on a lane with `drawn`, whose own `viaAlt` puts those of every port together */
  viaAlt?: string[][];
  /** share of the trade, when a measured split exists */
  w: number | null;
}

/** What a history point stands for: estimated from value, kept although it looks odd, no customs record, hidden as suspect, repaired, flagged by a check. */
export type HistFlag = 'est' | 'kept' | 'nodata' | 'suspect' | 'repaired' | 'check';

/** A seaborne lane: origin-destination country pair for one commodity group, with geometry. */
export interface Lane {
  /** "<group>:<o>-<d>" */
  id: string;
  /** atlas commodity id */
  k: string;
  /** commodity group (customs product group), e.g. "copper-ore" */
  p: string;
  o: Iso3;
  d: Iso3;
  /** "main" (drawn with no year chosen) or "history" (drawn only in a year when it was large); absent in files from before the pairs table */
  set?: 'main' | 'history';
  /** `mixed`: the trade moves by sea and overland and the split is not known; absent = sea */
  mode?: 'mixed';
  /** sea through a foreign port, for a landlocked end (the loading end when both ends are landlocked) */
  transit?: LaneTransit;
  /** the discharging end's transit port, when both ends are landlocked */
  transit2?: LaneTransit;
  /** port ids, see LaneFile.ports */
  load: string[];
  discharge: string[];
  /** how the ports were chosen: one gateway, a coast rule, a measured split, or several coasts with nothing to decide between them */
  portBasis?: 'single' | 'rule' | 'measured' | 'open';
  /** with `portBasis` "open": a coast rule of the atlas chose the principal port of one end or both */
  portRule?: boolean;
  /** the other coasts, with their distances, when `portBasis` is "open" or "measured" */
  opts?: LaneOption[];
  /** with `portBasis` "measured": the share of the trade that left or landed in the customs district of the lane's port of the United States, 0..1 */
  w?: number;
  /** the statistic behind the shares of a "measured" lane: source id, year and the month it was read; it also names the port where a lane into the United States lands */
  wSrc?: { s: string; y: number; read?: string };
  /** typical vessel classes, primary first (Atlas assumption) */
  vclass: string[];
  distanceNm: number;
  days: number;
  /** passages every option of the lane has to cross */
  via: string[];
  /** lists of passages of which one is used (parallel straits, other coasts) */
  viaAlt?: string[][];
  /** the passages of the voyage drawn, between the main ports, where the other ports of the lane change them (`via` and `viaAlt` are those of every option): see lib/coasts.ts */
  drawn?: { via: string[]; viaAlt: string[][] };
  /** the parts of a trade of the United States by coast, the largest first, when they do not all cross what the route drawn crosses: the pages of the passages count them, not the route */
  coasts?: CoastPart[];
  /** latest-year flow; `est` = tonnage estimated from the declared value (source id `atlas`) */
  flow: Fig & { est?: boolean };
  /** share of the group's seaborne trade, 0..1 (latest year); null for a mixed lane */
  share: number | null;
  /** share of the destination's imports of this group, 0..1; absent when the tonnage is estimated */
  shareDest?: number | null;
  /** annual volumes (LaneFile.unit) for LaneFile.years; null = no figure shown that year (see histFlags) */
  hist: (number | null)[];
  histNote?: string;
  /** flag and note per year (keys are years) */
  histFlags?: Record<string, HistFlag>;
  histNotes?: Record<string, string>;
  /** the years of `histFlags` marked `est` whose tonnage is made from a volume in the United States' own export statistics, not from the declared value */
  histVolume?: string[];
  /** the source id of the volume of each of those years (the chart's source line names them) */
  histSrc?: Record<string, string>;
  /** `hist` is the pair in all modes, while the lane's own tonnage is its share by sea (a pair whose split by mode is known) */
  histAll?: boolean;
  /** source id of the tonnage by sea of a pair of two mainland countries of the EU: the flow and every year of `hist` are the part by sea (0: none that year; null with the
   * flag `nodata`: sea or land not known that year) */
  seaSrc?: string;
  /** id in data/freight/caveats.json */
  caveat?: string;
  /** geometry [lon, lat][]; longitudes are unwrapped (may exceed ±180) */
  g: [number, number][];
  /** the first of `alts`, for views that show one */
  alt?: AltRouting & { g: [number, number][] };
  alts?: (AltRouting & { g: [number, number][] })[];
  /** why no alternative is shown */
  altNote?: string;
  /** a voyage in two ships, with a pipeline between them (Guyana's crude across Panama), or a part of the trade that can go so (Colombia's): one sentence and its pages. The line, the
   * distance and the days of the first are those of both voyages */
  way?: { n: string; src: PageRef[] };
  status?: StatusNote[];
}

/** data/freight/lanes/<group>.json */
export interface LaneFile {
  group: string;
  k: string;
  label?: string | null;
  unit: string;
  y: number;
  s: string;
  /** "YYYY-MM": the month the pages named for the ports of this file were read (the gateway modules state it; no row carries its own) */
  portsRead?: string;
  years: number[];
  /** seaborne total per year (unit): sea and transit pairs, after cleaning */
  seaborne: number[];
  /** tonnage per year of the pairs whose split between sea and land is not known (they are in no seaborne total) */
  mixed?: number[];
  /** all-modes world trade per year (unit) */
  world: number[];
  /** group-level warnings per year (keys are years) */
  yearNotes?: Record<string, string>;
  /** share of the latest year's seaborne tonnes estimated from value, 0..1 */
  est?: number;
  /** the same share for every year of `years` */
  estY?: number[];
  /** of `est` and `estY`, the part made from a volume in the United States' own export statistics (the rest is from the declared value); absent when none is */
  estVol?: number;
  estVolY?: (number | null)[];
  /** where a pair whose split by mode is known for some years only enters the seaborne series: one sentence, built from the data */
  breakNote?: string;
  coverage?: { lanes: number; share: number };
  /** per exporter: seaborne tonnes not on a main lane, the number of pairs and, of those tonnes, the part that is an Atlas estimate */
  rest?: { o: Iso3; v: number; n: number; est?: number }[];
  ports: Record<string, PortRef>;
  lanes: Lane[];
}

/**
 * data/freight/pairs/<group>.json: every recorded pair of the latest year, one row each, whatever its mode.
 * `cols` names the columns of `rows`: o, d, kt (customs tonnes, thousands), m (mode: 0 sea, 1 sea via a
 * transit port, 2 mixed, 3 land, 4 sea or land not known), load and dis (index in `ports`, -1 when not routed), nm (distance of the
 * main route), cls (index in `classes`, -1 none), via and alt (bit masks over `gates`: passages every option
 * has to cross, and passages only some options cross), f (bit 0 tonnage estimated from value, bit 1 a caveat
 * applies, bit 2 a main lane exists, bit 3 a check flags the pair, bit 4 the row is added from the importer's declaration, bit 5 with bit 0:
 * the estimate is made from a volume in the United States' own export statistics, not from the declared value).
 */
export interface PairsFile {
  group: string;
  k: string;
  y: number;
  s: string;
  unit: 'kt';
  /** sea + transit tonnes (kt): the denominator of the shares */
  seaborne: number;
  /** [code, name, country, zone, basis]: the zone is null outside the zone table; basis (an index in `bases`) is absent in older files; a code that starts with "?" is an end whose port is not known */
  ports: [string, string, string, string | null, (number | null)?, (number | null)?][];
  /** why a port is used, see PortRef.basis */
  bases?: string[];
  /** the ports of the file that are up a river, by code: the distance of every pair through them includes the leg */
  rivers?: Record<string, PortRiver>;
  /** for estimated, checked or added pairs that have no lane: the note the lane would carry, keyed "<o>-<d>" */
  notes?: Record<string, string>;
  /** the pairs the atlas adds from the importer's own declaration (bit 4 of `f`), keyed "<o>-<d>": the source id of the row, which is not the file's */
  added?: Record<string, string>;
  /** a pair whose split by mode is known has its row for the part by sea; the rest of its tonnage did not go by sea between the two countries: [o, d, kt, source id of the split] */
  rest?: [Iso3, Iso3, number, string?][];
  /** source id of the tonnage by sea of the pairs of two mainland countries of the EU, when the file has one */
  seaSrc?: string;
  classes: string[];
  /** chokepoint ids, bit order of the `via` and `alt` masks (at most 31) */
  gates: string[];
  cols: string[];
  rows: (string | number)[][];
  /** ends of routed rows that ship through a foreign port and have no coast at all (adjacency data) */
  landlocked?: Iso3[];
  /**
   * The pairs of the United States that the passages count by coast, keyed "<o>-<d>": for each part of the tonnage its share (they sum to 1), the mask of the passages it has
   * to cross and the mask of those it may cross. The row's own masks are those of the route drawn. Absent for a pair whose parts all cross what the route drawn crosses.
   */
  coasts?: Record<string, [number, number, number][]>;
  /**
   * The statistic that gives the port of the United States of the rows with bit 6 of `f` (the port of the customs districts of that very trade, not the usual port of the cargo), by the
   * role of that port: its source id, its year and the month it was read. Absent in a file with no such row.
   */
  customs?: Partial<Record<'load' | 'discharge', { s: string; y: number; read?: string }>>;
}

/**
 * data/freight/caveats.json: reporting gaps and relabelled origins, by id. `d` null = every destination of the origin. An entry with `pairs` (kind "counted-twice": the
 * customs file probably holds the country's cargo of the year `y` twice) is about the exports of `o` or the imports of `d`, the other being null, with the partners of `pairs`.
 */
export interface CaveatEntry {
  kind: string;
  text: string;
  group: string | null;
  o: Iso3 | null;
  d: Iso3 | null;
  check?: string;
  /** the year the text is about */
  y?: number;
  /** what the note of a total that holds the cargo says */
  short?: string;
  /** a cargo counted twice: the warning of the table on the other side, by how much the figures of the partners are too high */
  partners?: string;
  /**
   * its figures: Mt and bn USD in the customs file and counted once; the rank of the country in that file and with the single count in its place; at UN Comtrade the declared
   * total and, on the `n` pairs that both declare, what the country and its partners declare
   */
  sum?: { v: number; once: number; part?: boolean; usd?: number; usdOnce?: number; rank: [number, number]; declared: number; own: number; theirs: number; n: number; read: string };
  /**
   * by partner: its own sentence and, where the tonnage of the pair is too high, Mt in the customs file (`v`), declared once by the country (`once`) and by the partner
   * (`theirs`), and what the tonnage probably is (`said`). The value of the pair has the same four fields, in bn USD (`usd`, `usdOnce`, `usdTheirs`, `usdSaid`): it is judged apart
   */
  pairs?: Record<Iso3, { n: string; v?: number; once?: number; theirs?: number; said?: TwiceSaid; usd?: number; usdOnce?: number; usdTheirs?: number; usdSaid?: TwiceSaid }>;
}
/** What the figure of a pair in the customs file probably is, in the words of pipeline/trade/caveats.py (`SAID`): the same words on the lane, on the lists and in the Route finder. */
export type TwiceSaid = 'counted twice' | 'counted more than once' | 'too high';
export type CaveatsFile = Record<string, CaveatEntry>;

// ---------------------------------------------------------------- infra & prices

export type InfraType =
  | 'mine'
  | 'field'
  | 'refinery'
  | 'lng-export'
  | 'lng-import'
  | 'pipeline'
  | 'smelter'
  | 'port'
  | 'storage';

/** Status vocabulary of an infrastructure asset (pipeline/infrastructure/README.md). */
export type InfraStatus = 'operating' | 'damaged' | 'suspended' | 'idle' | 'construction' | 'planned' | 'closed' | 'not-stated';

/** A figure of an asset: capacity (what it can do) or output (what it did in a year). */
export interface InfraFigure {
  v: number;
  /** one unit of the vocabulary: kb/d, bcm/y, Mtpa, Mt/y, kt/y, t/y, tU/y */
  u: string;
  /** year the figure refers to; absent when the source does not say */
  y?: number;
  /** what the figure counts ("iron ore", "100% basis") */
  n?: string;
  /** the source's own figure and unit, when v was converted */
  orig?: string;
  /** capacity only: a planned or target capacity (after ramp-up, at full production), not one the asset has reached */
  planned?: true;
}

export interface InfraOutput extends InfraFigure {
  y: number;
  what: 'production' | 'exports' | 'throughput';
}

/** Where the `operator` text of an asset comes from, and the year it is true for (pipeline/infrastructure/README.md). */
export interface InfraOwner {
  /** the year the page states the owners for; left out when the page gives none (the site then prints "read 2026") */
  y?: number;
  /** "YYYY-MM": the month the page was read, when it is not the feature's `read` */
  read?: string;
  /** "YYYY" or "YYYY-MM": since when the present owners hold the asset, when a page says so */
  since?: string;
  /** source id and page, when the owners come from another page than the feature's figures */
  s?: string;
  url?: string;
  /** what could not be confirmed: printed after "To check" */
  check?: string;
}

export interface InfraProps {
  id: string;
  name: string;
  type: InfraType;
  k: string[];
  c: Iso3;
  operator?: string;
  /** the year, and where it differs the page, of `operator`: every asset with an operator has one */
  owner?: InfraOwner;
  capacity?: InfraFigure;
  output?: InfraOutput;
  opened?: number;
  status: InfraStatus;
  /** "YYYY" or "YYYY-MM": when the status was true */
  statusAsOf?: string;
  statusNote?: string;
  note?: string;
  s: string;
  /** "YYYY-MM": the month the page was read. Never the year of a figure. */
  read?: string;
  /** "approx": the point is a town, a centroid or a schematic position */
  coord?: 'site' | 'approx';
  /** countries crossed (pipelines) */
  cs?: Iso3[];
  /** pipelines */
  product?: string;
  length_km?: number;
  /** source page */
  url?: string;
  /** ports: the code of the place in the trade engine (pipeline/freight/ports.py), a UN/LOCODE where it has one */
  locode?: string;
  /** ports: other codes of the trade engine that name this place */
  engine?: string[];
  /** ports: the IMF PortWatch port id */
  portwatch?: string;
  /** ports with a `portwatch` id: one sentence for a series that is not quite the port's own (the port page prints it under the name of the PortWatch port) */
  portwatchNote?: string;
  /** ports: the largest ship or the deepest berth a page states */
  limits?: PortLimits;
  /** ports: the largest vessel class of the atlas each segment can take by the published limits (derived by the atlas) */
  maxClass?: PortMaxClass;
  /** ids of the price series quoted at this place (data/prices/index.json) */
  prices?: string[];
}

/** The class a segment of a port can take (pipeline/infrastructure/port_limits.py): one class, or two when the rules disagree. */
export interface PortClassEntry {
  id: string;
  /** the limit is above the band of the largest class of the segment */
  orLarger?: true;
  /** classes between this one and the next one ruled out that have no standard vessel to compare: not ruled out */
  also?: string[];
  /** "By deadweight", "By the 14 m draught" */
  by: string;
  /** one sentence: what the class rests on */
  basis: string;
}
export interface PortMaxClass {
  dry?: { classes: PortClassEntry[] };
  tanker?: { classes: PortClassEntry[] };
  gas?: { classes: PortClassEntry[] };
  /** the method, an Atlas estimate */
  n: string;
}

/** Physical limits of a port: metres and deadweight tonnes, as a page states them. */
export interface PortLimits {
  draught?: number;
  loa?: number;
  beam?: number;
  dwt?: number;
  /** true: `draught` is a water depth (of a berth or channel), not a ship's draught */
  depth?: true;
  /** the segment of the berths the limits are stated for */
  seg?: 'dry' | 'tanker' | 'gas';
  /** the vessel class the page itself names for these berths */
  cls?: string;
  /** the berth or terminal the limits are stated for, when not the whole port ("Jurong Port bulk berths") */
  at?: string;
  /** which berth or channel, and at which tide when stated */
  n: string;
  s: string;
  url: string;
  /** year of the statement; absent when the page does not say */
  y?: number;
}

/**
 * One entry of the World Port Index for a port (data/infrastructure/wpi.json, pipeline/infrastructure/wpi_limits.py): the
 * publication's own figures in metres, as it lists them. A figure the publication does not state is absent. There is no
 * `s`, `y` or `v` key: the source is the file's, and the file has no year of its own.
 */
export interface WpiEntry {
  /** the publication's port number and the entry's name */
  n: number;
  name: string;
  /** UN/LOCODE of the entry */
  lc?: string;
  /** how the entry was matched to the port, and the distance in km: audit trail, not shown */
  by: 'code' | 'name' | 'review';
  km: number;
  why?: string;
  size?: 'Very Small' | 'Small' | 'Medium' | 'Large';
  type?: string;
  /** tidal range */
  tide?: number;
  /** least depths: channel, anchorage, cargo pier, oil terminal, LNG terminal */
  chan?: number;
  anch?: number;
  pier?: number;
  oil?: number;
  lng?: number;
  /** the largest ship the publication states: length, beam, draught; and the same for offshore berths */
  loa?: number;
  beam?: number;
  draft?: number;
  oloa?: number;
  obeam?: number;
  odraft?: number;
  pilot?: 'Yes' | 'No';
  tideRes?: 'Yes' | 'No';
}

/**
 * data/infrastructure/wpi.json: `read` is the month the atlas read the file; `captured` the day the Internet Archive captured the
 * publisher's address that the file is a copy of (absent when the file comes from the publisher itself); `edition` is the
 * publication's own, or null when it is not stated.
 */
export interface WpiFile {
  s: string;
  read: string;
  captured?: string;
  edition: string | null;
  ports: Record<string, WpiEntry>;
}

/**
 * data/freight/port-split/usa-load.json: the split of the United States' exports between the places of its sources' files (customs districts of the Census
 * Bureau and the EIA, terminals), per lane group. A row is [place key, value] in the source's own unit, in thousands, largest first, the last row
 * `"*"` for the places not listed; no share is stored. `all` is every destination; `to` has an entry only for a destination with a lane, and is empty for a
 * group whose source has no destination (crude oil). `s` is `atlas` (the sums and the shares are the atlas's); `inputs` are the registry ids of the original data.
 *
 * usa-discharge.json is the same for the imports (`d` in place of `o`, `all` every seller): `from` has the seller of every main lane, with no row when the Bureau recorded no arrival
 * by ship, and every other seller by sea of which it recorded enough (the floors of pipeline/freight/build_port_arrivals.py); `port`, for the districts that the trade needs, the customs
 * port that received the most and its share of the district; `ports` names them.
 */
export interface PortSplitGroup {
  kind: 'customs district' | 'terminal';
  basis: string;
  y: number;
  s: string;
  inputs: string[];
  read: string;
  all?: [string, number][];
  to?: Record<string, [string, number][]>;
  from?: Record<string, [string, number][]>;
  /** what all the places of the Pacific side have of each partner, those of the "*" row too: the lane builder cuts the trade by coast from it */
  pacific?: Record<string, number>;
  port?: Record<string, Record<string, [string, number]>>;
}
export interface PortSplitFile {
  o?: string;
  d?: string;
  side: string;
  note: string;
  places: Record<string, string>;
  ports?: Record<string, string>;
  groups: Record<string, PortSplitGroup>;
}

/** A change of basis read from the source's own description: `now` starts at `at` ("YYYY-MM"), replacing `before`. */
export interface PriceBreak {
  at: string;
  now: string;
  before: string;
  /** end of a bounded period ("YYYY-MM") */
  to?: string;
}

/** Board figures precomputed by the builder from the published values: percent changes, 52-week range. */
export interface PriceStats {
  last: { v: number; t: string };
  /** percent: w 1 week (daily series), m 1 month, q 3 months, ytd since the last observation of the previous year, y 1 year */
  chg?: { w?: number; m?: number; q?: number; ytd?: number; y?: number };
  /** lowest and highest of the last 52 weeks (12 months for a monthly series) and where the last value stands in it, 0 to 1; none for an annual series */
  rng?: { lo: number; hi: number; pos?: number };
}

export interface PriceSeriesMeta {
  id: string;
  /** commodity id of the atlas, "freight", or "index" */
  k: string;
  name: string;
  unit: string;
  /** D daily, M monthly, A annual */
  freq: 'D' | 'M' | 'A';
  s: string;
  /** "YYYY-MM-DD" (D), "YYYY-MM" (M), "YYYY" (A) */
  start: string;
  end: string;
  /** e.g. "Updated on November 03, 2026" */
  note?: string;
  /** "YYYY-MM-DD", only on a series that no scheduled job reads (the IMF's prices): the day its values were fetched */
  read?: string;
  /** what the price measures, from the source's own description */
  basis?: string;
  /** what the price is when it is not a quote or an average of quotes: a value divided by a quantity, or an index with a base */
  kind?: 'unit-value' | 'index';
  /** the assets whose price list names this series: the place where the series is quoted, from data/infrastructure */
  at?: { t: InfraType; id: string; n: string }[];
  /** dates the basis changed (monthly series) */
  breaks?: PriceBreak[];
  /** runs of calendar years whose twelve monthly values are one and the same number (what is observed, not what the source says it publishes) */
  annual?: [number, number][];
  /** months the source marks as estimates */
  est?: [string, string][];
  stats?: PriceStats;
  /** the series has no page in the atlas: the family it is listed under */
  fam?: string;
  /** annual real-price counterpart (constant 2010 US dollars) */
  real?: string;
  /** daily series: the monthly series of the same benchmark (it covers a month the daily file has too few quotes for) */
  monthly?: string;
  /** a real-price series: the nominal series it deflates. Not listed in the picker or on the board */
  realOf?: string;
  hidden?: boolean;
  /** the source stopped publishing it (kept as history) */
  closed?: boolean;
  /** decimals the source publishes (the largest number found in the series' file), monthly and daily series; absent: print as the price format does */
  dp?: number;
}

/** Packed price series. Monthly: start "YYYY-MM" + consecutive values. Annual: start "YYYY". Daily: d = days since 1970-01-01. */
export interface PriceSeries {
  id: string;
  freq: 'D' | 'M' | 'A';
  start?: string;
  d?: number[];
  v: (number | null)[];
}

/** One passage of the freight market digest: vessels and estimated cargo over 28 days, now and a year earlier. */
export interface MarketNowRow {
  id: string;
  /** vessel transits of the ship type in the window (whole vessels) */
  now: number;
  ago: number;
  /** the change of the transits in per cent, one decimal, worked out by the builder on the sums before rounding; null when there was nothing a year earlier */
  pct: number | null;
  /** PortWatch's estimated cargo of the ship type, Mt over the window (three significant figures), and its change in per cent (as `pct`) */
  mt: { now: number; ago: number; pct: number | null };
  /** the cargo of the ship type over the 52 weeks that end with the year-earlier window: what ranks the passage (Mt) */
  rankMt: number;
}

/** data/freight/market-now.json — tankers and dry bulk carriers at the five passages with the most cargo of the type (weekly job, from the portwatch files). */
export interface MarketNow {
  s: string;
  /** last day (a Sunday) of the window; the year-earlier window ends on `yearAgoTo`, 364 days before */
  to: string;
  yearAgoTo: string;
  weeks: number;
  days: number;
  rankWeeks: number;
  unit: string;
  mtUnit: string;
  types: { tanker: MarketNowRow[]; dry: MarketNowRow[] };
}

/** One series of data/freight/lanes-monthly/<group>.json: what the reporter `r` declared for the partner `p`, one value per month from the file's `from` (thousand tonnes, `null` = no figure, trailing months without a figure cut). */
export interface MonthlySeries {
  r: string;
  f: 'M' | 'X';
  p: string;
  v: (number | null)[];
  /** the declared base-year sum over the raw CEPII BACI sum of the pair, present only where it lies outside the band the builder derives */
  x?: number;
  /** the CEPII BACI figure of the pair in thousand tonnes, written with `x` (both or neither): the figure `x` is a ratio to */
  xk?: number;
  /** India's series: the share (0 to 1) of the mass of the last twelve months, and of the base year, whose net weight UN Comtrade estimated; each is written only where it is at least 0.005 */
  e12?: number;
  eb?: number;
  /** the sum of the base year as the reporter declared it (thousand tonnes), where the months of the base year are not in the file: the monthly reading of the US Census Bureau starts after it */
  b?: number;
  /** the unit of the volume the series was converted from ("bbl" barrels, "m3" cubic metres): the figures are an estimate of the atlas */
  conv?: 'bbl' | 'm3';
}

/** A reporter of a monthly file: the source, the reporter's own last month, the product codes asked for and the dates of the dataset and of the reading. */
export interface MonthlyReporter {
  r: string;
  f: 'M' | 'X';
  s: string;
  /** the name of a bloc (`EU27`) */
  name?: string;
  /** "YYYY-MM": the reporter's own first month, written only where it is after the file's `from` (the values before it are `null`) */
  from?: string;
  /** "YYYY-MM": the reporter's own latest month */
  to: string;
  codes: string[];
  /** the months whose file the source posted again and the atlas has not read again yet: month -> "YYYY-MM-DD", the date of the file whose figures the file holds */
  stale?: Record<string, string>;
  /** "YYYY-MM-DD": the date the dataset says it was updated; the date the atlas read it */
  upd?: string;
  read?: string;
  /** the share (0..1) of the group's base-year tonnes of CEPII BACI that the reporter covers, and the total (`tot`, in the file's unit) */
  cover?: { v: number; y: number; tot: number };
  /** the reporter's figures were read by hand (nothing is scheduled), on the date `read`: UN Comtrade's India */
  hand?: boolean;
  /** the reporter's figures are volumes converted to tonnes by the atlas (an Atlas estimate), and `how`: the factor in words */
  est?: boolean;
  how?: string;
  /** the United States' exports of the Bureau's base year, to all destinations, in thousand tonnes: `b` the goods of foreign origin that leave again (not in the series), `d` the domestic exports, the kind the series hold; written where `b` is at least 1 % of the two together */
  foreign?: { b: number; d: number };
}

/** data/freight/lanes-monthly/<group>.json */
export interface LanesMonthlyFile {
  group: string;
  label?: string;
  u: 'kt';
  /** the unit the lane page of the group prints (the lane file's) */
  unit: 'Mt' | 'kt';
  dec: number;
  /** "YYYY-MM": the month of `v[0]` of every series */
  from: string;
  /** the year of the lane file (CEPII BACI's latest) */
  base: number;
  /** "YYYY-MM": the latest month of any series */
  to: string;
  reporters: MonthlyReporter[];
  series: MonthlySeries[];
}

/** data/freight/lanes-monthly/index.json */
export interface LanesMonthlyIndex {
  groups: string[];
  to: string;
}
