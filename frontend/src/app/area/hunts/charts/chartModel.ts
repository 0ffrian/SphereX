// The chart model behind the row's main chart (A22.3.5, A22.8.1): pure, no React. It turns a row's
// `HuntSeries[]` into what the SVG draws: one panel per quantity on the y axis, scales with nice
// ticks, pixel positions, a style per tag, a legend in words, the Measured-only note (D-21, R-11,
// Q-498) and a text alternative that lists the key values (R9). An unknown shape is a plain
// scatter and line chart, never an error. Nothing here is a physical number: it only places the
// values the row carries.
import type { HuntId, HuntSeries, HuntTag } from '@/contract';

/** The drawn size, in viewBox units. Text is sized so it still reads at phone width. */
export const CHART_W = 420;
export const CHART_H = 280;
export const MARGIN = { left: 56, right: 12, top: 10, bottom: 50 } as const;

export type ChartKind = 'light_curve' | 'phased' | 'spectrum' | 'log_log' | 'histogram' | 'scatter';
export type ScaleKind = 'linear' | 'log';
export type BadgeWord = 'Measured' | 'Estimated';
export type MarkerShape = 'circle' | 'square' | 'diamond' | 'triangle';
export type SeriesStyle = 'points' | 'line' | 'bars';

export interface Tick {
  value: number;
  label: string;
  /** Pixel position along the axis. */
  at: number;
}

export interface PlotPoint {
  x: number;
  y: number;
  px: number;
  py: number;
}

export interface ModelSeries {
  /** Unique within the chart. */
  key: string;
  name: string;
  /** The series' name in words ("TESS", "Fitted curve"). */
  label: string;
  tag: HuntTag;
  badge: BadgeWord;
  style: SeriesStyle;
  shape: MarkerShape;
  points: PlotPoint[];
  /** SVG path data for a `line`; empty otherwise. */
  path: string;
  /** Bars for a `bars` series, in pixels. */
  bars: { x: number; y: number; w: number; h: number }[];
  /** How many source points were left out (log scale, not a number). */
  skipped: number;
}

export interface LegendItem {
  key: string;
  label: string;
  /** "points", "line" or "bars": what the mark is called in words. */
  styleWord: string;
  tag: HuntTag;
  badge: BadgeWord;
  style: SeriesStyle;
  shape: MarkerShape;
}

export interface ChartPanel {
  key: string;
  kind: ChartKind;
  /** A short heading for the panel, used when a chart has more than one. */
  title: string;
  xLabel: string;
  yLabel: string;
  xScale: ScaleKind;
  yScale: ScaleKind;
  /** True when the y axis is a magnitude: smaller numbers are brighter and sit higher up. */
  invertY: boolean;
  xTicks: Tick[];
  yTicks: Tick[];
  series: ModelSeries[];
  /** Pixel of the plot's bottom edge and the plot box, for drawing the frame. */
  plot: { left: number; right: number; top: number; bottom: number };
}

export interface ChartModel {
  /** Nothing is left to draw after the Measured-only filter (or the row had no series). */
  empty: boolean;
  /** Words for the empty state; null when there is a plot. */
  emptyText: string | null;
  panels: ChartPanel[];
  legend: LegendItem[];
  /** Estimated series left out under Measured only. */
  hiddenEstimatedCount: number;
  /** Says in words that Estimated series are hidden (A22.3.5); null when none are. */
  legendNote: string | null;
  /** The text alternative: key values of every panel (R9). */
  textAlt: string;
  /** The same, one line per list item, for a visible list. */
  textLines: string[];
}

// ---- words ---------------------------------------------------------------------------------

const SERIES_WORDS: Record<string, string> = {
  tess: 'TESS',
  ztf: 'ZTF',
  spherex: 'SPHEREx',
  template: 'Best template',
  fit: 'Fitted curve',
  photometry: 'Photometry',
  dust_model: 'Dust model',
  photosphere: 'Photosphere',
  speeds: 'Speeds',
  reflectance: 'Corrected reflectance',
  binned: 'Binned averages',
  transit_model: 'Transit model',
};

