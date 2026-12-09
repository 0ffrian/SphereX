// Step 2 of a Discovery scan: choose what to run (issue #225, A22.3.2; mock-up
// `mockup/discovery-hunts.html` section 2 and 2b). One card of checkbox rows grouped by readiness.
// The groups come from the register's `level` and `kind`, the reasons and sizes from the plan; the
// frontend words codes (pickerWords) and adds up numbers, it decides nothing else (A22.3.2). A
// ticked row only changes the lines under the list: no new request.
//
// Not wired into the scan flow yet (HN-3): it takes the register and the plan as props, and its
// "Run" hands back the ticked hunt ids. It never calls POST /v1/scans.
import { PanelCard } from '@/app/shell/PanelCard';
import { formatAreaDims } from '@/app/shell/areaStore';
import { useCallback, useId, useMemo, useState } from 'react';
import { SQUARE_DEG } from '../scanGrid';
import { aboutBytes, distinctSources, timeText, totalBytes, totalEstimateS } from './huntEstimate';
import { GENERIC_WORDS, huntWords, tickableStatus } from './pickerWords';
import type { HuntEntry, HuntId, HuntPlan, HuntPlanEntry, HuntRegister } from './huntsApi';

// One phrasing for a size the plan could not count offline (R-17), in the row, its note and the facts.
const UNKNOWN_TIME = 'time unknown';
const UNKNOWN_NOTE = 'Size unknown: no connection to check it.';
const UNKNOWN_FACT = 'unknown, no connection';

type GroupKey = 'validated' | 'characterisation' | 'experimental' | 'context' | 'not_built';

// A22.3.2 order and headings. ASSUMPTION: a search hunt at level `off` (its code is not merged,
// Q-529 point 2) has no group in A22.3.2; it gets its own, last, so it is not called Experimental.
const GROUPS: { key: GroupKey; heading: string }[] = [
  { key: 'validated', heading: 'Validated' },
  { key: 'characterisation', heading: 'Characterisation' },
  { key: 'experimental', heading: 'Experimental' },
  { key: 'context', heading: 'Context' },
  { key: 'not_built', heading: 'Not available yet' },
];

function groupOf(h: HuntEntry): GroupKey {
  if (h.level === 'off')
    return h.kind === 'context'
      ? 'context'
      : h.kind === 'characterisation'
        ? 'characterisation'
        : 'not_built';
  return h.level;
}

interface RowModel {
  hunt: HuntEntry;
  plan: HuntPlanEntry | undefined;
  group: GroupKey;
  /** Why it cannot be ticked, in words; null when it can. */
  disabledWhy: string | null;
  /** The right-hand state of a row that cannot be ticked. */
  stateLabel: string | null;
  /** The third line when it is a status line (a coverage limit, the gate); else the releases. */
  status: { text: string; tone: 'warn' | 'plain'; code?: string } | null;
  /** The code behind the words, kept as `data-code` (Q-477), never as text. */
  code: string | undefined;
}

const percentNotCovered = (c: HuntPlanEntry['coverage']): number | undefined => {
  if (c?.squares_total && c.squares_covered !== undefined)
    return Math.round((100 * (c.squares_total - c.squares_covered)) / c.squares_total);
  // A catalogue hunt (`ScanMocCoverage`) sends no squares, only the covered share.
  if (c?.covered_fraction !== undefined) return Math.round(100 * (1 - c.covered_fraction));
  return undefined;
};

