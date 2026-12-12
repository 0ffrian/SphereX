// One progress row per ticked hunt on the scan card (issue #246, A22.3.3; mock-up
// `mockup/discovery-hunts.html` step 3). Same look as the step list: a state mark (spinner, tick or a
// muted dot), the hunt's name, a count in its own unit and a thin bar while running. A done hunt's
// row is a real button that opens its results while the others still run. Then one status-dot line
// per coverage gap and per failed hunt. Reads the run record only (no request). Under Measured only
// (R-11) the counts that come from catalogue matches are not shown, detections alone.
import { useState } from 'react';
import type { HuntId, Run, RunHunt } from '@/contract';
import { Alert } from '../areaBits';
import { useMeasuredOnly } from '../measuredOnly';
import { endedWords, huntMessages, isEnded, rowModel, type HuntRowModel } from './huntRowWords';

function Row({ row, onOpen }: { row: HuntRowModel; onOpen?: (id: HuntId) => void }) {
  const inner = (
    <>
      <span className="sx-hunt-mk" aria-hidden="true" />
      <span className="sx-hunt-name">
        <b>{row.name}</b>
        {row.count ? ` · ${row.count}` : ''}
      </span>
      <span className="sx-live-n">{row.right}</span>
      {row.bar && (
        <span
          className="sx-live-bar"
          role="progressbar"
          aria-label={`${row.name} progress`}
          aria-valuemin={0}
          aria-valuemax={row.bar.total}
          aria-valuenow={row.bar.done}
          aria-valuetext={row.right}
        >
          <i style={{ transform: `scaleX(${Math.min(1, row.bar.done / row.bar.total)})` }} />
        </span>
      )}
    </>
  );
  return (
    <li
      className="sx-hunt-row"
      data-state={row.mark}
      data-hunt={row.id}
      data-hunt-state={row.state}
      data-testid={`hunt-row-${row.id}`}
    >
      {row.state === 'done' && onOpen ? (
        <button
          type="button"
          className="sx-hunt-in sx-hunt-open"
          aria-label={`Open the results of ${row.name}${row.count ? `, ${row.count}` : ''}`}
          onClick={() => onOpen(row.id)}
        >
          {inner}
        </button>
      ) : (
        <div className="sx-hunt-in">{inner}</div>
      )}
    </li>
  );
}

export function HuntRows({
  hunts,
  events,
  onOpenResults,
}: {
  hunts: RunHunt[];
  /** The run's events: the merged rows (`rows_ready`) give a done hunt's detections. */
  events: Run['events'];
  /** Called with the hunt id when a done hunt's row is pressed; without it the row is plain text. */
  onOpenResults?: (hunt: HuntId) => void;
}) {
  const measured = useMeasuredOnly();
  const rows = hunts.map((h) => rowModel(h, events, measured));
  const messages = huntMessages(hunts);

  // One polite line when a hunt reaches an end state, never for a poll that changes nothing. The
  // hunts already ended when the card opens are not read out. (React's "adjust state while
  // rendering": only a newly ended hunt changes the text.)
  const ended = hunts.filter((h) => isEnded(h.state)).map((h) => h.id);
  // When Measured only changes, the last line is cleared, so it never keeps a match-derived count
  // that R-11 (Q-498) now hides.
  const [said, setSaid] = useState({ seen: ended, text: '', measured });
  const fresh = ended.filter((id) => !said.seen.includes(id));
  if (fresh.length > 0)
    setSaid({
      seen: ended,
      text: rows
        .filter((r) => fresh.includes(r.id))
        .map(endedWords)
        .join(' '),
      measured,
    });
  else if (said.measured !== measured) setSaid({ ...said, text: '', measured });

  return (
    <>
      <p className="sr-only" role="status" aria-live="polite" data-testid="hunts-announce">
        {said.text}
      </p>
      <ul className="sx-hunts" aria-label="Hunts" data-testid="hunt-rows">
        {rows.map((r) => (
          <Row key={r.id} row={r} onOpen={onOpenResults} />
        ))}
      </ul>
      {messages.map((m) => (
        <Alert
          key={m.key}
          tone={m.tone}
          title={m.title}
          line={m.line}
          testId="hunt-message"
          code={m.code}
        />
      ))}
    </>
  );
}