/** A series' name in words; an unknown name loses its underscores and gets a capital. */
export function seriesLabel(name: string): string {
  const known = SERIES_WORDS[name];
  if (known) return known;
  const t = name.replace(/[_-]+/g, ' ').trim();
  return t ? t.charAt(0).toUpperCase() + t.slice(1) : 'Series';
}

const AXIS_WORDS: Record<string, string> = {
  wavelength_um: 'Wavelength (µm)',
  flux: 'Flux',
  flux_mjy: 'Flux density (mJy)',
  time_d: 'Time (days)',
  phase: 'Phase (cycles)',
  rel_flux: 'Relative brightness',
  speed_km_s: 'Speed (km/s)',
  count: 'Stars (count)',
  reflectance: 'Reflectance',
  mag: 'Magnitude (mag)',
};

const UNIT_SUFFIX: [RegExp, string][] = [
  [/_um$/, ' (µm)'],
  [/_km_s$/, ' (km/s)'],
  [/_mjy$/, ' (mJy)'],
  [/_d$/, ' (days)'],
  [/_mag$/, ' (mag)'],
];

/** An axis key in words with its unit; unknown keys are tidied, never shown raw. */
export function axisLabel(key: string): string {
  const known = AXIS_WORDS[key];
  if (known) return known;
  let base = key;
  let unit = '';
  for (const [re, u] of UNIT_SUFFIX) {
    if (re.test(base)) {
      base = base.replace(re, '');
      unit = u;
      break;
    }
  }
  const t = base.replace(/[_-]+/g, ' ').trim();
  return (t ? t.charAt(0).toUpperCase() + t.slice(1) : 'Value') + unit;
}

/** True when the key names a magnitude (smaller is brighter). */
export function isMagnitudeAxis(key: string): boolean {
  return /(^|[_\s-])mags?(nitudes?)?($|[_\s-])/i.test(key);
}

/** A number for words: up to 4 significant digits, no trailing zeros. */
export function fmt(v: number): string {
  if (!Number.isFinite(v)) return 'not a number';
  return String(Number(v.toPrecision(4)));
}

function badgeOf(tag: HuntTag): BadgeWord {
  return tag === 'measured' ? 'Measured' : 'Estimated';
}

/** Measured is drawn as points; the others as a line (a curve), or bars for a histogram. */
function styleOf(tag: HuntTag, kind: ChartKind): SeriesStyle {
  if (kind === 'histogram' && tag !== 'measured') return 'bars';
  return tag === 'measured' ? 'points' : 'line';
}

const STYLE_WORD: Record<SeriesStyle, string> = { points: 'points', line: 'line', bars: 'bars' };
const SHAPES: MarkerShape[] = ['circle', 'square', 'diamond', 'triangle'];

// ---- scales --------------------------------------------------------------------------------

/** About `count` nice linear ticks inside [lo, hi]. */
export function niceTicks(lo: number, hi: number, count = 5): number[] {
  if (!(hi > lo)) return [lo];
  const raw = (hi - lo) / Math.max(1, count);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = (norm < 1.5 ? 1 : norm < 3.5 ? 2 : norm < 7.5 ? 5 : 10) * mag;
  const out: number[] = [];
  const first = Math.ceil(lo / step - 1e-9);
  for (let i = first; i * step <= hi + step * 1e-9; i += 1) {
    out.push(Number((i * step).toPrecision(12)));
  }
  return out;
}

/** Ticks of a log axis inside [lo, hi] (both > 0): powers of ten, plus 2 and 5 when few. */
export function logTicks(lo: number, hi: number): number[] {
  const a = Math.floor(Math.log10(lo) + 1e-9);
  const b = Math.ceil(Math.log10(hi) - 1e-9);
  const out: number[] = [];
  const dense = b - a >= 3;
  for (let e = a; e <= b; e += 1) {
    for (const m of dense ? [1] : [1, 2, 5]) {
      const v = Number((m * 10 ** e).toPrecision(12));
      if (v >= lo * (1 - 1e-9) && v <= hi * (1 + 1e-9)) out.push(v);
    }
  }
  return out;
}

interface Axis {
  lo: number;
  hi: number;
  scale: ScaleKind;
  invert: boolean;
  /** Pixel range, [start, end] for lo to hi before inversion. */
  from: number;
  to: number;
}

