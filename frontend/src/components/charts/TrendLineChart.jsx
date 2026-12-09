import { useMemo } from 'react';

export default function TrendLineChart({
  title,
  series = [],
  height = 220,
  valueSuffix = '',
  yLabel = '',
}) {
  const width = 620;
  const pad = { top: 20, right: 20, bottom: 34, left: 48 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const { allPoints, minY, maxY, xTicks } = useMemo(() => {
    const pts = series.flatMap((s) => s.data || []);
    const ys = pts.map((p) => Number(p.y)).filter((v) => Number.isFinite(v));
    const lo = ys.length ? Math.min(...ys) : 0;
    const hi = ys.length ? Math.max(...ys) : 100;
    const span = hi - lo || 1;
    const firstSeries = series[0]?.data || [];
    return {
      allPoints: pts,
      minY: lo - span * 0.08,
      maxY: hi + span * 0.08,
      xTicks: firstSeries.map((d) => d.x),
    };
  }, [series]);

  if (allPoints.length === 0) {
    return (
      <div className="card">
        {title && <h4 className="chart-title">{title}</h4>}
        <p className="muted-sm">No time-series data available to plot.</p>
      </div>
    );
  }

  const xScale = (idx, total) => {
    if (total <= 1) return pad.left + plotW / 2;
    return pad.left + (idx / (total - 1)) * plotW;
  };
  const yScale = (val) => {
    const ratio = (val - minY) / (maxY - minY || 1);
    return pad.top + plotH - ratio * plotH;
  };

  const palette = ['#2f6f3e', '#d97706', '#0284c7', '#7c3aed', '#dc2626'];
  const ySteps = 4;

  return (
    <div className="card chart-card">
      {title && <h4 className="chart-title">{title}</h4>}
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="svg-chart"
        role="img"
        aria-label={title || 'Trend line chart'}
      >
        {Array.from({ length: ySteps + 1 }).map((_, idx) => {
          const val = minY + ((maxY - minY) * idx) / ySteps;
          const y = yScale(val);
          return (
            <g key={idx}>
              <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#64748b">
                {val.toFixed(1)}{valueSuffix}
              </text>
            </g>
          );
        })}

        {yLabel && (
          <text x={12} y={pad.top + plotH / 2} fontSize="11" fill="#475569" transform={`rotate(-90 12 ${pad.top + plotH / 2})`}>
            {yLabel}
          </text>
        )}

        {series.map((s, sIdx) => {
          const pts = s.data || [];
          const color = s.color || palette[sIdx % palette.length];
          const pathD = pts
            .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${xScale(i, pts.length).toFixed(1)} ${yScale(Number(pt.y)).toFixed(1)}`)
            .join(' ');
          return (
            <g key={s.name || sIdx}>
              <path d={pathD} fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round" />
              {pts.map((pt, i) => (
                <circle
                  key={i}
                  cx={xScale(i, pts.length)}
                  cy={yScale(Number(pt.y))}
                  r="3.5"
                  fill={color}
                >
                  <title>{`${s.name || 'Series'} (${pt.x}): ${pt.y}${valueSuffix}`}</title>
                </circle>
              ))}
            </g>
          );
        })}

        {xTicks.map((lbl, idx) => {
          const step = Math.max(1, Math.ceil(xTicks.length / 6));
          if (idx % step !== 0 && idx !== xTicks.length - 1) return null;
          return (
            <text
              key={idx}
              x={xScale(idx, xTicks.length)}
              y={height - 10}
              textAnchor="middle"
              fontSize="11"
              fill="#64748b"
            >
              {String(lbl)}
            </text>
          );
        })}
      </svg>

      {series.length > 0 && (
        <div className="chart-legend">
          {series.map((s, idx) => (
            <span key={s.name || idx} className="chart-legend-item">
              <span className="chart-swatch" style={{ backgroundColor: s.color || palette[idx % palette.length] }} />
              {s.name}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
