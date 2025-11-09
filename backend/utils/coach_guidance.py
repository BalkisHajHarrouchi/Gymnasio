# backend/utils/coach_guidance.py
import os, re, json, time, math, random, hashlib, datetime, html, sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from urllib.parse import urlparse, quote_plus

import requests

# ---------- Optional deps ----------
try:
    from groq import Groq
except Exception:
    Groq = None

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except Exception:
    build = None
    HttpError = Exception

try:
    from yt_dlp import YoutubeDL
except Exception:
    YoutubeDL = None

# Coqui TTS (best quality, optional)
try:
    from TTS.api import TTS as COQUI_TTS
    import soundfile as sf
    _COQUI_OK = True
except Exception:
    _COQUI_OK = False

# Edge-TTS (nice fallback, no API key)
try:
    import asyncio, edge_tts
except Exception:
    edge_tts, asyncio = None, None

# --- Windows asyncio policy fix to avoid "Event loop is closed" ---
if sys.platform == "win32" and asyncio is not None:
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

# ---------- Constants ----------
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

TRUSTED_DOMAINS = [
    "fig-gymnastics.com", "gymnastics.sport", "usagym.org",
    "british-gymnastics.org", "teamusa.org", "scienceofgymnastics.org",
    "ncbi.nlm.nih.gov", "youtube.com", "youtu.be"
]

DATA_DIR = Path(".").resolve()
CACHE_FILE = DATA_DIR / "search_cache.json"
RL_STORE   = DATA_DIR / "rl_prefs.json"

AUDIO_FILE_DEFAULT = DATA_DIR / "coach_advice.wav"
CACHE_TTL_HOURS = 6
HISTORY_WINDOW = 12
RECENT_VIDEO_PENALTY = 0.60
NOVEL_CHANNEL_BONUS = 0.12
EPSILON = 0.18
JITTER_RANGE = 0.03
RL_CAP = 40
RL_DECAY = 0.98

# Optional “seed” prior for good sources
SEED_DOMAINS: Dict[str, int] = {
    "fig-gymnastics.com": 10,
    "gymnastics.sport": 10,
    "usagym.org": 8,
}
SEED_CHANNELS: Dict[str, int] = {}

# ---------- Fault cues/keywords ----------
FAULT_CUES = {
    "trunk_lean_high": ["trunk angle on landing", "chest up on landing", "land tall"],
    "stability_sway_high": ["stick balance control", "reduce wobble", "hold 2 seconds"],
    "short_stick_high": ["kill rebound", "freeze landing 2 seconds", "stick technique"],
    "knee_valgus_med": ["knee tracking", "avoid valgus", "knees over toes"],
    "steps_2plus": ["reduce recovery steps", "no step on landing", "freeze and hold"],
    "general_landing_control": ["stick landing technique", "landing control gymnastics", "quiet feet"],
}
FAULT_KEYWORDS = {
    "trunk_lean_high": ["trunk","torso","posture","chest up","forward lean","upright"],
    "stability_sway_high": ["wobble","balance","sway","ankle","stability","hold 2","quiet feet"],
    "short_stick_high": ["stick","freeze","hold 2","rebound","kill rebound"],
    "knee_valgus_med": ["valgus","knees over toes","knee tracking","hip stability","tripod foot"],
    "steps_2plus": ["no step","reduce steps","recovery step","vertical impulse","momentum"],
    "general_landing_control": ["landing","stick","control","hold"],
}
# Coherence faults (movement quality)
FAULT_CUES.update({
    "coherence_torso_stability": ["torso stability landing","core balance","body alignment"],
    "coherence_flow_continuity": ["smooth transition","consistent rhythm","continuous flow"],
    "coherence_velocity_consistency": ["consistent approach speed","maintain rhythm","stable motion"],
})
FAULT_KEYWORDS.update({
    "coherence_torso_stability": ["torso","core","alignment","stability","balance"],
    "coherence_flow_continuity": ["flow","continuity","rhythm","smooth","transition"],
    "coherence_velocity_consistency": ["velocity","speed","approach","timing","rhythm"],
})

