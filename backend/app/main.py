# backend/app/main.py
from __future__ import annotations

from fastapi import FastAPI, Query, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, Literal, List, Annotated
from pydantic import BaseModel, Field
from pathlib import Path
import json
import os
import subprocess, re
from datetime import datetime
import sys
import time

from app.core.config import settings, get_cors_origins
from utils.predict import predict_calories_burned_simple
from utils.coach_guidance import generate_guidance  # <-- NEW

# NEW: DB CRUD
from app.db import (
    get_profile as db_get_profile,
    upsert_profile as db_upsert_profile,
    save_plan as db_save_plan,
    get_latest_plan as db_get_plan,
    save_dashboard as db_save_dashboard,
    get_latest_dashboard as db_get_dashboard,
)
from fastapi.concurrency import run_in_threadpool
from utils.perf_trend import load_elite_data, load_movement_data, combine_series

# Root/project paths & interpreter (ensure we run scripts with the same venv)
ROOT_DIR = Path(__file__).resolve().parents[2]
PYTHON_EXE = sys.executable

# -------------------------------
# External analyzers (dynamic import from project root)
# -------------------------------
from importlib.machinery import SourceFileLoader

LANDING_PATH = ROOT_DIR / "landing_scoring.py"
COHERENCE_PATH = ROOT_DIR / "movement_coherence.py"

