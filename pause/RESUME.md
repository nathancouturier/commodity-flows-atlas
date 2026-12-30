# Main sites of 23 exporting countries: paused on 30 December 2026, where to resume

Branch `claude/friendly-ramanujan-ojwh6t`, cut from `main` at `581d33df`. **Nothing of this work is in `data/` yet**: no site is written, no count is corrected, no check of the finished work has run. This folder holds everything that is needed to go on. **It never goes to `main`.**

The work starts again when the owner writes in the chat of this session, not before.

## Where each country stands

- **Read once**: a first agent read the pages and wrote each fact with its page, its date and its words (`first/`).
- **Read twice**: a second agent that had not seen the answers read the same pages (`questions/`, `second/<ISO3>.json`) and the two were compared.
- **Sentences**: each sentence as it would be published, checked against its pages (`sheets/`, `second/<ISO3>-sheet.json`, `-changed.json`). "Cannot check" there is nearly always a position from OpenStreetMap, which no page prints.

| Lot 1 | Draft | Read once | Read twice | Agreed | In `data/` | What is left |
|---|---|---|---|---|---|---|
| New Caledonia (NCL) | 8 sites | yes | yes | all | no | nothing |
| Jamaica (JAM) | 9 | yes | yes | all | no | nothing |
| Eritrea (ERI) | 4 | yes | yes | all | no | nothing |
| Iceland (ISL) | 8 | yes | yes | all figures, 56 of 73 sentences | no | six wordings below, then the second reader on what changed |
| Sierra Leone (SLE) | 6 | yes | yes | all figures, 40 of 58 sentences | no | wordings corrected in the draft on 30 December; the second reader has not seen the new ones |
| Chad (TCD) | 6 | yes | yes | all figures, 48 of 62 sentences | no | nine corrections below, then the second reader on what changed |
| Laos (LAO) | 8 | yes | yes | all figures of the first comparison, 54 of 75 sentences | no | nine corrections below, then the second reader on what changed |
| Liberia (LBR) | 6 | yes | yes, 42 of 42 answers | not compared yet | no | compare, correct, sheet, second reader |
| Zimbabwe (ZWE) | 8 | yes | yes, 45 of 45 answers | not compared yet | no | compare, correct, sheet, second reader |
| Bolivia (BOL) | 9 | yes | no | no | no | draft written on 30 December and accepted by the dry run; make the questions, then the whole second reading |

| Lot 2 | Draft | Read once | Read twice | Agreed | In `data/` | What is left |
|---|---|---|---|---|---|---|
| Togo (TGO) | 3 sites | yes | yes | all | no | nothing |
| Ecuador (ECU) | 9 | yes | yes | all but one new sentence | no | the second reader on the stop of the Esmeraldas refinery; news of its restart before the commit |
| Côte d'Ivoire (CIV) | 8 | yes | yes | all but one sentence | no | one wording below |
| Equatorial Guinea (GNQ) | 5 | yes | yes | all but one line | no | the order of three cargoes below |
| Angola (AGO) | to write | yes | no | no | no | choice of sites made (`NOTES.md`, section 3) |
| Mauritania (MRT) | to write | yes | no | no | no | choice of sites made (`NOTES.md`) |
| New Zealand (NZL) | to write | yes | no | no | no | choice of sites made (`NOTES.md`) |
| Ireland (IRL) | to write | yes | no | no | no | choice of sites made (`NOTES.md`) |
| Zambia (ZMB) | to write | yes | no | no | no | the facts of the first reader are still to be looked at |
| Tanzania (TZA) | to write | yes | no | no | no | the same |
| Senegal (SEN) | to write | yes | no | no | no | the same |
| Syria (SYR) | to write | yes | no | no | no | the same |
| Cameroon (CMR) | to write | yes | no | no | no | the same |

Sites of the drafts: SLE `tonkolili`, `marampa`, `sierra-minerals`, `port-loko`, ports `freetown`, `pepel`. TCD fields `doba`, `bongor`, `badila-mangara`, `benoy`, refinery `djermaya`, pipeline `chad-cameroon`. NCL smelters `doniambo`, `koniambo`, `goro-plant`, mines `tiebaghi`, `nakety`, `ouaco`, ports `kouaoua`, `noumea`. LAO `nong-bok-potash`, `thakhek-potash`, `houaphanh-iron-ore`, `phu-kham`, `ban-houayxai`, `sepon`, `houameuang`, `dak-cheung`. LBR `tokadeh-yekepa`, `bong-mines`, `bomi-hills`, `new-liberty`, ports `buchanan`, `monrovia`. ZWE `arcadia`, `bikita`, `african-chrome-fields`, `zimplats`, `hwange`, `blanket`, smelters `zimasco-kwekwe`, `afrochine-selous`. JAM alumina plants `jamalco`, `ewarton`, `alpart`, mine `discovery-bay`, refinery `petrojam-kingston`, ports `port-rhoades`, `rocky-point`, `port-esquivel`, `kingston`. ISL smelters `fjardaal`, `nordural-grundartangi`, `isal-straumsvik`, `elkem-iceland`, ports `grundartangi`, `mjoeyri`, `straumsvik`, `reykjavik`. BOL `san-cristobal`, `bolivar`, `san-vicente`, `huanuni`, `colquiri`, smelter `vinto`, fields `margarita-huacaya`, `sabalo`, pipeline `bolivia-brazil`. ERI `bisha`, `asmara-mines`, `koka`, port `massawa`. ECU fields `sacha`, `itt-block-43`, pipelines `sote`, `ocp`, refinery `esmeraldas`, mines `mirador`, `fruta-del-norte`, ports `guayaquil`, `puerto-bolivar-machala`. GNQ fields `ceiba-okume`, `zafiro`, `alba`, `aseng-alen`, port `punta-europa`. TGO `hahotoe`, port `kpeme`, storage `lome-oil-depot`. CIV fields `baleine`, `baobab`, refinery `abidjan-sir`, mines `foungbesso-moyango`, `lauzoua`, `ity`, `yaoure`, port `san-pedro`.