# Pedagogy fallbacks
PEDAGOGY_HINTS = {
    "trunk_lean_high": [
        "wall-facing squat landings (nose stays clear of wall)",
        "hollow-to-straight snap before contact",
        "video check: ear-shoulder-hip vertical at contact",
    ],
    "stability_sway_high": [
        "2–3s freeze with soft knee micro-bend",
        "single-leg stick then switch; eyes fixed",
        "tripod foot pressure (big toe, little toe, heel)",
    ],
    "short_stick_high": [
        "depth-drop to stick (low box) no arm swing",
        "silent landings challenge (no shoe squeak)",
        "freeze two seconds—arms still",
    ],
    "knee_valgus_med": [
        "mini-band above knees—push out on landing",
        "knees track over second toe, mirror feedback",
        "hip-hinge landings: sit back, then freeze",
    ],
    "steps_2plus": [
        "vertical reach on takeoff; freeze at shoulder height",
        "spot-and-freeze on coach clap",
        "no-step landing series",
    ],
    "general_landing_control": [
        "2-second freeze on every landing",
        "quiet feet, eyes fixed, arms still",
        "pick a wall target at eye height",
    ],
}

# ---------- Small cache ----------
def _cache_load() -> Dict:
    if not CACHE_FILE.exists(): return {}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def _cache_save(db: Dict):
    try:
        CACHE_FILE.write_text(json.dumps(db, indent=2), encoding="utf-8")
    except Exception:
        pass