landing_mod = None
coherence_mod = None
LANDING_ANALYZER = None
COHERENCE_SCORER = None
DATA_DIR = Path(os.environ.get("PERF_DATA_DIR", Path(__file__).resolve().parents[2] / "storage"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

ELITE_PATH_DEFAULT = DATA_DIR / "landing_history.json"
MOVE_PATH_DEFAULT  = DATA_DIR / "coherence_history.json"

# ---- Smart discovery helpers for trend JSONs ----
def _first_existing(paths: List[Path]) -> Optional[Path]:
    for p in paths:
        try:
            if Path(p).exists():
                return Path(p)
        except Exception:
            pass
    return None

ELITE_CANDIDATES = [
    DATA_DIR / "elite_landing_analysis.json",
    DATA_DIR / "landing_history.json",
    ROOT_DIR / "elite_landing_analysis.json",
    ROOT_DIR / "landing_history.json",
]

MOVE_CANDIDATES = [
    DATA_DIR / "movement_coherence_analysis.json",
    DATA_DIR / "coherence_history.json",
    ROOT_DIR / "movement_coherence_analysis.json",
    ROOT_DIR / "coherence_history.json",
]

try:
    if LANDING_PATH.exists():
        landing_mod = SourceFileLoader("landing_scoring", str(LANDING_PATH)).load_module()  # type: ignore
        LANDING_ANALYZER = landing_mod.EliteLandingAnalyzer()
    if COHERENCE_PATH.exists():
        coherence_mod = SourceFileLoader("movement_coherence", str(COHERENCE_PATH)).load_module()  # type: ignore
        COHERENCE_SCORER = coherence_mod.MovementCoherenceScorer()
except Exception as _e:
    # We keep app booting even if analyzers fail to load; endpoints will guard.
    LANDING_ANALYZER = None
    COHERENCE_SCORER = None

# -------------------------------
# Groq client setup (optional)
# -------------------------------
try:
    from groq import Groq
except Exception:
    Groq = None  # library not installed

api_key = os.environ.get("GROQ_API_KEY")
cfg = {"GROQ_MODEL": os.environ.get("GROQ_MODEL")}
model = cfg.get("GROQ_MODEL", "llama-3.1-70b-versatile")

GROQ_CLIENT = None
if Groq and api_key:
    try:
        GROQ_CLIENT = Groq(api_key=api_key)
    except Exception:
        GROQ_CLIENT = None

# ---------- App ----------
app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Schemas ----------
WorkoutStyle = Literal["cardio", "hiit", "yoga", "strength"]
Difficulty   = Literal["easy", "medium", "hard"]

Gender       = Literal["female", "male", "nonbinary", "unspecified"]
FitnessLevel = Literal["beginner", "intermediate", "expert"]
Goal         = Literal["lose_weight", "get_fit", "get_stronger", "more_flexible", "gain_muscle"]

# NEW: elite-athlete enums
Sport = Literal["gymnastics","diving","figure_skating","taekwondo","athletics","other"]
Phase = Literal["approach","takeoff","flight","landing","full_routine"]
HeroFeature = Literal["ai_scoring","injury_risk","posture_correction","load_recovery","strategy_planner"]
KPI = Literal["execution","difficulty","final_score","landing_stability","time_to_stick"]
RiskTol = Literal["low","medium","high"]
FeedbackMode = Literal["realtime_tts","on_screen","both"]

Age        = Annotated[int,   Field(ge=10,  le=90)]
HeightCm   = Annotated[int,   Field(ge=120, le=230)]
WeightKg   = Annotated[float, Field(ge=30,  le=250)]
Duration   = Annotated[int,   Field(ge=5,   le=180)]
SessionMin = Annotated[int,   Field(ge=10,  le=120)]

class SchedulePref(BaseModel):
    days: List[Literal["mon","tue","wed","thu","fri","sat","sun"]] = Field(
        default_factory=lambda: ["mon","wed","fri"]
    )
    time_of_day: Literal["morning", "afternoon", "evening"] = "evening"
    session_minutes: SessionMin = 30

class Profile(BaseModel):
    # basics
    name: str = "Athlete"
    age: Age = 30
    height_cm: HeightCm = 175
    weight_kg: WeightKg = 75
    gender: Gender = "unspecified"
    # training prefs
    preferred_style: WorkoutStyle = "strength"
    fitness_level: FitnessLevel = "beginner"
    goal: Goal = "get_fit"
    schedule: SchedulePref = SchedulePref()

    # --- NEW: sport context
    sport: Sport = "gymnastics"
    discipline_or_apparatus: str = "floor"
    focus_skill: str = ""
    focus_phase: Phase = "full_routine"

    # --- NEW: hero feature & KPIs
    hero_feature: HeroFeature = "posture_correction"
    primary_kpi: KPI = "execution"
    target_value: float = 0.0
    code_of_points_year: int = 2022

    # --- NEW: risk & history
    injury_history_json: Optional[dict] = None
    risk_tolerance: RiskTol = "medium"

    # --- NEW: video & feedback
    camera_fps: int = 60
    camera_resolution: str = "1080p"
    feedback_mode: FeedbackMode = "both"
    consent_data_use: bool = False

class QuickPredictIn(BaseModel):
    workout_type: WorkoutStyle = "strength"
    difficulty: Difficulty = "medium"
    duration: Duration = 30
    age: Optional[Age] = None
    weight_kg: Optional[WeightKg] = None
    height_cm: Optional[HeightCm] = None
    heart_rate: Optional[int] = 145

class QuickPredictOut(BaseModel):
    total_calories: float

# ----- Generation (sessions + meals) -----
Intensity = Literal["easy", "moderate", "hard"]

class Exercise(BaseModel):
    name: str
    sets: int
    reps: int

class PlanSession(BaseModel):
    day: Literal["mon","tue","wed","thu","fri","sat","sun"]
    type: str
    intensity: Intensity
    duration: int
    exercises: List[Exercise]
    target_calories: Optional[float] = None

class MealDay(BaseModel):
    day: Literal["mon","tue","wed","thu","fri","sat","sun"]
    meals: List[str]

class GenerateIn(BaseModel):
    allergy: Optional[str] = None

class GenerateOut(BaseModel):
    sessions: List[PlanSession]
    meals: List[MealDay]

# ---------- Helpers (DB-backed) ----------
def _read_profile() -> Profile:
    row = db_get_profile()
    if not row:
        # Return default object if DB empty
        return Profile()
    # Map ORM -> Pydantic
    days = [d for d in (row.schedule_days_csv or "mon,wed,fri").split(",") if d]
    return Profile(
        name=row.name,
        age=row.age,
        height_cm=row.height_cm,
        weight_kg=float(row.weight_kg),
        gender=row.gender,  # type: ignore
        preferred_style=row.preferred_style,  # type: ignore
        fitness_level=row.fitness_level,  # type: ignore
        goal=row.goal,  # type: ignore
        schedule=SchedulePref(
            days=days, time_of_day=row.schedule_time_of_day, session_minutes=row.schedule_session_minutes
        ),
        # NEW
        sport=getattr(row, "sport", "gymnastics"),
        discipline_or_apparatus=getattr(row, "discipline_or_apparatus", "floor"),
        focus_skill=getattr(row, "focus_skill", ""),
        focus_phase=getattr(row, "focus_phase", "full_routine"),
        hero_feature=getattr(row, "hero_feature", "posture_correction"),
        primary_kpi=getattr(row, "primary_kpi", "execution"),
        target_value=float(getattr(row, "target_value", 0.0)),
        code_of_points_year=int(getattr(row, "code_of_points_year", 2022)),
        injury_history_json=json.loads(getattr(row, "injury_history_json", "") or "null"),
        risk_tolerance=getattr(row, "risk_tolerance", "medium"),
        camera_fps=int(getattr(row, "camera_fps", 60)),
        camera_resolution=getattr(row, "camera_resolution", "1080p"),
        feedback_mode=getattr(row, "feedback_mode", "both"),
        consent_data_use=bool(getattr(row, "consent_data_use", 0)),
        )

def _write_profile(p: Profile) -> None:
    db_upsert_profile(
        name=p.name,
        age=int(p.age),
        height_cm=int(p.height_cm),
        weight_kg=float(p.weight_kg),
        gender=p.gender,
        preferred_style=p.preferred_style,
        fitness_level=p.fitness_level,
        goal=p.goal,
        schedule_days=p.schedule.days,
        schedule_time_of_day=p.schedule.time_of_day,
        schedule_session_minutes=int(p.schedule.session_minutes),
        # NEW
        sport=p.sport,
        discipline_or_apparatus=p.discipline_or_apparatus,
        focus_skill=p.focus_skill,
        focus_phase=p.focus_phase,
        hero_feature=p.hero_feature,
        primary_kpi=p.primary_kpi,
        target_value=float(p.target_value),
        code_of_points_year=int(p.code_of_points_year),
        injury_history_json=json.dumps(p.injury_history_json or {}, ensure_ascii=False),
        risk_tolerance=p.risk_tolerance,
        camera_fps=int(p.camera_fps),
        camera_resolution=p.camera_resolution,
        feedback_mode=p.feedback_mode,
        consent_data_use=1 if p.consent_data_use else 0,
    )

def _normalize_workout_type(name: str, default_style: str) -> WorkoutStyle:
    s = (name or "").strip().lower()
    if "cardio" in s: return "cardio"
    if "hiit" in s: return "hiit"
    if "yoga" in s: return "yoga"
    if "strength" in s: return "strength"
    ds = (default_style or "strength").lower()
    return "cardio" if ds == "cardio" else "hiit" if ds == "hiit" else "yoga" if ds == "yoga" else "strength"

def _intensity_to_difficulty(intensity: str) -> Difficulty:
    s = (intensity or "").lower()
    if s == "easy": return "easy"
    if s == "moderate": return "medium"
    return "hard"

def _hr_for_intensity(intensity: str) -> int:
    s = (intensity or "").lower()
    return 120 if s == "easy" else 145 if s == "moderate" else 165

def _attach_calories(profile: Profile, sessions: List[PlanSession]) -> List[PlanSession]:
    out: List[PlanSession] = []
    for ses in sessions:
        wt = _normalize_workout_type(ses.type, profile.preferred_style)
        diff = _intensity_to_difficulty(ses.intensity)
        hr = _hr_for_intensity(ses.intensity)

        total = predict_calories_burned_simple(
            workout_type=wt,
            difficulty=diff,
            duration_minutes=int(ses.duration),
            age=int(profile.age),
            weight=float(profile.weight_kg),
            height=int(profile.height_cm),
            heart_rate=hr,
        )
        ses_with_cals = ses.model_copy(update={"target_calories": float(round(total, 1))})
        out.append(ses_with_cals)
    return out

def fallback_generate(profile: Profile, allergy: Optional[str]) -> GenerateOut:
    days = profile.schedule.days or ["mon","wed","fri"]
    mins = int(profile.schedule.session_minutes)
    style = profile.preferred_style
    fit   = profile.fitness_level
    age   = int(profile.age)

    lvl2int = {"beginner":"easy","intermediate":"moderate","expert":"hard"}
    base_int: Intensity = lvl2int.get(fit, "easy")  # type: ignore

    if fit == "expert":
        sets = 4; reps = 12
    elif fit == "intermediate":
        sets = 3; reps = 10
    else:
        sets = 3; reps = 8
    if age >= 55:
        reps = max(6, reps - 2)

    def generic_exercises(style_name: str) -> List[Exercise]:
        if style_name in ("cardio", "strength"):
            return [Exercise(name="Squats", sets=sets, reps=reps),
                    Exercise(name="Push-ups", sets=sets, reps=reps)]
        if style_name == "hiit":
            return [Exercise(name="Burpees", sets=sets, reps=reps),
                    Exercise(name="Mountain Climbers", sets=sets, reps=reps)]
        return [Exercise(name="Sun Salutation", sets=max(2, sets-1), reps=8),
                Exercise(name="Chair Pose Hold (sec)", sets=max(2, sets-1), reps=30)]

    sessions: List[PlanSession] = []
    for idx, d in enumerate(days):
        intensity: Intensity = base_int
        if fit != "beginner" and idx >= 1:
            intensity = "moderate" if base_int == "easy" else "hard"  # type: ignore
        exs = generic_exercises(style)
        sessions.append(
            PlanSession(day=d, type=style.capitalize(), intensity=intensity, duration=mins, exercises=exs)
        )

    sessions = _attach_calories(profile, sessions)

    raw_meals = {
        "mon": ["Greek yogurt + berries", "Grilled chicken salad", "Salmon, quinoa, broccoli"],
        "tue": ["Overnight oats", "Turkey wrap + veggies", "Stir-fry tofu + rice"],
        "wed": ["Egg scramble + spinach", "Lentil soup + side salad", "Beef + sweet potato + greens"],
        "thu": ["Protein smoothie", "Chickpea bowl", "Chicken fajita bowl"],
        "fri": ["Avocado toast + eggs", "Sushi or tuna bowl", "Pasta + chicken + veg"],
        "sat": ["Pancakes + fruit", "Burger (lean) + salad", "Shrimp + couscous + veg"],
        "sun": ["Omelet + veg", "Quinoa salad + feta", "Roast chicken + potatoes + carrots"],
    }
    meals: List[MealDay] = []
    for d, items in raw_meals.items():
        filtered = items
        if allergy:
            a = allergy.lower()
            filtered = [m for m in items if a not in m.lower()]
        meals.append(MealDay(day=d, meals=filtered))
    return GenerateOut(sessions=sessions, meals=meals)

WORKOUT_JSON_RE = re.compile(r"===\s*LLM_PROMPT:WORKOUT\s*===\s*(\{.*?\})\s*===\s*END\s*===", re.S)

def _run_script_and_grab_workout_json(cmd: list[str], env_overrides: dict[str, str]) -> dict:
    env = os.environ.copy()
    env.update(env_overrides or {})
    env["PYTHONIOENCODING"] = env.get("PYTHONIOENCODING", "utf-8")

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT_DIR),
        env=env,
    )
    captured = []
    try:
        for line in proc.stdout:  # type: ignore
            print(line.rstrip())
            captured.append(line)
    finally:
        proc.wait()

    blob = "".join(captured)
    m = WORKOUT_JSON_RE.search(blob)
    if not m:
        return {"type": "workout_summary", "error": "no_json_block_found"}
    try:
        return json.loads(m.group(1))
    except Exception as e:
        return {"type": "workout_summary", "error": f"json_parse_failed: {e}"}

