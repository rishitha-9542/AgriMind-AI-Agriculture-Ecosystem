export default function StackedBarChart({
  title,
  items = [],
  keys = [],
  height = 220,
  valuePrefix = '',
  valueSuffix = '',
}) {
  const width = 620;
  const pad = { top: 18, right: 16, bottom: 36, left: 52 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const palette = ['#2f6f3e', '#0284c7', '#d97706', '#7c3aed', '#0f766e'];

  if (!items.length || !keys.length) {
    return (
      <div className="card">
        {title && <h4 className="chart-title">{title}</h4>}
        <p className="muted-sm">No categorical breakdown available.</p>
      </div>
    );
  }

  const totals = items.map((item) => keys.reduce((acc, k) => acc + Math.max(0, Number(item[k.key] || 0)), 0));
  const maxTotal = Math.max(1, ...totals);
  const slotW = plotW / items.length;
  const barW = Math.max(14, Math.min(48, slotW * 0.62));

  return (
    <div className="card chart-card">
      {title && <h4 className="chart-title">{title}</h4>}
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img" aria-label={title || 'Stacked bar chart'}>
        {[0, 0.25, 0.5, 0.75, 1].map((frac, idx) => {
          const val = maxTotal * frac;
          const y = pad.top + plotH - frac * plotH;
          return (
            <g key={idx}>
              <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#64748b">
                {valuePrefix}{Math.round(val)}{valueSuffix}
              </text>
            </g>
          );
        })}

        {items.map((item, i) => {
          const x = pad.left + i * slotW + (slotW - barW) / 2;
          let runningY = pad.top + plotH;
          return (
            <g key={item.label || i}>
              {keys.map((k, kIdx) => {
                const v = Math.max(0, Number(item[k.key] || 0));
                const segH = (v / maxTotal) * plotH;
                runningY -= segH;
                return (
                  <rect
                    key={k.key}
                    x={x}
                    y={runningY}
                    width={barW}
                    height={Math.max(0, segH)}
                    fill={k.color || palette[kIdx % palette.length]}
                    rx="2"
                  >
                    <title>{`${item.label} - ${k.label}: ${valuePrefix}${v}${valueSuffix}`}</title>
                  </rect>
                );
              })}
              <text x={x + barW / 2} y={height - 12} textAnchor="middle" fontSize="11" fill="#475569">
                {String(item.label).slice(0, 12)}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="chart-legend">
        {keys.map((k, idx) => (
          <span key={k.key} className="chart-legend-item">
            <span className="chart-swatch" style={{ backgroundColor: k.color || palette[idx % palette.length] }} />
            {k.label}
          </span>
        ))}
      </div>
    </div>
  );
}