def _cache_key(prefix: str, **kwargs) -> str:
    raw = prefix + "|" + json.dumps(kwargs, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()

def cache_get(prefix: str, **kwargs):
    db = _cache_load()
    key = _cache_key(prefix, **kwargs)
    hit = db.get(key)
    if not hit: return None
    try:
        ts = datetime.datetime.fromisoformat(hit["ts"])
    except Exception:
        return None
    if (datetime.datetime.utcnow() - ts).total_seconds() > CACHE_TTL_HOURS * 3600:
        return None
    return hit["data"]

def cache_put(prefix: str, data, **kwargs):
    db = _cache_load()
    key = _cache_key(prefix, **kwargs)
    db[key] = {"ts": datetime.datetime.utcnow().isoformat(), "data": data}
    _cache_save(db)

# ---------- Helpers ----------
def host_of(url: str) -> str:
    try: return urlparse(url).netloc.lower()
    except Exception: return ""

def is_trusted(url: str) -> bool:
    h = host_of(url)
    return any(dom in h for dom in TRUSTED_DOMAINS)

def gender_terms(gender: str) -> List[str]:
    g = (gender or "").upper()
    return ["men artistic gymnastics","male gymnast"] if g == "MAG" else ["women artistic gymnastics","female gymnast"]

def _strip_html(raw: str) -> str:
    if not raw: return ""
    txt = re.sub(r"(?is)<script.*?>.*?</script>", " ", raw)
    txt = re.sub(r"(?is)<style.*?>.*?</style>", " ", txt)
    txt = re.sub(r"(?is)<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt

def fetch_page_text(url: str, max_chars: int = 2000) -> str:
    try:
        r = requests.get(url, timeout=12, headers=UA)
        if r.status_code >= 400: return ""
        return _strip_html(r.text)[:max_chars]
    except Exception:
        return ""

# ---------- RL / preferences ----------
def ensure_bucket_shape(bucket: dict) -> dict:
    if not isinstance(bucket, dict): bucket = {}
    for k in ("domains","channels","keywords","history"):
        if k not in bucket or not isinstance(bucket[k], dict if k != "history" else dict):
            bucket[k] = {} if k != "history" else {"videos": [], "channels": []}
    # normalize types
    for grp in ("domains","channels","keywords"):
        store = bucket.get(grp, {})
        for kk, vv in list(store.items()):
            try:
                store[kk] = int(vv)
            except Exception:
                store[kk] = 0
    return bucket

def rl_load() -> Dict:
    if not RL_STORE.exists(): return {"version":1,"faults":{}}
    try:
        state = json.loads(RL_STORE.read_text(encoding="utf-8"))
    except Exception:
        return {"version":1,"faults":{}}
    faults = state.setdefault("faults",{})
    for f,b in list(faults.items()):
        faults[f] = ensure_bucket_shape(b or {})
    return state

def rl_save(state: Dict):
    RL_STORE.write_text(json.dumps(state, indent=2), encoding="utf-8")

def rl_bucket(state: Dict, fault: str) -> Dict:
    faults = state.setdefault("faults", {})
    bucket = ensure_bucket_shape(faults.get(fault, {}))
    # seed once
    if not bucket["domains"] and not bucket["channels"] and not bucket["keywords"]:
        for d,sc in SEED_DOMAINS.items(): bucket["domains"][d] = sc
        for c,sc in SEED_CHANNELS.items(): bucket["channels"][c] = sc
    faults[fault] = bucket
    return bucket

def rl_history(state: Dict, fault: str) -> Dict:
    b = rl_bucket(state, fault)
    h = b.get("history") or {"videos": [], "channels": []}
    b["history"] = h
    return h

def rl_mark_video_seen(state: Dict, fault: str, video_id: str, channel: str):
    h = rl_history(state, fault)
    if video_id:
        h["videos"] = [v for v in h["videos"] if v != video_id]
        h["videos"].insert(0, video_id)
        h["videos"] = h["videos"][:HISTORY_WINDOW]
    if channel:
        h["channels"] = [c for c in h["channels"] if c != channel]
        h["channels"].insert(0, channel)
        h["channels"] = h["channels"][:HISTORY_WINDOW]

def squash(x: int, scale: float = 20.0) -> float:
    return math.tanh((x or 0)/scale)

# ---------- JSON merge & fault picking ----------
def load_attempt(landing_path: Path, movement_path: Path) -> Tuple[Dict, Dict]:
    landing_data = json.loads(Path(landing_path).read_text(encoding="utf-8"))
    movement_data = json.loads(Path(movement_path).read_text(encoding="utf-8"))

    if isinstance(landing_data, list):
        landing_sample = landing_data[-1]
    elif isinstance(landing_data.get("sessions"), list):
        landing_sample = landing_data["sessions"][0]["attempts"][0]
    else:
        landing_sample = (landing_data.get("attempts") or [{}])[0]

    movement_sample = movement_data[-1] if isinstance(movement_data, list) else movement_data

    landing_scores = landing_sample.get("fault_analysis") or landing_sample.get("normalized_fault_scores", {})
    movement_scores = (movement_sample.get("movement_coherence_analysis", {}).get("component_breakdown", {}) or {})

    merged_scores = {}
    merged_scores.update(landing_scores)
    merged_scores.update({f"coherence_{k}": v for k, v in movement_scores.items()})

    return ({"video": landing_sample.get("video_file","unknown"),
             "scores": merged_scores,
             "landing": landing_sample,
             "movement": movement_sample},
            {"landing_raw": landing_data, "movement_raw": movement_data})

def rank_faults(scores: Dict[str, float]) -> List[Tuple[str, float]]:
    pairs: List[Tuple[str, float]] = []
    if scores.get("trunk_lean", 0) >= 0.60: pairs.append(("trunk_lean_high", scores["trunk_lean"]))
    if scores.get("stability_sway", 0) >= 0.60: pairs.append(("stability_sway_high", scores["stability_sway"]))
    if scores.get("short_stick", 0) >= 0.50: pairs.append(("short_stick_high", scores["short_stick"]))
    if scores.get("valgus", 0) >= 0.40: pairs.append(("knee_valgus_med", scores["valgus"]))
    if scores.get("steps", 0) >= 0.20: pairs.append(("steps_2plus", scores["steps"]))
    if scores.get("coherence_torso_stability", 1.0) < 0.7:
        pairs.append(("coherence_torso_stability", 1 - scores["coherence_torso_stability"]))
    if scores.get("coherence_flow_continuity", 1.0) < 0.7:
        pairs.append(("coherence_flow_continuity", 1 - scores["coherence_flow_continuity"]))
    if scores.get("coherence_velocity_consistency", 1.0) < 0.7:
        pairs.append(("coherence_velocity_consistency", 1 - scores["coherence_velocity_consistency"]))
    if not pairs:
        pairs.append(("general_landing_control", 0.0))
    return sorted(pairs, key=lambda x: x[1], reverse=True)

# ---------- Web search (DuckDuckGo HTML) ----------
def ddg_html_search(query: str, max_results: int=6, dry_run: bool=False) -> List[Dict]:
    ck = cache_get("ddg", q=query, n=max_results)
    if ck is not None: return ck
    if dry_run: return []

    endpoints = [
        f"https://duckduckgo.com/html/?q={quote_plus(query)}",
        f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}",
    ]
    html_text = ""
    for url in endpoints:
        try:
            r = requests.get(url, timeout=15, headers=UA)
            if r.status_code in (403,429):
                time.sleep(1.0)
                r = requests.get(url, timeout=15, headers=UA)
            r.raise_for_status()
            html_text = r.text
            if html_text: break
        except Exception:
            continue
    if not html_text: return []

    items = []
    for m in re.finditer(r'<a.*?class="result__a".*?href="(.*?)".*?>(.*?)</a>', html_text, flags=re.I|re.S):
        link = html.unescape(m.group(1))
        title = re.sub("<.*?>","", html.unescape(m.group(2))).strip()
        if link and title:
            items.append({"title": title, "url": link, "content": "", "engine": "ddg"})
            if len(items) >= max_results:
                break
    cache_put("ddg", items, q=query, n=max_results)
    return items

def build_web_queries(primary_fault: str, gender: str, apparatus: str, skill: str, phase: str) -> List[str]:
    subs = FAULT_CUES.get(primary_fault, FAULT_CUES["general_landing_control"])[:3]
    g_terms = gender_terms(gender)
    qs = []
    for g in g_terms:
        for s in subs:
            qs.append(f"{g} {apparatus} {skill} {phase} {s} tutorial slow motion analysis")
    qs.append(f"gymnastics {phase} {subs[0]} tutorial slow motion analysis")
    return qs

def rank_web(primary_fault: str, items: List[Dict], rl_state: Dict, verbose: bool=False) -> List[Dict]:
    kws = FAULT_KEYWORDS.get(primary_fault, [])
    bucket = rl_bucket(rl_state, primary_fault)
    for it in items:
        text = f"{it.get('title','')} {it.get('content','')}".lower()
        h = host_of(it.get("url",""))
        score = 0.0
        if is_trusted(it.get("url","")): score += 1.5
        for kw in kws:
            if kw in text: score += 0.35
        if "tutorial" in text or "coach" in text or "analysis" in text: score += 0.45
        if "slow" in text or "frame by frame" in text: score += 0.25
        dom_bonus = squash(bucket["domains"].get(h,0)) * 0.6
        kw_bonus = 0.0
        hit = 0
        for kw in kws:
            if kw in text:
                kw_bonus += squash(bucket["keywords"].get(kw,0)) * 0.25
                hit += 1
                if hit >= 3: break
        it["_score"] = score + dom_bonus + kw_bonus
        it["_host"] = h
        if verbose: it["_dbg"] = {"base": score, "dom_bonus": dom_bonus, "kw_bonus": kw_bonus}
    items.sort(key=lambda x: x["_score"], reverse=True)
    return items

# ---------- YouTube ----------
def yt_api_search(api_key: Optional[str], q: str, max_results: int = 5) -> List[Dict]:
    if not api_key or build is None: return []
    ck = cache_get("ytapi", q=q, n=max_results)
    if ck is not None: return ck
    yt = build("youtube","v3",developerKey=api_key)
    res = yt.search().list(
        part="snippet", q=q, type="video", maxResults=max_results,
        order="relevance", videoEmbeddable="true", safeSearch="none"
    ).execute()
    out = []
    for it in res.get("items", []):
        out.append({
            "id": it["id"]["videoId"],
            "title": it["snippet"]["title"],
            "channel": it["snippet"]["channelTitle"],
            "url": f"https://www.youtube.com/watch?v={it['id']['videoId']}",
            "desc": it["snippet"].get("description",""),
            "duration": None,
        })
    cache_put("ytapi", out, q=q, n=max_results)
    return out

def yt_scrape_search(q: str, max_results: int = 5) -> List[Dict]:
    if YoutubeDL is None: return []
    ck = cache_get("ytdlp", q=q, n=max_results)
    if ck is not None: return ck
    ydl_opts = {
        "quiet": True, "skip_download": True, "extract_flat": True,
        "noplaylist": True, "default_search": "ytsearch", "playlistend": max_results,
        "force_ipv4": True,
    }
    out = []
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(q, download=False)
        entries = info.get("entries", []) if isinstance(info, dict) else []
        src = entries if entries else ([info] if isinstance(info, dict) else [])
        for e in src[:max_results]:
            if not isinstance(e, dict): continue
            url = e.get("url") or e.get("webpage_url") or ""
            if url and not url.startswith("http"):
                url = f"https://www.youtube.com/watch?v={e.get('id','')}"
            out.append({
                "id": e.get("id",""), "title": e.get("title",""),
                "channel": e.get("uploader","") or e.get("channel",""),
                "url": url, "desc": e.get("description","") or "", "duration": e.get("duration"),
            })
    out = [v for v in out if v.get("url","").startswith("http")]
    cache_put("ytdlp", out, q=q, n=max_results)
    return out

def build_youtube_queries(primary_fault: str, gender: str, apparatus: str, skill: str, phase: str) -> List[str]:
    subs = FAULT_CUES.get(primary_fault, FAULT_CUES["general_landing_control"])[:2]
    g_terms = gender_terms(gender)
    qs = []
    for g in g_terms:
        for s in subs:
            qs.append(f'{g} {apparatus} {skill} {phase} {s} tutorial analysis slow motion')
    qs.append(f'gymnastics {phase} {subs[0]} tutorial analysis slow motion')
    return qs

def score_youtube(primary_fault: str, v: Dict, gender: str, apparatus: str, skill: str, rl_state: Dict) -> float:
    title = (v.get('title',"") or "").lower()
    text  = f"{title} {(v.get('desc','') or '').lower()}"
    score = 0.0
    if "landing" in title:  score += 0.20
    if "analysis" in title: score += 0.10
    if "slow" in title or "slow-mo" in title: score += 0.08
    if "landing" in text: score += 0.40
    if "stick"   in text: score += 0.10
    if "analysis" in text or "tutorial" in text: score += 0.20
    for term in ["slow motion","slow-mo","frame by frame","animated","comparison","example"]:
        if term in text: score += 0.06
    if apparatus and apparatus.lower() in text: score += 0.08
    if skill:
        s = skill.lower()
        if s in text or s.replace(" ","") in text or s.replace(" ","-") in text:
            score += 0.08
        elif "twist" in s and "twist" in text:
            score += 0.04
    for kw in FAULT_KEYWORDS.get(primary_fault, []):
        if kw in text: score += 0.06
    bucket = rl_bucket(rl_load(), primary_fault)  # read-only
    ch = (v.get("channel","") or "").strip()
    if ch: score += squash(bucket["channels"].get(ch, 0)) * 0.6
    hits = 0
    for kw in FAULT_KEYWORDS.get(primary_fault, []):
        if kw in text:
            score += squash(bucket["keywords"].get(kw, 0)) * 0.25
            hits += 1
            if hits >= 3: break
    return score

def maybe_explore(sorted_list: List[Dict]) -> Optional[Dict]:
    if not sorted_list: return None
    if len(sorted_list) < 2: return sorted_list[0]
    return sorted_list[1] if random.random() < EPSILON else sorted_list[0]

def best_youtube_video(primary_fault: str, gender: str, apparatus: str, skill: str, phase: str,
                       yt_key: Optional[str], total_cap: int, verbose: bool=False) -> Optional[Dict]:
    queries = build_youtube_queries(primary_fault, gender, apparatus, skill, phase)
    candidates: List[Dict] = []
    seen = set()
    for q in queries:
        remaining = max(0, total_cap - len(candidates))
        if remaining == 0: break
        res = []
        try:
            res = yt_api_search(yt_key, q, max_results=min(5, remaining)) if yt_key else []
        except Exception:
            res = []
        if not res:
            try:
                res = yt_scrape_search(q + " example", max_results=min(5, remaining))
            except Exception:
                res = []
        for v in res:
            u = v.get("url")
            if not u or u in seen or not u.startswith("http"): continue
            seen.add(u); candidates.append(v)
            if len(candidates) >= total_cap: break
    if not candidates: return None

    state = rl_load()
    hist = state.get("faults", {}).get(primary_fault, {}).get("history", {"videos":[],"channels":[]})
    recent_videos = set(hist.get("videos", []))
    recent_channels = set(hist.get("channels", []))

    for v in candidates:
        base = score_youtube(primary_fault, v, gender, apparatus, skill, state)
        vid = (v.get("id") or v.get("url") or "").strip()
        ch  = (v.get("channel") or "").strip()
        if vid and vid in recent_videos: base -= RECENT_VIDEO_PENALTY
        if ch and ch not in recent_channels: base += NOVEL_CHANNEL_BONUS
        base += random.uniform(-JITTER_RANGE, JITTER_RANGE)
        v["_score"] = base

    candidates.sort(key=lambda x: x.get("_score", 0.0), reverse=True)

    for v in candidates:
        vv = (v.get("id") or v.get("url") or "").strip()
        if vv and vv not in recent_videos:
            return v
    return maybe_explore(candidates)

# ---------- Tip distillation ----------
def top3_actionable_from_web(primary_fault: str, ranked_pages: List[Dict], groq_key: Optional[str]) -> List[str]:
    chosen = []
    for r in ranked_pages:
        if is_trusted(r.get("url","")):
            chosen.append(r)
    if len(chosen) < 3:
        for r in ranked_pages:
            if r not in chosen:
                chosen.append(r)
            if len(chosen) >= 4: break

    texts = []
    for r in chosen[:4]:
        body = fetch_page_text(r.get("url",""))
        if not body:
            body = _strip_html((r.get("content") or "")[:600])
        if body:
            texts.append(body)

    if not (groq_key and Groq is not None and texts):
        base = PEDAGOGY_HINTS.get(primary_fault, PEDAGOGY_HINTS["general_landing_control"])[:3]
        return [re.sub(r"\.$","", t).strip().capitalize() for t in base][:3]

    client = Groq(api_key=groq_key)
    corpus = "\n\n".join([t[:800] for t in texts])[:2400]
    system = ("You are an elite gymnastics coach. Extract ONLY 3 concrete, specific, safe coaching tips "
              "that directly correct the given LANDING fault. Each tip ≤ 12 words, imperative voice.")
    prompt = f"Fault: {primary_fault}\n\nSource notes:\n{corpus}\n\nReturn bullets:\n- tip 1\n- tip 2\n- tip 3"

    try:
        resp = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL","llama-3.3-70b-versatile"),
            messages=[{"role":"system","content":system},{"role":"user","content":prompt}],
            temperature=0.3,
        )
        text = resp.choices[0].message.content.strip()
        tips = []
        for line in text.splitlines():
            line = line.strip(" •-*→").strip()
            if not line: continue
            tips.append(line[:90])
            if len(tips) == 3: break
        if len(tips) < 3:
            base = PEDAGOGY_HINTS.get(primary_fault, PEDAGOGY_HINTS["general_landing_control"])[:3]
            for t in base:
                if len(tips) < 3:
                    tips.append(re.sub(r"\.$","", t).strip().capitalize()[:90])
        return tips[:3]
    except Exception:
        base = PEDAGOGY_HINTS.get(primary_fault, PEDAGOGY_HINTS["general_landing_control"])[:3]
        return [re.sub(r"\.$","", t).strip().capitalize() for t in base][:3]

