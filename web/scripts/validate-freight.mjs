/**
 * Checks of the freight files that the Route finder, the map and the chokepoint pages read together:
 *  - lanes (data/freight/lanes/<group>.json): unique ids, `set`, `mode` and `portBasis` in their lists, main lanes
 *    at or above the floor of their group, every passage named in `via`, `viaAlt`, `alts` and `opts` is a chokepoint,
 *    every port of a lane is in the file's `ports` table, every `transit` has a source and (once the pairs table
 *    exists) every port has an `s` (a source id, or null for a port of the older tables that no gateway row sources;
 *    those are counted in a warning), every `caveat` exists in caveats.json (an entry with `pairs` names its exporter or its importer, its year and its partners), a `way` (a voyage in two ships with a pipeline between them) is a sentence with dated pages of the registry,
 *    an estimated flow carries the source id `atlas`; the optional `coasts` (the parts of a trade of the United States by coast) are those of the pairs table, and the
 *    optional `drawn` (the passages of the voyage between the main ports, where another port changes them) goes with them, or with another port (`opts`) that crosses others;
 *  - pairs (data/freight/pairs/<group>.json): at most 31 gates, all of them chokepoints, every row as long as `cols`,
 *    mode in 0..4 (4: sea or land not known, never routed), port and class indexes in range, passage masks inside the gate list, country codes known to the atlas
 *    (countries/index.json and places.json), bit 2 of `f` set exactly when the group's lane file has a main lane for the pair,
 *    sea and transit tonnes adding up to `seaborne` (within 0.1%), the optional `bases` and `notes` well formed, `f` below 128 (bit 4: a row
 *    added from the importer's own declaration, which `added` then names with its source id; bit 5: an estimate made from a volume; bit 6: a row whose
 *    port of the United States is that of the customs districts of this very trade, of which `customs` then names the statistic by the role of the port),
 *    the optional `rest` (the part that did not go by sea, of a pair whose split by mode is known) naming pairs that have a row and the source of the split,
 *    the optional `coasts` (the parts of a pair of the United States by coast) naming pairs that have a row, with shares that add up to 1;
 *  - two mainland countries of the European Union (EU_MAINLAND, the list of pipeline/trade/eu_sea.py): a lane or a sea row between them rests on Eurostat's port
 *    statistics (`seaSrc` of the lane and of the pairs file), so that no ship is drawn for a trade whose mode is not known;
 *  - the header of every lane file names the month the pages of its ports were read (`portsRead`, "YYYY-MM": the constant of ports.py);
 *  - routes (freight/routes.json): unique ids, every passage named in `via` and `viaAlt` is a chokepoint; a generated corridor
 *    route (`generated`: id "gen-...", never a benchmark, source "atlas", a note that says how it was made, corridor entries
 *    that name a customs group with a pairs file) has no pair in common with another generated route, and its distance,
 *    vessel class, ports and passages (`via`, `viaAlt`) are those of the largest pair of its corridor in the pairs table;
 *    every corridor entry names its customs group (`g`) or the groups of its commodity (`gs`); a route with no Baltic definition, no
 *    `shareCommodity` and no `history` has a source id and, when that is not `atlas`, the ISO date its page gives as its own (`pageDate`), so that the
 *    closing line of its page carries a date; a `pageDate` is always an ISO day, and no route has a field `date`;
 *  - vessel classes (freight/vessel-classes.json): a `std` that gives speed or fuel gives both, a laden and a ballast figure each, finite
 *    and above 0, with a source id of sources.json; its `more` lists the other speeds with their fuel, each slower and burning
 *    less than the one before, and `moreSrc` their page when it is another one (source id, address, month read); a `bench` names a class that exists and has a standard vessel with speed
 *    and fuel (the voyage calculator of the route pages reads both); the size band, the typical size and every `std` (the one with speed
 *    and fuel too: the calculator prints "read 2026" for it) each carry exactly one of a year (`y`, `typicalY`; an integer) and the month the
 *    page was read (`read`, `typicalRead`; YYYY-MM): a page that carries no date has the month, so that no reading year is printed as the year
 *    of a figure; the statements of the constraints
 *    and canals blocks have the pages they rest on (`constraintsSrc`, `canalsSrc.suez`, `canalsSrc.panama`: a source id of sources.json, the page's
 *    own address, exactly one date), a canal text that is not "No restriction applied by the Atlas rules ..." has its pages, and a page of the
 *    atlas's own (`atlas`, label "Atlas rules") alone holds no figure;
 *  - the registry entry of the routing network (sources.json, `eurostat-searoute`, when the registry holds it): a `version` and a `released`
 *    that is an ISO date;
 *  - the share rows of a chokepoint (chokepoints.json, `shares`): no note that names a third party the figure was read through ("via" and a capitalised name,
 *    "as reported by ..."), and a row whose source is the EIA's Global Energy Security Data (`eia-steo-security`) has a quarter ("2Q26") for its year;
 *  - the pages a sentence of a chokepoint page rests on (chokepoints.json): a passage with `limits` has a non-empty `limitsSrc`, and every page of
 *    `limitsSrc` and of `alternatives[].src` has a source id of sources.json, its own address (starting https://), a label (the name of its article) and
 *    exactly one date: `y` (an integer year), `published` or `updated` (an ISO day) or `read` ("YYYY-MM"); the old `limitsS` is gone; the pages of a
 *    `summary` (`summarySrc`) are held to the same rules and are never empty; a passage that many ships cross with AIS off (`ais`) has the sentence the
 *    site prints with its count, the reason and the pages it rests on, held to the same rules;
 *  - events (freight/events.json): unique ids, a date, every chokepoint, commodity, country and asset an event names
 *    exists in the atlas (the commodity catalogue, the country index, the infrastructure files); an optional date of
 *    check, other source pages (`also`) and price series (`series`: a commodity of the atlas and a series of prices/index.json
 *    that is of that commodity);
 *  - the split lane files of the chokepoint pages (freight/chokepoint-lanes/<id>.json, when freight/chokepoint-lanes.json exists): one for every
 *    passage of the catalogue, holding that passage's rows of the whole table (an empty list where no lane crosses it); a row that is a part of its pair
 *    (a trade of the United States counted by coast) has the tonnage of the whole pair as its sixth element, above its own;
 *  - alerts (freight/alerts.json): unique ids, an optional date of check (`checked`: only a text that was read against its
 *    source carries one), an event that exists (and, when it lists several in `events`, events that exist, the main one first), passages that exist, a severity from the list, a PortWatch figure per
 *    passage with its date, derived commodities and countries that exist, and a reason on every override; the oil flow of a figure (`flow`) is two of the
 *    passage's own published flows, and a figure carries the sentence of its passage on ships with AIS off (`ais`) when there is one;
 *  - the freight market digest (freight/market-now.json, written by pipeline/freight/build_market_now.py): its shape only, which is never
 *    stricter than the builder, which is the guard (a rule here discards the whole weekly update): exactly the keys the page reads, the source
 *    id of the registry, two ISO dates 364 days apart, five rows of distinct ids for each of the two ship types, every figure a finite number
 *    that is not negative, the two changes in per cent of a row (`pct`, `mt.pct`: a finite number or null, never recomputed here), the ranking figure
 *    not increasing down a list (two passages may print the same one). No rule reads chokepoints.json:
 *    a passage that the catalogue does not hold is a page that says so, not a reason to refuse the week's data.
 *  - the monthly series of the lanes (freight/lanes-monthly/<group>.json and index.json, when the folder exists; written by
 *    pipeline/freight/build_lanes_monthly.py): a file for a group that has a lane file, `u` kt, `from` a month, `base` the year of the lane file (the only
 *    field that follows CEPII BACI: a commit that forgets to rebuild fails here), `to` a month at or after `from`, a source id of the registry on every
 *    reporter, countries the atlas knows (or the bloc EU27), every `v` a list of figures that are finite and not negative, or null, no longer than the
 *    months from `from` to `to` and with the decimals `dec` allows, no reporter later than the file, no series under three figures, a series for every
 *    reporter and a reporter for every series, at most twelve bloc series, and an index that lists the files and the latest `to`. `dec` is 3 (thousand
 *    tonnes to the tonne). A reporter's `to` is the latest month it reported: a series may end before it (it is cut after its last figure) and never
 *    runs past it. `x` and `xk` come together (the ratio to the yearly CEPII BACI figure and that figure in kt, one decimal, above zero); `e12` and `eb`
 *    (India: the share of the mass, over the last twelve months and over the base year, whose net weight UN Comtrade estimated) are on the series of a
 *    reporter read by hand, from 0.005 to 1, three decimals at most; no file of the folder over `MAX_FILE_BYTES`;
 *  - the split of the United States' exports by customs district or terminal (freight/port-split/usa-load.json, written by pipeline/freight/build_port_split.py), when
 *    the file exists: its shape only, never that a lane exists for an entry or that every lane has one (the annual job can remove a lane, and its finish step would
 *    discard the whole update): `o` USA, `side` load, per group a `kind` of the closed list, a `basis`, a year, a source and inputs that are registry ids, a month read,
 *    rows [place key, figure] sorted by size with the "*" row last and at most seven rows, every place key named in `places`, every destination three capital letters,
 *    and none of the keys that would carry a row, a value in dollars or a container weight of the Census Bureau's file;
 *  - the split of the United States' imports by customs district (freight/port-split/usa-discharge.json, written by pipeline/freight/build_port_arrivals.py), when the file
 *    exists: the same rules with `d` USA, `side` discharge and `from` a country of origin, whose rows may be empty (no arrival by ship was recorded), and for each origin with
 *    rows the customs port of its district with half of the tonnage, else of its two largest (`port`), named in `ports`, with a share of the district above 0 and up to 1;
 *  - the trades that stand on these two files: a lane with `portBasis` "measured" has the shares and the statistic of its rows, a pair of the United States with a route has bit 6 of
 *    `f` exactly when one of the files has rows for it, and a customs port of arrival is one port of the atlas for all of them;
 *  - the official notices of the passage pages (freight/passage-notices.json, written by pipeline/freight/build_passage_notices.py), when the file exists: keys are passages of the
 *    catalogue, at most six per passage, a kind of the five, no word that reads as a present state, no digit in the text of a link, and a page of each that passes the rules of `limitsSrc`.
 * Called by validate-data.mjs; `node validate-freight.mjs [data folder]` runs it alone.
 * A tree from before the pairs table (no data/freight/pairs folder) is checked by the rules that its lane files
 * can meet; once the folder exists every lane file must also meet the rules of the new shape.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SETS = ['main', 'history'];
const MODES = ['mixed'];
const BASES = ['single', 'rule', 'measured', 'open'];
/** The mainland countries of the European Union that have a coast (pipeline/trade/eu_sea.py, MAINLAND; the Python test of that module compares the two lists). */
export const EU_MAINLAND = ['BEL', 'BGR', 'DEU', 'DNK', 'ESP', 'EST', 'FIN', 'FRA', 'GRC', 'HRV', 'ITA', 'LTU', 'LVA', 'NLD', 'POL', 'PRT', 'ROU', 'SVN', 'SWE'];
const euPair = (o, d) => o !== d && EU_MAINLAND.includes(o) && EU_MAINLAND.includes(d);
/** The third country whose ports the statistics of such a pair also count (pipeline/trade/eu_sea.py, THROUGH; the Python test compares them): Swedish ore is loaded at Narvik, in Norway.
 * A lane between two of these countries goes through a port of a third country in this case only. */
export const EU_SEA_THROUGH = { 'iron-ore:SWE': 'NOR' };
/** Why a port is used (pipeline/freight/ports.py, PUBLIC_BASES): the values of a pairs file's `bases` and of a lane file's port `basis`. */
const PORT_BASES = ['page names the cargo', 'page names the cargo in the other direction', 'page names the plant, not the cargo', 'general port of the country', 'port not known'];
/** An end that no page names a port for (ports.py, public_code): its code is this mark and the code of a point of the coast, its name says that the port is not known. */
const UNKNOWN_MARK = '?';
const UNKNOWN_NAME = 'Port not known';
const UNKNOWN_BASIS = 'port not known';
const COLS = ['o', 'd', 'kt', 'm', 'load', 'dis', 'nm', 'cls', 'via', 'alt', 'f'];
/** Smallest tonnage (Mt) of a main lane: 0.05 unless the group is listed (PLAN 2.2). */
const FLOOR = {
  coffee: 0.02, cocoa: 0.02, cotton: 0.02, 'nickel-int': 0.02, 'copper-refined': 0.02, 'zinc-ore': 0.02, aluminium: 0.03, soyoil: 0.03,
  // the minor metals (build_lanes.py FLOOR)
  'lead-ore': 0.02, 'lead-metal': 0.01, 'zinc-metal': 0.015, 'tin-metal': 0.001, 'tin-ore': 0.002, cobalt: 0.002, lithium: 0.005, 'rare-earths': 0.002,
  // the fertilisers whose default floor left their main set under the coverage floor (build_lanes.py FLOOR, package NC1)
  'potassium-sulphate': 0.01, 'ammonium-nitrate': 0.02,
  // ammonium nitrate with limestone (build_lanes.py FLOOR, package FNCB)
  'ammonium-nitrate-limestone': 0.02,
  // sunflower seed and rapeseed oil trade in small parcels (build_lanes.py FLOOR, package NC2)
  'sunflower-seed': 0.01, 'rapeseed-oil': 0.01,
  // the ferro-alloys, which trade in parcels of a few thousand tonnes (build_lanes.py FLOOR, package NC3)
  'ferro-manganese': 0.02, 'silico-manganese': 0.02, 'ferro-silicon': 0.005,
};
const floorOf = (g) => FLOOR[g] ?? 0.05;
/** A note that names a third party the figure was read through: "via" and a capitalised name, or "as reported by". The Python test of the chokepoint sources reads this line. */
export const THIRD_PARTY_NOTE = /\bvia [A-Z]|\b[Aa]s reported by\b/;
/** The river leg of a port up a river (pipeline/freight/river_legs.py): what a lane file's port (`river`) and a pairs file's `rivers` carry. */
const riverProblem = (r) =>
  !r || typeof r !== 'object'
    ? 'is not an object'
    : !(Number.isInteger(r.nm) && r.nm > 0) || !(r.km > 0) || [r.river, r.mouth, r.s, r.url, r.n].some((x) => typeof x !== 'string' || !x)
      ? 'needs river, mouth, km, nm (whole, above 0), s, url and n'
      : !/straight/.test(r.n) || !r.n.includes(`${r.nm} nm`)
        ? 'its note must give the leg in nm and say that the leg is drawn straight'
        : null;