class RunFirstSessionIn(BaseModel):
    squat_sets: int
    squat_reps: int
    push_sets: int
    push_reps: int

# ---------- Real-time coach (tiny rule engine) ----------
class CoachEvent(BaseModel):
    ts_ms: int
    exercise: Literal["squat", "pushup"]
    rep_index: Optional[int] = None
    set_index: Optional[int] = None
    faults: dict

class CoachCue(BaseModel):
    cue_id: str
    message: str

_COACH_THR = {
    "squat": {"trunk_lean": 0.75, "valgus": 0.35, "short_stick": 0.45},
    "pushup": {"stability_sway": 0.45, "short_stick": 0.45},
}
_COACH_COOLDOWN_SEC = 2.5
_LAST_CUE_AT: dict[str,float] = {}

_COACH_MESSAGES = {
    ("squat","trunk_lean"):  "Brace your core—chest proud, keep ribs down.",
    ("squat","valgus"):      "Push knees out and screw feet into the floor.",
    ("squat","short_stick"): "Sit a bit deeper—control the bottom, keep heels down.",
    ("pushup","stability_sway"): "Squeeze glutes and brace—keep a straight line.",
    ("pushup","short_stick"):    "Get closer to the floor and press to full lockout.",
}

def _now_mono():
    return time.monotonic()

