# Notice: licences and attributions

This file says under which terms each part of the repository and of the published data may be used, and how the
third-party material the atlas relies on is credited. The list of every source, with its licence, is in
[DATA_SOURCES.md](DATA_SOURCES.md), generated from `data/sources.json`. The licences of the software packages and
fonts used by the site are in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## At a glance

| What | Terms |
|---|---|
| Source code (`web/src`, `web/scripts`, `pipeline/**/*.py`, `.github/`) | MIT, see [LICENSE](LICENSE) and "Source code" below |
| Figures computed by the atlas (source id `atlas`) and its lane and route geometry | CC BY 4.0, see below |
| Files adapted from Wikipedia (infrastructure, companies, events, vessel classes, typical ports and others) | CC BY-SA 4.0, see below |
| Points of a few infrastructure assets taken from OpenStreetMap | ODbL 1.0, © OpenStreetMap contributors, see below |
| Each third-party dataset, and the caches and definition files that hold it | The licence of its own source, see [DATA_SOURCES.md](DATA_SOURCES.md) |
| Third-party material cited, not redistributed | Not licensed by the atlas, see "Cited, not redistributed" |
| Software packages and fonts | Their own licences, see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) |

## Source code: MIT

The MIT licence in [LICENSE](LICENSE) covers the source code: the files under `web/src` and `web/scripts` (with the
build and configuration files of `web/`), the Python scripts `pipeline/**/*.py`, and `.github/` (workflows and actions).

It does not cover data. Data files kept in the repository follow the terms of this notice, wherever they sit:

- `data/` (the published files), as described in the sections below;
- the curated definition files under `pipeline/`, which carry third-party or Wikipedia-derived content:
  `pipeline/freight/events.json`, `alerts.json`, `chokepoints.json`, `vessel_classes.json`, `routes_def.json`,
  `sources_freight.json`, `sources_chokepoints.json`, `pipeline/freight/NOTES_routes.md` and
  `pipeline/companies/sources_companies.json`. The Wikipedia-derived parts of them are CC BY-SA 4.0 (see below);
- the data rows held in Python files: the gateway and transit-port rows of `pipeline/freight/gateways/*.py`, the draught
  tables of `pipeline/freight/vessel_rules.py` and the list entries of `pipeline/freight/modes.py`. The code of these
  files is MIT; the rows that cite a Wikipedia article (their `url` or source string) are adapted from it and are
  CC BY-SA 4.0 (the list of articles is below), and the rows that cite another publisher keep that publisher's terms;
- the caches in `pipeline/cache/`: `baci_flows.csv.gz`, `hs4_exports.csv.gz`, `hs4_imports.csv.gz`, `hs4_totals.csv`,
  `hs4_exports_desc.csv`,
  `sea_flows.csv.gz`, `mixed_flows.csv.gz`, `seaborne_totals.json`, `baci_rice_forms.csv` and `baci_country_codes.csv` are
  derived from CEPII BACI (Etalab Open Licence 2.0); `faostat_cocoa_production.csv`, `faostat_eu_crops.csv` (crop production
  of the 27 member states of the European Union and the world, FAOSTAT QCL) and
  `faostat_fertilizer_production.csv` are FAOSTAT data (CC BY 4.0); `metcoal_pairs.csv`, `metcoal_ports.csv` and `metcoal_meta.json` hold the Queensland
  Government's coal sales (CC BY 4.0) and EIA's exports of United States coal (public domain), credited below; `us_district_exports.csv.gz`, `us_district_names.csv` and `us_district_exports_meta.json` hold sums of the US Census Bureau's export detail file by group, destination country and
  customs district, and no row of it (its Public-Use Statement, credited below); `us_lpg_volumes.json` holds figures of
  the US Census Bureau's export detail file (its Public-Use Statement, credited below) and of EIA's exports by destination (public domain), `comtrade_tin_china.json` figures of UN Comtrade for the tin page
  (for each year read, China's declared total and the figures of Myanmar and of the five largest origins as UN Comtrade gives them; "Source: UN Comtrade",
  no answer of the service is published as a file) and `aus_req_lng.json` and `aus_req_coal.json` two readings of one table of the Australian Department of
  Industry, Science and Resources' Resources and Energy Quarterly (CC BY 4.0), all three credited below; `comtrade_mirror.json` holds sums of the atlas made from the yearly declarations of
  UN Comtrade (what a country and its partners declare for a cargo, no answer of the service) and `morocco_statements.json` the figures that the pages quote from two Moroccan publications, and Morocco's total of imports, the
  annual report of the Office des Changes and the reference document of OCP S.A. (terms to be confirmed), both credited below; `wna_uranium.json` is World Nuclear Association data,
  with that of the OECD Nuclear Energy Agency and the IAEA that its chart names (terms to be confirmed, credited below); `adjacency.json` is derived from Natural Earth ("in the public domain", as its terms of use say); `geom_cache.json` and
  `route_cache.json` hold computed routes (see the next section); `trade_checks.json` holds the findings of the atlas's
  checks, which quote CEPII BACI, USDA PSD, EIA, USGS and IMF PortWatch figures under the terms of each and, for check K15, sums of UN Comtrade's yearly declarations (credited below). `source_editions.json` records the version, the date of last update and the header text that CEPII's page and the FAO's two bulk files give, with where and when each
  was read: dates the publishers state, noted by the atlas for the citations their terms ask for.