function axisPos(a: Axis, v: number): number {
  const t =
    a.scale === 'log'
      ? (Math.log10(v) - Math.log10(a.lo)) / (Math.log10(a.hi) - Math.log10(a.lo))
      : (v - a.lo) / (a.hi - a.lo);
  const u = a.invert ? 1 - t : t;
  return a.from + u * (a.to - a.from);
}

function domain(values: number[], scale: ScaleKind, pad: boolean): [number, number] {
  let lo = Math.min(...values);
  let hi = Math.max(...values);
  if (scale === 'log') {
    lo = 10 ** Math.floor(Math.log10(lo) + 1e-9);
    hi = 10 ** Math.ceil(Math.log10(hi) - 1e-9);
    if (hi <= lo) hi = lo * 10;
    return [lo, hi];
  }
  if (hi === lo) {
    const d = lo === 0 ? 1 : Math.abs(lo) * 0.1;
    return [lo - d, hi + d];
  }
  if (pad) {
    const d = (hi - lo) * 0.06;
    return [lo - d, hi + d];
  }
  return [lo, hi];
}

function ticksFor(a: Axis): Tick[] {
  const values = a.scale === 'log' ? logTicks(a.lo, a.hi) : niceTicks(a.lo, a.hi);
  return values.map((value) => ({ value, label: fmt(value), at: axisPos(a, value) }));
}

// ---- kinds ---------------------------------------------------------------------------------

/** Chooses the chart kind from the hunt and the series' axes (A22.3.5). */
export function chartKindFor(hunt: HuntId, x: string, y: string): ChartKind {
  if (x.startsWith('wavelength')) return hunt === 'ir_excess' ? 'log_log' : 'spectrum';
  if (x === 'phase') return 'phased';
  if (x.startsWith('time')) return 'light_curve';
  if (hunt === 'runaways' || (x.startsWith('speed') && y === 'count')) return 'histogram';
  return 'scatter';
}

/** The folded curve is drawn over two cycles (A22.3.5 H1): a copy shifted by one cycle. */
function twoCycles(points: [number, number][]): [number, number][] {
  const inside = points.every(([x]) => x >= 0 && x <= 1);
  if (!inside || points.length === 0) return points;
  const have = new Set(points.map(([x]) => x));
  // The cycle's end and the next cycle's start are one point: no duplicate at phase 1.
  const shifted = points
    .filter(([x]) => !have.has(x + 1))
    .map(([x, y]): [number, number] => [x + 1, y]);
  return [...points, ...shifted].sort((a, b) => a[0] - b[0]);
}

function markerShape(i: number): MarkerShape {
  return SHAPES[i % SHAPES.length] ?? 'circle';
}

/** SVG path data for a marker centred on (cx, cy) with radius r. */
export function markerPath(shape: MarkerShape, cx: number, cy: number, r: number): string {
  switch (shape) {
    case 'square':
      return `M${cx - r} ${cy - r}h${2 * r}v${2 * r}h${-2 * r}z`;
    case 'diamond':
      return `M${cx} ${cy - r * 1.2}L${cx + r * 1.2} ${cy}L${cx} ${cy + r * 1.2}L${cx - r * 1.2} ${cy}z`;
    case 'triangle':
      return `M${cx} ${cy - r * 1.2}L${cx + r * 1.1} ${cy + r}L${cx - r * 1.1} ${cy + r}z`;
    case 'circle':
      return `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0z`;
  }
}

const KIND_TITLE: Record<ChartKind, string> = {
  light_curve: 'Light curve',
  phased: 'Folded on the period, two cycles',
  spectrum: 'Spectrum',
  log_log: 'Brightness by wavelength, log-log',
  histogram: 'Histogram, log count',
  scatter: 'Chart',
};

function round1(v: number): string {
  return String(Math.round(v * 10) / 10);
}

// ---- the model -----------------------------------------------------------------------------

export interface ChartOptions {
  hunt: HuntId;
  measuredOnly: boolean;
}

