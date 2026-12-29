/**
 * The Unit and the Currency sections of the Options window of the price explorer: for each charted series that has other units, the published
 * unit and the alternatives, with the sentence that states the selected factor, and under them the currency of the prices. The conversion
 * itself is the drawer's (lib/priceUnits.ts); this file only shows the choice. The series colours come in as props, the rest are CSS variables
 * (styles/drawers.css); nothing is stored.
 */
import { CURRENCIES } from '../lib/priceHash';
import { fxSectionText, kindWord, monthLabel, type Alt, type RatesFile } from '../lib/priceUnits';

/** One charted series that has other units. `chosen` is the id of its alternative, or null for the published unit. */
export interface UnitRow {
  id: string;
  name: string;
  color: string;
  /** the published unit */
  from: string;
  alts: Alt[];
  chosen: string | null;
}

/** The Unit section of the window: a line of choices for each charted series that has other units. */
export function PriceUnitRows(props: {
  rows: UnitRow[];
  /** `null`: back to the published unit */
  onChoose: (seriesId: string, altId: string | null) => void;
  /** the unit table is being loaded */
  loading: boolean;
  /** the unit table could not be loaded */
  failed?: boolean;
}) {
  if (!props.rows.length && !props.loading && !props.failed) return null;
  return (
    <div class="pdu-unit">
      <div class="pdu-h">Unit</div>
      {props.loading && <div class="pdu-note">Loading the unit table…</div>}
      {props.failed && <div class="pdu-note">The unit table could not be loaded</div>}
      {props.rows.map((r) => {
        const sel = r.alts.find((a) => a.id === r.chosen);
        const word = sel ? kindWord(sel) : '';
        return (
          <div class="pdu-row" key={r.id} style={{ '--c': r.color }}>
            <div class="pdu-name">
              <i />
              {r.name}
            </div>
            <div class="pdu-opts" role="group" aria-label={`Unit of ${r.name}`}>
              <button class="pdu-opt" aria-pressed={!sel} onClick={() => props.onChoose(r.id, null)}>
                {r.from}, as published
              </button>
              {r.alts.map((a) => (
                <button class="pdu-opt" key={a.id} aria-pressed={sel?.id === a.id} onClick={() => props.onChoose(r.id, a.id)}>
                  {a.u}
                </button>
              ))}
            </div>
            {sel && (
              <div class="pdu-text">
                {sel.text}
                {word ? ` · ${word}` : ''}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

/** The Currency section of the window: the currencies of the ECB's rate file, as published (USD) first, and what a choice does and does not convert. */
export function PriceCurrency(props: {
  /** the table of rates: null until it is read */
  file: RatesFile | null;
  loading: boolean;
  failed: boolean;
  /** the currency in force, or null for US dollars as published */
  applied: string | null;
  onChoose: (code: string | null) => void;
  /** some charted series is a monthly price in US dollars */
  eligible: boolean;
  /** the charted series a currency leaves as they are, and why (daily, annual, another unit) */
  stays: { name: string; why: string }[];
  /** the first month a currency has a rate in the file (YYYY-MM) */
  firstMonth: (code: string) => string | null;
}) {
  const { file } = props;
  const offered = file ? CURRENCIES.filter((c) => props.firstMonth(c)) : [];
  const off = !props.eligible;
  return (
    <div class="pdu-cur">
      <div class="pdu-h">Currency</div>
      {props.loading && <div class="pdu-note">Loading the exchange rates…</div>}
      {props.failed && <div class="pdu-note">Exchange rates could not be loaded</div>}
      {file && (
        <>
          <div class="pdu-opts" role="group" aria-label="Currency">
            <button class="pdu-opt" aria-pressed={!props.applied} disabled={off} title={off ? NO_CCY : undefined} onClick={() => props.onChoose(null)}>
              USD, as published
            </button>
            {offered.map((c) => (
              <button
                class="pdu-opt"
                key={c}
                aria-pressed={props.applied === c}
                disabled={off}
                title={off ? NO_CCY : `ECB rate of ${c} from ${monthLabel(props.firstMonth(c)!)}`}
                onClick={() => props.onChoose(c)}
              >
                {c}
              </button>
            ))}
          </div>
          {props.applied && <div class="pdu-text">{fxSectionText(file)}</div>}
          <div class="pdu-text">Monthly prices in USD are converted; daily and annual series stay in USD.</div>
          {props.stays.length > 0 && (
            <div class="pdu-text">Not converted: {props.stays.map((s) => `${s.name} (${s.why})`).join(', ')}.</div>
          )}
        </>
      )}
    </div>
  );
}

const NO_CCY = 'No charted series is a monthly price in US dollars';
