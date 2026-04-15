import { useState, useEffect } from 'react';

const STEPS = [
  { icon: '🧠', label: 'Understanding intent…' },
  { icon: '⚙️', label: 'Generating SQL…' },
  { icon: '🔍', label: 'Querying data…' },
  { icon: '📊', label: 'Analyzing results…' },
  { icon: '💡', label: 'Generating insights…' },
];

export default function LoadingState() {
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    const iv = setInterval(() => {
      setActiveStep(s => Math.min(s + 1, STEPS.length - 1));
    }, 900);
    return () => clearInterval(iv);
  }, []);

  return (
    <div className="loading-state">
      <div className="loading-pipeline">
        {STEPS.map((s, i) => (
          <div key={i} className={`pipeline-step ${i === activeStep ? 'active' : ''} ${i < activeStep ? 'done' : ''}`}>
            <div className="pipeline-icon">{i < activeStep ? '✓' : s.icon}</div>
            <div className="pipeline-label">{s.label}</div>
            {i < STEPS.length - 1 && <div className="pipeline-connector" />}
          </div>
        ))}
      </div>
      <div className="loading-dots">
        <span /><span /><span />
      </div>
    </div>
  );
}