def _eligible(cue_id: str) -> bool:
    last = _LAST_CUE_AT.get(cue_id, 0.0)
    if _now_mono() - last >= _COACH_COOLDOWN_SEC:
        _LAST_CUE_AT[cue_id] = _now_mono()
        return True
    return False

@app.post("/api/coach/event")
def coach_event(ev: CoachEvent) -> dict:
    faults = ev.faults or {}
    thr = _COACH_THR.get(ev.exercise, {})
    over = [(k, float(v)) for k, v in faults.items() if v is not None and k in thr and float(v) >= float(thr[k])]
    if not over:
        return {"cues": []}
    worst = max(over, key=lambda kv: kv[1])
    key = (ev.exercise, worst[0])
    msg = _COACH_MESSAGES.get(key)
    if not msg:
        return {"cues": []}
    cue_id = f"{ev.exercise}:{worst[0]}"
    if not _eligible(cue_id):
        return {"cues": []}
    return {"cues": [CoachCue(cue_id=cue_id, message=msg).model_dump()]}

@app.get("/api/coach/state")
def coach_state():
    return {"thresholds": _COACH_THR, "cooldown_sec": _COACH_COOLDOWN_SEC}

class CoachFeedback(BaseModel):
    cue_id: str
    liked: bool

@app.post("/api/coach/feedback")
def coach_feedback(fb: CoachFeedback):
    for ex in _COACH_THR.values():
        f = fb.cue_id.split(":")[-1]
        if f in ex and fb.liked is False:
            ex[f] = min(0.95, ex[f] + 0.05)
    return {"ok": True}

# ---------- Analyzer request model ----------
class VideoPathIn(BaseModel):
    video_path: str  # e.g., "videos/gymNO.mp4"
    persist_to_dashboard: bool = False

