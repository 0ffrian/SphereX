// The results card by hunt (issue #226, A22.3.4, A22.3.6, A22.8): every hunt of the fixtures, the
// totals as the reply states them, failed and not covered hunts, the empty state, Measured only
// (R-11), the keyboard path, focus and the phone layout. Fixtures only.
import { act } from 'react';
import { describe, expect, it, vi } from 'vitest';
import type { HuntId, HuntRow, HuntRows } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';
import { HuntResults } from './HuntResults';
import { HuntResultsFixture } from './HuntResultsFixture';
import { huntFixtureReplies, huntFixtureRow } from './huntRowsSource';
import { segmentLabel } from './huntWords';
import { setMeasuredOnly, useHarness } from './testHarness';

const REPLIES = huntFixtureReplies();
const reply = (hunt: HuntId): HuntRows => REPLIES.find((r) => r.hunt === hunt)!;
const RAW = /hunt:|known_check|not_run|ruled_out|not_covered|gate_not_passed|_not_|[{}<>]/;

describe('HuntResults', () => {
  const h = useHarness();
  const noop = () => undefined;
  const draw = (
    hunt: HuntId,
    rowId: string | null = null,
    over: { replies?: HuntRows[]; row?: HuntRow | null } = {},
  ) =>
    h.render(
      <HuntResults
        replies={over.replies ?? REPLIES}
        hunt={hunt}
        rowId={rowId}
        row={
          over.row !== undefined ? over.row : rowId ? (huntFixtureRow(hunt, rowId) ?? null) : null
        }
        subtitle="Scan · 12.0° × 7.2° · 6 hunts"
        onSelectHunt={noop}
        onSelectRow={noop}
      />,
    );
  const segs = () => h.qa('[data-testid="hunt-switch"] [role="radio"]');
  const tiles = () => h.qa('[data-testid="hunt-totals"] [data-total]').map((t) => t.textContent);

  it('has the header, the hunt switch, the source line and the landmarks in order', () => {
    draw('variables', 'V1');
    expect(h.q('h2')?.textContent).toBe('Discovery');
    expect(h.host().textContent).toContain('Scan · 12.0° × 7.2° · 6 hunts');
    const section = h.q('section[data-testid="area-card"]')!;
    expect(section.getAttribute('aria-labelledby')).toBe(h.q('h2')!.id);
    // h2 (card) before h3 (row) before h4 (row sections and chart): no level is skipped.
    const levels = h.qa('h2, h3, h4').map((e) => Number(e.tagName[1]));
    expect(levels[0]).toBe(2);
    expect(levels[1]).toBe(3);
    expect(levels.slice(2).every((l) => l === 4)).toBe(true);
    expect(h.q('[data-testid="hunt-source"]')?.textContent).toContain(
      'Done · ZTF DR24 and TESS (synthetic fixture) · variables v1.0.0 · 52,000 stars',
    );
  });

  it('the switch has one segment per hunt, worded by segmentLabel, and the chosen one is checked', () => {
    draw('cold_worlds');
    expect(segs().map((s) => s.textContent)).toEqual(REPLIES.map((r) => segmentLabel(r, false)));
    expect(segs().filter((s) => s.getAttribute('aria-checked') === 'true')).toHaveLength(1);
    expect(h.q('[data-testid="hunt-seg-cold_worlds"]')?.getAttribute('aria-checked')).toBe('true');
    // A hunt that failed or is not covered shows its state, never a zero.
    expect(h.q('[data-testid="hunt-seg-slow_movers"]')?.textContent).toBe('Slow movers failed');
    expect(h.q('[data-testid="hunt-seg-active_asteroids"]')?.textContent).toBe(
      'Active rocks not covered',
    );
    expect(h.q('[data-testid="hunt-switch"]')?.getAttribute('role')).toBe('radiogroup');
  });

  it.each(REPLIES.filter((r) => r.state === 'done').map((r) => [r.hunt] as const))(
    "%s: the totals are the reply's own numbers",
    (hunt) => {
      const r = reply(hunt);
      draw(hunt);
      const t = r.totals;
      expect(h.q(`[data-total="candidates"]`)?.textContent).toBe(
        `${t.candidates}${t.candidates === 1 ? 'candidate' : 'candidates'}`,
      );
      expect(h.q('[data-total="recovered"] b')?.textContent).toBe(String(t.recovered));
      expect(h.q('[data-total="unsure"] b')?.textContent).toBe(String(t.unsure));
      expect(h.q('[data-total="ruled_out"] b')?.textContent ?? '0').toBe(String(t.ruled_out));
      expect(h.q('[data-total="unchecked"] b')?.textContent ?? '0').toBe(String(t.unchecked));
    },
  );

  it('shows a changed total, never a recount of the rows', () => {
    const v = reply('variables');
    const changed: HuntRows = {
      ...v,
      totals: { candidates: 24, recovered: 310, ruled_out: 3, unsure: 6, unchecked: 2 },
    };
    draw('variables', null, { replies: [changed] });
    expect(tiles()).toEqual([
      '24candidates',
      '310known objects recovered',
      '6unsure',
      '3ruled out',
      '2not checked',
    ]);
    expect(h.q('[data-total="unchecked"] div')?.getAttribute('data-tone')).toBe('warn');
    expect(segs()[0]?.textContent).toBe('Variables 24');
    // The list itself still lists the five rows the reply carries.
    expect(h.qa('[data-testid="hunt-row"]')).toHaveLength(v.rows.length);
  });

  it('lists each row with its status in words and its square', () => {
    draw('asteroids');
    const rows = h.qa('[data-testid="hunt-row"]');
    expect(rows.map((r) => r.dataset.status)).toEqual(reply('asteroids').rows.map((r) => r.status));
    const t1 = rows.find((r) => r.dataset.row === 'T1')!;
    expect(t1.querySelector('[data-testid="hunt-row-status"]')?.textContent).toMatch(/^Candidate/);
    expect(rows.find((r) => r.dataset.row === 'T4')?.textContent).toContain('Not checked');
    expect(t1.textContent).toMatch(/squares? \d/);
  });

  it('a failed hunt says why in words: no zero, no tiles, no "nothing found"', () => {
    draw('slow_movers');
    const u = h.q('[data-testid="hunt-unavailable"]')!;
    expect(u.textContent).toContain('Failed');
    expect(u.textContent).toContain('TESS archive not reachable');
    expect(h.q('[data-testid="hunt-totals"]')).toBeNull();
    expect(h.q('[data-testid="hunt-rows"]')).toBeNull();
    expect(h.q('[data-testid="hunt-empty"]')).toBeNull();
    expect(h.text()).not.toMatch(/\b0 candidates|nothing found|No candidates/i);
    expect(h.q('[data-testid="hunt-results"]')?.getAttribute('data-state')).toBe('failed');
  });

  it('a not covered hunt lists every square it could not search, never a zero', () => {
    draw('active_asteroids');
    const u = h.q('[data-testid="hunt-unavailable"]')!;
    expect(u.textContent).toContain('Not covered');
    for (const n of [0, 1, 2, 3]) expect(u.textContent).toContain(`Square ${n} not covered`);
    expect(h.q('[data-testid="hunt-totals"]')).toBeNull();
    expect(h.text()).not.toMatch(/\b0 candidates|nothing found/i);
  });

  it('a stopped hunt with no reason code still gives words', () => {
    const stopped: HuntRows = { ...reply('slow_movers'), state: 'stopped', missing: [] };
    draw('slow_movers', null, { replies: [stopped] });
    expect(h.q('[data-testid="hunt-unavailable"]')?.textContent).toContain('Stopped');
    expect(h.q('[data-testid="hunt-unavailable"]')?.textContent).toContain(
      'No reason was reported.',
    );
  });

  it('an empty done hunt reads as a normal result and says what it re-found', () => {
    const empty: HuntRows = {
      ...reply('variables'),
      rows: [],
      totals: { candidates: 0, recovered: 310, ruled_out: 0, unsure: 0, unchecked: 0 },
    };
    draw('variables', null, { replies: [empty] });
    expect(h.q('[data-testid="hunt-empty"]')?.textContent).toBe(
      'No candidates. 310 known variables recovered.',
    );
    expect(h.q('[data-total="candidates"] b')?.textContent).toBe('0');
    expect(h.q('[data-testid="hunt-rows"]')).toBeNull();
  });

  it('an experimental hunt shows its note and recoveries only', () => {
    draw('dimmers');
    expect(h.q('[data-testid="hunt-notes"]')?.textContent).toBeTruthy();
    expect(h.q('[data-testid="hunt-notes"]')?.textContent).not.toMatch(RAW);
    expect(h.q('[data-testid="hunt-empty"]')?.textContent).toContain('recovered');
    expect(h.qa('[data-testid="hunt-row"]').every((r) => r.dataset.status === 'recovery')).toBe(
      true,
    );
    expect(h.q('[data-testid="hunt-seg-dimmers"]')?.textContent).toBe('Dimmers 2 recovered');
  });

  it('the footer is always there: a row gives its rates, no row says to pick one', () => {
    draw('variables');
    expect(h.q('[data-testid="row-footer"]')?.textContent).toContain('Select a row');
    expect(h.q('[data-testid="row-version"]')?.textContent).toBe('Hunt version 1.0.0');
    draw('variables', 'V1');
    expect(h.qa('[data-testid="row-footer"]')).toHaveLength(1);
    expect(h.q('[data-testid="row-footer"]')?.textContent).toContain('Completeness at this S/N');
    draw('slow_movers');
    expect(h.q('[data-testid="row-footer"]')).not.toBeNull();
  });

  it('has no "Your credit" line', () => {
    draw('variables', 'V1');
    expect(h.text()).not.toMatch(/credit/i);
  });

  it('the provenance line names what is Measured and what is Estimated, with D-02 badges', () => {
    draw('variables', 'V1');
    const p = h.q('[data-testid="hunt-provenance"]')!;
    expect(p.textContent).toContain('MeasuredPeriod, Depth');
    expect(p.textContent).toContain('EstimatedType');
  });

  it('several sources of one tag share one badge group with no repeated key', () => {
    const v = reply('variables');
    const two: HuntRows = {
      ...v,
      provenance: [
        { keys: ['a'], tag: 'measured', source: 'ZTF DR24' },
        { keys: ['b'], tag: 'measured', source: 'TESS' },
      ],
    } as HuntRows;
    const err = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    draw('variables', null, { replies: [two] });
    const p = h.q('[data-testid="hunt-provenance"]')!;
    expect(p.textContent).toContain('MeasuredZTF DR24; TESS');
    expect(err).not.toHaveBeenCalled();
    err.mockRestore();
  });

  it('renders every hunt and row with no claim word and no raw code, in both modes', () => {
    for (const measured of [false, true]) {
      setMeasuredOnly(measured);
      for (const r of REPLIES) {
        draw(r.hunt);
        expectNoClaimWords(h.text());
        expect(h.text(), r.hunt).not.toMatch(RAW);
        for (const s of r.rows) {
          draw(r.hunt, s.row_id);
          const text = h.text();
          expectNoClaimWords(text);
          expect(text, `${r.hunt}/${s.row_id}`).not.toMatch(RAW);
          expect(h.q('[data-testid="row-card"]')?.getAttribute('data-row')).toBe(s.row_id);
        }
      }
    }
  });

  it('renders every status through the card', () => {
    const seen = new Set<string>();
    for (const r of REPLIES)
      for (const s of r.rows) {
        draw(r.hunt, s.row_id);
        seen.add(h.q('[data-testid="row-card"]')!.dataset.status!);
      }
    expect([...seen].sort()).toEqual(
      [
        'candidate',
        'measurement',
        'possible',
        'recovery',
        'ruled_out',
        'unchecked',
        'unsure',
      ].sort(),
    );
  });
});

