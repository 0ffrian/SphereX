// The row card (issue #226, A22.3.4 to A22.3.6, A22.8): every status of the fixtures, the words of
// the checks, rates and unchecked rows, and exactly what Measured only (R-11) hides.
import { act } from 'react';
import { describe, expect, it, vi } from 'vitest';
import type { HuntRow, HuntRowStatus } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';
import { huntFixtureReplies, huntFixtureRow, huntFixtureRows } from './huntRowsSource';
import { rowHeading } from './huntWords';
import { shownStatus } from './measuredView';
import { RowCard } from './RowCard';
import { useHarness } from './testHarness';

const ALL_ROWS = huntFixtureReplies().flatMap((r) => huntFixtureRows(r.hunt));
const STATUSES: HuntRowStatus[] = [
  'candidate',
  'recovery',
  'measurement',
  'unsure',
  'ruled_out',
  'unchecked',
  'possible',
];
const RAW = /hunt:|known_check|not_run|ruled_out|not_covered|gate_not_passed|[{}<>]/;
const row = (hunt: string, id: string): HuntRow => {
  const r = huntFixtureRow(hunt as HuntRow['hunt'], id);
  if (!r) throw new Error(`${hunt}/${id}`);
  return r;
};

describe('RowCard', () => {
  const h = useHarness();
  const draw = (
    r: HuntRow,
    measuredOnly = false,
    extra: Partial<Parameters<typeof RowCard>[0]> = {},
  ) => h.render(<RowCard row={r} measuredOnly={measuredOnly} {...extra} />);

  it('the fixtures carry every status', () => {
    expect([...new Set(ALL_ROWS.map((r) => r.status))].sort()).toEqual([...STATUSES].sort());
  });

  it.each(STATUSES)('renders a %s row with its heading, evidence, checks and footer', (status) => {
    const r = ALL_ROWS.find((x) => x.status === status)!;
    draw(r);
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe(rowHeading(r.row_id, r.status));
    expect(h.q('[data-testid="row-card"]')?.getAttribute('data-status')).toBe(status);
    expect(h.qa('[data-testid="row-evidence-list"] [data-key]')).toHaveLength(r.evidence.length);
    expect(h.qa('[data-check]')).toHaveLength(r.checks.length);
    expect(h.q('[data-testid="row-footer"]')).not.toBeNull();
    expect(h.q('[data-testid="row-version"]')?.textContent).toContain(r.hunt_version);
  });

  it('every row of every hunt keeps its tag on each value, and the check words and icons agree', () => {
    for (const r of ALL_ROWS) {
      draw(r);
      for (const e of h.qa('[data-testid="row-evidence-list"] [data-key]')) {
        const badge = e.querySelector(
          '[data-testid="provenance-badge"], [data-testid="badge-estimated"]',
        );
        expect(badge, `${r.hunt}/${r.row_id} ${e.dataset.key}`).not.toBeNull();
        // Measured values wear Measured, every other tag wears Estimated.
        expect(badge?.textContent).toMatch(
          e.dataset.tag === 'measured' ? /^Measured/ : /^Estimated/,
        );
      }
      for (const c of h.qa('[data-check]')) {
        const word = { pass: 'Passed', fail: 'Failed', not_run: 'Not run' }[
          c.dataset.result as 'pass' | 'fail' | 'not_run'
        ];
        expect(c.textContent).toContain(word);
        // The icon is a shape, so the result is never colour alone.
        expect(c.querySelector(`svg[data-icon="${c.dataset.result}"]`)).not.toBeNull();
      }
      expect(h.qa('[data-testid="row-caution"]').length).toBeLessThanOrEqual(1);
    }
  });

  it('a method or assumption sits behind a badge that a keyboard reaches and opens', () => {
    draw(row('variables', 'V1'));
    const type = h.q('[data-key="type"] [data-testid="badge-estimated"]')!;
    expect(type.tagName).toBe('BUTTON');
    expect(type.getAttribute('title')).toContain('random forest');
    act(() => type.click());
    expect(h.q('[data-key="type"] [data-testid="badge-estimated-note"]')?.textContent).toContain(
      'random forest',
    );
  });

  it('a candidate shows its rates with interval, scope and calibration id', () => {
    draw(row('variables', 'V1'));
    const text = h.q('[data-testid="row-footer"]')!.textContent!;
    expect(text).toContain('Completeness at this S/N: 0.90 (0.86 to 0.93)');
    expect(text).toContain('False candidates: 0.0019 to 0.0026 per star');
    expect(text).toContain('Calibration variables-1.0.0-fixture');
    expect(text).toContain('Hunt version 1.0.0');
    expect(h.q('[data-testid="row-caution"]')?.textContent).toContain('Crowded field');
  });

  it('rates: null says why in words and shows no number', () => {
    const none = ALL_ROWS.filter((r) => r.rates === null);
    expect(none.length).toBeGreaterThan(0);
    for (const r of none) {
      draw(r);
      const f = h.q('[data-testid="row-footer"]')!;
      expect(f.textContent).toMatch(/not measured/i);
      expect(f.querySelector('[data-testid="rate-line"]')).toBeNull();
      expect(f.textContent).toContain('No calibration table for this row');
    }
  });

  it('an unchecked row says it is not clean and never "not in" the catalogue', () => {
    const unchecked = ALL_ROWS.filter((r) => r.status === 'unchecked');
    expect(unchecked.length).toBeGreaterThan(0);
    for (const r of unchecked) {
      draw(r);
      const t = h.q('[data-testid="row-matches"]')!.textContent!;
      expect(t).toMatch(/Not checked against /);
      expect(h.q('[data-testid="row-unchecked"]')?.textContent).toContain('not a clean result');
      expect(t).not.toMatch(/not in /i);
      expect(h.q('[data-testid="row-heading"]')?.textContent).toMatch(/^Not checked /);
    }
  });

  it('a match names its catalogue, version and the date it was fetched', () => {
    draw(row('variables', 'V1'));
    const t = h.q('[data-testid="row-matches"]')!.textContent!;
    expect(t).toContain('Nothing in VSX within 5 arcsec, queried 2026-11-17');
    expect(t).toContain('VSX synthetic fixture 2026-11-15');
  });

  it('a hunt whose gate is not passed shows its note as words, no raw code', () => {
    draw(row('dimmers', 'D1'));
    expect(h.text()).not.toMatch(RAW);
  });

  it('the Export action is the default and a callback only', () => {
    const onExport = vi.fn();
    const r = row('variables', 'V1');
    draw(r, false, { onExport });
    const b = h.q('[data-testid="row-export"]') as HTMLButtonElement;
    expect(b.textContent).toBe('Export');
    expect(b.disabled).toBe(false);
    act(() => b.click());
    expect(onExport).toHaveBeenCalledWith(r);
    draw(r);
    expect((h.q('[data-testid="row-export"]') as HTMLButtonElement).disabled).toBe(true);
  });

  it('renders only the routes the row lists, as callbacks', () => {
    const onRoute = vi.fn();
    const r = row('variables', 'V1');
    draw(r, false, { onRoute });
    expect(h.qa('[data-testid="row-route"]')).toHaveLength(0);
    const withRoute = { ...r, routes: [{ id: 'vsx', verified_at: '2026-11-16' }] };
    draw(withRoute, false, { onRoute });
    const [b] = h.qa('[data-testid="row-route"]');
    expect(b?.textContent).toBe('Prepare for VSX');
    expect(b?.getAttribute('title')).toBe('Route checked 2026-11-16');
    act(() => b!.click());
    expect(onRoute).toHaveBeenCalledWith('vsx', withRoute);
  });

  it('draws the chart with each series tag', () => {
    draw(row('variables', 'V1'));
    const tags = h.qa('[data-series]').map((g) => [g.dataset.series, g.dataset.tag]);
    expect(tags).toContainEqual(['tess', 'measured']);
    expect(tags).toContainEqual(['fit', 'model_dependent']);
  });

  it('uses no claim word and no raw code in any row, in either mode', () => {
    for (const measured of [false, true]) {
      for (const r of ALL_ROWS) {
        draw(r, measured);
        expectNoClaimWords(h.text());
        expect(h.text(), `${r.hunt}/${r.row_id}`).not.toMatch(RAW);
      }
    }
  });
});

