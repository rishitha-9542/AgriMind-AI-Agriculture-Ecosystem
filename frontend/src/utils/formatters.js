export function formatInr(value, decimals = 2) {
  const num = Number(value);
  if (!Number.isFinite(num)) return '₹0.00';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export function formatIsoDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toISOString().slice(0, 10);
}

export function acresToHectares(acres) {
  const n = Number(acres);
  return Number.isFinite(n) ? Number((n * 0.404686).toFixed(3)) : 0;
}

export function sanitizeCsvCell(value) {
  const str = String(value ?? '');
  const trimmed = str.trimStart();
  const safe = /^[=+\-@\t\r]/.test(trimmed) ? `'${str}` : str;
  if (/[",\n\r]/.test(safe)) {
    return `"${safe.replace(/"/g, '""')}"`;
  }
  return safe;
}

export function exportRowsToCsv(filename, columns, rows) {
  const header = columns.map((c) => sanitizeCsvCell(c.label)).join(',');
  const lines = rows.map((row) =>
    columns
      .map((c) => {
        const raw = typeof c.accessor === 'function' ? c.accessor(row) : row[c.key];
        return sanitizeCsvCell(raw);
      })
      .join(',')
  );
  const csv = [header, ...lines].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
  return csv;
}
