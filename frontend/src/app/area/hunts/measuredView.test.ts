import { describe, expect, it } from 'vitest';
import type { HuntRowStatus } from '@/contract';
import { huntFixtureReplies, huntFixtureRows } from './huntRowsSource';
import {
  measuredFacts,
  neutralTitle,
  segmentShowsCount,
  shownStatus,
  shownTotals,
  viewRow,
  viewSummary,
} from './measuredView';

const replies = huntFixtureReplies();
const allRows = replies.flatMap((r) => huntFixtureRows(r.hunt));
const STATUSES: HuntRowStatus[] = [
  'candidate',
  'recovery',
  'measurement',
  'unsure',
  'ruled_out',
  'unchecked',
  'possible',
];

describe('fixtures cover every status (R-11)', () => {
  it('has a row of each of the seven statuses', () => {
    expect(new Set(allRows.map((r) => r.status))).toEqual(new Set(STATUSES));
  });
});

describe('measured view off', () => {
  it('returns everything unchanged', () => {
    for (const reply of replies) {
      expect(shownTotals(reply, false)).toEqual({ kind: 'matched', totals: reply.totals });
      for (const s of reply.rows) expect(viewSummary(s, false)).toBe(s);
    }
    for (const row of allRows) expect(viewRow(row, false)).toBe(row);
  });
});

describe('measured only (R-11, A22.8)', () => {
  it('hides match-derived statuses and keeps measurement and unsure', () => {
    const shown = STATUSES.filter((s) => shownStatus(s, true) !== null);
    expect(shown).toEqual(['measurement', 'unsure']);
    for (const s of STATUSES) expect(shownStatus(s, false)).toBe(s);
  });

  it('shows the detections count and no match-based total', () => {
    for (const reply of replies) {
      const t = shownTotals(reply, true);
      expect(t.kind).toBe('detections');
      if (t.kind === 'detections')
        expect(t.detections).toBe(reply.state === 'done' ? reply.rows.length : null);
      expect(JSON.stringify(t)).not.toContain('candidates');
    }
  });

  it('shows a segment count for done hunts only', () => {
    for (const reply of replies)
      for (const m of [true, false])
        expect(segmentShowsCount(reply, m)).toBe(reply.state === 'done');
  });

  it('gives every row a neutral title, no hidden status and no estimated value', () => {
    for (const reply of replies)
      for (const s of reply.rows) {
        const v = viewSummary(s, true);
        expect(v.title).toBe(neutralTitle(s.row_id));
        expect(v.facts).toBeNull();
        expect(v.status === null).toBe(!['measurement', 'unsure'].includes(s.status));
      }
    for (const row of allRows) {
      const v = viewRow(row, true);
      expect(v.title).toBe(`Row ${row.row_id}`);
      expect(v.matches).toEqual([]);
      expect(v.rates).toBeNull();
      expect(v.caution).toBeUndefined();
      expect(v.evidence.every((e) => e.tag === 'measured')).toBe(true);
      expect(v.checks.every((c) => c.tag === 'measured')).toBe(true);
      expect(v.series.every((s) => s.tag === 'measured')).toBe(true);
      expect(v.provenance.every((p) => p.tag === 'measured')).toBe(true);
      expect(v.missing.some((c) => c.includes(':known_check:'))).toBe(false);
      // Nothing measured is lost, nothing estimated stays.
      expect(v.evidence).toEqual(row.evidence.filter((e) => e.tag === 'measured'));
      expect(v.series).toEqual(row.series.filter((s) => s.tag === 'measured'));
      expect(v.facts).toBe(measuredFacts(row.evidence));
      expect(v.facts).not.toMatch(/suggested/);
    }
  });

  it('hides a derived type suggestion but keeps the period (V1)', () => {
    const v1 = allRows.find((r) => r.row_id === 'V1')!;
    const v = viewRow(v1, true);
    expect(v.evidence.map((e) => e.key)).toEqual(['period_d', 'amplitude']);
    expect(v1.evidence.map((e) => e.key)).toContain('type');
    expect(v.facts).toBe('Period 0.4127 d · Depth 0.18');
  });

  it('hides model curves (model_dependent series) wherever a fixture has one', () => {
    const withModel = allRows.filter((r) => r.series.some((s) => s.tag !== 'measured'));
    for (const r of withModel) expect(viewRow(r, true).series.length).toBeLessThan(r.series.length);
  });
});
