import MetricsGrid from './MetricsGrid.jsx';
import DataChart from './DataChart.jsx';
import DataTable from './DataTable.jsx';
import ReasoningSteps from './ReasoningSteps.jsx';
import SqlViewer from './SqlViewer.jsx';

export default function InsightCard({ result, question }) {
  if (!result) return null;

  const hasAnomaly = result.anomaly?.detected;

  return (
    <div className="insight-card">
      {/* Header */}
      <div className="insight-header">
        <div className="intent-badge">{result.intent}</div>
        <div className="meta-info">
          {result.rows_analyzed > 0 && (
            <span className="meta-chip">{result.rows_analyzed.toLocaleString()} rows</span>
          )}
          {result.query_time_ms && (
            <span className="meta-chip">{(result.query_time_ms / 1000).toFixed(1)}s</span>
          )}
        </div>
      </div>

      {/* Question echo */}
      <div className="question-echo">"{question}"</div>

      {/* Anomaly banner */}
      {hasAnomaly && (
        <div className={`anomaly-banner anomaly-${result.anomaly.severity}`}>
          <span className="anomaly-icon">⚠</span>
          <div>
            <div className="anomaly-title">Anomaly Detected ({result.anomaly.severity} severity)</div>
            <div className="anomaly-desc">{result.anomaly.description}</div>
          </div>
        </div>
      )}

      {/* Main insight */}
      <div className="insight-section">
        <div className="section-label">Key Insight</div>
        <div className="insight-text">{result.insight}</div>
      </div>

      {/* Metrics */}
      <MetricsGrid metrics={result.supporting_metrics} />

      {/* Chart */}
      {result.data_table?.length >= 2 && (
        <DataChart rows={result.data_table} />
      )}

      {/* Why + Action */}
      <div className="insight-panels">
        <div className="insight-panel panel-why">
          <div className="panel-label">
            <span className="panel-icon">🔍</span> Possible Reason
          </div>
          <div className="panel-text">{result.possible_reason}</div>
        </div>
        <div className="insight-panel panel-action">
          <div className="panel-label">
            <span className="panel-icon">⚡</span> Suggested Action
          </div>
          <div className="panel-text">{result.suggested_action}</div>
        </div>
      </div>

      {/* Data Table */}
      {result.data_table?.length > 0 && (
        <DataTable rows={result.data_table} />
      )}

      {/* SQL viewer */}
      <SqlViewer sql={result.generated_sql} />

      {/* Reasoning steps */}
      {result.reasoning_steps && (
        <ReasoningSteps steps={result.reasoning_steps} />
      )}

      {/* Related past queries */}
      {result.related_past_queries?.length > 0 && (
        <div className="related-queries">
          <div className="related-label">Previous questions this session</div>
          {result.related_past_queries.map((q, i) => (
            <div key={i} className="related-item">↩ {q}</div>
          ))}
        </div>
      )}
    </div>
  );
}
