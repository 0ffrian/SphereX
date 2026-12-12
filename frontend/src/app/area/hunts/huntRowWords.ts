// The wording and the row model of the scan card's hunt rows (issue #246, A22.3.3, A22.3.6, R-10,
// R-11 / Q-498). Pure functions. Nothing here shows a raw code or a raw enum value, and nothing says
// "discovered", "new", "confirmed" or "found a ..." (A22.3.6). Counts come from the run record only:
// `hunts[].progress`, `hunts[].totals` and the `rows_ready` events (the merged rows); no number is
// computed from a catalogue match here, and under Measured only no match-derived count is shown.
import type { HuntId, Run, RunHunt, RunRowRef } from '@/contract';
import {
  candidatesCount,
  countWords,
  doneTally,
  huntName,
  missingLines,
  missingWords,
  notCoveredPhrase,
  stateWords,
} from './huntWords';

/** The names of the rows (A22.3.3 examples, mock-up step 3); the results switch uses `huntName`. */
const ROW_NAMES: Record<HuntId, string> = {
  variables: 'Variable stars',
  cold_worlds: 'Cold nearby worlds',
  asteroids: 'Known rocks',
  runaways: 'Runaway stars',
  ir_excess: 'Infrared excess',
  dimmers: 'Single transits and dimmers',
  active_asteroids: 'Active asteroids',
  slow_movers: 'Slow movers',
  transients: 'Alerts in this patch',
  dark_companions: 'Dark companions',
};

/** The row's name; an id this build does not know falls back to the results name. */
export function rowName(id: HuntId): string {
  return ROW_NAMES[id] ?? huntName(id);
}

/**
 * The minimised island pill while hunts run (Proposed, A22.3.3). The only place its wording lives.
 */
export const HUNTS_PILL = (done: number, total: number): string =>
  `Discovery · ${done} of ${total} ${total === 1 ? 'hunt' : 'hunts'} done`;

/** The header subtitle word count: "6 hunts". */
export const huntsCountWords = (n: number): string => `${n} ${n === 1 ? 'hunt' : 'hunts'}`;

/** A pixel hunt walks squares (R-10): its progress unit is squares or its coverage counts squares. */
export function isPixelHunt(h: RunHunt): boolean {
  return h.progress?.unit === 'squares' || h.coverage.squares_total !== undefined;
}

/** The ticked hunts of a record; none for an older run (a run of asteroids alone). */
export const huntsOf = (r: Pick<Run, 'hunts'>): RunHunt[] => r.hunts ?? [];

/** The merged rows of a hunt from its latest `rows_ready` event, or null before it is written. */
export function rowsOf(events: Run['events'], id: HuntId): RunRowRef[] | null {
  for (let i = events.length - 1; i >= 0; i--) {
    const e = events[i]!;
    if (e.type === 'rows_ready' && e.hunt === id && e.rows) return e.rows;
  }
  return null;
}

const num = (n: number) => n.toLocaleString('en-US');

/** "13,000 of 52,000", or "square 2 of 4" for squares (the square being worked on). */
export function progressWords(h: RunHunt): string | null {
  const p = h.progress;
  if (!p) return null;
  if (p.unit === 'squares')
    return `square ${num(Math.min(p.done + (h.state === 'running' ? 1 : 0), p.total))} of ${num(p.total)}`;
  return `${num(p.done)} of ${num(p.total)}`;
}

/**
 * The count of a done hunt in its own unit: "2 candidates", "3 measured", "4 known recovered",
 * "0 candidates". The same tally as the results switch (`doneTally`), so the two agree. A context
 * hunt (H7, H10) never returns candidates, so it gets no count. Measured only (R-11): detections
 * alone, from the merged rows; null while they are not known.
 */
export function doneCount(
  h: RunHunt,
  rows: RunRowRef[] | null,
  measuredOnly: boolean,
): string | null {
  if (measuredOnly) return rows ? countWords(rows.length, 'detection', 'detections') : null;
  if (h.level === 'context') return null;
  const t = doneTally(h.totals, rows);
  switch (t.kind) {
    case 'candidates':
      return candidatesCount(t.n);
    case 'measured':
      return `${num(t.n)} measured`;
    case 'recovered':
      return `${num(t.n)} known recovered`;
    case 'zero':
      return candidatesCount(0);
    default:
      return null;
  }
}

const LEVEL_NOTE: Partial<Record<RunHunt['level'], string>> = {
  experimental: 'experimental',
  context: 'context',
};

export type Mark = 'run' | 'done' | 'off';

export interface HuntRowModel {
  id: HuntId;
  name: string;
  state: RunHunt['state'];
  mark: Mark;
  /** After the name: "2 candidates (context)"; null when there is nothing to add. */
  count: string | null;
  /** The right-hand column. */
  right: string;
  /** The thin bar while running; null otherwise. */
  bar: { done: number; total: number } | null;
}

