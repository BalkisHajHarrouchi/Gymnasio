// frontend/src/components/WorkoutSchedule.jsx
import React from "react";

export default function WorkoutSchedule({ schedule = [] }) {
  // schedule: [{ day:'Mon', time:'18:00', type:'Cardio', duration:30 }, ...]
  return (
    <div className="dc-card workout-schedule">
      <div className="dc-header">
        <h3 className="dc-title">This week’s schedule</h3>
      </div>

      {!schedule.length ? (
        <div className="dim">No scheduled sessions.</div>
      ) : (
        <div style={{ display:"grid", gap:8 }}>
          {schedule.map((s, i) => (
            <div key={i} className="schedule-item" style={{ border:"1px solid var(--line)", background:"#fff", borderRadius:10, padding:"10px 12px" }}>
              <div className="row">
                <div className="dc-item-title">{s.day} • {s.type}</div>
                <div className="schedule-time">{s.time}</div>
              </div>
              <div className="chips mt-8">
                <span className="pill schedule-type">{s.type}</span>
                <span className="chip">{s.duration} min</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
