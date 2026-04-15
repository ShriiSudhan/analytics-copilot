const API_BASE = '/api';

export async function runQuery(question, sessionId, showReasoning = false) {
  const res = await fetch(`${API_BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      session_id: sessionId,
      show_reasoning: showReasoning,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Query failed');
  }
  return res.json();
}

export async function fetchSuggestions() {
  const res = await fetch(`${API_BASE}/suggestions`);
  return res.json();
}

export async function fetchHistory(sessionId) {
  const res = await fetch(`${API_BASE}/history?session_id=${sessionId}`);
  return res.json();
}

export async function clearHistory(sessionId) {
  const res = await fetch(`${API_BASE}/history?session_id=${sessionId}`, { method: 'DELETE' });
  return res.json();
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return res.json();
}
