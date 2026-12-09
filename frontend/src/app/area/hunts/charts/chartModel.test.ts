// The chart model (A22.3.5): every fixture shape, Measured only, brighter is up, the text alternative.
import { describe, expect, it } from 'vitest';
import type { HuntSeries } from '@/contract';
import { expectNoClaimWords } from '@/test/claimWords';
import {
  axisLabel,
  buildChartModel,
  isMagnitudeAxis,
  logTicks,
  niceTicks,
  seriesLabel,
} from './chartModel';

import { fixtureRows } from './fixtureRows';

const mag: HuntSeries = {
  name: 'tess',
  tag: 'measured',
  x: 'time_d',
  y: 'mag',
  points: [
    [0, 12.1],
    [1, 12.9],
    [2, 12.2],
  ],
};

describe('chart kinds from the fixtures', () => {
  const rows = fixtureRows();
  it('finds fixture rows with series', () => expect(rows.length).toBeGreaterThan(10));
  it.each(rows.map((r) => [r.file, r] as const))('%s builds a plot', (_f, r) => {
    const m = buildChartModel(r.series, { hunt: r.hunt, measuredOnly: false });
    expect(m.empty).toBe(false);
    expect(m.panels.length).toBeGreaterThan(0);
    for (const p of m.panels)
      for (const s of p.series)
        for (const q of s.points) {
          expect(Number.isFinite(q.px)).toBe(true);
          expect(Number.isFinite(q.py)).toBe(true);
          expect(q.px).toBeGreaterThanOrEqual(p.plot.left - 0.5);
          expect(q.px).toBeLessThanOrEqual(p.plot.right + 0.5);
        }
    expectNoClaimWords(m.textAlt);
    expect(m.textAlt).not.toMatch(/[a-z]+_[a-z]+/);
  });

  it('picks the kind per hunt', () => {
    const kind = (file: string) => {
      const r = rows.find((x) => x.file === file);
      if (!r) throw new Error(file);
      return buildChartModel(r.series, { hunt: r.hunt, measuredOnly: false }).panels.map(
        (p) => p.kind,
      );
    };
    expect(kind('variables/V1.json')).toEqual(['phased']);
    expect(kind('dimmers/D1.json')).toEqual(['light_curve']);
    expect(kind('dimmers/P1.json')).toEqual(['phased']);
    expect(kind('cold_worlds/W1.json')).toEqual(['spectrum']);
    expect(kind('ir_excess/X1.json')).toEqual(['log_log']);
    expect(kind('runaways/R1.json')).toEqual(['histogram']);
    // K2 has a reflectance and a flux quantity: two panels, never one mixed axis.
    expect(kind('asteroids/K2.json')).toEqual(['spectrum', 'spectrum']);
  });

  it('draws a folded curve over two cycles and measured as points, estimated as a line', () => {
    const r = rows.find((x) => x.file === 'variables/V1.json');
    if (!r) throw new Error('V1');
    const p = buildChartModel(r.series, { hunt: r.hunt, measuredOnly: false }).panels[0];
    const xs = p?.series[0]?.points.map((q) => q.x) ?? [];
    expect(Math.max(...xs)).toBe(2);
    expect(xs.filter((x) => x === 1)).toHaveLength(1);
    expect(p?.series.map((s) => s.style)).toEqual(['points', 'line']);
  });

  it('uses log scales for infrared excess and a log count for the histogram', () => {
    const x1 = rows.find((x) => x.file === 'ir_excess/X1.json');
    const r1 = rows.find((x) => x.file === 'runaways/R1.json');
    if (!x1 || !r1) throw new Error('rows');
    const a = buildChartModel(x1.series, { hunt: x1.hunt, measuredOnly: false }).panels[0];
    expect([a?.xScale, a?.yScale]).toEqual(['log', 'log']);
    const h = buildChartModel(r1.series, { hunt: r1.hunt, measuredOnly: false }).panels[0];
    expect([h?.xScale, h?.yScale]).toEqual(['linear', 'log']);
    expect(h?.series[0]?.style).toBe('bars');
    expect(h?.series[0]?.bars.every((b) => b.h > 0)).toBe(true);
  });
});

