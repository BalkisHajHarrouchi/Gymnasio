// frontend/src/components/CoachFeedback.jsx
import React from "react";

export default function CoachFeedback({ notes = [] }) {
  // notes: [{ title:'Squat depth', level:'warn'|'ok'|'danger', text:'...' }]
  return (
    <div className="dc-card">
      <div className="dc-header">
        <h3 className="dc-title">Coach feedback</h3>
      </div>

      {!notes.length ? (
        <div className="dim">No feedback yet. Run a session to see insights.</div>
      ) : (
        <div style={{ display:"grid", gap:10 }}>
          {notes.map((n, i) => {
            const color =
              n.level === "danger" ? "var(--danger)" :
              n.level === "warn" ? "var(--warn)" : "var(--ok)";
            const bg =
              n.level === "danger" ? "rgba(239,68,68,.06)" :
              n.level === "warn" ? "rgba(245,158,11,.08)" :
              "rgba(16,185,129,.08)";
            return (
              <div key={i} className="kv" style={{ borderColor:"var(--line)", background:bg }}>
                <div style={{ fontWeight:800, letterSpacing:".02em" }}>
                  <span style={{ color, marginRight:8 }}>●</span>{n.title}
                </div>
                <div className="dim" style={{ textAlign:"right" }}>{n.text}</div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