describe('HuntResults under Measured only (R-11, D-21)', () => {
  const h = useHarness();
  const noop = () => undefined;
  const draw = (hunt: HuntId, rowId: string | null = null) =>
    h.render(
      <HuntResults
        replies={REPLIES}
        hunt={hunt}
        rowId={rowId}
        row={rowId ? (huntFixtureRow(hunt, rowId) ?? null) : null}
        onSelectHunt={noop}
        onSelectRow={noop}
      />,
    );

  it('the tiles show the number of detections only, and the segments say detections', () => {
    setMeasuredOnly(true);
    draw('variables');
    const t = h.qa('[data-testid="hunt-totals"] [data-total]');
    expect(t).toHaveLength(1);
    expect(t[0]?.textContent).toBe('5detections');
    expect(h.q('[data-testid="hunt-totals"]')?.hasAttribute('data-measured')).toBe(true);
    expect(h.q('[data-total="recovered"]')).toBeNull();
    expect(h.q('[data-testid="hunt-seg-variables"]')?.textContent).toBe('Variables 5 detections');
    // A hunt that did not run still shows its state, never a zero detections.
    expect(h.q('[data-testid="hunt-seg-slow_movers"]')?.textContent).toBe('Slow movers failed');
  });

  it('hides the match-derived statuses and titles, and keeps the rows, squares and measurement words', () => {
    setMeasuredOnly(true);
    draw('asteroids');
    const rows = h.qa('[data-testid="hunt-row"]');
    expect(rows).toHaveLength(7);
    const shown = Object.fromEntries(rows.map((r) => [r.dataset.row, r.dataset.status]));
    // Hidden: candidate, recovery, ruled_out, unchecked, possible. Shown: measurement, unsure.
    expect(shown).toEqual({
      K1: 'hidden',
      K2: 'measurement',
      T1: 'hidden',
      T2: 'hidden',
      T3: 'unsure',
      T4: 'hidden',
      T5: 'hidden',
    });
    for (const r of rows) {
      expect(r.querySelector('.sx-kr-nm > span')?.textContent).toBe(`Row ${r.dataset.row}`);
      expect(r.textContent).toMatch(/squares? \d/);
      expect(r.querySelector('small')).toBeNull();
    }
    expect(h.text()).not.toMatch(/Candidate|Recovery|Ruled out|Not checked|Possible/);
  });

  it('the open row follows the same rule, with a note that Estimated values are hidden', () => {
    setMeasuredOnly(true);
    draw('variables', 'V1');
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Row V1');
    expect(h.q('[data-testid="hunt-provenance"]')?.textContent).toContain('MeasuredPeriod, Depth');
    expect(h.q('[data-testid="hunt-provenance"]')?.textContent).not.toContain('Type');
    expect(h.q('[data-testid="hunt-provenance"]')?.textContent).toContain(
      'hidden under Measured only',
    );
    expect(h.q('[data-testid="row-matches"]')).toBeNull();
  });

  it('switching back restores everything without a reload', () => {
    setMeasuredOnly(true);
    draw('variables', 'V1');
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Row V1');
    setMeasuredOnly(false);
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Candidate V1');
    expect(h.q('[data-total="recovered"]')).not.toBeNull();
    expect(h.q('[data-testid="row-matches"]')).not.toBeNull();
  });

  it('an empty hunt says "No detections"', () => {
    setMeasuredOnly(true);
    const empty: HuntRows = { ...reply('variables'), rows: [] };
    h.render(
      <HuntResults
        replies={[empty]}
        hunt="variables"
        rowId={null}
        row={null}
        onSelectHunt={noop}
        onSelectRow={noop}
      />,
    );
    expect(h.q('[data-testid="hunt-empty"]')?.textContent).toContain('No detections');
    expect(h.q('[data-total="detections"] b')?.textContent).toBe('0');
  });
});

