import { useState, useEffect } from 'react';

export function useSession() {
  const [sessionId] = useState(() => {
    const stored = sessionStorage.getItem('copilot_session');
    if (stored) return stored;
    const id = `session_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    sessionStorage.setItem('copilot_session', id);
    return id;
  });
  return sessionId;
}
