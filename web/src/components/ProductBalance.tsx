/**
 * Products by country of the Refined products page (data/commodities/products/<id>.json, loaded on demand): demand by product of the
 * 25 largest consumers and the world, EIA's own figures with the clean share of each row (the atlas's grouping, never a source's).
 * Nothing is printed while the file loads or when it is absent; a product EIA has no series for is "no figure", never a zero.
 */
import type { DemandBlock, ProductsFile } from '../types';
import { commodityMeta, countryName, isCountry, loadOptional } from '../lib/data';
import { fmt } from '../lib/format';
import { select } from '../lib/store';
import { FoldWait, Section, SourceLine } from './ui';
import { useLoaded } from './views/shared';
import { CsvAction } from './CsvAction';
import { downloadProducts } from '../lib/blockCsv';
import { CLEAN_TITLE, COL_HEAD, JET_TITLE, NARROW_LINE, PRODUCT_PAGES, cleanShare, colName, csvTitle, figureText, shareText, slateLine, totalTitle } from '../lib/products';
import '../styles/products.css';

/** A head that holds a slash ("Jet/kero") may break after it: a column of 30 px is narrower than the word in capitals. */
const headText = (t: string) => t.split('/').flatMap((part, i, all) => (i < all.length - 1 ? [part, '/', <wbr />] : [part]));

/** The demand table: the world first (EIA's own figure, not the sum of the rows), then the countries, largest first. */
export function Demand({ id, f, b }: { id: string; f: ProductsFile; b: DemandBlock }) {
  const lines = [{ c: '', name: 'World', v: b.world, n: undefined }, ...b.rows.map((r) => ({ c: r.c, name: countryName(r.c), v: r.v, n: r.n }))];
  const products = f.products;
  return (
    <>
      <h4 class="route-sub">Demand by product, {b.y}</h4>
      <div class="prp-table" role="table" aria-label={`Oil demand by product, ${b.u}, ${b.y}`}>
        <div class="prp-row prp-head" role="row">
          <span role="columnheader">{b.u}</span>
          {b.cols.map((k) => (
            <span role="columnheader" class={`prp-${k}`} key={k} title={k === 'jet' ? `${colName(k, products)}: ${JET_TITLE}` : colName(k, products)} aria-label={colName(k, products)}>
              {headText(COL_HEAD[k] ?? k)}
            </span>
          ))}
          <span role="columnheader" class="prp-clean" title={CLEAN_TITLE} aria-label={CLEAN_TITLE}>
            Clean
          </span>
        </div>
        {lines.map((l) => (
          <div class={`prp-row${l.c ? '' : ' prp-world'}`} role="row" key={l.c || 'world'}>
            <span class="prp-name" role="rowheader" title={l.name}>
              {l.c && isCountry(l.c) ? (
                <button class="prp-link" onClick={() => select({ kind: 'country', id: l.c })}>
                  {l.name}
                </button>
              ) : (
                l.name
              )}
            </span>
            {b.cols.map((k) => {
              const v = l.v[k];
              return (
                <span role="cell" class={`prp-cell prp-${k}${v == null ? ' prp-none' : ''}${k === 'total' ? ' prp-total' : ''}`} key={k} title={k === 'total' ? totalTitle(l.v, b.cols, products, b.u, fmt) : l.n?.[k]}>
                  {figureText(v, fmt)}
                </span>
              );
            })}
            <span role="cell" class={`prp-cell prp-clean${cleanShare(l.v) == null ? ' prp-none' : ''}`} title={CLEAN_TITLE}>
              {shareText(cleanShare(l.v))}
            </span>
          </div>
        ))}
      </div>
      <SourceLine s={b.s} y={b.y} n={b.n} />
      <div class="muted small prp-note">{slateLine(b, products)}</div>
      <div class="muted small prp-note prp-narrow">{NARROW_LINE}</div>
      <div class="lt-foot">
        <CsvAction sources={[b.s]} onClick={() => downloadProducts(commodityMeta(id)?.name ?? id, 'Demand by product', b, products)} title={csvTitle(b)} />
      </div>
    </>
  );
}

/** The block of one commodity page: nothing for a page that has no products file, nothing while it loads. */
export function ProductBalance({ id }: { id: string }) {
  const f = useLoaded<ProductsFile>(() => (PRODUCT_PAGES.has(id) ? loadOptional<ProductsFile>(`commodities/products/${id}.json`) : Promise.resolve(null)), [id]);
  if (f === undefined && PRODUCT_PAGES.has(id)) return <FoldWait />;
  if (!f?.demand) return null;
  return (
    <Section fold title="Products by country" aside={<span class="year-tag">latest: {f.demand.y}</span>}>
      <Demand id={id} f={f} b={f.demand} />
    </Section>
  );
}