# ---------- Simple upload utilities ----------
VIDEOS_DIR = ROOT_DIR / "videos"
VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
_ALLOWED_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
_ALLOWED_MIME_PREFIXES = ("video/",)

def _sanitize_name(name: str) -> str:
    base = (name or "").strip().replace(" ", "_")
    base = re.sub(r"[^A-Za-z0-9._-]", "", base)
    base = base.lstrip(".")
    return base or "upload"

def _safe_join_video(subdir: Optional[str], filename: str) -> Path:
    p = VIDEOS_DIR
    if subdir:
        clean = re.sub(r"[^A-Za-z0-9/_-]", "", subdir).strip("/ ")
        if clean:
            p = p / clean
    p.mkdir(parents=True, exist_ok=True)
    return p / filename

def _dedupe_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem, ext = path.stem, path.suffix
    i = 1
    while True:
        cand = path.with_name(f"{stem}-{i}{ext}")
        if not cand.exists():
            return cand
        i += 1

# ---------- Routes ----------
@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}

# ---- NEW: /api/upload (save under /videos[/subdir]) ----
@app.post("/api/upload")
async def upload_video(
    file: UploadFile = File(...),
    subdir: Optional[str] = Query(default=None, description="Optional subfolder under /videos"),
    overwrite: bool = Query(default=False, description="If true, overwrite if filename exists"),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in _ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    ctype = (file.content_type or "").lower()
    if not (ctype.startswith(_ALLOWED_MIME_PREFIXES) or ctype == "application/octet-stream"):
        raise HTTPException(status_code=400, detail=f"Unsupported content-type: {ctype}")

    safe_name = _sanitize_name(file.filename or f"upload{ext}")
    target = _safe_join_video(subdir, safe_name)
    if target.exists() and not overwrite:
        target = _dedupe_path(target)

    size = 0
    try:
        with open(target, "wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                size += len(chunk)
    except Exception as e:
        try:
            if target.exists() and target.stat().st_size == 0:
                target.unlink(missing_ok=True)
        finally:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    try:
        rel = target.relative_to(ROOT_DIR)
    except Exception:
        rel = target

    return {
        "ok": True,
        "filename": target.name,
        "size_bytes": size,
        "saved_path": str(rel).replace("\\", "/"),  # e.g., "videos/myclip.mp4"
    }

@app.get("/api/profile", response_model=Profile)
def get_profile():
    return _read_profile()

@app.post("/api/profile", response_model=Profile)
def save_profile(p: Profile):
    _write_profile(p)
    return _read_profile()

@app.post("/api/predict", response_model=QuickPredictOut)
def quick_predict(inp: QuickPredictIn):
    prof = _read_profile()
    age = inp.age or prof.age
    weight = inp.weight_kg or prof.weight_kg
    height = inp.height_cm or prof.height_cm
    hr = inp.heart_rate or 145

    total = predict_calories_burned_simple(
        workout_type=inp.workout_type,
        difficulty=inp.difficulty,
        duration_minutes=inp.duration,
        age=age,
        weight=weight,
        height=height,
        heart_rate=hr,
    )
    return QuickPredictOut(total_calories=float(total))

@app.post("/api/generate", response_model=GenerateOut)
def generate_plan(inp: GenerateIn):
    prof = _read_profile()

    if GROQ_CLIENT is None:
        out = fallback_generate(prof, inp.allergy)
        # Save to DB
        db_save_plan({
            "sessions": [s.model_dump() for s in out.sessions],
            "meals": [m.model_dump() for m in out.meals],
        })
        return out

    rules = (
        "Generate a weekly training plan and a 7-day meal prep list. "
        "Use the user's profile (age, gender, fitness_level, preferred_style, schedule.days, schedule.session_minutes). "
        "HARD RULES: "
        "1) If preferred_style is 'cardio', EVERY session MUST include both Squats and Push-ups among exercises, "
        "   AND the FIRST session must include ONLY these two exercises: Squats and Push-ups (no other exercise names). "
        "2) Output STRICT JSON ONLY matching the schema. No commentary. "
        "3) The number of sessions equals the number of schedule.days. "
        "4) For each session JSON: {day, type, intensity, duration, exercises:[{name,sets,reps}]}. "
        "   - day must be one of mon,tue,wed,thu,fri,sat,sun. "
        "   - intensity is one of easy, moderate, hard. "
        "   - duration is an integer in minutes. "
        "5) Meal plan: array of 7 days, each {day, meals:[...]}. Avoid any allergy ingredients provided."
    )

    profile_blob = prof.model_dump()
    system = "You are a precise planner that returns strict JSON matching the requested schema."
    user = {
        "profile": profile_blob,
        "allergy": inp.allergy or "",
        "requirements": rules,
        "json_schema": {
            "type": "object",
            "properties": {
                "sessions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "day": {"type":"string", "enum":["mon","tue","wed","thu","fri","sat","sun"]},
                            "type": {"type":"string"},
                            "intensity": {"type":"string", "enum":["easy","moderate","hard"]},
                            "duration": {"type":"integer"},
                            "exercises": {
                                "type":"array",
                                "items": {
                                    "type":"object",
                                    "properties":{
                                        "name":{"type":"string"},
                                        "sets":{"type":"integer"},
                                        "reps":{"type":"integer"}
                                    },
                                    "required":["name","sets","reps"]
                                }
                            }
                        },
                        "required":["day","type","intensity","duration","exercises"]
                    }
                },
                "meals": {
                    "type": "array",
                    "items": {
                        "type":"object",
                        "properties":{
                            "day": {"type":"string", "enum":["mon","tue","wed","thu","fri","sat","sun"]},
                            "meals": {"type":"array","items":{"type":"string"}}
                        },
                        "required":["day","meals"]
                    }
                }
            },
            "required":["sessions","meals"]
        }
    }

    try:
        chat = GROQ_CLIENT.chat.completions.create(
            model=model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(user)}
            ],
        )
        content = chat.choices[0].message.content
        data = json.loads(content)

        sessions = [PlanSession(**s) for s in data.get("sessions", [])]
        meals = [MealDay(**m) for m in data.get("meals", [])]

        sessions = _attach_calories(prof, sessions)
        plan_payload = {
            "sessions": [s.model_dump() for s in sessions],
            "meals": [m.model_dump() for m in meals]
        }
        # Save to DB (not filesystem)
        db_save_plan(plan_payload)
        return GenerateOut(sessions=sessions, meals=meals)
    except Exception:
        out = fallback_generate(prof, inp.allergy)
        db_save_plan({
            "sessions": [s.model_dump() for s in out.sessions],
            "meals": [m.model_dump() for m in out.meals],
        })
        return out

