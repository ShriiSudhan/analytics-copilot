import { useState } from 'react';
import { formatColumnValue, formatColHeader, isNumericCol } from '../utils/format.js';

export default function DataTable({ rows }) {
  const [expanded, setExpanded] = useState(false);
  if (!rows?.length) return null;

  const cols = Object.keys(rows[0]).filter(c => c !== 'id');
  const display = expanded ? rows : rows.slice(0, 8);

  return (
    <div className="table-container">
      <div className="table-header-row">
        <span className="table-title">Data Table</span>
        <span className="table-count">{rows.length} rows</span>
      </div>
      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              {cols.map(c => (
                <th key={c} className={isNumericCol(c, rows) ? 'num' : ''}>
                  {formatColHeader(c)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {display.map((row, i) => (
              <tr key={i}>
                {cols.map(c => (
                  <td key={c} className={isNumericCol(c, rows) ? 'num' : ''}>
                    {formatColumnValue(row[c])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > 8 && (
        <button className="expand-btn" onClick={() => setExpanded(e => !e)}>
          {expanded ? `▲ Show less` : `▼ Show all ${rows.length} rows`}
        </button>
      )}
    </div>
  );
}
