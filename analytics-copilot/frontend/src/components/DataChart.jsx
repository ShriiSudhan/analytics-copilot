import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid, Cell
} from 'recharts';
import { formatColumnValue, formatColHeader } from '../utils/format.js';

const COLORS = ['#00D4FF', '#7C6FF7', '#FF6B6B', '#4ECDC4', '#FFE66D',
                 '#A8E6CF', '#FF8B94', '#C3A6FF', '#98D8C8', '#FFAAA5'];

function detectChartType(rows, cols) {
  const numCols = cols.filter(c => typeof rows[0]?.[c] === 'number');
  const strCols = cols.filter(c => typeof rows[0]?.[c] === 'string');
  const hasDate = cols.some(c => c === 'date' || c.includes('month') || c.includes('period') || c.includes('quarter'));
  if (hasDate && numCols.length >= 1) return 'line';
  if (strCols.length >= 1 && numCols.length >= 1) return 'bar';
  return 'bar';
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tooltip">
      <div className="tooltip-label">{label}</div>
      {payload.map((p, i) => (
        <div key={i} className="tooltip-row" style={{ color: p.color }}>
          <span>{formatColHeader(p.dataKey)}:</span>
          <span>{formatColumnValue(p.value)}</span>
        </div>
      ))}
    </div>
  );
};

export default function DataChart({ rows }) {
  if (!rows?.length) return null;

  const cols = Object.keys(rows[0]);
  const numCols = cols.filter(c => typeof rows[0][c] === 'number' && c !== 'id');
  const strCols = cols.filter(c => typeof rows[0][c] === 'string');

  if (!numCols.length || !strCols.length) return null;
  if (rows.length < 2) return null;
  if (rows.length > 50) return null; // Don't chart huge tables

  const type = detectChartType(rows, cols);
  const labelKey = strCols[0];
  // Pick top 2 most relevant numeric columns
  const metricKeys = numCols.slice(0, 2);

  const data = rows.slice(0, 20).map(r => ({
    ...r,
    _label: String(r[labelKey]).slice(0, 20),
  }));

  return (
    <div className="chart-container">
      <div className="chart-title">
        {formatColHeader(metricKeys[0])} by {formatColHeader(labelKey)}
      </div>
      <ResponsiveContainer width="100%" height={240}>
        {type === 'line' ? (
          <LineChart data={data} margin={{ top: 4, right: 16, bottom: 4, left: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
            <XAxis dataKey="_label" tick={{ fontSize: 11, fill: '#888' }} />
            <YAxis tick={{ fontSize: 11, fill: '#888' }} tickFormatter={v => formatColumnValue(v)} />
            <Tooltip content={<CustomTooltip />} />
            {metricKeys.map((k, i) => (
              <Line key={k} type="monotone" dataKey={k} stroke={COLORS[i]} strokeWidth={2} dot={false} />
            ))}
          </LineChart>
        ) : (
          <BarChart data={data} margin={{ top: 4, right: 16, bottom: 4, left: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
            <XAxis dataKey="_label" tick={{ fontSize: 11, fill: '#888' }} />
            <YAxis tick={{ fontSize: 11, fill: '#888' }} tickFormatter={v => formatColumnValue(v)} />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey={metricKeys[0]} radius={[3, 3, 0, 0]}>
              {data.map((_, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} fillOpacity={0.85} />
              ))}
            </Bar>
          </BarChart>
        )}
      </ResponsiveContainer>
    </div>
  );
}
