// The selected row of a hunt, expanded (issue #226, A22.3.4, A22.3.5, A22.3.6, A22.8): a heading
// ("Candidate V7", "Row V7" under Measured only), the facts line, the evidence list, every check in
// words and with a shape, the catalogue matches with their version and date, at most one caution,
// the rates (or why there are none), the chart, and the actions. Every value keeps its provenance
// tag (D-02). All wording comes from huntWords.ts and every hide decision from measuredView.ts; this
// file only lays the pieces out. The actions are callbacks: nothing here submits anything.
import { useId, type ReactNode, type Ref } from 'react';
import { EstimatedBadge, ProvenanceBadge } from '@/app/Badge';
import { Alert } from '@/app/area/areaBits';
import type { HuntCheck, HuntEvidence, HuntId, HuntRow, HuntTag } from '@/contract';
import { SeriesChart } from './charts/SeriesChart';
import {
  catalogueName,
  checkWords,
  completenessWords,
  falseCandidatesWords,
  matchWords,
  missingLines,
  ratesNotMeasuredWords,
  rowHeading,
  uncheckedWords,
} from './huntWords';
import { viewRow } from './measuredView';

/** The chart's name per hunt (A22.3.5). Neutral: no model curve is promised, Measured only hides it. */
const CHART_TITLE: Record<HuntId, string> = {
  variables: 'Brightness folded on the period',
  cold_worlds: 'SPHEREx spectrum',
  asteroids: 'Track and reflectance spectrum',
  runaways: 'Speeds across the patch',
  ir_excess: 'Brightness by wavelength',
  dimmers: 'Light curve around the dip',
  active_asteroids: 'Brightness from the centre outward',
  slow_movers: 'Limit reached per rate',
  transients: 'Brightness over time',
  dark_companions: 'Orbit on the sky',
};

const TAG_MEANING: Record<Exclude<HuntTag, 'measured'>, string> = {
  derived: 'Estimated: worked out from the measurements.',
  model_dependent: 'Estimated: depends on a model or an assumption.',
};

/**
 * The D-02 badge of one value. Measured is a plain tag; Estimated is the keyboard-reachable
 * badge, which opens the method or assumption as visible text.
 */
export function TagBadge({ tag, tooltip }: { tag: HuntTag; tooltip?: string }) {
  if (tag === 'measured') return <ProvenanceBadge tag="measured" tooltip={tooltip} />;
  return <EstimatedBadge tooltip={tooltip ?? TAG_MEANING[tag]} />;
}

/** One evidence value: "0.4127 d ± 0.0001". The unit `fraction` is a bare number. */
function valueText(e: HuntEvidence): string {
  const unit = e.unit && e.unit !== 'fraction' ? ` ${e.unit}` : '';
  const unc = e.uncertainty !== undefined ? ` ± ${e.uncertainty}` : '';
  return `${e.value}${unit}${unc}`;
}

/** The method (derived) or assumption (model dependent) behind a value, for the badge. */
function basis(e: HuntEvidence): string | undefined {
  const text = [e.method, e.assumption].filter(Boolean).join('. ');
  return text || undefined;
}

function CheckMark({ result }: { result: HuntCheck['result'] }) {
  const common = {
    viewBox: '0 0 24 24',
    width: 16,
    height: 16,
    'aria-hidden': true,
    focusable: false,
    fill: 'none',
    strokeWidth: 2.2,
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
  } as const;
  if (result === 'pass')
    return (
      <svg {...common} stroke="var(--ok)" data-icon="pass">
        <path d="m5 12.5 4.5 4.5L19 7.5" />
      </svg>
    );
  if (result === 'fail')
    return (
      <svg {...common} stroke="var(--fail)" data-icon="fail">
        <path d="M6 6l12 12M18 6 6 18" />
      </svg>
    );
  return (
    <svg {...common} stroke="var(--muted)" data-icon="not_run">
      <circle cx="12" cy="12" r="7" strokeDasharray="3 3" />
    </svg>
  );
}

function Section({
  title,
  children,
  testId,
}: {
  title: string;
  children: ReactNode;
  testId?: string;
}) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="grid gap-2" data-testid={testId}>
      <h4 id={id} className="m-0 text-xs font-medium uppercase tracking-[0.1em] text-muted">
        {title}
      </h4>
      {children}
    </section>
  );
}