## Disagreements still open, with what to do

The full remarks of the second readers stand in `notes/open-points.txt`, sentence by sentence.

**Iceland**
- Elkem: the report on the sale is dated 9 July 2026, not 10 July.
- Norðurál: "One of the two potlines runs at reduced current while new transformers come into service; full current is expected during the first quarter of 2027."
- Ports of Grundartangi, Mjóeyri and Straumsvík: alumina comes before aluminium by weight. Turn the order of `k`, or say in the note that alumina comes in and aluminium leaves.
- Straumsvík: no page names an operator or an owner, take both out.
- Reykjavík: no page says which oil the oil quay handles. Keep refined products only if a lane of the atlas gives them; otherwise take them out.
- The USGS chapter carries the capacities of Norðurál and ISAL: name it at those two sites.

**Chad**
- Doba: Savannah had bought the share of ExxonMobil (40%), not the fields. The consortium was Chad 30%, Petronas 30%, Esso 40%.
- Doba: take out Tchad Petroleum Company as a possible operator, or name the brochure of COTCO, the only page read that names it.
- Bongor: the 6 Mt are the newspaper's words, not those of CNPC; the rate "approaching 80,000 barrels a day" belongs to an article of 31 January 2019.
- Bongor: **the point of Rônier looks wrong**: it lies more than 336 km from the refinery in a straight line, and the pipe between them is 311 km long. Look for another point. "Daniela" in the name rests on one page that names no basin.
- Badila and Mangara: take out the name Bariba, and write "in the south of the country".
- Djermaya: two pages disagree. "All units had restarted on 29 November; on 14 December activity was still picking up step by step."
- Pipeline: "the main way out for the oil of Chad" (the pages are split between "only" and "main"); of the 903 km in Cameroon, 12 km lie under the sea.
- Pipeline: the 53.8% of COTCO is right for May 2023 and may be out of date: mark it "to check".

**Laos**
- Nong Bok: at the end of 2025 the page counts 1 Mt a year in service and 2 Mt under construction. The Securities Times of 23 December 2026 says that the three lines are complete: date the 3 Mt from that page.
- Nong Bok: one berth of the port of Vung Ang is reserved for this potash since the end of April 2025, and the potash also leaves by other ports.
- Thakhek: the 100% stands in a notice of April 2026, so the year of the owner is 2026.
- **Ban Houayxai: the point is on the wrong side of Phu Kham.** The operator puts the mine about 25 km west of it; the point lies 19 km east.
- Sepon: "a second underground mine, whose opening was reported on 31 July 2026".
- **Houameuang: the province suspended one site, Ban Thap Pheung in the district of Xam Neua, not this mine.** The status becomes `not-stated` unless a page says more, and the note gives the facts.
- Houameuang: the page says "rare ores", never "rare earth", and gives no end of the period.
- Dak Cheung: on 7 September 2023 more than 16,000 t of bauxite ore went by road to Chu Lai, for export to China. No page names the mine or gives its yearly output.

**Côte d'Ivoire**: the refinery "stands in the industrial zone of Vridi, in Abidjan" (not "in the port area"). Yaouré: "An underground mine, in commercial production since 1 July 2026, adds to its open pits."

**Equatorial Guinea**: at Punta Europa the order is LNG, then crude oil (condensate), then LPG.

**Liberia**: points of the second reader to keep in mind. Table 2 of the port authority for the third quarter of 2025 is shifted by one row; its report for 2024 contradicts itself on 2023 and on iron ore; Vedanta's report has both "mining restarted" and "cessation of operations"; the ministry and the companies give different figures for the ore of Western Cluster and the gold of New Liberty in 2023.

**Bolivia**: three facts (owners and contract of the pipeline company, gas carried in 2024) stand on scanned pages without text: tell the second reader the page numbers, which are in the facts.

**Angola**: output by block in 2025 is a chart that is a picture (printed page 24 of the annual report of ANPG), with one or two figures that look like misprints: compare with the monthly summaries. The page of ANGOP on Lobito can no longer be opened. The port of Luanda, the main port of the country, is not among the facts kept (`notes/AGO-spare.json` has a first look at it): add it.

