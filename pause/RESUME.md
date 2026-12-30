# Cargoes under two customs codes: where the work stands

Paused on 30 December 2026, on the branch `claude/modest-brahmagupta-p8kh6q`. This folder is for the resumption only: take it out before the branch goes to `main`.

## The question that waits for the owner

Asked in the owner's own chat, **not answered yet**: should the atlas correct these figures (B, recommended), or only warn the reader (A)?
Build neither before the owner answers in that chat. No push to `main` without the owner's word.

- **A, a warning on each trade.** No figure changes; totals, ranks and history stay too high. Text shown to the owner: "Probably too high: the 15.9 Mt of 2024 are two declarations of
  one cargo. The Philippines declares 8.17 Mt as other coal (HS 270119), China 7.72 Mt as lignite (HS 270210), and CEPII BACI keeps both."
- **B, a correction.** The cargo is counted once, in every year since 2002, for coal, wheat, phosphate rock, sulphur, ferrous scrap, direct reduced iron and palm oil (98% of the excess).
  The 34 trades of other cargoes with two codes get the warning of A; the three of refined products have another cause. Text shown to the owner: "Counted once by the atlas: CEPII BACI gives
  15.9 Mt for 2024, because the Philippines declares this coal as other coal (HS 270119) and China as lignite (HS 270210)."

The owner has the full list on a private page, whose link is in the chat, and in `pipeline/commodities/QA.md` under K16. The owner was told that no source says that the two declarations are one
cargo, so the pages would say that it is the atlas's own reading.

## Done

- `2e1347dd`: check K16 (`pipeline/trade/checks.py`, `comtrade_mirror.py`, `fetch_comtrade_mirror.py`), its small sums in `pipeline/cache/comtrade_mirror.json`, the findings, 21 tests in
  `pipeline/tests/test_two_codes.py`, `METHODOLOGY.md` section 1, `docs/UPDATING.md`, `PROGRESS.md` (at its limit of 750 words).
- `e3254d5f`: `pipeline/cache/two_codes.csv`, the list behind option B, 8,203 pairs and years. Nothing reads it.
- No figure, page or file under `data/` has changed. `main` stood at `581d33df`.
- Run on `e3254d5f`: the whole Python suite, 140 files, 5,217 tests, 184 skipped, no failure (`programs/suite.sh`, 13 minutes).
- **Not run:** `npm test`, the type check, the validators, the production build, `check-size`, `validate-pages.mjs`, `sources_table.py --check`.

## The rule of option B

For each pair and year that both sides declare, code by code (six digits of the 1992 edition, four for sulphur): common = the smallest of what the seller declares, what the buyer declares and BACI's
row. The rest of BACI's row belongs to the side that declares more under that code. Of the two sums, the smaller one is the cargo counted a second time and is left out. The value is treated on its
own, in the same way.

Applied where the atlas holds at least 5% and 1 kt more than the larger declaration, the codes explain at least 80% of the excess, the tonnage is no estimate of the atlas, and BACI's six-digit rows sum
to the atlas's figure within 2%. Never below the smaller declaration. Other limits were compared: 5% leaves 47 Mt uncorrected and makes 20 Mt of false jumps between years, 10% 92 and 30, 30% 408 and 208.

### What it gives (trial build in a scratch copy, 9 minutes, no error)

- 212 pairs and 62.07 Mt in 2024; 8,203 pairs and years, 2,564 pairs, 1,856 Mt from 2002 to 2024 (between 50 and 125 Mt a year).
- World totals of 2024, Mt: coal 1,608.5 to 1,557.8 (-3.2%); phosphate rock 35.84 to 33.04 (-7.8%); sulphur 46.68 to 43.37 (-7.1%); ferrous scrap 99.89 to 97.52 (-2.4%); direct reduced iron
  16.17 to 15.86 (-1.9%); wheat 208.5 to 206.4 (-1.0%); palm oil 42.95 to 42.57 (-0.9%).
- Countries in 2024, Mt (today, corrected, own declaration): Morocco's coal imports 15.61, 9.71, 9.32; Philippines' coal exports 17.50, 9.18, 9.08; India's coal imports 264.2, 247.0, 247.8;
  Australia's coal exports 388.6, 366.0, 362.0; Saudi Arabia's sulphur exports 9.05, 5.83, 4.69; Morocco's phosphate rock exports 9.81, 7.32, 7.57, which puts Morocco second behind Jordan (7.37 in
  the atlas, 7.07 declared): a near tie, to be worded with care.
