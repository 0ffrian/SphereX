// The row's main chart (A22.3.5): plain SVG from the chart model. Measured series are points,
// Estimated ones a line (or bars); the legend names every series in words with its provenance
// badge, and a shape per series so colour is never the only cue. Under Measured only (D-21, R-11)
// Estimated series are not drawn and the legend says so. The text alternative lists the key values
// (R9). Colours come from the design tokens only; nothing animates, so reduced motion is honoured.
import { useId } from 'react';
import { ProvenanceBadge } from '@/app/Badge';
import type { HuntId, HuntSeries, HuntTag } from '@/contract';
import {
  buildChartModel,
  CHART_H,
  CHART_W,
  markerPath,
  type ChartPanel,
  type LegendItem,
  type ModelSeries,
} from './chartModel';

const COLOUR = { Measured: 'var(--p-meas)', Estimated: 'var(--p-phys)' } as const;

const TAG_TOOLTIP: Record<HuntTag, string> = {
  measured: 'Measured: taken straight from observations.',
  derived: 'Estimated: worked out from the measurements.',
  model_dependent: 'Estimated: drawn from a model, not measured.',
};

function Marker({
  shape,
  colour,
  r = 3.5,
}: {
  shape: ModelSeries['shape'];
  colour: string;
  r?: number;
}) {
  return <path d={markerPath(shape, 0, 0, r)} fill={colour} stroke="var(--bg)" strokeWidth="1" />;
}

function LegendSwatch({ item }: { item: LegendItem }) {
  const colour = COLOUR[item.badge];
  return (
    <svg width="22" height="14" viewBox="0 0 22 14" aria-hidden="true" focusable="false">
      {item.style === 'points' && (
        <g transform="translate(11 7)">
          <Marker shape={item.shape} colour={colour} />
        </g>
      )}
      {item.style === 'line' && (
        <line x1="1" y1="7" x2="21" y2="7" stroke={colour} strokeWidth="2" strokeLinecap="round" />
      )}
      {item.style === 'bars' && (
        <rect x="5" y="2" width="12" height="10" fill={colour} opacity="0.85" />
      )}
    </svg>
  );
}

function SeriesMarks({ s }: { s: ModelSeries }) {
  const colour = COLOUR[s.badge];
  if (s.style === 'bars') {
    return (
      <g data-series={s.name} data-tag={s.tag}>
        {s.bars.map((b, i) => (
          <rect key={i} x={b.x} y={b.y} width={b.w} height={b.h} fill={colour} opacity="0.85" />
        ))}
      </g>
    );
  }
  if (s.style === 'line') {
    return (
      <g data-series={s.name} data-tag={s.tag}>
        <path d={s.path} fill="none" stroke={colour} strokeWidth="2" strokeLinejoin="round" />
      </g>
    );
  }
  return (
    <g data-series={s.name} data-tag={s.tag}>
      {s.points.map((p, i) => (
        <g key={i} transform={`translate(${p.px} ${p.py})`}>
          <Marker shape={s.shape} colour={colour} />
        </g>
      ))}
    </g>
  );
}

