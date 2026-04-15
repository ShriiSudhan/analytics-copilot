import { useState, useEffect } from 'react';
import { fetchHistory, clearHistory } from '../utils/api.js';

export default function HistorySidebar({ sessionId, onSelect, triggerRefresh }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fetchHistory(sessionId);
      setHistory(data.queries || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [sessionId, triggerRefresh]);

  const handleClear = async () => {
    await clearHistory(sessionId);
    setHistory([]);
  };

  return (
    <div className="history-sidebar">
      <div className="history-header">
        <span className="history-title">Session History</span>
        {history.length > 0 && (
          <button className="clear-history-btn" onClick={handleClear} title="Clear history">✕</button>
        )}
      </div>

      {loading && <div className="history-loading">Loading…</div>}

      {!loading && history.length === 0 && (
        <div className="history-empty">No queries yet</div>
      )}

      <div className="history-list">
        {history.map((h, i) => (
          <button key={h.id} className="history-item" onClick={() => onSelect(h.question)}>
            <div className="history-q">{h.question}</div>
            {h.intent && <div className="history-intent">{h.intent.replace(/_/g, ' ')}</div>}
          </button>
        ))}
      </div>
    </div>
  );
}
