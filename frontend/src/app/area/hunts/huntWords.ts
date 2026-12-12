// All user-visible wording of the hunt results (issue #226, A22.3.4, A22.3.6, A22.7.4, A22.10.5).
// Pure functions and constants. No function returns a raw code or a raw enum value as display text,
// and none says "discovered", "new", "confirmed" or "found a ..." (A22.3.6). Values that carry a
// provenance tag return it beside the text, so the component can draw its badge (D-02).
import type {
  HuntCheck,
  HuntId,
  HuntMatch,
  HuntRates,
  HuntRow,
  HuntRowStatus,
  HuntRows,
  HuntState,
  HuntTag,
  HuntTotals,
} from '@/contract';
import codeTable from '../../../../../shared/hunt-codes.json';
import { segmentDetections } from './measuredView';

// ---------------------------------------------------------------- names

const HUNT_NAMES: Record<HuntId, string> = {
  variables: 'Variables',
  cold_worlds: 'Cold',
  asteroids: 'Known rocks',
  runaways: 'Runaway',
  ir_excess: 'IR excess',
  dimmers: 'Dimmers',
  active_asteroids: 'Active rocks',
  slow_movers: 'Slow movers',
  transients: 'Alerts',
  dark_companions: 'Dark companions',
};

/** The short name of a hunt as the switch shows it. */
export function huntName(hunt: HuntId): string {
  return HUNT_NAMES[hunt];
}

const CATALOGUE_NAMES: Record<string, string> = {
  vsx: 'VSX',
  tess: 'TESS',
  ztf: 'ZTF',
  gaia: 'Gaia',
  wise: 'WISE',
  simbad: 'SIMBAD',
  mpc: 'MPC',
  sbdb: 'SBDB',
  horizons: 'Horizons',
  catwise: 'CatWISE',
  spherex: 'SPHEREx',
};

/** A catalogue or service id in words: "vsx" is "VSX". Unknown short ids are upper case. */
export function catalogueName(id: string): string {
  const known = CATALOGUE_NAMES[id.toLowerCase()];
  if (known) return known;
  const words = id.replace(/_/g, ' ');
  return words.length <= 4 ? words.toUpperCase() : words.charAt(0).toUpperCase() + words.slice(1);
}

// ---------------------------------------------------------------- statuses

export interface StatusWords {
  /** The one-word label of the status. */
  label: string;
  /** A one-line meaning. */
  meaning: string;
}

/** Status labels and one-line meanings (A22.7.3, A22.3.6). */
export const STATUS_WORDS: Record<HuntRowStatus, StatusWords> = {
  candidate: {
    label: 'Candidate',
    meaning: 'Passed every check that ran and matched nothing known.',
  },
  recovery: { label: 'Recovery', meaning: 'Matches a known object.' },
  measurement: { label: 'Measurement', meaning: 'A measurement of a named object.' },
  unsure: { label: 'Unsure', meaning: 'Needs your eye.' },
  ruled_out: { label: 'Ruled out', meaning: 'A check failed. Kept with the reason.' },
  unchecked: {
    label: 'Not checked',
    meaning: 'The known-object check could not run, so this is not a clean result.',
  },
  possible: {
    label: 'Possible',
    meaning: 'Below the lead criteria. Worth a look, not a lead.',
  },
};

/** The words of a status; `null` (hidden by Measured only) gives null. */
export function statusWords(status: HuntRowStatus | null): StatusWords | null {
  return status === null ? null : STATUS_WORDS[status];
}

/** The heading of an open row: "Candidate V7", or "Row V7" when the status is hidden. */
export function rowHeading(rowId: string, status: HuntRowStatus | null): string {
  return status === null ? `Row ${rowId}` : `${STATUS_WORDS[status].label} ${rowId}`;
}

