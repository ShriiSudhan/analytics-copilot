export function formatValue(value, unit) {
  if (value === null || value === undefined) return '—';

  if (unit === 'USD' || unit === '$') {
    const n = Number(value);
    if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
    if (Math.abs(n) >= 1_000) return `$${(n / 1_000).toFixed(1)}K`;
    return `$${n.toFixed(2)}`;
  }
  if (unit === '%') return `${Number(value).toFixed(1)}%`;
  if (unit === 'count') return Number(value).toLocaleString();
  if (typeof value === 'number') {
    if (Math.abs(value) >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M`;
    if (Math.abs(value) >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
    return value.toFixed(2);
  }
  return String(value);
}

export function formatColumnValue(val) {
  if (val === null || val === undefined) return '—';
  if (typeof val === 'number') {
    if (val > 1000) return val.toLocaleString(undefined, { maximumFractionDigits: 2 });
    return val.toFixed ? val.toFixed(2) : val;
  }
  return String(val);
}

export function formatColHeader(key) {
  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase());
}

export function isNumericCol(key, rows) {
  return rows.slice(0, 5).some(r => typeof r[key] === 'number');
}
