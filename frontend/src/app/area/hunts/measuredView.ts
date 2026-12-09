// "Measured only" for the hunt results (R-11 / Q-498, D-21, A22.8.1, A22.8.2): statuses and totals
// that come from catalogue matches are hidden, and so is every value that is not tagged
// `measured`. Pure functions: pass the flag from `useMeasuredOnly()`. With the flag off every
// function returns its input unchanged. Every value that stays keeps its provenance tag (D-02).
//
// What A22.8 states: estimated values, model curves, type suggestions, rates and match-derived
// statuses are hidden; the title becomes "Row V7"; the tiles show the number of detections only.
// Where it is silent the smallest reading is taken, and each such choice is marked ASSUMPTION.
import type {
  HuntCheck,
  HuntEvidence,
  HuntMatch,
  HuntProvenanceEntry,
  HuntRates,
  HuntRow,
  HuntRowStatus,
  HuntRowSummary,
  HuntRows,
  HuntSeries,
  HuntTotals,
} from '@/contract';

/** A status that may be hidden: null means "show no status". */
export type ViewStatus = HuntRowStatus | null;

/**
 * ASSUMPTION: a status depends on a catalogue match unless it is `measurement` (a named object's
 * characterisation) or `unsure` (needs the user's eye). candidate, recovery and unchecked are
 * match results; ruled_out and possible rest on checks that are not all measured.
 */
const MEASURED_STATUSES: ReadonlySet<HuntRowStatus> = new Set<HuntRowStatus>([
  'measurement',
  'unsure',
]);

/** The status to show, or null when Measured only hides it. */
export function shownStatus(status: HuntRowStatus, measuredOnly: boolean): ViewStatus {
  return !measuredOnly || MEASURED_STATUSES.has(status) ? status : null;
}

/** The neutral title of Measured only: "Row V7" (A22.8.1). */
export function neutralTitle(rowId: string): string {
  return `Row ${rowId}`;
}

/** The three tiles of A22.3.4 are either the match-based totals or the detections count alone. */
export type ShownTotals =
  { kind: 'matched'; totals: HuntTotals } | { kind: 'detections'; detections: number | null };

/**
 * Totals to show. Under Measured only every total that depends on a match is hidden and the number
 * of detections shows. ASSUMPTION: a detection is a listed row, so the count is `rows.length`; it
 * is null until the hunt is done (the stored totals are null then too).
 */
export function shownTotals(reply: HuntRows, measuredOnly: boolean): ShownTotals {
  if (!measuredOnly) return { kind: 'matched', totals: reply.totals };
  return { kind: 'detections', detections: reply.state === 'done' ? reply.rows.length : null };
}

/**
 * Whether a hunt-switch segment shows a count: only for a done hunt (a failed or not covered one
 * shows its state word, never zero). Under Measured only the count is the detections count.
 */
export function segmentShowsCount(reply: HuntRows, measuredOnly: boolean): boolean {
  void measuredOnly;
  return reply.state === 'done';
}

/** The count a segment shows under Measured only, or null when it shows none. */
export function segmentDetections(reply: HuntRows, measuredOnly: boolean): number | null {
  return measuredOnly && segmentShowsCount(reply, true) ? reply.rows.length : null;
}

/** Evidence that survives: tag `measured` only (derived and model_dependent are hidden). */
export function shownEvidence(evidence: HuntEvidence[], measuredOnly: boolean): HuntEvidence[] {
  return measuredOnly ? evidence.filter((e) => e.tag === 'measured') : evidence;
}

/** ASSUMPTION: checks follow the same tag rule as evidence (a derived check is hidden). */
export function shownChecks(checks: HuntCheck[], measuredOnly: boolean): HuntCheck[] {
  return measuredOnly ? checks.filter((c) => c.tag === 'measured') : checks;
}

/** Matches are catalogue matches (derived or model_dependent), so all are hidden. */
export function shownMatches(matches: HuntMatch[], measuredOnly: boolean): HuntMatch[] {
  return measuredOnly ? matches.filter((m) => m.tag === 'measured') : matches;
}

/** Rates are model_dependent (A22.8.1): hidden. */
export function shownRates(rates: HuntRates | null, measuredOnly: boolean): HuntRates | null {
  return measuredOnly ? null : rates;
}

/** Series that survive: tag `measured` only (a fitted model curve is hidden). */
export function shownSeries(series: HuntSeries[], measuredOnly: boolean): HuntSeries[] {
  return measuredOnly ? series.filter((s) => s.tag === 'measured') : series;
}

/** Provenance entries that survive: tag `measured` only. */
export function shownProvenance(
  entries: HuntProvenanceEntry[],
  measuredOnly: boolean,
): HuntProvenanceEntry[] {
  return measuredOnly ? entries.filter((p) => p.tag === 'measured') : entries;
}

/** ASSUMPTION: a `known_check` code says a catalogue query failed, which is match information. */
export function shownMissing(missing: string[], measuredOnly: boolean): string[] {
  return measuredOnly ? missing.filter((c) => c.split(':')[2] !== 'known_check') : missing;
}

/**
 * The facts line of a row under Measured only. The stored `facts` string mixes measured values
 * with type suggestions ("class S (suggested)") and cannot be split by tag, so it is rebuilt from
 * the measured evidence: "Period 0.4127 d · Depth 0.18". Empty when nothing measured is listed.
 * ASSUMPTION (spec silent on `facts`).
 */
export function measuredFacts(evidence: HuntEvidence[]): string {
  return evidence
    .filter((e) => e.tag === 'measured')
    .map((e) => `${e.label} ${e.value}${e.unit && e.unit !== 'fraction' ? ` ${e.unit}` : ''}`)
    .join(' · ');
}

/** A list row for display: the status may be hidden and the facts may be null. */
export type ViewSummary = Omit<HuntRowSummary, 'status' | 'facts'> & {
  status: ViewStatus;
  facts: string | null;
};

/**
 * One list row for display. Under Measured only: neutral title, no match-derived status, and no
 * facts (the summary has no tags to filter by; the open row shows `measuredFacts`).
 */
export function viewSummary(summary: HuntRowSummary, measuredOnly: boolean): ViewSummary {
  if (!measuredOnly) return summary;
  return {
    ...summary,
    title: neutralTitle(summary.row_id),
    status: shownStatus(summary.status, true),
    facts: null,
  };
}

/** One row in full for display; the same fields as the contract, filtered. */
export type ViewRow = Omit<HuntRow, 'status'> & { status: ViewStatus };

/**
 * One row in full for display. Under Measured only: neutral title, hidden status, facts rebuilt
 * from measured evidence, and only measured evidence, checks, series and provenance. Matches,
 * rates and the caution are hidden (ASSUMPTION for the caution: it carries no tag, so it cannot
 * be shown as measured). `routes` and `ids` are passed through (spec silent).
 */
export function viewRow(row: HuntRow, measuredOnly: boolean): ViewRow {
  if (!measuredOnly) return row;
  const { caution: _caution, ...rest } = row;
  void _caution;
  return {
    ...rest,
    title: neutralTitle(row.row_id),
    facts: measuredFacts(row.evidence),
    status: shownStatus(row.status, true),
    evidence: shownEvidence(row.evidence, true),
    checks: shownChecks(row.checks, true),
    matches: shownMatches(row.matches, true),
    rates: shownRates(row.rates, true),
    series: shownSeries(row.series, true),
    missing: shownMissing(row.missing, true),
    provenance: shownProvenance(row.provenance, true),
  };
}
