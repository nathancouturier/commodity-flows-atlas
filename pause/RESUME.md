# Pause of 30 December 2026, 20:30 UTC: where to resume

The owner put all work on pause. Nothing starts again before the owner writes it, in each chat.
This folder exists on the branch `claude/eager-johnson-tl8h4g` only. **It never goes to `main`**: publish from a clone that starts at `origin/main` and takes the wanted commits, or delete the folder first.

## State

- `main` = `581d33df`, live since 19:21 UTC and checked on the live site (publication 4). Data jobs of GitHub may have added commits since: fetch first.
- This branch = `main` + `76427704` (Python test files side by side) + `c0f4030a` (the longest site test in four processes) + the commit of this folder.
- Checks of `c0f4030a`: whole Python suite passed here on `76427704` (139 files, 5,196 tests), the node tests passed on `c0f4030a`, and two runs of `ci.yml` started by hand passed on GitHub: 52820947442 (`76427704`, 17 min 42 s) and 52826302278 (`c0f4030a`, 18 min 46 s: node tests 391 s, Python 688 s). The last two publications took 47.5 and 44.5 minutes for the same checks (node 874 and 833 s, Python 1,920 and 1,780 s); the limit of the job is 60.

## What waits for the owner

1. **Cargoes under two customs codes**: A (a warning) or B (count the cargo once). Advice given to the owner: **B**. The owner answers in the chat "Find cargoes counted under two customs codes".
2. **Faster checks**: may the two commits above go to `main` with the next publication? Not asked yet. Nothing goes to `main` before a yes.
3. **Third card**, "Correct the ports of small trades (after customs codes)": started by the owner only once the customs codes work is published. Its text: `cards/combined.md`.

## Steps, in order

