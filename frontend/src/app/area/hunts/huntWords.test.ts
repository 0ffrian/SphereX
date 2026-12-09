import { describe, expect, it } from 'vitest';
import type { HuntRowStatus } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';
import codes from '../../../../../shared/hunt-codes.json';
import { huntFixtureReplies, huntFixtureRows } from './huntRowsSource';
import {
  STATUS_WORDS,
  candidatesCount,
  checkWords,
  completenessWords,
  coverageLines,
  detectionsWords,
  emptyStateWords,
  falseCandidatesWords,
  huntNotes,
  matchWords,
  missingWords,
  ratesNotMeasuredWords,
  rowHeading,
  segmentLabel,
  sourceLine,
  totalWords,
  uncheckedWords,
  unavailableWords,
} from './huntWords';

const replies = huntFixtureReplies();
const rows = replies.flatMap((r) => huntFixtureRows(r.hunt));
const RAW = /hunt:|_not_|known_check|not_run|ruled_out|\bnot_covered\b|<|\{/;

/** Every string the modules can emit for the fixtures. */
function allWords(): string[] {
  const out: string[] = [];
  for (const s of Object.values(STATUS_WORDS)) out.push(s.label, s.meaning);
  for (const reply of replies)
    for (const m of [true, false]) {
      out.push(
        segmentLabel(reply, m),
        sourceLine(reply),
        ...coverageLines(reply),
        ...huntNotes(reply),
      );
      const e = emptyStateWords(reply, m);
      if (e) out.push(e);
      const u = unavailableWords(reply);
      if (u) out.push(u.title, ...u.reasons);
      for (const [k, n] of Object.entries(reply.totals) as [
        keyof typeof reply.totals,
        number | null,
      ][]) {
        const w = totalWords(k, n);
        if (w) out.push(w);
      }
      const d = detectionsWords(reply.rows.length);
      if (d) out.push(d);
    }
  for (const row of rows) {
    out.push(
      rowHeading(row.row_id, row.status),
      uncheckedWords(row),
      ratesNotMeasuredWords(row.missing),
    );
    for (const c of row.checks) out.push(checkWords(c).result);
    for (const m of row.matches) out.push(matchWords(m).text);
    for (const w of [completenessWords(row.rates), falseCandidatesWords(row.rates)])
      if (w) out.push(w.line, w.detail);
  }
  return out;
}

describe('statuses', () => {
  it('has words for every status in the fixtures', () => {
    const seen = new Set<HuntRowStatus>(rows.map((r) => r.status));
    expect(seen.size).toBe(7);
    for (const s of seen) {
      expect(STATUS_WORDS[s].label).not.toMatch(RAW);
      expect(rowHeading('V7', s)).toBe(`${STATUS_WORDS[s].label} V7`);
    }
    expect(rowHeading('V7', null)).toBe('Row V7');
    expect(candidatesCount(24)).toBe('24 candidates');
    expect(candidatesCount(1)).toBe('1 candidate');
  });
});

describe('claims and raw codes', () => {
  it('no emitted string makes an A22.3.6 claim or shows a raw code', () => {
    const words = allWords();
    expect(words.length).toBeGreaterThan(100);
    for (const w of words) {
      expectNoClaimWords(w);
      expect(w, w).not.toMatch(RAW);
    }
  });
});

describe('checks, matches, unchecked', () => {
  it('words every check result', () => {
    const results = new Set(rows.flatMap((r) => r.checks.map((c) => c.result)));
    expect(results).toEqual(new Set(['pass', 'fail', 'not_run']));
    const got = rows.flatMap((r) => r.checks.map((c) => checkWords(c).result));
    expect(new Set(got)).toEqual(new Set(['Passed', 'Failed', 'Not run']));
  });

  it('never says "not in VSX" for an error, and keeps the tag', () => {
    const errors = rows.flatMap((r) => r.matches.filter((m) => m.result === 'error'));
    expect(errors.length).toBeGreaterThan(0);
    for (const m of errors) {
      const w = matchWords(m);
      expect(w.text).toMatch(/^Not checked against /);
      expect(w.text).not.toMatch(/not in/i);
      expect(w.tag).toBe(m.tag);
    }
    for (const m of rows.flatMap((r) => r.matches)) expect(matchWords(m).tag).toBe(m.tag);
  });

  it('words every unchecked row', () => {
    const unchecked = rows.filter((r) => r.status === 'unchecked');
    expect(unchecked.length).toBeGreaterThan(0);
    for (const r of unchecked)
      expect(uncheckedWords(r)).toMatch(/^Not checked against .*not a clean result\.$/);
    expect(uncheckedWords({ matches: [], missing: [] })).toMatch(/not a clean result/);
  });
});

describe('rates', () => {
  it('words the completeness line with its interval, source and calibration id', () => {
    const v1 = rows.find((r) => r.row_id === 'V1')!;
    const w = completenessWords(v1.rates)!;
    expect(w.line).toBe('Completeness at this S/N: 0.90 (0.86 to 0.93)');
    expect(w.detail).toContain('variables-1.0.0-fixture');
    expect(w.tag).toBe('model_dependent');
    expect(falseCandidatesWords(v1.rates)?.line).toBe(
      'False candidates: 0.0019 to 0.0026 per star',
    );
  });

  it('shows no rate without every part, and has words for rates: null', () => {
    const v1 = rows.find((r) => r.row_id === 'V1')!;
    const c = v1.rates!.completeness!;
    expect(completenessWords({ completeness: { ...c, calibration_id: '' } })).toBeNull();
    expect(completenessWords({ completeness: { ...c, from: '' } })).toBeNull();
    expect(completenessWords({})).toBeNull();
    expect(completenessWords(null)).toBeNull();
    expect(
      falseCandidatesWords({
        false_candidates: { ...v1.rates!.false_candidates!, controls: [] as never },
      }),
    ).toBeNull();
    const nulls = rows.filter((r) => r.rates === null);
    expect(nulls.length).toBeGreaterThan(0);
    for (const r of nulls) {
      expect(ratesNotMeasuredWords(r.missing)).toMatch(/not measured/);
      expect(completenessWords(r.rates)).toBeNull();
    }
    expect(ratesNotMeasuredWords(['hunt:variables:calibration:outside'])).toBe(
      'Completeness not measured for this kind of row.',
    );
  });
});

describe('missing codes', () => {
  it('translates the proposed words of the code table and never returns a code', () => {
    expect(missingWords('hunt:variables:not_covered:square_29:no_visit_pair')).toBe(
      'Square 29 not covered. No visit pair.',
    );
    expect(missingWords('hunt:variables:not_covered:patch:south_of_ztf', { percent: 29 })).toBe(
      "29% of the patch not covered: south of ZTF's reach.",
    );
    expect(missingWords('hunt:gaia:needs_release:Gaia DR4')).toBe('Opens with Gaia DR4.');
    expect(missingWords('hunt:x:not_built')).toBe('Not available yet.');
    expect(missingWords('hunt:variables:known_check:vsx')).toBe('Not checked against VSX.');
    expect(missingWords('hunt:slow_movers:archive:tess')).toBe(
      'TESS archive not reachable. This hunt was not searched.',
    );
    expect(missingWords('hunt:slow_movers:archive:tess', { count: 4 })).toBe(
      'TESS archive not reachable. 4 squares not searched.',
    );
    expect(missingWords('hunt:dimmers:gate_not_passed')).toMatch(/known objects only/);
    expect(missingWords('hunt:v:sample_limited:r_lt_18')).toBe('Limited to r lt 18 in this patch.');
    expect(missingWords('garbage')).toBe('Not available for this hunt.');
    expect(missingWords('hunt:v:mystery:x')).not.toContain('mystery');
  });

  it('has an output for every code pattern of the table', () => {
    for (const { code } of codes.codes) {
      const concrete = code
        .replace(/<id>/, 'variables')
        .replace(/<where>/, 'patch')
        .replace(/<(\w+)>/g, 'abc');
      expect(missingWords(concrete), concrete).not.toMatch(RAW);
    }
  });
});

describe('hunt level words', () => {
  const by = (id: string) => replies.find((r) => r.hunt === id)!;

  it('labels the segments (A22.3.4)', () => {
    expect(segmentLabel(by('variables'), false)).toBe('Variables 1');
    expect(segmentLabel(by('dimmers'), false)).toBe('Dimmers 2 recovered');
    expect(segmentLabel(by('ir_excess'), false)).toBe('IR excess 1 measured');
    expect(segmentLabel(by('variables'), true)).toBe('Variables 5 detections');
    expect(segmentLabel(by('slow_movers'), false)).toBe('Slow movers failed');
    expect(segmentLabel(by('active_asteroids'), true)).toBe('Active rocks not covered');
    for (const r of replies) expect(segmentLabel(r, false)).not.toMatch(/ 0$/);
  });

  it('says why a failed or not covered hunt has no rows, never zero', () => {
    const failed = unavailableWords(by('slow_movers'))!;
    expect(failed.title).toBe('Failed');
    expect(failed.reasons).toEqual(['TESS archive not reachable. This hunt was not searched.']);
    const nc = unavailableWords(by('active_asteroids'))!;
    expect(nc.title).toBe('Not covered');
    expect(nc.reasons.length).toBeGreaterThan(0);
    expect(unavailableWords(by('variables'))).toBeNull();
    expect(emptyStateWords(by('slow_movers'), false)).toBeNull();
  });

  it('words the empty state and the coverage', () => {
    const empty = {
      ...by('variables'),
      totals: { ...by('variables').totals, candidates: 0, recovered: 310 },
    };
    expect(emptyStateWords(empty, false)).toBe('No candidates. 310 known variables recovered.');
    expect(emptyStateWords(by('variables'), false)).toBeNull();
    expect(emptyStateWords({ ...empty, rows: [] }, true)).toMatch(/^No detections/);
    expect(coverageLines(by('cold_worlds'))).toEqual([
      "Part of the patch not covered: outside the survey's footprint.",
    ]);
    expect(coverageLines(by('asteroids'))).toEqual(['4 of 4 squares covered.']);
    expect(huntNotes(by('dimmers'))[0]).toMatch(/known objects only/);
  });
});
