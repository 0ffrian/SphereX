// The hunt picker (issue #225, A22.3.2) against the shared register fixture and the fixture plan:
// the groups, the words of a disabled row, the time and download lines on ticking, the keyboard
// and screen-reader path, and that no raw code is ever drawn.
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoClaimWords } from '@/test/claimWords';
import table from '../../../../../shared/hunt-codes.json';
import { totalEstimateS } from './huntEstimate';
import { HuntPicker } from './HuntPicker';
import { huntWords, GENERIC_WORDS } from './pickerWords';
import { loadHuntRegister, type HuntPlan, type HuntId } from './huntsApi';
import { FIXTURE_PLAN, FIXTURE_REGISTER } from '@/test/huntPlanFixture';

declare global {
  var IS_REACT_ACT_ENVIRONMENT: boolean;
}

let host: HTMLDivElement;
let root: Root;
beforeEach(() => {
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

async function show(plan: HuntPlan = FIXTURE_PLAN, onRun?: (h: HuntId[]) => void) {
  await act(async () =>
    root.render(
      <HuntPicker
        register={FIXTURE_REGISTER}
        plan={plan}
        onRun={onRun}
        onClose={() => {}}
        onMinimise={() => {}}
      />,
    ),
  );
}
const q = (id: string) => host.querySelector<HTMLElement>(`[data-testid="${id}"]`)!;
const box = (id: string) => q(`hunt-check-${id}`) as HTMLInputElement;
const off = (id: string) => box(id).getAttribute('aria-disabled') === 'true';
const text = (id: string) => q(id).textContent ?? '';
const click = async (el: HTMLElement) => {
  await act(async () => el.click());
};
const withPlan = (id: string, patch: object): HuntPlan => ({
  ...FIXTURE_PLAN,
  hunts: FIXTURE_PLAN.hunts.map((h) => (h.id === id ? { ...h, ...patch } : h)),
});

describe('groups', () => {
  it('puts each hunt in the group of its register level, in the order of A22.3.2', async () => {
    await show();
    const heads = [...host.querySelectorAll('h3')].map((h) => h.textContent);
    expect(heads).toEqual(['Validated', 'Characterisation', 'Experimental', 'Context']);
    const idsIn = (g: string) =>
      [...q(`hunt-group-${g}`).querySelectorAll('[data-testid^="hunt-row-"]')].map((r) =>
        r.getAttribute('data-testid')!.replace('hunt-row-', ''),
      );
    expect(idsIn('validated')).toEqual([
      'variables',
      'cold_worlds',
      'runaways',
      'active_asteroids',
      'slow_movers',
    ]);
    expect(idsIn('characterisation')).toEqual(['asteroids', 'ir_excess']);
    expect(idsIn('experimental')).toEqual(['dimmers']);
    expect(idsIn('context')).toEqual(['transients', 'dark_companions']);
  });

  it('puts a hunt of level off in the group of its kind, or in its own', async () => {
    const reg = FIXTURE_REGISTER.map((h) =>
      h.id === 'slow_movers' ? { ...h, level: 'off' as const } : h,
    );
    await act(async () =>
      root.render(<HuntPicker register={reg} plan={FIXTURE_PLAN} onClose={() => {}} />),
    );
    expect(q('hunt-group-not_built').textContent).toContain(
      FIXTURE_REGISTER.find((h) => h.id === 'slow_movers')!.title,
    );
    expect(q('hunt-group-context').textContent).toContain('Gaia DR4');
  });

  it('ticks the Validated and Characterisation hunts that can run, nothing else', async () => {
    await show();
    const on = FIXTURE_REGISTER.filter((h) => box(h.id).checked).map((h) => h.id);
    expect(on).toEqual(['variables', 'cold_worlds', 'asteroids', 'runaways', 'ir_excess']);
    expect(text('hunt-run')).toBe('Run 5 hunts');
  });
});

describe('disabled rows', () => {
  it('say why in words from the plan, and cannot be ticked', async () => {
    await show();
    for (const id of ['active_asteroids', 'slow_movers', 'dark_companions']) {
      expect(off(id)).toBe(true);
      expect(box(id).checked).toBe(false);
    }
    expect(text('hunt-row-dark_companions')).toContain('Opens with Gaia DR4.');
    expect(text('hunt-row-active_asteroids')).toContain('Not available yet.');
    // A catalogue hunt covers the whole patch: its not_covered word, worded for the patch.
    expect(text('hunt-row-slow_movers')).toContain('100% of the patch not covered');
    expect(text('hunt-row-slow_movers')).toContain('not here');
  });

  it('are described by their reason, for a screen reader', async () => {
    await show();
    const desc = box('dark_companions')
      .getAttribute('aria-describedby')!
      .split(' ')
      .map((id) => document.getElementById(id)?.textContent)
      .join(' ');
    expect(desc).toContain('Opens with Gaia DR4.');
  });

  it('use the register reason when the plan has none, and generic words for a code without any', async () => {
    await show(withPlan('dark_companions', { reason: undefined }));
    expect(text('hunt-row-dark_companions')).toContain('Opens with Gaia DR4.');
    await show(withPlan('dark_companions', { reason: 'hunt:dark_companions:surprise' }));
    expect(text('hunt-row-dark_companions')).toContain(GENERIC_WORDS);
  });

  it('a hunt the plan does not list cannot run, in words', async () => {
    await show({ ...FIXTURE_PLAN, hunts: FIXTURE_PLAN.hunts.filter((h) => h.id !== 'runaways') });
    expect(off('runaways')).toBe(true);
    expect(text('hunt-row-runaways')).toContain(GENERIC_WORDS);
  });

  it('never draw a raw code, anywhere, in any state', async () => {
    const plans = [
      FIXTURE_PLAN,
      withPlan('variables', { reason: 'hunt:variables:sample_limited:r_lt_18' }),
      withPlan('cold_worlds', { reason: 'hunt:cold_worlds:archive:irsa' }),
      withPlan('ir_excess', { reason: 'hunt:ir_excess:known_check:vsx' }),
      withPlan('runaways', { state: 'disabled', reason: 'hunt:runaways:needs_release:nope' }),
      withPlan('transients', {
        coverage: {
          squares_covered: 30,
          squares_total: 35,
          not_covered: [{ square: 1, code: 'hunt:transients:not_covered:square_x:no_sector' }],
        },
      }),
    ];
    for (const p of plans) {
      await show(p);
      const t = host.textContent ?? '';
      expect(t).not.toMatch(/hunt:/);
      expect(t).not.toMatch(/[a-z]+_[a-z]+/); // no snake_case code segment, e.g. gaia_dr4
      expect(t).not.toMatch(/<|\{[a-z]+\}/); // no unfilled placeholder
    }
  });
});

describe('a row that can be ticked never says "not available" (A22.3.2 point 4)', () => {
  it('words sample_limited as a warning and keeps the row tickable', async () => {
    await show(
      withPlan('variables', { state: 'ready', reason: 'hunt:variables:sample_limited:r_lt_18' }),
    );
    expect(off('variables')).toBe(false);
    expect(text('hunt-row-variables')).toContain('The sample is limited in this patch.');
    expect(text('hunt-row-variables')).not.toContain(GENERIC_WORDS);
  });
  it.each([
    ['cold_worlds', 'hunt:cold_worlds:archive:irsa'],
    ['ir_excess', 'hunt:ir_excess:known_check:vsx'],
  ])(
    'shows no status line for the %s reason it cannot word, only the releases',
    async (id, reason) => {
      await show(withPlan(id, { state: 'ready', reason }));
      expect(off(id)).toBe(false);
      const row = text(`hunt-row-${id}`);
      expect(row).not.toContain(GENERIC_WORDS);
      const hunt = FIXTURE_REGISTER.find((h) => h.id === id)!;
      expect(hunt.releases.length).toBeGreaterThan(0);
      for (const r of hunt.releases) expect(row).toContain(r);
      expect(row).not.toMatch(/limited|not covered|Size unknown|returns known objects/);
    },
  );
  it('invents no code for an Experimental row whose plan sent none', async () => {
    await show(withPlan('dimmers', { reason: undefined }));
    expect(text('hunt-row-dimmers')).toContain('returns known objects only');
    expect(q('hunt-row-dimmers').getAttribute('data-code')).toBeNull();
  });
});

describe('a new plan', () => {
  it('starts from its own default ticks, not the old ones', async () => {
    await show();
    await click(box('variables'));
    expect(box('variables').checked).toBe(false);
    await show({ ...FIXTURE_PLAN, hunts: [...FIXTURE_PLAN.hunts] });
    expect(box('variables').checked).toBe(true);
  });
});

describe('words of the partial and experimental rows', () => {
  it('words a partial catalogue hunt with the share of the patch not covered', async () => {
    await show();
    expect(text('hunt-row-transients')).toContain(
      "29% of the patch not covered: south of ZTF's reach.",
    );
  });
  it('words a partial catalogue row (moc_url + covered_fraction) with the share not covered', async () => {
    await show(
      withPlan('transients', {
        state: 'partial',
        coverage: { moc_url: 'https://example.invalid/moc.fits', covered_fraction: 0.71 },
        reason: 'hunt:transients:not_covered:patch:south_of_ztf',
      }),
    );
    expect(off('transients')).toBe(false);
    expect(text('hunt-row-transients')).toContain(
      "29% of the patch not covered: south of ZTF's reach.",
    );
  });
  it('words one more square, and several, not covered', async () => {
    const cov = (n: number) =>
      withPlan('transients', {
        state: 'partial',
        coverage: {
          squares_covered: 35 - n,
          squares_total: 35,
          not_covered: Array.from({ length: n }, (_, i) => ({
            square: i + 1,
            code: 'hunt:transients:not_covered:square_' + (i + 1) + ':no_visit_pair',
          })),
        },
      });
    await show(cov(2));
    expect(text('hunt-row-transients')).toContain('1 more square not covered.');
    await show(cov(3));
    expect(text('hunt-row-transients')).toContain('2 more squares not covered.');
  });
  it('says this square when the patch is one square', async () => {
    await show({ ...FIXTURE_PLAN, cols: 1, rows: 1 });
    expect(text('hunt-picker-body')).toContain('What should we run on this square?');
    await show();
    expect(text('hunt-picker-body')).toContain('What should we run on these 35 squares?');
    expect(text('hunt-facts')).toMatch(/Squares\d+ squares? \(\d+ × \d+\), each up to 2°/);
  });
  it('offers Change area', async () => {
    await show();
    expect(text('hunt-select-again')).toBe('Change area');
  });
  it('says an Experimental hunt returns known objects only', async () => {
    await show();
    expect(text('hunt-row-dimmers')).toContain(
      'This hunt returns known objects only until it is validated.',
    );
  });
  it('says the size is not known offline, and shows no time for that hunt', async () => {
    await show(withPlan('variables', { estimate_s: null, download_bytes: null }));
    expect(text('hunt-row-variables')).toContain('Size unknown: no connection to check it.');
    expect(text('hunt-row-variables')).toContain('time unknown');
    expect(text('hunt-time')).toBe('unknown, no connection');
    expect(text('hunt-download')).toBe('unknown, no connection');
  });
  it('shows the releases and version when there is nothing to warn about', async () => {
    await show();
    expect(text('hunt-row-cold_worlds')).toContain('CatWISE2020, SPHEREx QR3 · v1.0.0');
  });
});

describe('the estimate', () => {
  it('starts from the default ticks: the heavy lane plus the light work that does not overlap it', async () => {
    await show();
    // heavy 23 h; light 2 h + 40 min + 15 min + 30 min = 205 min; 23 h + max(0.1 * 205 min, 1.1 * 205 min - 23 h) = 23 h 20.5 min
    expect(text('hunt-time')).toBe('about 23 h: image work one hunt at a time, the rest alongside');
    expect(text('hunt-download')).toBe('about 34 GB, from count queries');
    expect(text('hunt-data')).toBe('ZTF DR24, TESS, CatWISE2020, SPHEREx QR3, Gaia DR3, AllWISE');
  });

  it('updates the time, download, data and button on every tick, with no request', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    await show();
    await click(box('asteroids'));
    expect(text('hunt-time')).toBe('about 3 h');
    expect(text('hunt-download')).toBe('about 9 GB, from count queries');
    expect(text('hunt-run')).toBe('Run 4 hunts');
    for (const id of ['variables', 'cold_worlds', 'ir_excess']) await click(box(id));
    expect(text('hunt-run')).toBe('Run 1 hunt');
    expect(text('hunt-time')).toBe('about 15 min');
    expect(text('hunt-data')).toBe('Gaia DR3');
    expect(fetchSpy).not.toHaveBeenCalled();
    fetchSpy.mockRestore();
  });

  it('is never the largest single hunt (R-9)', () => {
    const t = FIXTURE_PLAN.hunts
      .filter((p) => ['variables', 'cold_worlds', 'runaways'].includes(p.id))
      .map((plan) => ({ hunt: FIXTURE_REGISTER.find((h) => h.id === plan.id)!, plan }));
    expect(totalEstimateS(t)!).toBeGreaterThan(2 * 3600);
  });

  it('with nothing ticked says so, disables Run and names why', async () => {
    await show();
    for (const h of FIXTURE_REGISTER) if (box(h.id).checked) await click(box(h.id));
    expect(text('hunt-run')).toBe('Choose a hunt');
    expect((q('hunt-run') as HTMLButtonElement).disabled).toBe(true);
    expect(text('hunt-time')).toBe('choose a hunt');
    expect(text('hunt-announce')).toBe('No hunt chosen.');
  });

  it('hands the ticked ids to Run, in register order', async () => {
    const run = vi.fn();
    await show(FIXTURE_PLAN, run);
    await click(box('asteroids'));
    await click(q('hunt-run'));
    expect(run).toHaveBeenCalledWith(['variables', 'cold_worlds', 'runaways', 'ir_excess']);
  });
});

describe('keyboard and screen readers', () => {
  it('every row is one real checkbox named by its title and time, in DOM order', async () => {
    await show();
    const inputs = [...host.querySelectorAll<HTMLInputElement>('input[type="checkbox"]')];
    expect(inputs).toHaveLength(FIXTURE_REGISTER.length);
    const name = (el: HTMLElement) =>
      el
        .getAttribute('aria-labelledby')!
        .split(' ')
        .map((id) => document.getElementById(id)!.textContent)
        .join(' ');
    expect(name(box('variables'))).toBe(
      'Synthetic fixture: variable and eclipsing stars about 2 h',
    );
    // Only labels, no click handler on a div: the row is the input's label.
    expect(box('variables').closest('label')).toBe(q('hunt-row-variables'));
  });

  it('groups are headed and labelled, the live region is polite, and buttons are reachable', async () => {
    await show();
    for (const g of host.querySelectorAll('[role="group"]'))
      expect(document.getElementById(g.getAttribute('aria-labelledby')!)?.tagName).toBe('H3');
    expect(q('hunt-announce').getAttribute('role')).toBe('status');
    expect(q('hunt-announce').getAttribute('aria-live')).toBe('polite');
    await click(box('runaways'));
    expect(text('hunt-announce')).toMatch(/^4 hunts chosen\. Time about .* Download about .*\.$/);
    expect(q('hunt-run').tagName).toBe('BUTTON');
    expect(q('hunt-run').getAttribute('aria-describedby')).toBe(q('hunt-facts').id);
  });

  it('a row that cannot be ticked stays in the tab order, aria-disabled, and cannot be ticked', async () => {
    await show();
    const tabbable = [...host.querySelectorAll<HTMLElement>('input, button')].filter(
      (e) => !(e as HTMLInputElement | HTMLButtonElement).disabled && e.tabIndex >= 0,
    );
    const dark = box('dark_companions');
    expect(tabbable).toContain(dark);
    expect(tabbable).toContain(box('transients'));
    expect(dark.getAttribute('aria-disabled')).toBe('true');
    expect(dark.disabled).toBe(false);
    await act(async () => dark.focus());
    expect(document.activeElement).toBe(dark);
    const before = [text('hunt-time'), text('hunt-download'), text('hunt-run')];
    await click(dark);
    expect(dark.checked).toBe(false);
    expect([text('hunt-time'), text('hunt-download'), text('hunt-run')]).toEqual(before);
    const desc = dark
      .getAttribute('aria-describedby')!
      .split(' ')
      .map((id) => document.getElementById(id)?.textContent)
      .join(' ');
    expect(desc).toContain('Opens with Gaia DR4.');
  });
});

describe('words', () => {
  it('fill the placeholders from readable values, never from a code segment', () => {
    expect(huntWords('hunt:x:needs_release:gaia_dr4', { releases: ['Gaia DR4'] })).toBe(
      'Opens with Gaia DR4.',
    );
    expect(huntWords('hunt:x:needs_release:gaia_dr4')).toBe(GENERIC_WORDS);
    expect(huntWords('hunt:x:not_covered:square_29:no_visit_pair')).toBe(
      'Square 29 not covered. No visit pair.',
    );
    expect(huntWords('hunt:x:archive:tess')).toBe(GENERIC_WORDS);
    expect(huntWords('not a code')).toBe(GENERIC_WORDS);
  });
  it('word every reason of the table that has words, and the two it leaves open', () => {
    const out = [
      ...table.codes.map((c) => c.words).filter((w): w is string => w !== null),
      huntWords('hunt:x:not_covered:square_3:no_sector'),
      huntWords('hunt:x:not_covered:patch:outside_footprint', { percent: 12 }),
    ];
    for (const w of out) expectNoClaimWords(w);
    expect(huntWords('hunt:x:not_covered:patch:outside_footprint', { percent: 12 })).toBe(
      '12% of the patch not covered: outside the survey footprint.',
    );
  });
});

describe('the register request', () => {
  it('answers a register, or unavailable for a missing route or an odd reply', async () => {
    const reply = (body: unknown, ok = true) =>
      (async () => ({ ok, json: async () => body }) as Response) as unknown as typeof fetch;
    expect((await loadHuntRegister(reply(FIXTURE_REGISTER))).kind).toBe('register');
    expect((await loadHuntRegister(reply({}, false))).kind).toBe('unavailable');
    expect((await loadHuntRegister(reply({ not: 'a list' }))).kind).toBe('unavailable');
    expect(
      (await loadHuntRegister((async () => Promise.reject(new Error('x'))) as typeof fetch)).kind,
    ).toBe('unavailable');
  });
});