@app.post("/api/run-first-session")
def run_first_session(inp: RunFirstSessionIn):
    # 1) SQUAT
    squat_env = {
        "SET_SIZE": str(inp.squat_reps),
        "NUM_SETS": str(inp.squat_sets),
        "REST_SEC": os.environ.get("REST_SEC", "15"),
    }
    squat_cmd = [PYTHON_EXE, str(ROOT_DIR / "squat.py")]
    squat_summary = _run_script_and_grab_workout_json(squat_cmd, squat_env)

    delay_sec = float(os.environ.get("RUN_CHAIN_DELAY_SEC", "2.5"))
    time.sleep(delay_sec)

    # 2) PUSH
    push_env = {
        "SET_SIZE": str(inp.push_reps),
        "NUM_SETS": str(inp.push_sets),
        "REST_SEC": os.environ.get("REST_SEC", "15"),
    }
    push_cmd = [PYTHON_EXE, str(ROOT_DIR / "push.py")]
    push_summary = _run_script_and_grab_workout_json(push_cmd, push_env)

    # 3) Combine + save (DB)
    dashboard = {
        "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "session": {
            "first_session": {
                "squat": {"sets": inp.squat_sets, "reps": inp.squat_reps},
                "push":  {"sets": inp.push_sets,  "reps": inp.push_reps},
            }
        },
        "summaries": {"squat": squat_summary, "push":  push_summary},
        "quick": {
            "squat_label": squat_summary.get("verdict") or squat_summary.get("quality",{}).get("final_label"),
            "push_label":  push_summary.get("verdict")  or push_summary.get("quality",{}).get("final_label"),
        }
    }
    db_save_dashboard(dashboard)
    return dashboard

# ---------- NEW: Analyzer endpoints ----------
@app.post("/api/analyze/landing")
def analyze_landing(inp: VideoPathIn):
    if LANDING_ANALYZER is None:
        return {"error": "landing analyzer not available", "hint": f"missing file: {LANDING_PATH.name}"}
    res = LANDING_ANALYZER.analyze_video(inp.video_path)
    # keep script's JSON append behavior
    try:
        if landing_mod and hasattr(landing_mod, "append_to_json_file"):
            landing_mod.append_to_json_file(res, "elite_landing_analysis.json")
    except Exception:
        pass

    if inp.persist_to_dashboard:
        summary = {
            "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "video": inp.video_path,
            "landing": {
                "quality": res["performance_summary"]["landing_quality_score"],
                "level": res["performance_summary"]["performance_level"],
                "stability_index": res["performance_summary"]["stability_index"],
                "faults": res["fault_analysis"],
            },
        }
        db_save_dashboard({"analysis": summary})
    return res

