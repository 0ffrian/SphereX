// The hunt rows on the scan card (issue #246, A22.3.3, A22.3.6, R-10, R-11): every state, the words,
// the keyboard and screen reader paths, reduced motion and phone width. Fixture data only.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act } from 'react';
import { describe, expect, it, vi } from 'vitest';
import type { Run, RunHunt } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';
import { scanMiniTitle, useScanStore } from '../scanStore';
import { HuntRows } from './HuntRows';
import { huntFixtureRun, huntFixtureScanning } from './huntRunFixture';
import { HUNTS_PILL, doneCount, huntMessages, isPixelHunt, rowModel } from './huntRowWords';
import { doneTally } from './huntWords';
import { HuntScanFixture } from './HuntScanFixture';
import { setMeasuredOnly, useHarness } from './testHarness';

describe('hunt rows on the scan card', () => {
  const h = useHarness();
  const row = (id: string) => h.q(`[data-testid="hunt-row-${id}"]`)!;
  const fixtureHunt = (id: string, run: Run = huntFixtureRun()): RunHunt =>
    run.hunts!.find((x) => x.id === id)!;
  const open = vi.fn();
  const renderScan = (run?: Run, onOpen: ((id: never) => void) | undefined = open) =>
    h.render(<HuntScanFixture run={run} onOpenResults={onOpen as never} />);

  describe('hunt rows: every state', () => {
    it('renders running, queued, done, gap and failed rows in the step-list style', () => {
      renderScan();
      expect(h.qa('[data-testid^="hunt-row-"]')).toHaveLength(8);
      // running: spinner mark, count in its own unit, a thin bar
      expect(row('variables').dataset.state).toBe('run');
      expect(row('variables').textContent).toContain('Variable stars');
      expect(row('variables').textContent).toContain('13,000 of 52,000');
      expect(row('variables').querySelector('[role="progressbar"]')).not.toBeNull();
      expect(row('asteroids').textContent).toContain('Known rocks');
      expect(row('asteroids').textContent).toContain('square 2 of 4');
      // queued: muted dot, "waiting", no bar
      expect(row('runaways').dataset.state).toBe('off');
      expect(row('runaways').textContent).toContain('waiting');
      expect(row('runaways').querySelector('[role="progressbar"]')).toBeNull();
      // done: tick, count in words
      expect(row('cold_worlds').dataset.state).toBe('done');
      expect(row('cold_worlds').textContent).toContain('Cold nearby worlds · 1 candidate');
      expect(row('cold_worlds').textContent).toContain('done');
      // failed and not covered: muted dot and the state in words
      expect(row('slow_movers').textContent).toContain('failed');
      expect(row('active_asteroids').textContent).toContain('not covered');
      expect(row('slow_movers').dataset.state).toBe('off');
    });

    it('shows a paused and a stopped hunt as muted rows, never as running', () => {
      const run = huntFixtureScanning();
      fixtureHunt('variables', run).state = 'paused';
      fixtureHunt('asteroids', run).state = 'stopped';
      h.render(<HuntRows hunts={run.hunts!} events={run.events} />);
      expect(row('variables').textContent).toContain('paused');
      expect(row('asteroids').textContent).toContain('stopped');
      expect(row('variables').dataset.state).toBe('off');
      expect(row('variables').querySelector('[role="progressbar"]')).toBeNull();
    });

    it('says "0 candidates" for a done hunt with none, and counts what it measured or recovered', () => {
      const run = huntFixtureRun();
      h.render(<HuntRows hunts={run.hunts!} events={run.events} onOpenResults={open} />);
      expect(row('ir_excess').textContent).toMatch(/measured/);
      expect(row('dimmers').textContent).toContain('recovered');
      expect(row('dimmers').textContent).toContain('(experimental)');
      const none = {
        ...fixtureHunt('runaways', run),
        totals: { ...fixtureHunt('runaways', run).totals, candidates: 0, recovered: 0 },
      };
      expect(rowModel(none, run.events, false).count).toBe('0 candidates');
      // the results switch says the same zero ("Runaway 0"): one tally for both
      expect(doneTally(none.totals, null)).toEqual({ kind: 'zero' });
      // a context hunt (H7, H10) never returns candidates, so its row has no count
      const context = { ...none, level: 'context' as const };
      expect(rowModel(context, run.events, false).count).toBe('(context)');
      expect(doneCount(context, null, false)).toBeNull();
    });

    it('keeps an older run and a run without hunts untouched: no rows, the grid stays', () => {
      const run = huntFixtureScanning();
      delete run.hunts;
      renderScan(run);
      expect(h.q('[data-testid="hunt-rows"]')).toBeNull();
      expect(h.q('[data-testid="scan-mini"]')).not.toBeNull();
      expect(h.q('[data-testid="area-card"]')?.textContent).toContain('Scanning');
    });

    it('keeps the Totals, the unchecked note and the "Square n of N" pill for a run without hunts', () => {
      const run = huntFixtureScanning();
      delete run.hunts;
      run.totals = { ...run.totals, unchecked: 2 };
      renderScan(run);
      expect(h.q('[data-testid="scan-totals"]')).not.toBeNull();
      expect(h.q('[data-testid="scan-unchecked"]')).not.toBeNull();
      expect(scanMiniTitle(useScanStore.getState().view)).toBe('Discovery · Square 2 of 4');
    });
  });

  describe('header, grid and island pill', () => {
    it('reads "Discovery" and "Scanning · n hunts"', () => {
      renderScan();
      const card = h.q('[data-testid="area-card"]')!;
      expect(card.textContent).toContain('Discovery');
      expect(card.textContent).toContain('Scanning · 8 hunts');
    });

    it('shows the mini grid while a pixel hunt is ticked and hides it when none is (R-10)', () => {
      renderScan();
      expect(h.q('[data-testid="scan-mini"]')).not.toBeNull();
      const run = huntFixtureScanning();
      run.hunts = run.hunts!.filter((x) => !isPixelHunt(x));
      renderScan(run);
      expect(h.q('[data-testid="scan-mini"]')).toBeNull();
      expect(h.q('[data-testid="scan-time"]')).toBeNull();
      expect(h.q('[data-testid="hunt-rows"]')).not.toBeNull();
      expect(h.q('[data-testid="scan-totals"]')).toBeNull();
      expect(h.q('[data-testid="scan-pause"]')).not.toBeNull();
    });

    it('words the minimised pill from one constant', () => {
      const run = huntFixtureScanning();
      renderScan(run);
      const done = run.hunts!.filter((x) => x.state === 'done').length;
      const pill = scanMiniTitle(useScanStore.getState().view);
      expect(pill).toBe(HUNTS_PILL(done, run.hunts!.length));
      expect(pill).toMatch(/^Discovery · \d+ of 8 hunts done$/);
      expect(HUNTS_PILL(1, 1)).toBe('Discovery · 1 of 1 hunt done');
      expectNoClaimWords(pill ?? '');
    });
  });

  describe('messages', () => {
    it('states a coverage gap for the whole patch as one status-dot line, "not covered"', () => {
      renderScan();
      const msgs = h.qa('[data-testid="hunt-message"]');
      const gap = msgs.filter((m) => m.textContent?.includes('not covered'));
      // cold worlds (a gap on the patch) and active asteroids (every square), once each
      expect(gap.map((m) => m.dataset.tone)).toEqual(['warn', 'warn']);
      expect(h.text()).toContain('Active asteroids: 0 of 4 squares covered');
      expect(h.text()).toContain('3 more squares not covered');
      expect(h.text()).not.toMatch(/nothing found/i);
    });

    it('gives only the reason under a whole-patch gap, so the title is not said twice', () => {
      renderScan();
      const cold = h
        .qa('[data-testid="hunt-message"]')
        .find((m) => m.textContent?.includes('Cold nearby worlds'))!;
      expect(cold.textContent).toContain('Cold nearby worlds: part of the patch not covered');
      expect(cold.textContent).toContain("Outside the survey's footprint.");
      expect(cold.textContent?.match(/part of the patch not covered/gi)).toHaveLength(1);
      expect(cold.dataset.code).toBe('hunt:cold_worlds:not_covered:patch:outside_footprint');
    });

    it('says a failed hunt failed in its row and in one line with the reason, and the scan goes on', () => {
      renderScan();
      const fail = h
        .qa('[data-testid="hunt-message"]')
        .find((m) => m.textContent?.includes('failed'))!;
      expect(fail.dataset.tone).toBe('fail');
      expect(fail.textContent).toContain('Slow movers failed');
      expect(fail.textContent).toContain('TESS archive not reachable');
      expect(fail.textContent).toContain('The scan goes on.');
      // the code is kept as data, never as text
      expect(fail.dataset.code).toBe('hunt:slow_movers:archive:tess');
      expect(h.text()).not.toContain('hunt:slow_movers');
      expect(h.text()).not.toContain('Synthetic fixture:');
      expect(h.q('[data-testid="scan-pause"]')).not.toBeNull();
    });

    it('makes no message for a hunt with full coverage', () => {
      const run = huntFixtureRun();
      const only = run.hunts!.filter((x) => x.id === 'variables' || x.id === 'runaways');
      expect(huntMessages(only)).toEqual([]);
    });
  });

  describe('Measured only (R-11)', () => {
    it('hides candidate and recovery counts; a done hunt shows its detections alone', () => {
      const run = huntFixtureRun();
      h.render(<HuntRows hunts={run.hunts!} events={run.events} onOpenResults={open} />);
      expect(h.text()).toContain('candidate');
      setMeasuredOnly(true);
      const t = row('cold_worlds').textContent ?? '';
      expect(t).toContain('detection');
      expect(t).not.toMatch(/candidate|recover|ruled out|measured\b/);
      for (const r of h.qa('[data-testid^="hunt-row-"]'))
        expect(r.textContent).not.toMatch(/candidate|recover|ruled out|unsure|no candidates/);
      // facts about the input stay
      expect(h.text()).toContain('Slow movers failed');
      expect(h.text()).toContain('Active asteroids: 0 of 4 squares covered');
      // the progress counts of a running hunt stay (they are the hunt's own)
      const s = huntFixtureScanning();
      h.render(<HuntRows hunts={s.hunts!} events={s.events} />);
      expect(row('variables').textContent).toContain('13,000 of 52,000');
    });

    it('shows no count rather than an invented one before the rows are merged', () => {
      const run = huntFixtureRun();
      h.render(<HuntRows hunts={run.hunts!} events={[]} />);
      setMeasuredOnly(true);
      expect(row('variables').textContent).not.toMatch(/\d detection/);
      expect(row('variables').textContent).toContain('done');
    });
  });

  describe('wording (A22.3.6)', () => {
    it('passes the claim-words check in every state, with the toggle on and off', () => {
      for (const run of [huntFixtureScanning(), huntFixtureRun()]) {
        h.render(<HuntRows hunts={run.hunts!} events={run.events} onOpenResults={open} />);
        expectNoClaimWords(h.text());
        setMeasuredOnly(true);
        expectNoClaimWords(h.text());
        setMeasuredOnly(false);
      }
      renderScan();
      expectNoClaimWords(h.text());
    });
  });

  describe('keyboard', () => {
    it('makes a done hunt a real, focusable button that opens its results (a native button, so Enter and Space click it)', () => {
      const onOpen = vi.fn();
      renderScan(undefined, onOpen);
      const btn = row('cold_worlds').querySelector('button')!;
      expect(btn.tagName).toBe('BUTTON');
      expect(btn.getAttribute('type')).toBe('button');
      expect(btn.tabIndex).toBe(0);
      expect(btn.getAttribute('aria-label')).toMatch(/^Open the results of Cold nearby worlds/);
      act(() => btn.click());
      expect(onOpen).toHaveBeenCalledWith('cold_worlds');
      // a native button turns Enter and Space into a click; focus lands on it
      act(() => btn.focus());
      expect(document.activeElement).toBe(btn);
    });

    it('does not make running, queued, failed or not covered rows buttons', () => {
      renderScan();
      for (const id of ['variables', 'asteroids', 'runaways', 'slow_movers', 'active_asteroids'])
        expect(row(id).querySelector('button, a, [tabindex]')).toBeNull();
    });

    it('makes no done row a button without a callback (it would do nothing)', () => {
      h.render(<HuntScanFixture />);
      expect(row('cold_worlds').querySelector('button')).toBeNull();
    });
  });

  describe('screen reader', () => {
    it('lists the hunts, exposes progress and hides the decorative marks', () => {
      renderScan();
      const list = h.q('[data-testid="hunt-rows"]')!;
      expect(list.tagName).toBe('UL');
      expect(list.getAttribute('aria-label')).toBe('Hunts');
      const bar = row('variables').querySelector('[role="progressbar"]')!;
      expect(bar.getAttribute('aria-label')).toBe('Variable stars progress');
      expect(bar.getAttribute('aria-valuenow')).toBe('13000');
      expect(bar.getAttribute('aria-valuemax')).toBe('52000');
      expect(bar.getAttribute('aria-valuetext')).toBe('13,000 of 52,000');
      for (const mk of h.qa('.sx-hunt-mk')) expect(mk.getAttribute('aria-hidden')).toBe('true');
    });

    it('announces a hunt that ends, once, politely, and nothing for a poll that changes nothing', () => {
      const run = huntFixtureScanning();
      h.render(<HuntRows hunts={run.hunts!} events={run.events} />);
      const live = () => h.q('[data-testid="hunts-announce"]')!;
      expect(live().getAttribute('aria-live')).toBe('polite');
      expect(live().getAttribute('role')).toBe('status');
      expect(live().textContent).toBe('');
      // a new record with the same states says nothing
      h.render(<HuntRows hunts={structuredClone(run.hunts!)} events={run.events} />);
      expect(live().textContent).toBe('');
      // progress moving says nothing
      const moved = structuredClone(run.hunts!);
      moved.find((x) => x.id === 'variables')!.progress!.done = 30000;
      h.render(<HuntRows hunts={moved} events={run.events} />);
      expect(live().textContent).toBe('');
      // variables finishes: one line
      const ended = structuredClone(moved);
      const v = ended.find((x) => x.id === 'variables')!;
      v.state = 'done';
      v.totals = { candidates: 24, recovered: 3, ruled_out: 0, unsure: 0, unchecked: 0 };
      h.render(<HuntRows hunts={ended} events={run.events} />);
      expect(live().textContent).toBe('Variable stars done: 24 candidates.');
      expectNoClaimWords(live().textContent ?? '');
    });

    it('clears the last line when Measured only is switched on, so no hidden count is kept (R-11)', () => {
      const run = huntFixtureScanning();
      h.render(<HuntRows hunts={run.hunts!} events={run.events} />);
      const live = () => h.q('[data-testid="hunts-announce"]')!;
      const ended = structuredClone(run.hunts!);
      const v = ended.find((x) => x.id === 'variables')!;
      v.state = 'done';
      v.totals = { candidates: 24, recovered: 3, ruled_out: 0, unsure: 0, unchecked: 0 };
      h.render(<HuntRows hunts={ended} events={run.events} />);
      expect(live().textContent).toContain('24 candidates');
      setMeasuredOnly(true);
      expect(live().textContent).not.toMatch(/candidate|recover/);
      // a hunt that ends after the switch is announced under Measured only
      const later = structuredClone(ended);
      later.find((x) => x.id === 'asteroids')!.state = 'failed';
      h.render(<HuntRows hunts={later} events={run.events} />);
      expect(live().textContent).toBe('Known rocks failed.');
    });
  });

  describe('reduced motion and phone width', () => {
    const css = readFileSync(resolve(__dirname, '../../../index.css'), 'utf8');
    const block = (re: RegExp) => css.match(re)?.[0] ?? '';

    it('stops the spinner and the bar transition under prefers-reduced-motion', () => {
      const rm = block(
        /@media \(prefers-reduced-motion: reduce\) \{\s*\.sx-hunt-row\[data-state='run'\] \.sx-hunt-mk \{[^}]*\}[\s\S]*?\n\}\n/,
      );
      expect(rm).toContain('animation: none');
      expect(rm).toContain('.sx-hunts .sx-live-bar i');
      expect(rm).toContain('transition: none');
    });

    it('draws the spinner only for a running row', () => {
      renderScan();
      expect(h.qa('.sx-hunt-row[data-state="run"]').map((r) => r.dataset.hunt)).toEqual([
        'variables',
        'asteroids',
      ]);
    });

    it('has phone-width rules that wrap the count and keep a 44px target', () => {
      const phone = block(
        /@media \(max-width: 640px\) \{\s*\/\* Phone: the count wraps[\s\S]*?\n\}\n/,
      );
      expect(phone).toContain('.sx-hunt-in');
      expect(phone).toContain('min-height: 44px');
      expect(phone).toContain('.sx-hunt-in .sx-live-n');
    });
  });
});