def synthesize_advice(primary_fault: str, scores: Dict[str,float], groq_key: Optional[str], top3: List[str]) -> Dict:
    if not (groq_key and Groq is not None):
        return {
            "summary": "Fix the key landing fault with simple, precise actions.",
            "top3": top3[:3],
            "mindset": "One clean stick at a time."
        }
    client = Groq(api_key=groq_key)
    system = (
        "You are an experienced Olympic gymnastics coach. Reformulate the 3 tips into short, spoken guidance. "
        "Return STRICT JSON: {summary (<=16w), top3[<=12w each], mindset (<=12w)}"
    )
    prompt = json.dumps({"fault": primary_fault, "scores": scores, "tips": top3[:3]}, ensure_ascii=False)
    try:
        resp = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL","llama-3.3-70b-versatile"),
            messages=[{"role":"system","content":system},{"role":"user","content":prompt}],
            temperature=0.4,
            response_format={"type":"json_object"},
        )
        data = json.loads(resp.choices[0].message.content)
        data["top3"] = [str(x)[:90] for x in (data.get("top3") or [])][:3]
        data["summary"] = str(data.get("summary","")).strip()[:120]
        data["mindset"] = str(data.get("mindset","")).strip()[:60]
        while len(data["top3"]) < 3:
            data["top3"].append("Freeze two seconds—arms still")
        return data
    except Exception:
        return {
            "summary": "Land tall and trust your body to hold the finish.",
            "top3": top3[:3],
            "mindset": "Breathe and own the stick."
        }

