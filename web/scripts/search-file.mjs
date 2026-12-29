/**
 * The file the search orders its results with, made when the site is built: `data/freight/search.json` of the build folder, from the lane files, the pairs files,
 * the commodity pages, the profile of the EU27, the weekly traffic of the ports and the table of the units of the commit that is built (`src/lib/searchTonnage.ts`
 * says what is in it and why). It also takes the tables of the French names and the trade words (`src/lib/searchWords.ts`) to the browser.
 * It is never under the repository's `data/`, so that a change of those files needs no builder to be run again. The dev server answers the same address
 * with the same text, made at the first request.
 *
 * The plugin never fails the build: on any exception it prints a `::warning::` line and writes nothing, and the search then works without the lanes, without the
 * tonnage of the commodities, the countries and the ports, and by the English names only. It reads tracked files only (no `raw/`, no network) and writes the one file.
 */
import { readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { buildSearchFile, searchFileIssue, SEARCH_FILE } from '../src/lib/searchTonnage.ts';
import { WORDS } from '../src/lib/searchWords.ts';
import { writeInBuild } from './site-build.mjs';

/** Relative to the build folder: the address `loadIndex` (src/lib/search.ts) asks for, under `data/`. */
export const SEARCH_OUT = `data/${SEARCH_FILE}`;

/** The text of the file, made from the files under `dataDir`. Throws, naming the reason, when one is missing, unreadable or without a figure it needs. */
export function searchFileText(dataDir) {
  const read = (file) => JSON.parse(readFileSync(path.join(dataDir, file), 'utf8'));
  const folder = (dir) =>
    readdirSync(path.join(dataDir, dir))
      .filter((f) => f.endsWith('.json') && f !== 'index.json')
      .sort()
      .map((f) => read(path.join(dir, f)));
  const file = buildSearchFile({
    lanes: folder('freight/lanes'),
    pairs: folder('freight/pairs'),
    commodities: read('commodities/index.json').map((c) => read(`commodities/${c.id}.json`)),
    unions: { EU27: read('countries/profiles/EU27.json').members },
    traffic: folder('freight/port-traffic'),
    barrels: read('price-tools/units.json').factors.bbl_per_t_crude.v,
    words: WORDS,
  });
  const issue = searchFileIssue(file);
  if (issue) throw new Error(issue);
  return JSON.stringify(file);
}

/** The Vite plugin, for the build and for the dev server. */
export function searchFile({ dataDir, log = console.log } = {}) {
  let from = dataDir;
  let outDir = null;
  const warn = (e) => log(`::warning::search file: ${e instanceof Error ? e.message : String(e)}`);
  return {
    name: 'search-file',
    configResolved(config) {
      from = dataDir ?? path.join(config.root, '..', 'data');
      // the hook below also runs when the dev server closes: it then has no build folder
      outDir = config.command === 'build' ? path.resolve(config.root, config.build?.outDir ?? 'dist') : null;
    },
    configureServer(server) {
      let text = null;
      server.middlewares.use((req, res, next) => {
        if (!(req.url ?? '').split('?')[0].endsWith(`/${SEARCH_OUT}`)) return next();
        try {
          text ??= searchFileText(from);
        } catch (e) {
          warn(e);
          return next();
        }
        res.setHeader('Content-Type', 'application/json');
        res.end(text);
      });
    },
    // after Vite has copied `public/`, so `<build folder>/data` exists
    closeBundle() {
      if (!outDir) return;
      try {
        writeInBuild(outDir, SEARCH_OUT, searchFileText(from));
      } catch (e) {
        warn(e);
      }
    },
  };
}