/**
 * The footer lines of A22.3.4, always present: completeness at this row's S/N, the false-candidate
 * rate, then the hunt version and the calibration id. A row with no table says why, in words, and
 * never shows a rate (A22.3.6). Under Measured only rates are Estimated and so are not shown.
 */
export function RatesFooter({
  row,
  measuredOnly,
}: {
  row: Pick<HuntRow, 'rates' | 'missing' | 'hunt_version'>;
  measuredOnly: boolean;
}) {
  const rates = measuredOnly ? null : row.rates;
  const completeness = completenessWords(rates);
  const purity = falseCandidatesWords(rates);
  const calibration =
    rates?.completeness?.calibration_id ?? rates?.false_candidates?.calibration_id;
  const lines = [completeness, purity].flatMap((l) => (l ? [l] : []));
  return (
    <footer className="grid gap-1.5 text-[13px] text-muted" data-testid="row-footer">
      {measuredOnly ? (
        <p className="m-0" data-testid="rates-hidden">
          Completeness and false-candidate rates are Estimated, so Measured only hides them.
        </p>
      ) : lines.length === 0 ? (
        <p className="m-0" data-testid="rates-none">
          {ratesNotMeasuredWords(row.missing)}
        </p>
      ) : (
        lines.map((l) => (
          <p key={l.line} className="m-0 grid gap-0.5" data-testid="rate-line">
            <span className="flex flex-wrap items-center gap-2 text-fg">
              <span className="tabular-nums">{l.line}</span>
              <TagBadge tag={l.tag} tooltip={l.detail} />
            </span>
            <span>{l.detail}</span>
          </p>
        ))
      )}
      <p className="m-0 tabular-nums" data-testid="row-version">
        Hunt version {row.hunt_version}
        {calibration ? ` · Calibration ${calibration}` : ' · No calibration table for this row'}
      </p>
    </footer>
  );
}

export interface RowCardProps {
  /** The row in full, as the server sent it; Measured only is applied here by `viewRow`. */
  row: HuntRow;
  /** The honesty toggle at Measured only (D-21, R-11). */
  measuredOnly: boolean;
  /** Export: the default action. Disabled while no callback is given. */
  onExport?: (row: HuntRow) => void;
  /** A verified route the row carries (R-4). The card submits nothing; the caller decides. */
  onRoute?: (routeId: string, row: HuntRow) => void;
  /** The heading takes focus when a row is selected (R9); the caller holds the ref. */
  headingRef?: Ref<HTMLHeadingElement>;
}

