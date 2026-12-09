export default function RadarSuitabilityChart({ title, axes = [] }) {
  if (axes.length < 3) {
    return (
      <div className="card">
        {title && <h4 className="chart-title">{title}</h4>}
        <p className="muted-sm">At least 3 axes required for radar chart.</p>
      </div>
    );
  }

  const size = 260;
  const cx = size / 2;
  const cy = size / 2;
  const r = 84;
  const n = axes.length;

  const pointAt = (idx, frac) => {
    const theta = -Math.PI / 2 + (2 * Math.PI * idx) / n;
    return [cx + r * frac * Math.cos(theta), cy + r * frac * Math.sin(theta)];
  };

  const polyPoints = axes
    .map((ax, idx) => {
      const frac = Math.max(0, Math.min(1, (Number(ax.value) || 0) / (Number(ax.max) || 100)));
      const [x, y] = pointAt(idx, frac);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');

  return (
    <div className="card chart-card">
      {title && <h4 className="chart-title">{title}</h4>}
      <svg viewBox={`0 0 ${size} ${size}`} className="svg-radar" role="img" aria-label={title || 'Radar chart'}>
        {[0.25, 0.5, 0.75, 1].map((ring) => (
          <polygon
            key={ring}
            points={axes.map((_, idx) => pointAt(idx, ring).map((v) => v.toFixed(1)).join(',')).join(' ')}
            fill="none"
            stroke="#cbd5e1"
            strokeWidth="1"
          />
        ))}
        {axes.map((ax, idx) => {
          const [x, y] = pointAt(idx, 1.18);
          const [lx, ly] = pointAt(idx, 1.0);
          return (
            <g key={ax.label || idx}>
              <line x1={cx} y1={cy} x2={lx} y2={ly} stroke="#cbd5e1" strokeWidth="1" />
              <text x={x} y={y + 4} textAnchor="middle" fontSize="11" fill="#334155">
                {ax.label}
              </text>
            </g>
          );
        })}
        <polygon points={polyPoints} fill="rgba(47, 111, 62, 0.28)" stroke="#2f6f3e" strokeWidth="2.2" />
      </svg>
    </div>
  );
}