# ---------- TTS ----------
def _chunk(text: str, max_len: int = 330) -> List[str]:
    text = re.sub(r'\s+',' ', (text or '').strip())
    parts, cur, count = [], [], 0
    for tok in text.split(' '):
        if count + len(tok) + 1 > max_len:
            parts.append(' '.join(cur)); cur, count = [tok], len(tok)+1
        else:
            cur.append(tok); count += len(tok)+1
    if cur: parts.append(' '.join(cur))
    return parts

def advice_to_speech_text(advice: Dict) -> str:
    s = (advice.get("summary") or "").strip()
    tips = [re.sub(r"\s+"," ", t).strip() for t in (advice.get("top3") or [])][:3]
    m = (advice.get("mindset") or "").strip()
    lines = []
    if s: lines.append(s + " ...")
    if tips: lines.append("• " + "; ".join(tips) + ".")
    if m: lines.append(m)
    text = " ".join(lines)
    text = re.sub(r'https?://\S+','', text)
    return text[:800]

def tts_save(text: str, wav_path: Path, gender_hint: str = "female") -> bool:
    # 1) Coqui
    if _COQUI_OK:
        try:
            tts = COQUI_TTS("tts_models/multilingual/multi-dataset/xtts_v2")
            chunks = _chunk(text, 330)
            import numpy as np
            wavs = []
            for c in chunks:
                wavs.append(tts.tts(text=c, language="en", speed=0.92))
            if wavs:
                audio_cat = np.concatenate(wavs, axis=0)
                sf.write(str(wav_path), audio_cat, tts.synthesizer.output_sample_rate)
                return True
        except Exception:
            pass
    # 2) Edge-TTS
    try:
        if edge_tts and asyncio:
            voice = "en-US-AriaNeural" if gender_hint.lower().startswith("f") else "en-US-GuyNeural"
            async def _run():
                communicate = edge_tts.Communicate(text, voice=voice, rate="-5%", volume="+0%")
                await communicate.save(str(wav_path))
            loop = asyncio.new_event_loop()
            try:
                asyncio.set_event_loop(loop)
                loop.run_until_complete(_run())
                if hasattr(loop, "shutdown_asyncgens"):
                    loop.run_until_complete(loop.shutdown_asyncgens())
            finally:
                loop.close()
                try: asyncio.set_event_loop(None)
                except Exception: pass
            return True
    except Exception:
        pass
    # 3) pyttsx3 fallback
    try:
        import pyttsx3
        eng = pyttsx3.init()
        eng.setProperty("rate", 165); eng.setProperty("volume", 1.0)
        eng.save_to_file(text, str(wav_path)); eng.runAndWait()
        return True
    except Exception:
        return False

