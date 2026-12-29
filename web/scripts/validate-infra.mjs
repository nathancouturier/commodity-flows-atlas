/**
 * Checks of the infrastructure layer (data/infrastructure/*.geojson), against the schema of
 * pipeline/infrastructure/README.md:
 *  - each feature has id, name, type, c, k, s, url, read, status (and statusAsOf unless the status is "not-stated"),
 *    and a geometry; there is no feature-level `y` (a reading date is never the year of a figure);
 *  - `type`, `status`, the units of `capacity` and `output` and `output.what` are in their vocabularies;
 *    `capacity.y`, `output.y` and `opened` are numbers between 1800 and next year; `read` and `statusAsOf` are dates;
 *  - `k` ids exist in commodities/index.json, `s` exists in sources.json, ids are unique across the eight files;
 *  - coordinates are numbers in range and a point lies inside its country `c` or within 60 km of it. A field, an LNG
 *    terminal or a port may stand at sea (a field offshore, a floating plant, an island terminal): it may lie up to 370 km
 *    (200 nautical miles, the limit of the exclusive economic zone) from `c`, provided no other country is nearer to
 *    it (so a point in the wrong country is still caught). Skipped, with a warning, when the country has no polygon in
 *    geo/countries.topo.json;
 *  - a feature is identified by its type and its id: `type:id` is unique across the eight files (the site draws, selects
 *    and links an asset by `sel=infra:<id>:<type>`); the same id under two types ("ras-tanura", a refinery and a port)
 *    is allowed;
 *  - `note`, `statusNote`, `capacity.n` and `output.n` hold no working-note phrase ("via search", "stripped",
 *    "latest on page", "could not be re-read");
 *  - `operator` and `owner` go together: the owners stand with the year their page states them for (`y`), or with the
 *    month the page was read (`read`) when it states none; `s` and `url` name that page when it is not the feature's own,
 *    `since` is a date and `check` a short text; the operator text holds neither the year nor "infobox";
 *  - `coord` is required; a pipeline has `cs`, starting with its country `c`; a feature sits in the file of its type;
 *    a unit fits the type (a refinery in kb/d, an LNG terminal in Mtpa, ...); a status "not-stated" has no `statusAsOf`;
 *    `capacity.planned`, when present, is `true` and belongs to a capacity;
 *  - ports: `locode` is a five-character code, `engine` (a port only) a list of other such codes of the trade engine that name the same place, none the
 *    port's own `locode`, none the `locode` or an `engine` code of another asset, and `portwatch` a PortWatch port id that is a row of
 *    pipeline/cache/portwatch_ports.csv, in the asset's country, and used by one asset only, and `portwatchNote` (a short text) only on a port that has the id; `limits` (a port only) give at least
 *    one of draught, loa, beam (metres) and dwt, with `n`, `s`, `url` and an optional year, `seg` (a segment), `cls` (a
 *    class of that segment), `depth` (true: the draught is a water depth) and `at` (the berth); `maxClass` needs `limits`,
 *    names vessel classes of freight/vessel-classes.json by segment and says its method in `n`; `prices` are ids of
 *    prices/index.json;
 *  - infrastructure/wpi.json (validateWpi, a file of its own, not one of the eight): see the function.
 *
 * Every finding about the shape of a feature is an error. Only INFRA_OLD_SHAPE=1 (or `{ tolerateOldShape: true }`)
 * makes a file that is still in the old shape (a feature-level `y`, or no `read`) produce warnings instead, for a
 * data migration that goes one file at a time. STRICT_INFRA=1 is still accepted and changes nothing.
 * Called by validate-data.mjs; `node validate-infra.mjs [data folder]` runs it alone.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const FILES = ['fields', 'refineries', 'lng', 'pipelines', 'mines', 'smelters', 'ports', 'storage'];
const TYPES = ['mine', 'field', 'refinery', 'lng-export', 'lng-import', 'pipeline', 'smelter', 'port', 'storage'];
const STATUSES = ['operating', 'damaged', 'suspended', 'idle', 'construction', 'planned', 'closed', 'not-stated'];
const UNITS = ['kb/d', 'bcm/y', 'Mtpa', 'Mt/y', 'kt/y', 't/y', 'tU/y', 'Mb'];
const WHAT = ['production', 'exports', 'throughput'];
const COORD = ['site', 'approx'];
const WORKING_NOTE = /via search|search summary|stripped|latest on page|re-read|page could not/i;
/** The file each type belongs to, and the units each type may use. */
const FILE_OF = { field: 'fields', refinery: 'refineries', 'lng-export': 'lng', 'lng-import': 'lng', pipeline: 'pipelines', mine: 'mines', smelter: 'smelters', port: 'ports', storage: 'storage' };
const UNITS_OF = {
  field: ['kb/d', 'bcm/y'],
  refinery: ['kb/d'],
  'lng-export': ['Mtpa'],
  'lng-import': ['Mtpa'],
  pipeline: ['kb/d', 'bcm/y'],
  mine: ['Mt/y', 'kt/y', 't/y', 'tU/y'],
  smelter: ['Mt/y', 'kt/y', 't/y'],
  port: ['Mt/y', 'kb/d', 'Mb'],
  storage: ['Mb', 'kb/d'],
};
/** Port limits: metres and deadweight tonnes. */
const LIMIT_KEYS = ['draught', 'loa', 'beam', 'dwt'];
const SEGMENTS = ['dry', 'tanker', 'gas'];
const LOCODE = /^[A-Z]{2}[A-Z0-9]{3}$/;
const PORTWATCH_ID = /^(port|fso)\d+$/;
const PORTWATCH_NOTE_MAX = 400;
const NEAR_KM = 60;
/** Types that can stand at sea: they may lie up to 200 nautical miles out (the limit of the exclusive economic zone).
 * A port may be an island or offshore oil terminal (Halul Island, Zirku Island, LOOP). */