export function validateFreight(root, errors) {
  const read = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      return null;
    }
  };
  const list = (rel) => {
    try {
      return fs.readdirSync(path.join(root, rel)).filter((f) => f.endsWith('.json')).sort();
    } catch {
      return [];
    }
  };
  const chk = read('freight/chokepoints.json');
  if (!Array.isArray(chk)) {
    errors.push('freight/chokepoints.json: missing or unreadable (the freight files are checked against it)');
    return;
  }
  const chokepoints = new Set(chk.map((c) => c.id));
  const registry = read('sources.json');
  const registryIds = Array.isArray(registry) ? new Set(registry.map((x) => x?.id)) : null;
  // the note of a ship type against PortWatch's volume is written once on the passage (`typeNotes`): a known type, a line and its reason,
  // a known regime of the cap, and no repetition of it in the estimates
  for (const c of chk) {
    for (const [t, tn] of Object.entries(c.typeNotes ?? {})) {
      const at = `chokepoints.json: ${c.id} typeNotes.${t}`;
      if (!['dry', 'tanker', 'cargo'].includes(t)) errors.push(`freight/${at}: not a ship type of the passage records`);
      if (typeof tn?.line !== 'string' || !tn.line) errors.push(`freight/${at}: no line`);
      if (typeof tn?.n !== 'string' || !tn.n) errors.push(`freight/${at}: no reason (n)`);
      if (!['sub', 'whole', 'none', null].includes(tn?.regime)) errors.push(`freight/${at}: regime "${tn?.regime}" is not sub, whole, none or null`);
      if (!c.estimates?.length) errors.push(`freight/${at}: a note of a ship type on a passage with no estimate`);
    }
    for (const [i, sh] of (c.shares ?? []).entries()) {
      const at = `freight/chokepoints.json: ${c.id} shares[${i}]`;
      if (THIRD_PARTY_NOTE.test(sh.f?.n ?? '')) errors.push(`${at}: the note names a third party the figure was read through ("${sh.f.n}"); cite the publisher's own table`);
      if (sh.f?.s === 'eia-steo-security' && !/^[1-4]Q\d{2}$/.test(String(sh.f.y ?? ''))) errors.push(`${at}: a figure of the EIA's Global Energy Security Data has a quarter (2Q26) for its year, not "${sh.f?.y}"`);
    }
    const pages = (list, what) => (Array.isArray(list) ? list : []).forEach((p, i) => {
      const why = pageRefProblem(p, registryIds);
      if (why) errors.push(`freight/chokepoints.json: ${c.id} ${what}[${i}]: ${why}`);
    });
    if (c.limits && !(Array.isArray(c.limitsSrc) && c.limitsSrc.length)) errors.push(`freight/chokepoints.json: ${c.id} has limits and no limitsSrc: every sentence of the limits rests on a page and a date`);
    if (c.limitsSrc !== undefined && !c.limits) errors.push(`freight/chokepoints.json: ${c.id} has limitsSrc and no limits`);
    if (c.limitsS !== undefined) errors.push(`freight/chokepoints.json: ${c.id} still has limitsS, which limitsSrc replaces`);
    pages(c.limitsSrc, 'limitsSrc');
    pages(c.summarySrc, 'summarySrc');
    if (c.summarySrc !== undefined && !(Array.isArray(c.summarySrc) && c.summarySrc.length)) errors.push(`freight/chokepoints.json: ${c.id} has an empty summarySrc`);
    if (c.ais !== undefined) {
      const said = (t) => typeof t === 'string' && /[a-z0-9"]\.$/.test(t);
      if (!said(c.ais?.text) || !said(c.ais?.why)) errors.push(`freight/chokepoints.json: ${c.id} has "ais" without its two sentences (text and why, each with its full stop)`);
      if (!(Array.isArray(c.ais?.src) && c.ais.src.length)) errors.push(`freight/chokepoints.json: ${c.id} has "ais" and no page it rests on (ais.src)`);
      pages(c.ais?.src, 'ais.src');
    }
    (c.alternatives ?? []).forEach((a, j) => pages(a?.src, `alternatives[${j}].src`));
    for (const e of c.estimates ?? []) {
      if (/PortWatch's (?:volume|estimate for all)/.test(e.f?.n ?? '')) errors.push(`freight/chokepoints.json: ${c.id} ${e.p ?? e.k}: the note of the ship type is repeated in the estimate (it belongs to typeNotes)`);
      // the share with a cargo that customs data probably count twice counted once goes with the note that says so, and names the countries whose cargo crosses here
      const once = e.once === undefined ? true : e.once?.v >= 0 && e.once.v <= 100 && (e.once.of === undefined || (Array.isArray(e.once.of) && e.once.of.length > 0 && e.once.of.every((x) => /^[A-Z]{3}$/.test(x))));
      if (!once || (e.once !== undefined) !== /probably counted twice/.test(e.f?.n ?? '')) errors.push(`freight/chokepoints.json: ${c.id} ${e.p ?? e.k}: once is a share in % (v) with the countries it is about (of), on an estimate whose note says what is probably counted twice, and on no other`);
    }
  }
  const hasPairs = fs.existsSync(path.join(root, 'freight/pairs'));
  const caveats = read('freight/caveats.json');
  // country codes the atlas can name: the index plus the places customs data use that it has no page for (absent in a small test folder: no check)
  const codeList = [...(read('countries/index.json') ?? []), ...(read('countries/places.json') ?? [])];
  const knownCountries = codeList.length ? new Set(codeList.map((c) => c.c)) : null;
  const bad = (file, msg) => errors.push(`freight/${file}: ${msg}`);
  const passages = (file, where, ids) => {
    if (!Array.isArray(ids)) return bad(file, `${where} is not a list`);
    for (const id of ids) if (!chokepoints.has(id)) bad(file, `${where} names "${id}", which is not a chokepoint`);
  };
  // the split files of the chokepoint pages (build_chokepoint_lanes.py): a passage page asks for its own file before it falls back to the
  // whole table, so every passage of the catalogue has one (an empty list of rows where no lane crosses it) with the rows of the table
  const lanesTable = read('freight/chokepoint-lanes.json');
  if (lanesTable) {
    const files = new Set(list('freight/chokepoint-lanes'));
    for (const [id, rows] of Object.entries(lanesTable.chokepoints ?? {})) for (const r of rows) if (r.length > 5 && !(r.length === 6 && r[5] > r[3])) bad('chokepoint-lanes.json', `${id}: the row ${JSON.stringify(r)} is a part of a pair that is not larger than it`);
    for (const id of chokepoints) {
      const file = `chokepoint-lanes/${id}.json`;
      if (!files.has(`${id}.json`)) {
        bad(file, 'missing: the page of this passage asks for it (every passage of the catalogue has one, with no rows where no lane crosses it)');
        continue;
      }
      const rows = read(`freight/${file}`)?.chokepoints?.[id];
      if (!Array.isArray(rows)) bad(file, `has no list of rows for "${id}"`);
      else if (JSON.stringify(rows) !== JSON.stringify(lanesTable.chokepoints?.[id] ?? [])) bad(file, 'does not hold the rows of freight/chokepoint-lanes.json for this passage');
    }
  }

  // ------------------------------------------------------------ pairs
  const pairGroups = new Set();
  const pairDocs = new Map();
  for (const f of list('freight/pairs')) {
    const file = `pairs/${f}`;
    const doc = read(`freight/${file}`);
    if (!doc) {
      bad(file, 'unreadable');
      continue;
    }
    pairGroups.add(f.replace(/\.json$/, ''));
    if (doc.group !== f.replace(/\.json$/, '')) bad(file, `group "${doc.group}" does not match the file name`);
    const gates = doc.gates;
    if (!Array.isArray(gates) || !Array.isArray(doc.ports) || !Array.isArray(doc.classes) || !Array.isArray(doc.cols) || !Array.isArray(doc.rows)) {
      bad(file, 'gates, ports, classes, cols and rows must all be lists');
      continue;
    }
    if (gates.length > 31) bad(file, `${gates.length} gates: the passage masks are read with 32-bit operations, so 31 is the most`);
    for (const g of gates) if (!chokepoints.has(g)) bad(file, `gate "${g}" is not a chokepoint`);
    const ix = Object.fromEntries(doc.cols.map((c, i) => [c, i]));
    const missing = COLS.filter((c) => !(c in ix));
    if (missing.length) {
      bad(file, `columns missing: ${missing.join(', ')}`);
      continue;
    }
    for (const p of doc.ports) if (!Array.isArray(p) || p.length < 4 || typeof p[0] !== 'string') bad(file, `a port entry is not [code, name, country, zone]: ${JSON.stringify(p)}`);
    // an end whose port is not known gives neither a name nor a zone, and says so in each role it is used in; a named port never has that basis
    for (const p of doc.ports) {
      if (!Array.isArray(p) || typeof p[0] !== 'string') continue;
      const unknown = p[0].startsWith(UNKNOWN_MARK);
      const said = [4, 5].filter((i) => p[i] != null).map((i) => doc.bases?.[p[i]]);
      if (unknown !== (p[1] === UNKNOWN_NAME)) bad(file, `port ${p[0]}: the name "${p[1]}" and the code do not say the same ("${UNKNOWN_NAME}" goes with a code that starts with "${UNKNOWN_MARK}")`);
      if (unknown && p[3] != null) bad(file, `port ${p[0]}: an end whose port is not known has no zone`);
      for (const b of said) if (unknown !== (b === UNKNOWN_BASIS)) bad(file, `port ${p[0]}: basis "${b}" (${unknown ? 'its port is not known' : 'it is named'})`);
    }
    // the basis of a port as a loading port (optional fifth element) and as a discharging port (optional sixth): indexes in
    // the file's `bases`, null when no pair uses the port in that role
    if (doc.bases !== undefined && !(Array.isArray(doc.bases) && doc.bases.every((b) => typeof b === 'string'))) bad(file, 'bases is not a list of strings');
    else for (const b of doc.bases ?? []) if (!PORT_BASES.includes(b)) bad(file, `bases names "${b}", which is not one of the port bases of ports.py`);
    // the ports up a river, by code: the pairs of the file through them include the leg
    for (const [id, r] of Object.entries(doc.rivers ?? {})) {
      const why = riverProblem(r);
      if (why) bad(file, `rivers.${id} ${why}`);
      if (!doc.ports.some((p) => p[0] === id)) bad(file, `rivers.${id}: not a port of the file`);
    }
    for (const p of doc.ports) {
      for (const i of [4, 5]) if (Array.isArray(p) && p[i] != null && !(Number.isInteger(p[i]) && p[i] >= 0 && p[i] < (doc.bases?.length ?? 0))) bad(file, `port ${p[0]}: basis index ${p[i]} is not in bases`);
      if (knownCountries && Array.isArray(p) && !knownCountries.has(p[2])) bad(file, `port ${p[0]}: country "${p[2]}" is not in countries/index.json or places.json`);
    }
    const range = 2 ** Math.min(gates.length, 31);
    const unknownCodes = new Set();
    const districtSides = new Set();
    let seaKt = 0;
    let n = 0;
    for (const r of doc.rows) {
      const at = `row ${n++} (${r?.[ix.o]}-${r?.[ix.d]})`;
      if (!Array.isArray(r) || r.length !== doc.cols.length) {
        bad(file, `${at} has ${r?.length} values for ${doc.cols.length} columns`);
        if (errors.length > 200) return;
        continue;
      }
      const int = (c, lo, hi) => {
        const v = r[ix[c]];
        if (!Number.isInteger(v) || v < lo || v > hi) bad(file, `${at}: ${c} = ${v} is not an integer from ${lo} to ${hi}`);
      };
      int('m', 0, 4);
      int('load', -1, doc.ports.length - 1);
      int('dis', -1, doc.ports.length - 1);
      int('cls', -1, doc.classes.length - 1);
      int('via', 0, range - 1);
      int('alt', 0, range - 1);
      int('f', 0, 127);
      int('nm', 0, 1e6);
      const kt = r[ix.kt];
      if (typeof kt !== 'number' || !(kt >= 0)) bad(file, `${at}: kt = ${kt} is not a tonnage`);
      if (typeof r[ix.o] !== 'string' || typeof r[ix.d] !== 'string') bad(file, `${at}: origin and destination must be country codes`);
      else if (knownCountries) for (const c of [r[ix.o], r[ix.d]]) if (!knownCountries.has(c)) unknownCodes.add(c);
      if (r[ix.m] === 0 || r[ix.m] === 1) seaKt += typeof kt === 'number' ? kt : 0;
      // a pair that goes overland, or whose mode is not known, has no ship: no port, no distance, no class, no passage, no lane
      if ((r[ix.m] === 3 || r[ix.m] === 4) && (r[ix.load] !== -1 || r[ix.dis] !== -1 || r[ix.nm] !== 0 || r[ix.cls] !== -1 || r[ix.via] !== 0 || r[ix.alt] !== 0 || Number(r[ix.f]) & 4))
        bad(file, `${at}: mode ${r[ix.m]} (${r[ix.m] === 3 ? 'overland' : 'sea or land not known'}) and a route or a lane`);
      if (Number(r[ix.f]) & 64) {
        if ((r[ix.o] === 'USA') === (r[ix.d] === 'USA') || r[ix.load] === -1 || r[ix.dis] === -1) bad(file, `${at}: bit 6 of f (the port of the customs districts of the trade) goes with a trade of the United States that has its two ports`);
        else districtSides.add(r[ix.d] === 'USA' ? 'discharge' : 'load');
      }
      if (euPair(r[ix.o], r[ix.d]) && ![0, 3, 4].includes(r[ix.m])) bad(file, `${at}: two mainland countries of the EU have the mode of Eurostat's port statistics (0, 3 or 4), not ${r[ix.m]}`);
      if (euPair(r[ix.o], r[ix.d]) && r[ix.m] === 0 && !doc.seaSrc) bad(file, `${at}: by sea between two mainland countries of the EU, and the file names no source for it (seaSrc)`);
    }
    for (const c of unknownCodes) bad(file, `country code "${c}" is not in countries/index.json or places.json`);
    // the shares are taken over `seaborne`: it must be the tonnes of the sea and transit rows. `seaborne` is the unrounded
    // sum, as the lane file and the commodity page give it, and each row keeps 0.1 kt (a rounding of up to 0.05 kt per row)
    const seaRows = doc.rows.filter((r) => r?.[ix.m] === 0 || r?.[ix.m] === 1).length;
    if (typeof doc.seaborne !== 'number' || Math.abs(seaKt - doc.seaborne) > Math.max(0.001 * doc.seaborne, 0.1, 0.05 * seaRows))
      bad(file, `sea and transit rows add up to ${Math.round(seaKt * 10) / 10} kt, but seaborne is ${doc.seaborne}`);
    if (doc.notes !== undefined) {
      const keys = new Set(doc.rows.map((r) => `${r?.[ix.o]}-${r?.[ix.d]}`));
      if (!doc.notes || typeof doc.notes !== 'object' || Array.isArray(doc.notes)) bad(file, 'notes is not an object');
      else for (const [k, v] of Object.entries(doc.notes)) if (!keys.has(k) || typeof v !== 'string' || !v) bad(file, `note "${k}": no row for that pair, or the text is empty`);
    }
    // bit 4 of `f` (a row added from the importer's own declaration) and the `added` list say the same thing; its source is a source id
    const addedRows = new Set(doc.rows.filter((r) => Array.isArray(r) && Number(r[ix.f]) & 16).map((r) => `${r[ix.o]}-${r[ix.d]}`));
    if (doc.added !== undefined && (!doc.added || typeof doc.added !== 'object' || Array.isArray(doc.added))) bad(file, 'added is not an object');
    else {
      const named = Object.keys(doc.added ?? {});
      for (const k of addedRows) if (!named.includes(k)) bad(file, `row ${k} is flagged as added (bit 4 of f) but has no source in added`);
      for (const k of named) if (!addedRows.has(k) || typeof doc.added[k] !== 'string' || !doc.added[k]) bad(file, `added "${k}": no flagged row for that pair, or the source id is empty`);
    }
    // bit 6 of `f` (the port of the United States comes from customs districts) and `customs` say the same thing: the statistic of each side that has such a row
    if (doc.customs !== undefined && (!doc.customs || typeof doc.customs !== 'object' || Array.isArray(doc.customs))) bad(file, 'customs is not an object');
    else {
      const named = Object.entries(doc.customs ?? {});
      if (named.map(([side]) => side).sort().join() !== [...districtSides].sort().join()) bad(file, `customs names the statistic of ${named.map(([side]) => side).join(', ') || 'no side'}, and the rows with bit 6 of f are of ${[...districtSides].join(', ') || 'no side'}`);
      for (const [side, x] of named) if (!Number.isInteger(x?.y) || (registryIds ? !registryIds.has(x.s) : typeof x.s !== 'string') || (x.read !== undefined && !MONTH.test(x.read))) bad(file, `customs.${side} is not a source of sources.json, a year and the month it was read: ${JSON.stringify(x)}`);
    }
    if (doc.rest !== undefined) {
      const keys = new Set(doc.rows.map((r) => `${r?.[ix.o]}-${r?.[ix.d]}`));
      if (!Array.isArray(doc.rest)) bad(file, 'rest is not a list');
      else for (const x of doc.rest) if (!Array.isArray(x) || x.length !== 4 || !keys.has(`${x[0]}-${x[1]}`) || typeof x[2] !== 'number' || !(x[2] >= 0) || (registryIds ? !registryIds.has(x[3]) : typeof x[3] !== 'string')) bad(file, `rest entry ${JSON.stringify(x)} is not [origin, destination, kt, source of the split] of a pair that has a row`);
    }
    if (doc.seaSrc !== undefined && registryIds && !registryIds.has(doc.seaSrc)) bad(file, `seaSrc "${doc.seaSrc}" is not in sources.json`);
    // the parts of a pair of the United States by coast (build_lanes.py, passages): [share, passages it has to cross, passages it may cross]
    if (doc.coasts !== undefined && (!doc.coasts || typeof doc.coasts !== 'object' || Array.isArray(doc.coasts))) bad(file, 'coasts is not an object');
    else {
      const keys = new Set(doc.rows.map((r) => `${r?.[ix.o]}-${r?.[ix.d]}`));
      const mask = (m) => Number.isInteger(m) && m >= 0 && m < range;
      for (const [k, parts] of Object.entries(doc.coasts ?? {})) {
        const why =
          !keys.has(k) || !k.split('-').includes('USA') ? 'is not a pair of the United States that has a row'
          : !Array.isArray(parts) || !parts.length || !parts.every((p) => Array.isArray(p) && p.length === 3 && p[0] > 0 && p[0] <= 1 && mask(p[1]) && mask(p[2])) ? 'is not a list of [share above 0 and up to 1, mask, mask], the masks inside the gate list'
          : parts.some((p) => p[1] & p[2]) ? 'has a part that has to cross a passage and may cross it'
          : Math.abs(parts.reduce((n, p) => n + p[0], 0) - 1) > 0.001 ? 'has shares that do not add up to 1'
          : null;
        if (why) bad(file, `coasts "${k}" ${why}`);
      }
    }
    pairDocs.set(f.replace(/\.json$/, ''), { file, doc, ix });
    if (errors.length > 200) return;
  }

  // ------------------------------------------------------------ lanes
  const mainLanes = new Map();
  const measuredMains = new Map();
  const measured = [];
  for (const f of list('freight/lanes')) {
    const file = `lanes/${f}`;
    const doc = read(`freight/${file}`);
    if (!doc || !Array.isArray(doc.lanes)) {
      bad(file, 'unreadable or without a lane list');
      continue;
    }
    const group = f.replace(/\.json$/, '');
    if (hasPairs && !pairGroups.has(group)) bad(file, `no pairs file freight/pairs/${f}`);
    if (typeof doc.portsRead !== 'string' || !/^\d{4}-(0[1-9]|1[0-2])$/.test(doc.portsRead)) bad(file, `portsRead "${doc.portsRead}" is not a month (YYYY-MM): the month the pages of the ports were read (ports.py PORTS_READ)`);
    const ports = doc.ports ?? {};
    for (const [id, port] of Object.entries(ports)) if (port?.basis !== undefined && !PORT_BASES.includes(port.basis)) bad(file, `port ${id}: basis "${port.basis}" is not one of the port bases of ports.py`);
    for (const [id, port] of Object.entries(ports)) if (port?.river !== undefined && riverProblem(port.river)) bad(file, `port ${id}: river ${riverProblem(port.river)}`);
    // a named port has the page that names it; an end with no page is "Port not known" (pipeline/freight/ports.py, public_code)
    for (const [id, port] of Object.entries(ports)) {
      if (!port || typeof port !== 'object') continue;
      const unknown = id.startsWith(UNKNOWN_MARK);
      if (unknown !== (port.unknown === true) || unknown !== (port.name === UNKNOWN_NAME) || (port.basis !== undefined && unknown !== (port.basis === UNKNOWN_BASIS)))
        bad(file, `port ${id}: the code, the name "${port.name}", the basis "${port.basis}" and unknown = ${port.unknown} do not say the same`);
      if (unknown && (port.s !== null || port.url !== undefined || port.zone != null)) bad(file, `port ${id}: an end whose port is not known has no source and no zone`);
      // a port of both ends has one record for each role where they differ (build_lanes.py, port_entry): each with its page, and one of them is the port's own
      if (port.as !== undefined) {
        const roles = port.as && typeof port.as === 'object' ? port.as : {};
        const flat = (r) => JSON.stringify([r?.basis, r?.s, r?.url, r?.read]);
        if (unknown || Object.keys(roles).sort().join() !== 'discharge,load') bad(file, `port ${id}: "as" is not one record for "load" and one for "discharge" of a named port`);
        else {
          for (const [role, r] of Object.entries(roles)) {
            if (!PORT_BASES.includes(r?.basis) || r.basis === UNKNOWN_BASIS) bad(file, `port ${id}, ${role}: basis "${r?.basis}" is not one of a named port`);
            if (typeof r?.s !== 'string' || !r.s) bad(file, `port ${id}, ${role}: no source page`);
            if (r?.read !== undefined && (!/^\d{4}-(0[1-9]|1[0-2])$/.test(r.read) || r.read === doc.portsRead)) bad(file, `port ${id}, ${role}: read "${r.read}" is not a month (YYYY-MM) other than the file's portsRead`);
          }
          if (flat(roles.load) === flat(roles.discharge)) bad(file, `port ${id}: "as" gives the same record twice`);
          if (![flat(roles.load), flat(roles.discharge)].includes(flat(port))) bad(file, `port ${id}: its own record is neither the one of "load" nor the one of "discharge"`);
        }
      }
      if (!unknown && port.s === null) bad(file, `port ${id} (${port.name}): no source page (s = null): give the gateway row that names it a page, or publish the end as "${UNKNOWN_NAME}"`);
      if (port.read !== undefined && (!/^\d{4}-(0[1-9]|1[0-2])$/.test(port.read) || port.read === doc.portsRead)) bad(file, `port ${id}: read "${port.read}" is not a month (YYYY-MM) other than the file's portsRead`);
    }
    const ids = new Set();
    const mains = new Set();
    mainLanes.set(group, mains);
    measuredMains.set(group, new Set());
    for (const lane of doc.lanes) {
      const at = lane.id;
      if (lane.set === 'main') mains.add(`${lane.o}-${lane.d}`);
      if (lane.set === 'main' && lane.portBasis === 'measured') measuredMains.get(group).add(`${lane.o}-${lane.d}`);
      if (ids.has(lane.id)) bad(file, `lane id ${at} appears twice`);
      ids.add(lane.id);
      if (lane.id !== `${lane.p}:${lane.o}-${lane.d}`) bad(file, `lane id ${at} does not match its group, origin and destination`);
      if (hasPairs && lane.set === undefined) bad(file, `${at}: no "set" (main or history)`);
      if (lane.set !== undefined && !SETS.includes(lane.set)) bad(file, `${at}: set "${lane.set}" is not one of ${SETS.join(', ')}`);
      if (lane.mode !== undefined && !MODES.includes(lane.mode)) bad(file, `${at}: mode "${lane.mode}" is not one of ${MODES.join(', ')}`);
      if (lane.portBasis !== undefined && !BASES.includes(lane.portBasis)) bad(file, `${at}: portBasis "${lane.portBasis}" is not one of ${BASES.join(', ')}`);
      // the shares of the customs districts: one port of the United States when its district has half of the trade, else the two largest with their shares
      // (an option with a port already listed is another port at the other end for it, and has no share of its own)
      const kind = lane.d === 'USA' ? 'port of arrival' : 'loading port';
      const plural = lane.d === 'USA' ? 'ports of arrival' : 'loading ports';
      const parts = measuredParts(lane);
      if (lane.portBasis === 'measured') {
        measured.push({ file, lane });
        if (lane.o !== 'USA' && lane.d !== 'USA') bad(file, `${at}: a measured lane has the United States at one end`);
        if (!parts.every(([, w]) => typeof w === 'number' && w > 0 && w <= 1)) bad(file, `${at}: a measured lane needs the share of each of its ${plural} (w, 0 to 1)`);
        else if (parts.reduce((n, [, w]) => n + w, 0) > 1.0001) bad(file, `${at}: the shares of its ${plural} add up to more than the trade`);
        else if (parts.length > 2 || (parts.length === 1) !== parts[0][1] >= 0.5 || (parts.length === 2 && parts[0][1] < parts[1][1])) bad(file, `${at}: a measured lane has the ${kind} of the district with half of the trade, else those of the two largest, the largest first`);
        if (!lane.wSrc || !Number.isInteger(lane.wSrc.y) || (registryIds && !registryIds.has(lane.wSrc.s))) bad(file, `${at}: a measured lane names the statistic of its shares (wSrc: a source of sources.json and a year)`);
      } else if (lane.w !== undefined || lane.wSrc !== undefined || parts.some(([, w]) => w != null)) bad(file, `${at}: w and wSrc go with portBasis "measured"`);
      if (lane.portRule !== undefined && (lane.portRule !== true || lane.portBasis !== 'open')) bad(file, `${at}: portRule is true only on a lane whose portBasis is "open"`);
      // a group under 1 Mt a year is published in kt (the file's `unit`); the floor is in Mt
      const mt = (lane.flow?.v ?? NaN) / (lane.flow?.u === 'kt' ? 1e3 : 1);
      if (lane.set === 'main' && !(mt >= floorOf(lane.p) - 1e-9)) bad(file, `${at}: a main lane of ${lane.flow?.v} ${lane.flow?.u} is under the ${floorOf(lane.p)} Mt floor of its group`);
      if (lane.flow?.u !== undefined && lane.flow.u !== doc.unit) bad(file, `${at}: the flow is in ${lane.flow.u}, the file in ${doc.unit}`);
      passages(file, `${at}: via`, lane.via ?? []);
      for (const l of lane.viaAlt ?? []) passages(file, `${at}: viaAlt`, l);
      // the parts of a trade of the United States by coast (build_lanes.py, lane_coasts): the page of the lane prints them, and the passages count those of the pairs table
      const pd = pairDocs.get(group);
      const cut = lane.mode === undefined ? pd?.doc.coasts?.[`${lane.o}-${lane.d}`] : undefined;
      if (lane.coasts !== undefined) {
        if (!Array.isArray(lane.coasts) || lane.coasts.map((p) => p?.c).sort().join() !== 'atlantic,pacific' || !lane.coasts.every((p) => p.w > 0 && p.w < 1 && Array.isArray(p.via) && Array.isArray(p.alt))) bad(file, `${at}: coasts is not one {c: atlantic, w: a share between 0 and 1, via, alt} and one of the pacific`);
        else {
          for (const p of lane.coasts) passages(file, `${at}: coasts`, [...p.via, ...p.alt]);
          if (lane.portBasis !== 'measured') bad(file, `${at}: coasts goes with a lane whose customs districts are known (portBasis "measured")`);
          // a part that only may cross, because the partner has ports on that ocean too: it has no passage that it has to cross
          if (!lane.coasts.every((p) => p.partnerCoast === undefined || (p.partnerCoast === true && !p.via.length && p.alt.length))) bad(file, `${at}: partnerCoast is true only on a part that may cross a passage and has to cross none`);
          const mask = (ids) => ids.reduce((n, id) => n + 2 ** (pd?.doc.gates ?? []).indexOf(id), 0);
          const table = (parts) => [...parts.reduce((m, [w, via, alt]) => m.set(`${via} ${alt}`, (m.get(`${via} ${alt}`) ?? 0) + w), new Map())].sort(([a], [b]) => (a < b ? -1 : 1));
          const mine = table(lane.coasts.map((p) => [p.w, mask(p.via), mask(p.alt)]));
          const theirs = table(cut ?? []);
          if (pd && (mine.length !== theirs.length || mine.some(([k, w], i) => k !== theirs[i][0] || Math.abs(w - theirs[i][1]) > 0.0003))) bad(file, `${at}: coasts is not the parts of its pair in the pairs table, which the passages count`);
        }
        // (a lane into the United States kept for its history ends at the usual port of its cargo, where the pair of the latest year, a fraction of what it was, ends at that of its districts)
      } else if (cut && !(lane.set === 'history' && lane.d === 'USA' && lane.portBasis !== 'measured')) bad(file, `${at}: the pairs table counts it by coast, and the lane has no coasts`);
      // the voyage drawn, from the main port to the main port, where another port of the trade changes its passages: the page names these two ports, and says under them the shares of a trade
      // on two coasts, or what the voyages to the other ports have to cross
      if (lane.drawn !== undefined) {
        if (!Array.isArray(lane.drawn?.via) || !Array.isArray(lane.drawn?.viaAlt) || !lane.drawn.viaAlt.every(Array.isArray)) bad(file, `${at}: drawn is not {via: [passages], viaAlt: [lists of passages]}`);
        else {
          const mine = [...lane.drawn.via, ...lane.drawn.viaAlt.flat()];
          passages(file, `${at}: drawn`, mine);
          const parts = new Set(lane.coasts ? lane.coasts.flatMap((p) => [...p.via, ...p.alt]) : [...(lane.via ?? []), ...(lane.viaAlt ?? []).flat()]);
          // (the straits of a list are a choice: their order does not count)
          const crossed = (o) => JSON.stringify([o.via ?? [], (Array.isArray(o.viaAlt) ? o.viaAlt : []).map((l) => [...l].sort())]);
          if (!lane.coasts && !(lane.opts ?? []).some((o) => crossed(o) !== crossed(lane.drawn))) bad(file, `${at}: drawn goes with a lane that has coasts, or another port (opts) that does not cross the passages of the voyage drawn`);
          else if (mine.some((id) => !parts.has(id))) bad(file, `${at}: drawn crosses ${mine.filter((id) => !parts.has(id)).join(', ')}, which no ${lane.coasts ? 'part of the trade' : 'port of the lane'} crosses`);
          if ((lane.via ?? []).some((id) => !lane.drawn.via.includes(id))) bad(file, `${at}: every port of the lane crosses ${lane.via.filter((id) => !lane.drawn.via.includes(id)).join(', ')}, and the voyage drawn does not`);
          if (JSON.stringify([lane.drawn.via, lane.drawn.viaAlt]) === JSON.stringify([lane.via, lane.viaAlt ?? []])) bad(file, `${at}: drawn repeats the passages of the lane`);
        }
      }
      for (const a of lane.alts ?? []) passages(file, `${at}: alts[].via`, a.via ?? []);
      for (const o of lane.opts ?? []) {
        passages(file, `${at}: opts[].via`, o.via ?? []);
        if (o.viaAlt === undefined) continue;
        if (!lane.drawn) bad(file, `${at}: opts[].viaAlt goes with a lane that has drawn: its own viaAlt has the passages of every port`);
        else if (!Array.isArray(o.viaAlt) || !o.viaAlt.length || !o.viaAlt.every((l) => Array.isArray(l) && l.length)) bad(file, `${at}: opts[].viaAlt is not lists of passages`);
        else passages(file, `${at}: opts[].viaAlt`, o.viaAlt.flat());
      }
      // the page names the passages of the voyage drawn, then those of the voyages to the other ports: together they are all those of the lane (a table has them where the lane has coasts)
      if (lane.drawn && !lane.coasts) {
        const said = new Set([lane.drawn, ...(lane.opts ?? [])].flatMap((x) => [...(x.via ?? []), ...(Array.isArray(x.viaAlt) ? x.viaAlt.flat() : [])]));
        const lost = [...(lane.via ?? []), ...(lane.viaAlt ?? []).flat()].filter((id) => !said.has(id));
        if (lost.length) bad(file, `${at}: neither the voyage drawn nor one to another port (opts) crosses ${lost.join(', ')}, which the lane says it may`);
      }
      const portIds = [...(lane.load ?? []), ...(lane.discharge ?? []), ...(lane.opts ?? []).flatMap((o) => [o.load, o.discharge]), ...(lane.transit ? [lane.transit.port] : []), ...(lane.transit2 ? [lane.transit2.port] : [])];
      for (const p of new Set(portIds)) {
        if (!ports[p]) bad(file, `${at}: port ${p} is not in the file's ports table`);
        else if (hasPairs && ports[p].s === undefined) bad(file, `${at}: port ${p} has no "s" (source id, or null for an end whose port is not known)`);
        else if (ports[p].s === 'wikipedia' && !ports[p].url) bad(file, `${at}: port ${p} cites wikipedia without a url`);
      }
      if (lane.transit && !lane.transit.s) bad(file, `${at}: the transit port has no source (s)`);
      if (lane.transit2 && !lane.transit2.s) bad(file, `${at}: the second transit port has no source (s)`);
      if (lane.transit2 && !lane.transit) bad(file, `${at}: transit2 without transit`);
      for (const t of [lane.transit, lane.transit2]) if (t && (!PORT_BASES.includes(t.basis) || t.basis === UNKNOWN_BASIS)) bad(file, `${at}: the transit port's basis "${t.basis}" is not one of a named port`);
      for (const t of [lane.transit, lane.transit2]) if (t?.read !== undefined && (!/^\d{4}-(0[1-9]|1[0-2])$/.test(t.read) || t.read === doc.portsRead)) bad(file, `${at}: the transit port's read "${t.read}" is not a month (YYYY-MM) other than the file's portsRead`);
      if (lane.caveat !== undefined && !(caveats && lane.caveat in caveats)) bad(file, `${at}: caveat "${lane.caveat}" is not in freight/caveats.json`);
      const cargo = caveats?.[lane.caveat];
      if (cargo?.pairs && !(cargo.group === group && (cargo.o != null ? cargo.o === lane.o && lane.d in cargo.pairs : cargo.d === lane.d && lane.o in cargo.pairs))) bad(file, `${at}: caveat "${lane.caveat}" is about the cargo of other countries`);
      if (lane.way !== undefined) {
        const pages = lane.way?.src;
        if (typeof lane.way?.n !== 'string' || !lane.way.n.trim() || !Array.isArray(pages) || !pages.length) bad(file, `${at}: way is not a sentence (n) with the pages it rests on (src)`);
        else for (const p of pages) if (pageRefProblem(p, registryIds)) bad(file, `${at}: way ${pageRefProblem(p, registryIds)}`);
      }
      // two mainland countries of the EU: the flow and the history of the lane are the part by sea of Eurostat's port statistics
      if (euPair(lane.o, lane.d) !== (lane.seaSrc !== undefined)) bad(file, `${at}: seaSrc goes with a lane between two mainland countries of the EU, and with no other`);
      if (lane.seaSrc !== undefined && ((registryIds && !registryIds.has(lane.seaSrc)) || lane.histAll || lane.mode !== undefined)) bad(file, `${at}: seaSrc "${lane.seaSrc}" is a source of sources.json, on a sea lane whose history is by sea`);
      if (lane.seaSrc !== undefined && lane.transit && EU_SEA_THROUGH[`${group}:${lane.o}`] !== lane.transit.c) bad(file, `${at}: goes through a port of ${lane.transit.c}, which the port statistics of its part by sea (seaSrc) do not count`);
      if (lane.flow?.est && lane.flow.s !== 'atlas') bad(file, `${at}: an estimated flow must carry the source id "atlas", not "${lane.flow.s}"`);
    }
  }
  // bit 2 of `f` is the pairs table's statement that a main lane exists: it must agree with the lane file it points to
  for (const [group, { file, doc, ix }] of pairDocs) {
    const mains = mainLanes.get(group) ?? new Set();
    const off = doc.rows.filter((r) => Array.isArray(r) && !!(Number(r[ix.f]) & 4) !== mains.has(`${r[ix.o]}-${r[ix.d]}`)).map((r) => `${r[ix.o]}-${r[ix.d]}`);
    if (off.length) bad(file, `${off.length} row(s) where bit 2 of f disagrees with the main lanes of lanes/${group}.json: ${off.slice(0, 5).join(', ')}`);
    // and bit 6 that its port of the United States is that of the districts: a main lane then says that it is measured
    const own = measuredMains.get(group) ?? new Set();
    const other = doc.rows.filter((r) => Array.isArray(r) && Number(r[ix.f]) & 4 && !!(Number(r[ix.f]) & 64) !== own.has(`${r[ix.o]}-${r[ix.d]}`)).map((r) => `${r[ix.o]}-${r[ix.d]}`);
    if (other.length) bad(file, `${other.length} row(s) where bit 6 of f disagrees with the measured main lanes of lanes/${group}.json: ${other.slice(0, 5).join(', ')}`);
  }
  // a caveat with `pairs` is about the cargo of one country in one year, its exports (o) or its imports (d), with the partners it names: each has its sentence, and a tonnage that is too
  // high has both figures. A caveat with no origin is always one of them. Its year and its tonnages are those of the pairs file of the group
  const near = (a, b, step) => Math.abs(a - b) <= step + 0.001 * Math.abs(b);
  for (const [id, e] of Object.entries(caveats ?? {})) {
    if (typeof e?.text !== 'string' || !e.text) bad('caveats.json', `"${id}" has no text`);
    if (!e || (e.o != null && e.pairs === undefined)) continue;
    const partners = Object.entries(e.pairs ?? {});
    if ((typeof e.o === 'string') === (typeof e.d === 'string') || !Number.isInteger(e.y) || !partners.length)
      bad('caveats.json', `"${id}" has pairs, or no origin: it must name its exporter (o) or its importer (d), not both, its year (y) and the partners it is about (pairs)`);
    for (const k of ['short', 'partners']) if (typeof e[k] !== 'string' || !e[k]) bad('caveats.json', `"${id}" has no sentence "${k}"`);
    for (const k of ['v', 'once', 'declared', 'own', 'theirs', 'n']) if (!(e.sum?.[k] > 0)) bad('caveats.json', `"${id}": its sum has no ${k}`);
    if (!(e.sum?.v > e.sum?.once)) bad('caveats.json', `"${id}": its tonnage counted once is not below that of the customs file`);
    if (!(Array.isArray(e.sum?.rank) && e.sum.rank.length === 2 && e.sum.rank.every((r) => Number.isInteger(r) && r > 0) && e.sum.rank[1] >= e.sum.rank[0]))
      bad('caveats.json', `"${id}": its rank is not that of the customs file followed by the one with the single count, the same or a lower place`);
    const pd = pairDocs.get(e.group);
    const mine = pd ? pd.doc.rows.filter((r) => Array.isArray(r) && (e.o != null ? r[pd.ix.o] === e.o : r[pd.ix.d] === e.d)) : [];
    const mt = (r) => Number(r[pd.ix.kt]) / 1000;
    if (pd && e.y !== pd.doc.y) bad('caveats.json', `"${id}" is about ${e.y}, and ${pd.file} holds ${pd.doc.y}`);
    if (pd && e.sum?.v > 0 && !near(e.sum.v, mine.reduce((n, r) => n + mt(r), 0), 0.002)) bad('caveats.json', `"${id}": its tonnage, ${e.sum.v} Mt, is not that of its rows in ${pd.file}`);
    for (const [c, p] of partners) {
      if (typeof p?.n !== 'string' || !p.n) bad('caveats.json', `"${id}": no sentence for ${c}`);
      // the tonnage and the value of the pair are judged apart: each has its figure, the single count below it and what the figure probably is, or none of the three
      for (const [v, once, said] of [['v', 'once', 'said'], ['usd', 'usdOnce', 'usdSaid']])
        if ([v, once, said].some((k) => p?.[k] !== undefined) && !(p[once] > 0 && p[v] > p[once] && TWICE_SAID.includes(p[said]))) bad('caveats.json', `"${id}": ${c} must have ${v}, ${once}, the smaller, and ${said} (${TWICE_SAID.join(', ')}), or none of them`);
      if (!pd) continue;
      const row = mine.find((r) => r[e.o != null ? pd.ix.d : pd.ix.o] === c);
      if (!row) {
        bad('caveats.json', `"${id}": ${c} has no row in ${pd.file}`);
        continue;
      }
      const of = `the row ${e.o != null ? `${e.o}-${c}` : `${c}-${e.d}`}`;
      if (!(Number(row[pd.ix.f]) & 2)) bad(pd.file, `${of} has no caveat bit (1 of f), and caveats.json has a sentence for it in "${id}"`);
      if (p?.said !== undefined && !(Number(row[pd.ix.f]) & 8)) bad(pd.file, `${of} has no check bit (3 of f), and caveats.json says in "${id}" that its tonnage is probably ${p.said}`);
      if (p?.v !== undefined && !near(p.v, mt(row), 0.0002)) bad('caveats.json', `"${id}": the ${p.v} Mt of ${c} are not the ${mt(row)} Mt of its row in ${pd.file}`);
    }
  }
  validateRoutes(read('freight/routes.json'), pairDocs, chokepoints, bad, read('sources.json'));
  validateVesselClasses(read('freight/vessel-classes.json'), read('sources.json'), bad);
  validateRoutingEdition(read('sources.json'), bad);
  validateLanesMonthly(root, errors);
  validateEvents(root, errors, { read, list, chokepoints, passages: new Map(chk.map((c) => [c.id, c])), knownCountries });
  if (read('freight/market-now.json') === null && fs.existsSync(path.join(root, 'freight/market-now.json'))) errors.push('freight/market-now.json: unreadable');
  else validateMarketNow(read('freight/market-now.json'), read('sources.json'), errors);
  validatePortSplit(root, errors, measured, pairDocs);
  validatePassageNotices(root, errors);
}

/** What the figure of a pair that a country probably declares twice is, in the words of pipeline/trade/caveats.py (SAID). */
const TWICE_SAID = ['counted twice', 'counted more than once', 'too high'];
const NOTICE_KINDS = ['statistics', 'operations', 'listing', 'season', 'link'];
const NOTICE_MAX = 6;
/** Words that make a notice read as the state of the world today (pipeline/freight/build_passage_notices.py, FORBIDDEN): a notice is what a page said on its date. */
const NOTICE_FORBIDDEN = /\b(current|currently|now|latest|until further notice)\b/i;

/**
 * The official notices of the passage pages (freight/passage-notices.json, written by pipeline/freight/build_passage_notices.py), when the file exists: keys are passages of
 * the catalogue, at most six records each, a kind of the five, a text with none of the words that read as a present state and, for a `link`, no digit, and a `page` that
 * passes `pageRefProblem` with the registry's ids. The order of the records and the hosts of the addresses are the builder's checks (it stops the build); this is the shape.
 */
export function validatePassageNotices(root, errors) {
  const at = 'freight/passage-notices.json';
  const full = path.join(root, at);
  if (!fs.existsSync(full)) return;
  const bad = (m) => errors.push(`${at}: ${m}`);
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(full, 'utf8'));
  } catch {
    return bad('unreadable');
  }
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) return bad('is not an object keyed by passage id');
  const read = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      return null;
    }
  };
  const catalogue = read('freight/chokepoints.json');
  const ids = Array.isArray(catalogue) ? new Set(catalogue.map((c) => c?.id)) : null;
  const registry = read('sources.json');
  const registryIds = Array.isArray(registry) ? new Set(registry.map((x) => x?.id)) : null;
  for (const [pid, records] of Object.entries(doc)) {
    if (ids && !ids.has(pid)) bad(`${pid}: not a passage of freight/chokepoints.json`);
    if (!Array.isArray(records) || !records.length) {
      bad(`${pid}: not a non-empty list of notices`);
      continue;
    }
    if (records.length > NOTICE_MAX) bad(`${pid}: ${records.length} notices, at most ${NOTICE_MAX}`);
    records.forEach((r, i) => {
      const w = `${pid}[${i}]`;
      if (!r || typeof r !== 'object' || Array.isArray(r)) return bad(`${w}: is not an object`);
      const keys = Object.keys(r).sort().join(',');
      if (keys !== 'kind,page,text') bad(`${w}: keys are ${keys}, not kind, page and text`);
      if (!NOTICE_KINDS.includes(r.kind)) bad(`${w}: kind ${JSON.stringify(r.kind)} is not one of ${NOTICE_KINDS.join(', ')}`);
      if (typeof r.text !== 'string' || !r.text.trim()) bad(`${w}: no text`);
      else {
        const word = NOTICE_FORBIDDEN.exec(r.text);
        if (word) bad(`${w}: the text holds "${word[1]}": a notice is what a page said on its date, not a state of the world`);
        if (r.kind === 'link' && /\d/.test(r.text)) bad(`${w}: the text of a link holds a digit`);
      }
      const why = pageRefProblem(r.page, registryIds);
      if (why) bad(`${w}: page ${why}`);
    });
  }
}

