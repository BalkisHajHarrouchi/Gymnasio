# backend/utils/perf_trend.py
import json
from datetime import datetime
from typing import List, Dict, Optional

def _parse_iso(ts: str):
    try:
        return datetime.fromisoformat(ts)
    except Exception:
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(ts, fmt)
            except Exception:
                pass
        return datetime.utcnow()

def load_elite_data(path: str) -> List[Dict]:
    """
    Returns list of {ts, value, id} sorted oldest -> newest.
    value uses performance_summary.landing_quality_score if present,
    otherwise stability_index.
    """
    with open(path, "r", encoding="utf-8") as f:
        arr = json.load(f)

    rows = []
    for item in arr:
        ts = item.get("analysis_metadata", {}).get("timestamp") or item.get("analysis_timestamp")
        perf = item.get("performance_summary", {}) or {}
        val = perf.get("landing_quality_score")
        if val is None:
            val = perf.get("stability_index")
        if ts is None:
            ts = item.get("analysis_timestamp")
        if ts is None:
            continue
        rows.append({"ts": ts, "value": float(val) if val is not None else None, "id": item.get("analysis_id")})
    rows.sort(key=lambda r: _parse_iso(r["ts"]))
    return rows

def load_movement_data(path: str) -> List[Dict]:
    """
    Returns list of {ts, value, id} sorted oldest -> newest.
    value uses movement_coherence_analysis.overall_score.
    """
    with open(path, "r", encoding="utf-8") as f:
        arr = json.load(f)

    rows = []
    for item in arr:
        ts = item.get("analysis_timestamp") or item.get("analysis_metadata", {}).get("timestamp")
        mc = item.get("movement_coherence_analysis", {}) or {}
        val = mc.get("overall_score")
        if ts is None:
            continue
        rows.append({"ts": ts, "value": float(val) if val is not None else None, "id": item.get("analysis_id")})
    rows.sort(key=lambda r: _parse_iso(r["ts"]))
    return rows

def combine_series(elite: List[Dict], movement: List[Dict]) -> List[Dict]:
    """
    Outer-join by timestamp string; returns sorted list of:
      { ts, elite: Optional[float], coherence: Optional[float] }
    """
    by_ts = {}
    for r in elite:
        by_ts.setdefault(r["ts"], {})["elite"] = r["value"]
    for r in movement:
        by_ts.setdefault(r["ts"], {})["coherence"] = r["value"]

    points = [{"ts": ts, "elite": v.get("elite"), "coherence": v.get("coherence")} for ts, v in by_ts.items()]
    points.sort(key=lambda p: _parse_iso(p["ts"]))
    return points
