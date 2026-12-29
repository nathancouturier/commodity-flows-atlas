/**
 * About window: what the atlas is, its sources and their licences, how fresh the data are,
 * the method in short, and the third-party notices. Credits live here because the map carries
 * no attribution box.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { commodities, load, sources } from '../lib/data';
import { ESTIMATE_DEFINITION, chokepointList, loadRoutes, vesselClassList } from '../lib/freight';
import { isLinkOnly, linkOnlyClause } from '../lib/linkOnly';
import { BUILD, HEALTH_LABEL, RELEASE, fmtDate, loadChanges, loadStatus, loadVintages, type Changes, type Freshness, type StatusView } from '../lib/status';
import type { Alert } from '../types';
import { aboutTab, closeAbout, type AboutTab } from './AboutHost';
import { CloseIcon, Skeleton, shortSource } from './ui';
import { WhatChanged } from './WhatChanged';
import { Calendar, FamilySummary } from './AboutFresh';
import { BuiltBy } from './BuiltBy';
import { ReportLink } from './ReportLink';
import { QualityTabView } from './Coverage';
import { DOC, REPO } from '../lib/links';
import { INTRO } from '../lib/intro';
import { scopeLine } from '../lib/scope';
import { loadInfra } from '../map/modules/infrastructure';
import { AboutGuide } from './AboutGuide';
import { MONTHLY_DISCLAIMER } from '../lib/monthlyTrade';
import { loadPriceIndex, type PriceMeta } from '../lib/prices';
import { fetchedSentence } from '../lib/priceWords';

const TABS: { id: AboutTab; label: string }[] = [
  { id: 'about', label: 'About' },
  { id: 'guide', label: 'Guide' },
  { id: 'sources', label: 'Sources' },
  { id: 'freshness', label: 'Data freshness' },
  { id: 'quality', label: 'Quality' },
  { id: 'method', label: 'Method' },
  { id: 'notices', label: 'Notices' },
];

/** A link inside a panel that selects another tab: the link goes with its panel, so the focus goes to the selected tab, not to the page behind the window. */
function goToTab(id: AboutTab) {
  aboutTab.value = id;
  requestAnimationFrame(() => document.getElementById(`about-tab-${id}`)?.focus());
}

