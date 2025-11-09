// frontend/src/components/PerformanceTrend.jsx
import React, { useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "";

function toDate(ts) { try { return new Date(ts); } catch { return new Date(); } }

function Line({ points, color, x, y, width, height }) {
  if (!points || points.length < 2) return null;
  const xs = points.map(p => x(toDate(p.ts)));
  const ys = points.map(p => y(p.v));
  const d = xs.map((xi, i) => `${i ? "L" : "M"} ${xi.toFixed(2)} ${ys[i].toFixed(2)}`).join(" ");
  return <path d={d} fill="none" stroke={color} strokeWidth="2" vectorEffect="non-scaling-stroke" />;
}

function Dots({ points, color, x, y }) {
  if (!points) return null;
  return points.map((p, i) => (
    <circle key={i} cx={x(toDate(p.ts))} cy={y(p.v)} r="2.5" fill={color} />
  ));
}

export default function PerformanceTrend({ title = "Performance trend" }) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/trends/performance`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const j = await res.json();
        if (alive) setData(j);
      } catch (e) {
        if (alive) setErr(e.message || "Failed to load trend");
      }
    })();
    return () => { alive = false; };
  }, []);

  const series = useMemo(() => {
    if (!data?.points?.length) return { elite: [], coherence: [], domain: [0, 1] };

    const elite = data.points
      .filter(p => p.elite != null)
      .map(p => ({ ts: p.ts, v: Number(p.elite) }));

    const coh = data.points
      .filter(p => p.coherence != null)
      .map(p => ({ ts: p.ts, v: Number(p.coherence) }));

    const allV = [...elite, ...coh].map(p => p.v);
    const vmin = Math.min(...allV);
    const vmax = Math.max(...allV);
    return {
      elite, coherence: coh, domain: [vmin, vmax]
    };
  }, [data]);

  // chart dims
  const W = 560, H = 220, PAD = 28;
  const dates = useMemo(() => {
    const pts = data?.points || [];
    return pts.map(p => toDate(p.ts));
  }, [data]);

  const minX = dates.length ? Math.min(...dates) : Date.now() - 7 * 86400000;
  const maxX = dates.length ? Math.max(...dates) : Date.now();

  const minY = isFinite(series.domain[0]) ? series.domain[0] : 0;
  const maxY = isFinite(series.domain[1]) ? series.domain[1] : 1;

  const x = (d) => {
    const t = +d;
    return PAD + (W - PAD * 2) * ((t - minX) / (maxX - minX || 1));
  };
  const y = (v) => {
    return H - PAD - (H - PAD * 2) * ((v - minY) / (maxY - minY || 1));
  };

  return (
    <div>
      <h3 className="v2-title">{title}</h3>

      {err ? (
        <div className="hint" style={{ color: "#ef4444" }}>{err}</div>
      ) : !data ? (
        <div className="hint">Loading…</div>
      ) : !data.points?.length ? (
        <div className="hint">No trend data yet.</div>
      ) : (
        <div style={{ width: "100%", overflow: "hidden" }}>
          <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="220" role="img" aria-label="Performance trend chart">
            {/* axes */}
            <line x1={PAD} y1={H-PAD} x2={W-PAD} y2={H-PAD} stroke="rgba(100,116,139,.5)" />
            <line x1={PAD} y1={PAD} x2={PAD} y2={H-PAD} stroke="rgba(100,116,139,.5)" />

            {/* series */}
            <Line points={series.elite} color="#2563eb" x={x} y={y} width={W} height={H} />
            <Dots points={series.elite} color="#2563eb" x={x} y={y} />

            <Line points={series.coherence} color="#10b981" x={x} y={y} width={W} height={H} />
            <Dots points={series.coherence} color="#10b981" x={x} y={y} />

            {/* labels */}
            <text x={W-PAD} y={PAD} textAnchor="end" fontSize="11" fill="#64748b">
              elite: {data?.elite?.last != null ? data.elite.last.toFixed(2) : "—"}
              {"  "}coh: {data?.coherence?.last != null ? data.coherence.last.toFixed(2) : "—"}
            </text>
          </svg>

          <div className="hint" style={{ marginTop: 6 }}>
            <span style={{ color: "#2563eb", fontWeight: 700 }}>■</span> Landing/elite &nbsp; &nbsp;
            <span style={{ color: "#10b981", fontWeight: 700 }}>■</span> Coherence
          </div>
        </div>
      )}
    </div>
  );
}
