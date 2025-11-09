// frontend/src/components/ShowcaseDashboard.jsx
import React, { useEffect } from "react";
import WeeklyProgress from "./WeeklyProgress";
import CalorieComparison from "./CalorieComparison";
import WorkoutSchedule from "./WorkoutSchedule";
import CoachFeedback from "./CoachFeedback";
import PerformanceTrend from "./PerformanceTrend";

const injectOnce = () => {
  if (document.getElementById("showcase-v2-css")) return;
  const css = `
  /* Namespaced compact layout */
  .v2show { --gap:12px; --pad:12px; --radius:12px; --title:15px; --text:#0f172a; --line:rgba(15,23,42,.08); }
  .v2show .v2-grid{ display:grid; grid-template-columns:repeat(12,1fr); gap:var(--gap); margin-top:10px; }
  .v2show .v2-col-12{grid-column:span 12}
  .v2show .v2-col-8{grid-column:span 8}
  .v2show .v2-col-6{grid-column:span 6}
  .v2show .v2-col-4{grid-column:span 4}
  .v2show .v2-col-3{grid-column:span 3}

  @media (max-width:1100px){
    .v2show .v2-col-8,.v2show .v2-col-6{grid-column:span 12}
    .v2show .v2-col-4,.v2show .v2-col-3{grid-column:span 6}
  }
  @media (max-width:820px){
    .v2show .v2-col-4,.v2show .v2-col-3{grid-column:span 12}
  }

  .v2show .v2-card{
    background:#fff;border:1px solid var(--line);border-radius:var(--radius);
    padding:var(--pad);box-shadow:0 6px 16px rgba(15,23,42,.06);min-height:0
  }
  .v2show .v2-title{margin:0 0 6px;font-size:var(--title);font-weight:800;letter-spacing:.02em;color:var(--text)}
  .v2show .v2-card .hint{font-size:12px}
  .v2show .v2-card canvas{height:220px !important; max-height:220px !important}
  .v2show .v2-schedule .schedule-item{padding:8px 10px;border-radius:10px}
  .v2show .v2-schedule .schedule-time{font-size:12px}
  .v2show .v2-schedule .dc-item-title{font-weight:800;letter-spacing:.02em;font-size:13px}
  .v2show .v2-schedule .schedule-type{padding:5px 8px;font-size:12px}
  `;
  const style = document.createElement("style");
  style.id = "showcase-v2-css";
  style.textContent = css;
  document.head.appendChild(style);
};

export default function ShowcaseDashboard() {
  useEffect(injectOnce, []);

  // demo placeholders (page stays pretty even if backend is empty)
  const weeklyData = { caloriesData: [320, 450, 510, 480, 690, 0, 0], targetData: [400, 400, 400, 400, 400, 400, 400] };
  const calorieData = { consumed: 2450, total: 3200 };
  const scheduleData = [
    { time: "Today, 6:00 PM", name: "Upper Body Strength", type: "Strength" },
    { time: "Wed, 7:00 PM", name: "Interval Running", type: "Cardio" },
    { time: "Fri, 6:30 PM", name: "Full Body HIIT", type: "HIIT" },
    { time: "Sun, 9:00 AM", name: "Yoga & Stretching", type: "Yoga" },
  ];
  const coachFeedback = {
    message:
      "Excellent depth on your squats today! Your form has improved significantly. Keep a tight core during push-ups.",
    strength: "Squat Form: 92%",
    improvement: "Push-up Stability: 78%",
  };

  return (
    <div className="v2show" style={{ padding: 12 }}>
      <div className="v2-grid">
        <section className="v2-col-8">
          <div className="v2-card">
            <h3 className="v2-title">Weekly progress</h3>
            <WeeklyProgress data={weeklyData} />
          </div>
        </section>

        <section className="v2-col-4">
          <div className="v2-card">
            <h3 className="v2-title">Calorie comparison</h3>
            <CalorieComparison data={calorieData} />
          </div>
        </section>

        {/* NEW: Performance trend pulling from /api/trends/performance */}
        <section className="v2-col-12">
          <div className="v2-card">
            <PerformanceTrend title="Performance trend" />
          </div>
        </section>

        <section className="v2-col-6">
          <WorkoutSchedule schedule={scheduleData} compact className="v2-schedule" />
        </section>

        <section className="v2-col-6">
          <div className="v2-card">
            <h3 className="v2-title">Coach feedback</h3>
            <CoachFeedback feedback={coachFeedback} />
          </div>
        </section>
      </div>
    </div>
  );
}
