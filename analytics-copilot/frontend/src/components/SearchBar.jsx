import { useState, useEffect, useRef } from 'react';

const PLACEHOLDER_QUESTIONS = [
  'What are our top 5 products by revenue this year?',
  'Compare revenue across regions for 2024',
  'Show month-over-month revenue trend for 2024',
  'Which sales rep generated the most profit last quarter?',
  'Find products with declining revenue in 2024',
];

export default function SearchBar({ onSubmit, isLoading, suggestions }) {
  const [query, setQuery] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [placeholderIdx, setPlaceholderIdx] = useState(0);
  const [showReasoning, setShowReasoning] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    const iv = setInterval(() => {
      setPlaceholderIdx(i => (i + 1) % PLACEHOLDER_QUESTIONS.length);
    }, 3500);
    return () => clearInterval(iv);
  }, []);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!query.trim() || isLoading) return;
    onSubmit(query.trim(), showReasoning);
    setShowSuggestions(false);
  };

  const handleSuggestion = (s) => {
    setQuery(s);
    setShowSuggestions(false);
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  return (
    <div className="search-wrapper">
      <form onSubmit={handleSubmit} className="search-form">
        <div className="search-bar">
          <span className="search-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" /><path d="m21 21-4.35-4.35" />
            </svg>
          </span>

          <input
            ref={inputRef}
            className="search-input"
            type="text"
            value={query}
            onChange={e => { setQuery(e.target.value); setShowSuggestions(e.target.value.length === 0); }}
            onFocus={() => query.length === 0 && setShowSuggestions(true)}
            onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
            placeholder={PLACEHOLDER_QUESTIONS[placeholderIdx]}
            disabled={isLoading}
            autoComplete="off"
          />

          {query && (
            <button type="button" className="clear-btn" onClick={() => { setQuery(''); inputRef.current?.focus(); }}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M18 6 6 18M6 6l12 12" />
              </svg>
            </button>
          )}

          <button type="submit" className="submit-btn" disabled={!query.trim() || isLoading}>
            {isLoading ? <span className="spinner" /> : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
            )}
          </button>
        </div>

        <div className="search-options">
          <label className="reasoning-toggle">
            <input
              type="checkbox"
              checked={showReasoning}
              onChange={e => setShowReasoning(e.target.checked)}
            />
            <span>Show reasoning steps</span>
          </label>
        </div>
      </form>

      {showSuggestions && suggestions?.length > 0 && (
        <div className="suggestions-dropdown">
          <div className="suggestions-label">Try asking</div>
          {suggestions.map((s, i) => (
            <button key={i} className="suggestion-item" onMouseDown={() => handleSuggestion(s)}>
              <span className="suggestion-arrow">→</span>
              {s}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
