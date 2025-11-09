// frontend/src/components/PerformanceChart.jsx
import React, { useEffect, useRef } from "react";

export default function PerformanceChart({ series = [] }) {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const w = (canvas.width = canvas.clientWidth);
    const h = (canvas.height = 220);

    ctx.clearRect(0, 0, w, h);

    if (!series.length) {
      ctx.fillStyle = "#64748b";
      ctx.font = "14px ui-sans-serif";
      ctx.fillText("No data yet", 12, 24);
      return;
    }

    const max = Math.max(...series);
    const min = Math.min(...series);
    const pad = 12;
    const n = series.length;

    const x = (i) => pad + (i * (w - pad * 2)) / Math.max(1, n - 1);
    const y = (v) => h - pad - ((v - min) / Math.max(1, max - min)) * (h - pad * 2);

    // Axis baseline
    ctx.strokeStyle = "#e6eef7";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(pad, h - pad);
    ctx.lineTo(w - pad, h - pad);
    ctx.stroke();

    // Line
    ctx.strokeStyle = "#3b82f6";
    ctx.lineWidth = 2;
    ctx.beginPath();
    series.forEach((v, i) => {
      const xx = x(i), yy = y(v);
      if (i === 0) ctx.moveTo(xx, yy);
      else ctx.lineTo(xx, yy);
    });
    ctx.stroke();

    // Fill
    const grad = ctx.createLinearGradient(0, pad, 0, h - pad);
    grad.addColorStop(0, "rgba(59,130,246,.28)");
    grad.addColorStop(1, "rgba(59,130,246,0)");
    ctx.fillStyle = grad;
    ctx.lineTo(w - pad, h - pad);
    ctx.lineTo(pad, h - pad);
    ctx.closePath();
    ctx.fill();
  }, [series]);

  return (
    <div className="dc-card">
      <div className="dc-header">
        <h3 className="dc-title">Performance trend</h3>
      </div>
      <canvas ref={ref} style={{ width: "100%", height: 220, display: "block" }} />
    </div>
  );
}