describe('RowCard under Measured only (R-11, D-21)', () => {
  const h = useHarness();
  const draw = (r: HuntRow, measuredOnly: boolean) =>
    h.render(<RowCard row={r} measuredOnly={measuredOnly} />);
  const keys = () => h.qa('[data-testid="row-evidence-list"] [data-key]').map((e) => e.dataset.key);
  const checks = () => h.qa('[data-check]').map((e) => e.dataset.check);

  it('hides the Estimated value, check, match, caution, model curve and rates of V1, and keeps the measured ones', () => {
    const r = row('variables', 'V1');
    draw(r, false);
    expect(keys()).toEqual(['period_d', 'amplitude', 'type']);
    expect(checks()).toEqual(['alias', 'second_dataset']);
    expect(h.q('[data-testid="row-matches"]')).not.toBeNull();
    expect(h.q('[data-testid="row-caution"]')).not.toBeNull();
    expect(h.q('[data-series="fit"]')).not.toBeNull();
    expect(h.qa('[data-testid="rate-line"]')).toHaveLength(2);

    draw(r, true);
    // Hidden:
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Row V1');
    expect(keys()).not.toContain('type');
    expect(checks()).not.toContain('alias');
    expect(h.q('[data-testid="row-matches"]')).toBeNull();
    expect(h.q('[data-testid="row-caution"]')).toBeNull();
    expect(h.q('[data-series="fit"]')).toBeNull();
    expect(h.qa('[data-testid="rate-line"]')).toHaveLength(0);
    expect(h.q('[data-testid="rates-hidden"]')).not.toBeNull();
    expect(h.text()).not.toMatch(/suggested|Completeness at this|False candidates:|VSX|Candidate/);
    // Still shown, each with its tag:
    expect(keys()).toEqual(['period_d', 'amplitude']);
    expect(checks()).toEqual(['second_dataset']);
    expect(h.q('[data-series="tess"]')).not.toBeNull();
    expect(h.q('[data-testid="row-facts"]')?.textContent).toBe('Period 0.4127 d · Depth 0.18');
    expect(h.q('[data-testid="row-export"]')).not.toBeNull();
    expect(h.q('[data-testid="row-version"]')?.textContent).toContain('Hunt version 1.0.0');
    for (const e of h.qa('[data-key]')) expect(e.dataset.tag).toBe('measured');
  });

  it('hides exactly the non-measured evidence, checks and series of every fixture row', () => {
    for (const r of ALL_ROWS) {
      draw(r, true);
      const id = `${r.hunt}/${r.row_id}`;
      expect(keys(), id).toEqual(r.evidence.filter((e) => e.tag === 'measured').map((e) => e.key));
      expect(checks(), id).toEqual(r.checks.filter((c) => c.tag === 'measured').map((c) => c.id));
      expect(
        h.qa('[data-series]').map((g) => g.dataset.tag),
        id,
      ).toSatisfy((tags: (string | undefined)[]) => tags.every((t) => t === 'measured'));
      expect(h.q('[data-testid="row-caution"]'), id).toBeNull();
      // A status that rests on a catalogue match is hidden; measurement and unsure stay (R-11).
      const status = shownStatus(r.status, true);
      expect(h.q('[data-testid="row-heading"]')?.textContent, id).toBe(
        rowHeading(r.row_id, status),
      );
      expect(h.q('[data-testid="row-card"]')?.getAttribute('data-status'), id).toBe(
        status ?? 'hidden',
      );
      expect(status === null, id).toBe(!['measurement', 'unsure'].includes(r.status));
    }
  });

  it('a measurement keeps its status word (it is not a match result); a candidate falls back to "Row"', () => {
    draw(row('asteroids', 'K2'), true);
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Measurement K2');
    draw(row('asteroids', 'T1'), true);
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Row T1');
  });

  it('an unchecked row shows no match words under Measured only', () => {
    draw(row('variables', 'V5'), true);
    expect(h.q('[data-testid="row-unchecked"]')).toBeNull();
    expect(h.text()).not.toMatch(/Not checked against|VSX/);
  });
});
