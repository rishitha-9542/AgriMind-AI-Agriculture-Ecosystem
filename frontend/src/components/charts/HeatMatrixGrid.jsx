export default function HeatMatrixGrid({
  title,
  cells = [],
  columns = 4,
  minVal = 0,
  maxVal = 1,
  valueLabel = 'Score',
}) {
  if (!cells.length) {
    return (
      <div className="card">
        {title && <h4 className="chart-title">{title}</h4>}
        <p className="muted-sm">No spatial grid cells available.</p>
      </div>
    );
  }

  const getColor = (v) => {
    const ratio = Math.max(0, Math.min(1, (Number(v) - minVal) / (maxVal - minVal || 1)));
    if (ratio >= 0.7) return '#15803d';
    if (ratio >= 0.45) return '#65a30d';
    if (ratio >= 0.25) return '#d97706';
    return '#dc2626';
  };

  return (
    <div className="card chart-card">
      {title && <h4 className="chart-title">{title}</h4>}
      <div
        className="heat-matrix-grid"
        style={{ gridTemplateColumns: `repeat(${Math.max(1, columns)}, minmax(64px, 1fr))` }}
      >
        {cells.map((cell, idx) => (
          <div
            key={cell.id || idx}
            className="heat-matrix-cell"
            style={{ backgroundColor: getColor(cell.value) }}
            title={`${cell.label}: ${cell.value} ${valueLabel}`}
          >
            <strong>{cell.label}</strong>
            <span>{Number(cell.value).toFixed(2)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