describe('Measured only (D-21, R-11, Q-498)', () => {
  const rows = fixtureRows();
  it('removes exactly the derived and model_dependent series and says so', () => {
    for (const r of rows) {
      const hidden = r.series.filter((s) => s.tag !== 'measured');
      const m = buildChartModel(r.series, { hunt: r.hunt, measuredOnly: true });
      expect(m.hiddenEstimatedCount).toBe(hidden.length);
      expect(m.legend.every((l) => l.tag === 'measured')).toBe(true);
      expect(m.legend).toHaveLength(r.series.length - hidden.length);
      if (hidden.length > 0) {
        expect(m.legendNote).toMatch(/Measured only/);
        expect(m.legendNote).toMatch(/hidden/);
        for (const s of hidden) expect(m.legendNote).toContain(seriesLabel(s.name));
      } else expect(m.legendNote).toBeNull();
      if (m.legendNote) expectNoClaimWords(m.legendNote);
    }
  });
  it('is a words-only empty state when nothing measured is left', () => {
    const r = rows.find((x) => x.file === 'asteroids/K1.json');
    if (!r) throw new Error('K1');
    const m = buildChartModel(r.series, { hunt: r.hunt, measuredOnly: true });
    expect(m.empty).toBe(true);
    expect(m.panels).toEqual([]);
    expect(m.emptyText).toMatch(/Nothing measured/);
    expect(m.legendNote).toMatch(/Corrected reflectance/);
  });
  it('is empty with words for a row with no series', () => {
    const m = buildChartModel([], { hunt: 'variables', measuredOnly: false });
    expect(m.empty).toBe(true);
    expect(m.emptyText).toBe('This row has no chart data.');
  });
});

describe('brighter is up', () => {
  it('inverts a magnitude axis: the faintest point is lowest', () => {
    const m = buildChartModel([mag], { hunt: 'dimmers', measuredOnly: false });
    const p = m.panels[0];
    expect(isMagnitudeAxis('mag')).toBe(true);
    expect(isMagnitudeAxis('rel_flux')).toBe(false);
    expect(p?.invertY).toBe(true);
    const [a, b] = [p?.series[0]?.points[0], p?.series[0]?.points[1]];
    // 12.1 (brighter) sits above 12.9 (fainter): a smaller pixel y is higher.
    expect(a && b && a.py < b.py).toBe(true);
    expect(p?.yLabel).toMatch(/brighter is up/);
    expect(m.textAlt).toMatch(/Brighter is up/);
  });
  it('leaves a flux axis alone: more flux is higher', () => {
    const f: HuntSeries = {
      ...mag,
      y: 'rel_flux',
      points: [
        [0, 1],
        [1, 0.9],
      ],
    };
    const p = buildChartModel([f], { hunt: 'dimmers', measuredOnly: false }).panels[0];
    expect(p?.invertY).toBe(false);
    const [a, b] = [p?.series[0]?.points[0], p?.series[0]?.points[1]];
    expect(a && b && a.py < b.py).toBe(true);
  });
});

describe('text alternative', () => {
  it('lists the series, tags, point counts and ranges', () => {
    const r = fixtureRows().find((x) => x.file === 'cold_worlds/W1.json');
    if (!r) throw new Error('W1');
    const m = buildChartModel(r.series, { hunt: r.hunt, measuredOnly: false });
    expect(m.textAlt).toContain('SPHEREx (Measured, points): 5 points');
    expect(m.textAlt).toContain('Best template (Estimated, line): 5 points');
    expect(m.textAlt).toContain('Wavelength (µm) runs from 0.8 to');
    expect(m.textAlt).toMatch(/lowest y 0.6, highest y/);
  });
});

describe('robustness and words', () => {
  it('draws an unknown shape as a plain scatter, never an error', () => {
    const odd: HuntSeries = {
      name: 'odd_one',
      tag: 'derived',
      x: 'foo_bar',
      y: 'baz',
      points: [
        [1, 2],
        [1, 2],
      ],
    };
    const m = buildChartModel([odd], { hunt: 'variables', measuredOnly: false });
    expect(m.panels[0]?.kind).toBe('scatter');
    expect(m.legend[0]?.label).toBe('Odd one');
    expect(m.panels[0]?.xLabel).toBe('Foo bar');
  });
  it('leaves non-positive points off a log axis and counts them', () => {
    const s: HuntSeries = {
      name: 'photometry',
      tag: 'measured',
      x: 'wavelength_um',
      y: 'flux_mjy',
      points: [
        [1, 0],
        [2, 3],
        [3, 4],
      ],
    };
    const m = buildChartModel([s], { hunt: 'ir_excess', measuredOnly: false });
    expect(m.panels[0]?.series[0]?.skipped).toBe(1);
    expect(m.textAlt).toMatch(/1 not drawn on a log scale/);
  });
  it('has nice ticks and words for axes', () => {
    expect(niceTicks(0, 1)).toEqual([0, 0.2, 0.4, 0.6, 0.8, 1]);
    expect(logTicks(1, 1000)).toEqual([1, 10, 100, 1000]);
    expect(axisLabel('speed_km_s')).toBe('Speed (km/s)');
    expect(axisLabel('x_um')).toBe('X (µm)');
  });
});