function buildRow(hunt: HuntEntry, plan: HuntPlanEntry | undefined): RowModel {
  const ctx = { releases: hunt.releases, percent: percentNotCovered(plan?.coverage) };
  const group = groupOf(hunt);
  const firstGap = plan?.coverage?.not_covered?.[0]?.code;
  // A catalogue hunt (MOC coverage) has no `not_covered[]`: its gap code rides on the plan's `reason`.
  const partialGap =
    firstGap ?? (plan?.reason?.split(':')[2] === 'not_covered' ? plan.reason : undefined);
  const registerOff = hunt.availability.state === 'disabled';
  // The plan's word wins (A22.3.2); a hunt the plan does not list, or the register disables, cannot run.
  const cannot = !plan || plan.state === 'disabled' || plan.state === 'not_covered' || registerOff;
  if (cannot) {
    const code =
      plan?.reason ??
      (plan?.state === 'not_covered' ? firstGap : undefined) ??
      hunt.availability.reason ??
      undefined;
    const notHere = plan?.state === 'not_covered';
    return {
      hunt,
      plan,
      group,
      disabledWhy: code ? huntWords(code, ctx) : GENERIC_WORDS,
      stateLabel: notHere ? 'not here' : 'not yet',
      status: null,
      code,
    };
  }
  let status: RowModel['status'] = null;
  let code: string | undefined;
  if (plan.estimate_s === null || plan.download_bytes === null) {
    // R-17: offline with no cached count. Said in the spec's words, not as a code.
    status = { text: UNKNOWN_NOTE, tone: 'warn' };
  } else if (plan.state === 'partial' && partialGap) {
    code = partialGap;
    const more = Math.max((plan.coverage?.not_covered?.length ?? 1) - 1, 0);
    status = {
      text:
        huntWords(partialGap, ctx) +
        (more > 0 ? ` ${more} more ${more === 1 ? 'square' : 'squares'} not covered.` : ''),
      tone: 'warn',
    };
  } else if (plan.reason) {
    // A row that can be ticked never says "not available" (A22.3.2 point 4, A22.3.6): words, a neutral
    // line for its kind, or no line at all.
    code = plan.reason;
    status = tickableStatus(plan.reason, ctx);
  } else if (hunt.level === 'experimental') {
    // A22.3.2: an Experimental row says so. The plan sent no code, so none is kept.
    status = { text: huntWords(`hunt:${hunt.id}:gate_not_passed`, ctx), tone: 'plain' };
  }
  return { hunt, plan, group, disabledWhy: null, stateLabel: null, status, code };
}

const defaultTicks = (rows: RowModel[]): Set<HuntId> =>
  new Set(
    rows
      .filter(
        (r) =>
          !r.disabledWhy && (r.hunt.level === 'validated' || r.hunt.level === 'characterisation'),
      )
      .map((r) => r.hunt.id),
  );