/** One row (A22.3.3): a mark, the name, a count in the hunt's own unit, a bar while running. */
export function rowModel(h: RunHunt, events: Run['events'], measuredOnly: boolean): HuntRowModel {
  const name = rowName(h.id);
  const base = { id: h.id, name, state: h.state, count: null, bar: null };
  switch (h.state) {
    case 'running':
      return {
        ...base,
        mark: 'run',
        right: progressWords(h) ?? stateWords('running'),
        bar:
          h.progress && h.progress.total > 0
            ? { done: h.progress.done, total: h.progress.total }
            : null,
      };
    case 'done': {
      const c = doneCount(h, rowsOf(events, h.id), measuredOnly);
      const note = LEVEL_NOTE[h.level];
      const count = [c, note ? `(${note})` : null].filter(Boolean).join(' ') || null;
      return { ...base, mark: 'done', count, right: stateWords('done') };
    }
    case 'paused': {
      return { ...base, mark: 'off', right: stateWords('paused') };
    }
    default:
      // queued, failed, stopped, not covered: a muted dot and the state in words.
      return { ...base, mark: 'off', right: stateWords(h.state) };
  }
}

export interface HuntMessage {
  key: string;
  tone: 'warn' | 'fail';
  title: string;
  line: string;
  code?: string;
}

/**
 * Only the reason of a whole-patch gap ("Outside the survey's footprint."), for a line under a title
 * that already says "part of the patch not covered", so the two never repeat each other. Null when
 * a code is not a whole-patch gap or its reason has no words, and the full words are used instead.
 */
function patchReasons(codes: string[]): string | null {
  const reasons = [...new Set(codes)].map((c) => {
    const p = c.split(':');
    const words =
      p[2] === 'not_covered' && p[3] === 'patch' ? notCoveredPhrase(p[4] ?? '') : undefined;
    return words ? `${words.charAt(0).toUpperCase()}${words.slice(1)}.` : null;
  });
  return reasons.length && reasons.every((r) => r !== null)
    ? [...new Set(reasons)].join(' ')
    : null;
}

/** The first coverage code (kept as `data-code`, never as text, Q-477). */
function gapLine(h: RunHunt, titled: boolean): string {
  const codes = h.coverage.not_covered.map((n) => n.code);
  const fromMissing = h.missing.filter((c) => c.split(':')[2] === 'not_covered');
  const all = codes.length ? codes : fromMissing;
  if (all.length === 0) return 'Part of the patch has no input for this hunt.';
  const reasonOnly = titled ? patchReasons(all) : null;
  if (reasonOnly) return reasonOnly;
  const first = missingWords(all[0]!);
  const more = new Set(all).size - 1;
  const squares = all.every((c) => /^square_\d+$/.test(c.split(':')[3] ?? ''));
  return squares && more > 0
    ? `${first} ${more} more ${more === 1 ? 'square' : 'squares'} not covered.`
    : missingLines(all).join(' ');
}

/**
 * One status-dot message per hunt with a coverage gap, stated for the whole patch, and one per
 * failed hunt with its reason in words (A22.3.3). "Not covered", never "nothing found" (A22.3.6).
 * These are facts about the run's input, so they stay under Measured only.
 */
export function huntMessages(hunts: RunHunt[]): HuntMessage[] {
  const out: HuntMessage[] = [];
  for (const h of hunts) {
    const name = rowName(h.id);
    if (h.state === 'failed') {
      const why = h.error?.code ? missingWords(h.error.code) : 'It stopped before it finished.';
      out.push({
        key: `${h.id}:failed`,
        tone: 'fail',
        title: `${name} failed`,
        line: `${why} The scan goes on.`,
        code: h.error?.code,
      });
      continue;
    }
    const gap =
      h.state === 'not_covered' ||
      h.coverage.not_covered.length > 0 ||
      h.missing.some((c) => c.split(':')[2] === 'not_covered');
    if (!gap) continue;
    const { squares_covered: c, squares_total: t } = h.coverage;
    const counted = c !== undefined && t !== undefined && c < t;
    const title = counted
      ? `${name}: ${num(c)} of ${num(t)} squares covered`
      : `${name}: part of the patch not covered`;
    out.push({
      key: `${h.id}:gap`,
      tone: 'warn',
      title,
      line: gapLine(h, !counted),
      code:
        h.coverage.not_covered[0]?.code ?? h.missing.find((m) => m.split(':')[2] === 'not_covered'),
    });
  }
  return out;
}

/** The polite announcement of a hunt that reached an end state; the count only when it is shown. */
export function endedWords(row: HuntRowModel): string {
  if (row.state === 'done') return `${row.name} done${row.count ? `: ${row.count}` : ''}.`;
  return `${row.name} ${row.right}.`;
}

export const isEnded = (s: RunHunt['state']): boolean =>
  s === 'done' || s === 'failed' || s === 'not_covered' || s === 'stopped';