# ---------- Public entry point ----------
def generate_guidance(
    landing_json_path: Path,
    movement_json_path: Path,
    gender: str = "WAG",
    apparatus: str = "floor",
    skill: str = "full twist",
    phase: str = "landing",
    yt_key: Optional[str] = None,
    groq_key: Optional[str] = None,
    total_videos: int = 8,
    speak: bool = True,
    audio_path: Optional[Path] = None,
    verbose: bool = False,
) -> Dict:
    """
    Returns a dict:
    {
      "primary_fault": "...",
      "sources": [ {title,url,_score,...} ],
      "youtube_best": {...} | null,
      "advice": {"summary","top3":[...],"mindset"},
      "audio_file": "path-or-empty"
    }
    """
    attempt, raw = load_attempt(landing_json_path, movement_json_path)
    scores = attempt.get("scores", {})
    if not scores:
        return {"error": "no_scores_found"}

    faults = rank_faults(scores)
    primary = faults[0][0]

    # Web ranking
    rl_state = rl_load()
    queries = build_web_queries(primary, gender, apparatus, skill, phase)
    hits: List[Dict] = []
    for q in queries[:2]:
        got = []
        try:
            got = ddg_html_search(q, max_results=8)
        except Exception:
            got = []
        hits.extend(got); time.sleep(0.2)
    # dedupe
    seen = set(); uniq = []
    for r in hits:
        u = r.get("url","")
        if u and u not in seen:
            seen.add(u); uniq.append(r)
    ranked_pages = rank_web(primary, uniq, rl_state, verbose=verbose)

    # Tips & advice
    top3 = top3_actionable_from_web(primary, ranked_pages, groq_key)
    advice = synthesize_advice(primary, scores, groq_key, top3)

    # YouTube
    yt_best = best_youtube_video(primary, gender, apparatus, skill, phase, yt_key, total_cap=max(1,total_videos), verbose=verbose)
    if yt_best:
        rl_mark_video_seen(rl_state, primary, yt_best.get('id') or yt_best.get('url',''), yt_best.get('channel',''))
        rl_save(rl_state)

    # TTS
    audio_ok = False
    out_audio = ""
    if speak:
        out_audio = str(audio_path or AUDIO_FILE_DEFAULT)
        text = advice_to_speech_text(advice)
        audio_ok = tts_save(text, Path(out_audio), gender_hint=("female" if (gender or "").upper()!="MAG" else "male"))
        if not audio_ok:
            out_audio = ""

    return {
        "primary_fault": primary,
        "sources": ranked_pages[:5],
        "youtube_best": yt_best,
        "advice": advice,
        "audio_file": out_audio,
    }