const SPLIT_KINDS = ['customs district', 'terminal'];
/** Keys that would carry a row of the Census Bureau's file, a value in dollars or the container weight: none of them is in the split file, at any depth. */
const SPLIT_FORBIDDEN_KEYS = ['usd', 'val', 'cnt', 'container', 'vessel_kg'];
const SPLIT_MAX_ROWS = 7; // six places and the "*" row of the others

/** The two split files: `end` is the field that holds the United States, `by` the table of its partners. */
const SPLIT_FILES = [
  { at: 'freight/port-split/usa-load.json', side: 'load', end: 'o', by: 'to' },
  { at: 'freight/port-split/usa-discharge.json', side: 'discharge', end: 'd', by: 'from' },
];

const PACIFIC_STATES = ['AK', 'CA', 'HI', 'OR', 'WA']; // PACIFIC_STATES of pipeline/freight/build_port_split.py: the state ends the name of a customs district

/** The ports of the United States of a measured lane, each with the share of its district: the lane's own, then those of its options (an option with a port already listed is another port at the other end). */
function measuredParts(lane) {
  const end = lane.d === 'USA' ? 'discharge' : 'load';
  const parts = [];
  for (const [id, w] of [[lane[end]?.[0], lane.w], ...(lane.opts ?? []).map((o) => [o[end], o.w])]) if (!parts.some(([seen]) => seen === id)) parts.push([id, w]);
  return parts;
}

