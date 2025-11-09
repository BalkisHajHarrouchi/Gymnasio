import json
from datetime import datetime
from typing import List, Dict

def _parse_iso(ts: str):
    # tolerant ISO parse
    try:
        return datetime.fromisoformat(ts)
    except Exception:
        # fallback try common formats
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(ts, fmt)
            except Exception:
                pass
        # last resort: return current time
        return datetime.utcnow()

def load_elite_data(path: str) -> List[Dict]:
    """
    Returns list of {ts, value, id} sorted oldest -> newest.
    value uses performance_summary.landing_quality_score if present.
    """
    with open(path, "r", encoding="utf-8") as f:
        arr = json.load(f)

    rows = []
    for item in arr:
        ts = item.get("analysis_metadata", {}).get("timestamp") or item.get("analysis_timestamp")
        perf = item.get("performance_summary", {})
        val = perf.get("landing_quality_score")
        # fallback to stability_index if landing_quality_score missing
        if val is None:
            val = perf.get("stability_index")
        if ts is None:
            ts = item.get("analysis_timestamp")
        if ts is None:
            continue
        # normalize to string (keep same ISO)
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
        mc = item.get("movement_coherence_analysis", {})
        val = mc.get("overall_score")
        if ts is None:
            continue
        rows.append({"ts": ts, "value": float(val) if val is not None else None, "id": item.get("analysis_id")})
    rows.sort(key=lambda r: _parse_iso(r["ts"]))
    return rows