@app.post("/api/analyze/coherence")
def analyze_coherence(inp: VideoPathIn):
    if COHERENCE_SCORER is None:
        return {"error": "coherence analyzer not available", "hint": f"missing file: {COHERENCE_PATH.name}"}
    res = COHERENCE_SCORER.analyze_movement_coherence(inp.video_path)
    try:
        if coherence_mod and hasattr(coherence_mod, "append_to_json_file"):
            coherence_mod.append_to_json_file(res, "movement_coherence_analysis.json")
    except Exception:
        pass

    if inp.persist_to_dashboard:
        coh = res.get("movement_coherence_analysis", {})
        summary = {
            "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "video": inp.video_path,
            "coherence": {
                "overall": coh.get("overall_score"),
                "level": coh.get("performance_level"),
                "components": coh.get("component_breakdown"),
            },
        }
        db_save_dashboard({"analysis": summary})
    return res

@app.post("/api/analyze/combined")
def analyze_combined(inp: VideoPathIn):
    if LANDING_ANALYZER is None or COHERENCE_SCORER is None:
        return {"error": "one or both analyzers not available",
                "missing": {
                    "landing": LANDING_ANALYZER is None,
                    "coherence": COHERENCE_SCORER is None
                }}
    landing = LANDING_ANALYZER.analyze_video(inp.video_path)
    coherence = COHERENCE_SCORER.analyze_movement_coherence(inp.video_path)

    try:
        if landing_mod and hasattr(landing_mod, "append_to_json_file"):
            landing_mod.append_to_json_file(landing, "elite_landing_analysis.json")
        if coherence_mod and hasattr(coherence_mod, "append_to_json_file"):
            coherence_mod.append_to_json_file(coherence, "movement_coherence_analysis.json")
    except Exception:
        pass

    merged = {
        "video_file": os.path.basename(inp.video_path),
        "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": {
            "landing_quality": landing["performance_summary"]["landing_quality_score"],
            "landing_level": landing["performance_summary"]["performance_level"],
            "stability_index": landing["performance_summary"]["stability_index"],
            "coherence_overall": coherence["movement_coherence_analysis"]["overall_score"],
            "coherence_level": coherence["movement_coherence_analysis"]["performance_level"],
        },
        "landing_raw": landing,
        "coherence_raw": coherence,
    }

    if inp.persist_to_dashboard:
        db_save_dashboard({"analysis": merged})

    return merged

# ---------- NEW: Guidance endpoint (uses coach_guidance.py) ----------
class CoachGuideOut(BaseModel):
    primary_fault: str
    advice: dict
    sources: List[dict]
    youtube_best: Optional[dict] = None
    audio_file: Optional[str] = ""

@app.get("/api/coach/guidance", response_model=CoachGuideOut)
def coach_guidance_get(
    # Optional: allow overriding analyzer JSON paths for testing
    landing_json: Optional[str] = Query(default=None, description="Path to elite_landing_analysis.json"),
    movement_json: Optional[str] = Query(default=None, description="Path to movement_coherence_analysis.json"),
    # Context
    gender: Optional[str] = Query(default=None, description="WAG or MAG (auto from profile if omitted)"),
    apparatus: Optional[str] = None,
    skill: Optional[str] = None,
    phase: Optional[str] = Query(default="landing", description="approach|takeoff|flight|landing"),
    # Behavior
    videos: int = Query(default=8, ge=1, le=15, description="Max YouTube candidates to evaluate"),
    speak: bool = Query(default=True, description="Generate .wav guidance using TTS"),
    verbose: bool = False,
):
    landing_path = ROOT_DIR / (landing_json or "elite_landing_analysis.json")
    movement_path = ROOT_DIR / (movement_json or "movement_coherence_analysis.json")

    if not landing_path.exists():
        return {
            "primary_fault": "general_landing_control",
            "advice": {
                "summary": "Missing landing analysis JSON.",
                "top3": ["Run /api/analyze/landing", "Provide landing_json query", "Retry guidance"],
                "mindset": "Set up the inputs, then go.",
            },
            "sources": [],
            "youtube_best": None,
            "audio_file": "",
        }

    if not movement_path.exists():
        return {
            "primary_fault": "general_landing_control",
            "advice": {
                "summary": "Missing movement coherence JSON.",
                "top3": ["Run /api/analyze/coherence", "Provide movement_json query", "Retry guidance"],
                "mindset": "Complete both analyses first.",
            },
            "sources": [],
            "youtube_best": None,
            "audio_file": "",
        }

    yt_key   = os.environ.get("YOUTUBE_API_KEY") or None
    groq_key = os.environ.get("GROQ_API_KEY") or None

    # Autofill gender/apparatus/skill from profile if not provided
    try:
        prof = _read_profile()
        g = gender or ("MAG" if (prof.gender or "").lower() == "male" else "WAG")
        appa = apparatus or getattr(prof, "discipline_or_apparatus", "floor")
        sk = skill or getattr(prof, "focus_skill", "") or "full twist"
    except Exception:
        g, appa, sk = (gender or "WAG"), (apparatus or "floor"), (skill or "full twist")

    out = generate_guidance(
        landing_json_path=landing_path,
        movement_json_path=movement_path,
        gender=g,
        apparatus=appa,
        skill=sk,
        phase=(phase or "landing"),
        yt_key=yt_key,
        groq_key=groq_key,
        total_videos=videos,
        speak=bool(speak),
        audio_path=Path(os.environ.get("COACH_AUDIO_PATH") or (ROOT_DIR / "coach_advice.wav")),
        verbose=bool(verbose),
    )

    if "error" in out:
        return {
            "primary_fault": "general_landing_control",
            "advice": {
                "summary": "Could not compute guidance; verify analyzer outputs.",
                "top3": ["Check JSON files", "Run both analyzers", "Retry guidance"],
                "mindset": "Reset and go again.",
            },
            "sources": [],
            "youtube_best": None,
            "audio_file": "",
        }

    # Make path pretty/relative if possible
    audio_file = out.get("audio_file", "")
    if audio_file:
        try:
            audio_file = str(Path(audio_file).relative_to(ROOT_DIR))
        except Exception:
            pass

    return {
        "primary_fault": out.get("primary_fault", "general_landing_control"),
        "advice": out.get("advice", {}),
        "sources": out.get("sources", []),
        "youtube_best": out.get("youtube_best"),
        "audio_file": audio_file,
    }