# ---------- Optional CLI for quick local testing ----------
def _extract_hit_keywords(primary_fault: str, text: str) -> List[str]:
    text = (text or "").lower()
    hits = []
    for kw in FAULT_KEYWORDS.get(primary_fault, []):
        if kw in text and kw not in hits:
            hits.append(kw)
    return hits[:4]

def ask_feedback_and_update(rl_state: Dict, primary_fault: str, page_sources: List[Dict], youtube_best: Optional[Dict]):
    bucket = rl_bucket(rl_state, primary_fault)
    top_pages = page_sources[:2]
    if top_pages:
        print("\n🌐 Feedback on guidance pages (y = like [+5], n = dislike [−7], Enter = skip):")
        for r in top_pages:
            title, host = r.get("title",""), r.get("_host","")
            ans = input(f'  Page: "{title}" ({host}) like? (y/n): ').strip().lower()
            if ans in {"y","n"}:
                delta = +5 if ans == "y" else -7
                if host:
                    prev = bucket["domains"].get(host, 0)
                    bucket["domains"][host] = max(min(prev + delta, RL_CAP), -RL_CAP)
                for kw in _extract_hit_keywords(primary_fault, f"{title} {r.get('content','')}"):
                    prev = bucket["keywords"].get(kw, 0)
                    bucket["keywords"][kw] = max(min(prev + delta, RL_CAP), -RL_CAP)
                print(f"  ✓ saved ({'+' if delta>0 else ''}{delta})")
    if youtube_best:
        print("\n🎥 Feedback on YouTube example (y = like [+5], n = dislike [−7], Enter = skip):")
        title, ch = youtube_best.get("title",""), youtube_best.get("channel","")
        ans = input(f'  Video: "{title}" by {ch or "channel"} like? (y/n): ').strip().lower()
        if ans in {"y","n"}:
            delta = +5 if ans == "y" else -7
            if ch:
                prev = bucket["channels"].get(ch, 0)
                bucket["channels"][ch] = max(min(prev + delta, RL_CAP), -RL_CAP)
            for kw in _extract_hit_keywords(primary_fault, f"{title} {youtube_best.get('desc','')}"):
                prev = bucket["keywords"].get(kw, 0)
                bucket["keywords"][kw] = max(min(prev + delta, RL_CAP), -RL_CAP)
            print(f"  ✓ saved ({'+' if delta>0 else ''}{delta})")
    rl_save(rl_state)
    print(f"🧠 RL updated → {RL_STORE}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--landing", default="elite_landing_analysis.json")
    parser.add_argument("--movement", default="movement_coherence_analysis.json")
    parser.add_argument("--gender", default=None)
    parser.add_argument("--apparatus", default=None)
    parser.add_argument("--skill", default=None)
    parser.add_argument("--phase", default="landing")
    parser.add_argument("--videos", type=int, default=8)
    parser.add_argument("--no-tts", action="store_true")
    parser.add_argument("-v","--verbose", action="store_true")
    args = parser.parse_args()

    yt_key = os.getenv("YOUTUBE_API_KEY") or None
    groq_key = os.getenv("GROQ_API_KEY") or None

    result = generate_guidance(
        Path(args.landing), Path(args.movement),
        gender=args.gender or "WAG",
        apparatus=args.apparatus or "floor",
        skill=args.skill or "full twist",
        phase=args.phase or "landing",
        yt_key=yt_key, groq_key=groq_key,
        total_videos=max(1,args.videos),
        speak=(not args.no-tts),
        verbose=args.verbose,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    # quick interactive RL feedback when run from CLI
    if sys.stdout.isatty():
        st = rl_load()
        ask_feedback_and_update(st, result.get("primary_fault","general_landing_control"),
                                result.get("sources",[]),
                                result.get("youtube_best"))