/** The districts that a lane needs, with their shares: the one with half of the tonnage, else the two largest. */
function neededDistricts(rows) {
  const total = rows.reduce((n, r) => n + (r?.[1] ?? 0), 0);
  const named = rows.filter((r) => r?.[0] !== '*').map((r) => [r[0], r[1] / total]);
  return named[0]?.[1] >= 0.5 ? named.slice(0, 1) : named.slice(0, 2);
}

/**
 * The customs ports of the United States where one cargo has a point of its own, an oil terminal: the lines of ARRIVAL_PORTS (pipeline/freight/gateways/us_arrivals.py) that carry a cargo,
 * which test_port_arrivals.py compares with these. Every other cargo of a customs port ends at one port of the atlas.
 */
export const ONE_CARGO_POINTS = { 1102: 'crude-oil', 2001: 'crude-oil', 5104: 'refined-products' };
export const customsPoint = (customs, group) => (ONE_CARGO_POINTS[customs] === group ? `${customs} (${group})` : customs);

/**
 * The splits of the United States' exports and imports (freight/port-split): the shape of each file. That a lane exists for an entry of `to` or `from`, or that every
 * lane has an entry, is not checked here: the annual job rebuilds the lane files and a rule of that kind would discard the whole update at its finish step.
 * pipeline/freight/build_port_split.py and build_port_arrivals.py print those two facts at each release. A lane that says it is measured (`measured`: its file and
 * the lane) is held to the rows it stands on, which build_lanes.py read when it wrote it: the statistic, the year, the month read, the share of each district, and one port of
 * the atlas for each customs port of arrival (customsPoint()). So are the rows of the pairs tables (`pairs`: group to its file, document and columns): a trade of the United States with a route has the
 * port of its districts (bit 6 of `f`) when the file of its side has rows for it, and only then. A split file that was read again without the lanes fails here.
 */
