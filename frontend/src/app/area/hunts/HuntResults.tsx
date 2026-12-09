// Step 4 of Discovery: the results by hunt (issue #226, A22.3.4). A header, the hunt switch (one
// segment per hunt, with its count word), the source and coverage lines, the three totals exactly as
// the reply states them, the provenance line, the rows with their status words, and the selected row
// expanded (RowCard) with the footer lines. A hunt that failed, stopped or was not covered says so
// in words and never shows a zero or "nothing found" (A22.3.6). Under Measured only (R-11, D-21)
// the statuses and totals that come from catalogue matches are hidden (measuredView.ts).
// Fixture data only for now; nothing here reads a store except the Measured-only toggle.
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { ProvenanceBadge } from '@/app/Badge';
import { Alert } from '@/app/area/areaBits';
import { useMeasuredOnly } from '@/app/area/measuredOnly';
import { squaresText } from '@/app/area/scanObjects';
import { PanelCard } from '@/app/shell/PanelCard';
import type { HuntId, HuntRow, HuntRows } from '@/contract';
import {
  candidatesCount,
  coverageLines,
  detectionsWords,
  emptyStateWords,
  huntName,
  huntNotes,
  segmentLabel,
  sourceLine,
  statusWords,
  totalWords,
  unavailableWords,
  type TotalKey,
} from './huntWords';
import {
  shownEvidence,
  shownMissing,
  shownProvenance,
  shownTotals,
  viewSummary,
} from './measuredView';
import { RowCard } from './RowCard';

export interface HuntResultsProps {
  /** The list reply of every hunt to show, in the order of the switch. */
  replies: HuntRows[];
  /** The selected hunt. */
  hunt: HuntId;
  /** The selected row, or null. */
  rowId: string | null;
  /** The selected row in full; shown once it matches `hunt` and `rowId`. */
  row: HuntRow | null;
  /** "Scan · 12.0° × 7.2° · 6 hunts"; a plain count of hunts when not given. */
  subtitle?: string;
  onSelectHunt: (hunt: HuntId) => void;
  onSelectRow: (rowId: string) => void;
  /** The export dialog is out of scope here: this only says Export was pressed. */
  onExport?: (row: HuntRow) => void;
  /** A verified route of the row was pressed; nothing is submitted by this card. */
  onRoute?: (routeId: string, row: HuntRow) => void;
  onClose?: () => void;
}

/** The three tiles of A22.3.4; Not checked and Ruled out join only when the reply has some. */
const TILES: readonly TotalKey[] = ['candidates', 'recovered', 'unsure'];
const EXTRA_TILES: readonly TotalKey[] = ['ruled_out', 'unchecked'];

/** The tile's number and noun, from the one sentence `totalWords` writes ("24 candidates"). */
function splitTile(words: string): { n: string; noun: string } {
  const at = words.indexOf(' ');
  return { n: words.slice(0, at), noun: words.slice(at + 1) };
}