describe('HuntResultsFixture: keyboard, focus and announcements', () => {
  const h = useHarness();
  const key = (el: Element, k: string) =>
    act(() => {
      el.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
    });
  const checked = () =>
    h
      .qa('[data-testid="hunt-switch"] [role="radio"]')
      .find((s) => s.getAttribute('aria-checked') === 'true')!;

  it('arrow keys move through the hunts, wrap, and Home and End jump; only the chosen one is a tab stop', () => {
    h.render(<HuntResultsFixture />);
    const radios = h.qa('[data-testid="hunt-switch"] [role="radio"]');
    expect(radios.filter((r) => r.tabIndex === 0)).toHaveLength(1);
    expect(checked().dataset.testid).toBe('hunt-seg-variables');
    key(checked(), 'ArrowRight');
    expect(checked().dataset.testid).toBe('hunt-seg-cold_worlds');
    expect(document.activeElement).toBe(checked());
    key(checked(), 'ArrowDown');
    expect(checked().dataset.testid).toBe('hunt-seg-asteroids');
    key(checked(), 'ArrowLeft');
    expect(checked().dataset.testid).toBe('hunt-seg-cold_worlds');
    key(checked(), 'End');
    expect(checked().dataset.testid).toBe(radios[radios.length - 1]!.dataset.testid);
    key(checked(), 'ArrowRight');
    expect(checked().dataset.testid).toBe('hunt-seg-variables');
    key(checked(), 'ArrowLeft');
    expect(checked().dataset.testid).toBe(radios[radios.length - 1]!.dataset.testid);
    key(checked(), 'Home');
    expect(checked().dataset.testid).toBe('hunt-seg-variables');
    expect(h.q('[data-testid="hunt-results"]')?.dataset.hunt).toBe('variables');
  });

  it('clicking a segment switches the hunt and clears the open row', () => {
    h.render(<HuntResultsFixture initialRow="V1" />);
    expect(h.q('[data-testid="row-card"]')).not.toBeNull();
    act(() => h.q('[data-testid="hunt-seg-asteroids"]')!.click());
    expect(h.q('[data-testid="hunt-results"]')?.dataset.hunt).toBe('asteroids');
    expect(h.q('[data-testid="row-card"]')).toBeNull();
  });

  it('a row is a native button (Enter and Space press it); choosing it opens the card and moves focus to its heading', () => {
    h.render(<HuntResultsFixture />);
    const v1 = h.q('[data-testid="hunt-row"][data-row="V1"]')!;
    expect(v1.tagName).toBe('BUTTON');
    expect(v1.getAttribute('type')).toBe('button');
    expect(v1.getAttribute('aria-current')).toBeNull();
    v1.focus();
    act(() => v1.click());
    expect(h.q('[data-testid="hunt-row"][data-row="V1"]')?.getAttribute('aria-current')).toBe(
      'true',
    );
    const heading = h.q('[data-testid="row-heading"]')!;
    expect(heading.textContent).toBe('Candidate V1');
    expect(document.activeElement).toBe(heading);
    act(() => h.q('[data-testid="hunt-row"][data-row="V2"]')!.click());
    expect(h.q('[data-testid="row-heading"]')?.textContent).toBe('Recovery V2');
    expect(document.activeElement).toBe(h.q('[data-testid="row-heading"]'));
  });

  it('does not steal focus when a row is only shown (first render, or the toggle changes)', () => {
    h.render(<HuntResultsFixture initialRow="V1" />);
    expect(document.activeElement).not.toBe(h.q('[data-testid="row-heading"]'));
    setMeasuredOnly(true);
    expect(document.activeElement).not.toBe(h.q('[data-testid="row-heading"]'));
  });

  it('says the hunt in a polite live region when it changes, and not again when the toggle changes', () => {
    h.render(<HuntResultsFixture />);
    const live = h.q('[data-testid="hunt-announce"]')!;
    expect(live.getAttribute('aria-live')).toBe('polite');
    expect(live.textContent).toBe('');
    act(() => h.q('[data-testid="hunt-seg-slow_movers"]')!.click());
    expect(h.q('[data-testid="hunt-announce"]')?.textContent).toBe('Slow movers failed.');
    act(() => h.q('[data-testid="hunt-seg-cold_worlds"]')!.click());
    const said = h.q('[data-testid="hunt-announce"]')!.textContent!;
    expect(said).toMatch(/^Cold: \d+ candidates?\.$/);
    setMeasuredOnly(true);
    expect(h.q('[data-testid="hunt-announce"]')?.textContent).toBe(said);
  });

  it('passes the Export and route presses on as callbacks', () => {
    const onExport = vi.fn();
    const onRoute = vi.fn();
    h.render(
      <HuntResultsFixture
        initialRow="V1"
        onExport={onExport}
        onRoute={onRoute}
        rowOverride={(r) => ({ ...r, routes: [{ id: 'vsx', verified_at: '2026-11-16' }] })}
      />,
    );
    act(() => h.q('[data-testid="row-export"]')!.click());
    act(() => h.q('[data-testid="row-route"]')!.click());
    expect(onExport).toHaveBeenCalledTimes(1);
    expect(onRoute).toHaveBeenCalledWith('vsx', expect.objectContaining({ row_id: 'V1' }));
  });
});

describe('phone width (390 px)', () => {
  const h = useHarness();
  it('the switch wraps, every control keeps a 44 px target and nothing has a fixed width', () => {
    h.render(<HuntResultsFixture initialRow="V1" />);
    // Wrapping, not scrolling: the wrap variant of the segmented control.
    expect(h.q('[data-testid="hunt-switch"]')?.className).toContain('sx-seg-wrap');
    for (const b of h.qa('[data-testid="hunt-switch"] button'))
      expect(b.className).toContain('max-sm:min-h-11!');
    for (const b of h.qa('[data-testid="hunt-row"]'))
      expect(b.className).toContain('max-sm:min-h-11');
    for (const b of h.qa('[data-testid="row-actions"] button'))
      expect(b.className).toContain('max-sm:min-h-11!');
    const all = h.host().innerHTML;
    expect(all).not.toMatch(/style="[^"]*width:\s*\d{3,}px/);
    expect(all).not.toMatch(/\bw-\[\d{3,}px\]/);
  });
});
