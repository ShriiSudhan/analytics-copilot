import { formatValue } from '../utils/format.js';

export default function MetricsGrid({ metrics }) {
  if (!metrics?.length) return null;

  return (
    <div className="metrics-grid">
      {metrics.map((m, i) => (
        <div key={i} className="metric-card">
          <div className="metric-label">{m.label}</div>
          <div className="metric-value">{formatValue(m.value, m.unit)}</div>
          {m.change_pct !== null && m.change_pct !== undefined && (
            <div className={`metric-change ${m.change_pct >= 0 ? 'positive' : 'negative'}`}>
              {m.change_pct >= 0 ? '▲' : '▼'} {Math.abs(m.change_pct).toFixed(1)}%
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
