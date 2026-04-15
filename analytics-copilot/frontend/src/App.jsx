import { useState, useEffect, useRef } from 'react';
import SearchBar from './components/SearchBar.jsx';
import InsightCard from './components/InsightCard.jsx';
import LoadingState from './components/LoadingState.jsx';
import HistorySidebar from './components/HistorySidebar.jsx';
import { runQuery, fetchSuggestions, checkHealth } from './utils/api.js';
import { useSession } from './hooks/useSession.js';

export default function App() {
  const sessionId = useSession();
  const [result, setResult] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [dbStatus, setDbStatus] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const resultRef = useRef(null);

  useEffect(() => {
    fetchSuggestions().then(d => setSuggestions(d.suggestions || [])).catch(() => {});
    checkHealth().then(d => setDbStatus(d)).catch(() => setDbStatus({ status: 'error' }));
  }, []);

  const handleQuery = async (question, showReasoning) => {
    setCurrentQuestion(question);
    setIsLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await runQuery(question, sessionId, showReasoning);
      setResult(data);
      setHistoryRefresh(r => r + 1);
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
    } catch (e) {
      setError(e.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleHistorySelect = (question) => {
    setSidebarOpen(false);
    handleQuery(question, false);
  };

  return (
    <div className="app">
      {/* Background grid */}
      <div className="bg-grid" />

      {/* Header */}
      <header className="app-header">
        <div className="header-left">
          <div className="logo">
            <span className="logo-icon">◈</span>
            <span className="logo-text">Analytics <em>Copilot</em></span>
          </div>
          {dbStatus && (
            <div className={`db-status ${dbStatus.status === 'ok' ? 'ok' : 'err'}`}>
              <span className="status-dot" />
              {dbStatus.status === 'ok' ? dbStatus.database : 'DB offline'}
            </div>
          )}
        </div>
        <div className="header-right">
          <button
            className="history-btn"
            onClick={() => setSidebarOpen(o => !o)}
            title="Query history"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 8v4l3 3" /><circle cx="12" cy="12" r="9" />
            </svg>
            History
          </button>
        </div>
      </header>

      {/* Sidebar */}
      {sidebarOpen && (
        <>
          <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />
          <HistorySidebar
            sessionId={sessionId}
            onSelect={handleHistorySelect}
            triggerRefresh={historyRefresh}
          />
        </>
      )}

      {/* Hero section */}
      <main className="main-content">
        <div className={`hero ${result || isLoading ? 'hero-compact' : ''}`}>
          {!result && !isLoading && (
            <>
              <div className="hero-eyebrow">AI-Powered Business Intelligence</div>
              <h1 className="hero-title">
                Ask anything about<br />your <span className="hero-accent">sales data</span>
              </h1>
              <p className="hero-sub">
                Natural language → SQL → Insights → Actions. Powered by a 5-step agentic pipeline.
              </p>
            </>
          )}

          <div className="search-area">
            <SearchBar
              onSubmit={handleQuery}
              isLoading={isLoading}
              suggestions={suggestions}
            />
          </div>
        </div>

        {/* Loading */}
        {isLoading && <LoadingState />}

        {/* Error */}
        {error && !isLoading && (
          <div className="error-card">
            <div className="error-icon">⚠</div>
            <div className="error-text">
              <div className="error-title">Analysis failed</div>
              <div className="error-detail">{error}</div>
            </div>
          </div>
        )}

        {/* Results */}
        {result && !isLoading && (
          <div ref={resultRef} className="result-area">
            <InsightCard result={result} question={currentQuestion} />
          </div>
        )}

        {/* Empty state chips */}
        {!result && !isLoading && !error && suggestions.length > 0 && (
          <div className="example-chips">
            <div className="chips-label">Popular questions</div>
            <div className="chips-grid">
              {suggestions.slice(0, 6).map((s, i) => (
                <button key={i} className="chip" onClick={() => handleQuery(s, false)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
