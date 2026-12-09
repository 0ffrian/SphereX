// The row chart component (A22.3.5, R9): every fixture renders, Measured only, legend, text alternative.
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { expectNoClaimWords } from '@/test/claimWords';
import { fixtureRows } from './fixtureRows';
import { SeriesChart } from './SeriesChart';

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

const rows = fixtureRows();
const row = (file: string) => {
  const r = rows.find((x) => x.file === file);
  if (!r) throw new Error(file);
  return r;
};
const draw = (file: string, measuredOnly: boolean, title = 'Main chart') => {
  const r = row(file);
  act(() =>
    root.render(
      <SeriesChart series={r.series} hunt={r.hunt} measuredOnly={measuredOnly} title={title} />,
    ),
  );
};
const q = (sel: string) => host.querySelector(sel);
const legendText = () => q('[data-testid="series-chart-legend"]')?.textContent ?? '';

describe('SeriesChart', () => {
  it.each(rows.map((r) => [r.file] as const))('renders %s accessibly', (file) => {
    draw(file, false);
    const svgs = host.querySelectorAll('svg[data-testid="series-chart-svg"]');
    expect(svgs.length).toBeGreaterThan(0);
    for (const svg of svgs) {
      expect(svg.getAttribute('role')).toBe('img');
      expect(svg.getAttribute('aria-label')).toContain('Main chart');
      expect(svg.getAttribute('viewBox')).toBe('0 0 420 280');
      const desc = host.querySelector(`[id="${svg.getAttribute('aria-describedby')}"]`);
      expect(desc?.textContent).toContain('points');
    }
    expect(host.querySelector('[data-testid="series-chart-text"]')?.textContent).toMatch(
      /runs from/,
    );
    expect(host.querySelectorAll('[data-testid="provenance-badge"]').length).toBeGreaterThan(0);
    expectNoClaimWords(host.textContent ?? '');
    expect(host.textContent).not.toMatch(/[a-z]+_[a-z]+/);
    expect(host.innerHTML).not.toMatch(/NaN|undefined/);
  });

  it('names every series in words with its badge, never colour alone', () => {
    draw('variables/V1.json', false);
    expect(legendText()).toContain('TESS, points');
    expect(legendText()).toContain('Fitted curve, line');
    const tags = [...host.querySelectorAll('[data-testid="provenance-badge"]')].map((b) =>
      b.getAttribute('data-tag'),
    );
    expect(tags).toEqual(['measured', 'model_dependent']);
    expect(legendText()).toContain('Measured');
    expect(legendText()).toContain('Estimated');
  });

  it('draws only the measured series under Measured only and says what is hidden', () => {
    draw('cold_worlds/W1.json', true);
    expect(host.querySelectorAll('g[data-tag="model_dependent"]')).toHaveLength(0);
    expect(host.querySelectorAll('g[data-tag="measured"]')).toHaveLength(1);
    expect(legendText()).not.toContain('template');
    expect(q('[data-testid="series-chart-note"]')?.textContent).toMatch(
      /Measured only is on, so 1 Estimated series is hidden: Best template/,
    );
  });

  it('shows all series with no note when Measured only is off', () => {
    draw('cold_worlds/W1.json', false);
    expect(host.querySelectorAll('g[data-tag="model_dependent"]')).toHaveLength(1);
    expect(q('[data-testid="series-chart-note"]')).toBeNull();
  });

  it('gives a words-only empty state, never an empty plot', () => {
    draw('asteroids/K1.json', true);
    expect(q('svg[data-testid="series-chart-svg"]')).toBeNull();
    expect(q('[data-testid="series-chart-empty"]')?.textContent).toMatch(/Nothing measured/);
    expect(host.textContent).toMatch(/Corrected reflectance/);
    expectNoClaimWords(host.textContent ?? '');
  });

  it('draws one panel per quantity (reflectance and flux are not mixed)', () => {
    draw('asteroids/K2.json', false);
    expect(host.querySelectorAll('svg[data-testid="series-chart-svg"]')).toHaveLength(2);
    draw('asteroids/K2.json', true);
    expect(host.querySelectorAll('svg[data-testid="series-chart-svg"]')).toHaveLength(1);
  });

  it('does not animate', () => {
    draw('variables/V1.json', false);
    expect(host.innerHTML).not.toMatch(/<animate|transition|animation/);
  });
});