- 2,736 of the 2,991 country totals that change by 2% and 30 kt or more come closer to the country's own total.
- Files: 6 small lanes go (direct reduced iron TTO-MEX; phosphate rock CHN-JPN, MAR-IDN, SYR-POL; sulphur CAN-ZAF; wheat RUS-YEM) and 2 come (direct reduced iron RUS-VNM, wheat GBR-ESP); the 2024
  figure of 62 lanes; 8 commodity pages, 182 country profiles, 59 of 300 routes, 47 of 965 shares at the passages by 0.1 point or more. About 250 files under `data/`.
- Other checks: 11 findings go (three wheat flows above the buyer's total imports in USDA, the Philippines' coal exports against EIA, Togo's phosphate rock exports above its production, and six
  jumps between years: K6, K7, K8, K15); 3 jumps come (K7: Sudan's wheat imports of 2010; K8: coal COL-USA and PHL-KOR). None comes in K1, K2, K4 or K10.

### Checked against other sources

- Coal, Resources and Energy Quarterly (in the repository): 362.0 Mt exported by Australia, 41.9 Mt to India. The atlas 388.6 and 58.2, corrected 366.0 and 41.3.
- World coal exports against EIA, 2002 to 2024: mean gap 5.8% before, 2.1% after.
- World wheat against USDA (`programs/wheat_usda.py`: trade inside the European Union left out, flour taken off USDA's total): 16 of 23 years closer, mean gap 8.1% before, 4.3% after. 2022 to 2024
  were already 9 to 11% below and move 1 to 5 points further.
- China's sulphur imports go the wrong way: 9.95 Mt declared by China, 10.22 in the atlas, 9.32 corrected. The customs file holds 0.32 and 0.31 Mt less than China declares from Qatar and Canada.
- The publishing session's review, row by row, and its outside figures are on `claude/eager-johnson-tl8h4g`, in `pause/two_codes/` (`review.json`, `outside_figures_2024.json`): read them first.
  Print an outside figure only after reading its source.

## What remains

**First:** fetch `main` and look at the other `claude/*` branches. The branch on the main sites of 23 exporting countries touches `data/infrastructure` and the country profiles. Merge the code and
build again, never merge a built file by hand. Keep built files in a commit of their own. `python pipeline/annual/restore_raw.py` needs `GITHUB_REPOSITORY` set.

**If B**
1. Compute the correction by rule from the customs file in use, not from a fixed list of tonnes: the next CEPII BACI file (January or February 2027) revises the past years and adds 2025. A year with no
   reading of UN Comtrade is not corrected, and the build, the pages and `docs/UPDATING.md` say so. A test on a file whose tonnages changed. UN Comtrade's terms (`NOTICE.md`) and a public repository
   allow no table of the declared tonnes of 8,203 pairs and years: track codes and shares instead. 60 to 90% of a year's second counts are on pairs of the year before (87% for 2024).
2. In `clean()`, after rule 10 and before rule 9 (see `programs/trial_rule.patch`), with a flag and a note for each corrected pair. No pair corrected twice with the other rules.
3. The 331 rows of the list on `TWN` are not lost rows: `baci_flows.csv.gz` writes Taiwan `S19`, and rule 1 of `clean.py` reads it as `TWN`. All 8,203 rows match the file. Say so in the text.
4. The codes of the list are those of 1992 (wheat 100190 and 100110; sulphur 2503 and 2802); the reading of 2024 gives 100199 and 100119. A note names the goods or takes the codes of 2024.
5. The warnings of K15 that quote a total of the atlas follow the new figures (sulphur 12.8, phosphate rock 9.81, the three Saudi sales), and a warning on a corrected pair goes. Sulphur from Saudi
   Arabia to Morocco becomes 1.80 Mt and stays too high, because Morocco's own declaration is doubled (Argus prints 0.915, to be read before it is quoted).
6. One short sentence on each corrected trade: counted once, and what each side declares. Once only on a commodity or country page.
7. K15 and K16 on the corrected file, and the cache made again with `--from-file`: in the trial the build said that Jordan's sulphur imports were not in the reading and that the customs file of 2024
   was not the one that was compared.
8. The other readers of BACI: the comparison of the monthly files with the yearly flows (`build_lanes_monthly.py`), `baci_group_totals.csv` and its note, the lists of all goods in the country profiles
   (`hs4_exports.csv.gz`, `hs4_imports.csv.gz`), `build_freight.py`, `build_commodities.py`, `build_profiles.py`, `update_annual.py`. `METHODOLOGY.md` A10 names lanes that change.

**If A:** take out `pipeline/cache/two_codes.csv` with a commit, one warning for each pair through `pipeline/trade/caveats.py`, nothing said twice about Morocco's sulphur.

**In both cases:** `NOTICE.md`, the registry texts on UN Comtrade (`MIRROR_LICENCE`, `MIRROR_USE`), `CHANGELOG.md`, `PROGRESS.md`, `METHODOLOGY.md`; the builders in the order of
`bash pipeline/bootstrap.sh --dry-run`; the static pages compared with a build of `main`; every check of `README.md`; a push to this branch only.

**Side findings, for the owner to decide later**
- Morocco's steel exports of 2024 (0.12 Mt) are probably counted twice as well (check K15), and no page says so.
- Refined products from Bulgaria to Singapore (312 kt) and from Germany to China (153 kt) are the atlas's own estimates, far above what both countries declare.

## The programs

In `programs/`, as they were used, with the folders of that day in their text. On 30 December 2026 they gave `two_codes.csv` again, byte for byte. The answers of UN Comtrade are not kept (its terms, and a
public repository): 34 requests in one sitting of at most 40, one at a time, never a way round a refusal.

1. Put the new folder in place of the old one: `sed -i 's#/tmp/claude-0/s/650470632771/scratchpad/work#<work folder>#g' *.py`; the ledger of `ask.py` and `page` folders need the same care.
2. `get_baci.py`: the archive of CEPII BACI (2.4 GB) into `raw/baci/`. Then `baci6.py <zip> <work>/baci6 2002 ... 2024` (make the folder first).
3. The year 2024: `python -I pipeline/trade/fetch_comtrade_mirror.py` as `docs/UPDATING.md` says (24 requests). The list needs these answers; check K16 alone does not, its cache is tracked.
4. The years before, ten requests with `ask.py "<name>|<years, comma>|<codes, comma>"` (its ledger starts at 23 when the file is missing: write the true count of the sitting in it first):
   `codesA_2002_2006`, `codesA_2007_2011`, `codesA_2012_2015`, `codesA_2016_2019`, `codesA_2020_2023`, and the same five as `codesB_...`.
   Codes A: 270111,270112,270119,270120,270210,270220,100110,100111,100119,100190,100191,100199,251010,251020,2503,2802.
   Codes B: 720410,720421,720429,720430,720441,720449,720450,720310,720390,151110,151190.
5. `flat.py raw/comtrade-mirror <work>/<out> "<pattern>"` for `flat_2024.csv.gz` (`mirror_2024_*.json`), `codes_2024.csv.gz` (`codes_2024.json`), `codesA_old.csv.gz` (`codesA_20[01]*.json`),
   `codesA_2020_2023.csv.gz` (`codesA_2020_2023.json`) and `codesB_all.csv.gz` (`codesB_*.json`).
6. `make_frames.py`, `cuts.py`, `conseq.py` (the consequences, and `cuts_final.csv`), `save_list.py <out csv>`.
7. The trial build, in a scratch clone with links to `raw/`: `git apply trial_rule.patch`, then `TRIAL_CUTS=<work>/cuts_final.csv` before `build_lanes.py`, `build_freight.py`, `build_commodities.py`,
   `build_coverage.py`, `build_profiles.py`.
8. Checks of the rule: `declared.py` (countries' own totals), `world.py` (EIA), `wheat_usda.py` (USDA), `threshold.py` (the limits), `persist.py` (a year with no reading), `phos.py`, `cmp_*.py` (two trees of
   built files), `mutate_k16.py` (small wrong changes that a test must catch).

`programs/flat.py` names fields of UN Comtrade's answers, so `test_monthly_trade_texts.py` fails on this branch as long as the folder is here.