1. `git fetch origin`, read the last runs of GitHub (`gh api "repos/nathancouturier/commodity-flows-atlas/actions/runs?per_page=10"`).
2. **Weekly port job** (`update-portwatch.yml`, Wednesday 19:17 UTC; GitHub started it 1 to 13 hours late in the last five weeks): the run passed; the publication after it has its jobs `build` and `deploy` in success, not skipped; `pending` of `data/freight/port-traffic/index.json` is empty; `port460` (Helsinki) and `port919` (Pointe Noire) have their file and show on the live site. Then merge `origin/main` here.
3. **Customs codes** (branch `claude/modest-brahmagupta-p8kh6q`, `e3254d5f` + its pause commit `9d47d8cf`, whose `pause/RESUME.md` gives the rule of B, the trial build and what has not been run). Once the owner has answered: the session builds, then the branch is joined, built again, checked whole, published, looked at on the live site, and the owner is told to start the third card. `two_codes/review.json` holds the test of the correction and `two_codes/outside_figures_2024.json` the outside figures (369 rows, seven readers who did not know the atlas's figures; the ones "a search result excerpt only" are not proofs). What the correction must do:
   - be computed by rule from the customs file in use, by a program in git, after the rules of `pipeline/trade/clean.py`; the simpler rule does as well as the list: never above the larger of the two declarations, and the other side's own weight where the larger is an estimate of UN Comtrade more than 1.5 times higher;
   - survive the next CEPII BACI file (January or February 2027), with a visible notice for a year without a reading, and a test;
   - carry a flag and a sentence on each corrected trade: the customs file's figure, the two declarations, their codes;
   - reach `build_lanes_monthly.py` and `build_profiles.py`, which read the raw file; leave K15 and K16 on the uncorrected file;
   - not correct sulphur from Saudi Arabia to Morocco twice (K15 and K16), and follow the figures quoted in `pipeline/trade/caveats.py`, `data/freight/lanes-monthly/coal.json`, the coal and met coal pages, METHODOLOGY.md;
   - keep a warning for the 37 pairs of other cargoes and the corrected pairs whose two declarations are over two times apart;
   - respect UN Comtrade's terms: no file of declared tonnes in the repository (codes and shares only).
   Facts settled by that session: the 331 rows of the list that seem to have no trade are Taiwan (`S19` in the file, `TWN` in the atlas); 16 of 23 years of world wheat come closer to USDA, not 20.
4. **Main sites of 23 exporting countries** (branch `claude/friendly-ramanujan-ojwh6t`, pause commit `5a99ad34`; its `pause/RESUME.md` has the state country by country). Nothing is in `data/` yet. Drafts written for 14 countries, four of them with nothing left to check (New Caledonia, Jamaica, Eritrea, Togo); nine read once and still to write (Angola, Mauritania, New Zealand, Ireland, Zambia, Tanzania, Senegal, Syria, Cameroon). When it is ready: merge the latest `main`; put `wpi/UpdatedPub150.csv.gz` (unpacked) at `raw/nga/UpdatedPub150.csv`; run `pipeline/infrastructure/extract_wpi.py` then `wpi_limits.py`; correct the counts of the World Port Index in METHODOLOGY.md section 11 and NOTICE.md (`test_wpi.py` compares them); commit `pipeline/cache/wpi_ports.csv`, `wpi_meta.json` and `data/infrastructure/wpi.json` together; build again, run every check, look at 1440 x 900 and 412 x 915, publish, look at the live site. `wpi/wpi_23.txt`: the 176 rows of that index for these countries. Taharoa has none.
   The branch that comes second is built again on the first.
5. **Faster checks**, on a yes: `git cherry-pick 76427704 c0f4030a` on the publication; the times in README.md and docs/ADDING_A_COMMODITY.md are those of 30 December 2026.
6. Delete `refs/keep/*` in the clone, delete this folder from the branch, send the closing message.

## To say in the closing message (not checked, or left)

- Morocco 2024: the two Moroccan PDFs and UN Comtrade were read by one reader only; whether 2024 is the first year with a breakdown by procedure rests on the availability list; whether the text of the pages (151 pair sentences with 554 figures, 101 lines, one table) is still a "limited amount" for UN Comtrade is the owner's question. Outside sign found today: Argus prints 8.29 Mt of sulphur imports for 2024, the figure "counted once" of the site.
- Two refined products trades (Bulgaria to Singapore, Germany to China) show an estimate of the atlas far above both declarations. Morocco's steel exports of 2024 (0.12 Mt) are probably counted twice and no page says so.
- Smaller trades: 110 pairs of 15 groups not read (2,006 kt). Not checked: Russia's split between Tuapse and Novorossiysk and between Saint Petersburg and Novorossiysk, an ammonia cargo from Ust-Luga to Turkey in 2024, Taman's sulphur in 2024, the port of Russian coke in 2024, Australian manganese at Milner Bay, Algerian direct-reduced iron from Djen Djen, the opening year of the Ust-Luga sulphur terminal, the ports of Canada's zinc exports and of Libya's product exports, Valleyfield for 11 kt of zinc from Namibia, Salina Cruz for Mexican crude to California (pages of 2008 and 2014), Panama's LPG port, the Honduras pages (2013, 2014), Santa Marta for US corn to Colombia (Buenaventura is an option), Rouen instead of Montoir for Russian ammonia to France.
- Two older defects of the site, not asked: on a phone set to reduce motion, a tap on the handle of the sheet can open the link under the finger (`DetailHandle`, `web/src/components/DetailPanel.tsx`); choosing in the Search a company that the address already names shows nothing (`useShowCompany`, `web/src/components/Companies.tsx`).
- Cuba: left out: Sergio Soto refinery (2,900 b/d), pipelines, small ports, two small steel plants; not verified: whether Punta Gorda runs, port sizes, Cuban official pages that did not open.
- Ports without a World Port Index row: El Dekheila, Dung Quat, Kimanis. Thevenard stays off the map.
- Values "to check": Moatize 5% State share; partners of the Myanmar to China gas pipeline; Boke bauxite capacity; Capesize fuel at 13 knots in ballast and at 11 knots; head office and status of BRS, private status of Gibson, MB Shipbrokers and Affinity; Lavera; US rice to Saudi Arabia from Freeport; end date of C10_14 and C14 (first index day that can show it: 4 January 2027).

## A new machine

- `python3.12 -m venv .venv && .venv/bin/pip install -r pipeline/requirements-lock.txt`; `cd web && npm ci`.
- `raw/` is not in git. `raw/usda`, `raw/eia`, `raw/usgs`: the artifact `raw-annual` of the job "Update annual sources". `raw/eurostat-maritime`: `.venv/bin/python pipeline/trade/eu_sea.py --fetch`. `raw/census`: folders `imdb2412`, `porths6mm2412`, `schedule_d` (docs/UPDATING.md, "United States ports of arrival"). `raw/nga`: `wpi/`. Without `raw/usda`, `build_lanes.py` drops the notes of check K2 in silence.
- `tools/`: `fast.sh py|web` runs the checks four at a time (paths of the old working folder are written in it, and its `web` mode cuts `validate-data.test.mjs` in four by itself, which `c0f4030a` now does in the file: adapt both), `all_steps.sh` every builder, `site_steps.sh` the site's files, `counts.py` the counts of the texts, `live.cjs`, `nomap.cjs`, `click_sea.cjs`, `pop_live.cjs` the browser checks, `sheet.py` the contact sheets, `follow_run.sh` a run of GitHub.
