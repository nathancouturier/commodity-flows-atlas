/** The blocks of the metals pages that cite a figure from a study group's press release (data/reference/metals.json, built from
 *  pipeline/commodities/cited_totals.json): the world totals of the copper, lead and zinc pages, each with its publisher, period and release date, as the
 *  extracts the groups' copyright pages permit for comment or review. No table, no file, nothing stored in the browser. */
import { useEffect, useMemo, useState } from 'preact/hooks';
import { commodityMeta, loadOptional } from '../../lib/data';
import { citedRows, kindWord, kindWords, longDay, newestPeriod, ratioValue, refSource } from '../../lib/reference';
import type { CitedBlock as Block, ReferenceFile } from '../../lib/reference';
import { Section, SourceLine, FoldNote, FoldWait } from '../ui';
import '../../styles/metal-figures.css';
import '../../styles/reference.css';

/** The one file of cited figures, asked for once by the first page that says it has a block. */
let pending: Promise<ReferenceFile | null> | null = null;
function loadReference(): Promise<ReferenceFile | null> {
  if (!pending)
    pending = loadOptional<ReferenceFile>('reference/metals.json').then((f) => {
      if (!f) pending = null; // a failed request is asked again by the next page
      return f;
    });
  return pending;
}

function CitedBlock({ block, file, page }: { block: Block; file: ReferenceFile; page: string }) {
  const src = refSource({ ...file, cited: { [page]: block } }, page);
  const ratio = block.ratio ? ratioValue(block.rows, block.ratio) : null;
  return (
    <Section fold latest title={block.title} aside={`${newestPeriod(block.rows)} · ${kindWords(block.rows).join(', ')}`}>
      <div class="mf-block">
        {block.rows.map((r) => (
          <div class="mf-row rb-row" key={r.id}>
            <span class="mf-name">{r.label}</span>
            <span class="num">
              {r.t ?? r.v.toLocaleString('en-US')} {r.u}
            </span>
            <span class="rb-meta">
              {r.y} · {kindWord(r.kind)}
            </span>
            {r.n && <span class="rb-n">{r.n}</span>}
          </div>
        ))}
        {block.ratio && ratio !== null && (
          <div class="mf-row rb-row mf-other" title="The first figure divided by the second, both from the same release: arithmetic, not an estimate">
            <span class="mf-name">{block.ratio.label}</span>
            <span class="num">{ratio}</span>
            <span class="rb-meta">{block.ratio.n}</span>
          </div>
        )}
        <FoldNote class="src-line" text={block.note ? `${longDay(block.released)} release: ${block.note}` : undefined} />
        {src && <SourceLine s={src.s} y={src.y} n={src.n} />}
      </div>
    </Section>
  );
}

/** The block of the page `id`, when its `has` says so and its release is no older than the block's own age: otherwise nothing is drawn and nothing says so. */
export function ReferenceBlocks({ id }: { id: string }) {
  const has = !!commodityMeta(id)?.has.includes('reference');
  // undefined while the file loads: the block keeps its line until then
  const [file, setFile] = useState<ReferenceFile | null | undefined>(undefined);
  const now = useMemo(() => new Date(), []);
  useEffect(() => {
    let live = true;
    if (has) loadReference().then((f) => live && setFile(f));
    return () => {
      live = false;
    };
  }, [has]);
  if (!has || file === null) return null;
  if (!file) return <FoldWait wrapped={2} />;
  const block = citedRows(file.cited[id], now);
  return block ? <CitedBlock block={block} file={file} page={id} /> : null;
}