export function HuntPicker({
  register,
  plan,
  onRun,
  onSelectAgain,
  onClose,
  onMinimise,
  back,
}: {
  register: HuntRegister;
  plan: HuntPlan;
  /** The ticked hunt ids, in register order. */
  onRun?: (hunts: HuntId[]) => void;
  onSelectAgain?: () => void;
  onClose: () => void;
  onMinimise?: () => void;
  back?: { label: string; go(): void } | null;
}) {
  const rows = useMemo(
    () =>
      register.map((h) =>
        buildRow(
          h,
          plan.hunts.find((p) => p.id === h.id),
        ),
      ),
    [register, plan],
  );
  const [picked, setPicked] = useState<Set<HuntId>>(() => defaultTicks(rows));
  // A new plan (after "Change area") starts from its own default ticks, not the old ones.
  const [seenPlan, setSeenPlan] = useState(plan);
  if (seenPlan !== plan) {
    setSeenPlan(plan);
    setPicked(defaultTicks(rows));
  }
  // A row that cannot be ticked is never ticked, whatever state was kept.
  const ticked = rows.filter((r) => !r.disabledWhy && picked.has(r.hunt.id));
  const n = ticked.length;
  const toggle = useCallback((id: HuntId) => {
    setPicked((s) => {
      const next = new Set(s);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  }, []);

  const items = ticked.map((r) => ({ hunt: r.hunt, plan: r.plan! }));
  const secs = totalEstimateS(items);
  const bytes = totalBytes(items);
  const sources = distinctSources(items);
  const heavy = items.some((t) => t.hunt.weight === 'heavy');
  const squares = plan.cols * plan.rows;
  const dims = formatAreaDims({
    widthDeg: plan.region.width_deg,
    heightDeg: plan.region.height_deg,
  });
  const time =
    n === 0
      ? 'choose a hunt'
      : secs === null
        ? UNKNOWN_FACT
        : timeText(secs) + (heavy ? ': image work one hunt at a time, the rest alongside' : '');
  const download =
    n === 0 ? '–' : bytes === null ? UNKNOWN_FACT : `${aboutBytes(bytes)}, from count queries`;
  const data = n === 0 ? '–' : sources.join(', ');
  // The live region says what changed in a ticking, once (A22.3.2: the estimate is read after the title).
  const announce =
    n === 0
      ? 'No hunt chosen.'
      : `${n} ${n === 1 ? 'hunt' : 'hunts'} chosen. Time ${time}. Download ${download}.`;
  const factsId = useId();

  return (
    <PanelCard
      title="Discovery"
      subtitle={`Scan · ${dims}`}
      onClose={onClose}
      onMinimise={onMinimise}
      returnFocusTo='[data-testid="tool-area"]'
      testId="hunt-picker"
      back={back}
    >
      <div className="sx-live sx-hp" data-testid="hunt-picker-body">
        <p className="sx-live-p">{`What should we run on ${squares === 1 ? 'this square' : `these ${squares} squares`}?`}</p>
        <div className="sx-hp-groups">
          {GROUPS.map(({ key, heading }) => {
            const inGroup = rows.filter((r) => r.group === key);
            if (inGroup.length === 0) return null;
            return (
              <HuntGroup key={key} heading={heading} testId={`hunt-group-${key}`}>
                {inGroup.map((r) => (
                  <HuntRow
                    key={r.hunt.id}
                    row={r}
                    checked={!r.disabledWhy && picked.has(r.hunt.id)}
                    onToggle={() => toggle(r.hunt.id)}
                  />
                ))}
              </HuntGroup>
            );
          })}
        </div>
        <dl className="sx-live-facts" id={factsId} data-testid="hunt-facts">
          <dt>Squares</dt>
          <dd>{`${squares} ${squares === 1 ? 'square' : 'squares'} (${plan.cols} × ${plan.rows}), each up to ${SQUARE_DEG}°`}</dd>
          <dt>Time</dt>
          <dd data-testid="hunt-time">{time}</dd>
          <dt>Download</dt>
          <dd data-testid="hunt-download">{download}</dd>
          <dt>Data</dt>
          <dd data-testid="hunt-data">{data}</dd>
        </dl>
        <p className="sr-only" role="status" aria-live="polite" data-testid="hunt-announce">
          {announce}
        </p>
        <div className="sx-live-btns">
          <button
            type="button"
            className="sx-btn-outline sx-live-primary"
            disabled={n === 0}
            aria-describedby={factsId}
            onClick={() => onRun?.(ticked.map((r) => r.hunt.id))}
            data-testid="hunt-run"
          >
            {n === 0 ? 'Choose a hunt' : n === 1 ? 'Run 1 hunt' : `Run ${n} hunts`}
          </button>
          <button
            type="button"
            className="sx-btn-outline"
            onClick={onSelectAgain}
            data-testid="hunt-select-again"
          >
            Change area
          </button>
        </div>
      </div>
    </PanelCard>
  );
}

const noop = () => {};

function HuntGroup({
  heading,
  testId,
  children,
}: {
  heading: string;
  testId: string;
  children: React.ReactNode;
}) {
  const id = useId();
  return (
    <div role="group" aria-labelledby={id} className="sx-hp-group" data-testid={testId}>
      <h3 id={id} className="sx-hp-h">
        {heading}
      </h3>
      <div className="sx-hp-rows">{children}</div>
    </div>
  );
}

function HuntRow({
  row,
  checked,
  onToggle,
}: {
  row: RowModel;
  checked: boolean;
  onToggle: () => void;
}) {
  const { hunt, plan, disabledWhy, stateLabel, status } = row;
  const base = useId();
  const titleId = `${base}-t`;
  const timeId = `${base}-e`;
  const descId = `${base}-d`;
  const noteId = `${base}-n`;
  const time = stateLabel ?? (plan?.estimate_s == null ? UNKNOWN_TIME : timeText(plan.estimate_s));
  // The third line: why it cannot be ticked, a status-dot line, or the releases and version.
  const note = disabledWhy
    ? { text: disabledWhy, warn: true }
    : status
      ? { text: status.text, warn: status.tone === 'warn' }
      : { text: `${hunt.releases.join(', ')} · v${hunt.version}`, warn: false };
  return (
    <label
      className="sx-hp-row"
      data-off={disabledWhy ? '' : undefined}
      data-testid={`hunt-row-${hunt.id}`}
      data-code={row.code}
    >
      <input
        type="checkbox"
        checked={checked}
        // aria-disabled, not disabled: the row stays in the tab order so its reason is heard.
        aria-disabled={disabledWhy !== null ? 'true' : undefined}
        onChange={disabledWhy !== null ? noop : onToggle}
        aria-labelledby={`${titleId} ${timeId}`}
        aria-describedby={`${descId} ${noteId}`}
        data-testid={`hunt-check-${hunt.id}`}
      />
      <b id={titleId}>{hunt.title}</b>
      <span id={timeId} className="sx-hp-t">
        {time}
      </span>
      <span id={descId} className="sx-hp-d">
        {hunt.summary}
      </span>
      <span id={noteId} className="sx-hp-s" data-tone={note.warn ? 'warn' : undefined}>
        {note.text}
      </span>
    </label>
  );
}
