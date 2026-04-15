import { useState } from 'react';

const STATUS_ICON = {
  success: { icon: '✓', cls: 'step-success' },
  warning: { icon: '⚠', cls: 'step-warning' },
  error:   { icon: '✕', cls: 'step-error' },
  fallback:{ icon: '↩', cls: 'step-warning' },
};

export default function ReasoningSteps({ steps }) {
  const [open, setOpen] = useState(false);
  if (!steps?.length) return null;

  return (
    <div className="reasoning-section">
      <button className="reasoning-toggle-btn" onClick={() => setOpen(o => !o)}>
        <span className="reasoning-icon">⚙</span>
        Agent Reasoning Steps ({steps.length})
        <span className="chevron">{open ? '▲' : '▼'}</span>
      </button>
      {open && (
        <div className="reasoning-steps">
          {steps.map((s, i) => {
            const { icon, cls } = STATUS_ICON[s.status] || STATUS_ICON.success;
            return (
              <div key={i} className={`reasoning-step ${cls}`}>
                <div className="step-header">
                  <span className="step-icon">{icon}</span>
                  <span className="step-num">Step {s.step}</span>
                  <span className="step-name">{s.name}</span>
                </div>
                <div className="step-desc">{s.description}</div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