function emptyModel(text: string, hidden: number, note: string | null): ChartModel {
  return {
    empty: true,
    emptyText: text,
    panels: [],
    legend: [],
    hiddenEstimatedCount: hidden,
    legendNote: note,
    textAlt: text,
    textLines: [text],
  };
}

function hiddenNote(hidden: HuntSeries[]): string | null {
  if (hidden.length === 0) return null;
  const names = hidden.map((s) => seriesLabel(s.name)).join(', ');
  const n = hidden.length;
  return `Measured only is on, so ${n} Estimated ${n === 1 ? 'series is' : 'series are'} hidden: ${names}.`;
}

/** Builds the chart model for one row's series. */
export function buildChartModel(series: HuntSeries[], opts: ChartOptions): ChartModel {
  const hiddenSeries = opts.measuredOnly ? series.filter((s) => s.tag !== 'measured') : [];
  const note = hiddenNote(hiddenSeries);
  const shown = opts.measuredOnly ? series.filter((s) => s.tag === 'measured') : series;
  const usable = shown.filter((s) =>
    s.points.some(([x, y]) => Number.isFinite(x) && Number.isFinite(y)),
  );
  if (usable.length === 0) {
    const text =
      hiddenSeries.length > 0
        ? 'Nothing measured to draw for this row. Measured only hides the Estimated series.'
        : 'This row has no chart data.';
    return emptyModel(text, hiddenSeries.length, note);
  }

  // One panel per (x, y) quantity pair, in order of first appearance.
  const groups = new Map<string, HuntSeries[]>();
  for (const s of usable) {
    const k = `${s.x}|${s.y}`;
    groups.set(k, [...(groups.get(k) ?? []), s]);
  }
  const panels: ChartPanel[] = [];
  const legend: LegendItem[] = [];
  let shapeIndex = 0;
  const shapeOf = new Map<HuntSeries, MarkerShape>();
  for (const s of usable) shapeOf.set(s, markerShape(shapeIndex++));

  for (const [gkey, members] of groups) {
    const first = members[0];
    if (!first) continue;
    const kind = chartKindFor(opts.hunt, first.x, first.y);
    const xScale: ScaleKind = kind === 'log_log' ? 'log' : 'linear';
    const yScale: ScaleKind = kind === 'log_log' || kind === 'histogram' ? 'log' : 'linear';
    const invertY = isMagnitudeAxis(first.y);

    const prepared = members.map((s) => {
      const raw = kind === 'phased' ? twoCycles(s.points) : s.points;
      let skipped = 0;
      const pts = raw.filter(([x, y]) => {
        const ok =
          Number.isFinite(x) &&
          Number.isFinite(y) &&
          (xScale === 'linear' || x > 0) &&
          (yScale === 'linear' || y > 0);
        if (!ok) skipped += 1;
        return ok;
      });
      return { s, pts, skipped };
    });
    const allX = prepared.flatMap((p) => p.pts.map(([x]) => x));
    const allY = prepared.flatMap((p) => p.pts.map(([, y]) => y));
    if (allX.length === 0) continue;

    const [xlo, xhi] = domain(allX, xScale, kind === 'histogram');
    const [ylo, yhi] = domain(allY, yScale, true);
    const plot = {
      left: MARGIN.left,
      right: CHART_W - MARGIN.right,
      top: MARGIN.top,
      bottom: CHART_H - MARGIN.bottom,
    };
    const xa: Axis = {
      lo: xlo,
      hi: xhi,
      scale: xScale,
      invert: false,
      from: plot.left,
      to: plot.right,
    };
    const ya: Axis = {
      lo: ylo,
      hi: yhi,
      scale: yScale,
      invert: invertY,
      from: plot.bottom,
      to: plot.top,
    };

    const sorted = [...new Set(allX)].sort((a, b) => a - b);
    let gap = Infinity;
    for (let i = 1; i < sorted.length; i += 1)
      gap = Math.min(gap, (sorted[i] ?? 0) - (sorted[i - 1] ?? 0));
    const barW = Number.isFinite(gap)
      ? Math.max(2, Math.abs(axisPos(xa, xlo + gap) - axisPos(xa, xlo)) * 0.8)
      : (plot.right - plot.left) / 8;

    const mseries: ModelSeries[] = prepared.map(({ s, pts, skipped }, i) => {
      const style = styleOf(s.tag, kind);
      const sortedPts = [...pts].sort((a, b) => a[0] - b[0]);
      const pp: PlotPoint[] = sortedPts.map(([x, y]) => ({
        x,
        y,
        px: Number(round1(axisPos(xa, x))),
        py: Number(round1(axisPos(ya, y))),
      }));
      const path =
        style === 'line' && pp.length > 0
          ? pp.map((p, j) => `${j === 0 ? 'M' : 'L'}${p.px} ${p.py}`).join('')
          : '';
      const bars =
        style === 'bars'
          ? pp.map((p) => ({
              x: Number(round1(p.px - barW / 2)),
              y: p.py,
              w: Number(round1(barW)),
              h: Number(round1(Math.max(0, plot.bottom - p.py))),
            }))
          : [];
      return {
        key: `${gkey}:${s.name}:${i}`,
        name: s.name,
        label: seriesLabel(s.name),
        tag: s.tag,
        badge: badgeOf(s.tag),
        style,
        shape: shapeOf.get(s) ?? 'circle',
        points: pp,
        path,
        bars,
        skipped,
      };
    });

    for (const m of mseries) {
      legend.push({
        key: m.key,
        label: m.label,
        styleWord: STYLE_WORD[m.style],
        tag: m.tag,
        badge: m.badge,
        style: m.style,
        shape: m.shape,
      });
    }
    panels.push({
      key: gkey,
      kind,
      title: axisLabel(first.y),
      xLabel: kind === 'phased' ? 'Phase (cycles, two shown)' : axisLabel(first.x),
      yLabel: invertY ? `${axisLabel(first.y)}, brighter is up` : axisLabel(first.y),
      xScale,
      yScale,
      invertY,
      xTicks: ticksFor(xa),
      yTicks: ticksFor(ya),
      series: mseries,
      plot,
    });
  }

  if (panels.length === 0)
    return emptyModel('This row has no chart data.', hiddenSeries.length, note);

  const textLines = describe(panels, note, opts.measuredOnly);
  return {
    empty: false,
    emptyText: null,
    panels,
    legend,
    hiddenEstimatedCount: hiddenSeries.length,
    legendNote: note,
    textAlt: textLines.join(' '),
    textLines,
  };
}