function Ext(props: { href: string; children: ComponentChildren }) {
  return (
    <a href={props.href} target="_blank" rel="noopener">
      {props.children}
      <span aria-hidden="true"> ↗</span>
    </a>
  );
}

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
/** "2026-11-22T12:04:55Z" -> "22 November 2026" (the form FAO asks for in its citation). */
function longDate(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]} ${m[1]}` : iso;
}

// ---------------------------------------------------------------- about

function AboutTabView(props: { changes: Changes | null | undefined }) {
  // the registry also lists the atlas's own figures (id `atlas`), which are not a third-party source, and the publishers the atlas only links to,
  // of which it takes no data
  const n = Object.values(sources.value).filter((s) => s.id !== 'atlas' && !isLinkOnly(s)).length;
  // the counts of the line under the identity: the catalogues the app has loaded anyway (Search counts the same lists); a list that is not there
  // leaves its noun out of the line
  const [routes, setRoutes] = useState<number | null>(null);
  const [assets, setAssets] = useState<number | null>(null);
  useEffect(() => {
    let live = true;
    loadRoutes().then(
      (r) => live && setRoutes(r.length),
      () => undefined,
    );
    loadInfra().then(
      (f) => live && setAssets(f.length),
      () => undefined,
    );
    return () => {
      live = false;
    };
  }, []);
  const scope = scopeLine({
    release: RELEASE.number,
    commodities: commodities.value.length,
    routes,
    vesselClasses: vesselClassList.value.length,
    chokepoints: chokepointList.value.length,
    infrastructure: assets,
  });
  return (
    <>
      <h3>What the atlas is</h3>
      <p>{INTRO}</p>
      {scope && <p>{scope}</p>}
      <p>
        Freight is in the Controls panel (the sheet at the bottom of the screen on a phone), under Routes by vessel class: every route, and each
        vessel class with its routes and its page. On the Freight view, a row for the Freight market now page sits just below that dropdown. The Route
        finder in the same panel gives the route and vessel class for a commodity and a pair of countries.
        Every control and every symbol of the legend is described in the{' '}
        <button class="about-link" onClick={() => goToTab('guide')}>
          Guide
        </button>
        .
      </p>
      <h3>Who it is for</h3>
      <p>Analysts, traders, shipbrokers, students and journalists who need a quick, sourced picture of a commodity, a country, a route or a chokepoint.</p>
      <h3>What it does not do</h3>
      <ul>
        <li>No live vessel positions and no AIS tracking.</li>
        <li>No Baltic Exchange index values and no other paid data: the atlas uses free, public sources only.</li>
        <li>No real-time prices. Price series are daily, monthly or annual; the weekly job reads the daily and monthly ones except the IMF&apos;s, which are read by hand. The yearly flows are customs data of 2024, published a year or more after the fact; the blocks of the latest months are the monthly statistics of single reporters, about two months old when they are published.</li>
        <li>No freight rates: the atlas prints no market rate per tonne or per day. The voyage calculator of a route page is a calculation on figures the visitor types.</li>
      </ul>
      {RELEASE.number && /^\d{4}-\d{2}-\d{2}$/.test(RELEASE.date) && (
        <p class="muted small about-release">
          Release {RELEASE.number}, {longDate(RELEASE.date)} · <Ext href={`${DOC}CHANGELOG.md`}>Release notes</Ext>
        </p>
      )}
      <WhatChanged changes={props.changes} />
      <h3>Before you rely on it</h3>
      <ul class="about-terms">
        <li>
          <b>Not investment advice.</b> The atlas is general information. Nothing on it is a recommendation to buy, sell or hold anything, or a
          basis for a trading decision.
        </li>
        <li>
          <b>Not for navigation.</b> Routes, lanes and distances are schematic. They are computed on a simplified sea network and must not be
          used to plan a voyage.
        </li>
        <li>
          <b>No warranty.</b> The data come from third parties and from the atlas's own estimates. They may contain errors or be out of date,
          and are provided as is, without warranty of any kind.
        </li>
        <li>
          <b>Boundaries and names.</b> Country shapes are Natural Earth's default view (version 5.1.1). Natural Earth does not apply one rule to every
          disputed or self-administered territory: it draws some as shapes of their own and keeps others inside the shape of a country, for most of
          them the country that claims them or the country that administers them; some lie in no shape of the map. The boundaries, names and designations on the map do not imply official
          endorsement or acceptance, and the atlas takes no position on the status of any territory.
        </li>
      </ul>
      <h3>Credits</h3>
      <p>
        Basemap: made with <Ext href="https://www.naturalearthdata.com/">Natural Earth</Ext>. Place names: country names from Natural Earth admin-0
        (through the atlas's country index), sea names from Natural Earth marine areas 1:50m; map lettering in Inter (SIL OFL 1.1). Sea routes: Eurostat SeaRoute network, through the{' '}
        <Ext href="https://github.com/genthalili/searoute-py">searoute</Ext> package. Data: {n > 0 ? `${n} public sources` : 'public sources'}, listed
        with their licences under{' '}
        <button class="about-link" onClick={() => goToTab('sources')}>
          Sources
        </button>
        . The licences of the atlas itself are under{' '}
        <button class="about-link" onClick={() => goToTab('notices')}>
          Notices
        </button>
        .
      </p>
    </>
  );
}

// ---------------------------------------------------------------- sources

/** A registry licence that points to NOTICE.md: the file name becomes a link. */
function LicenceText(props: { text: string }) {
  const i = props.text.indexOf('NOTICE.md');
  if (i < 0) return <>{props.text}</>;
  return (
    <>
      {props.text.slice(0, i)}
      <Ext href={`${DOC}NOTICE.md`}>NOTICE.md</Ext>
      {props.text.slice(i + 'NOTICE.md'.length)}
    </>
  );
}

function SourcesTabView(props: { status: StatusView | null; vintages: Record<string, string> }) {
  const list = Object.values(sources.value);
  const linked = list.filter(isLinkOnly).length;
  const dated = new Map<string, string>();
  for (const r of props.status?.rows ?? []) if (r.dataTo) for (const s of r.sources) dated.set(s, r.dataTo);
  const vintage = (id: string) => dated.get(id) ?? (props.vintages[id] ? fmtDate(props.vintages[id]) : null);
  const lic = (id: string) => sources.value[id]?.licence;
  const net = sources.value['eurostat-searoute'];
  const edition = net?.version ? ` (version ${net.version}${net.released ? `, changelog dated ${longDate(net.released)}` : ''})` : '';
  /** The credit a registry licence text carries after "Credit: ", where it has one. */
  const credit = (id: string) => /Credit: (.+)$/s.exec(lic(id) ?? '')?.[1];
  const st = props.status;
  return (
    <>
      <p>
        Every figure the atlas shows comes from a free, public source. Each figure on the site names its source and its year; this table lists every source with its
        licence{linkOnlyClause(linked)}.
        "Atlas estimate" marks an estimate computed by the atlas; sums and ratios of one source's own published figures keep that source's credit and say "data
        adapted" (see the Method tab).
      </p>
      {list.length === 0 ? (
        <Skeleton lines={5} />
      ) : (
        <table class="about-table about-sources">
          <thead>
            <tr>
              <th scope="col">Source</th>
              <th scope="col">Licence</th>
              <th scope="col">Vintage and updates</th>
            </tr>
          </thead>
          <tbody>
            {list.map((s) => {
              const v = vintage(s.id);
              return (
                <tr key={s.id}>
                  <th scope="row">
                    <Ext href={s.url}>{s.name}</Ext>
                    {!s.name.startsWith(s.publisher) && <small>{s.publisher}</small>}
                  </th>
                  <td data-label="Licence">
                    <LicenceText text={s.licence} />
                    {s.cite && <small>Citation: {s.cite}</small>}
                  </td>
                  <td data-label="Vintage and updates">
                    {v && <span class="about-vintage">Data to <span class="num">{v}</span></span>}
                    <small>{s.update === 'n/a' ? 'No regular update' : `Updates: ${s.update}`}</small>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      <h3>Attribution and notices</h3>
      <ul class="about-notices">
        <li>
          <b>Basemap.</b> Made with Natural Earth. Free vector and raster map data @ <Ext href="https://www.naturalearthdata.com/">naturalearthdata.com</Ext>.
        </li>
        <li>
          <b>Map lettering.</b> Inter Medium, SIL Open Font License 1.1; the glyph files are a modified version of the font (a change of format), with
          the licence text next to them.
        </li>
        <li>
          <b>Sea routes.</b> Routes, lanes and distances are computed on the SeaRoute maritime network of Eurostat with the{' '}
          <Ext href="https://github.com/genthalili/searoute-py">searoute</Ext> package{edition}.{lic('eurostat-searoute') ? ` Licences: ${lic('eurostat-searoute')}.` : ''}
        </li>
        <li>
          <b>Trade flows.</b> BACI, CEPII{st?.baciVersion ? `, version ${st.baciVersion}` : ''}. Reference: Gaulier, G. and Zignago, S. (2010) BACI:
          International Trade Database at the Product-Level. The 1994-2007 Version. CEPII Working Paper, N°2010-23. Licence: Etalab Open Licence 2.0.
        </li>
        <li>
          <b>Latest months of trade.</b> Eurostat, Comext dataset DS-045409, customised by reporter, product and partner (the imports of the European Union and
          of its member states); the US Census Bureau&apos;s monthly export and import files (the Bureau is cited as the source of the original data only: the sums,
          the conversions and the estimates are the atlas&apos;s); UN Comtrade (India&apos;s imports, read by hand). Converted and summed by the atlas; the source
          line of each block gives the date its source was read. {MONTHLY_DISCLAIMER}
        </li>
        <li>
          <b>Cocoa production.</b> FAO. FAOSTAT: Crops and livestock products.{st?.faoChecked ? ` Last checked on ${longDate(st.faoChecked)}.` : ''}{' '}
          <Ext href={sources.value.faostat?.url ?? 'https://www.fao.org/faostat/en/data/QCL'}>{sources.value.faostat?.url ?? 'https://www.fao.org/faostat/en/data/QCL'}</Ext>.
          Licence: CC BY 4.0.
        </li>
        <li>
          <b>Monthly prices.</b> World Bank Commodity Price Data (The Pink Sheet), World Bank{lic('wb-pink') ? `, ${lic('wb-pink')}` : ''}.
        </li>
        <li>
          <b>Daily prices.</b> Spot prices of petroleum and natural gas from the{' '}
          <Ext href={sources.value['eia-spot']?.url ?? 'https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm'}>U.S. Energy Information Administration</Ext>, which gives
          Refinitiv as their source. No page read says whether they may be redistributed (terms to be confirmed): the atlas shows them with that credit and
          offers no download of them; the values are served to draw the charts (see the table above).
        </li>
        <li>
          <b>Monthly prices (IMF).</b> Source: International Monetary Fund, Primary Commodity Price System (PCPS),{' '}
          <Ext href={sources.value['imf-pcps']?.url ?? 'https://data.imf.org/en/datasets/IMF.RES:PCPS'}>{sources.value['imf-pcps']?.url ?? 'https://data.imf.org/en/datasets/IMF.RES:PCPS'}</Ext>.
          Uranium, cobalt, palladium and molybdenum, monthly averages as the IMF publishes them; the atlas packs them into a file and changes no value, and reads
          the unit of cobalt as US dollars per tonne (the IMF's code says per pound, its description says USD/ton). The series are read by hand from the IMF's
          data service; the IMF's terms of use apply and the atlas offers no download of these series (terms to be confirmed): see the table above.
        </li>
        <li>
          <b>Exchange rates.</b> European Central Bank, euro foreign exchange reference rates,{' '}
          <Ext href={sources.value['ecb-fx']?.url ?? 'https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html'}>ecb.europa.eu</Ext>
. The ECB allows free use of the information on its website, with the ECB cited as the source and any modification stated. The currency choice of the price
          explorer converts monthly prices in US dollars at the monthly average of the ECB&apos;s daily rates (for a currency other than the euro, the quotient of two
          monthly averages). The atlas modified the rates, and each converted line says so.
        </li>
        <li>
          <b>Metallurgical coal unit value.</b> The annual export unit value of metallurgical coal of the United States, from the U.S. Energy Information
          Administration's coal data (series COAL.EXPORT_PRICE.MET-TOT-TOT.A, which the EIA titles an export price; exports declared to the U.S. Census Bureau), all
          destinations and terminals together. It is not a market price: the sources the atlas reads give no benchmark quotation of metallurgical coal.
        </li>
        <li>
          <b>Chokepoint traffic.</b> IMF PortWatch, <Ext href="https://portwatch.imf.org/">portwatch.imf.org</Ext>
          {lic('portwatch') ? `. ${lic('portwatch')}` : ''}.
        </li>
        <li>
          <b>Weekly export inspections.</b> Source: USDA Agricultural Marketing Service, Federal Grain Inspection Service, Export Grain Inspection reports. The atlas
          sums the certificates by grain and week, shows no row, destination or port, and offers no download (terms to be confirmed); the AMS web site&apos;s
          statement that its information may be distributed or copied is read as covering this publication.
        </li>
        <li>
          <b>Canal authorities.</b> Panama Canal Authority and Suez Canal Authority: dated facts and links to the pages named on the passage pages; nothing is
          copied; terms to be confirmed.
        </li>
        <li>
          <b>Port traffic.</b> The daily port table of IMF PortWatch, <Ext href={sources.value['portwatch-port-traffic']?.url ?? 'https://portwatch.imf.org/'}>portwatch.imf.org</Ext>.
          {credit('portwatch-port-traffic') ? ` Credit: ${credit('portwatch-port-traffic')}.` : ''} The weekly sums of the "Weekly port traffic" block of a port
          page are the atlas's own: PortWatch's daily port calls and its estimated tonnes added into weeks (Monday to Sunday, complete weeks only), the ship
          types added by the atlas, the tonnes rounded. The tonnes are PortWatch's estimates, made from each ship's size and draught, and are not a port
          statistic; no daily figure, vessel or position is kept. The IMF's terms of use apply (see the table above).
        </li>
        <li>
          <b>Wikipedia.</b> Figures and notes credited to Wikipedia (infrastructure assets, companies, events, vessel classes, chokepoint
          limits and proved reserves of oil and gas) are adapted from English Wikipedia articles, written by Wikipedia contributors and licensed{' '}
          <Ext href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</Ext>. Changes were made: passages were shortened and
          rewritten, figures converted to the atlas's units, and entries combined with other sources. Each entry links its article, and the files
          that contain this material are shared under the same licence (see <Ext href={`${DOC}NOTICE.md`}>NOTICE.md</Ext>).
        </li>
        <li>
          <b>OpenStreetMap.</b> © <Ext href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</Ext>. The coordinates of a
          few infrastructure assets are taken from OpenStreetMap, available under the{' '}
          <Ext href="https://opendatacommons.org/licenses/odbl/1-0/">Open Database License 1.0</Ext> (the assets are listed in{' '}
          <Ext href={`${DOC}NOTICE.md`}>NOTICE.md</Ext>).
        </li>
        <li>
          <b>Port facts.</b> The "World Port Index" block of a port page is{' '}
          <Ext href={sources.value['nga-wpi']?.url ?? 'https://msi.nga.mil/Publications/WPI'}>World Port Index (Publication 150)</Ext>, published by the
          US National Geospatial-Intelligence Agency: depths, maximum vessel sizes and other facts as the publication lists them, shown with the entry's
          name and number. The agency gives no warranty on their accuracy, and they are not for navigation. The terms of use of the file are to be
          confirmed (see <Ext href={`${DOC}NOTICE.md`}>NOTICE.md</Ext>); the atlas shows the figures with their source and a link, and offers no download of them.
        </li>
        <li>
          <b>Baltic Exchange.</b> Commodity Flows Atlas is not affiliated with, sponsored by or endorsed by the Baltic Exchange. The benchmark
          route definitions and the standard vessels are the Baltic Exchange's: the atlas states them as facts, in its own words, with a link to
          the Baltic Exchange page. Index values and rate assessments are proprietary and are never shown.
        </li>
        <li>
          <b>Freight indicators.</b> The deep-sea freight producer price index is a U.S. Bureau of Labor Statistics series. Until the BLS API has
          returned every year, the older years are the copy taken earlier through the FRED® API, which the Federal Reserve Bank of St. Louis does
          not endorse or certify; the note of the series names those years. The index of global real economic activity is published by the Federal Reserve Bank of Dallas (Kilian 2009, 2019).
          Federal Reserve Bank of New York, Global Supply Chain Pressure Index, https://www.newyorkfed.org/research/policy/gscpi: the GSCPI is not
          an official estimate of the New York Fed or the Federal Reserve System.
        </li>
        <li>
          <b>No endorsement.</b> The use of data from the U.S. Bureau of Labor Statistics, the International Monetary Fund, the Food and
          Agriculture Organization of the United Nations, the U.S. National Geospatial-Intelligence Agency or any other publisher listed here
          does not mean that they endorse, sponsor or approve the atlas. The name of the National Geospatial-Intelligence Agency names the
          publisher of a figure and is never used to suggest that the agency or the United States Government endorses the atlas.
        </li>
      </ul>
    </>
  );
}

// ---------------------------------------------------------------- data freshness

const HEALTH_BADGE: Record<Freshness['health'], string> = { ok: 'badge-ok', retrying: '', stale: 'badge-warn', failing: 'badge-warn', manual: '', unconfigured: '' };

function FreshnessTabView(props: { status: StatusView | null; failed: boolean; vintages: Record<string, string>; changes: Changes | null | undefined; alerts: Alert[] }) {
  const st = props.status;
  const name = (id: string) => sources.value[id]?.name ?? id;
  // the series that no scheduled job reads carry the day they were fetched (`read` of their entry in the price index: the IMF's prices)
  const [unread, setUnread] = useState<PriceMeta[]>([]);
  useEffect(() => {
    let live = true;
    loadPriceIndex().then((idx) => live && setUnread(idx.filter((m) => m.read)), () => undefined);
    return () => {
      live = false;
    };
  }, []);
  const alike = new Map<string, PriceMeta[]>();
  for (const m of unread) alike.set(`${m.s} ${m.read} ${m.end}`, [...(alike.get(`${m.s} ${m.read} ${m.end}`) ?? []), m]);
  return (
    <>
      <p>
        Scheduled jobs check each source and rebuild the data: prices, the US grain export inspections, chokepoint traffic and port traffic every week, the annual statistics and the monthly customs statistics every month (FAOSTAT and WNA about every 80 days). A
        source is marked stale when its last check, or its latest data, is later than that rhythm allows.
      </p>
      {props.failed ? (
        <p class="about-empty">The update status could not be loaded. Try again later.</p>
      ) : !st ? (
        <Skeleton lines={5} />
      ) : st.rows.length === 0 ? (
        <p class="about-empty">No scheduled job has reported yet.</p>
      ) : (
        <>
          <FamilySummary status={st} vintages={props.vintages} alerts={props.alerts} />
          <table class="about-table about-fresh">
            <thead>
              <tr>
                <th scope="col">Source</th>
                <th scope="col">Data to</th>
                <th scope="col">Last successful update</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {st.rows.map((r) => {
                const shown = r.sources.map((s) => props.vintages[s]).filter(Boolean);
                // annual sources: the year the published figures carry, read from the figures themselves
                const to = r.dataTo ?? (shown.length ? [...new Set(shown.map((v) => fmtDate(v)))].join(', ') : null);
                return (
                  <tr key={r.key} data-source={r.key} data-health={r.health}>
                    <th scope="row">
                      {r.sources.map((s) => (
                        <span class="about-src-name" key={s}>
                          {name(s)}
                        </span>
                      ))}
                    </th>
                    <td data-label="Data to">
                      <span class="num">{to ?? 'Not dated'}</span>
                      {r.release && <small>{r.release}</small>}
                    </td>
                    <td data-label="Last successful update">
                      <span class="num">{r.checked ? fmtDate(r.checked) : 'Never'}</span>
                    </td>
                    <td data-label="Status">
                      <span class={`badge ${HEALTH_BADGE[r.health]}`}>{HEALTH_LABEL[r.health]}</span>
                      {r.why && <small>{r.why}</small>}
                      {r.retrying && <small>The last check did not complete. The site keeps the last good data.</small>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p class="about-foot-note">
            {st.rebuilt && <>Commodity pages and country profiles rebuilt on {fmtDate(st.rebuilt)}. </>}
            {st.updated && <>Status recorded on {fmtDate(st.updated)}. </>}
            Sources without a scheduled job (infrastructure, companies, vessel classes, events) are entered by hand: their year is shown with each
            figure.
          </p>
        </>
      )}
      {[...alike].map(([key, list]) => (
        <p class="about-foot-note" key={key} data-unread={list[0].s}>
          {fetchedSentence(shortSource(list[0].s), list.map((m) => m.name.split(',')[0].toLowerCase()), fmtDate(list[0].read), fmtDate(list[0].end))}
        </p>
      ))}
      <Calendar changes={props.changes} fetched={Object.fromEntries(unread.map((m) => [m.s, m.read!]))} />
      <p class="about-foot-note">
        The same news, as they come: <a href="changes.atom" type="application/atom+xml">Atom feed</a> of the weekly digest.
      </p>
      {(BUILD.commit || BUILD.date) && (
        <p class="about-foot-note">
          Site build:{' '}
          {BUILD.commit && (
            <>
              commit{' '}
              <Ext href={`${REPO}/commit/${BUILD.commit}`}>
                <span class="num">{BUILD.commit}</span>
              </Ext>
            </>
          )}
          {BUILD.commit && BUILD.date && ', '}
          {BUILD.date && fmtDate(BUILD.date)}.
        </p>
      )}
    </>
  );
}

// ---------------------------------------------------------------- method

function MethodTabView() {
  return (
    <>
      <h3>How the figures are made</h3>
      <ul>
        <li>Trade flows between countries come from CEPII BACI, which reconciles the customs declarations of exporters and importers, except those of metallurgical coal (EIA and the Queensland Government, by destination). Quantities are in tonnes.</li>
        <li>
          Each flow is classed from coastlines, land borders and lists of exceptions given in the methodology: by sea, by sea through a foreign port
          (for a landlocked country), by sea and overland when the split is not known, or overland. Only the first two count as seaborne. Between two mainland
          countries of the European Union, the part by sea of each year comes from Eurostat's port statistics; a cargo they do not cover reads "sea or land not
          known" and no ship is drawn for it.
        </li>
        <li>
          The latest months of some lanes are the monthly customs statistics of one reporting country, as that country declares them, in net mass and all
          modes of transport; they are shown beside the yearly CEPII BACI figure and never added to it. A sum is the sum of the months that have a record, with
          the number of months it holds when that is under twelve; a month with no record is never a zero. The exports of the United States are domestic
          exports: goods of foreign origin shipped out again are not counted. Where the Census Bureau gives a volume in place of a mass, the atlas converts
          it to tonnes and labels the result an Atlas estimate. UN Comtrade marks part of the net weights of India as its own estimates, and the block says
          how large that part is.
        </li>
        <li>
          Sea lanes and benchmark routes follow the shortest path on Eurostat's SeaRoute network between typical ports, an Atlas assumption, and keep
          a vessel class out of the canals and straits it cannot use. Where nothing decides between several coasts or passages, the lane lists them.
          Distances and laden days are computed, not measured.
          The year printed with a distance is the date of the package's changelog for the edition used; the package states no date for the network itself.
        </li>
        <li>The vessel classes shown on a lane are the typical ones for the cargo and the ports. They are not measured shares.</li>
        <li>
          Atlas corridors are freight routes that the atlas generates from the customs pairs table: the ports, vessel class, distance and passages of the
          largest pair of each corridor. They are not market benchmarks.
        </li>
        <li>
          The voyage calculator of a route page is a calculation on figures the visitor types. It starts from the distance and the speed of the page, with
          the fuel of the Baltic standard vessel at that speed. It is not a market rate and not a Baltic Exchange assessment, and nothing typed is saved.
        </li>
        <li>
          Estimates computed by the atlas, such as route and chokepoint shares, are labelled "Atlas estimate". So is a tonnage that customs data lack and
          the atlas computed from the declared value, or (LPG from the United States to Mexico) from a volume in the United States' own export statistics; it is shown to two significant digits.
        </li>
        <li>
          Sums and ratios of one source's own published figures, such as the weekly averages and the changes against a year earlier of IMF PortWatch's traffic, are not estimates: they keep the
          source's credit and say "data adapted".
        </li>
        <li>When sources disagree, the official or primary source is shown and the difference is noted.</li>
      </ul>
      <h3>Known limits</h3>
      <ul>
        <li>Customs codes do not separate thermal from metallurgical coal, and the trade series has a single code for all refined petroleum products.</li>
        <li>Origins are as declared. Crude from sanctioned origins may appear under another origin or not be recorded; see the note on each lane.</li>
        <li>Pipeline gas tonnage in customs data is often estimated from value and can be far too low.</li>
        <li>Chokepoint shares computed by the atlas are an Atlas estimate in two figures. {ESTIMATE_DEFINITION}</li>
        <li>Infrastructure is a selection of major mines, fields, refineries, terminals, pipelines and ports, not a complete register.</li>
        <li>
          The lanes, routes, assets and country fills are drawn on a canvas and cannot be reached one by one with a keyboard or a screen
          reader. The same lanes, routes, assets, passages and countries are listed on their own pages.
        </li>
        <li>
          The map follows Natural Earth's default boundaries; the trade flows between countries follow the customs codes of CEPII BACI, except those
          of metallurgical coal (EIA and the Queensland Government, by destination), and do not change with the map. A territory that the customs
          data have no code for has no customs trade flow under its own name.
        </li>
      </ul>
      <h3>Read more</h3>
      <ul class="about-links">
        <li>
          <Ext href={`${DOC}METHODOLOGY.md`}>Methodology</Ext>
          <small>Every rule and assumption, in full</small>
        </li>
        <li>
          <Ext href={`${DOC}DATA_SOURCES.md`}>Data sources</Ext>
          <small>How each source is fetched and what it is used for</small>
        </li>
        <li>
          <Ext href={REPO}>Source code and data</Ext>
          <small>The repository on GitHub</small>
        </li>
        <li>
          <ReportLink about>
            Report an error<span aria-hidden="true"> ↗</span>
          </ReportLink>
          <small>Open an issue on GitHub</small>
        </li>
      </ul>
    </>
  );
}

// ---------------------------------------------------------------- third-party notices

// Licence and copyright line of each bundled package, as stated in its own LICENSE file.
const THIRD_PARTY: { name: string; url: string; licence: string; holder: string }[] = [
  { name: 'MapLibre GL JS', url: 'https://github.com/maplibre/maplibre-gl-js', licence: 'BSD 3-Clause', holder: 'MapLibre contributors' },
  { name: 'Preact', url: 'https://github.com/preactjs/preact', licence: 'MIT', holder: 'Jason Miller' },
  { name: 'Preact Signals', url: 'https://github.com/preactjs/signals', licence: 'MIT', holder: 'Preact Team' },
  { name: 'uPlot', url: 'https://github.com/leeoniya/uPlot', licence: 'MIT', holder: 'Leon Sorokin' },
  { name: 'topojson-client', url: 'https://github.com/topojson/topojson-client', licence: 'ISC', holder: 'Michael Bostock' },
  { name: 'Inter Tight (font)', url: 'https://github.com/rsms/inter-tight', licence: 'SIL Open Font License 1.1', holder: 'The Inter Project Authors' },
  { name: 'Source Serif 4 (font)', url: 'https://github.com/adobe-fonts/source-serif', licence: 'SIL Open Font License 1.1', holder: 'Adobe Systems Incorporated' },
];

function NoticesTabView() {
  return (
    <>
      <h3>Licences of the atlas</h3>
      <ul class="about-terms">
        <li>
          <b>Code:</b> MIT. It covers the source code, not the data files.
        </li>
        <li>
          <b>The atlas's own derived figures</b> (source id <code>atlas</code>, "Atlas estimate"): CC BY 4.0. Credit: "Commodity Flows Atlas".
        </li>
        <li>
          <b>Third-party data:</b> each dataset keeps the licence of its source, listed under Sources.
        </li>
        <li>
          <b>Material adapted from Wikipedia:</b> CC BY-SA 4.0, shared under the same licence.
        </li>
      </ul>
      <p>
        Full terms, credits and the list of files each licence covers: <Ext href={`${DOC}LICENSE`}>LICENSE</Ext> and{' '}
        <Ext href={`${DOC}NOTICE.md`}>NOTICE.md</Ext> in the repository.
      </p>
      <h3>Libraries and fonts</h3>
      <p>The site is built with these open-source libraries and fonts. The fonts are served from this site through the Fontsource packages.</p>
      <table class="about-table about-third">
        <thead>
          <tr>
            <th scope="col">Component</th>
            <th scope="col">Licence</th>
            <th scope="col">Copyright</th>
          </tr>
        </thead>
        <tbody>
          {THIRD_PARTY.map((t) => (
            <tr key={t.name}>
              <th scope="row">
                <Ext href={t.url}>{t.name}</Ext>
              </th>
              <td data-label="Licence">{t.licence}</td>
              <td data-label="Copyright">{t.holder}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Full licence texts: <Ext href={`${DOC}THIRD-PARTY-NOTICES.md`}>THIRD-PARTY-NOTICES.md</Ext> in the repository.
      </p>
    </>
  );
}

// ---------------------------------------------------------------- window

export default function AboutDialog() {
  const ref = useRef<HTMLDialogElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const tab = aboutTab.value ?? 'about';
  const [status, setStatus] = useState<StatusView | null>(null);
  const [failed, setFailed] = useState(false);
  const [vintages, setVintages] = useState<Record<string, string>>({});
  const [changes, setChanges] = useState<Changes | null | undefined>(undefined);
  const [alerts, setAlerts] = useState<Alert[]>([]);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    // a modal <dialog> keeps the focus inside and makes the page behind it inert
    if (!d.open) d.showModal();
    d.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]')?.focus();
    let live = true;
    loadStatus().then(
      (s) => live && setStatus(s),
      () => live && setFailed(true),
    );
    loadVintages().then((v) => live && setVintages(v));
    loadChanges().then(
      (c) => live && setChanges(c),
      () => live && setChanges(null),
    );
    load<Alert[]>('freight/alerts.json').then((a) => live && setAlerts(a), () => undefined);
    return () => {
      live = false;
      if (d.open) d.close();
    };
  }, []);

  useEffect(() => {
    body.current?.scrollTo(0, 0);
  }, [tab]);

  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Tab') {
      // wrap at both ends, so the focus never leaves for the browser's own controls
      const stops = [...(ref.current?.querySelectorAll<HTMLElement>('a[href], button, [tabindex="0"]') ?? [])];
      const edge = e.shiftKey ? stops[0] : stops[stops.length - 1];
      if (stops.length && document.activeElement === edge) {
        e.preventDefault();
        (e.shiftKey ? stops[stops.length - 1] : stops[0]).focus();
      }
      return;
    }
    if (e.key !== 'Escape') return;
    // handled here so the panels behind the window stay as they are
    e.preventDefault();
    e.stopPropagation();
    closeAbout();
  };

  const onTabKey = (e: KeyboardEvent) => {
    const i = TABS.findIndex((t) => t.id === tab);
    const to =
      e.key === 'ArrowRight' ? (i + 1) % TABS.length : e.key === 'ArrowLeft' ? (i + TABS.length - 1) % TABS.length : e.key === 'Home' ? 0 : e.key === 'End' ? TABS.length - 1 : -1;
    if (to < 0) return;
    e.preventDefault();
    aboutTab.value = TABS[to].id;
    document.getElementById(`about-tab-${TABS[to].id}`)?.focus();
  };

  return (
    <dialog
      ref={ref}
      class="about"
      aria-labelledby="about-title"
      onKeyDown={onKey}
      onCancel={(e) => {
        e.preventDefault();
        closeAbout();
      }}
      onClose={closeAbout}
      onClick={(e) => {
        // a click on the backdrop lands on the dialog element itself
        if (e.target === ref.current) closeAbout();
      }}
    >
      <div class="about-box">
        <header class="about-head">
          <h2 id="about-title">About Commodity Flows Atlas</h2>
          <button class="about-close" onClick={closeAbout} aria-label="Close">
            <CloseIcon />
          </button>
        </header>
        <div class="about-tabs" role="tablist" aria-label="Sections" onKeyDown={onTabKey}>
          {TABS.map((t) => (
            <button
              key={t.id}
              id={`about-tab-${t.id}`}
              role="tab"
              class="about-tab"
              aria-selected={t.id === tab}
              aria-controls="about-panel"
              tabIndex={t.id === tab ? 0 : -1}
              onClick={() => (aboutTab.value = t.id)}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div class="about-body" id="about-panel" role="tabpanel" aria-labelledby={`about-tab-${tab}`} tabIndex={0} ref={body}>
          {tab === 'about' ? (
            <AboutTabView changes={changes} />
          ) : tab === 'guide' ? (
            <AboutGuide />
          ) : tab === 'sources' ? (
            <SourcesTabView status={status} vintages={vintages} />
          ) : tab === 'freshness' ? (
            <FreshnessTabView status={status} failed={failed} vintages={vintages} changes={changes} alerts={alerts} />
          ) : tab === 'quality' ? (
            <QualityTabView />
          ) : tab === 'method' ? (
            <MethodTabView />
          ) : (
            <NoticesTabView />
          )}
        </div>
        <footer class="about-foot">
          <ReportLink about>
            Report an error<span aria-hidden="true"> ↗</span>
          </ReportLink>
          <Ext href={`${DOC}METHODOLOGY.md`}>Methodology</Ext>
          <Ext href={REPO}>Source code</Ext>
          <BuiltBy class="about-by" />
        </footer>
      </div>
    </dialog>
  );
}
