// frontend/src/components/WeeklyProgress.jsx
import React from "react";

export default function WeeklyProgress({ data }) {
  const { currentCalories = 0, workoutsCompleted = 0, achievementRate = 0 } = data || {};
  return (
    <div className="dc-card">
      <div className="dc-header">
        <h3 className="dc-title">Weekly progress</h3>
      </div>

      <div className="kpi-grid">
        <div className="mini-kpi">
          <div className="label">Calories</div>
          <div className="value">{currentCalories}</div>
        </div>
        <div className="mini-kpi">
          <div className="label">Workouts</div>
          <div className="value">{workoutsCompleted}/5</div>
        </div>
        <div className="mini-kpi">
          <div className="label">Achievement</div>
          <div className="value">{achievementRate}%</div>
        </div>
      </div>
    </div>
  );
}