const OFFSHORE_TYPES = ['field', 'lng-export', 'lng-import', 'port'];
const OFFSHORE_KM = 370;
const MIN_YEAR = 1800;

const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
const isYear = (x, max) => isNum(x) && Number.isInteger(x) && x >= MIN_YEAR && x <= max;
const READ = /^\d{4}-(0[1-9]|1[0-2])$/;
const AS_OF = /^\d{4}(-(0[1-9]|1[0-2]))?$/;
const OWNER_KEYS = ['y', 'read', 'since', 's', 'url', 'check'];
/** What an operator text may not hold: its year (it goes in `owner`) and a word of Wikipedia's editors. */
const OWNER_WORDS = /\binfobox\b|\bas (?:stated (?:in|for)|of) (?:19|20)\d\d\b/i;

// ---------------------------------------------------------------- country polygons (for the "point in its country" check)

async function countryRings(root, warnings) {
  let topology;
  let feature;
  try {
    topology = JSON.parse(fs.readFileSync(path.join(root, 'geo/countries.topo.json'), 'utf8'));
    ({ feature } = await import('topojson-client'));
  } catch (e) {
    warnings.push(`infrastructure: no country polygons available (${e.code ?? e.message}), the "point inside its country" check is skipped`);
    return null;
  }
  const fc = feature(topology, topology.objects.countries);
  const byIso = new Map();
  for (const f of fc.features) {
    const iso = f.properties?.c;
    if (!iso || !f.geometry) continue;
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.type === 'MultiPolygon' ? f.geometry.coordinates : [];
    byIso.set(iso, polys.map((rings) => ({ rings, box: boxOf(rings[0]) })));
  }
  return byIso;
}

function boxOf(ring) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of ring) {
    if (x < x0) x0 = x;
    if (x > x1) x1 = x;
    if (y < y0) y0 = y;
    if (y > y1) y1 = y;
  }
  return [x0, y0, x1, y1];
}

function inRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Distance in km from a point to a segment, on a local flat projection (good to a few percent at 60 km). */
function segKm(px, py, ax, ay, bx, by) {
  const kx = 111.32 * Math.cos((py * Math.PI) / 180);
  const ky = 110.57;
  const x = (px - ax) * kx, y = (py - ay) * ky;
  const dx = (bx - ax) * kx, dy = (by - ay) * ky;
  const len2 = dx * dx + dy * dy;
  const t = len2 ? Math.max(0, Math.min(1, (x * dx + y * dy) / len2)) : 0;
  return Math.hypot(x - t * dx, y - t * dy);
}

/** Km from a point to the country (0 when inside); Infinity when clearly farther than the limit + margin. */
export function kmToCountry(polys, x, y, limit = NEAR_KM) {
  const padY = (limit + 5) / 110.57;
  const padX = (limit + 5) / Math.max(111.32 * Math.cos((y * Math.PI) / 180), 1);
  let best = Infinity;
  for (const { rings, box } of polys) {
    if (x < box[0] - padX || x > box[2] + padX || y < box[1] - padY || y > box[3] + padY) continue;
    if (inRing(x, y, rings[0]) && !rings.slice(1).some((h) => inRing(x, y, h))) return 0;
    for (const ring of rings) for (let i = 1; i < ring.length; i++) best = Math.min(best, segKm(x, y, ring[i - 1][0], ring[i - 1][1], ring[i][0], ring[i][1]));
  }
  return best;
}

/** The ports of pipeline/cache/portwatch_ports.csv as a map of port id to ISO3 country; null when the file cannot be read. */
function portwatchPorts(file) {
  let text;
  try {
    text = fs.readFileSync(file, 'utf8');
  } catch {
    return null;
  }
  const rows = new Map();
  for (const line of text.split(/\r?\n/).slice(1)) {
    // portid,name,iso3,locode,lat,lon,pageid; the name may be quoted and hold commas
    const m = line.match(/^([^,]+),(?:"(?:[^"]|"")*"|[^,]*),([^,]*),/);
    if (m) rows.set(m[1], m[2]);
  }
  return rows;
}

// ---------------------------------------------------------------- the checks

/**
 * @param root data folder
 * @param errors array that receives the errors
 * @param warnings array that receives the warnings
 * @param opts { tolerateOldShape } a file in the old shape gives warnings, not errors (default: INFRA_OLD_SHAPE=1);
 *             { portwatchPorts } the PortWatch ports table the `portwatch` ids are read against (default: ../pipeline/cache/portwatch_ports.csv)
 */