@app.get("/api/dashboard")
def get_dashboard():
    data = db_get_dashboard()
    return data if data else {"status": "empty"}

@app.get("/api/plan")
def get_plan():
    data = db_get_plan()
    return data if data else {"sessions": [], "meals": []}

# --- add near the other models ---
class YTFeedback(BaseModel):
    url: str
    liked: bool

# --- add with the other routes ---
@app.post("/api/coach/yt-feedback")
def yt_feedback(fb: YTFeedback):
    # persist somewhere simple; we reuse dashboard log
    db_save_dashboard({
        "yt_feedback": {
            "url": fb.url,
            "liked": bool(fb.liked),
            "ts": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    })
    return {"ok": True}

from utils.true_gym_injury import analyze_true_injury

class InjuryReq(BaseModel):
    video_path: str = Field(..., description="Server path like videos/gym1.mp4")
    persist_to_dashboard: bool = False

@app.post("/api/analyze/injury-risk")
async def api_analyze_injury(req: InjuryReq):
    """
    Run the TrueGymnasticsInjuryDetector on a given server video path.
    Returns a JSON with risk summary + details.
    """
    # Run the heavy work off the main event loop
    # resolve and validate first:
    candidate = (VIDEOS_DIR / req.video_path).resolve()
    try:
        candidate.relative_to(VIDEOS_DIR)
    except ValueError:
        raise HTTPException(status_code=400, detail="video_path must be inside VIDEOS_DIR")
    if not candidate.exists() or not candidate.is_file():
        raise HTTPException(status_code=404, detail=f"Video not found: {candidate.name}")

    # pass the absolute path to the detector:
    result = await run_in_threadpool(analyze_true_injury, str(candidate))

    return {
        "ok": True,
        "video_path": req.video_path,
        "injury_risk": result,  # full object returned by the detector
    }

@app.get("/api/trends/performance")
def api_trends_performance(
    elite_path: Optional[str] = Query(None, description="Path to landing/elite history JSON"),
    movement_path: Optional[str] = Query(None, description="Path to coherence history JSON"),
):
    # Use user-provided paths if any; else discover among candidates; else fall back to defaults
    epath = Path(elite_path) if elite_path else (_first_existing(ELITE_CANDIDATES) or ELITE_PATH_DEFAULT)
    mpath = Path(movement_path) if movement_path else (_first_existing(MOVE_CANDIDATES) or MOVE_PATH_DEFAULT)

    elite = load_elite_data(str(epath)) if epath.exists() else []
    move  = load_movement_data(str(mpath)) if mpath.exists() else []
    points = combine_series(elite, move)

    # simple deltas (last - mean of previous)
    def summary(key):
        vals = [p.get(key) for p in points if p.get(key) is not None]
        if not vals:
            return {"last": None, "delta": None, "count": 0}
        last = vals[-1]
        prev = vals[:-1]
        delta = None if not prev else (last - (sum(prev) / len(prev)))
        return {"last": last, "delta": delta, "count": len(vals)}

    return {
        "points": points,                 # [{ts, elite, coherence}]
        "elite": summary("elite"),
        "coherence": summary("coherence"),
        "paths": {"elite": str(epath), "movement": str(mpath)}
    }

# Run:
# uvicorn app.main:app --reload --app-dir backend