function Tiles({ reply, measuredOnly }: { reply: HuntRows; measuredOnly: boolean }) {
  const shown = shownTotals(reply, measuredOnly);
  const tiles: { key: string; words: string; warn?: boolean }[] = [];
  if (shown.kind === 'detections') {
    const words = detectionsWords(shown.detections);
    if (words) tiles.push({ key: 'detections', words });
  } else {
    for (const key of [...TILES, ...EXTRA_TILES]) {
      const n = shown.totals[key];
      // A total the reply left null is not shown, never a zero. The extras need a count above 0.
      if (n === null || (EXTRA_TILES.includes(key) && n === 0)) continue;
      const words = totalWords(key, n);
      if (words) tiles.push({ key, words, warn: key === 'unchecked' });
    }
  }
  if (tiles.length === 0) return null;
  return (
    <ul
      className="sx-scan-totals m-0 list-none p-0"
      data-testid="hunt-totals"
      data-measured={measuredOnly ? '' : undefined}
    >
      {tiles.map((t) => {
        const { n, noun } = splitTile(t.words);
        return (
          <li key={t.key} className="contents" data-total={t.key}>
            <div data-tone={t.warn ? 'warn' : undefined}>
              <b>{n}</b>
              <span>{noun}</span>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/** Which parts of the selected row are Measured and which Estimated (A22.3.4), D-02 badges. */
function ProvenanceLine({
  reply,
  row,
  measuredOnly,
}: {
  reply: HuntRows;
  row: HuntRow | null;
  measuredOnly: boolean;
}) {
  const groups: { tag: 'measured' | 'derived'; text: string }[] = [];
  if (row) {
    const shown = shownEvidence(row.evidence, measuredOnly);
    const measured = shown.filter((e) => e.tag === 'measured').map((e) => e.label);
    const estimated = shown.filter((e) => e.tag !== 'measured').map((e) => e.label);
    if (measured.length) groups.push({ tag: 'measured', text: measured.join(', ') });
    if (estimated.length) groups.push({ tag: 'derived', text: estimated.join(', ') });
  } else {
    // One group per badge: several sources of the same tag share it (and one React key).
    const bySource = new Map<'measured' | 'derived', string[]>();
    for (const p of shownProvenance(reply.provenance, measuredOnly)) {
      const tag = p.tag === 'measured' ? 'measured' : 'derived';
      bySource.set(tag, [...(bySource.get(tag) ?? []), p.source]);
    }
    for (const [tag, sources] of bySource) groups.push({ tag, text: sources.join('; ') });
  }
  if (groups.length === 0 && !measuredOnly) return null;
  return (
    <div className="sx-scan-provtags" data-testid="hunt-provenance">
      {groups.map((g) => (
        <span key={g.tag}>
          <ProvenanceBadge tag={g.tag} />
          {g.text}
        </span>
      ))}
      {measuredOnly && <span>Estimated values are hidden under Measured only.</span>}
    </div>
  );
}

/** What the live region says when the hunt changes. */
function announceHunt(reply: HuntRows, measuredOnly: boolean): string {
  const un = unavailableWords(reply);
  if (un) return `${huntName(reply.hunt)} ${un.title.toLowerCase()}.`;
  const shown = shownTotals(reply, measuredOnly);
  const lead =
    shown.kind === 'detections'
      ? (detectionsWords(shown.detections) ?? '')
      : candidatesCount(shown.totals.candidates ?? 0);
  return `${huntName(reply.hunt)}: ${lead}.`;
}

export function HuntResults({
  replies,
  hunt,
  rowId,
  row,
  subtitle,
  onSelectHunt,
  onSelectRow,
  onExport,
  onRoute,
  onClose,
}: HuntResultsProps) {
  const measuredOnly = useMeasuredOnly();
  const reply = replies.find((r) => r.hunt === hunt) ?? replies[0];
  const switchId = useId();
  const segRefs = useRef(new Map<HuntId, HTMLButtonElement>());
  const headingRef = useRef<HTMLHeadingElement>(null);
  const focusRow = useRef(false);
  // The live region speaks when the hunt changes, not when the honesty toggle rewords the same hunt.
  const [said, setSaid] = useState({ key: hunt, text: '' });
  if (said.key !== hunt && reply) setSaid({ key: hunt, text: announceHunt(reply, measuredOnly) });
  const shownRow = row && row.hunt === hunt && row.row_id === rowId ? row : null;

  // A row picked by the user takes focus to its heading once the card has it (R9, WCAG 2.4.3).
  useEffect(() => {
    if (focusRow.current && shownRow) {
      focusRow.current = false;
      headingRef.current?.focus({ preventScroll: false });
    }
  }, [shownRow]);

  if (!reply) return null;
  const unavailable = unavailableWords(reply);
  const empty = emptyStateWords(reply, measuredOnly);
  const coverage = unavailable ? [] : coverageLines(reply);
  // A coverage gap is already said under the source line; the notes never repeat it.
  const notes = unavailable
    ? []
    : huntNotes({ ...reply, missing: shownMissing(reply.missing, measuredOnly) }).filter(
        (l) => !coverage.includes(l),
      );

  const onSwitchKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const keys = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp', 'Home', 'End'];
    if (!keys.includes(e.key)) return;
    e.preventDefault();
    const at = replies.findIndex((r) => r.hunt === reply.hunt);
    const last = replies.length - 1;
    const next =
      e.key === 'Home'
        ? 0
        : e.key === 'End'
          ? last
          : e.key === 'ArrowRight' || e.key === 'ArrowDown'
            ? (at + 1) % replies.length
            : (at - 1 + replies.length) % replies.length;
    const target = replies[next];
    if (!target) return;
    onSelectHunt(target.hunt);
    segRefs.current.get(target.hunt)?.focus();
  };

  return (
    <PanelCard
      title="Discovery"
      subtitle={subtitle ?? `Scan · ${replies.length} ${replies.length === 1 ? 'hunt' : 'hunts'}`}
      onClose={onClose ?? (() => undefined)}
      returnFocusTo='[data-testid="tool-area"]'
      testId="area-card"
    >
      <div
        className="sx-live"
        data-testid="hunt-results"
        data-hunt={reply.hunt}
        data-state={reply.state}
        data-measured={measuredOnly ? '' : undefined}
      >
        <p className="sr-only" role="status" aria-live="polite" data-testid="hunt-announce">
          {said.text}
        </p>

        <div
          role="radiogroup"
          aria-label="Hunt"
          id={switchId}
          className="sx-seg sx-seg-wrap"
          onKeyDown={onSwitchKey}
          data-testid="hunt-switch"
        >
          {replies.map((r) => {
            const on = r.hunt === reply.hunt;
            return (
              <button
                key={r.hunt}
                ref={(el) => {
                  if (el) segRefs.current.set(r.hunt, el);
                  else segRefs.current.delete(r.hunt);
                }}
                type="button"
                role="radio"
                aria-checked={on}
                tabIndex={on ? 0 : -1}
                className="max-sm:min-h-11!"
                onClick={() => onSelectHunt(r.hunt)}
                data-testid={`hunt-seg-${r.hunt}`}
              >
                {segmentLabel(r, measuredOnly)}
              </button>
            );
          })}
        </div>

        <div className="sx-area-prov" data-testid="hunt-source">
          <span>{sourceLine(reply)}</span>
          {coverage.map((l) => (
            <span key={l}>{l}</span>
          ))}
        </div>

        {unavailable ? (
          <div data-testid="hunt-unavailable" data-state={reply.state}>
            <Alert
              tone={reply.state === 'failed' ? 'fail' : 'warn'}
              title={unavailable.title}
              line={
                unavailable.reasons.length <= 1
                  ? (unavailable.reasons[0] ?? 'No reason was reported.')
                  : 'The reasons are listed below.'
              }
              testId="hunt-unavailable-alert"
            />
            {unavailable.reasons.length > 1 && (
              <ul className="m-0 mt-2 grid list-none gap-1 p-0 pl-4 text-[13px] text-muted">
                {unavailable.reasons.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <>
            <Tiles reply={reply} measuredOnly={measuredOnly} />
            <ProvenanceLine reply={reply} row={shownRow} measuredOnly={measuredOnly} />
            {notes.length > 0 && (
              <ul
                className="m-0 grid list-none gap-1 p-0 text-[13px] text-muted"
                data-testid="hunt-notes"
              >
                {notes.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
            )}
            {empty && (
              <p className="sx-live-m" data-testid="hunt-empty">
                {empty}
              </p>
            )}
            {reply.rows.length > 0 && (
              <ul
                className="m-0 grid list-none gap-1.5 p-0"
                data-testid="hunt-rows"
                aria-label="Rows of this hunt"
              >
                {reply.rows.map((summary) => {
                  const s = viewSummary(summary, measuredOnly);
                  const status = statusWords(s.status);
                  const on = summary.row_id === rowId;
                  return (
                    <li key={summary.row_id}>
                      <button
                        type="button"
                        className="sx-kr w-full cursor-pointer text-left text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent aria-[current=true]:border-line! aria-[current=true]:bg-ac! aria-[current=true]:text-on-ac max-sm:min-h-11"
                        aria-current={on ? 'true' : undefined}
                        onClick={() => {
                          // The open row does not change, so no effect would run: focus it now.
                          // Otherwise the flag would wait and steal focus from a later change.
                          if (shownRow?.row_id === summary.row_id) headingRef.current?.focus();
                          else focusRow.current = true;
                          onSelectRow(summary.row_id);
                        }}
                        data-testid="hunt-row"
                        data-row={summary.row_id}
                        data-status={s.status ?? 'hidden'}
                      >
                        <b className="sx-kr-num">{summary.row_id}</b>
                        <span className="sx-kr-nm">
                          <span>{s.title}</span>
                          {s.facts && <small>{s.facts}</small>}
                        </span>
                        <span className="sx-scan-where">{squaresText(s.squares)}</span>
                        {status && (
                          <span
                            className="col-span-full text-xs font-medium uppercase tracking-[0.08em] text-muted"
                            title={status.meaning}
                            data-testid="hunt-row-status"
                          >
                            {status.label}
                            <span className="sr-only">. {status.meaning}</span>
                          </span>
                        )}
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
            {rowId && !shownRow && (
              <p className="sx-live-m" role="status">
                Reading the row…
              </p>
            )}
            {shownRow && (
              <RowCard
                row={shownRow}
                measuredOnly={measuredOnly}
                onExport={onExport}
                onRoute={onRoute}
                headingRef={headingRef}
              />
            )}
          </>
        )}

        {!shownRow && (
          <footer className="grid gap-1.5 text-[13px] text-muted" data-testid="row-footer">
            <p className="m-0" data-testid="rates-none">
              {unavailable
                ? 'No rates: this hunt did not run to the end.'
                : 'Select a row to see its completeness and false-candidate rate.'}
            </p>
            <p className="m-0 tabular-nums" data-testid="row-version">
              Hunt version {reply.version}
            </p>
          </footer>
        )}
      </div>
    </PanelCard>
  );
}