export async function validateInfra(root, errors, warnings, opts = {}) {
  const tolerateOldShape = opts.tolerateOldShape ?? process.env.INFRA_OLD_SHAPE === '1';
  const readJson = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      return null;
    }
  };
  const dir = path.join(root, 'infrastructure');
  if (!fs.existsSync(dir)) return;
  const commodities = new Set((readJson('commodities/index.json') ?? []).map((c) => c.id));
  const sources = new Set((readJson('sources.json') ?? []).map((s) => s.id));
  const countries = new Set((readJson('countries/index.json') ?? []).map((c) => c.c));
  const classSegment = new Map((readJson('freight/vessel-classes.json') ?? []).map((v) => [v.id, v.segment]));
  const classes = new Set(classSegment.keys());
  const prices = new Set((readJson('prices/index.json') ?? []).map((m) => m.id));
  const polys = await countryRings(root, warnings);
  const maxYear = new Date().getFullYear() + 1;
  const seen = new Map();
  const portwatchRows = portwatchPorts(opts.portwatchPorts ?? path.join(root, '../pipeline/cache/portwatch_ports.csv'));
  const portwatchUsed = new Map();
  const priced = []; // the assets that list price series, for the two-way check of `at` below
  const codeOf = new Map(); // trade-engine code -> the asset whose `locode` it is
  const engines = []; // the ports that list other engine codes, for the check across the files below
  let portwatchUnchecked = false;
  let skipped = new Set();
  let legacyFiles = 0;

  for (const name of FILES) {
    const rel = `infrastructure/${name}.geojson`;
    const doc = readJson(rel);
    if (!doc) {
      errors.push(`${rel}: missing or unreadable`);
      continue;
    }
    if (!Array.isArray(doc.features)) {
      errors.push(`${rel}: no features array`);
      continue;
    }
    // a file is still in the old shape while one of its features has a feature-level year or no `read`
    const legacy = doc.features.some((f) => f.properties && ('y' in f.properties || f.properties.read === undefined));
    if (legacy) legacyFiles++;
    const soft = legacy && tolerateOldShape;
    const hard = (msg) => errors.push(`${rel}: ${msg}`);
    const shape = (msg) => (soft ? warnings : errors).push(`${rel}: ${msg}${soft ? ' [old shape]' : ''}`);

    for (const [i, f] of doc.features.entries()) {
      const p = f.properties ?? {};
      const at = `${p.id ?? `#${i}`}`;
      for (const k of ['id', 'name', 'type', 'c']) if (typeof p[k] !== 'string' || !p[k]) hard(`${at}: missing "${k}"`);
      if (typeof p.type === 'string' && !TYPES.includes(p.type)) hard(`${at}: type "${p.type}" is not one of ${TYPES.join(', ')}`);
      else if (typeof p.type === 'string' && FILE_OF[p.type] !== name) shape(`${at}: type "${p.type}" belongs in ${FILE_OF[p.type]}.geojson, not in ${name}.geojson`);
      if (!f.geometry) hard(`${at}: no geometry`);
      if (typeof p.id !== 'string') continue;

      // an asset is told apart by its type and its id, across the eight files (the site keeps the first of two equal pairs)
      const ident = `${p.type}:${p.id}`;
      if (seen.has(ident)) shape(`${at}: ${ident} is also in ${seen.get(ident)}: a type and an id identify one asset`);
      else seen.set(ident, name);

      if ('y' in p) shape(`${at}: has a feature-level "y" (the reading date is "read", each figure has its own year)`);
      if (!Array.isArray(p.k) || !p.k.length) shape(`${at}: "k" must be a non-empty list of commodity ids`);
      else for (const k of p.k) if (commodities.size && !commodities.has(k)) shape(`${at}: commodity "${k}" is not in commodities/index.json`);
      if (typeof p.s !== 'string' || !p.s) shape(`${at}: no source id "s"`);
      else if (sources.size && !sources.has(p.s)) hard(`${at}: unknown source "${p.s}"`);
      if (typeof p.url !== 'string' || !/^https?:\/\//.test(p.url)) shape(`${at}: "url" (the page that supports the figures) is missing`);
      if (typeof p.read !== 'string' || !READ.test(p.read)) shape(`${at}: "read" must be "YYYY-MM"`);
      if (countries.size && typeof p.c === 'string' && !countries.has(p.c)) shape(`${at}: country "${p.c}" is not in countries/index.json`);

      // status
      if (!STATUSES.includes(p.status)) shape(`${at}: status "${p.status ?? ''}" is not one of ${STATUSES.join(', ')}`);
      else if (p.status !== 'not-stated' && (typeof p.statusAsOf !== 'string' || !AS_OF.test(p.statusAsOf))) shape(`${at}: status "${p.status}" needs "statusAsOf" ("YYYY" or "YYYY-MM")`);
      else if (p.status === 'not-stated' && p.statusAsOf !== undefined) shape(`${at}: status "not-stated" has no date: remove "statusAsOf"`);
      if (p.statusAsOf !== undefined && !(typeof p.statusAsOf === 'string' && AS_OF.test(p.statusAsOf))) shape(`${at}: "statusAsOf" must be "YYYY" or "YYYY-MM"`);
      if (p.statusNote !== undefined && typeof p.statusNote !== 'string') shape(`${at}: "statusNote" must be text`);

      // the owners and their year
      if (p.operator !== undefined && (typeof p.operator !== 'string' || !p.operator.trim())) shape(`${at}: "operator" must be a text`);
      else if (OWNER_WORDS.test(p.operator ?? '')) shape(`${at}: the operator holds "${p.operator.match(OWNER_WORDS)[0]}": the year goes in "owner", the rest is not for a reader`);
      if ((p.operator === undefined) !== (p.owner === undefined)) shape(`${at}: "operator" and "owner" go together: the owners need the year of the page that names them`);
      else if (p.owner !== undefined) {
        const o = p.owner;
        if (!o || typeof o !== 'object' || Array.isArray(o)) shape(`${at}: "owner" must be an object`);
        else {
          for (const key of Object.keys(o)) if (!OWNER_KEYS.includes(key)) shape(`${at}: owner.${key} is not one of ${OWNER_KEYS.join(', ')}`);
          if (o.y === undefined && o.read === undefined) shape(`${at}: owner needs "y" (the year the page states the owners for) or "read" (the month it was read)`);
          if (o.y !== undefined && !isYear(o.y, maxYear)) shape(`${at}: owner.y must be a year between ${MIN_YEAR} and ${maxYear}`);
          if (o.read !== undefined && !(typeof o.read === 'string' && READ.test(o.read))) shape(`${at}: owner.read must be "YYYY-MM"`);
          if (o.since !== undefined && !(typeof o.since === 'string' && AS_OF.test(o.since))) shape(`${at}: owner.since must be "YYYY" or "YYYY-MM"`);
          if ((o.s === undefined) !== (o.url === undefined)) shape(`${at}: owner.s and owner.url go together`);
          else if (o.url !== undefined) {
            if (typeof o.url !== 'string' || !/^https?:\/\//.test(o.url)) shape(`${at}: owner.url (the page that names the owners) is not an address`);
            else if (o.url === p.url) shape(`${at}: owner.url is the feature's own page: leave "s" and "url" out`);
            if (sources.size && !sources.has(o.s)) hard(`${at}: unknown source "${o.s}" of the owners`);
            if (o.read === undefined) shape(`${at}: owner.url needs "read", the month the page was read`);
          }
          if (o.check !== undefined && (typeof o.check !== 'string' || !o.check.trim())) shape(`${at}: owner.check must say what is to be checked`);
          else if (WORKING_NOTE.test(o.check ?? '')) shape(`${at}: owner.check holds a working phrase`);
        }
      }

      // figures
      if (p.opened !== undefined && !isYear(p.opened, maxYear)) shape(`${at}: "opened" must be a year between ${MIN_YEAR} and ${maxYear}`);
      for (const key of ['capacity', 'output']) {
        const g = p[key];
        if (g === undefined) continue;
        if (!g || typeof g !== 'object') {
          shape(`${at}: "${key}" must be an object`);
          continue;
        }
        if (!isNum(g.v) || g.v <= 0) shape(`${at}: ${key}.v must be a positive number`);
        if (!UNITS.includes(g.u)) shape(`${at}: ${key}.u "${g.u}" is not one of ${UNITS.join(', ')}`);
        else if (UNITS_OF[p.type] && !UNITS_OF[p.type].includes(g.u)) shape(`${at}: ${key}.u "${g.u}" does not fit a ${p.type} (${UNITS_OF[p.type].join(', ')})`);
        if (key === 'output') {
          if (!isYear(g.y, maxYear)) shape(`${at}: output.y is required and must be a year between ${MIN_YEAR} and ${maxYear}`);
          if (!WHAT.includes(g.what)) shape(`${at}: output.what "${g.what ?? ''}" is not one of ${WHAT.join(', ')}`);
        } else {
          if (g.y !== undefined && !isYear(g.y, maxYear)) shape(`${at}: capacity.y must be a year between ${MIN_YEAR} and ${maxYear} (leave it out when the source does not say)`);
          if (g.what !== undefined) shape(`${at}: capacity has no "what"; production, exports and throughput go in "output"`);
        }
        if (g.planned !== undefined && (key !== 'capacity' || g.planned !== true)) shape(`${at}: "planned" is only \`true\`, on a capacity (a planned or target capacity)`);
        if (typeof g.n === 'string' && WORKING_NOTE.test(g.n)) shape(`${at}: ${key}.n holds a working phrase ("${g.n.match(WORKING_NOTE)[0]}"): notes are for readers`);
        for (const t of ['n', 'orig']) if (g[t] !== undefined && typeof g[t] !== 'string') shape(`${at}: ${key}.${t} must be text`);
      }
      if (!COORD.includes(p.coord)) shape(`${at}: coord "${p.coord ?? ''}" must be "site" or "approx"`);
      if (p.type === 'pipeline') {
        if (p.length_km !== undefined && !(isNum(p.length_km) && p.length_km > 0)) shape(`${at}: length_km must be a positive number`);
        if (!Array.isArray(p.cs) || !p.cs.length) shape(`${at}: a pipeline needs "cs", the countries it crosses, starting with "${p.c}"`);
        else {
          if (p.cs.some((c) => countries.size && !countries.has(c))) shape(`${at}: "cs" must be a list of country codes`);
          if (p.cs[0] !== p.c) shape(`${at}: "cs" must start with the country "${p.c}", not "${p.cs[0]}"`);
        }
      }
      for (const t of ['note', 'statusNote']) {
        if (typeof p[t] === 'string' && WORKING_NOTE.test(p[t])) shape(`${at}: the ${t} holds a working phrase ("${p[t].match(WORKING_NOTE)[0]}"): notes are for readers`);
      }
      // ports: one identity with the trade engine and PortWatch, limits as a page states them, the class derived from them
      if (p.locode !== undefined && !(typeof p.locode === 'string' && LOCODE.test(p.locode))) shape(`${at}: "locode" must be a five-character code (country + place, "RUPRI")`);
      else if (p.locode !== undefined && p.locode.slice(0, 2) === 'XX') shape(`${at}: "locode" has no country`);
      if (typeof p.locode === 'string' && !codeOf.has(p.locode)) codeOf.set(p.locode, at);
      // other codes of the trade engine that name this place: a port only, distinct codes, none that is the port's own locode; across the files below
      // none is another asset's locode or engine code (a code names one asset)
      if (p.engine !== undefined) {
        if (p.type !== 'port') shape(`${at}: "engine" belongs to a port`);
        else if (!Array.isArray(p.engine) || !p.engine.length || p.engine.some((c) => typeof c !== 'string' || !LOCODE.test(c))) shape(`${at}: "engine" must be a non-empty list of five-character codes (country + place, "USHNV")`);
        else if (new Set(p.engine).size !== p.engine.length) shape(`${at}: "engine" lists a code twice`);
        else if (p.engine.includes(p.locode)) shape(`${at}: "engine" lists the port's own "locode" ${p.locode}`);
        else engines.push({ rel, at, codes: p.engine, shape });
      }
      if (p.portwatch !== undefined && !(typeof p.portwatch === 'string' && PORTWATCH_ID.test(p.portwatch))) shape(`${at}: "portwatch" must be a PortWatch port id ("port1020")`);
      else if (p.portwatch !== undefined) {
        // one PortWatch port serves one asset; the id is a row of the ports table, in the asset's country
        if (portwatchUsed.has(p.portwatch)) shape(`${at}: "portwatch" ${p.portwatch} is also the id of ${portwatchUsed.get(p.portwatch)}: a PortWatch port serves one asset`);
        else portwatchUsed.set(p.portwatch, at);
        if (!portwatchRows) portwatchUnchecked = true;
        else if (!portwatchRows.has(p.portwatch)) shape(`${at}: "portwatch" ${p.portwatch} is not in the PortWatch ports table (pipeline/cache/portwatch_ports.csv)`);
        else if (portwatchRows.get(p.portwatch) !== p.c) shape(`${at}: "portwatch" ${p.portwatch} is a port of ${portwatchRows.get(p.portwatch)}, the asset is in ${p.c}`);
      }
      // the sentence the port page prints under the name of the PortWatch port, where the series is not quite the asset's
      if (p.portwatchNote !== undefined) {
        if (typeof p.portwatchNote !== 'string' || !p.portwatchNote.trim() || p.portwatchNote.length > PORTWATCH_NOTE_MAX) shape(`${at}: "portwatchNote" must be a short text (${PORTWATCH_NOTE_MAX} characters at most)`);
        else if (p.portwatch === undefined) shape(`${at}: "portwatchNote" belongs to a port that has a "portwatch" id`);
        else if (WORKING_NOTE.test(p.portwatchNote)) shape(`${at}: the portwatchNote holds a working phrase ("${p.portwatchNote.match(WORKING_NOTE)[0]}"): notes are for readers`);
      }
      if (p.limits !== undefined) {
        const l = p.limits;
        if (p.type !== 'port') shape(`${at}: "limits" belong to a port`);
        if (!l || typeof l !== 'object') shape(`${at}: "limits" must be an object`);
        else {
          const given = LIMIT_KEYS.filter((k) => l[k] !== undefined);
          if (!given.length) shape(`${at}: limits give none of ${LIMIT_KEYS.join(', ')}`);
          for (const k of given) if (!isNum(l[k]) || l[k] <= 0) shape(`${at}: limits.${k} must be a positive number`);
          if (isNum(l.draught) && l.draught > 40) shape(`${at}: limits.draught ${l.draught} is not in metres`);
          if (isNum(l.dwt) && l.dwt < 1000) shape(`${at}: limits.dwt ${l.dwt} is not in deadweight tonnes`);
          if (typeof l.n !== 'string' || !l.n) shape(`${at}: limits.n must say which berth or channel the limits are for`);
          else if (WORKING_NOTE.test(l.n)) shape(`${at}: limits.n holds a working phrase`);
          if (typeof l.s !== 'string' || (sources.size && !sources.has(l.s))) shape(`${at}: limits.s "${l.s ?? ''}" is not a source of sources.json`);
          if (typeof l.url !== 'string' || !/^https?:\/\//.test(l.url)) shape(`${at}: limits.url (the page that states the limits) is missing`);
          if (l.y !== undefined && !isYear(l.y, maxYear)) shape(`${at}: limits.y must be a year between ${MIN_YEAR} and ${maxYear}`);
          if (l.seg !== undefined && !SEGMENTS.includes(l.seg)) shape(`${at}: limits.seg "${l.seg}" is not a segment (${SEGMENTS.join(', ')})`);
          if (l.cls !== undefined) {
            if (classes.size && !classes.has(l.cls)) shape(`${at}: limits.cls "${l.cls}" is not a vessel class`);
            else if (l.seg !== undefined && classSegment.size && classSegment.get(l.cls) !== l.seg) shape(`${at}: limits.cls "${l.cls}" is not a class of the segment "${l.seg}"`);
          }
          if (l.depth !== undefined && !(l.depth === true && isNum(l.draught))) shape(`${at}: limits.depth must be true, and only with a draught (a water depth entered as draught)`);
          if (l.at !== undefined && !(typeof l.at === 'string' && l.at)) shape(`${at}: limits.at must name the berth or terminal`);
          for (const k of Object.keys(l)) if (![...LIMIT_KEYS, 'seg', 'cls', 'depth', 'at', 'n', 's', 'url', 'y'].includes(k)) shape(`${at}: limits.${k} is not a field of limits`);
        }
      }
      if (p.maxClass !== undefined) {
        const m = p.maxClass;
        if (!p.limits) shape(`${at}: "maxClass" is derived from "limits", which the feature lacks`);
        if (!m || typeof m !== 'object' || typeof m.n !== 'string' || !m.n) shape(`${at}: "maxClass" needs "n", the method`);
        else {
          for (const k of Object.keys(m)) {
            if (k === 'n') continue;
            if (!SEGMENTS.includes(k)) {
              shape(`${at}: maxClass.${k} is not a segment (${SEGMENTS.join(', ')})`);
              continue;
            }
            // one class, or two with their basis when the deadweight and the dimensions disagree
            const list = m[k] && Array.isArray(m[k].classes) ? m[k].classes : null;
            if (!list || list.length < 1 || list.length > 2) {
              shape(`${at}: maxClass.${k}.classes must hold one class, or two with their basis`);
              continue;
            }
            for (const e of list) {
              if (!e || typeof e !== 'object') shape(`${at}: maxClass.${k}.classes holds a value that is no class entry`);
              else if (classes.size && !classes.has(e.id)) shape(`${at}: maxClass.${k} "${e.id}" is not a vessel class`);
              else if (classSegment.size && classSegment.get(e.id) !== k) shape(`${at}: maxClass.${k} "${e.id}" is not a class of that segment`);
              else if (typeof e.by !== 'string' || !e.by || typeof e.basis !== 'string' || !e.basis) shape(`${at}: maxClass.${k} "${e.id}" needs "by" and "basis"`);
              else if (e.orLarger !== undefined && e.orLarger !== true) shape(`${at}: maxClass.${k} "${e.id}": orLarger can only be true`);
              else if (e.also !== undefined && (!Array.isArray(e.also) || !e.also.length || e.also.some((id) => (classes.size && !classes.has(id)) || (classSegment.size && classSegment.get(id) !== k) || id === e.id)))
                shape(`${at}: maxClass.${k} "${e.id}": "also" lists other classes of that segment`);
            }
            if (list.length === 2 && list[0].id === list[1].id) shape(`${at}: maxClass.${k} gives the same class twice`);
          }
        }
      }
      if (p.prices !== undefined) {
        if (!Array.isArray(p.prices) || !p.prices.length) shape(`${at}: "prices" must be a non-empty list of price series ids`);
        else {
          for (const id of p.prices) if (prices.size && !prices.has(id)) shape(`${at}: price series "${id}" is not in prices/index.json`);
          priced.push({ t: p.type, id: p.id, n: p.name, prices: p.prices });
        }
      }

      // coordinates
      const g = f.geometry;
      if (!g) continue;
      const pts = g.type === 'Point' ? [g.coordinates] : g.type === 'LineString' ? g.coordinates : g.type === 'MultiLineString' ? g.coordinates.flat() : null;
      if (!pts) {
        hard(`${at}: geometry ${g.type} is not a Point, LineString or MultiLineString`);
        continue;
      }
      if (pts.some((c) => !Array.isArray(c) || !isNum(c[0]) || !isNum(c[1]) || Math.abs(c[0]) > 180 || Math.abs(c[1]) > 90)) {
        shape(`${at}: a coordinate is not a number in range [lon -180..180, lat -90..90]`);
        continue;
      }
      if (g.type === 'Point' && polys && typeof p.c === 'string') {
        const cp = polys.get(p.c);
        if (!cp) skipped.add(p.c);
        else {
          const [x, y] = g.coordinates;
          const offshore = OFFSHORE_TYPES.includes(p.type);
          const limit = offshore ? OFFSHORE_KM : NEAR_KM;
          const km = kmToCountry(cp, x, y, limit);
          if (km > limit) shape(`${at}: the point lies ${Number.isFinite(km) ? `${Math.round(km)} km` : `more than ${limit} km`} from ${p.c} (the limit is ${limit} km)`);
          else if (offshore && km > NEAR_KM) {
            // at sea: allowed only when no other country is nearer than the stated one
            const nearer = [...polys].find(([iso, other]) => iso !== p.c && kmToCountry(other, x, y, km) < km);
            if (nearer) shape(`${at}: the point lies ${Math.round(km)} km from ${p.c} and nearer to ${nearer[0]}: the country may be wrong`);
          }
        }
      }
    }
  }
  // `at` of a price series (pipeline/prices/build_prices.py assets_prices) and the assets' `prices` lists say the same, both ways: each `at` names an
  // asset of these files, by type, id and name, whose list names the series; each series of an asset's list has an `at` that names that asset
  const index = readJson('prices/index.json');
  if (Array.isArray(index)) {
    const assets = new Map(priced.map((a) => [`${a.t}:${a.id}`, a]));
    const byId = new Map(index.map((m) => [m?.id, m]));
    for (const m of index) {
      if (m?.at === undefined) continue;
      if (!Array.isArray(m.at)) continue; // its shape is the price check's
      for (const a of m.at) {
        const asset = assets.get(`${a?.t}:${a?.id}`);
        if (!asset) errors.push(`prices/${m.id}: at names ${a?.t}:${a?.id}, which is not an asset with a "prices" list in the infrastructure files`);
        else if (asset.n !== a.n) errors.push(`prices/${m.id}: at names "${a.n}", the asset ${a.id} is called "${asset.n}"`);
        else if (!asset.prices.includes(m.id)) errors.push(`prices/${m.id}: at names ${a.id}, whose "prices" list does not name the series`);
      }
    }
    for (const a of priced) {
      for (const sid of a.prices) {
        const m = byId.get(sid);
        if (m && !(Array.isArray(m.at) && m.at.some((x) => x?.t === a.t && x?.id === a.id)))
          errors.push(`infrastructure: ${a.id} lists the price series "${sid}", which has no "at" naming it in prices/index.json (build_prices.py --only writes it)`);
      }
    }
  }
  // a code names one asset: an `engine` code is not the `locode` of another asset, nor in another asset's `engine`
  const engineUsed = new Map();
  for (const e of engines) {
    for (const code of e.codes) {
      if (codeOf.has(code)) e.shape(`${e.at}: "engine" code ${code} is the "locode" of ${codeOf.get(code)}: a code names one asset`);
      else if (engineUsed.has(code)) e.shape(`${e.at}: "engine" code ${code} is also an engine code of ${engineUsed.get(code)}: a code names one asset`);
      else engineUsed.set(code, e.at);
    }
  }
  if (portwatchUnchecked) warnings.push('infrastructure: the PortWatch ports table (pipeline/cache/portwatch_ports.csv) is not available, the "portwatch" ids are not checked against it');
  if (skipped.size) warnings.push(`infrastructure: no polygon for ${[...skipped].sort().join(', ')}: the country check is skipped for these`);
  if (legacyFiles && tolerateOldShape) warnings.push(`infrastructure: ${legacyFiles} of ${FILES.length} files are still in the old shape (INFRA_OLD_SHAPE=1 is set)`);
}

const WPI_ID = /^[a-z0-9-]+$/;
const WPI_TOP = ['s', 'read', 'captured', 'edition', 'ports'];
const WPI_KEYS = ['n', 'name', 'lc', 'by', 'km', 'why', 'size', 'type', 'tide', 'chan', 'anch', 'pier', 'oil', 'lng', 'loa', 'beam', 'draft', 'oloa', 'obeam', 'odraft', 'pilot', 'tideRes'];
const WPI_FIGURES = ['tide', 'chan', 'anch', 'pier', 'oil', 'lng', 'loa', 'beam', 'draft', 'oloa', 'obeam', 'odraft'];
const WPI_LIMITS = WPI_FIGURES.filter((k) => k !== 'tide'); // an entry needs one of these: a depth or a maximum vessel
const WPI_MAX = 1000; // metres; the largest depth in the file is an offshore water depth of a few hundred
const WPI_SIZES = ['Very Small', 'Small', 'Medium', 'Large'];

/**
 * infrastructure/wpi.json, the World Port Index entry of each port that has one (built by pipeline/infrastructure/wpi_limits.py,
 * loaded by the port panel when it opens). Its shape, and that each entry belongs to a port asset of ports.geojson: `s` is
 * the registry's `nga-wpi`, `read` a month, `captured` (optional) the day of the archived copy the file is, `edition` text or null; an entry has the publication's number `n` (a positive
 * integer) and its `name`, `by` (code, name or review), `km`, and `why` if and only if `by` is review; the figures are
 * positive numbers up to 1,000; `size` is one of the publication's classes, `pilot` and `tideRes` are Yes or No; at least
 * one depth or maximum-vessel figure; no other key (a key `s`, `y` or `v` would be read as a source and a figure).
 * A missing file is a warning: the panel then shows no block.
 */
export function validateWpi(root, errors, warnings = []) {
  const file = path.join(root, 'infrastructure', 'wpi.json');
  const bad = (msg) => errors.push(`infrastructure/wpi.json: ${msg}`);
  if (!fs.existsSync(file)) {
    warnings.push('infrastructure/wpi.json: the file is not there, the port panels show no World Port Index block');
    return;
  }
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) {
    bad(`invalid JSON (${e.message})`);
    return;
  }
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) return bad('not an object');
  for (const k of Object.keys(doc)) if (!WPI_TOP.includes(k)) bad(`unknown key "${k}"`);
  let registry = [];
  try {
    registry = JSON.parse(fs.readFileSync(path.join(root, 'sources.json'), 'utf8')).map((s) => s.id);
  } catch {
    bad('sources.json cannot be read');
  }
  if (doc.s !== 'nga-wpi') bad(`"s" must be "nga-wpi", not ${JSON.stringify(doc.s)}`);
  else if (!registry.includes(doc.s)) bad(`"s" ${doc.s} is not in sources.json`);
  if (!(typeof doc.read === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(doc.read))) bad(`"read" must be a month YYYY-MM, not ${JSON.stringify(doc.read)}`);
  if (doc.captured !== undefined && !(typeof doc.captured === 'string' && /^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/.test(doc.captured))) bad(`"captured" must be a day YYYY-MM-DD, not ${JSON.stringify(doc.captured)}`);
  if (!(doc.edition === null || (typeof doc.edition === 'string' && doc.edition.trim() !== ''))) bad('"edition" must be null or a text');
  let ports = null;
  try {
    ports = new Set(
      JSON.parse(fs.readFileSync(path.join(root, 'infrastructure', 'ports.geojson'), 'utf8'))
        .features.filter((f) => f.properties?.type === 'port')
        .map((f) => f.properties.id),
    );
  } catch {
    bad('infrastructure/ports.geojson cannot be read, so the entries cannot be checked against it');
  }
  const entries = doc.ports;
  if (!entries || typeof entries !== 'object' || Array.isArray(entries)) return bad('"ports" must be an object');
  if (!Object.keys(entries).length) bad('"ports" is empty');
  for (const [id, e] of Object.entries(entries)) {
    const at = `ports.${id}`;
    if (!WPI_ID.test(id)) bad(`${at}: not a port id`);
    else if (ports && !ports.has(id)) bad(`${at}: not a port of ports.geojson`);
    if (!e || typeof e !== 'object' || Array.isArray(e)) {
      bad(`${at}: not an object`);
      continue;
    }
    for (const k of Object.keys(e)) if (!WPI_KEYS.includes(k)) bad(`${at}: unknown key "${k}"`);
    if (!(Number.isInteger(e.n) && e.n > 0)) bad(`${at}: "n" must be the publication's entry number, a positive integer`);
    if (!(typeof e.name === 'string' && e.name !== '' && e.name === e.name.trim().replace(/\s+/g, ' '))) bad(`${at}: "name" must be a text with no leading, trailing or double space`);
    if (e.lc !== undefined && !(typeof e.lc === 'string' && /^[A-Z]{2}[A-Z0-9]{3}$/.test(e.lc))) bad(`${at}: "lc" must be a five-character UN/LOCODE`);
    if (!['code', 'name', 'review'].includes(e.by)) bad(`${at}: "by" must be code, name or review`);
    if (!(typeof e.km === 'number' && Number.isFinite(e.km) && e.km >= 0)) bad(`${at}: "km" must be a number of at least 0`);
    if ((e.by === 'review') !== (e.why !== undefined)) bad(`${at}: "why" is given if and only if "by" is review`);
    if (e.why !== undefined && !(typeof e.why === 'string' && e.why.trim() !== '')) bad(`${at}: "why" must be a text`);
    if (e.size !== undefined && !WPI_SIZES.includes(e.size)) bad(`${at}: "size" must be one of ${WPI_SIZES.join(', ')}`);
    if (e.type !== undefined && !(typeof e.type === 'string' && e.type.trim() !== '')) bad(`${at}: "type" must be a text`);
    for (const k of ['pilot', 'tideRes']) if (e[k] !== undefined && !['Yes', 'No'].includes(e[k])) bad(`${at}: "${k}" must be Yes or No`);
    for (const k of WPI_FIGURES) {
      if (e[k] === undefined) continue;
      if (!(typeof e[k] === 'number' && Number.isFinite(e[k]) && e[k] > 0 && e[k] <= WPI_MAX)) bad(`${at}: "${k}" must be a positive number of at most ${WPI_MAX}, not ${JSON.stringify(e[k])}`);
    }
    if (!WPI_LIMITS.some((k) => e[k] !== undefined)) bad(`${at}: no depth and no maximum vessel figure`);
  }
}

