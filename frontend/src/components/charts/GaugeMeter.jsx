export default function GaugeMeter({
  title,
  value = 0,
  min = 0,
  max = 100,
  unit = '%',
  subtitle = '',
}) {
  const clamped = Math.max(min, Math.min(max, Number(value) || 0));
  const ratio = (clamped - min) / (max - min || 1);
  const angle = -180 + ratio * 180;
  const rad = (angle * Math.PI) / 180;
  const cx = 110;
  const cy = 105;
  const r = 78;
  const needleX = cx + r * 0.82 * Math.cos(rad);
  const needleY = cy + r * 0.82 * Math.sin(rad);

  const color = ratio >= 0.72 ? '#15803d' : ratio >= 0.42 ? '#d97706' : '#dc2626';

  return (
    <div className="card chart-card gauge-card">
      {title && <h4 className="chart-title">{title}</h4>}
      <svg
        viewBox="0 0 220 130"
        className="svg-gauge"
        role="meter"
        aria-valuemin={min}
        aria-valuemax={max}
        aria-valuenow={clamped}
        aria-label={title || 'KPI gauge'}
      >
        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="14"
          strokeLinecap="round"
        />
        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r * Math.cos(rad)} ${cy + r * Math.sin(rad)}`}
          fill="none"
          stroke={color}
          strokeWidth="14"
          strokeLinecap="round"
        />
        <line x1={cx} y1={cy} x2={needleX} y2={needleY} stroke="#1e293b" strokeWidth="3" strokeLinecap="round" />
        <circle cx={cx} cy={cy} r="5" fill="#1e293b" />
        <text x={cx} y={cy - 18} textAnchor="middle" fontSize="20" fontWeight="700" fill="#0f172a">
          {clamped.toFixed(1)}{unit}
        </text>
      </svg>
      {subtitle && <p className="muted-sm">{subtitle}</p>}
    </div>
  );
}