export function validatePortSplit(root, errors, measured = [], pairs = new Map()) {
  const docs = new Map(SPLIT_FILES.map((f) => [f.side, { ...f, doc: validateSplitFile(root, errors, f) }]));
  const portOf = new Map();
  for (const { file, lane } of measured) {
    if (lane.o !== 'USA' && lane.d !== 'USA') continue;
    const { at, by, side, doc } = docs.get(lane.d === 'USA' ? 'discharge' : 'load');
    const bad = (m) => errors.push(`${file}: ${lane.id}: a measured lane ${m}`);
    const g = doc?.groups?.[lane.p];
    const partner = side === 'discharge' ? lane.o : lane.d;
    const rows = g?.[by]?.[partner];
    if (!Array.isArray(rows) || !rows.length) {
      bad(`has the rows of its districts in ${at}: build the lanes again after that file`);
      continue;
    }
    if (!g.inputs?.includes(lane.wSrc?.s) || lane.wSrc.y !== g.y || lane.wSrc.read !== g.read) bad(`names the statistic of ${at} (${g.inputs}, ${g.y}, read ${g.read}), not ${JSON.stringify(lane.wSrc)}`);
    const need = neededDistricts(rows);
    const parts = measuredParts(lane);
    // two districts that end at one port of the atlas give it both shares
    const shares = parts.length === 1 ? [need.reduce((n, [, s]) => n + s, 0)] : need.map(([, s]) => s);
    const west = lane.coasts?.find((p) => p?.c === 'pacific')?.w;
    const there = g.pacific?.[partner] / rows.reduce((n, r) => n + r[1], 0);
    if (west !== undefined && !(Math.abs(west - there) <= 2e-4)) bad(`has the share of the Pacific side in ${at} (${there.toFixed(4)}), not ${west}`);
    if (parts.length !== shares.length || !parts.every(([, w], i) => Math.abs(w - shares[i]) <= 1e-4)) bad(`has the shares of its districts in ${at} (${shares.map((s) => s.toFixed(4)).join(', ')}), not ${parts.map(([, w]) => w).join(', ')}`);
    if (side === 'discharge') need.forEach(([k], i) => {
      const customs = customsPoint(g.port?.[partner]?.[k]?.[0], lane.p);
      const port = (parts[i] ?? parts[0])[0];
      const seen = portOf.get(customs) ?? port;
      portOf.set(customs, seen);
      if (seen !== port) bad(`ends at ${port} for the customs port ${customs}, which is ${seen} in another lane`);
    });
  }
  for (const [group, { file, doc: table, ix }] of pairs) {
    for (const r of table.rows) {
      if (!Array.isArray(r) || (r[ix.o] === 'USA') === (r[ix.d] === 'USA')) continue;
      const { at, by, side, doc } = docs.get(r[ix.d] === 'USA' ? 'discharge' : 'load');
      const bad = (m) => errors.push(`freight/${file}: ${r[ix.o]}-${r[ix.d]}: ${m}`);
      const g = doc?.groups?.[group];
      const partner = side === 'discharge' ? r[ix.o] : r[ix.d];
      const rows = g?.[by]?.[partner];
      const has = Array.isArray(rows) && rows.length > 0;
      const flagged = !!(Number(r[ix.f]) & 64);
      if (flagged !== (has && r[ix.load] !== -1)) {
        bad(`bit 6 of f says that its port of the United States is ${flagged ? '' : 'not '}that of its customs districts, and ${at} has ${has ? '' : 'no '}rows for this trade: build the lanes again after that file`);
        continue;
      }
      if (!flagged) continue;
      const said = table.customs?.[side];
      if (!g.inputs?.includes(said?.s) || said.y !== g.y || said.read !== g.read) bad(`customs.${side} names the statistic of ${at} (${g.inputs}, ${g.y}, read ${g.read}), not ${JSON.stringify(said)}`);
      if (side !== 'discharge') continue;
      const customs = customsPoint(g.port?.[partner]?.[neededDistricts(rows)[0]?.[0]]?.[0], group);
      const port = table.ports[r[ix.dis]]?.[0];
      const seen = portOf.get(customs) ?? port;
      portOf.set(customs, seen);
      if (seen !== port) bad(`ends at ${port} for the customs port ${customs}, which is ${seen} in another trade`);
    }
  }
}

function validateSplitFile(root, errors, { at, side, end, by }) {
  const arrivals = side === 'discharge';
  const full = path.join(root, at);
  if (!fs.existsSync(full)) return null;
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(full, 'utf8'));
  } catch {
    errors.push(`${at}: unreadable`);
    return null;
  }
  const bad = (m) => void errors.push(`${at}: ${m}`);
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) return bad('is not an object') ?? null;
  let registryIds = null;
  try {
    const registry = JSON.parse(fs.readFileSync(path.join(root, 'sources.json'), 'utf8'));
    if (Array.isArray(registry)) registryIds = new Set(registry.map((x) => x?.id));
  } catch {
    // a folder with no registry is not checked for source ids
  }
  const forbidden = (v, where) => {
    if (Array.isArray(v)) v.forEach((x, i) => forbidden(x, `${where}[${i}]`));
    else if (v && typeof v === 'object') {
      for (const [k, x] of Object.entries(v)) {
        if (SPLIT_FORBIDDEN_KEYS.includes(k)) bad(`${where}.${k}: a key that would carry a row, a value in dollars or a container weight of the Bureau's file`);
        forbidden(x, `${where}.${k}`);
      }
    }
  };
  forbidden(doc, 'file');
  if (doc[end] !== 'USA') bad(`${end} is ${JSON.stringify(doc[end])}, not "USA"`);
  if (doc.side !== side) bad(`side is ${JSON.stringify(doc.side)}, not "${side}"`);
  const places = doc.places;
  for (const [name, table] of [['places', places], ...(arrivals ? [['ports', doc.ports]] : [])]) {
    if (!table || typeof table !== 'object' || Array.isArray(table)) bad(`${name} is not an object`);
    else for (const [k, v] of Object.entries(table)) if (typeof v !== 'string' || !v) bad(`${name}.${k}: no display name`);
  }
  if (!doc.groups || typeof doc.groups !== 'object' || Array.isArray(doc.groups)) return bad('groups is not an object') ?? null;
  const rowsProblem = (rows, where, mayBeEmpty = false) => {
    if (!Array.isArray(rows) || (!rows.length && !mayBeEmpty)) return bad(`${where}: not a ${mayBeEmpty ? '' : 'non-empty '}list of rows`);
    if (rows.length > SPLIT_MAX_ROWS) bad(`${where}: ${rows.length} rows, at most ${SPLIT_MAX_ROWS}`);
    let last = Infinity;
    rows.forEach((r, i) => {
      if (!Array.isArray(r) || r.length !== 2 || typeof r[0] !== 'string' || !r[0] || typeof r[1] !== 'number' || !Number.isFinite(r[1]) || r[1] < 0) {
        return bad(`${where}[${i}]: not [place key, finite number from 0]`);
      }
      if (r[0] === '*') {
        if (i !== rows.length - 1) bad(`${where}[${i}]: the "*" row of the others is not the last`);
        return;
      }
      if (r[1] > last) bad(`${where}[${i}]: ${r[1]} is above the row before it: rows are sorted by size, largest first`);
      last = r[1];
      if (places && typeof places === 'object' && !(r[0] in places)) bad(`${where}[${i}]: the place key "${r[0]}" is not in places`);
    });
  };
  for (const [g, e] of Object.entries(doc.groups)) {
    const w = `groups.${g}`;
    if (!e || typeof e !== 'object' || Array.isArray(e)) {
      bad(`${w}: not an object`);
      continue;
    }
    if (!SPLIT_KINDS.includes(e.kind)) bad(`${w}.kind is ${JSON.stringify(e.kind)}, not one of ${SPLIT_KINDS.join(', ')}`);
    if (typeof e.basis !== 'string' || !e.basis.trim()) bad(`${w}.basis is not a non-empty string`);
    if (!Number.isInteger(e.y)) bad(`${w}.y is not an integer`);
    if (typeof e.s !== 'string' || (registryIds && !registryIds.has(e.s))) bad(`${w}.s ${JSON.stringify(e.s)} is not a source id of the registry`);
    if (!Array.isArray(e.inputs) || !e.inputs.length) bad(`${w}.inputs is not a non-empty list of source ids`);
    else for (const id of e.inputs) if (typeof id !== 'string' || (registryIds && !registryIds.has(id))) bad(`${w}.inputs: ${JSON.stringify(id)} is not a source id of the registry`);
    if (!MONTH.test(String(e.read))) bad(`${w}.read ${JSON.stringify(e.read)} is not a month (YYYY-MM)`);
    rowsProblem(e.all, `${w}.all`);
    const table = e[by];
    if (!table || typeof table !== 'object' || Array.isArray(table)) bad(`${w}.${by} is not an object`);
    else {
      for (const [iso, rows] of Object.entries(table)) {
        if (!/^[A-Z]{3}$/.test(iso)) bad(`${w}.${by}: the key "${iso}" is not three capital letters`);
        rowsProblem(rows, `${w}.${by}.${iso}`, arrivals);
      }
      pacificSide(e, table, `${w}.pacific`);
      if (arrivals) customsPorts(e.port, table, `${w}.port`);
    }
  }
  return doc;

  /** What the Pacific side has of each partner: at least its districts that are named there, at most the same with the "*" row. A terminal has no state in its name: the total bounds it. */
  function pacificSide(e, table, w) {
    const west = e.pacific;
    if (!west || typeof west !== 'object' || Array.isArray(west)) return bad(`${w} is not an object`);
    for (const iso of Object.keys(west)) if (!table[iso]?.length) bad(`${w}.${iso}: no rows for this partner`);
    for (const [iso, rows] of Object.entries(table)) {
      if (!Array.isArray(rows) || !rows.length) continue;
      const sum = (keep) => rows.reduce((n, r) => n + (keep(r?.[0]) ? r[1] : 0), 0);
      const low = e.kind === 'terminal' ? 0 : sum((k) => PACIFIC_STATES.includes(String(places?.[k]).split(', ').pop()));
      const high = e.kind === 'terminal' ? sum(() => true) : low + sum((k) => k === '*');
      if (typeof west[iso] !== 'number' || !(west[iso] >= low - 0.005 && west[iso] <= high + 0.005)) bad(`${w}.${iso}: ${west[iso]}, not between ${low.toFixed(3)} (its districts of the Pacific side) and ${high.toFixed(3)} (those and the "*" row)`);
    }
  }

  /** The customs port of each district that a lane from the origin needs: a port of that district (the first two figures of its code are the district's). */
  function customsPorts(port, table, w) {
    if (!port || typeof port !== 'object' || Array.isArray(port)) return bad(`${w} is not an object`);
    for (const iso of Object.keys(port)) if (!table[iso]?.length) bad(`${w}.${iso}: no rows for this origin`);
    for (const [iso, rows] of Object.entries(table)) {
      if (!Array.isArray(rows) || !rows.length) continue;
      const want = neededDistricts(rows).map(([k]) => k);
      const got = port[iso] ?? {};
      if (Object.keys(got).sort().join() !== [...want].sort().join()) bad(`${w}.${iso}: the districts ${Object.keys(got).join(', ') || 'none'}, not ${want.join(', ')} (the one with half of the tonnage, else the two largest)`);
      for (const [k, v] of Object.entries(got)) {
        if (!Array.isArray(v) || v.length !== 2 || !doc.ports?.[v[0]] || !(v[1] > 0 && v[1] <= 1)) bad(`${w}.${iso}.${k}: not [customs port named in ports, share of the district above 0 and up to 1]`);
        else if (!String(v[0]).startsWith(k)) bad(`${w}.${iso}.${k}: the customs port ${v[0]} is not in the district ${k}`);
      }
    }
  }
}

const MONTH = /^\d{4}-(0[1-9]|1[0-2])$/;
const monthNumber = (m) => Number(m.slice(0, 4)) * 12 + Number(m.slice(5, 7)) - 1;
const BLOC = 'EU27';
const BLOC_SERIES_MAX = 12;
const MIN_FIGURES = 3;
const DEC = 3; // decimals of every value of a monthly file: thousand tonnes to the tonne
const SHARE_MIN = 0.005; // the smallest share of estimated weight that is written (e12, eb)
export const FOREIGN_SHARE = 0.01; // FOREIGN_SHARE of pipeline/freight/build_lanes_monthly.py: the share of the Bureau's exports of the base year that its exports of foreign goods must reach for `foreign` to be written
// Atlas assumption: the largest size of a monthly file, in bytes. On 4 December 2026 the largest file of the folder (crude-oil.json) was 27,784 bytes for 33
// months, 842 bytes a month if the whole file is divided by its months, which is more than a month adds (one figure to each series). At that rate
// the file stays under the ceiling for more than twenty years; the ceiling was about nine times the file of that day. A file over it is a fault of the
// builder, and a file that large would reach the size budget of the site's build at the next publication and stop every one after it.
export const MAX_FILE_BYTES = 250000;

/** Whether a series has a figure for each of the twelve months of the file's base year (`from` is the first month of v). */
function fullBaseYear(v, doc, b) {
  if (typeof b === 'number') return true; // the base year as the reporter declared it, a sum the file of December gives (the monthly cache starts after the base year)
  if (!Array.isArray(v) || !Number.isInteger(doc.base) || !MONTH.test(String(doc.from))) return false;
  const first = monthNumber(`${doc.base}-01`) - monthNumber(doc.from);
  if (first < 0) return false;
  for (let k = 0; k < 12; k += 1) {
    const x = v[first + k];
    if (x === undefined || x === null) return false;
  }
  return true;
}

/**
 * The monthly series of the lanes (freight/lanes-monthly): what build_lanes_monthly.py writes, checked against the lane files it sits beside and the
 * registry. Nothing is checked when the folder does not exist (a tree from before the monthly layer).
 */
