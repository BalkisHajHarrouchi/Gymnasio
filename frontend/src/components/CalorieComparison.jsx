// frontend/src/components/CalorieComparison.jsx
import React from "react";

export default function CalorieComparison({ consumed = 0, total = 0 }) {
  const pct = Math.min(100, Math.max(0, total ? Math.round((consumed / total) * 100) : 0));
  return (
    <div className="dc-card">
      <div className="dc-header">
        <h3 className="dc-title">Calorie comparison</h3>
      </div>

      <div className="mb-12">
        <div className="row">
          <span className="label">Consumed</span>
          <strong>{consumed}</strong>
        </div>
        <div className="row">
          <span className="label">Target</span>
          <strong>{total}</strong>
        </div>
      </div>

      <div style={{ background:"#dfe8f6", height:10, borderRadius:999 }}>
        <div
          style={{
            width: pct + "%",
            height: "100%",
            borderRadius: 999,
            background: "linear-gradient(90deg, var(--accent), #2563eb)"
          }}
        />
      </div>
      <div className="hint mt-8">{pct}% of daily target</div>
    </div>
  );
}
