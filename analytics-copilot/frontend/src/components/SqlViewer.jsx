import { useState } from 'react';

function highlightSQL(sql) {
  if (!sql) return '';
  const keywords = ['SELECT','FROM','WHERE','GROUP BY','ORDER BY','HAVING','JOIN','LEFT','RIGHT',
    'INNER','ON','AS','AND','OR','NOT','IN','BETWEEN','LIKE','LIMIT','WITH','CASE','WHEN',
    'THEN','ELSE','END','SUM','COUNT','AVG','MAX','MIN','ROUND','EXTRACT','DATE_TRUNC',
    'NULLIF','COALESCE','DISTINCT','BY','DESC','ASC','NULL','INTERVAL'];
  let result = sql;
  keywords.forEach(kw => {
    result = result.replace(
      new RegExp(`\\b${kw}\\b`, 'gi'),
      `<span class="sql-kw">${kw}</span>`
    );
  });
  result = result.replace(/'([^']*)'/g, `<span class="sql-str">'$1'</span>`);
  result = result.replace(/\b(\d+(\.\d+)?)\b/g, `<span class="sql-num">$1</span>`);
  return result;
}

export default function SqlViewer({ sql }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  if (!sql) return null;

  const copy = () => {
    navigator.clipboard.writeText(sql);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="sql-section">
      <button className="sql-toggle-btn" onClick={() => setOpen(o => !o)}>
        <span className="sql-icon">&lt;/&gt;</span>
        Generated SQL
        <span className="chevron">{open ? '▲' : '▼'}</span>
      </button>
      {open && (
        <div className="sql-viewer">
          <button className="copy-btn" onClick={copy}>{copied ? '✓ Copied' : 'Copy'}</button>
          <pre
            className="sql-code"
            dangerouslySetInnerHTML={{ __html: highlightSQL(sql) }}
          />
        </div>
      )}
    </div>
  );
}