/** A count with its noun: "24 candidates", "1 candidate". Never "found" or "new". */
export function countWords(n: number, one: string, many: string): string {
  return `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
}

export function candidatesCount(n: number): string {
  return countWords(n, 'candidate', 'candidates');
}

export type TotalKey = keyof HuntTotals;

const TOTAL_NOUNS: Record<TotalKey, [string, string]> = {
  candidates: ['candidate', 'candidates'],
  recovered: ['known object recovered', 'known objects recovered'],
  ruled_out: ['ruled out', 'ruled out'],
  unsure: ['unsure', 'unsure'],
  unchecked: ['not checked', 'not checked'],
};

/** One total tile: "24 candidates". A null total (hunt not done) gives null, never zero. */
export function totalWords(key: TotalKey, n: number | null): string | null {
  if (n === null) return null;
  const [one, many] = TOTAL_NOUNS[key];
  return countWords(n, one, many);
}

/** The Measured only tile: the detections count alone. */
export function detectionsWords(n: number | null): string | null {
  return n === null ? null : countWords(n, 'detection', 'detections');
}

// ---------------------------------------------------------------- checks and matches

const CHECK_RESULT_WORDS: Record<HuntCheck['result'], string> = {
  pass: 'Passed',
  fail: 'Failed',
  not_run: 'Not run',
};

export interface CheckWords {
  label: string;
  result: string;
  tag: HuntTag;
}

/** One check line: its label, the result in words and its tag. */
export function checkWords(check: HuntCheck): CheckWords {
  return { label: check.label, result: CHECK_RESULT_WORDS[check.result], tag: check.tag };
}

export interface MatchWords {
  text: string;
  tag: HuntTag;
}

function shortDate(iso: string): string {
  return iso.slice(0, 10);
}

/** "Not checked against VSX." (never "not in VSX"). */
export function notCheckedWords(catalogue: string): string {
  return `Not checked against ${catalogueName(catalogue)}.`;
}

/**
 * One known-object query. `none` may say nothing was found within the radius (the query ran);
 * `error` says "Not checked", never "not in VSX" (A22.3.6).
 */
export function matchWords(match: HuntMatch): MatchWords {
  const cat = catalogueName(match.catalogue);
  if (match.result === 'error') return { text: notCheckedWords(match.catalogue), tag: match.tag };
  const radius = `${match.radius_arcsec} arcsec`;
  const when = match.fetched_at ? `, queried ${shortDate(match.fetched_at)}` : '';
  if (match.result === 'match') {
    const who = match.identifier ? ` ${match.identifier}` : ' a known object';
    const sep =
      match.separation_arcsec !== undefined ? `, ${match.separation_arcsec} arcsec away` : '';
    return { text: `Matches${who} in ${cat}${sep}${when}.`, tag: match.tag };
  }
  return { text: `Nothing in ${cat} within ${radius}${when}.`, tag: match.tag };
}

/**
 * The words for an `unchecked` row: which catalogues were not reached, and that this is not a
 * clean result. Reads the failed matches, then the `known_check` codes in `missing`.
 */
export function uncheckedWords(row: Pick<HuntRow, 'matches' | 'missing'>): string {
  const fromMatches = row.matches.filter((m) => m.result === 'error').map((m) => m.catalogue);
  const fromCodes = row.missing.flatMap((c) => {
    const p = c.split(':');
    return p[2] === 'known_check' && p[3] ? [p[3]] : [];
  });
  const names = [...new Set([...fromMatches, ...fromCodes])];
  const first = names.length
    ? names.map(notCheckedWords).join(' ')
    : 'Not checked against a known-object catalogue.';
  return `${first} This is not a clean result.`;
}

// ---------------------------------------------------------------- rates

const NO_RATES = 'Completeness and false-candidate rate not measured for this row.';

/** `rates: null`: why no rate is shown, in plain words, from the row's calibration codes. */
export function ratesNotMeasuredWords(missing: string[] = []): string {
  const code = missing.find((c) => c.split(':')[2] === 'calibration');
  const kind = code?.split(':')[3];
  if (kind === 'outside') return 'Completeness not measured for this kind of row.';
  if (kind === 'none') return 'Completeness not measured for this hunt yet.';
  return `${NO_RATES} No calibration table covers it.`;
}

const f2 = (n: number) => n.toFixed(2);

export interface RateWords {
  /** The headline line. */
  line: string;
  /** Where it comes from: source, scope and calibration id. */
  detail: string;
  /** Rates are model_dependent (A22.8.1). */
  tag: 'model_dependent';
}

/**
 * "Completeness at this S/N: 0.86 (0.81 to 0.90)", shown only when the value, interval, source and
 * calibration id are all present (A22.3.6). Otherwise null: use `ratesNotMeasuredWords`.
 */
export function completenessWords(rates: HuntRates | null): RateWords | null {
  const c = rates?.completeness;
  if (!c || !c.band || c.band.length !== 2 || !c.from || !c.calibration_id) return null;
  return {
    line: `Completeness at this S/N: ${f2(c.value)} (${f2(c.band[0])} to ${f2(c.band[1])})`,
    detail: `${c.from}. ${c.scope ? `Scope: ${c.scope}. ` : ''}Calibration ${c.calibration_id}.`,
    tag: 'model_dependent',
  };
}

/**
 * "False candidates: 0.0019 to 0.0026 per star", with the controls and the calibration id. Shown
 * only when the range, `per`, controls and calibration id are all present; else null.
 */
export function falseCandidatesWords(rates: HuntRates | null): RateWords | null {
  const p = rates?.false_candidates;
  if (!p || !p.range || p.range.length !== 2 || !p.per || !p.controls?.length || !p.calibration_id)
    return null;
  const tuned = p.tuned_on_controls ? ' Tuned on these controls.' : '';
  return {
    line: `False candidates: ${p.range[0]} to ${p.range[1]} per ${p.per}`,
    detail: `Measured on ${p.controls.join(' and ')}. Calibration ${p.calibration_id}.${tuned}`,
    tag: 'model_dependent',
  };
}

// ---------------------------------------------------------------- missing codes

const PHRASE: Record<string, string> = {
  no_sector: 'no observing sector covers it',
  south_of_ztf: "south of ZTF's reach",
  outside_footprint: "outside the survey's footprint",
  no_visit_pair: 'no visit pair',
};

/** The words for a not-covered reason code ("outside the survey's footprint"), or undefined. */
export function notCoveredPhrase(reason: string): string | undefined {
  return Object.prototype.hasOwnProperty.call(PHRASE, reason) ? PHRASE[reason] : undefined;
}

/** Extra numbers a code does not carry, for the proposed words with a placeholder. */
export interface MissingContext {
  percent?: number;
  count?: number;
  why?: string;
}

function template(code: string): string | null {
  return codeTable.codes.find((c) => c.code === code)?.words ?? null;
}

/** Fills a template; null when words are missing or a placeholder has no value. */
function fill(key: string, vars: Record<string, string | number | undefined>): string | null {
  const words = template(key);
  if (words === null) return null;
  let open = false;
  const out = words.replace(/\{(\w+)\}/g, (_m, name: string) => {
    const v = vars[name];
    if (v === undefined) open = true;
    return String(v ?? '');
  });
  return open ? null : out;
}

const GENERIC = 'Not available for this hunt.';

/**
 * The words of one `hunt:<id>:<kind>...` code (A22.7.4), from shared/hunt-codes.json where it has
 * words. Codes are never shown raw: an unknown or malformed code gives a generic sentence.
 * ASSUMPTION: where the table has no words (no_sector, outside_footprint) or a number the code does
 * not carry (percent, count, why), a plain sentence without that number is used.
 */
export function missingWords(code: string, ctx: MissingContext = {}): string {
  const p = code.split(':');
  if (p[0] !== 'hunt' || !p[1] || !p[2]) return GENERIC;
  const kind = p[2];
  switch (kind) {
    case 'not_covered': {
      const where = p[3] ?? 'patch';
      const reason = p[4] ?? '';
      const square = /^square_(\d+)$/.exec(where)?.[1];
      const phrase = PHRASE[reason];
      const viaTable = fill(`hunt:<id>:not_covered:<where>:${reason}`, {
        square,
        percent: ctx.percent,
      });
      if (viaTable) return viaTable;
      if (square) return `Square ${square} not covered${phrase ? `: ${phrase}` : ''}.`;
      return `Part of the patch not covered${phrase ? `: ${phrase}` : ''}.`;
    }
    case 'needs_release':
      return (
        fill('hunt:<id>:needs_release:<release>', { release: p[3] }) ?? 'Opens with a data release.'
      );
    case 'not_built':
      return template('hunt:<id>:not_built') ?? GENERIC;
    case 'archive': {
      const service = p[3] ? catalogueName(p[3]) : 'An';
      return (
        fill('hunt:<id>:archive:<service>', { service, count: ctx.count }) ??
        `${service} archive not reachable. This hunt was not searched.`
      );
    }
    case 'known_check':
      return p[3] ? notCheckedWords(p[3]) : 'Not checked against a known-object catalogue.';
    case 'calibration':
      return p[3] === 'outside' || p[3] === 'none'
        ? (template(`hunt:<id>:calibration:${p[3]}`) ?? GENERIC)
        : GENERIC;
    case 'sample_limited': {
      const criterion = (p[3] ?? '').replace(/_/g, ' ');
      return (
        fill('hunt:<id>:sample_limited:<criterion>', { criterion, why: ctx.why }) ??
        (criterion
          ? `Limited to ${criterion} in this patch.`
          : 'The sample is limited in this patch.')
      );
    }
    case 'gate_not_passed':
      return template('hunt:<id>:gate_not_passed') ?? GENERIC;
    default:
      return GENERIC;
  }
}

/** Every code in words, without repeats. */
export function missingLines(codes: string[], ctx: MissingContext = {}): string[] {
  return [...new Set(codes.map((c) => missingWords(c, ctx)))];
}

// ---------------------------------------------------------------- hunt level

const STATE_WORDS: Record<HuntState, string> = {
  queued: 'waiting',
  running: 'running',
  paused: 'paused',
  done: 'done',
  failed: 'failed',
  stopped: 'stopped',
  not_covered: 'not covered',
};

/** The state in words, for the segment and the source line. */
export function stateWords(state: HuntState): string {
  return STATE_WORDS[state];
}

/**
 * What a done hunt counts, in one place for the hunt-switch segment and the scan card's row (#246),
 * so the two never disagree: its candidates when it has any; else what it measured, then what it
 * recovered; else a zero only when the record says 0 candidates, and nothing when the total is null
 * (never an invented zero). Detections under Measured only are counted by the callers.
 */
export type DoneTally =
  | { kind: 'candidates' | 'measured' | 'recovered'; n: number }
  | { kind: 'zero' }
  | { kind: 'none' };

export function doneTally(
  totals: Pick<HuntTotals, 'candidates' | 'recovered'>,
  rows: ReadonlyArray<{ status: HuntRowStatus }> | null,
): DoneTally {
  const { candidates, recovered } = totals;
  if (candidates) return { kind: 'candidates', n: candidates };
  // A characterisation hunt returns measurements of named objects, not candidates (A22.3.6).
  const measured = rows?.filter((r) => r.status === 'measurement').length ?? 0;
  if (measured) return { kind: 'measured', n: measured };
  if (recovered) return { kind: 'recovered', n: recovered };
  return candidates === 0 ? { kind: 'zero' } : { kind: 'none' };
}

/**
 * The hunt-switch segment label (A22.3.4): "Variables 24", "Known rocks 12", "Cold 2";
 * a hunt with no candidates shows what it did return: "Runaway 4 recovered", "IR excess 3 measured";
 * a hunt that is not done shows its state word and never a zero: "Slow movers failed".
 * Under Measured only the number is the detections count: "Variables 5 detections".
 */
export function segmentLabel(reply: HuntRows, measuredOnly: boolean): string {
  const name = huntName(reply.hunt);
  if (reply.state !== 'done') return `${name} ${stateWords(reply.state)}`;
  const detections = segmentDetections(reply, measuredOnly);
  if (detections !== null) return `${name} ${countWords(detections, 'detection', 'detections')}`;
  const t = doneTally(reply.totals, reply.rows);
  switch (t.kind) {
    case 'candidates':
      return `${name} ${t.n.toLocaleString('en-US')}`;
    case 'measured':
      return `${name} ${t.n} measured`;
    case 'recovered':
      return `${name} ${t.n} recovered`;
    case 'zero':
      return `${name} 0`;
    default:
      // A done hunt whose total is null shows its state, never an invented zero.
      return `${name} ${stateWords(reply.state)}`;
  }
}

const KNOWN_NOUN: Partial<Record<HuntId, string>> = {
  variables: 'variables',
  cold_worlds: 'cold worlds',
  asteroids: 'rocks',
  runaways: 'runaway stars',
  ir_excess: 'stars with infrared excess',
  dimmers: 'dimming stars',
};

/**
 * The empty state of a done hunt with no candidates (A22.3.4): "No candidates. 310 known variables
 * recovered." It says what was re-found, so a quiet patch is not read as a broken hunt. Under
 * Measured only: "No detections." Returns null when the hunt has candidates or rows to show.
 */
export function emptyStateWords(reply: HuntRows, measuredOnly: boolean): string | null {
  if (reply.state !== 'done') return null;
  if (measuredOnly)
    return reply.rows.length === 0 ? 'No detections in what this hunt searched.' : null;
  if (reply.totals.candidates) return null;
  const n = reply.totals.recovered ?? 0;
  const noun = KNOWN_NOUN[reply.hunt] ?? 'objects';
  return n > 0
    ? `No candidates. ${countWords(n, `known ${noun.replace(/s$/, '')}`, `known ${noun}`)} recovered.`
    : 'No candidates. No known objects were recovered either.';
}

export interface HuntStateWords {
  title: string;
  reasons: string[];
}

/**
 * A hunt that did not run to the end: its state and the reasons in words. A failed or not covered
 * hunt never shows a zero (A22.3.6). Null for a done hunt.
 */
export function unavailableWords(reply: HuntRows): HuntStateWords | null {
  if (reply.state === 'done') return null;
  const title: Record<Exclude<HuntState, 'done'>, string> = {
    queued: 'Waiting to run',
    running: 'Running',
    paused: 'Paused',
    failed: 'Failed',
    stopped: 'Stopped',
    not_covered: 'Not covered',
  };
  const reasons = missingLines(reply.missing);
  if (reasons.length === 0 && reply.state === 'not_covered') reasons.push(...coverageLines(reply));
  return { title: title[reply.state], reasons };
}

/** The coverage of a hunt in words (A22.3.4, A22.3.6): what is not covered, never "nothing found". */
export function coverageLines(reply: HuntRows): string[] {
  const { not_covered, squares_covered, squares_total } = reply.coverage;
  if (not_covered.length > 0) {
    const lines = not_covered.map((n) => missingWords(n.code));
    return [...new Set(lines)];
  }
  if (squares_covered !== undefined && squares_total !== undefined)
    return [`${squares_covered} of ${squares_total} squares covered.`];
  return reply.state === 'done' ? ['The whole patch is covered.'] : [];
}

/** The notes under a done hunt: its `missing` codes in words (limits, gate, calibration, failed queries). */
export function huntNotes(reply: HuntRows): string[] {
  return missingLines(reply.missing);
}

/** The source line as the API wrote it (releases, hunt version, coverage). */
export function sourceLine(reply: HuntRows): string {
  return reply.source_line;
}