export function RowCard({ row: raw, measuredOnly, onExport, onRoute, headingRef }: RowCardProps) {
  const row = viewRow(raw, measuredOnly);
  const headingId = useId();
  const heading = rowHeading(row.row_id, row.status);
  const unchecked = row.status === 'unchecked';
  const matchLines = row.matches.map((m) => ({ m, words: matchWords(m) }));
  // A query that failed is said once as "Not checked against X"; the same code in `missing` adds nothing.
  const shown = new Set(matchLines.map((l) => l.words.text));
  const missing = missingLines(row.missing.filter((c) => c.split(':')[2] !== 'calibration')).filter(
    (l) => !shown.has(l),
  );
  return (
    <article
      aria-labelledby={headingId}
      className="grid gap-4 border-t border-line pt-4"
      data-testid="row-card"
      data-row={row.row_id}
      data-status={row.status ?? 'hidden'}
    >
      <header className="grid gap-1">
        <h3
          id={headingId}
          ref={headingRef}
          tabIndex={-1}
          className="m-0 text-[15.5px] font-semibold text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          data-testid="row-heading"
        >
          {heading}
        </h3>
        {row.facts && (
          <p className="m-0 text-[13.5px] text-muted tabular-nums" data-testid="row-facts">
            {row.facts}
          </p>
        )}
      </header>

      {row.evidence.length > 0 && (
        <Section title="Evidence" testId="row-evidence">
          <dl className="sx-live-facts m-0" data-testid="row-evidence-list">
            {row.evidence.map((e) => (
              <div key={e.key} className="contents" data-key={e.key} data-tag={e.tag}>
                <dt>{e.label}</dt>
                <dd className="flex flex-wrap items-center gap-x-2 gap-y-1">
                  <span>{valueText(e)}</span>
                  <TagBadge tag={e.tag} tooltip={basis(e)} />
                  {e.probability !== undefined && (
                    <span className="text-muted">p = {e.probability}</span>
                  )}
                  {e.note && <span className="text-muted">{e.note}</span>}
                </dd>
              </div>
            ))}
          </dl>
        </Section>
      )}

      {row.checks.length > 0 && (
        <Section title="Checks" testId="row-checks">
          <ul className="m-0 grid list-none gap-1.5 p-0">
            {row.checks.map((c) => {
              const w = checkWords(c);
              return (
                <li
                  key={c.id}
                  className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[13.5px]"
                  data-check={c.id}
                  data-result={c.result}
                >
                  <CheckMark result={c.result} />
                  <span className="font-medium text-fg">{w.result}</span>
                  <span>{w.label}</span>
                  <TagBadge tag={w.tag} />
                  {c.note && <span className="text-muted">{c.note}</span>}
                </li>
              );
            })}
          </ul>
        </Section>
      )}

      {(matchLines.length > 0 || unchecked || missing.length > 0) && (
        <Section title="Known objects" testId="row-matches">
          <ul className="m-0 grid list-none gap-1.5 p-0 text-[13.5px]">
            {matchLines.map(({ m, words }, i) => (
              <li
                key={`${m.catalogue}-${m.version}-${i}`}
                className="flex flex-wrap items-center gap-x-2 gap-y-1"
                data-result={m.result}
              >
                <span>{words.text}</span>
                <TagBadge tag={words.tag} tooltip={`${catalogueName(m.catalogue)} ${m.version}`} />
                <span className="text-muted">
                  {catalogueName(m.catalogue)} {m.version}
                </span>
              </li>
            ))}
            {missing.map((l) => (
              <li key={l} className="text-muted">
                {l}
              </li>
            ))}
          </ul>
          {unchecked && (
            <p className="m-0 text-[13.5px] text-fg" data-testid="row-unchecked">
              {uncheckedWords(row)}
            </p>
          )}
        </Section>
      )}

      {row.caution && (
        <Alert
          tone="warn"
          title={row.caution.title}
          line={row.caution.line}
          testId="row-caution"
          code={row.caution.code}
        />
      )}

      {raw.series.length > 0 && (
        <SeriesChart
          series={raw.series}
          hunt={raw.hunt}
          measuredOnly={measuredOnly}
          title={CHART_TITLE[raw.hunt]}
        />
      )}

      {row.provenance.length > 0 && (
        <details className="group border-y border-line" data-testid="row-sources">
          <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 rounded-md px-1 text-sm text-fg hover:bg-s2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent [&::-webkit-details-marker]:hidden">
            <span>Where the values come from</span>
            <span className="flex items-center gap-2 text-muted">
              <span className="tabular-nums">{row.provenance.length}</span>
              <svg
                viewBox="0 0 24 24"
                width="16"
                height="16"
                aria-hidden="true"
                focusable="false"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="group-open:rotate-180"
              >
                <path d="m6 9 6 6 6-6" />
              </svg>
            </span>
          </summary>
          <ul className="m-0 grid list-none gap-1.5 p-0 pb-3 pl-1 text-[13px]">
            {row.provenance.map((p, i) => (
              <li
                key={`${p.keys.join(',')}-${i}`}
                className="flex flex-wrap items-center gap-x-2 gap-y-1"
                data-tag={p.tag}
              >
                <TagBadge tag={p.tag} />
                <span className="text-muted">
                  {p.source}
                  {p.release ? ` · ${p.release}` : ''}
                  {p.fetched_at ? ` · fetched ${p.fetched_at.slice(0, 10)}` : ''}
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}

      <RatesFooter row={row} measuredOnly={measuredOnly} />

      <div className="sx-live-btns" data-testid="row-actions">
        <button
          type="button"
          className="sx-btn-outline sx-live-primary max-sm:min-h-11!"
          disabled={!onExport}
          onClick={onExport ? () => onExport(raw) : undefined}
          data-testid="row-export"
        >
          Export
        </button>
        {row.routes.map((r) => (
          <button
            key={r.id}
            type="button"
            className="sx-btn-outline max-sm:min-h-11!"
            disabled={!onRoute}
            onClick={onRoute ? () => onRoute(r.id, raw) : undefined}
            title={`Route checked ${r.verified_at}`}
            data-testid="row-route"
            data-route={r.id}
          >
            Prepare for {catalogueName(r.id)}
          </button>
        ))}
      </div>
    </article>
  );
}