export function validateLanesMonthly(root, errors) {
  const dir = path.join(root, 'freight/lanes-monthly');
  if (!fs.existsSync(dir)) return;
  const read = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      return null;
    }
  };
  const bad = (file, msg) => errors.push(`freight/lanes-monthly/${file}: ${msg}`);
  const registry = read('sources.json');
  const sourceIds = Array.isArray(registry) ? new Set(registry.map((x) => x?.id)) : null;
  const countries = [...(read('countries/index.json') ?? []), ...(read('countries/places.json') ?? [])];
  const known = countries.length ? new Set(countries.map((c) => c.c)) : null;
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.json') && f !== 'index.json').sort();
  const groups = [];
  let latest = null;
  for (const file of files) {
    const group = file.replace(/\.json$/, '');
    const size = fs.statSync(path.join(dir, file)).size;
    if (size > MAX_FILE_BYTES) bad(file, `${size} bytes is over the ceiling of ${MAX_FILE_BYTES} bytes for a monthly file`);
    const doc = read(`freight/lanes-monthly/${file}`);
    if (!doc || typeof doc !== 'object') {
      bad(file, 'unreadable');
      continue;
    }
    groups.push(group);
    const lane = read(`freight/lanes/${group}.json`);
    if (!lane) bad(file, `no lane file lanes/${group}.json: the file is for a group of the lane files`);
    if (doc.group !== group) bad(file, `group "${doc.group}" does not match the file name`);
    if (doc.u !== 'kt') bad(file, `u is "${doc.u}", not "kt"`);
    if (typeof doc.from !== 'string' || !MONTH.test(doc.from)) bad(file, `from "${doc.from}" is not a month (YYYY-MM)`);
    if (typeof doc.to !== 'string' || !MONTH.test(doc.to)) bad(file, `to "${doc.to}" is not a month (YYYY-MM)`);
    const monthsOk = MONTH.test(String(doc.from)) && MONTH.test(String(doc.to));
    if (monthsOk && monthNumber(doc.to) < monthNumber(doc.from)) bad(file, `to ${doc.to} is before from ${doc.from}`);
    if (lane) {
      if (doc.base !== lane.y) bad(file, `base ${doc.base} is not the year of the lane file (${lane.y}): build_lanes_monthly.py is run in the same sitting as build_lanes.py`);
      if (doc.unit !== lane.unit) bad(file, `unit "${doc.unit}" is not the unit of the lane file ("${lane.unit}")`);
    }
    if (doc.dec !== DEC) bad(file, `dec ${JSON.stringify(doc.dec)} is not ${DEC}: every value is in thousand tonnes to the tonne`);
    if (monthsOk && (latest === null || monthNumber(doc.to) > monthNumber(latest))) latest = doc.to;
    const months = monthsOk ? monthNumber(doc.to) - monthNumber(doc.from) + 1 : 0;
    const reporters = Array.isArray(doc.reporters) ? doc.reporters : [];
    const series = Array.isArray(doc.series) ? doc.series : [];
    if (!Array.isArray(doc.reporters) || !Array.isArray(doc.series)) bad(file, 'reporters and series must be lists');
    const named = new Set();
    for (const [i, r] of reporters.entries()) {
      const at = `reporters[${i}] ${r?.r}`;
      // a country can be a reporter twice: of its imports (f M) and of its exports (f X)
      if (named.has(`${r?.r}|${r?.f}`)) bad(file, `${at}: named twice`);
      named.add(`${r?.r}|${r?.f}`);
      if (r?.r !== BLOC && known && !known.has(r?.r)) bad(file, `${at}: "${r?.r}" is not a country of countries/index.json or places.json`);
      if (sourceIds && !sourceIds.has(r?.s)) bad(file, `${at}: source id "${r?.s}" is not in sources.json`);
      // the statistics of the United States, as the exporter or as the importer, are the Census Bureau's, and no other reporter's are
      if ((r?.r === 'USA') !== (r?.s === 'census-trade-monthly')) bad(file, `${at}: source "${r?.s}" is not the source of this reporter (the United States' own statistics are the Census Bureau's and no other country's are)`);
      // India's statistics are UN Comtrade's, read by hand (nothing is scheduled), and say on which day: `hand` is true and `read` is a day
      if ((r?.r === 'IND') !== (r?.s === 'comtrade-monthly')) bad(file, `${at}: source "${r?.s}" is not the source of this reporter (India's own statistics are UN Comtrade's and no other country's are)`);
      if ((r?.hand === true) !== (r?.s === 'comtrade-monthly')) bad(file, `${at}: hand ${JSON.stringify(r?.hand)}: a reporter read by hand (UN Comtrade's India) says so with hand true, and no other reporter does`);
      if (r?.hand === true && !isCalendarDay(r?.read)) bad(file, `${at}: a reporter read by hand names the day it was read (read "${r?.read}")`);
      if (typeof r?.to !== 'string' || !MONTH.test(r.to)) bad(file, `${at}: to "${r?.to}" is not a month`);
      else if (monthsOk && monthNumber(r.to) > monthNumber(doc.to)) bad(file, `${at}: to ${r.to} is after the file's ${doc.to}`);
      // from: the first month a reporter has (a reporter whose reading starts after the file's `from` has nulls before it); stale: the months whose
      // file the Bureau posted again and the atlas did not read again yet, each with the date of the file that was read
      if (r?.from !== undefined) {
        if (typeof r.from !== 'string' || !MONTH.test(r.from)) bad(file, `${at}: from "${r.from}" is not a month`);
        else if (monthsOk && monthNumber(r.from) <= monthNumber(doc.from)) bad(file, `${at}: from ${r.from} is not after the file's ${doc.from} (it is written only when it differs)`);
        else if (MONTH.test(String(r.to)) && monthNumber(r.from) > monthNumber(r.to)) bad(file, `${at}: from ${r.from} is after its to ${r.to}`);
      }
      if (r?.stale !== undefined) {
        if (!r.stale || typeof r.stale !== 'object' || Array.isArray(r.stale) || !Object.keys(r.stale).length) bad(file, `${at}: stale is not a non-empty object of month: date`);
        else
          for (const [m, d] of Object.entries(r.stale)) {
            if (!MONTH.test(m) || (MONTH.test(String(r.to)) && monthNumber(m) > monthNumber(r.to))) bad(file, `${at}: stale month "${m}" is not a month up to its to ${r.to}`);
            if (!isCalendarDay(d)) bad(file, `${at}: stale ${m} date "${d}" is not an ISO date`);
          }
      }
      // est and how: the figures of this reporter are volumes that the atlas converted to tonnes (an estimate), and how in words; the exports of the
      // United States are the only ones read in a volume unit
      if (r?.est !== undefined) {
        if (r.est !== true) bad(file, `${at}: est ${JSON.stringify(r.est)} is not true (it is written only for an estimate)`);
        if (r?.r !== 'USA' || r?.f !== 'X') bad(file, `${at}: est is written only for the exports of the United States, the one reporter read in a volume unit`);
        if (typeof r.how !== 'string' || !r.how.trim()) bad(file, `${at}: an estimate says how the volume was converted (how)`);
      } else if (r?.how !== undefined) bad(file, `${at}: how is written only with est`);
      // foreign: the Bureau's exports of goods of foreign origin and its domestic exports of the group in the base year, to all destinations, in thousand
      // tonnes; written only on the exports of the United States and only where the foreign exports reach FOREIGN_SHARE of the two together
      if (r?.foreign !== undefined) {
        const f = r.foreign;
        if (r?.r !== 'USA' || r?.f !== 'X' || r?.s !== 'census-trade-monthly') bad(file, `${at}: foreign is written only for the exports of the United States, as the Census Bureau declares them`);
        if (!f || typeof f !== 'object' || Array.isArray(f) || Object.keys(f).sort().join() !== 'b,d') bad(file, `${at}: foreign is {b, d}: the foreign and the domestic exports of the base year`);
        else {
          const factor = 10 ** (Number.isInteger(doc.dec) ? doc.dec : 0);
          for (const k of ['b', 'd']) {
            if (typeof f[k] !== 'number' || !Number.isFinite(f[k]) || f[k] <= 0) bad(file, `${at}: foreign.${k} ${JSON.stringify(f[k])} is not a finite number above zero`);
            else if (Math.abs(f[k] * factor - Math.round(f[k] * factor)) > 1e-6) bad(file, `${at}: foreign.${k} ${f[k]} has more than the ${doc.dec} decimals of the file`);
          }
          if (f.b > 0 && f.d > 0 && !(f.b >= FOREIGN_SHARE * (f.b + f.d))) bad(file, `${at}: foreign.b ${f.b} is under ${FOREIGN_SHARE * 100} % of the exports of the base year (${f.b + f.d}): it is written from that share`);
        }
      }
      if (!series.some((s) => s?.r === r?.r && s?.f === r?.f)) bad(file, `${at}: no series`);
    }
    const blocs = {};
    for (const [i, s] of series.entries()) {
      const at = `series[${i}] ${s?.r} ${s?.p}`;
      if (!reporters.some((r) => r?.r === s?.r)) bad(file, `${at}: its reporter is not in reporters`);
      for (const k of ['r', 'p']) if (s?.[k] !== BLOC && known && !known.has(s?.[k])) bad(file, `${at}: ${k} "${s?.[k]}" is not a country of countries/index.json or places.json`);
      if (s?.r !== BLOC && s?.r === s?.p) bad(file, `${at}: a country is not its own partner`);
      if (s?.f !== 'M' && s?.f !== 'X') bad(file, `${at}: f is "${s?.f}", not "M" (an import) or "X" (an export)`);
      else if (reporters.some((r) => r?.r === s?.r) && !named.has(`${s?.r}|${s?.f}`)) bad(file, `${at}: f "${s.f}" is not the flow of its reporter`);
      if (s?.r === BLOC) blocs[s.r] = (blocs[s.r] ?? 0) + 1;
      if (!Array.isArray(s?.v)) {
        bad(file, `${at}: v is not a list`);
        continue;
      }
      if (s.v.length > months) bad(file, `${at}: ${s.v.length} values for ${months} months from ${doc.from} to ${doc.to}`);
      const rep = reporters.find((r) => r?.r === s?.r && r?.f === s?.f);
      // a series is cut after its last figure, so it may end before its reporter's window; it never runs past it
      if (rep && monthsOk && MONTH.test(String(rep.to)) && s.v.length > monthNumber(rep.to) - monthNumber(doc.from) + 1)
        bad(file, `${at}: ${s.v.length} values run past its reporter's to ${rep.to} (${monthNumber(rep.to) - monthNumber(doc.from) + 1} months from ${doc.from})`);
      const factor = 10 ** (Number.isInteger(doc.dec) ? doc.dec : 0);
      s.v.forEach((v, j) => {
        if (v === null) return;
        if (typeof v !== 'number' || !Number.isFinite(v) || v < 0) bad(file, `${at}: v[${j}] ${JSON.stringify(v)} is not a finite figure that is not negative, or null`);
        else if (Math.abs(v * factor - Math.round(v * factor)) > 1e-6) bad(file, `${at}: v[${j}] ${v} has more than the ${doc.dec} decimals of the file`);
      });
      if (s.v.filter((v) => v !== null).length < MIN_FIGURES) bad(file, `${at}: fewer than ${MIN_FIGURES} figures: such a series is not written`);
      // x: the declared base-year sum over the yearly CEPII BACI sum of the pair; a ratio is only worth printing against a full base year
      if (s.x !== undefined) {
        if (typeof s.x !== 'number' || !Number.isFinite(s.x) || s.x <= 0) bad(file, `${at}: x ${JSON.stringify(s.x)} is not a finite number above zero`);
        else if (Math.abs(s.x * 100 - Math.round(s.x * 100)) > 1e-6) bad(file, `${at}: x ${s.x} has more than two decimals`);
        if (!fullBaseYear(s.v, doc, s.b)) bad(file, `${at}: x is on a series that has no figure for each month of the base year ${doc.base}`);
      }
      // xk: the CEPII BACI figure of the pair in kt that x is the ratio to; the two come together
      if (s.x !== undefined && s.xk === undefined) bad(file, `${at}: x has no xk, the CEPII BACI figure it is the ratio to`);
      if (s.xk !== undefined) {
        if (s.x === undefined) bad(file, `${at}: xk is written only with x`);
        if (typeof s.xk !== 'number' || !Number.isFinite(s.xk) || s.xk <= 0) bad(file, `${at}: xk ${JSON.stringify(s.xk)} is not a finite number above zero`);
        else if (Math.abs(s.xk * 10 - Math.round(s.xk * 10)) > 1e-6) bad(file, `${at}: xk ${s.xk} has more than one decimal`);
      }
      // e12 and eb: the share of the mass over the last twelve months and over the base year whose net weight UN Comtrade estimated (a reporter read by hand)
      for (const k of ['e12', 'eb']) {
        if (s[k] === undefined) continue;
        if (typeof s[k] !== 'number' || !Number.isFinite(s[k]) || s[k] < SHARE_MIN || s[k] > 1) bad(file, `${at}: ${k} ${JSON.stringify(s[k])} is not a share from ${SHARE_MIN} to 1`);
        else if (Math.abs(s[k] * 1000 - Math.round(s[k] * 1000)) > 1e-6) bad(file, `${at}: ${k} ${s[k]} has more than three decimals`);
        if (rep && rep.hand !== true) bad(file, `${at}: ${k} is written only on a series of a reporter read by hand`);
      }
      // b: the sum of the base year as the reporter declared it, where the months of it are not in the file
      if (s.b !== undefined) {
        if (typeof s.b !== 'number' || !Number.isFinite(s.b) || s.b <= 0) bad(file, `${at}: b ${JSON.stringify(s.b)} is not a finite number above zero`);
        else if (Math.abs(s.b * factor - Math.round(s.b * factor)) > 1e-6) bad(file, `${at}: b ${s.b} has more than the ${doc.dec} decimals of the file`);
      }
      // conv: the unit of the volume the series was converted from; every series of an estimate reporter has one and no other has
      if (s.conv !== undefined) {
        if (s.conv !== 'bbl' && s.conv !== 'm3') bad(file, `${at}: conv "${s.conv}" is not "bbl" or "m3"`);
        else if (rep && !rep.est) bad(file, `${at}: conv on a series whose reporter is not an estimate (est)`);
      } else if (rep?.est) bad(file, `${at}: a series of an estimate reporter has no conv`);
      if (rep?.from !== undefined && MONTH.test(String(rep.from)) && monthsOk) {
        const lead = monthNumber(rep.from) - monthNumber(doc.from);
        if (s.v.slice(0, lead).some((v) => v !== null)) bad(file, `${at}: a figure before its reporter's from ${rep.from}`);
      }
    }
    if ((blocs[BLOC] ?? 0) > BLOC_SERIES_MAX) bad(file, `${blocs[BLOC]} series of the bloc: at most ${BLOC_SERIES_MAX}`);
    if (reporters.length && reporters.every((r) => r?.to !== doc.to)) bad(file, `no reporter reaches the file's to ${doc.to}`);
  }
  const index = read('freight/lanes-monthly/index.json');
  if (index === null) bad('index.json', fs.existsSync(path.join(dir, 'index.json')) ? 'unreadable' : 'missing');
  else {
    groups.sort(); // the names, not the file names: "rapeseed" comes before "rapeseed-oil", whose file name "rapeseed-oil.json" comes before "rapeseed.json"
    if (JSON.stringify(index.groups) !== JSON.stringify(groups)) bad('index.json', `groups ${JSON.stringify(index.groups)} are not the files of the folder ${JSON.stringify(groups)}`);
    if (index.to !== latest) bad('index.json', `to ${index.to} is not the latest to of the files (${latest})`);
  }
}

/** The registry entry of the routing network names the installed package's version and the date of its changelog (written by build_freight.py). */
function validateRoutingEdition(sources, bad) {
  const e = Array.isArray(sources) ? sources.find((x) => x?.id === 'eurostat-searoute') : null;
  if (!e) return;
  if (typeof e.version !== 'string' || !e.version.trim()) bad('sources.json', 'eurostat-searoute: version is missing (the builder writes it from the installed package)');
  if (!isCalendarDay(e.released))
    bad('sources.json', `eurostat-searoute: released "${e.released}" is not an ISO date (YYYY-MM-DD)`);
}

/**
 * What is wrong with a page named by a block of sentences (`limitsSrc` and `alternatives[].src` of chokepoints.json; the vessel classes use the
 * same shape), or null: a source id of the registry (`sourceIds`, when the registry is there), the page's own address, its label (the name of its
 * article) and exactly one date.
 */
export function pageRefProblem(p, sourceIds) {
  if (!p || typeof p !== 'object' || Array.isArray(p)) return 'is not an object';
  if (typeof p.s !== 'string' || !p.s || (sourceIds && !sourceIds.has(p.s))) return `source id "${p.s}" is not in sources.json`;
  if (typeof p.url !== 'string' || !/^https:\/\/\S+$/.test(p.url)) return `address "${p.url}" is not an address starting https://`;
  // the label names the article ("Wikipedia, Suezmax"): with none the line prints the publisher's short name, and two articles of one publisher
  // read as the same page
  if (p.label === undefined || p.label === null) return 'has no label (the name of its article, such as "Wikipedia, Suezmax")';
  if (typeof p.label !== 'string' || !p.label.trim()) return 'label is empty';
  const given = ['y', 'published', 'updated', 'read'].filter((k) => p[k] !== undefined && p[k] !== null);
  if (given.length !== 1) return `has ${given.length ? given.join(' and ') : 'none'} of y, published, updated and read: it needs exactly one`;
  const [k] = given;
  const v = p[k];
  if (k === 'y' && !(Number.isInteger(v) && v >= 1000 && v <= 9999)) return `y "${v}" is not a year`;
  if ((k === 'published' || k === 'updated') && Number.isNaN(isoDay(v))) return `${k} "${v}" is not an ISO date (YYYY-MM-DD)`;
  if (k === 'read' && !(typeof v === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(v))) return `read "${v}" is not a month (YYYY-MM)`;
  return null;
}

