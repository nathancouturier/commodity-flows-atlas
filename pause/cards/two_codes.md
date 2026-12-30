In the Commodity Flows Atlas, some trades of 2024 are shown well above what either country declares, because the seller and the buyer declare the same cargo under two different customs codes. Find these trades, list them for the owner, and propose what the pages should say or how the figures should be corrected.

This text replaces the suggested task "Find cargoes that stand under two customs codes" of the session on Morocco's cargoes: same work, with what has changed since.

## Before you start

- Start from the tip of `main`. It must hold check K15: look for "A cargo counted twice (check K15)" in METHODOLOGY.md. If it is not there, stop and say so.
- One session at a time may rebuild `data/freight`, `data/countries` and `data/commodities`. Look at the other `claude/*` branches first. Where one of them has moved these files, merge the code and build again; never merge a built file by hand.
- Read, and only these parts, the files are long: "One writer at a time", "Releasing" and "What importers and exporters declare for a year" in docs/UPDATING.md; "A cargo counted twice (check K15)" in METHODOLOGY.md, section 1, with its paragraph "A second cause, which this check does not cover".
- `raw/` is not tracked. `python pipeline/annual/restore_raw.py` takes the USDA, EIA and USGS files from the last monthly job; without them `build_lanes.py` loses the notes of check K2 with no message. The builders of `pipeline/freight` read no `--help`: any call is a real build.

## What was found on 30 December 2026

- CEPII BACI makes one figure from the two declarations of a flow, code by code (six digits). When the two sides use different codes it keeps both. Where the atlas puts both codes in one cargo group (`pipeline/trade/hs_map.py`), the tonnage of the pair is the sum of the two declarations.
- Read at UN Comtrade for 2024, in million tonnes (atlas; the buyer declares; the seller declares):
  - coal, United States to Morocco: 11.527; 7.217 as HS 270119; 4.309 as HS 270112
  - coal, Philippines to China: 15.887; 7.716 as lignite (HS 2702); 8.171 as HS 270119
  - coal, Australia to India: 58.243; 41.309, nearly all as HS 270119; 41.812 as HS 270112
  - coal, Australia to Malaysia: 12.575; 6.029; 7.394
  - coal, Indonesia to Hong Kong: 5.441; 3.808; 3.965
  - coal, Mozambique to South Korea: 3.291; 1.894 as HS 270112; 1.398 as HS 270119
  - wheat, Romania to Saudi Arabia: 2.403; 1.116 as durum wheat (HS 100119); 1.287 as other wheat (HS 100199)
  - sulphur, Saudi Arabia to Indonesia: 2.078; 1.008 as HS 2503; 1.144, nearly all as HS 2802
  - sulphur, Saudi Arabia to China: 1.952; 1.130 as HS 2503; 1.054, nearly all as HS 2802
  - phosphate rock, Morocco to Turkey: 1.326; 0.489 as HS 251020; 0.837 as HS 251010
- Of the 23,770 pairs of 2024 that both sides declare, 208 are the sum of the two declarations within 2% (62.6 Mt in the atlas, 36.2 Mt if the larger declaration is taken). 46 pairs are at least 30% and 0.1 Mt above both declarations (148.1 Mt against 94.4 Mt): 22 of coal, 5 of ferrous scrap, 5 of phosphate rock, 4 of sulphur, 3 of refined products, 3 of wheat.
- Two totals that this makes too high. Saudi Arabia's sulphur exports: 9.05 Mt in the atlas against 4.69 Mt that Saudi Arabia declares; about 1.7 Mt of the gap is Morocco's own double declaration, which has its warning already. Morocco's coal imports: 15.61 Mt against 9.32 Mt that Morocco declares.

## Where things are

- `pipeline/trade/comtrade_mirror.py` holds the rule already: `above()`, with `ABOVE` = 1.3 and `FLOOR_KT` = 100. Today it serves only the partners of the cargoes of `REVIEWED` (the block `others` of `pipeline/cache/comtrade_mirror.json`). The new check can read it instead of a second rule. K16 is the next free number in `pipeline/trade/checks.py`.
- `pipeline/trade/fetch_comtrade_mirror.py` reads UN Comtrade by hand. `declarations()`, `weight()` and `customs_file()` give, for each pair, what each side declares and what the customs file holds; `customs_file()` reads a tracked cache, so a fresh clone is enough for that side.
- The answers of UN Comtrade are not in git (about 330 MB) and must be read again: 23 requests for 2024, and one or two more for the six-digit codes of coal, wheat and phosphate rock, which the script asks for by heading. One request at a time, at most 40 in a sitting, never a way round a refusal. The cloud environment of this project adds the key of the account to the requests; no key goes into a file.
- Already on the pages, not to be said a second time: sulphur from Saudi Arabia to Morocco ("probably counted more than once"), and the warning under the exporters of sulphur, which says that Saudi Arabia's sales to Indonesia, China and Brazil are probably too high too. `twice-blocks.test.mjs` and `commodity-notes.test.mjs` look for repeated notes.
- To be rewritten by this task: the paragraph "A second cause, which this check does not cover" of METHODOLOGY.md, and the line "Cargoes that stand under two customs codes" of PROGRESS.md (at most 750 words and 75 lines).

## What to do

1. Compute the list again for 2024 and confirm the codes that each side uses for the largest pairs. Say whether earlier years have the same pairs, at least for the largest ones.
2. Add the check: it finds a pair whose tonnage is well above both declarations, or is their sum. Keep only small sums in the tracked cache, as K15 does.
3. Show the owner the list before anything goes on a page, and give the choice with its consequences: a warning on the pairs, or a cleaning rule in `pipeline/trade/clean.py` that keeps one declaration. A rule changes figures, ranks and world totals: ask first, then wait for the answer.
4. Add tests, correct METHODOLOGY.md and CHANGELOG.md, and run the checks of README.md, the whole Python suite included. Do not push to `main` without the owner's word.

**Done when** the owner has the list, a test holds the check, and the pages say what the owner chose.