function Panel({
  panel,
  heading,
  title,
  describedBy,
}: {
  panel: ChartPanel;
  heading: string | null;
  title: string;
  describedBy: string;
}) {
  const id = useId();
  const { plot } = panel;
  return (
    <figure
      className="m-0 flex flex-col gap-1"
      data-testid="series-chart-panel"
      data-kind={panel.kind}
    >
      {heading && (
        <figcaption id={`${id}-t`} className="text-xs text-muted">
          {heading}
        </figcaption>
      )}
      <svg
        viewBox={`0 0 ${CHART_W} ${CHART_H}`}
        className="block h-auto w-full max-w-xl"
        role="img"
        aria-label={heading ? `${title}: ${heading}` : title}
        aria-describedby={describedBy}
        data-testid="series-chart-svg"
      >
        {panel.yTicks.map((t) => (
          <g key={`y${t.value}`}>
            <line
              x1={plot.left}
              x2={plot.right}
              y1={t.at}
              y2={t.at}
              stroke="var(--line)"
              strokeWidth="1"
            />
            <text
              x={plot.left - 6}
              y={t.at}
              dy="0.32em"
              textAnchor="end"
              fontSize="14"
              fill="var(--muted)"
            >
              {t.label}
            </text>
          </g>
        ))}
        {panel.xTicks.map((t) => (
          <g key={`x${t.value}`}>
            <line
              x1={t.at}
              x2={t.at}
              y1={plot.bottom}
              y2={plot.bottom + 4}
              stroke="var(--muted)"
              strokeWidth="1"
            />
            <text
              x={t.at}
              y={plot.bottom + 17}
              textAnchor="middle"
              fontSize="14"
              fill="var(--muted)"
            >
              {t.label}
            </text>
          </g>
        ))}
        <line
          x1={plot.left}
          x2={plot.right}
          y1={plot.bottom}
          y2={plot.bottom}
          stroke="var(--muted)"
          strokeWidth="1"
        />
        <line
          x1={plot.left}
          x2={plot.left}
          y1={plot.top}
          y2={plot.bottom}
          stroke="var(--muted)"
          strokeWidth="1"
        />
        <text
          x={(plot.left + plot.right) / 2}
          y={CHART_H - 8}
          textAnchor="middle"
          fontSize="14"
          fill="var(--fg)"
        >
          {panel.xLabel}
        </text>
        <text
          x={12}
          y={(plot.top + plot.bottom) / 2}
          textAnchor="middle"
          fontSize="14"
          fill="var(--fg)"
          transform={`rotate(-90 12 ${(plot.top + plot.bottom) / 2})`}
        >
          {panel.yLabel}
        </text>
        {panel.series.map((s) => (
          <SeriesMarks key={s.key} s={s} />
        ))}
      </svg>
    </figure>
  );
}

export interface SeriesChartProps {
  series: HuntSeries[];
  hunt: HuntId;
  /** The Measured-only toggle (D-21): hides every series that is not `measured`. */
  measuredOnly: boolean;
  /** The chart's name, e.g. "Brightness folded on the period". */
  title: string;
}

/** The row's main chart with its legend, Measured-only note and text alternative. */
export function SeriesChart({ series, hunt, measuredOnly, title }: SeriesChartProps) {
  const id = useId();
  const model = buildChartModel(series, { hunt, measuredOnly });
  const titleId = `${id}-title`;
  const descId = `${id}-desc`;

  if (model.empty) {
    return (
      <section className="flex flex-col gap-2" aria-labelledby={titleId} data-testid="series-chart">
        <h4 id={titleId} className="m-0 text-sm font-medium text-fg">
          {title}
        </h4>
        <p className="m-0 text-sm text-muted" data-testid="series-chart-empty">
          {model.emptyText}
        </p>
        {model.legendNote && (
          <p className="m-0 text-xs text-muted" data-testid="series-chart-note">
            {model.legendNote}
          </p>
        )}
      </section>
    );
  }

  return (
    <section className="flex flex-col gap-2" aria-labelledby={titleId} data-testid="series-chart">
      <h4 id={titleId} className="m-0 text-sm font-medium text-fg">
        {title}
      </h4>
      {model.panels.map((p) => (
        <Panel
          key={p.key}
          panel={p}
          heading={model.panels.length > 1 ? p.title : null}
          title={title}
          describedBy={descId}
        />
      ))}
      <ul
        className="m-0 flex list-none flex-wrap gap-x-4 gap-y-1 p-0 text-xs text-muted"
        data-testid="series-chart-legend"
      >
        {model.legend.map((item) => (
          <li key={item.key} className="flex items-center gap-1.5" data-tag={item.tag}>
            <LegendSwatch item={item} />
            <span className="text-fg">
              {item.label}, {item.styleWord}
            </span>
            <ProvenanceBadge tag={item.tag} tooltip={TAG_TOOLTIP[item.tag]} srText />
          </li>
        ))}
      </ul>
      {model.legendNote && (
        <p className="m-0 text-xs text-muted" data-testid="series-chart-note">
          {model.legendNote}
        </p>
      )}
      <details className="group text-[13px] text-muted">
        <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-2 rounded-md px-1 hover:bg-s2 [&::-webkit-details-marker]:hidden focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent">
          <span>Chart values as text</span>
          <svg
            viewBox="0 0 24 24"
            width="16"
            height="16"
            aria-hidden="true"
            focusable="false"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="group-open:rotate-180"
          >
            <path d="m6 9 6 6 6-6" />
          </svg>
        </summary>
        <div id={descId} data-testid="series-chart-text">
          {model.textLines.map((line, i) => (
            <p key={i} className="m-0 mt-1">
              {line}
            </p>
          ))}
        </div>
      </details>
    </section>
  );
}