/**
 * A figure of a vessel class carries exactly one of a year (`y`, an integer) and the month its page was read (`read`, YYYY-MM; the page
 * carries no date of its own): what is wrong with it, or null. A reading year kept as `y` would be printed as the year of the figure.
 */
function yearOrRead(o, yKey, readKey) {
  const given = (k) => o[k] !== undefined && o[k] !== null;
  if (given(yKey) && given(readKey)) return `has both ${yKey} and ${readKey} (a page with no date has ${readKey}, any other ${yKey})`;
  if (!given(yKey) && !given(readKey)) return `has neither ${yKey} nor ${readKey}`;
  if (given(yKey) && !(Number.isInteger(o[yKey]) && o[yKey] >= 1000 && o[yKey] <= 9999)) return `${yKey} "${o[yKey]}" is not a year`;
  if (given(readKey) && !(typeof o[readKey] === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(o[readKey]))) return `${readKey} "${o[readKey]}" is not a month (YYYY-MM)`;
  return null;
}

/**
 * The standard vessels of the classes (see the header): the voyage calculator reads the speed and the fuel of a class's `std`, or of the
 * class its `bench` names. Checked only when the file exists; the source ids only when data/sources.json exists.
 */
function validateVesselClasses(classes, sources, bad) {
  if (classes == null) return;
  if (!Array.isArray(classes)) return bad('vessel-classes.json', 'is not a list');
  const byId = new Map(classes.map((c) => [c?.id, c]));
  const sourceIds = Array.isArray(sources) ? new Set(sources.map((x) => x?.id)) : null;
  const legs = (o) => !!o && typeof o === 'object' && ['laden', 'ballast'].every((k) => typeof o[k] === 'number' && Number.isFinite(o[k]) && o[k] > 0);
  const complete = (std) => legs(std?.speed) && legs(std?.cons);
  for (const c of classes) {
    const at = `class ${c?.id}`;
    const std = c?.std;
    if (std && (std.speed !== undefined || std.cons !== undefined)) {
      for (const k of ['speed', 'cons']) {
        if (std[k] === undefined) bad('vessel-classes.json', `${at}: std gives ${k === 'speed' ? 'fuel' : 'speed'} but no ${k === 'speed' ? 'speed' : 'fuel (cons)'}`);
        else if (!legs(std[k])) bad('vessel-classes.json', `${at}: std.${k} needs a laden and a ballast figure, finite and above 0`);
      }
      if (typeof std.s !== 'string' || !std.s || (sourceIds && !sourceIds.has(std.s))) bad('vessel-classes.json', `${at}: std.s "${std.s}" is not a source id of sources.json`);
    }
    // the other speeds of the page: rows of the same shape, each slower than the one before it and burning less
    if (std?.more !== undefined) {
      if (!Array.isArray(std.more) || !std.more.length) bad('vessel-classes.json', `${at}: std.more is not a list of speeds (leave it out when the page gives one)`);
      else if (!complete(std)) bad('vessel-classes.json', `${at}: std.more needs the speed and the fuel of std first`);
      else
        std.more.forEach((m, i) => {
          if (!complete(m)) return bad('vessel-classes.json', `${at}: std.more[${i}] needs a speed and a fuel figure for both legs, finite and above 0`);
          const before = i ? std.more[i - 1] : std;
          if (!complete(before)) return;
          for (const leg of ['laden', 'ballast'])
            if (!(m.speed[leg] < before.speed[leg]) || !(m.cons[leg] < before.cons[leg])) bad('vessel-classes.json', `${at}: std.more[${i}] is not slower than the speed before it, with less fuel (${leg})`);
        });
    }
    // the page of the other speeds, when it is not the page of the record: a source, an address and the month it was read
    if (std?.moreSrc !== undefined) {
      const m = std.moreSrc;
      if (std.more === undefined) bad('vessel-classes.json', `${at}: std.moreSrc without std.more`);
      if (typeof m?.s !== 'string' || !m.s || (sourceIds && !sourceIds.has(m.s))) bad('vessel-classes.json', `${at}: std.moreSrc.s "${m?.s}" is not a source id of sources.json`);
      if (!/^https:\/\/\S+$/.test(m?.url ?? '') || !/^\d{4}-(0[1-9]|1[0-2])$/.test(m?.read ?? '')) bad('vessel-classes.json', `${at}: std.moreSrc needs the address of its page and the month it was read (YYYY-MM)`);
    }
    if (std) {
      const p = yearOrRead(std, 'y', 'read');
      if (p) bad('vessel-classes.json', `${at}: std ${p}`);
    }
    // the class page prints the speed tile with no fallback: the builder writes the record for every class (a class with no speed of its own gets the default)
    const sp = c?.speed;
    if (!sp || typeof sp !== 'object') bad('vessel-classes.json', `${at}: has no speed record (the page prints the assumed laden service speed of every class)`);
    else if (!(typeof sp.v === 'number' && Number.isFinite(sp.v) && sp.v > 0) || !(Number.isInteger(sp.y) && sp.y >= 1000 && sp.y <= 9999)) bad('vessel-classes.json', `${at}: speed needs a value above 0 and a year`);
    if (!c?.size || typeof c.size !== 'object') bad('vessel-classes.json', `${at}: has no size`);
    else
      for (const [what, y, r] of [['size', 'y', 'read'], ['typical size', 'typicalY', 'typicalRead']]) {
        const p = yearOrRead(c.size, y, r);
        if (p) bad('vessel-classes.json', `${at}: ${what} ${p}`);
      }
    if (c?.bench !== undefined) {
      const named = byId.get(c.bench?.id);
      if (!named) bad('vessel-classes.json', `${at}: bench names "${c.bench?.id}", which is not a class`);
      else if (!complete(named.std)) bad('vessel-classes.json', `${at}: bench names ${named.id}, which has no standard vessel with speed and fuel`);
    }
    validateStatements(c, at, sourceIds, bad);
  }
}

/**
 * The statements of the constraints and canals blocks of a class: each block that says something has the pages it rests on (`constraintsSrc`,
 * `canalsSrc.suez`, `canalsSrc.panama`: a source id, the page's own address, exactly one date); a canal that says "No restriction applied by the
 * Atlas rules" has no pages (the text says so by itself); a page of source `atlas` is labelled "Atlas rules" and, alone, holds no figure.
 */
function validateStatements(c, at, sourceIds, bad) {
  const check = (what, text, pages) => {
    const list = Array.isArray(pages) ? pages : [];
    list.forEach((p, i) => {
      const why = pageRefProblem(p, sourceIds);
      if (why) bad('vessel-classes.json', `${at}: ${what} page ${i + 1} ${why}`);
      else if (p.s === 'atlas' && p.label !== 'Atlas rules') bad('vessel-classes.json', `${at}: ${what} page ${i + 1} is the atlas's own and is labelled "${p.label}", not "Atlas rules"`);
    });
    if (/\d/.test(text) && list.length && list.every((p) => p?.s === 'atlas')) bad('vessel-classes.json', `${at}: ${what} has a figure and no page that holds it (the Atlas rules do not)`);
    return list.length;
  };
  if (Array.isArray(c.constraints)) {
    const n = check('constraints', c.constraints.join(' '), c.constraintsSrc);
    if (c.constraints.length && !n) bad('vessel-classes.json', `${at}: has constraints and no constraintsSrc (a statement without a page is not published)`);
    if (!c.constraints.length && c.constraintsSrc !== undefined) bad('vessel-classes.json', `${at}: has constraintsSrc and no constraint`);
  }
  if (c.canals && typeof c.canals === 'object') {
    const src = c.canalsSrc ?? {};
    for (const k of Object.keys(src)) if (k !== 'suez' && k !== 'panama') bad('vessel-classes.json', `${at}: canalsSrc.${k} is not a canal`);
    for (const k of ['suez', 'panama']) {
      const text = c.canals[k];
      if (typeof text !== 'string' || !text) { bad('vessel-classes.json', `${at}: canals.${k} is missing`); continue; }
      const n = check(`canals.${k}`, text, src[k]);
      if (/^No restriction/.test(text)) {
        if (src[k] !== undefined) bad('vessel-classes.json', `${at}: canals.${k} says no restriction is applied and has canalsSrc.${k}`);
      } else if (!n) bad('vessel-classes.json', `${at}: canals.${k} is a limit or a rule and has no canalsSrc.${k} (a statement without a page is not published)`);
    }
  }
}

/** Routes (see the header). Checked only when the file exists; the comparison with the pairs table only for a group that has a pairs file. */
/** A benchmark's definition: a code, a status from the list with its page (an ended one with its date, and the route that
 * replaced it when the atlas has it), the page of the definition and the month it was read; in each index, members once,
 * weights that add up to 100% (or none), and `covered`, the weight of the members the atlas has. A note that rests on a page of its own
 * (`noteSrc`) names it, and that page has a source id, an address and the month it was read. */