- the files that the tests read, under `pipeline/tests/fixtures/`. No page shows them and no build copies them into the
  site: they are public as files of this repository only, kept so that a test can compare what the atlas says, or how
  one of its readers reads a file, with the source itself. Every quotation and every cut keeps the terms of its
  publisher (the sections below give them for the sources that the atlas uses), and nothing in this notice changes them.
  Where this notice, METHODOLOGY.md or the registry of sources says that the atlas copies no text of a page, or keeps no
  row or no copy of a file, it speaks of what the atlas shows, serves and computes its figures from: the files of this
  folder are the exception, said here once for all of them (seven of the Wikipedia passages also stand word for word in
  two test scripts, `pipeline/tests/test_vessel_classes.py` and `pipeline/tests/test_chokepoints_sources.py`, as the
  copies that their tests must catch: there too they are CC BY-SA 4.0, like their articles, not MIT). They are of four
  kinds:
  - quotations (the files named `*_quotations.json`, and `eia_export_price_quotation.json`): sentences, titles, table
    rows and code-list entries of the pages, documents and terms of use that the atlas cites or looked at, word for
    word, each with the address of its page (for one footer line, the address of its site) or the name of its file and
    with a date (the day or the month it was read, or the date or the year that the page or the document carries);
    beside some of them stands the sentence of the atlas that a test compares with the passage. Four records of the
    vessel statements are not passages: under the address of the Baltic Exchange's guide to its benchmarks, which was
    not saved, they hold the route definitions that the atlas keeps in `data/freight/routes.json`, with the year of the
    guide. Among the quotations are passages of Wikipedia articles (CC BY-SA 4.0; the words are unchanged, the spacing
    is normalised, footnote marks are left out and the cells of a table or a list are joined in one line; each with its
    article's address), the sentences of terms of use, of licences, of legal notices and of other pages that this notice
    and METHODOLOGY.md quote, with a few more of UN Comtrade's licence agreement and of the United Nations' terms of
    use, and a few sentences, a line or a title each of pages whose terms restrict copying or state no terms of reuse:
    three news releases and two other pages of the Panama Canal Authority, two pages of the Suez Canal Authority, pages
    of the Baltic Exchange, of Wilhelmsen, of Ship & Bunker, of the Shanghai Shipping Exchange, of JOGMEC and of
    Indonesia's Ministry of Energy and Mineral Resources, and two press articles on the first Simandou cargo. These are
    kept only as the passages that the tests hold the atlas's own sentences and figures to;
  - cuts of publishers' files, pages and answers, as received: of the US Census Bureau, `census_export_records_2609.zip`
    (the 156 records of its export file of September 2026 that are described below, with its layout file, a cut of its
    concordance file and its country file), `census_listing_excerpt.html` (the two lists of its page of data products),
    `district_excerpt.txt` (three lines of its file of district names), `exdb_crude_layout.str` (the layout lines of its
    export file) and `census_robots.txt` (the robots file of its host); of Eurostat, `comext_coal_answer.json`,
    `comext_crude_oil_answer.json`, `comext_lng_answer.json`, `comext_first_load_answers.json` and
    `comext_cut_two_reporters_2025.json` (cuts of answers of its Comext service) and `eurostat_robots.txt` (the robots
    file of its host); of the EIA, `eia_steo_security_tables.html` (the release dates and Tables 2 to 10 of its page on
    energy security), `eia_api_spot_window.json` and `eia_api_henry_hub_window.json` (two answers of its programmatic
    interface, whole: the daily spot prices of eleven petroleum series and of Henry Hub from 10 November to 15 December
    2026, prices that the EIA credits to Refinitiv, the same days that the site already draws),
    `eia_api_spot_rows_0_99.json` and `eia_api_spot_rows_100_176.json` (the two pages of another answer for the same
    eleven series, from 23 November 2026), `eia_api_other_answers.json` (eight more answers of the interface, each as
    received: two that refuse a key, one that refuses a request, a server fault, an answer with no row, an answer asked
    past its last row, ten rows of the Brent series, and the refusal page of its host cut after its heading, the lines
    that follow it not kept) and `eia_spot_served_days.json` (the days from 1 October 2026 on of the twelve daily
    series that the site serves, with their values: a cut of `data/prices`); of the European Central Bank, `eurofxref_hist_excerpt.csv` (the header and 65 daily rows of its
    file of reference rates); of the Federal Grain Inspection Service, `fgis_listing.html` and `fgis_sample.csv` (a part
    of its listing page and 112 rows of its files); of the IMF, `imf_pcps_answer.json` (four series and two months of an
    answer of its data service); of the World Port Index, `wpi_ras_lanuf_entries.json` (the names and positions of two
    entries); of Natural Earth, `border_probes.json` (the records of its layer of breakaway and disputed areas and
    places of its populated-places file, with points that the atlas computed or placed by hand);
  - rows made up for the tests in the layout of a publisher's file, none of them a row of that file:
    `census_synthetic_rows.json` and `census_import_rows.json` (with the layout lines of the Census Bureau's export and
    import files), `exdb_crude_excerpt.txt`, `exdb_district_excerpt.txt`, and `comtrade_answer_shape.json` (the field
    names of UN Comtrade's public interface, with every value made up);
  - the atlas's own records: `month_lag_cases.json` (cases of the rule that dates a monthly source),
    `released_pairs_digest.json` and `released_routes_digest.json` (fingerprints of the pair files and of the route
    records of an earlier release), `commodity_top3_2026_12_01.json` (the three largest importers and exporters of each
    commodity table on 1 December 2026) and `eurofxref_hist_excerpt_about.json` (what the cut of the ECB's file is).

## The atlas's own figures: CC BY 4.0

Figures that the atlas computes itself carry the source id `atlas` (and the label "Atlas estimate" where they are
estimates): shares of seaborne trade, vessel-class tonne-mile shares, totals computed from several sources, laden days and alternative
routings, estimates written in the notes, and the geometry of the lanes and routes (`data/freight/`). The owner of
the project releases them under the Creative Commons Attribution 4.0 International licence
(<https://creativecommons.org/licenses/by/4.0/>).

Attribution line to use: **Commodity Flows Atlas** (<https://nathancouturier.github.io/commodity-flows-atlas/>).

What this release does not do:

- It does not change the licence of the datasets the figures are computed from. A figure derived from a third-party
  dataset keeps the credit and the conditions of that dataset (see the section below and
  [DATA_SOURCES.md](DATA_SOURCES.md)). Chokepoint traffic computed from IMF PortWatch is the case that needs the most
  care: see "IMF PortWatch".
- It does not cover the lane and route geometry beyond what the atlas itself adds. The geometry is computed on the
  Eurostat SeaRoute network (EUPL 1.2, built on the Oak Ridge National Laboratory Global Shipping Lane Network,
  whose terms are to be confirmed). Whether that derivation carries the EUPL conditions has not been established.

## Material adapted from Wikipedia: CC BY-SA 4.0

The following files contain material adapted from English Wikipedia (text of the notes and facts taken from the
articles and their infoboxes):

<!-- wikipedia-infra:start -->
- `data/infrastructure/`, files `fields.geojson`, `mines.geojson`, `pipelines.geojson`, `ports.geojson`,
  `refineries.geojson`, `smelters.geojson` and `storage.geojson`: 179 assets whose source id is `wikipedia`, each with
  the `url` of its article;
- the other infrastructure features whose text names Wikipedia as the origin of a fact (a coordinate, a capacity, an
  opening year, a length, an operator), although their source id is another one: 96 features, covered here by their `id`
  and not edited in the files: `fields.geojson`: `west-qurna`, `stabroek`, `permian-basin`, `marcellus`, `haynesville`,
  `vaca-muerta`, `bakken`; `lng.geojson`: `ras-laffan-lng`, `cove-point-lng`, `yamal-lng`, `brunei-lng`, `eg-lng`,
  `kribi-flng`, `damietta-lng`, `elba-island-lng`, `vysotsk-lng`, `yemen-lng`; `mines.geojson`: `kiruna`, `sishen`,
  `cerrejon`, `elga`, `tavan-tolgoi`, `cerro-verde`, `los-pelambres`, `greenbushes`, `mutanda`, `mcarthur-river`,
  `olympic-dam`, `rocanville`, `belaruskali-soligorsk`, `uralkali-berezniki`, `mountain-pass`, `bayan-obo`, `red-dog`,
  `san-rafael-tin`, `cloudbreak-christmas-creek`, `mount-arthur`, `blackwater-coal`, `fording-river`, `elkview`,
  `inkai`, `akbastau`, `rhenish-lignite-rwe`; `pipelines.geojson`: `power-of-siberia`; `ports.geojson`: `port-hedland`,
  `newcastle`, `gladstone`, `rotterdam`, `basrah-oil-terminal`, `fujairah`, `singapore`, `houston`, `santos`,
  `paranagua`, `vancouver`, `hound-point`, `primorsk`, `kharg-island`, `juaymah`, `zhanjiang`, `taman`, `valdez`,
  `westridge`, `sidi-kerir`, `es-sider`, `ras-lanuf`, `forcados`, `qua-iboe`, `arzew`, `zirku-island`, `jask`,
  `murmansk`, `nederland`, `port-arthur`, `texas-city`, `lake-charles`, `cape-lambert`, `itaguai`, `port-cartier`,
  `ijmuiden`, `qinhuangdao`, `roberts-bank`, `hampton-roads`; `refineries.geojson`: `port-arthur-motiva`,
  `baytown-exxon`, `garyville-mpc`, `galveston-bay-mpc`, `whiting-bp`, `mina-al-ahmadi`, `mina-abdullah`,
  `rabigh-aramco`, `replan-petrobras`, `salina-cruz-pemex`; `smelters.geojson`: `aurubis-hamburg`, `kghm-glogow`,
  `boliden-ronnskar`. Their `url` is the page of their own source; the text of the feature names Wikipedia where a fact
  comes from it;
<!-- wikipedia-infra:end -->
<!-- wikipedia-companies:start -->
- `data/commodities/companies.json` and `data/freight/shipping-companies.json` (and their sources in
  `pipeline/companies/`): 274 and 24 company entries whose source id is `wikipedia`, each with the `url` of its article;
<!-- wikipedia-companies:end -->
- the lines of `data/countries/profiles/*.json` whose source id is `wikipedia` (they repeat figures of the files above);
- the events of `data/freight/events.json` and `data/freight/alerts.json` whose `src` is a Wikipedia article;
- `data/freight/vessel-classes.json`: the size ranges, typical ships and notes whose source id is
  `wikipedia-vessel-classes` or `wikipedia` (articles Bulk carrier, Capesize, Valemax, Chinamax, Panamax, Handymax,
  Handysize, Oil tanker, Suezmax, Aframax, Chemical tanker, LNG carrier, Q-Max, Q-Flex, Malaccamax, Container ship), and the
  statements of the constraints and canals blocks (`constraints`, `canals`) whose pages (`constraintsSrc`, `canalsSrc`) include one of
  those articles, each with its address and the month it was read;
- `data/freight/chokepoints.json`: the `summary` texts, the `limits` texts and the notes of the alternatives whose pages
  (`summarySrc`, `limitsSrc`, `src`) include a Wikipedia article (articles Bab-el-Mandeb, Bosporus, Cape Horn, Drogden,
  East–West Crude Oil Pipeline, Habshan–Fujairah oil pipeline, Lombok Strait, Malaccamax, Panamax, Singapore Strait, Strait of
  Dover, Strait of Hormuz, Strait of Magellan, Strait of Malacca, Suezmax, Sunda Strait), each with its address and the month it
  was read. The atlas restates the facts of these articles in its own words, each with its article named and linked under the
  text, and its texts reproduce no sentence of an article word for word (a test holds that no sentence shares a run of more than five
  words with the passage it rests on; the passages themselves are kept word for word for that test, among the files that the tests
  read, listed under "Source code: MIT");
- the notes of `data/freight/routes.json` that say they take a fact from a Wikipedia article (Handysize);
- the port tables of `data/freight/lanes/*.json` (the typical ports, transit ports and their notes whose source id is
  `wikipedia`, each with the `url` of its article) and the same ports in `data/freight/pairs/*.json`;
- the matching definition files under `pipeline/freight/` (see "Source code: MIT"), among them the rows of the
  gateway, transit-port, draught and mode tables listed below.

The text was written by Wikipedia contributors and is licensed under the Creative Commons Attribution-ShareAlike 4.0
International licence (<https://creativecommons.org/licenses/by-sa/4.0/>).

**Changes were made.** Passages were shortened and rewritten (in the `summary`, `limits` and alternatives' texts of the
chokepoint pages, every sentence that rests on an article restates its fact in the atlas's words), figures were taken from the
article text and infoboxes and converted to the atlas's units, coordinates were located or approximated, and the entries were
combined with figures from other sources.

**Credit.** Every Wikipedia-sourced asset and company keeps the `url` of the article it comes from (the data
validators check it); the infrastructure panel links it from the source line of the asset. Every Wikipedia-sourced
port of a lane file keeps the `url` of its article, which the lane page links beside the port. The history tab of each
article lists its authors. Event entries keep the article link in `src`; vessel-class and route notes name
the article in their text, and the `summary`, `limits` and alternatives' texts of the chokepoint pages name and link each article in the
source line under the text. The other infrastructure features listed above keep the `url` of their own source: for them the credit
is this list, the mention of Wikipedia in the feature and the article of the asset (named in the text for five
refineries, otherwise the article under the asset's name), whose history tab lists its authors.

**Share-alike.** The files listed above are shared under CC BY-SA 4.0, with the credit above. A figure in them that
comes from another source keeps its own source id, and that source's terms.

Wikipedia is an accepted source for now; better sources will be looked for later. When a Wikipedia-sourced entry is
replaced by one from another source, it leaves this notice.

### Articles cited by the gateway, transit-port, draught and mode tables

<!-- wikipedia-articles:start -->
The articles below are cited by rows of the trade engine's tables (English Wikipedia unless stated). The list is
  generated from the rows themselves (the `url` of every gateway, transit and manual-port row, the source strings of the
  draught tables, the URL of every mode-list entry) by `pipeline/common/notice_lists.py`, not typed, and
  `pipeline/tests/test_engine.py` checks that it is complete. 203 distinct articles:

- Gateway ports for grain, vegetable oil, fertiliser and general cargo (`pipeline/freight/gateways/food.py`, 71):
  [Apapa](https://en.wikipedia.org/wiki/Apapa); [Aqaba](https://en.wikipedia.org/wiki/Aqaba); [Bandar Imam
  Khomeini](https://en.wikipedia.org/wiki/Bandar_Imam_Khomeini); [Cai Mep](https://en.wikipedia.org/wiki/Cai_Mep);
  [Canpotex](https://en.wikipedia.org/wiki/Canpotex); [Deendayal Port](https://en.wikipedia.org/wiki/Deendayal_Port);
  [Fos-sur-Mer](https://en.wikipedia.org/wiki/Fos-sur-Mer); [Fremantle
  Harbour](https://en.wikipedia.org/wiki/Fremantle_Harbour); [Jebel Ali](https://en.wikipedia.org/wiki/Jebel_Ali); [Jorf
  Lasfar](https://en.wikipedia.org/wiki/Jorf_Lasfar); [King Abdulaziz
  Port](https://en.wikipedia.org/wiki/King_Abdulaziz_Port); [Laem Chabang
  Port](https://en.wikipedia.org/wiki/Laem_Chabang_Port); [Mundra Port](https://en.wikipedia.org/wiki/Mundra_Port);
  [Pasir Gudang](https://en.wikipedia.org/wiki/Pasir_Gudang); [Port Klang](https://en.wikipedia.org/wiki/Port_Klang);
  [Port of Aden](https://en.wikipedia.org/wiki/Port_of_Aden); [Port of
  Alexandria](https://en.wikipedia.org/wiki/Port_of_Alexandria); [Port of
  Bremerhaven](https://en.wikipedia.org/wiki/Port_of_Bremerhaven); [Port of
  Brisbane](https://en.wikipedia.org/wiki/Port_of_Brisbane); [Port of Buenos
  Aires](https://en.wikipedia.org/wiki/Port_of_Buenos_Aires); [Port of
  Busan](https://en.wikipedia.org/wiki/Port_of_Busan); [Port of Callao](https://en.wikipedia.org/wiki/Port_of_Callao);
  [Port of Casablanca](https://en.wikipedia.org/wiki/Port_of_Casablanca); [Port of
  Chittagong](https://en.wikipedia.org/wiki/Port_of_Chittagong); [Port of
  Constanța](https://en.wikipedia.org/wiki/Port_of_Constan%C8%9Ba); [Port of
  Gdańsk](https://en.wikipedia.org/wiki/Port_of_Gda%C5%84sk); [Port of
  Genoa](https://en.wikipedia.org/wiki/Port_of_Genoa); [Port of
  Gothenburg](https://en.wikipedia.org/wiki/Port_of_Gothenburg); [Port of
  Haifa](https://en.wikipedia.org/wiki/Port_of_Haifa); [Port of Hamburg](https://en.wikipedia.org/wiki/Port_of_Hamburg);
  [Port of Hong Kong](https://en.wikipedia.org/wiki/Port_of_Hong_Kong); [Port of
  Houston](https://en.wikipedia.org/wiki/Port_of_Houston); [Port of
  Itaqui](https://en.wikipedia.org/wiki/Port_of_Itaqui); [Port of
  İzmir](https://en.wikipedia.org/wiki/Port_of_%C4%B0zmir); [Port of
  Jeddah](https://en.wikipedia.org/wiki/Port_of_Jeddah); [Port of
  Kaohsiung](https://en.wikipedia.org/wiki/Port_of_Kaohsiung); [Port of
  Karachi](https://en.wikipedia.org/wiki/Port_of_Karachi); [Port of Le
  Havre](https://en.wikipedia.org/wiki/Port_of_Le_Havre); [Port of
  Liverpool](https://en.wikipedia.org/wiki/Port_of_Liverpool); [Port of
  Manila](https://en.wikipedia.org/wiki/Port_of_Manila); [Port of
  Manzanillo](https://en.wikipedia.org/wiki/Port_of_Manzanillo); [Port of
  Mersin](https://en.wikipedia.org/wiki/Port_of_Mersin); [Port of
  Montreal](https://en.wikipedia.org/wiki/Port_of_Montreal); [Port of New
  Orleans](https://en.wikipedia.org/wiki/Port_of_New_Orleans); [Port of
  Novorossiysk](https://en.wikipedia.org/wiki/Port_of_Novorossiysk); [Port of
  Odesa](https://en.wikipedia.org/wiki/Port_of_Odesa); [Port of
  Paranaguá](https://en.wikipedia.org/wiki/Port_of_Paranagu%C3%A1); [Port of
  Ploče](https://en.wikipedia.org/wiki/Port_of_Plo%C4%8De); [Port of Rio
  Grande](https://en.wikipedia.org/wiki/Port_of_Rio_Grande); [Port of
  Rosario](https://en.wikipedia.org/wiki/Port_of_Rosario); [Port of
  Rotterdam](https://en.wikipedia.org/wiki/Port_of_Rotterdam); [Port of
  Santos](https://en.wikipedia.org/wiki/Port_of_Santos); [Port of
  Singapore](https://en.wikipedia.org/wiki/Port_of_Singapore); [Port of
  Sohar](https://en.wikipedia.org/wiki/Port_of_Sohar); [Port of South
  Louisiana](https://en.wikipedia.org/wiki/Port_of_South_Louisiana); [Port of Subic
  Bay](https://en.wikipedia.org/wiki/Port_of_Subic_Bay); [Port of Tampa](https://en.wikipedia.org/wiki/Port_of_Tampa);
  [Port of Tanjung Perak](https://en.wikipedia.org/wiki/Port_of_Tanjung_Perak); [Port of Tanjung
  Priok](https://en.wikipedia.org/wiki/Port_of_Tanjung_Priok); [Port of
  Tianjin](https://en.wikipedia.org/wiki/Port_of_Tianjin); [Port of
  Townsville](https://en.wikipedia.org/wiki/Port_of_Townsville); [Port of
  Ust-Luga](https://en.wikipedia.org/wiki/Port_of_Ust-Luga); [Port of
  Valencia](https://en.wikipedia.org/wiki/Port_of_Valencia); [Port of
  Vancouver](https://en.wikipedia.org/wiki/Port_of_Vancouver); [Port of
  Varna](https://en.wikipedia.org/wiki/Port_of_Varna); [Port of
  Veracruz](https://en.wikipedia.org/wiki/Port_of_Veracruz); [Port of
  Yangon](https://en.wikipedia.org/wiki/Port_of_Yangon); [Port of
  Yokohama](https://en.wikipedia.org/wiki/Port_of_Yokohama); [Grand port maritime de La
  Rochelle](https://fr.wikipedia.org/wiki/Grand_port_maritime_de_La_Rochelle) (French Wikipedia); [Port de
  Nantes-Saint-Nazaire](https://fr.wikipedia.org/wiki/Port_de_Nantes-Saint-Nazaire) (French Wikipedia); [Port de
  Rouen](https://fr.wikipedia.org/wiki/Port_de_Rouen) (French Wikipedia).
- Gateway ports for dry bulk and metals, and the coast rules (`pipeline/freight/gateways/coasts.py`, 55): [Balboa,
  Panama](https://en.wikipedia.org/wiki/Balboa,_Panama); [Barcarena,
  Pará](https://en.wikipedia.org/wiki/Barcarena,_Par%C3%A1); [Caofeidian](https://en.wikipedia.org/wiki/Caofeidian);
  [Cerrejón](https://en.wikipedia.org/wiki/Cerrej%C3%B3n); [Corinto,
  Nicaragua](https://en.wikipedia.org/wiki/Corinto,_Nicaragua); [Dhamra
  Port](https://en.wikipedia.org/wiki/Dhamra_Port); [Erdemir](https://en.wikipedia.org/wiki/Erdemir);
  [Europoort](https://en.wikipedia.org/wiki/Europoort); [Grasberg mine](https://en.wikipedia.org/wiki/Grasberg_mine);
  [Hampton Roads](https://en.wikipedia.org/wiki/Hampton_Roads); [Hay Point,
  Queensland](https://en.wikipedia.org/wiki/Hay_Point,_Queensland); [Kalama,
  Washington](https://en.wikipedia.org/wiki/Kalama,_Washington); [Kamsar](https://en.wikipedia.org/wiki/Kamsar);
  [Krishnapatnam Port](https://en.wikipedia.org/wiki/Krishnapatnam_Port);
  [Luleå](https://en.wikipedia.org/wiki/Lule%C3%A5); [Manzanillo International
  Terminal](https://en.wikipedia.org/wiki/Manzanillo_International_Terminal); [Mineral industry of
  Peru](https://en.wikipedia.org/wiki/Mineral_industry_of_Peru); [Moatize](https://en.wikipedia.org/wiki/Moatize);
  [Mormugao Port](https://en.wikipedia.org/wiki/Mormugao_Port); [Mundra
  Port](https://en.wikipedia.org/wiki/Mundra_Port); [Nouadhibou](https://en.wikipedia.org/wiki/Nouadhibou);
  [Novorossiysk](https://en.wikipedia.org/wiki/Novorossiysk); [Pepel](https://en.wikipedia.org/wiki/Pepel); [Ponta da
  Madeira](https://en.wikipedia.org/wiki/Ponta_da_Madeira); [Port Hedland](https://en.wikipedia.org/wiki/Port_Hedland);
  [Port of Alexandria](https://en.wikipedia.org/wiki/Port_of_Alexandria); [Port of
  Baltimore](https://en.wikipedia.org/wiki/Port_of_Baltimore); [Port of
  Gladstone](https://en.wikipedia.org/wiki/Port_of_Gladstone); [Port of
  Guangzhou](https://en.wikipedia.org/wiki/Port_of_Guangzhou); [Port of
  Lianyungang](https://en.wikipedia.org/wiki/Port_of_Lianyungang); [Port of
  Manzanillo](https://en.wikipedia.org/wiki/Port_of_Manzanillo); [Port of
  Mobile](https://en.wikipedia.org/wiki/Port_of_Mobile); [Port of
  Newcastle](https://en.wikipedia.org/wiki/Port_of_Newcastle); [Port of
  Ploče](https://en.wikipedia.org/wiki/Port_of_Plo%C4%8De); [Port of
  Qingdao](https://en.wikipedia.org/wiki/Port_of_Qingdao); [Port of Richards
  Bay](https://en.wikipedia.org/wiki/Port_of_Richards_Bay); [Port of
  Taman](https://en.wikipedia.org/wiki/Port_of_Taman); [Port of
  Townsville](https://en.wikipedia.org/wiki/Port_of_Townsville); [Port of
  Tubarão](https://en.wikipedia.org/wiki/Port_of_Tubar%C3%A3o); [Port Qasim](https://en.wikipedia.org/wiki/Port_Qasim);
  [Primorsk, Leningrad Oblast](https://en.wikipedia.org/wiki/Primorsk,_Leningrad_Oblast); [Puerto
  Cortés](https://en.wikipedia.org/wiki/Puerto_Cort%C3%A9s); [Puerto
  Quetzal](https://en.wikipedia.org/wiki/Puerto_Quetzal); [Rizhao](https://en.wikipedia.org/wiki/Rizhao); [Roberts Bank
  Superport](https://en.wikipedia.org/wiki/Roberts_Bank_Superport); [Saldanha
  Bay](https://en.wikipedia.org/wiki/Saldanha_Bay); [San Juan de
  Marcona](https://en.wikipedia.org/wiki/San_Juan_de_Marcona); [Santo Tomás de
  Castilla](https://en.wikipedia.org/wiki/Santo_Tom%C3%A1s_de_Castilla); [Sept-Îles,
  Quebec](https://en.wikipedia.org/wiki/Sept-%C3%8Eles,_Quebec); [Tanjung
  Bara](https://en.wikipedia.org/wiki/Tanjung_Bara); [Ust-Luga](https://en.wikipedia.org/wiki/Ust-Luga); [Visakhapatnam
  Port](https://en.wikipedia.org/wiki/Visakhapatnam_Port); [Vostochny
  Port](https://en.wikipedia.org/wiki/Vostochny_Port); [Weipa](https://en.wikipedia.org/wiki/Weipa);
  [Wilhelmshaven](https://en.wikipedia.org/wiki/Wilhelmshaven).
- Gateway ports for crude oil, refined products, LPG and LNG, and the transit ports of landlocked countries
  (`pipeline/freight/gateways/energy.py`, 64): [Adria oil pipeline](https://en.wikipedia.org/wiki/Adria_oil_pipeline);
  [Al Başrah Oil Terminal](https://en.wikipedia.org/wiki/Al_Ba%C5%9Frah_Oil_Terminal); [Angra dos
  Reis](https://en.wikipedia.org/wiki/Angra_dos_Reis); [Apapa](https://en.wikipedia.org/wiki/Apapa);
  [Baku–Tbilisi–Ceyhan pipeline](https://en.wikipedia.org/wiki/Baku%E2%80%93Tbilisi%E2%80%93Ceyhan_pipeline); [Cabinda
  (city)](https://en.wikipedia.org/wiki/Cabinda_(city)); [Caspian Pipeline
  Consortium](https://en.wikipedia.org/wiki/Caspian_Pipeline_Consortium);
  [Ceyhan](https://en.wikipedia.org/wiki/Ceyhan); [Chad–Cameroon Petroleum Development and Pipeline
  Project](https://en.wikipedia.org/wiki/Chad%E2%80%93Cameroon_Petroleum_Development_and_Pipeline_Project);
  [Coveñas](https://en.wikipedia.org/wiki/Cove%C3%B1as); [Das Island](https://en.wikipedia.org/wiki/Das_Island); [Dos
  Bocas, Tabasco](https://en.wikipedia.org/wiki/Dos_Bocas,_Tabasco); [Enterprise
  Products](https://en.wikipedia.org/wiki/Enterprise_Products); [Fawley
  Refinery](https://en.wikipedia.org/wiki/Fawley_Refinery); [Grangemouth
  Refinery](https://en.wikipedia.org/wiki/Grangemouth_Refinery); [Greater Nile Oil
  Pipeline](https://en.wikipedia.org/wiki/Greater_Nile_Oil_Pipeline); [Halul
  Island](https://en.wikipedia.org/wiki/Halul_Island); [Irving Oil
  Refinery](https://en.wikipedia.org/wiki/Irving_Oil_Refinery); [Jamnagar
  Refinery](https://en.wikipedia.org/wiki/Jamnagar_Refinery); [Kilindini
  Harbour](https://en.wikipedia.org/wiki/Kilindini_Harbour); [Kralendijk](https://en.wikipedia.org/wiki/Kralendijk);
  [Kurnell Refinery](https://en.wikipedia.org/wiki/Kurnell_Refinery); [List of LNG
  terminals](https://en.wikipedia.org/wiki/List_of_LNG_terminals); [List of oil
  refineries](https://en.wikipedia.org/wiki/List_of_oil_refineries); [Mina Al
  Fahal](https://en.wikipedia.org/wiki/Mina_Al_Fahal); [Naftoport](https://en.wikipedia.org/wiki/Naftoport); [Nueva
  Palmira](https://en.wikipedia.org/wiki/Nueva_Palmira); [Paradip Port](https://en.wikipedia.org/wiki/Paradip_Port);
  [Pengerang](https://en.wikipedia.org/wiki/Pengerang); [Petroleum industry in
  Nigeria](https://en.wikipedia.org/wiki/Petroleum_industry_in_Nigeria); [Port of
  Beira](https://en.wikipedia.org/wiki/Port_of_Beira); [Port of Chiba](https://en.wikipedia.org/wiki/Port_of_Chiba);
  [Port of Constanța](https://en.wikipedia.org/wiki/Port_of_Constan%C8%9Ba); [Port of Corpus
  Christi](https://en.wikipedia.org/wiki/Port_of_Corpus_Christi); [Port of Dar es
  Salaam](https://en.wikipedia.org/wiki/Port_of_Dar_es_Salaam); [Port of
  Djibouti](https://en.wikipedia.org/wiki/Port_of_Djibouti); [Port of
  Fujairah](https://en.wikipedia.org/wiki/Port_of_Fujairah); [Port of
  Hamburg](https://en.wikipedia.org/wiki/Port_of_Hamburg); [Port of
  Kolkata](https://en.wikipedia.org/wiki/Port_of_Kolkata); [Port of Koper](https://en.wikipedia.org/wiki/Port_of_Koper);
  [Port of Le Havre](https://en.wikipedia.org/wiki/Port_of_Le_Havre); [Port of
  Melbourne](https://en.wikipedia.org/wiki/Port_of_Melbourne); [Port of
  Mersin](https://en.wikipedia.org/wiki/Port_of_Mersin); [Port of
  Nakhodka](https://en.wikipedia.org/wiki/Port_of_Nakhodka); [Port of
  Ningbo-Zhoushan](https://en.wikipedia.org/wiki/Port_of_Ningbo-Zhoushan); [Port of
  Ploče](https://en.wikipedia.org/wiki/Port_of_Plo%C4%8De); [Port of
  Primorsk](https://en.wikipedia.org/wiki/Port_of_Primorsk); [Port of
  Singapore](https://en.wikipedia.org/wiki/Port_of_Singapore); [Port of Tanjung
  Priok](https://en.wikipedia.org/wiki/Port_of_Tanjung_Priok); [Puerto
  José](https://en.wikipedia.org/wiki/Puerto_Jos%C3%A9); [Ras Lanuf](https://en.wikipedia.org/wiki/Ras_Lanuf); [Ras
  Tanura](https://en.wikipedia.org/wiki/Ras_Tanura); [Rotterdam](https://en.wikipedia.org/wiki/Rotterdam);
  [Ruwais](https://en.wikipedia.org/wiki/Ruwais); [Sullom Voe
  Terminal](https://en.wikipedia.org/wiki/Sullom_Voe_Terminal); [Trans-Panama
  Pipeline](https://en.wikipedia.org/wiki/Trans-Panama_Pipeline); [Transalpine
  Pipeline](https://en.wikipedia.org/wiki/Transalpine_Pipeline); [Transport in Burkina
  Faso](https://en.wikipedia.org/wiki/Transport_in_Burkina_Faso); [Transport in
  Mali](https://en.wikipedia.org/wiki/Transport_in_Mali); [Transport in
  Niger](https://en.wikipedia.org/wiki/Transport_in_Niger); [Vadinar](https://en.wikipedia.org/wiki/Vadinar); [Walvis
  Bay](https://en.wikipedia.org/wiki/Walvis_Bay); [Wilhelmshaven](https://en.wikipedia.org/wiki/Wilhelmshaven);
  [Yanbu](https://en.wikipedia.org/wiki/Yanbu).
- Draught limits of straits and laden draughts of vessel classes (the draught rule) (`pipeline/freight/vessel_rules.py`,
  7): [Capesize](https://en.wikipedia.org/wiki/Capesize); [Handysize](https://en.wikipedia.org/wiki/Handysize);
  [Malaccamax](https://en.wikipedia.org/wiki/Malaccamax); [Singapore
  Strait](https://en.wikipedia.org/wiki/Singapore_Strait); [Sunda Strait](https://en.wikipedia.org/wiki/Sunda_Strait);
  [Torres Strait](https://en.wikipedia.org/wiki/Torres_Strait); [Valemax](https://en.wikipedia.org/wiki/Valemax).
- Sea, transit, mixed and land rules (sea neighbours, sea outlets, overland blocs, LNG terminals)
  (`pipeline/freight/modes.py`, 12): [Baku–Tbilisi–Ceyhan
  pipeline](https://en.wikipedia.org/wiki/Baku%E2%80%93Tbilisi%E2%80%93Ceyhan_pipeline);
  [Belaruskali](https://en.wikipedia.org/wiki/Belaruskali); [Caspian Pipeline
  Consortium](https://en.wikipedia.org/wiki/Caspian_Pipeline_Consortium); [China–India
  border](https://en.wikipedia.org/wiki/China%E2%80%93India_border); [Eastern Siberia–Pacific Ocean oil
  pipeline](https://en.wikipedia.org/wiki/Eastern_Siberia%E2%80%93Pacific_Ocean_oil_pipeline); [India–Bangladesh
  Friendship Pipeline](https://en.wikipedia.org/wiki/India%E2%80%93Bangladesh_Friendship_Pipeline); [List of LNG
  terminals](https://en.wikipedia.org/wiki/List_of_LNG_terminals); [Paraná–Paraguay
  Waterway](https://en.wikipedia.org/wiki/Paran%C3%A1%E2%80%93Paraguay_Waterway); [Russian
  gauge](https://en.wikipedia.org/wiki/Russian_gauge); [Sasol](https://en.wikipedia.org/wiki/Sasol); [TAZARA
  Railway](https://en.wikipedia.org/wiki/TAZARA_Railway); [Trans Mountain
  pipeline](https://en.wikipedia.org/wiki/Trans_Mountain_pipeline).
- Passages closed to the routing (Kanmon Strait) (`pipeline/freight/routing.py`, 1):
  [関門海峡](https://ja.wikipedia.org/wiki/%E9%96%A2%E9%96%80%E6%B5%B7%E5%B3%A1) (Japanese Wikipedia).
- River legs of the ports up a river that the sea network does not follow (Rouen, Bremen)
  (`pipeline/freight/river_legs.py`, 11): [Convent, Louisiana](https://en.wikipedia.org/wiki/Convent,_Louisiana);
  [Gramercy, Louisiana](https://en.wikipedia.org/wiki/Gramercy,_Louisiana);
  [Ofotfjord](https://en.wikipedia.org/wiki/Ofotfjord); [Port Kavkaz](https://en.wikipedia.org/wiki/Port_Kavkaz);
  [Saguenay River](https://en.wikipedia.org/wiki/Saguenay_River);
  [Sunndalsfjorden](https://en.wikipedia.org/wiki/Sunndalsfjorden); [Weser](https://en.wikipedia.org/wiki/Weser);
  [Ciudad Guayana](https://es.wikipedia.org/wiki/Ciudad_Guayana) (Spanish Wikipedia); [Port de
  Rouen](https://fr.wikipedia.org/wiki/Port_de_Rouen) (French Wikipedia); [Puerto
  Ordaz](https://es.wikipedia.org/wiki/Puerto_Ordaz) (Spanish Wikipedia); [Rio
  Trombetas](https://pt.wikipedia.org/wiki/Rio_Trombetas) (Portuguese Wikipedia).
<!-- wikipedia-articles:end -->

## Points taken from OpenStreetMap: ODbL 1.0

<!-- osm-points:start -->
The coordinates of 214 assets of the infrastructure layer were looked up in OpenStreetMap (through its Nominatim search)
  and the note of each feature says so: in `data/infrastructure/`, in `fields.geojson`, Ku-Maloob-Zaap,
  North coast oil fields and South Pars; in `lng.geojson`, Alexandroupolis FSRU, Altamira FLNG, Altamira LNG Terminal,
  Bahia Blanca GasPort, Canaport LNG, Cartagena LNG Terminal, Chita LNG Terminal, Damietta LNG, Donggi-Senoro LNG,
  Energia Costa Azul LNG, Engro Port Qasim terminal, Escobar LNG, FGEN Batangas LNG, GNL Quintero, Guanabara Bay LNG,
  Higashi-Ohgishima LNG Terminal, Jurong Island LNG Terminal, Kochi LNG Terminal, Krk LNG Terminal,
  Map Ta Phut LNG Terminal 1, Mundra LNG Terminal, Ningbo LNG Terminal, Nusantara Regas Satu FSRU, OLT Toscana,
  Panigaglia LNG Terminal, Pecem LNG Terminal, Portovaya LNG, Port Qasim GasPort, Qingdao LNG Terminal,
  Revithoussa LNG Terminal, Rovigo LNG Terminal, Sergipe LNG and Zhuhai LNG Terminal; in `mines.geojson`, Abu Tartur,
  Ahafo, Aktogay, Allan, Almalyk mines, Al Jalamid, Ambatovy, Anning phosphate mines, Antapaccay, Batu Hijau, Bayóvar,
  Belle Plaine, Blackwater, Bloom Lake, Boddington-Worsley bauxite mine, Boké bauxite mine, Borneo Indobara, Bozshakol,
  Buenavista del Cobre, Cadia Valley, Canadian Malartic, Cannington, Castellanos, Cory, Dead Sea Works, Dexing,
  Dugald River, Débélé, Elkview, Erdenet, Esterhazy, Fording River, Fresnillo mine, Gejiu, Gol Gohar mines, Huize,
  Hunter Valley Operations, Husab, Inhulets mine, Jinchuan nickel-copper mine, Jordan Phosphate Mines, K+S potash mines,
  KATCO, Kaltim Prima Coal, Karatau, Ketapang bauxite mines, Khibiny apatite mines, Kideco, Langer Heinrich, Lanigan,
  Las Bambas, La Loma, Lebedinsky, Lovozero rare-earth mines, Majdanpek, McArthur River, Minas-Rio, Moanda, Moatize,
  Moa Nickel, Mogalakwena, Mont-Wright and Fire Lake, Moolarben, Mount Isa mines, Mount Marion, Mount Tom Price,
  Murrin Murrin, Nsuta-Wassaw, PT Timah mines, Pannawonica, Paragominas, Peñasquito, Pitinga, Poltava GOK,
  Porto Trombetas, Qarhan salt lake, Rampura Agucha, Ramu NiCo, Renison Bell, Rio Tuba, Roan Tailings Retreatment,
  Rössing, SOMAIR, Salar del Hombre Muerto, Salar de Olaroz, Salobo, Sangaredi, Sicomines, Sorowako mine, Tabang mine,
  Taganito mine, Tianshan Uranium, Toquepala, Tshipi Borwa, Vale Ontario operations, Vanscoy, Voisey's Bay, Weda Bay,
  West Angelas, Wodgina, Yanacocha and Yichun lithium mines; in `pipelines.geojson`, Enbridge Mainline and
  Goreh-Jask crude oil pipeline; in `ports.geojson`, CPC terminal, Caofeidian, Djeno oil terminal, Dongying, Es Sider,
  Forcados terminal, Halul Island, Lavera, Majishan, Mamonal, Mina al-Fahal, Pozos Colorados, Qua Iboe terminal,
  Roberts Bank, San Lorenzo, Seria, Skikda, Tubay, Vadinar, Valdez Marine Terminal and Westridge Marine Terminal; in
  `refineries.geojson`, Balikpapan, Baton Rouge, Chiba, Cienfuegos, Daesan, Deer Park, Fawley, Havana, Isfahan,
  Mizushima, Negishi, Yokohama, Olmeca, Pascagoula, Pengerang, Persian Gulf Star, Priolo, Rotterdam, SATORP, Jubail,
  STAR, Salina Cruz, Santiago de Cuba, Schwedt, Sitra, Szazhalombatta and Zhenhai; in `smelters.geojson`,
  Albras smelter, Alouette smelter, Balkhash copper smelter and refinery, Birla Copper smelter,
  Bor smelter and refinery, Caletones smelter, Chanderiya smelter, Hindalco Aditya smelter, Hydro aluminium smelters,
  Ilo smelter and refinery, Inalum Kuala Tanjung smelter, Kazzinc Ust-Kamenogorsk metallurgical complex,
  Kitimat smelter, Ma'aden Aluminium smelter, Mentok smelter, Met-Mex Peñoles refinery, NALCO Angul smelter,
  Port Pirie smelter, Punta Gorda nickel plant, Ridder zinc refinery, Sayanogorsk aluminium smelter, Sorowako smelter,
  Tomago smelter, Tongling smelter and refinery, Trail smelter and refinery and Vedanta Jharsuguda smelter; in
  `storage.geojson`, Cushing and Mont Belvieu. Only a single point per asset is taken; no other OpenStreetMap data is
  used.
<!-- osm-points:end -->

Credit: **© OpenStreetMap contributors**. The data is available under the Open Database License 1.0
(<https://www.openstreetmap.org/copyright>). Source id `openstreetmap` in `data/sources.json`.

## Third-party datasets

Each dataset keeps the licence of its source. The credits the sources ask for:

- **CEPII BACI**: Etalab Open Licence 2.0. Gaulier, G. and Zignago, S. (2010) BACI: International Trade Database at
  the Product-Level. The 1994-2007 Version. CEPII Working Paper N°2010-23. The atlas filters and cleans the data
  (METHODOLOGY.md, section 1); it does not republish the database.
- **Eurostat Comext** (dataset DS-045409, "EU trade since 1988 by HS2-4-6 and CN8", customised by reporter, product and partner): the monthly imports
  of the member states of the European Union, and of the Union as a bloc, by country of origin, in net mass and all modes of transport, as those
  reporters declared them; the atlas shows them beside the yearly CEPII BACI flows and never adds them to those. Eurostat's copyright notice
  (<https://ec.europa.eu/eurostat/web/main/help/copyright-notice>, read 1 December 2026) says: "Reuse of statistical data, metadata, publications, and
  other dissemination tools published on this website for commercial or non-commercial purposes is authorised provided the source is acknowledged."
  and "When reuse involves translations of publications or modifications to the data or text, this must be stated clearly to the end user of the
  information. A disclaimer regarding the non-responsibility of Eurostat shall be included." The atlas converts the unit and sums months and codes.
  The figures of the atlas are converted from hundreds of kilograms to thousands of tonnes and summed over months by the atlas. Eurostat is not
  responsible for the figures as converted and summed by the atlas. For a customised version of a dataset the page gives the citation form "Source:
  [Eurostat dataset datacode link], [access date]": the pages of the atlas cite the address of the dataset's metadata page (source id
  `eurostat-comext`; the dataset's own page could not be read) and the date the cache was read. Eurostat's metadata page says of the monthly news
  release on international trade in goods, not of the dataset, that it is published "around 46 days after the reference month"; the atlas's reading of
  the dataset on 2 December 2026 held September 2026 as its latest month (August 2026 for some codes) and gave 13 November 2026 as the dataset's own
  update date. The repository keeps Eurostat's answers by month, reporter, product code and partner as received, in hundreds of kilograms, as the
  working file of the monthly reading (a description file beside it names the source), with the source acknowledged, and the lane files that the
  pages read (the atlas's own sums in thousands of tonnes). The working file leaves out the aggregates of Eurostat's partner dimension and the partners
  the atlas cannot name, and keeps every row of the others. The site offers no download, CSV or static page of these
  answers. The working file is `pipeline/cache/monthly_comext.csv.gz`, the lane files are under `data/freight/lanes-monthly`. The source is written beside the file, in the field `source` of
  `pipeline/cache/monthly_comext_meta.json`, in the form the notice gives, and the
  dates of access are in the field `read` of the same file. The owner decided on 3 December 2026 that the repository keeps Eurostat's answers as
  received, with the source acknowledged. The same page excludes from commercial reuse "Data for countries other than" the member states of the
  European Union and of the European Free Trade Association and the acceding and candidate countries, and adds: "Examples are data for the United
  States of America, Japan or China." The series here are declarations of EU member states in which a non-European country is only the partner: the
  atlas reads that exception as concerning those countries' own statistics. The page also says, for the Combined Nomenclature of 8 digits, that "it is
  not allowed to sell export/import declared by Austria (concerning the above named commodity classifications)": the atlas reads six-digit codes and
  sells nothing. That the page's exceptions do not concern these series (the data of other countries, because a non-European country is only the
  partner in these declarations of member states; Austria's data at the eight digits of the Combined Nomenclature, because the atlas reads six-digit
  codes and sells nothing) is the atlas's own reading of the notice, not Eurostat's. Whether a table by partner as a whole may be offered as a file is
  not settled by the page. Terms to be confirmed. The reading of the exceptions is a choice made without the owner, listed in PROGRESS.md.
- **Natural Earth** (basemap, country names, and the names of oceans, seas, bays and gulfs): the countries 1:50m and the
  marine areas 1:50m (version 5.1.0, used for the names and positions of oceans, seas, bays and gulfs on the map). Its terms of use
  (<https://www.naturalearthdata.com/about/terms-of-use/>, read 25 November 2026) say: "All versions of Natural Earth raster + vector map data
  found on this website are in the public domain. You may use the maps in any manner, including modifying the content and design, electronic
  dissemination, and offset printing." and "No permission is needed to use Natural Earth. Crediting the authors is unnecessary." "Made with
  Natural Earth" is shown as a courtesy. The same page (<https://www.naturalearthdata.com/about/terms-of-use/>, read 25 November 2026) also
  reproduces four third-party releases, each licensed to Natural Earth "for the sole purpose of creating a world base map": the page names a
  theme for three of them (rivers and lakes of Europe, roads of North America, time zones) and none for the first, "The authors used data from
  The Washington Post, here is their release:". On the same page (<https://www.naturalearthdata.com/about/terms-of-use/>, read 25 November
  2026): "The authors’ used name data for more than 20 languages from Wikidata which is under a CC0 (public domain) license."; the names of the
  seas, bays and gulfs take the `name_en` attribute of the marine areas file (the oceans take `name`), and the page does not say which attributes
  these name data fill. The footer of the page (<https://www.naturalearthdata.com/about/terms-of-use/>, read 25 November 2026), after its
  copyright line "© 2009 - 2026. Natural Earth.", reads "All rights reserved."; the page says of its downloads (<https://www.naturalearthdata.com/about/terms-of-use/>,
  read 25 November 2026): "Our data downloads are generously hosted by Amazon Web Services since 2021 and previously Florida State
  University." The atlas's copy of the marine areas zip was fetched from naciscdn.org, an address that the page does not name. The README of the marine areas zip (offered at
  <https://www.naturalearthdata.com/downloads/50m-physical-vectors/>, read 25 November 2026) says: "The boundaries of physical regions should be
  taken with a grain of salt." The country shapes are the default view of version 5.1.1; what that means for the map is in METHODOLOGY.md,
  "The map: boundaries and territories".
- **Place-name font** (the lettering of the names on the map): Inter Medium, SIL Open Font License 1.1, from the Debian package `fonts-inter`
  4.0+ds-1 (file `Inter-Medium.otf`, version "Version 4.000;git-a52131595", read with the `fontkit` library). The font file's own copyright line is
  "Copyright 2016 The Inter Project Authors", and its licence string is "This Font Software is licensed under the SIL Open Font License, Version 1.1.
  This license is available with a FAQ at: http://scripts.sil.org/OFL"; it declares no Reserved Font Name and carries the line "Inter UI and Inter is a
  trademark of rsms." The file `web/public/glyphs/inter-medium/0-255.pbf` is a Modified Version of it (a change of format: 24 px signed-distance
  bitmaps of the characters the map writes; the outlines are unchanged) and carries the licence text next to it, in
  `web/public/glyphs/inter-medium/LICENSE.txt`. The font software stays entirely under the SIL Open Font License (`THIRD-PARTY-NOTICES.md` has the text);
  the repository's MIT licence does not apply to it. The interface itself is set in Inter Tight, with Source Serif 4 for titles and figures (see `THIRD-PARTY-NOTICES.md`).
- **World Bank Pink Sheet**, **FAOSTAT**: CC BY 4.0. FAOSTAT is also subject to the FAO statistical database terms of
  use (no endorsement by FAO, no promotion of a commercial product).
- **U.S. Energy Information Administration, USGS, USDA**: U.S. Government publications, public domain; EIA asks for an
  acknowledgment that carries the publication date: its "Copyrights and Reuse" page (https://www.eia.gov/about/copyrights_reuse.php,
  read 25 November 2026) says "you should use an acknowledgment, which includes the publication date, such as: "Source: U.S. Energy
  Information Administration (Oct 2008)."" The same page says that "U.S. government publications are in the public domain
  and are not subject to copyright protection": sentences of the EIA's pages stand on the passage and vessel pages nearly
  as worded, each with its page named and linked.
  The USGS states, on its page https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits
  (read 25 November 2026): "USGS-authored or produced data and information are considered to be in the U.S. Public Domain."; the same page asks that
  "proper credit be given" and says that some material on the USGS sites is not in the public domain. The date is shown on the dated source lines of the pages and, for the sources updated on a
  schedule, as "Data to" and "Last successful update" in the About window. The EIA material used includes the International
  Energy Data, the country analysis briefs (refinery towns and ports of entry of the gateway tables, the Saudi coast
  rule), the company-level crude and products imports, the refinery capacity report and the natural gas data, and the
  quarterly oil flows through eight passages (the Strait of Hormuz, the Suez Canal and SUMED pipeline, the Bab el-Mandeb, the Cape of Good Hope, the Strait of Malacca, the Danish Straits,
  the Turkish Straits (Dardanelles) and the Panama Canal: Table 2, in million barrels a day) and the quarterly LNG flows through seven of them (Tables 3 to 5 and 7 to 10, in billion cubic
  feet a day), for the latest quarter of the "Global Energy Security Data" (3Q26) and the same quarter a year earlier (3Q25) in the oil rows of the Strait of Malacca, the Danish Straits,
  the Turkish Straits and the Panama Canal and in every LNG row; the oil rows of the Strait of Hormuz, the Suez Canal and SUMED pipeline, the Bab el-Mandeb and the Cape of Good Hope are those of 3Q26 and 2Q26, and of 4Q25 for Hormuz
  (the supplement of 16 November 2026 to the
  Short-Term Energy Outlook, https://www.eia.gov/outlooks/steo/report/energysecurity/article.php, read 25 November 2026). That table's
  source line names Vortexa tanker tracking and Panama Canal Authority data as the inputs of the EIA's own analysis: the atlas
  publishes the EIA's quarterly totals through a passage, not vessel positions, and the totals are not covered by this line either:
  no page read says whether EIA's analysis of those inputs may be redistributed, so no download of them is offered (terms to be
  confirmed; the pages read, with their quotations, are in the registry entry `eia-steo-security` and in DATA_SOURCES.md). The country analysis
  brief of Iran (last updated 10 October 2024) gives EIA's estimates of Iran's crude oil and condensate exports, of their share to China (on tanker tracking
  data) and of its oil exports in 2024 (from Vortexa data): they are quoted singly, with their date, in a warning of the crude oil page, and no page read says
  whether such estimates may be redistributed in a table or a file, so the atlas offers none (terms to be confirmed; registry entry `eia-cab`).
  The EIA's daily spot prices (Brent, WTI, Henry Hub and the nine other series of the price drawer) are not covered by this line:
  the EIA's pages give Refinitiv, an LSEG business, as their source, and no page read says whether they may be redistributed. The
  twelve series are published in full in `data/prices/*-d.json`, which the charts read. They are shown with the credit "EIA (source:
  Refinitiv)" on the commodity pages, the price drawer and the price board, and as a few figures of the weekly digest and its feed.
  No button offers a CSV file or a copy of them, and no text of the atlas calls them public domain. The owner decided on 25 November
  2026 to keep the first eight, saying where they come from; the four read since (US Gulf Coast gasoline and ultra-low sulphur diesel, Los Angeles
  reformulated RBOB gasoline and CARB diesel) carry the same credit and the same reservation, a choice made without the owner, listed in PROGRESS.md. Terms to be confirmed; the pages read, with their quotations, are in the registry
  entry `eia-spot` and in DATA_SOURCES.md. The atlas now reads the twelve series through the EIA's programmatic interface (api.eia.gov), with a key that the owner
  registered. The EIA's API Terms of Service Agreement, read by the owner in a browser on 22 December 2026, asks of a service that uses the interface that it name
  the EIA as the source of what it shows, that it not use the EIA's names to suggest that the EIA endorses or approves it, that it not use the EIA's logo, and
  that it not change the content or misrepresent it while still naming the EIA as the source; it says that the use may be subject to limits, and gives no figure.
  The atlas names the EIA wherever it shows these series, uses no logo of the EIA, keeps the EIA's values as it read them, and asks the interface two requests a
  run (one more for each after a server fault or no answer), twice a week. What it computes from the series is its own arithmetic, not a figure of the EIA
  (METHODOLOGY.md lists what). The atlas is not endorsed or approved by the EIA. The agreement names neither Refinitiv nor these prices, so the reservation above
  stands; its sentences are quoted in the registry entry `eia-spot`.
- **Queensland Government** (the Metallurgical coal page, and the coal blocks of both coal pages): the dataset "Quarterly coal reports", workbook "Quarterly Coal Sales" (exports by country and
  by port), CC BY 4.0. Credit as the workbook gives it: "Source: Department of Natural Resources and Mines, Manufacturing and Regional and Rural
  Development (NRMMRRD)". The workbook reads "Data through to 30 June 2026" and "Current as at October 2026", and says that the data may be revised and
  that "Derived conclusions and analysis generated from this data are not to be considered attributable to the Department": the figures of the page are the
  atlas's sums of its quarters. The workbook is downloaded by hand (the site refuses scripts) and is not refreshed by the scheduled updates. The blocks "Thermal and
  metallurgical coal by pair" and "Coal exported by port" of both coal pages print its destinations and ports of loading, thermal and metallurgical coal side by side, with the same
  credit and disclaimer, as a group of their own that is not added to the groups of the other sources.
- **EIA coal exports** (the Metallurgical coal page, and the coal blocks of both coal pages): the bulk file COAL.zip (exports by rank, destination and customs district; underlying source: U.S.
  Census Bureau, Monthly Report EM 545), public domain. "Source: U.S. Energy Information Administration", file dated 1 October 2026.
  The same file gives the series COAL.EXPORT_PRICE.MET-TOT-TOT.A, which the EIA titles an export price of metallurgical coal and which the price drawer shows as the
  annual export unit value, not as a market price. The lane pages and the United States country page also sum the same file's exports of coal of both ranks
  (metallurgical and steam) by customs district and destination into shares of the atlas's own, beside the lane's gateway port; no row of the file is published.
  The blocks "Thermal and metallurgical coal by pair" and "Coal exported by port" of both coal pages print the
  same file's steam coal and coal of rank metallurgical by destination and by customs district, in a group of their own that is not added to the groups of the other sources.
- **Department of Industry, Science and Resources, Commonwealth of Australia** (the LNG page, and the coal blocks of both coal pages): table 41 of the historical data workbook of the Resources and Energy
  Quarterly, December 2025, CC BY 4.0 as the About sheet of the workbook states. Credit as the department asks: "Department of Industry, Science, and
  Resources, Commonwealth of Australia Resources and Energy Quarterly, December 2025." The workbook is downloaded by hand (the site refuses scripts) and is not
  refreshed by the scheduled updates. The coal blocks print the same table's rows "Metallurgical coal" and "Thermal coal" (a total and five principal markets for each, in
  Mt, calendar year) with its own source line, which names the Australian Bureau of Statistics and the International Trade Centre for the years before 2022; the coal
  rows carry no footnote letter, and the atlas does not call them estimates.
- **UN Comtrade** (the tin page, and the flow of tin ores from Myanmar to China): China's imports of tin ores and concentrates (HS 260900), read from
  the public preview of the service. Credit: "Source: UN Comtrade." UN Comtrade's page on re-dissemination says that permission is not required for
  the publication of limited amounts of its data in a few tables, graphs and visualisations; the atlas prints a few figures with that credit, keeps them in
  a small tracked file (for each year read, China's declared total and the figures of Myanmar and of the five largest origins as UN Comtrade gives them)
  and publishes none of the answers as a file. UN Comtrade's licence agreement and the United Nations' general terms of use, read on 3 December 2026, permit no publication; the
  atlas relies on the policy page named here, and the full statement is in the registry entry `comtrade-monthly` and in the entry below.
- **UN Comtrade, yearly declarations of importers and exporters** (the warnings on eight cargoes of Morocco in 2024, imports of sulphur and ammonia, exports of DAP, MAP, superphosphates, phosphoric
  acid, two-nutrient fertilisers and sugar: the pages of sulphur, of urea and nitrogen, of phosphate, of NPK fertilisers and of sugar, of Morocco, of its partners, of the lanes between them, and the
  Route finder; and, on the pages of passages and routes and in the alert banners, a share with these cargoes counted once, a calculation of the atlas): read by hand on 30 December 2026 with the key of a free account. Credit:
  "Source: UN Comtrade.". The atlas relies on the policy page named in the entry above. It prints, in sentences, what the two sides declare for about 150 pairs of these eight cargoes of one
  country, with the totals of these cargoes and of all its goods, and one small table on the page of that country, and offers no download of them; the static pages and the CSV files leave them out. The repository keeps the atlas's sums, one row for each cargo that check K15 compares, the
  partners of the eight cargoes and the total of all goods (`pipeline/cache/comtrade_mirror.json`), with the findings of the check in `pipeline/cache/trade_checks.json`, and no answer of the service.
- **Office des Changes and OCP S.A.** (the same warnings, on the pages of these cargoes, sugar apart, of Morocco and of its lanes): figures of the annual report "Commerce extérieur du Maroc 2025" of the Office des Changes, Morocco's exchange office
  (https://www.oc.gov.ma/sites/default/files/2026-10/Rapport%20Annuel%20Commerce%20Ext%C3%A9rieur%202025_0.pdf), and of the "Document de référence relatif à l'exercice 2025" of OCP S.A.
  (https://www.ammc.ma/sites/default/files/DR_OCP_007_2026_1.pdf), both read on 30 December 2026. No terms of reuse were found in either (terms to be confirmed). The atlas quotes a few figures in
  sentences that name each publication, with its link in the list of sources; it copies no table and no text of either on a page, and the static pages and the CSV files leave these sentences out. The
  repository keeps the figures quoted, and Morocco's total of imports, each with its page, its table and its cell, and the sentence of OCP S.A. that gives the sulphur (`pipeline/cache/morocco_statements.json`).
- **US Census Bureau, port file of the imports** (the lane pages of the trade into the United States, its country page and the Route finder): the imports by port of unlading and
  six-digit commodity code (PORTHS6MM, December 2024, https://www.census.gov/foreign-trade/data/PORTHS6MM.html, read 30 December 2026), with the Bureau's list of
  customs districts and ports (Schedule D). The atlas sums the vessel shipping weight by cargo, country of origin and customs port into a small tracked
  cache (`pipeline/cache/us_port_imports.csv.gz`), shows the shares of the customs districts and ends each lane, and each smaller trade by sea of which the file holds
  enough, at the port that received the most in the first of them, or in each of the first two when none has half (the Route finder names the first alone for a smaller trade), as estimates of its own made from the data under the Public-Use Statement quoted in the next
  entry, which asks that the Census Bureau be cited as the source of the original data. No row of the file is published, none is offered for download, and no
  value in dollars and no container weight is kept. Not endorsed or certified by the Census Bureau.
- **US Census Bureau** (the LPG page, the Crude oil page and the United States country page): the USA Trade Online export detail file (EXDB, December 2024), for the quantity and the vessel shipping weight of LPG
  exports to Mexico, Canada and three Asian buyers, and, for crude petroleum (HS 2709), the quantity in barrels by customs district in 2024. The Census Bureau's Public-Use Statement (https://www.census.gov/about/policies/citation.html, page last revised
  24 February 2026) says that "Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the
  original data only." The site publishes no row of the file and offers none for download: it prints an estimate of its own made from the data, citing the Census Bureau as the source of the original data, and a few totals of the file by product, country and customs district (for LPG the quantity and the weight by vessel; for crude petroleum the quantity in barrels, in all and by district, of which the Crude oil page and the United States country page print the shares of the three largest districts and the total), each credited to the Census Bureau, and the repository keeps a small cache of those totals; the pages
  read state no copyright and no public domain. The figures derived from it are the atlas's and are not endorsed or certified by the Census Bureau. EIA's exports by destination (propane and butanes, public domain) give the volumes of the years before. The lane pages and the United States country page use the same file for a second purpose: for corn, soybeans, wheat, sorghum, soybean meal, rice, cotton, ferrous scrap, refined products and LPG, the atlas sums the vessel shipping weight of the file's December 2024 records by group, destination country and customs district into a small tracked cache (the containerised vessel weight is a part of the vessel weight and is never added) and shows the shares beside the lane's gateway port, as estimates of its own made from the data under the Public-Use Statement quoted above, which asks that the Census Bureau be cited as the source of the original data only. No row of the file is published, none is offered for download, and no value in dollars is kept. The same shares of the crude oil quantity by district (all destinations) are printed on the lane pages of United States crude oil and in the Freight block of the United States country page.
- **US Census Bureau, monthly export files** (USA Trade Online, EXDB, one ZIP for each month): the domestic exports of the United States (goods of
  foreign origin that leave again are left out) by country of destination, in net mass (the codes whose unit is the kilogram or the tonne), summed by
  the atlas by group, country and month and shown beside the yearly CEPII BACI flows, never added to them. The Bureau's page "Citing our Data, Tools,
  Technical Documents and Research" (https://www.census.gov/about/policies/citation.html, page last revised 24 February 2026, read 1 December 2026)
  says: "Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of
  the original data only. Conclusions drawn from any analysis of these data are the sole responsibility of the performing party." Its open government
  page (https://www.census.gov/about/policies/open-gov.html, page last revised 8 July 2026, read 1 December 2026) says: "The U.S. Census Bureau
  publishes its data as open data, meaning it is freely available for use and re-use by the public. This includes data on a variety of topics, such as
  population, housing, and economic activity." Its data products page (https://www.census.gov/foreign-trade/data/dataproducts.html, read 2 December
  2026) says: "All international trade data products previously available via subscription are now available to the public at no cost and accessible
  on our site." No page of the foreign-trade section that was read names a licence for the trade files, and the Bureau's question-and-answer site
  could not be reached, so the terms are not settled: the registry entry `census-trade-monthly` says so and reads the statement as concerning the
  estimates a user makes from the data. The atlas cites the Census Bureau as the source of the original data only, and says that the sums and the
  conversion of tonnes to kilograms are its own. The values are served to draw the charts and no download of them is offered. The cache that the
  repository keeps holds the atlas's own sums of the Bureau's files and no record of them: kilograms by group, country and month, and by group and
  country for the base year (from the file of December); for crude oil, liquefied natural gas and liquefied petroleum gas, which the Bureau gives in
  barrels and cubic metres, the quantity in the file's own unit by group, ten-digit code, country and month, with the weight and quantity of the
  vessel rows by code in the meta of each file; the atlas adds the records over the customs districts, and no value in dollars is kept. For tests the
  repository also keeps a fixture of twenty synthetic rows of the layout of the file, with made-up codes, countries and quantities, none of them a row
  of a file of the Bureau, and a further fixture of 156 records of two ten-digit codes cut from the file of September 2026, with the Bureau's layout file,
  a cut of its concordance file and its country file (the Bureau's own records with every field of the file, the values in dollars among them, kept for tests only; the terms for republishing records of the trade files are not settled,
  as said above: a choice made without the owner, listed in PROGRESS.md). The monthly import files (IMDB, one ZIP for each month) are read the same
  way and on the same terms: the imports of the United States by country of origin, summed by the atlas into the same cache, with the same citation
  and the same limits, and a second fixture of synthetic rows, of the layout of the import file, with made-up codes, countries and quantities, none of
  them a row of a file of the Bureau. Not endorsed or certified by the Census Bureau. This reading is a choice made without the owner, listed in
  PROGRESS.md.
- **UN Comtrade, monthly imports of India** (the API of UN Comtrade, HS, by partner, read by hand with the key of a free account): India's imports by
  country of origin, in net weight, summed by the atlas by group, month and partner and shown on the lanes that end in India and, as sums of twelve
  months, in the table of India's origins under "Latest months, as declared" on a commodity page, beside the yearly CEPII
  BACI flows, never added to them. Credit: "Source: UN Comtrade." A free UN Comtrade account is needed for a reading by hand; the key is kept outside
  the repository and written in no file. UN Comtrade's licence agreement (https://comtrade.un.org/en/license-agreement) was read on 3 December 2026 by
  a person logged in with a free account; the atlas's own requests to its page had been refused, and the page prints no date of revision. Section 5 of
  the agreement says: "Except as may otherwise be expressly permitted by applicable law, any copying, automated browsing or downloading,
  redistribution, publication, or commercial exploitation of any material contained on or otherwise made available to you on United Nations COMTRADE
  is strictly prohibited without the prior written permission of the United Nations."; the page directs requests for permission to "The Director of
  the United Nations Statistics Division". Section 11 counts the United Nations' policies on the use of UN Comtrade as part of the agreement: "This
  Usage Agreement, the standard Terms of Use for United Nations Web Sites, and any United Nations policies, including those of the United Nations
  Department of Economic and Social Affairs and United Nations Publications, relating to your operation of United Nations COMTRADE constitute the
  entire agreement and understanding between the United Nations and you with respect to the subject matter hereof, and supersede all previous written
  or oral agreements with respect to such subject matter." UN Comtrade's page "Read me first" says that the data may not be re-disseminated without
  prior written consent "subject to the clarification at Policy on use and re-dissemination", and its page on re-dissemination says for which uses
  "permission is not required" (both are quoted below). The page of UN Comtrade on the re-dissemination of data
  (https://uncomtrade.org/docs/re-dissemination-of-data/, read in full on 1 December 2026) says: "The license to distribute is not applied, and
  permission is not required for the following use cases: Publication of limited amounts of UN Comtrade data in a few tables, graphs, visualization in
  printed or digital platform, regardless for profit or not-for-profit purposes"; its page "Read me first"
  (https://uncomtrade.org/docs/read-me-first-disclaimer/) says that the data "may not be re-disseminated in any form without prior written consent of
  the United Nations Statistics Division subject to the clarification at Policy on use and re-dissemination". The United Nations' general terms of use
  (https://www.un.org/en/about-us/terms-of-use), which the agreement says apply in addition, were read on 3 December 2026 by a person, and the page
  prints no date; clause (a) says: "The United Nations grants permission to Users to visit the Site and to download and copy the information,
  documents and materials (collectively, “Materials”) from the Site for the User’s personal, non-commercial use, without any right to resell or
  redistribute them or to compile or create derivative works therefrom, subject to the terms and conditions outlined below, and also subject to more
  specific restrictions that may apply to specific Material within this Site." Neither the licence agreement nor the United Nations' general terms of
  use permits a publication; the only text read that says a use like the atlas's needs no permission is UN Comtrade's page on use and
  re-dissemination, and that this policy governs UN Comtrade's data (through section 11 of the agreement) is the atlas's reading, not UN Comtrade's.
  The atlas reads UN Comtrade's page on re-dissemination as covering a chart and a short table on a lane page, and the table of India's origins under
  "Latest months, as declared" on a commodity page, of figures that it summed itself. The atlas shows these figures
  as a free, not-for-profit visualisation credited "Source: UN Comtrade.", relying on that policy page; it has neither asked for nor received a
  written permission of the United Nations, and the owner decided on 3 December 2026 not to ask for one. The agreement names "automated browsing or
  downloading" among what needs permission: the atlas reads UN Comtrade only through the interface (the API) that UN Comtrade gives to the holders of
  a key, with the key of a free account, by hand, one request at a time, at least ten seconds apart and at most forty requests in a sitting, and no
  job is scheduled; that this use of the key's own interface is within the licence is the atlas's reading, not a statement of UN Comtrade. The licence
  agreement and the general terms of use were read by a person in a browser on 3 December 2026 (the agreement logged in with a free account); the
  atlas's own requests had been refused (the agreement's page twice, on 1 and 2 December 2026; the robots file of the United Nations' site twice on 3
  December 2026, so the atlas asked for no page of that site); UN Comtrade's pages on its subscription plans could not be read on 1 December 2026 and
  have not been read since. The repository keeps the atlas's sums by group, month and partner (for a group of one code, the net weight of that code),
  with the part of each figure that UN Comtrade marks as estimated kept apart, in a cache that a test holds under 20,000 rows; the records as received
  stay in a folder that git ignores. No file, no download, no CSV and no stream of these figures is offered. That the monthly series of the lanes are
  "limited amounts" in the sense of the policy page, and the atlas such an application, remains the atlas's own reading, which only a written answer
  of UN Comtrade would settle. Terms to be confirmed. The figures are the atlas's own sums, read on the day the page gives ("read by hand on"), and
  are not endorsed or certified by the United Nations. This reading is a choice made without the owner, listed in PROGRESS.md.
- **Wikidata** (points of a few assets): CC0 1.0, no credit required.
- **Australian Bureau of Statistics** (the article on Australian lithium exports cited on the lithium page): CC BY 4.0.
- **U.S. Bureau of Labor Statistics**: the deep-sea freight producer price index (series PCU483111483111), public domain
  with citation requested ("Public Domain: Citation Requested" on FRED's page of the series). It is fetched from the BLS
  API. Until the BLS has returned every year, the older years are the copy the atlas took earlier through the FRED API
  (the note of the series names them), which is not endorsed or certified by the Federal Reserve Bank of St. Louis.
- **Federal Reserve Bank of Dallas**: Index of global real economic activity (Kilian 2009, 2019), reproduced under the
  Bank's terms of use ("may be made without limitation as to quantity, provided it is not distributed for the purpose
  of private gain and is appropriately credited to the Bank"). The "Freight market now" page prints it with the Bank's credit, the citation the Bank's page of the index gives
  (Kilian 2009, with the correction discussed in Kilian 2019) and the Bank's own words that the index "may be viewed as a proxy for the volume of shipping in global industrial
  commodity markets" (https://www.dallasfed.org/research/igrea, read 25 November 2026), and says that it is not a freight rate.
- **Federal Reserve Bank of New York**: Federal Reserve Bank of New York, Global Supply Chain Pressure Index,
  https://www.newyorkfed.org/research/policy/gscpi. Content from the New York Fed subject to the Terms of Use at
  newyorkfed.org. The GSCPI is not an official estimate of the Federal Reserve Bank of New York, its President, the
  Federal Reserve System, or the Federal Open Market Committee.
- **International Monetary Fund** (the Primary Commodity Price System, https://data.imf.org/en/datasets/IMF.RES:PCPS; the uranium, cobalt, palladium and molybdenum prices): four monthly
  series, packed from answers of the IMF's data service fetched on 1 December 2026 (no script asks the IMF for them and no scheduled job reads it). The IMF's terms of use for
  statistical data (https://www.imf.org/en/About/Copyright-and-Terms, read on 1 December 2026) list "Primary Commodity Prices;" among the Data and say: "Users may download, extract,
  copy, create derivative works, publish, distribute, and use Data obtained from IMF Sites subject to these conditions: Distributed or reproduced Data must appear accurately with
  attribution to the IMF as the source, e.g. “Source: International Monetary Fund, Database Name, <<link to the dataset>>.”" and "If material transformation occurs, it must be
  stated explicitly along with the required source citation." The same page says: "The IMF prohibits bulk download of information by automated technology without explicit
  permission and reserves the right to terminate access to its Sites or Content.", "IMF written permission must be obtained for other uses, including: Copying or downloading IMF
  Content in any systematic way." and "For material not attributed to the IMF, users should obtain permission directly from the respective third-party copyright holder." The IMF's
  technical documentation (https://www.imf.org/-/media/files/research/commodityprices/monthly/pcps-technical-documentation.pdf, read on 1 December 2026) says "Benchmark prices are
  obtained from various sources at high frequency and converted to monthly frequency by averaging weekly or daily values." and names Argus, Refinitiv, the London Metal Exchange and
  Nuexco among the sources of its price series. The atlas gives the IMF's own form of credit, "Source: International Monetary Fund, Primary Commodity Price System (PCPS),
  https://data.imf.org/en/datasets/IMF.RES:PCPS", in full in the About window (the registry names the publisher and the dataset, and the source line of a chart names "IMF Primary Commodity Price System (PCPS)"), keeps the values as the IMF gives them and changes none (it packs them into a file), and reads the unit of cobalt as US dollars per
  tonne: the IMF's code names US dollars per pound and its description says USD/ton, the values can only be dollars per tonne, and a test of the atlas holds that reading against the
  USGS annual price of cobalt. No decision of the owner names these series, and the site offers no download of them (terms to be confirmed).
- **European Central Bank**: the euro foreign exchange reference rates (https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html,
  the file eurofxref-hist.zip), which the currency switch of the price drawer uses for the euro, the Chinese yuan, the Japanese yen, the Indian rupee, the Australian dollar and the
  Brazilian real. The ECB's copyright page (https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html, read on 1 December 2026) says: "Subject to the
  exception below, users of this website may make free use of the information obtained directly from it subject to the following conditions:", among them "When such
  information is distributed or reproduced, it must appear accurately and the ECB must be cited as the source." and "If the information is modified by the user (e.g. by seasonal
  adjustment of statistical data or calculation of growth rates) this must be stated explicitly." The atlas cites the ECB as the source, and it modifies the rates: it keeps the
  monthly average of the daily rates and, for a currency other than the euro, the quotient of two monthly averages, and it says so on each converted line. The rates page (the
  address that opens this paragraph, read on 1 December 2026) says: "The reference rates are published for information purposes only. Using the rates for transaction purposes is strongly
  discouraged." A converted price is therefore an indication and not a quotation. The repository keeps the monthly averages (`pipeline/cache/fx/ecb-monthly.json`,
  `data/price-tools/fx-monthly.json`) and no copy of the ECB's file beyond the header and 65 daily rows of it that the tests read
  (`pipeline/tests/fixtures/eurofxref_hist_excerpt.csv`), and the site offers no file of the rates.
- **Unit definitions** (the units the price drawer shows a price in: US dollars per pound, US cents per pound, per bushel, per gram, per
  megawatt hour, per tonne): each factor is the definition of a unit, written in `pipeline/common/constants.py` with its page and the day it was
  read, and from there in `data/price-tools/units.json`; no table of any of these pages is copied. NIST, Guide to the SI (SP 811), appendix B.8
  (the metric ton, the short ton, the pound, the British thermal unit IT, the kilowatt hour, the barrel and the US gallon; the page reads "Created February 1,
  2016, Updated August 18, 2025"), read on 1 December 2026; NIST's terms page, https://www.nist.gov/copyrights-disclaimers, read on 1 December
  2026, says: "With the exception of material marked as copyrighted, information presented on NIST sites are considered public information and may
  be distributed or copied. Use of appropriate byline/photo/image credits is requested." (NIST's own words: the atlas does not write that the
  pages are in the public domain). EIA, "Units and calculators explained" (42 U.S. gallons to the barrel; 3,412 Btu to the kilowatthour, which the
  atlas compares with the NIST values), read on 1 December 2026, under the terms the registry gives for the EIA's pages (entry `eia-spot`).
  USDA Economic Research Service, Agricultural Handbook 697 (June 1992), table 5, for the weight of a bushel of wheat and soybeans (60 lb), of
  maize and sorghum (56 lb) and of barley (48 lb), from the text of the handbook saved on 23 November 2026; the terms are not read: the ERS page
  "Website" (https://www.ers.usda.gov/about-ers/policies-and-standards/website, read on 1 December 2026) says "ERS follows the website policies of
  USDA. Visit USDA Policies and Links for more information.", and https://www.usda.gov/policies-and-links was not read, because
  https://www.usda.gov/robots.txt answered 403 to the research client on 1 December 2026. Wikipedia, "Bushel" (https://en.wikipedia.org/wiki/Bushel,
  read on 2 December 2026, CC BY-SA 4.0 like the other material of that site, see above) gives the same weights for wheat, soybeans, maize and barley
  and names no sorghum. Wikipedia, "International yard and pound" (https://en.wikipedia.org/wiki/International_yard_and_pound, read on 23 November
  2026 and again on 3 December 2026, under the same licence) gives the pound as exactly 0.45359237 kilogram, by the agreement signed on 1 July
  1959: the eight digits that the Units window credits to it, where NIST's page prints seven. Wikipedia, "Short ton"
  (https://en.wikipedia.org/wiki/Short_ton) and "Troy weight" (the article that https://en.wikipedia.org/wiki/Troy_ounce opens), both read on 23
  November 2026 and again on 3 December 2026, under the same licence, give the short ton as 2,000 pounds and the troy ounce as 480 grains, that is
  31.1034768 grams: the Units window credits the grams of the troy ounce to Wikipedia (NIST's page prints the troy ounce to seven digits) and the
  pounds of the short ton to NIST SP 811, whose appendix B.8 lists the "ton, short (2000 lb)". The few sentences and table rows of these pages that the tests
  compare with the constants are in `pipeline/tests/fixtures/unit_factors_quotations.json`.
- **World Port Index (Pub. 150), US National Geospatial-Intelligence Agency (NGA)** (the "World Port Index" block of the port
  pages): depths, maximum vessel size, harbour size and type, tidal range and pilotage of the entry that matches a port, shown
  with the publication's name, the entry's name and number and a link. A person took the CSV (UpdatedPub150.csv) on 24 November 2026 from the Internet Archive's copy, captured on 29 September 2026,
  of the publisher's download address
  (<https://web.archive.org/web/20260929232408id_/https://msi.nga.mil/api/publications/download?type=view&key=16920959%2FSFH00000%2FUpdatedPub150.csv>),
  the publisher's page being <https://msi.nga.mil/Publications/WPI>; the repository keeps 23 of its 109 columns, for 238 ports, in
  `pipeline/cache/wpi_ports.csv` and `data/infrastructure/wpi.json` (and, for a test, the names and positions of two further entries,
  `pipeline/tests/fixtures/wpi_ras_lanuf_entries.json`), and offers no file of the figures for download. Terms of
  the file used: not read; the file is an archived copy, and no terms of the Internet Archive's own for it were read (none is
  claimed). The publisher's site was in maintenance on 24 and 25 November 2026 and its page of the publication
  holds no text in the archived copies; the edition of the file is not stated and the file holds no date inside it (terms to be
  confirmed). On 30 December 2026 the publisher's page offered the file, and a person took it there: it is the same, byte for byte. What was read is the
  title page of the twenty-sixth edition (2017) of the publication, "© COPYRIGHT 2017 BY THE UNITED STATES GOVERNMENT / NO
  COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C." (archived PDF,
  <https://web.archive.org/web/20170829062601if_/http://msi.nga.mil/MSISiteContent/StaticFiles/NAV_PUBS/WPI/Pub150bk.pdf>,
  read 25 November 2026). That is a statement on that edition and not on the file used, and the atlas draws no conclusion
  from it about the file. The server's disclaimers, read in an archived copy of its page
  (<https://web.archive.org/web/20190721092351/https://msi.nga.mil/NGAPortal/MSI.portal?_nfpb=true&_st=&_pageLabel=msi_portal_page_148>,
  capture of 21 July 2019, read 25 November 2026), say: "neither the United States Government nor the National
  Geospatial-Intelligence Agency Agency nor any of their employees, makes any warranty, express or implied, including the
  warranties of merchantability and fitness for a particular purpose, or assumes any legal liability or responsibility for the
  accuracy, completeness, or usefulness of any information"; "does not necessarily constitute or imply its endorsement,
  recommendation, or favoring by the United States Government or the National Geospatial-Intelligence Agency"; and "Federal
  law prohibits the use of the National Geospatial-Intelligence Agency's name, seal, initials, or any colorable imitation
  thereof, to convey the impression of commercial endorsement by the Secretary of Defense, without written permission from the
  Secretary of Defense." The atlas gives no warranty on these figures either, and they are not for navigation; they are not
  endorsed by NGA or by the United States Government, and the atlas uses neither NGA's seal nor its name to suggest otherwise
  (its name only names the publisher).
- **SeaRoute**: the `searoute` Python package is under Apache 2.0; the maritime network of Eurostat's SeaRoute is
  under EUPL 1.2. The version used (1.6.0, pinned in `pipeline/requirements-lock.txt`) and the date of its changelog
  (15 March 2026) are recorded in the registry (`data/sources.json`, `eurostat-searoute`); the package states no date for
  the network itself. Its README says: "Not for routing purposes! This library was developed to generate
  realistic-looking sea routes for visualizations of maritime routes, not for mariners to route their ships."
- **Proved reserves of crude oil and natural gas** (the "Reserves" table of the Crude oil and Natural gas pages and the map's
  "Reserves" colouring; registry entries `wikipedia-reserves-oil` and `wikipedia-reserves-gas`): read from two articles of
  English Wikipedia, whose text is CC BY-SA 4.0 (see above), from the pages as fetched on 2 December 2026: "List of
  countries by proven oil reserves", revision 1373322550, last edited 5 September 2026
  (<https://en.wikipedia.org/w/index.php?title=List_of_countries_by_proven_oil_reserves&oldid=1373322550>), and "List of
  countries by natural gas proven reserves", revision 1367322361, last edited 2 August 2026
  (<https://en.wikipedia.org/w/index.php?title=List_of_countries_by_natural_gas_proven_reserves&oldid=1367322361>). The two
  addresses are links only: no text of either article is copied. The authors are listed in each article's history page.
  The changes: one column of each table is read (the column that cites OPEC's Annual Statistical Bulletin 2025 for oil, the
  column headed U.S. EIA (2021) for gas), the unit of the oil table goes from millions to billions of barrels (a change of
  prefix, not a conversion), Canada is left out of the oil table (the page's note on that column says that it excludes oil
  sands) and the names of the countries are mapped to the atlas's. The figures are those of the publishers the columns cite;
  their own terms for these tables were not requested, so the atlas offers no file of them and prints them on no static page
  (terms to be confirmed).
- **LNG capacity by country** (the four capacity tables of the LNG page and the "capacity" lines of the country pages; registry entry
  `gem-ggit-lng`): Global Energy Monitor, Global Gas Infrastructure Tracker, LNG terminals, October 2026 release (workbook file of
  25 November 2026, downloaded by the owner on 1 December 2026 through the publisher's form;
  <https://globalenergymonitor.org/projects/global-gas-infrastructure-tracker>). The workbook's About sheet says: "Copyright © Global
  Energy Monitor. Global Gas Infrastructure Tracker, October 2026 release. Distributed under a Creative Commons Attribution 4.0
  International License." and gives the citation "Global Energy Monitor, Global Gas Infrastructure Tracker, October 2026 release."; the
  licence page (<https://globalenergymonitor.org/creative-commons-license>, read on 1 December 2026) says that a user must "indicate if You
  modified the Licensed Material and retain an indication of any previous modifications; and indicate the Licensed Material is licensed
  under this Public License, and include the text of, or the URI or hyperlink to, this Public License." The data are adapted: the atlas
  sums the capacity of the unit rows by country, for each status and kind of facility, takes from it the positions of five floating terminals of the map (Tango FLNG and
  Nguya FLNG off Congo; Bahia, São Paulo and Barcarena in Brazil, with the opening year of Bahia; each page says so), and keeps a small extract of the rows
  (`pipeline/cache/gem_lng_units.csv.gz`: terminal, unit, status, capacity, years, position and date of the last research of each unit, no
  owner, parent, operator or contact). The tables carry the citation and "data adapted" in their notes, and the licence is CC BY 4.0.
- **USDA Agricultural Marketing Service, Federal Grain Inspection Service, Export Grain Inspections** (the yearly files CY<year>.csv listed at
  <https://fgisonline.ams.usda.gov/ExportGrainReport/>; the block of weekly inspections on the wheat, corn, soybeans and sorghum pages, source id `usda-fgis`): the atlas adds up
  the column "Metric Ton" of every certificate of the files by grain and by the Thursday that ends the week, and by the month of the certificate's date, and what it keeps for the pages and shows is
  only those sums (`pipeline/cache/fgis_weekly.csv`, `pipeline/cache/fgis_monthly.csv`, `data/commodities/pace/`), never a row of a file, a destination, a port or a carrier; the
  files themselves stay outside the repository, except for what the tests read: a part of the listing page as the host answered it (`pipeline/tests/fixtures/fgis_listing.html`) and
  112 rows of the files of 2025 and 2026, cut to eleven columns (`pipeline/tests/fixtures/fgis_sample.csv`: the week, the kinds of shipment, of service and of carrier, the certificate's
  date, the grain, the weight in pounds and in tonnes, the marketing year and the columns "HT" and "BCFM"; no destination and no port). These are the Service's own rows, kept for
  the tests only, and no page serves them. The counts are inspections for export, not sales and not customs exports. The listing page states no terms and the host has no
  robots file (read on 1 and 8 December 2026). The privacy page of the AMS web site (<https://www.ams.usda.gov/about-ams/privacy>, read on 1 December 2026 from a saved copy that
  no longer exists) says: "Information presented on the AMS web site is considered public information and may be distributed or copied. Use of appropriate byline/photo/image
  credits is requested." The sentence names the AMS web site; the atlas reads it as covering this publication on a host of the AMS domain, a reading that no page confirms, and it
  does not read the same sentence as covering the AgTransport datasets (registry entry `usda-ams`). No decision of the owner names this source. The byline requested is given
  with the totals: "Source: USDA Agricultural Marketing Service, Federal Grain Inspection Service, Export Grain Inspection reports". No file of these totals is offered, and no
  static page prints them (terms to be confirmed).

The use of data from the U.S. Bureau of Labor Statistics, the IMF, the FAO or any other publisher does not mean that
they endorse the atlas.

## Cited, not redistributed

Some third-party material is cited rather than copied. For each, the position the atlas takes; the owner can change a
verdict (redistribute, cite a few facts, link only). What is said here is said of what the atlas shows and serves: the tests
keep short passages of the pages of some of these sources, word for word, as the entry on the files that the tests read
says under "Source code: MIT".

| Source | Position |
|---|---|
| IMF PortWatch | Only the atlas's own weekly averages and comparisons are published, with credit (and, for the ports, weekly sums, see below); the daily rows are a working file kept out of git. The identity and position of about 2,000 ports (ports database) are kept and used with credit. See below. |
| Baltic Exchange route names and definitions | Names and codes of the benchmark routes and their public definitions are used as facts. No index value or rate is shown. Not affiliated with the Baltic Exchange. |
| Shanghai Shipping Exchange indices | Two index pages are linked from the "Freight market now" page; no value is stored or shown. The only statement read on its pages is the footer "All Rights Reserved". See below. |
| USDA Agricultural Marketing Service (weekly port region grain ocean vessel activity, grain ocean freight rates) | The datasets page is linked from the "Freight market now" page; no value is stored or shown. The sentences read are quoted below. |
| Ship & Bunker (bunker fuel prices, as credited by a dataset of the USDA's AgTransport platform) | No value is stored or shown. The sentences of its terms that were read are quoted below. |
| GIIGNL and other association reports | A few cited figures with attribution; of GIIGNL's annual report, the world LNG trade, the ten largest exporters of 2025 and the capacities of the terminals of the infrastructure layer. No table, text or file is redistributed. |
| World Steel Association, World Gold Council, International Cocoa Organization, International Gas Union | One world total each (crude steel production, gold mine production, cocoa bean production, LNG trade), with publisher, year and link, beside the atlas's own table. Their tables are not copied. |
| International Copper Study Group, International Lead and Zinc Study Group | Seven figures of their press releases (copper's refined production, usage and balance; lead's and zinc's refined and mine supply forecasts), each with period, release date and link, as the reasonable extracts their copyright pages permit for comment or review ("Reasonable extracts are permitted for the purpose of comment or review provided the [group] is acknowledged as the source", https://icsg.org/copyright/ read 1 December 2026, https://www.ilzsg.org/copyright/ read 2 December 2026). Their disclaimer pages (copies saved by hand on 8 December 2026) say nothing on reuse. Their Bulletins and databases, which they sell, are not used. No file. |
| Natural Resources Canada (conversion factors), Wilhelmsen (LPG carrier sizes) | A conversion factor, cited with attribution. Of Wilhelmsen's page, the size bands of three classes of LPG carriers and what the page says of the trades of two of them, with attribution, in the atlas's own words (a test holds each statement to runs of five words at most with the sentences quoted from the page). Reuse terms to be confirmed. |
| Norwegian Offshore Directorate (FactMaps) | The outline and status of two fields, cited with attribution. Its licence page could not be read: terms not read. |
| Cochilco (Chilean copper export tables) | Used only to check the atlas's estimate of Chilean copper concentrate (METHODOLOGY.md, section 1); none of its figures is published. Licence not confirmed. |
| Press reports (Bloomberg via gCaptain, Cyprus Mail, GMK Center and others) | Short facts with a link to the article. No sentence of an article is shown: a title is shown where it is the name of a source in the registry, and the facts on the first Simandou cargo are stated in the atlas's own words (a test holds them to runs of five words at most with the sentences kept of their two articles). For the tests, the repository keeps the title, the date, three sentences and part of a fourth of one article on the first Simandou cargo, and one sentence of a second with its date (`pipeline/tests/fixtures/simandou_news_quotations.json`). |
| Panama Canal Authority, Suez Canal Authority, port authorities | Published statistics and transit limits are cited as facts with attribution; terms to be confirmed. The Panama Canal Authority's Terms of Use (https://pancanal.com/en/terms-of-use/, read on 25 November 2026) say that "their copying, distribution, transmission, reproduction or publication for commercial or lucrative purposes is prohibited" and that their use for such purposes "requires prior express authorization from the Panama Canal Authority"; the vessel pages and the Panama Canal page cite one figure of its news release of 14 June 2021 (the 15.24 m draft in the Neopanamax locks) as a fact, with its address and date, and the Panama Canal page cites the transits of fiscal year 2026 and its tonnage from its news release of 21 October 2026 (https://pancanal.com/en/panama-canal-reports-growth-in-transits-and-tonnage-in-fiscal-year-2026/) as facts, with its address and the fiscal year, and one statement on the maximum draft from its news release of 2 December 2026, with its address and date, and the event of fiscal year 2025 on the same page cites that year's results page (https://pancanal.com/en/panama-canal-maintains-operational-and-financial-strength/, read on 23 November 2026) as facts, with its address and date; the atlas shows no text of these pages beyond the title of the release of 14 June 2021, which is the name of its entry in the registry of sources, and the passage of the terms that is quoted in part here and in full in the registry, and offers no download of them; the sentences of the releases that its figures and statements are held to are kept word for word for the tests (the files that the tests read, under "Source code: MIT"). No licence is stated on the pages of the Suez Canal Authority and of the port authorities. The Suez limits rest on the EIA's Today in Energy article of 17 September 2014 (the EIA's "Copyrights and Reuse" page, read on 25 November 2026, says that "U.S. government publications are in the public domain and are not subject to copyright protection") and on Wikipedia's Suezmax article, not on a page of the Suez Canal Authority. Their toll tariffs are linked from the voyage calculator of the route pages and not copied (see below). |
| Company reports | Facts cited with a link to the report. |
| SEC EDGAR filings (annual reports on Form 10-K and 20-F) | Facts (production, capacity and fleet figures) cited with a link to the filing; no text is copied beyond short quotations of the figures' own sentences, with their link. The SEC's privacy page (https://www.sec.gov/about/privacy-information, read 26 November 2026) says: "Information presented on sec.gov is considered public information and may be copied or further distributed by users of the web site without the SEC’s permission. Please consider appropriate citation to the SEC as the source." Not affiliated with the SEC. |
| World Nuclear Association | Annual uranium production figures, read from the data of a chart of its Nuclear Energy Data Hub and cited with attribution to it and to the others that the chart names, the OECD Nuclear Energy Agency and the IAEA. Its page "About the Data Hub" (https://world-nuclear.org/information-library/facts-and-figures/data-hub/about, read on 29 December 2026) says: "You can use, share and reproduce any chart from the Data Hub, provided you give appropriate credit.", and that "the original data remains subject to its providers’ terms of use". It does not say whether the figures of a chart may be republished as a table: terms to be confirmed, and the atlas offers no download of them. |

### IMF PortWatch

Credit line: **IMF PortWatch (IMF and University of Oxford), data adapted.**

What the atlas publishes: weekly averages of PortWatch's daily counts of chokepoint transits and of its estimates of the
trade volume carried, a 28-day average, and the comparisons built from them (the last 28 days against the same days a
year earlier and against the 2023 average, on the alert banners and in the "What changed" digest). They are a
transformation of the daily data, and are described as such in `data/sources.json` and METHODOLOGY.md: "Atlas weekly
averages of IMF PortWatch daily counts". Nothing else leaves the atlas: the daily rows are not in the repository.

Freight market now. The page of that name and its file, `data/freight/market-now.json`, add one more transformation of the same weekly
averages, built each week by the PortWatch job from the weekly files already published, with no request to PortWatch or to any other site.
What it publishes, for tankers and for dry bulk carriers at five passages each: the vessel transits and PortWatch's estimate of the cargo over the last
four complete weeks (28 days) and over the same four weeks a year earlier, and the change between them. The transformation, stated as the IMF's terms
ask: the weekly means of the atlas's weekly series (vessels a day, one decimal; Mt a day) are multiplied by 7 and added over the four weeks, as whole
vessels and to three significant figures; the change between the two windows is computed on those sums before that rounding and stored to one decimal; the five passages of each ship type are the five with the most estimated cargo of that type over the 52 weeks that end
with the year-earlier window, ranked on the sum before rounding, a rule of the atlas and not of PortWatch; a ship that crosses several passages is counted at each of them, and no total is made. The ship classes are
PortWatch's own: the description of its item "Daily_Chokepoints_Data" that the atlas read lists five (container, dry bulk, general cargo, ro-ro and tanker) and does not say what each holds, so the atlas does not say whether gas carriers
are among the tankers and shows no gas carrier figure. The credit line is the one above, **IMF PortWatch (IMF and University of Oxford), data adapted**, and each list of the page
carries it in the registry's name of the source with the dates of the two windows. The owner's decision of 25 November 2026 quoted below
concerns how PortWatch is read; this page adds no reading of it. The CC BY 4.0 release does not extend IMF's rights to these figures either. The method is in METHODOLOGY.md,
section 5, "Freight market now".

What the atlas keeps and does not publish: the verbatim daily table (80,724 rows on 26 November 2026, fifteen fields of the PortWatch
table) is a working file, `pipeline/cache/portwatch/daily_<year>.csv.gz`, ignored by git. It is there so that each weekly
run asks the service only for the days after the last one stored. On GitHub the weekly workflow keeps it between runs as
the workflow artifact `portwatch-daily` (90 days; the next run restores it, or downloads the whole table when there is
none). The artifact is not a publication of the atlas and the CC BY 4.0 release does not cover it; like every artifact of a
public repository it can be downloaded from the Actions tab by a signed-in GitHub user, and the IMF conditions below apply
to it.

Terms, as read on 22 November 2026: the PortWatch dataset (ArcGIS item "Daily_Chokepoints_Data") points to the IMF
terms of use (<https://www.imf.org/external/terms.htm>). The IMF's "Special Terms for Statistical Data"
(<https://www.imf.org/en/About/Copyright-and-Terms>) allow users to download, copy, create derivative works and
distribute IMF statistical data with attribution to the IMF as the source and an explicit statement of any
transformation, without altering the nature or accuracy of the data; commercial reuse needs IMF permission
(copyright@imf.org). No Creative Commons licence is stated by PortWatch or the IMF: the atlas registry no longer says
"CC BY 4.0". PortWatch's own page on data and methodology shows no licence text. PortWatch is built from vessel
tracking signals; the atlas shows only aggregated counts and volumes, never a position or a track.

Read again on 25 November 2026, the same page defines the statistical data of these special terms as "published
statistical data produced or curated by the IMF", with a list of examples that does not name PortWatch: the atlas
takes PortWatch's tables to be such data, which no page read says in so many words. The page also says: "The IMF
prohibits bulk download of information by automated technology without explicit permission and reserves the right to
terminate access to its Sites or Content.", and lists "Copying or downloading IMF Content in any systematic way" among
the uses that need the IMF's written permission; no page read says whether PortWatch's public data service comes with
such a permission. The owner's decision of 25 November 2026: the atlas keeps reading PortWatch as a person would, in
small pieces, one request at a time and slowly, and credits IMF PortWatch (the credit line of this section). How the
update script reads that decision: once a week it asks for one page (the days since the last one stored and the 14 days
before it, which PortWatch may revise); when it has to read more (the whole chokepoint table, a page of 2,000 rows at a time: 41 pages for
the 80,724 rows of 26 November 2026, one more for every 2,000 rows it gains, when it
has no working table or once every four weeks) it waits 8 to 14 seconds between two pages; and no request, one repeated
after an error included, starts less than 8 seconds after the one before. The figures in seconds are the script's, not
the owner's.

The CC BY 4.0 release of the atlas's own figures does not extend IMF's rights: the weekly averages stay subject to
the IMF conditions above.

Port traffic. For the ports of the infrastructure layer that have a PortWatch port, the atlas builds a weekly series from
PortWatch's daily table of port calls and estimated trade volumes (ArcGIS item "Daily_Ports_Data", registry id
`portwatch-port-traffic`; the licence field of the item points to the same IMF terms of use as the two other PortWatch items,
read in the item's metadata on 25 November 2026). What the atlas publishes of it, in `data/freight/port-traffic/` (one file
per PortWatch port, written by the series' first load, made by hand in small sittings, and then kept up to date by the weekly step of the PortWatch job; the "Weekly port traffic" block of the page of each port that has a file shows them): the weekly sums, Monday to Sunday and complete weeks only, of the
daily port calls and of PortWatch's estimated import and export tonnes, by ship type (tanker, dry bulk, container, and other,
which is general cargo and ro-ro together). Credit line: **IMF PortWatch (IMF and University of Oxford), data adapted**; the
item's own recommended citation is "Sources: UN Global Platform; IMF PortWatch (portwatch.imf.org)" (the UN Global Platform
supplies the ship signals: nothing of it is taken). The transformation, stated as the IMF's terms ask: the daily figures are
added into weeks; the atlas adds the ship types itself and does not use the table's own total columns; the tonnes are rounded
to the unit each file states; and the tonnes are PortWatch's estimate, made from each ship's dimensions and draught on
entering and leaving the port boundary, not a customs or port-authority statistic. On the page of a port the block names PortWatch's own port, calls the tonnes PortWatch's estimates,
and shows no figure of the port's own beside them. What the atlas does not publish or keep:
no daily row, no vessel, no position or track, no time finer than a day. No row of the table is kept in the repository (no
file under `pipeline/cache/`, nothing under `raw/`) or as a workflow artifact: the published weekly files are the only state
that the weekly step reads back. Pace: the same as for the chokepoint table, one request at a time with a pause of 8 to 14
seconds before the next (the script's reading of the owner's rule of 25 November 2026, not the owner's figure), the first load in
small sittings; the weekly step, which runs after the chokepoint step of the same job on Wednesdays, reads only recent weeks of the ports and a longer stretch of a part of them in turn, and waits one such pause before its first request, because the
chokepoint step asks the same host from another process; the counts of requests are those of the script and of `docs/UPDATING.md`. The terms are those quoted above, with the same two
open points (PortWatch is not named among the page's examples of statistical data; the sentence on bulk download), which
now cover the chokepoint series, the ports database and the port series alike. The CSV of a port series is offered as the CSV
of a chokepoint series is, with its source and licence columns, because the registry licence text of the three PortWatch
entries opens with the same words: a choice made without the owner, listed in PROGRESS.md (the owner was asked how PortWatch is read
by script, not about the CSV).

Ports database. The ports of the infrastructure layer take their position and UN/LOCODE from the PortWatch ports
database (ArcGIS item "Ports", PortWatch_ports_database), whose licence field points to the same IMF terms of use as
the chokepoint tables (read on 23 November 2026). The atlas keeps the identity of each port (PortWatch port id, name,
country, UN/LOCODE, position and page id) in `pipeline/cache/portwatch_ports.csv`, published in the repository with
this credit; a port asset whose cited page is its PortWatch page links to it, the others cite another page. No vessel count or traffic figure of the database is
kept or shown. Credit line: **IMF PortWatch (IMF and University of Oxford), ports database, data adapted.**

### Baltic Exchange

The atlas is not affiliated with, sponsored by or endorsed by the Baltic Exchange. Benchmark route codes (for example
C3, TD3C, BLNG1), their definitions and the standard vessels are taken from the Baltic Exchange's Guide to Market
Benchmarks (version 7.09, December 2025), its service pages and its circulars, stated as facts in the atlas's own
words; the pages read are listed in `pipeline/freight/NOTES_routes.md`. The Baltic
indices and rate assessments are proprietary and are not shown.

The voyage calculator of the route pages computes, in the visitor's browser, with the speed and fuel of the standard vessels
that the class pages already state, on figures the visitor types. The atlas stores and publishes no figure derived from them,
and what the calculator gives is not a Baltic Exchange value. This is a new use of figures already on the site, and a choice made
without the owner, listed in PROGRESS.md. What the Baltic Exchange's pages say, read on 25 November 2026:

- Terms and Conditions, clause 5.1 (https://www.balticexchange.com/en/site-services/terms-and-conditions.html): no part of the
  website or its content "may be copied or reproduced (except for your personal use), shared with third parties, reverse
  engineered, reverse assembled, or used to create any derivative work (whether in physical or electronic form) without the
  prior written consent of the Baltic except to the extent specifically permitted under the terms of the level of your
  subscription for Baltic Data as set out in the Baltic Data Policy".
- Data Policy (https://www.balticexchange.com/en/site-services/data-policy.html): subscribers "have access to a range of
  indices and other market data produced by the Baltic" (clause 1.2); the holder of a Restricted Baltic Data Licence shall not
  "display Baltic Data on any intranet or public website" and shall not "use or permit their clients to use Baltic Data to create
  derived data, including pricing data or other information that would be created in whole or in part from Baltic Data" (clause
  2.2.3; clauses 2.3.3 and 4.2 are close in wording).

Neither page says whether the descriptions of the standard vessels are Baltic Data, or whether a reader without a licence is
bound by the policy: that is not settled. The method is in METHODOLOGY.md, section 3, "Voyage calculator".

The "Freight market now" page links to the Baltic Exchange's page of indices (the address of the registry entry `baltic`) and shows no value of them.

### Shanghai Shipping Exchange and USDA Agricultural Marketing Service (linked, no value shown)

The "Freight market now" page links to three publications and shows no value of any of them: the China Import Dry Bulk Freight Index and the China Import Crude Oil
Tanker Freight Index of the Shanghai Shipping Exchange (registry id `sse`), and the weekly count of grain vessels and the grain ocean freight rates of the USDA
Agricultural Marketing Service (`usda-ams`). No value of them is fetched, stored or offered for download, and a link has no source line (for the tests, the repository keeps a few lines of the pages' own text, `pipeline/tests/fixtures/link_only_sources_quotations.json`). What the pages say, read on 25 November 2026:

- Shanghai Shipping Exchange, home page (https://en.sse.net.cn/): "© 2001-2026 Shanghai Shipping Exchange Institute(Prep.) All Rights Reserved." (spacing
  normalised). It is the only statement read on its pages; the list of indices and the two index pages
  (https://en.sse.net.cn/indices/cdfinew2.jsp and https://en.sse.net.cn/indices/ctfinew2.jsp) carry it too. The home page has a block headed laws that links to a page of laws and regulations, which was not read, and no page
  of terms was read. The index pages fill their tables by script and no value was read. The two indices measure freight into China only.
- USDA Agricultural Marketing Service, privacy page of its web site (https://www.ams.usda.gov/about-ams/privacy): "Information presented on the AMS web site is
  considered public information and may be distributed or copied. Use of appropriate byline/photo/image credits is requested." It names the AMS web site and not the AgTransport host
  (agtransport.usda.gov), whose tables carry the attribution "USDA Agricultural Marketing Service" for the vessel count and "O'Neil Commodity Consulting" for the grain vessel rates, and no licence
  field (https://agtransport.usda.gov/api/views/vh5k-mnyv.json and https://agtransport.usda.gov/api/views/ehs5-yac3.json).
- USDA Agricultural Marketing Service, datasets of the Grain Transportation Report (https://www.ams.usda.gov/services/transportation-analysis/gtr-datasets): "These data series
  are aggregated from non-confidential and non-copyrighted sources."; the table of the vessel count is named "Weekly port region grain ocean vessel activity (number of vessels)" and holds the "Weekly number of grain vessels
  loaded during the week and expected to be loaded within the next 10 days in the Gulf, PNW, and Vancouver, B.C."; and, for the grain vessel rates, U.S. to Japan, "SOURCE: O'Neil Commodity Consulting".

The atlas does not read the privacy sentence as covering rates credited to a private firm. Neither publisher is affiliated with the atlas or endorses it. The registry entries state the same sentences.

### Canal authorities (toll tariffs)

The voyage calculator has a field for the canal tolls of a round voyage, which the visitor types. Beside it, when the routing
chosen crosses the canal, it links the Panama Canal Authority's tariff
(https://pancanal.com/en/maritime-services/maritime-tariff/) and the Suez Canal Authority's tolls table
(https://www.suezcanal.gov.eg/English/Navigation/Tolls/Pages/TollsTable.aspx). No figure of either tariff is copied, stored or
shown: the pages are credited as linked, not copied, and they are not entries of the registry of sources, which lists the
sources of figures. Read on 25 November 2026: the Panama Canal Authority's Terms of Use (https://pancanal.com/en/terms-of-use/)
say that "their copying, distribution, transmission, reproduction or publication for commercial or lucrative purposes is
prohibited" and that their use for such purposes "requires prior express authorization from the Panama Canal Authority"; the
Suez Canal Authority's pages carry "Copyright 2017 | All Right Reserved Suez Canal Authority" and no page read states terms of
reuse. Terms to be confirmed.

The passage pages of the Panama Canal and of Suez also carry dated sentences of the atlas about these authorities' pages, each with the page's address and the
date the page carries or the month it was read (registry entries `pca-stats`, `pca-notices` and `sca-notices`; METHODOLOGY section 24). Panama Canal Authority:
the same Terms of Use (read on 25 November 2026) apply to the news releases of 21 October 2026 and 2 December 2026, from which the atlas states the transits
and the tonnage of fiscal year 2026 (the tonnage in the Authority's own unit, PC/UMS tons, not converted) and one maximum draft, in its own words (the sentences of the
releases that these are held to are kept for the tests only, in `pipeline/tests/fixtures/passage_notices_quotations.json`); its Gatun Lake indicators page (https://evtms-rpts.pancanal.com/eng/h2o/index.html, read on 1 December 2026) says "You shall not copy, modify,
distribute, transmit, display, publish, or create derivative works from the content without the prior written consent of the ACP." and describes its content
as "an estimate provided for information purposes only", so the atlas links the page and shows no value of it; its tolls page (https://pancanal.com/en/tolls/,
read on 1 December 2026) states no reuse terms, and the atlas links it and shows no toll value. Suez Canal Authority: the circulars page
(https://www.suezcanal.gov.eg/English/Navigation/NavigationCirculars/Pages/default.aspx) and the statistics page
(https://www.suezcanal.gov.eg/English/Navigation/Pages/NavigationStatistics.aspx) are linked and carry one sentence each of the atlas on what they hold;
on 8 December 2026 the site's robots file and its circulars page answered with a refusal (HTTP 403), and no page was read another way. The atlas offers no
download of any of this. Terms to be confirmed.

### Ship & Bunker (bunker fuel prices: not stored)

The USDA's AgTransport platform serves a dataset "Daily Bunker Fuel Prices" (https://agtransport.usda.gov/api/views/4v3x-mj86.json) whose attribution field reads "Ship & Bunker"
(link https://www.shipandbunker.com/) and whose licence field is empty. The atlas stores no value of it and shows none. The terms of Ship & Bunker, read on 1 December 2026
(https://shipandbunker.com/terms):

- "Big Ranch retains all rights to the Content and the Content may not be reproduced, transmitted or distributed without the prior written consent of Big Ranch." and "Where our
  information is quoted or referenced you agree to quote Ship & Bunker (or other website as appropriate) with a link to the source being quoted."

A series of the table would be a reproduction, which the first sentence does not allow without written consent; the atlas does not read the dataset's being open on the USDA's
platform as a release of figures that the terms of Ship & Bunker reserve to the company. Ship & Bunker is not affiliated with the atlas and does not endorse it. METHODOLOGY.md, section 7, records the page under "References looked at and not used".

## Use of the data

Not investment advice. Routes, lanes and distances are schematic and must not be used for navigation. The data are
provided as is, without warranty of any kind. The full text is in the "Disclaimer" section of
[README.md](README.md) and in the About window of the site.

The pages that the build writes for the commodities, the passages and the vessel classes, and the sitemap that lists them, repeat figures of the
app, carry the same publisher and year beside each figure, and are covered by the same notices as the app. They leave out any figure whose terms
are not settled (the rule is in METHODOLOGY.md, section 18).

A report opened through the site is a public issue of the repository under GitHub's terms: the site sends nothing to
GitHub until the visitor clicks "Report an error", and then only the address of the page, what is selected on it, its
heading and the release.

## Questions of terms still open

- The licence of the documentation (README, METHODOLOGY, DATA_SOURCES, this file) has not been decided.
- Whether the lane and route geometry computed on the SeaRoute network carries the EUPL 1.2 conditions, and the terms
  of the Oak Ridge network it is built on.
- Whether the CC BY 4.0 release is acceptable for figures derived from IMF PortWatch, given the IMF's conditions.
- Terms of the Panama Canal Authority, Suez Canal Authority, port authorities and the World Nuclear Association.
- Whether single points taken from OpenStreetMap make the infrastructure files a database derived from it under the
  ODbL's share-alike clause, or should be re-sourced.
- Terms of the Norwegian Offshore Directorate, Natural Resources Canada, Wilhelmsen and Cochilco.
- Whether the EIA's daily spot prices, which the EIA credits to Refinitiv, may be redistributed (registry entry `eia-spot`): the
  twelve series stay on the site with that credit and are served as JSON for the charts, without a CSV button (the first eight by the owner's decision of 25 November 2026, the other four by a choice made without the owner).
- Whether a scheduled monthly request to the IMF's data service for the four commodity series is acceptable, given the IMF's sentences on bulk download by automated technology and
  on copying "in any systematic way" (the owner was asked on 1 December 2026; no job exists until the owner answers), and whether the IMF's terms cover the third-party content of the four
  series (the prices of the London Metal Exchange and Nuexco; registry entry `imf-pcps`), which is why no file of them is offered.
- Whether the atlas may show three prices that the pages read leave unsettled, none of which is shown: the EU LNG assessment of ACER (its legal notice says both that downloading and
  republication are prohibited and that its webpages' material may be reproduced for commercial and non-commercial purposes with the Agency acknowledged), the Western Canadian
  Select series of the Government of Alberta (its disclaimer allows copying for non-commercial use only, against the CC BY 4.0 of the atlas's own derived figures), and the series of the
  Australian Government's Resources and Energy Quarterly that may be content supplied by third parties, which its About sheet leaves out of its CC BY 4.0 (the sheet does not say
  which rows; METHODOLOGY.md, section 7, "References looked at and not used").
- The terms of use, and the edition, of the World Port Index file used: the statement read is on the 2017 edition of the
  publication and not on the file, the publisher's page held no text in the archived copies, and the file is the Internet Archive's
  copy of 29 September 2026, for which no terms of the archive's own were read.
- The terms of the publishers behind the two reserves tables (registry entries `wikipedia-reserves-oil` and `wikipedia-reserves-gas`): OPEC's Annual
  Statistical Bulletin, whose site answered 403 to an automated client on 1 December 2026, and the EIA's International Energy Statistics as the Wikipedia
  article cites it (a retrieval of 17 January 2019 for a column headed 2021). Until they are settled the tables are shown with their source and year, and no
  file of them is offered.
- Whether the sentence of the AMS web site's privacy page covers the yearly files of export grain inspections on the host of the Federal Grain Inspection Service, whose
  listing page states no terms (registry entry `usda-fgis`): the atlas shows weekly totals by grain only, offers no file of them and prints none on a static page.