/** Warnings as a short text: the count per kind of message, then a few examples. */
export function summariseWarnings(warnings, examples = 6) {
  const kinds = new Map();
  for (const w of warnings) {
    const kind = w.replace(/^[^:]+: [^:]+: /, '').replace(/"[^"]*"/g, '"…"').replace(/\d+ km/, 'N km');
    kinds.set(kind, (kinds.get(kind) ?? 0) + 1);
  }
  const lines = [...kinds.entries()].sort((a, b) => b[1] - a[1]).map(([k, n]) => `  ${String(n).padStart(4)} x ${k}`);
  return `${warnings.length} warning(s):\n${lines.join('\n')}\nexamples:\n${warnings.slice(0, examples).map((w) => `  ${w}`).join('\n')}`;
}

// node validate-infra.mjs [data folder]   (INFRA_OLD_SHAPE=1 tolerates a file still in the old shape)
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '../../data'));
  const errors = [];
  const warnings = [];
  await validateInfra(root, errors, warnings);
  validateWpi(root, errors, warnings);
  if (warnings.length) console.warn(summariseWarnings(warnings, process.env.ALL ? warnings.length : 6));
  if (errors.length) {
    console.error(errors.slice(0, 50).join('\n'));
    console.error(`\n${errors.length} infrastructure error(s)`);
    process.exit(1);
  }
  console.log('infrastructure OK');
}