function checkDefinition(at, r, routes, bad, sourceIds) {
  const d = r.definition;
  const has = (id) => routes.some((x) => x.id === id);
  if (!r.benchmark) bad('routes.json', `${at}: a route that is not a benchmark has a definition`);
  if (!d.code) bad('routes.json', `${at}: the definition has no code`);
  if (!['active', 'suspended', 'ended'].includes(d.state)) bad('routes.json', `${at}: definition state "${d.state}" is not active, suspended or ended`);
  if (!d.stateNote || !/^https?:\/\//.test(d.stateUrl ?? '')) bad('routes.json', `${at}: the definition's status has no note or no page`);
  if (d.stateDate !== undefined && !/^\d{4}-\d{2}-\d{2}$/.test(d.stateDate)) bad('routes.json', `${at}: stateDate "${d.stateDate}" is not a date`);
  if (d.state === 'ended' && (!d.stateDate || !r.discontinued)) bad('routes.json', `${at}: an ended benchmark has a date and is marked discontinued`);
  if (d.state !== 'ended' && r.discontinued) bad('routes.json', `${at}: a discontinued route has a definition that is not ended`);
  if (d.replacedBy && !has(d.replacedBy)) bad('routes.json', `${at}: replacedBy "${d.replacedBy}" is not a route`);
  if (!d.doc || !/^https?:\/\//.test(d.url ?? '') || !d.read) bad('routes.json', `${at}: the definition has no page or no month of reading`);
  if (!Number.isInteger(d.y) || d.y < 1985 || d.y > 2100) bad('routes.json', `${at}: the definition has no year of its document (y)`);
  // a cargo the definition does not name is said so, and the atlas's reading of it is given in cargoNote, never in the definition
  if (/cargo not named/.test(d.cargo ?? '') && !/atlas's reading/.test(r.cargoNote ?? '')) bad('routes.json', `${at}: the definition names no cargo, but cargoNote does not give the atlas's reading`);
  for (const x of d.index ?? []) {
    const src = x.noteSrc;
    if (src !== undefined) {
      if (!x.note || !src?.name || !x.note.includes(src.name)) bad('routes.json', `${at}: index ${x.id} has a page for a note that does not name it (noteSrc)`);
      if (typeof src?.s !== 'string' || !src.s || (sourceIds && !sourceIds.has(src.s))) bad('routes.json', `${at}: index ${x.id}: noteSrc.s "${src?.s}" is not a source id of sources.json`);
      if (!/^https:\/\/\S+$/.test(src?.url ?? '') || !/^\d{4}-(0[1-9]|1[0-2])$/.test(src?.read ?? '')) bad('routes.json', `${at}: index ${x.id}: noteSrc needs the address of its page and the month it was read (YYYY-MM)`);
    }
    const rs = x.members.map((m) => m.r);
    if (new Set(rs).size !== rs.length) bad('routes.json', `${at}: index ${x.id} lists a member twice`);
    if (!rs.includes(at)) bad('routes.json', `${at}: index ${x.id} does not list the route among its members`);
    for (const m of x.members) if (m.in !== has(m.r)) bad('routes.json', `${at}: index ${x.id} member ${m.r} has a wrong "in" flag`);
    const ws = x.members.map((m) => m.w).filter((w) => w != null);
    if (ws.length && (ws.length !== rs.length || Math.abs(ws.reduce((a, b) => a + b, 0) - 100) > 0.01)) bad('routes.json', `${at}: the weights of index ${x.id} do not add up to 100%`);
    if (x.covered != null) {
      const w = (m) => (x.equal ? 100 / rs.length : m.w);
      const cov = x.members.filter((m) => m.in).reduce((a, m) => a + w(m), 0);
      if (Math.abs(cov - x.covered) > 0.01) bad('routes.json', `${at}: index ${x.id} says ${x.covered}% of its weight is in the atlas, not ${cov.toFixed(2)}%`);
    }
  }
}

function validateRoutes(routes, pairDocs, chokepoints, bad, sources) {
  const sourceIds = Array.isArray(sources) ? new Set(sources.map((x) => x?.id)) : null;
  if (routes == null) return;
  if (!Array.isArray(routes)) return bad('routes.json', 'is not a list');
  const ids = new Set();
  const owner = new Map();
  for (const r of routes) {
    const at = r?.id;
    if (ids.has(at)) bad('routes.json', `route id ${at} appears twice`);
    ids.add(at);
    for (const id of r.via ?? []) if (!chokepoints.has(id)) bad('routes.json', `${at}: via names "${id}", which is not a chokepoint`);
    for (const l of r.viaAlt ?? []) for (const id of l) if (!chokepoints.has(id)) bad('routes.json', `${at}: viaAlt names "${id}", which is not a chokepoint`);
    if (r.cargoNote !== undefined && (typeof r.cargoNote !== 'string' || !r.cargoNote)) bad('routes.json', `${at}: cargoNote is empty`);
    for (const x of r.rivers ?? []) if (riverProblem(x) || !x.port) bad('routes.json', `${at}: rivers entry ${riverProblem(x) ?? 'has no port'}`);
    // an entry without `g` lists the customs groups of its commodity (`gs`): the site matches a lane to a route by group, never by commodity alone
    for (const c of r.corridor ?? []) if (!c.g && !(Array.isArray(c.gs) && c.gs.length)) bad('routes.json', `${at}: a corridor entry has neither a customs group (g) nor a list of them (gs)`);
    if (r.definition) checkDefinition(at, r, routes, bad, sourceIds);
    else if (r.benchmark) bad('routes.json', `${at}: a benchmark has no definition`);
    if (r.date !== undefined) bad('routes.json', `${at}: has a field "date"; the date of the page its source names is "pageDate"`);
    if (r.pageDate !== undefined && !isCalendarDay(r.pageDate)) bad('routes.json', `${at}: pageDate "${r.pageDate}" is not an ISO date (YYYY-MM-DD)`);
    if (!r.definition && !r.shareCommodity && !r.history) {
      if (!r.s) bad('routes.json', `${at}: a route with no definition, no corridor share and no history has no source id`);
      else if (r.s !== 'atlas' && r.pageDate === undefined) bad('routes.json', `${at}: a route sourced "${r.s}" with no corridor share and no history has no pageDate (the closing line of its page needs the date of the page)`);
    }
    if (r.shareOn !== undefined && (!r.shareNa || !routes.some((x) => x.id === r.shareOn && x.generated))) bad('routes.json', `${at}: shareOn "${r.shareOn}" is not a generated route, or the route has no shareNa that says why`);
    if (!r.generated) {
      if (String(at).startsWith('gen-')) bad('routes.json', `${at}: an id that starts with "gen-" is for a generated route`);
      continue;
    }
    if (!String(at).startsWith('gen-')) bad('routes.json', `${at}: a generated route has an id that starts with "gen-"`);
    if (r.benchmark) bad('routes.json', `${at}: a generated route is never a benchmark`);
    if (r.s !== 'atlas') bad('routes.json', `${at}: a generated route carries the source id "atlas", not "${r.s}"`);
    if (!String(r.notes ?? '').startsWith('Atlas corridor, generated from customs pairs')) bad('routes.json', `${at}: the note must say that the route is generated from customs pairs`);
    if (!Array.isArray(r.corridor) || !r.corridor.length) {
      bad('routes.json', `${at}: a generated route has a corridor`);
      continue;
    }
    let best = null;
    for (const c of r.corridor) {
      if (!c.g) bad('routes.json', `${at}: a corridor entry of a generated route names its customs group (g)`);
      const pd = pairDocs.get(c.g);
      if (c.g && pairDocs.size && !pd) bad('routes.json', `${at}: customs group "${c.g}" has no pairs file`);
      for (const o of c.o) {
        for (const d of c.d) {
          const key = `${c.g}:${o}-${d}`;
          if (owner.has(key) && owner.get(key) !== at) bad('routes.json', `pair ${key} is in the corridor of ${owner.get(key)} and of ${at}`);
          owner.set(key, at);
          if (!pd) continue;
          const row = pd.doc.rows.find((x) => x[pd.ix.o] === o && x[pd.ix.d] === d && x[pd.ix.load] >= 0 && (x[pd.ix.m] === 0 || x[pd.ix.m] === 1));
          if (row && (!best || row[pd.ix.kt] > best.row[pd.ix.kt])) best = { row, pd };
        }
      }
    }
    if (best) {
      const { row, pd } = best;
      const cls = pd.doc.classes[row[pd.ix.cls]];
      if (r.distanceNm !== row[pd.ix.nm]) bad('routes.json', `${at}: distance ${r.distanceNm} nm is not the ${row[pd.ix.nm]} nm of its largest pair in the pairs table`);
      if (r.vclass !== cls) bad('routes.json', `${at}: vessel class ${r.vclass} is not the ${cls} of its largest pair`);
      // an end whose port is not known has no port on the route either
      const named = (i) => (pd.doc.ports[i][0].startsWith('?') ? undefined : pd.doc.ports[i][1]);
      if (r.from?.ports?.[0] !== named(row[pd.ix.load]) || r.to?.ports?.[0] !== named(row[pd.ix.dis])) bad('routes.json', `${at}: its ports are not those of its largest pair`);
      // the passages are the pair's own, as the Route finder gives them (the drawn line is one port option's and may cross more)
      const gates = pd.doc.gates;
      const maskSet = (m) => new Set(gates.filter((_, i) => (Number(m) >>> i) & 1));
      const via = maskSet(row[pd.ix.via]);
      const alt = [...maskSet(row[pd.ix.alt])].filter((x) => !via.has(x));
      const same = (a, b) => [...a].sort().join() === [...b].sort().join();
      if (!same(r.via ?? [], via)) bad('routes.json', `${at}: via [${(r.via ?? []).join(', ')}] is not the passages [${[...via].join(', ')}] that every port option of its largest pair crosses`);
      if (!same((r.viaAlt ?? []).flat().filter((x) => !via.has(x)), alt)) bad('routes.json', `${at}: its viaAlt is not the passages that its largest pair may cross`);
    }
  }
}

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
/** A day of the calendar: 2026-02-30 and 2026-13-01 have the shape of a date and are not days (`new Date` of the second is invalid and its `toISOString` throws). */
const isCalendarDay = (v) => {
  if (typeof v !== 'string' || !ISO_DATE.test(v)) return false;
  const d = new Date(`${v}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v;
};
const EVENT_DATE = /^\d{4}-\d{2}(-\d{2})?$/;
const SEVERITIES = ['low', 'medium', 'high'];

/** Events and alerts (see the header). Checked only when the files exist; a link to a catalogue is checked only when that catalogue is there. */
function validateEvents(root, errors, { read, list, chokepoints, passages, knownCountries }) {
  const events = read('freight/events.json');
  const alerts = read('freight/alerts.json');
  const bad = (file, msg) => errors.push(`freight/${file}: ${msg}`);
  const commodityIds = Array.isArray(read('commodities/index.json')) ? new Set(read('commodities/index.json').map((c) => c.id)) : null;
  const prices = read('prices/index.json');
  const priceSeries = Array.isArray(prices) ? new Map(prices.map((m) => [m.id, m.k])) : null;
  let assetIds = null;
  try {
    const dir = path.join(root, 'infrastructure');
    const files = fs.readdirSync(dir).filter((f) => f.endsWith('.geojson'));
    assetIds = new Set(files.flatMap((f) => (JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')).features ?? []).map((x) => x.properties?.id)));
  } catch {
    /* no infrastructure folder in this data tree */
  }
  const ids = (file, at, v, known, what) => {
    if (v === undefined) return;
    if (!Array.isArray(v) || v.some((x) => typeof x !== 'string')) return bad(file, `${at}: ${what} is not a list of ids`);
    if (new Set(v).size !== v.length) bad(file, `${at}: ${what} lists an id twice`);
    if (known) for (const x of v) if (!known.has(x)) bad(file, `${at}: ${what} names "${x}", which the atlas does not have`);
  };
  const eventIds = new Set();
  if (events !== null) {
    if (!Array.isArray(events)) return bad('events.json', 'is not a list');
    for (const e of events) {
      const at = `event ${e.id}`;
      if (typeof e.id !== 'string' || !e.id) bad('events.json', 'an event has no id');
      else if (eventIds.has(e.id)) bad('events.json', `${at} appears twice`);
      eventIds.add(e.id);
      if (!EVENT_DATE.test(e.date ?? '')) bad('events.json', `${at}: date "${e.date}" is not YYYY-MM or YYYY-MM-DD`);
      if (e.end !== undefined && !EVENT_DATE.test(e.end)) bad('events.json', `${at}: end "${e.end}" is not YYYY-MM or YYYY-MM-DD`);
      ids('events.json', at, e.chokepoints, chokepoints, 'chokepoints');
      ids('events.json', at, e.commodities, commodityIds, 'commodities');
      ids('events.json', at, e.countries, knownCountries, 'countries');
      ids('events.json', at, e.assets, assetIds, 'assets');
      if (e.checked !== undefined && !ISO_DATE.test(e.checked)) bad('events.json', `${at}: "checked" must be a date (YYYY-MM-DD)`);
      if (e.also !== undefined && (!Array.isArray(e.also) || e.also.some((x) => !x?.label || !/^https?:\/\//.test(x?.url ?? '')))) bad('events.json', `${at}: "also" must be a list of {label, url}`);
      if (e.series !== undefined) {
        if (typeof e.series !== 'object' || e.series === null || Array.isArray(e.series)) bad('events.json', `${at}: "series" must map a commodity to a price series`);
        else
          for (const [k, sid] of Object.entries(e.series)) {
            if (commodityIds && !commodityIds.has(k)) bad('events.json', `${at}: series for "${k}", which the atlas does not have`);
            if (priceSeries && priceSeries.get(sid) !== k) bad('events.json', `${at}: series "${sid}" is not a price series of "${k}"`);
          }
      }
    }
  }
  if (alerts !== null) {
    if (!Array.isArray(alerts)) return bad('alerts.json', 'is not a list');
    const seen = new Set();
    for (const a of alerts) {
      const at = `alert ${a.id}`;
      if (typeof a.id !== 'string' || !a.id) bad('alerts.json', 'an alert has no id');
      else if (seen.has(a.id)) bad('alerts.json', `${at} appears twice`);
      seen.add(a.id);
      if (!a.title || !a.text) bad('alerts.json', `${at}: title and text are required`);
      if (a.checked !== undefined && !ISO_DATE.test(a.checked)) bad('alerts.json', `${at}: "checked" must be the date the text was checked against its source (YYYY-MM-DD)`);
      if (a.reviewed !== undefined) bad('alerts.json', `${at}: "reviewed" is replaced by "checked", which only a text read against its source carries`);
      if (events !== null && !eventIds.has(a.event)) bad('alerts.json', `${at}: event "${a.event}" is not in events.json`);
      if (a.events !== undefined) {
        if (!Array.isArray(a.events) || a.events.length === 0 || a.events.some((x) => typeof x !== 'string')) bad('alerts.json', `${at}: "events" must be a list of event ids`);
        else {
          if (a.events[0] !== a.event) bad('alerts.json', `${at}: "event" must be the first of "events"`);
          if (new Set(a.events).size !== a.events.length) bad('alerts.json', `${at}: "events" lists an event twice`);
          if (events !== null) for (const x of a.events) if (!eventIds.has(x)) bad('alerts.json', `${at}: events names "${x}", which is not in events.json`);
        }
      }
      if (a.severity !== null && !SEVERITIES.includes(a.severity)) bad('alerts.json', `${at}: severity "${a.severity}" is not one of ${SEVERITIES.join(', ')}`);
      ids('alerts.json', at, a.chokepoints, chokepoints, 'chokepoints');
      ids('alerts.json', at, a.commodities, commodityIds, 'commodities');
      ids('alerts.json', at, a.countries, knownCountries, 'countries');
      if (!Array.isArray(a.measures) || a.measures.length === 0) bad('alerts.json', `${at}: no PortWatch figure (measures)`);
      for (const m of a.measures ?? []) {
        if (!(a.chokepoints ?? []).includes(m.chokepoint)) bad('alerts.json', `${at}: a figure for "${m.chokepoint}", which is not one of its passages`);
        if (!ISO_DATE.test(m.to ?? '')) bad('alerts.json', `${at}: the figure of ${m.chokepoint} has no date of last observation`);
        if (typeof m.transits?.now !== 'number') bad('alerts.json', `${at}: the figure of ${m.chokepoint} has no transits`);
        if (m.s !== 'portwatch') bad('alerts.json', `${at}: the figure of ${m.chokepoint} must credit portwatch`);
        const passage = passages.get(m.chokepoint);
        if (m.ais !== passage?.ais?.text) bad('alerts.json', `${at}: the figure of ${m.chokepoint} must carry the sentence of the passage on what the count misses (ais.text of chokepoints.json), and only there`);
        if (m.flow !== undefined) {
          const rows = (passage?.shares ?? []).filter((x) => x.k === m.flow?.k).map((x) => x.f);
          const isRow = (f) => f && rows.some((r) => r.v === f.v && r.u === f.u && String(r.y) === String(f.y) && r.s === f.s);
          if (!isRow(m.flow?.now) || !isRow(m.flow?.ref)) bad('alerts.json', `${at}: the oil flow of ${m.chokepoint} is not two of the passage's published flows`);
        }
      }
      if (a.override !== undefined && !a.override?.reason) bad('alerts.json', `${at}: an override needs a reason`);
      if (a.override !== undefined) ids('alerts.json', at, a.override.addCountries, knownCountries, 'override.addCountries');
    }
  }
}

const MARKET_KEYS = ['s', 'to', 'yearAgoTo', 'weeks', 'days', 'rankWeeks', 'unit', 'mtUnit', 'types'];
const MARKET_ROW_KEYS = ['id', 'now', 'ago', 'pct', 'mt', 'rankMt'];
const MARKET_TYPES = ['tanker', 'dry'];
const MARKET_ROWS = 5;
const isoDay = (v) => (isCalendarDay(v) ? Date.parse(`${v}T00:00:00Z`) : NaN);
const figure = (v) => typeof v === 'number' && Number.isFinite(v) && v >= 0;
const sameKeys = (o, keys) => o !== null && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).length === keys.length && keys.every((k) => k in o);

/** The digest of the freight market page (see the header): shape only. ``doc`` is null when the file is absent. */
function validateMarketNow(doc, sources, errors) {
  if (doc === null) return;
  const bad = (msg) => errors.push(`freight/market-now.json: ${msg}`);
  if (!sameKeys(doc, MARKET_KEYS)) {
    const keys = doc && typeof doc === 'object' && !Array.isArray(doc) ? Object.keys(doc) : [];
    return bad(`must be an object with exactly the keys ${MARKET_KEYS.join(', ')} (it has ${keys.join(', ') || 'none'})`);
  }
  if (typeof doc.s !== 'string' || !doc.s || (Array.isArray(sources) && !sources.some((x) => x.id === doc.s))) bad(`s "${doc.s}" is not a source id of sources.json`);
  const to = isoDay(doc.to);
  const ago = isoDay(doc.yearAgoTo);
  if (Number.isNaN(to)) bad(`to "${doc.to}" is not a date (YYYY-MM-DD)`);
  if (Number.isNaN(ago)) bad(`yearAgoTo "${doc.yearAgoTo}" is not a date (YYYY-MM-DD)`);
  if (!Number.isNaN(to) && !Number.isNaN(ago) && to - ago !== 364 * 86400000) bad(`to ${doc.to} and yearAgoTo ${doc.yearAgoTo} are not 364 days apart`);
  if (doc.weeks !== 4 || doc.days !== 28 || doc.rankWeeks !== 52) bad(`weeks, days and rankWeeks must be 4, 28 and 52 (they are ${doc.weeks}, ${doc.days} and ${doc.rankWeeks})`);
  for (const k of ['unit', 'mtUnit']) if (typeof doc[k] !== 'string' || !doc[k]) bad(`${k} must be a text`);
  if (!sameKeys(doc.types, MARKET_TYPES)) return bad(`types must have exactly the ship types ${MARKET_TYPES.join(' and ')}`);
  for (const t of MARKET_TYPES) {
    const rows = doc.types[t];
    if (!Array.isArray(rows) || rows.length !== MARKET_ROWS) {
      bad(`types.${t} must be a list of ${MARKET_ROWS} rows`);
      continue;
    }
    const ids = new Set();
    rows.forEach((r, i) => {
      const at = `types.${t}[${i}]`;
      if (!sameKeys(r, MARKET_ROW_KEYS)) return bad(`${at} must have exactly the keys ${MARKET_ROW_KEYS.join(', ')}`);
      if (typeof r.id !== 'string' || !r.id) bad(`${at}: no id`);
      else if (ids.has(r.id)) bad(`${at}: passage ${r.id} appears twice in the list`);
      ids.add(r.id);
      if (!sameKeys(r.mt, ['now', 'ago', 'pct'])) bad(`${at}.mt must have exactly now, ago and pct`);
      for (const [k, v] of [['now', r.now], ['ago', r.ago], ['rankMt', r.rankMt], ['mt.now', r.mt?.now], ['mt.ago', r.mt?.ago]]) {
        if (!figure(v)) bad(`${at}.${k}: ${JSON.stringify(v)} is not a finite number that is 0 or more`);
      }
      // a change in per cent is a number that may be negative, or null when there was nothing a year earlier: its value is the builder's, not checked here
      for (const [k, v] of [['pct', r.pct], ['mt.pct', r.mt?.pct]]) {
        if (v !== null && !(typeof v === 'number' && Number.isFinite(v))) bad(`${at}.${k}: ${JSON.stringify(v)} is not a finite number or null`);
      }
      // the figures are rounded to three significant figures, so two passages may print the same one: ties are allowed
      if (i > 0 && figure(r.rankMt) && figure(rows[i - 1]?.rankMt) && r.rankMt > rows[i - 1].rankMt) bad(`${at}: rankMt ${r.rankMt} is larger than the one above it (${rows[i - 1].rankMt}): the list is not in order`);
    });
  }
}

// node validate-freight.mjs [data folder]
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '../../data'));
  const errors = [];
  // the warnings are printed after the errors: the first line of the error stream of a run that fails is a fault, whatever warning the checks print
  // (a caller that reads that line, such as the monthly customs step, takes it as the reason)
  const warnings = [];
  const warn = console.warn;
  console.warn = (...args) => warnings.push(args.join(' '));
  try {
    validateFreight(root, errors);
  } finally {
    console.warn = warn;
  }
  if (errors.length) {
    console.error(errors.slice(0, 50).join('\n'));
    console.error(`\n${errors.length} freight error(s)`);
    for (const w of warnings) console.warn(w);
    process.exit(1);
  }
  for (const w of warnings) console.warn(w);
  console.log('freight OK');
}