function describe(panels: ChartPanel[], note: string | null, measuredOnly: boolean): string[] {
  const lines: string[] = [];
  for (const p of panels) {
    const xs = p.series.flatMap((s) => s.points.map((q) => q.x));
    const ys = p.series.flatMap((s) => s.points.map((q) => q.y));
    const scales =
      p.xScale === 'log'
        ? 'Both axes are logarithmic. '
        : p.yScale === 'log'
          ? 'The count axis is logarithmic. '
          : '';
    const up = p.invertY ? 'Brighter is up. ' : '';
    lines.push(
      `${KIND_TITLE[p.kind]}: ${p.yLabel} against ${p.xLabel}. ${scales}${up}` +
        `${p.xLabel} runs from ${fmt(Math.min(...xs))} to ${fmt(Math.max(...xs))}; ` +
        `${p.yLabel} runs from ${fmt(Math.min(...ys))} to ${fmt(Math.max(...ys))}.`,
    );
    for (const s of p.series) {
      const sy = s.points.map((q) => q.y);
      const sx = s.points.map((q) => q.x);
      const n = s.points.length;
      const skipped = s.skipped > 0 ? ` ${s.skipped} not drawn on a log scale.` : '';
      lines.push(
        `${s.label} (${s.badge}, ${STYLE_WORD[s.style]}): ${n} ${n === 1 ? 'point' : 'points'}, ` +
          `${n > 0 ? `x from ${fmt(Math.min(...sx))} to ${fmt(Math.max(...sx))}, lowest y ${fmt(Math.min(...sy))}, highest y ${fmt(Math.max(...sy))}.` : 'none drawn.'}${skipped}`,
      );
    }
  }
  if (note) lines.push(note);
  else if (measuredOnly) lines.push('Measured only is on; every series shown is measured.');
  return lines;
}