## New facts to weigh, from the last reports

- **Cameroon, a site that the map already has:** the floating LNG plant of Kribi (`kribi-flng`) loaded its last cargo on 27 July 2026 and left the country on 4 August. Its status has to change with lot 2 (pages under `leftOut` in `first/CMR.json`).
- Cameroon: the terminal Komé-Kribi 1 is in the files of Chad and of Cameroon: keep one, under Cameroon. The output of the aluminium smelter in 2025 has two official figures, 53,675 t and about 36,000 t: leave it out or mark it "to check". Certificates of the sites of the port of Douala, of the ministry and of the refinery do not verify: not read.
- Equatorial Guinea, a site that the map already has: the owners of EG LNG in the last annual report of ConocoPhillips (ConocoPhillips 56%, Sonagas 37.9%, Marubeni 6.1%) are not those that the atlas shows.
- Ecuador: the refinery of Esmeraldas has been stopped since 27 December 2026; the restart was planned for 30 or 31 December.
- Syria: no page prints the position of the phosphate mines or of the refinery of Homs. The port of Latakia explains imports only, but main ports stay on the map.
- Ireland: the gas field of Corrib is not behind an export: leave it out. Tara: nothing found after April 2026.
- New Zealand: the approval for the enlarged mine of Taharoa can be appealed until 15 January 2027: look again before the commit.

## Choices already made

They stand in `NOTES.md`, sections 2 and 5, with the reasons: types and commodities, sources, ports with and without a PortWatch id, what changes elsewhere when a gas pipeline or a refinery is added, the texts that hold counts, the build steps, the reading method and the exact messages for the readers. The most important ones:

- Alumina plants are type `smelter` with `bauxite`; the README of the layer gets one more word for them. No type fits a phosphoric acid or a urea plant: they go in a note.
- Main ports of a country stay on the map. Lot 1 brings 11 new PortWatch ids (184 in all, 26 requests a week).
- Positions come from OpenStreetMap or Wikipedia, not from GeoNames.
- `public-agencies` is used by this layer for the first time: reword its entry in the source register.
- Refineries of Côte d'Ivoire, Ireland and Senegal change the check K11: rebuild lanes, freight and commodities.
- Pages of Shanghai Metals Market forbid copying: facts in our own words, with the link. Their quotes are left out of this folder, and so are those of two sites for subscribers, which are not to be used at all.
- A site that refuses is never asked again (`notes/refused_hosts.txt`). The country pages of the EIA refuse.

## Next steps, in order

1. Fetch `main` and the other `claude/*` branches. Take the newest `main` into this branch. See whether the customs codes work (`claude/modest-brahmagupta-p8kh6q`) has arrived: then build `trade_checks.json` and `QA.md` again, never merge them by hand.
2. Put the working files back: `first/` to `drafts/frozen/`, `first-latest/` over `first/` in `research/first/`, `second/`, `questions/` and `sheets/` to `research/`, `drafts/` and `tools/` as they are. The scripts hold the path of the old working folder: replace it if the new one is another. Copy `changed/test_portwatch_port_traffic.py` over the file of the same name in `pipeline/tests/` (written on the version of `581d33df`).
3. Lot 1: make the corrections above (ISL, TCD, LAO) and send what changed to a second reader, with Sierra Leone; compare Liberia and Zimbabwe; read Bolivia a second time.
4. Lot 1: `tools/add_sites.py`, the build steps, `tools/counts.py --write`, the texts, the checks of README.md, the ten pages at both sizes, then one commit.
5. Lot 2: the drafts of the nine countries left, their second reading, the corrections above, then the same steps and one commit.
6. Take this folder out before anything goes to `main`, push the branch, and write the summary (`NOTES.md`, last section, lists what it has to say).

Pages were not kept, only facts with their addresses. The two Senegalese sites `www.itie.sn` and `www.ansd.sn` do not send their intermediate certificate: fetch it from the address given in the certificate itself (Sectigo DV R36, GlobalSign GCC R46 DV TLS CA 2025), add it to a copy of the system bundle and name that copy in `REQUESTS_CA_BUNDLE`; checking stays on.

## For the owner

Nothing blocks the work. Two things to know, and one figure that only the owner can raise:

- The weekly port traffic folder stops at 3,500 kB. With 20 to 27 more ports it gets there in about 28 to 38 weeks, instead of roughly 70 to 80 today. Either the figure goes up, or fewer ports get weekly traffic. The two lots stay under it.
- Several exports of the atlas differ from official figures of the countries (list in `NOTES.md`, last section). They are told, not changed.

## What this folder holds

`first/` the facts that the drafts refer to by number; `first-latest/` the same files as the first readers last left them, where they differ; `second/` the answers of the second readers; `questions/` what they were asked; `sheets/` the sentences they checked; `drafts/` the sites, ready for `tools/add_sites.py`; `tools/` the scripts; `notes/` the briefs of the readers, the refusals, positions from OpenStreetMap, port pages already cited by the atlas, open points; `changed/` one test file already corrected; `NOTES.md` the working notes. Quotes are short extracts, given to find the sentence on its page.
