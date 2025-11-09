from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Iterable

from sqlalchemy import (
    create_engine, Integer, String, Text, DateTime, select, func, Float, text
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

# Ensure a stable on-disk path: backend/data/app.db
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "app.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# SQLAlchemy setup (2.x style)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # needed for SQLite + FastAPI
    future=True,
)
class Base(DeclarativeBase):
    pass

# ---------- ORM MODELS ----------
class ProfileORM(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # basics
    name: Mapped[str] = mapped_column(String(100), default="Athlete")
    age: Mapped[int] = mapped_column(Integer, default=30)
    height_cm: Mapped[int] = mapped_column(Integer, default=175)
    weight_kg: Mapped[float] = mapped_column(Integer, default=75)  # stored as int for simplicity
    gender: Mapped[str] = mapped_column(String(20), default="unspecified")

    # training prefs
    preferred_style: Mapped[str] = mapped_column(String(20), default="strength")
    fitness_level: Mapped[str] = mapped_column(String(20), default="beginner")
    goal: Mapped[str] = mapped_column(String(30), default="get_fit")

    # schedule fields (flattened)
    schedule_days_csv: Mapped[str] = mapped_column(String(64), default="mon,wed,fri")
    schedule_time_of_day: Mapped[str] = mapped_column(String(20), default="evening")
    schedule_session_minutes: Mapped[int] = mapped_column(Integer, default=30)

    # -------- NEW: elite-athlete context --------
    # sport context
    sport: Mapped[str] = mapped_column(String(40), default="gymnastics")
    discipline_or_apparatus: Mapped[str] = mapped_column(String(60), default="floor")
    focus_skill: Mapped[str] = mapped_column(String(100), default="")
    focus_phase: Mapped[str] = mapped_column(String(30), default="full_routine")

    # hero feature & KPIs
    hero_feature: Mapped[str] = mapped_column(String(40), default="posture_correction")
    primary_kpi: Mapped[str] = mapped_column(String(40), default="execution")
    target_value: Mapped[float] = mapped_column(Float, default=0.0)
    code_of_points_year: Mapped[int] = mapped_column(Integer, default=2022)

    # risk & history
    injury_history_json: Mapped[str] = mapped_column(Text, default="")
    risk_tolerance: Mapped[str] = mapped_column(String(20), default="medium")

    # video & feedback
    camera_fps: Mapped[int] = mapped_column(Integer, default=60)
    camera_resolution: Mapped[str] = mapped_column(String(20), default="1080p")
    feedback_mode: Mapped[str] = mapped_column(String(20), default="both")
    consent_data_use: Mapped[int] = mapped_column(Integer, default=0)  # bool as 0/1

    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

class WeeklyPlanORM(Base):
    __tablename__ = "weekly_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Store the exact FastAPI response (sessions + meals) as JSON text
    payload_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

class DashboardORM(Base):
    __tablename__ = "dashboards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payload_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

# Create tables
Base.metadata.create_all(bind=engine)

# ---------- Lightweight, idempotent migrations ----------
def _ensure_column(table: str, col_def: str):
    """
    Adds a column if missing. Example col_def: "sport TEXT DEFAULT 'gymnastics'"
    """
    with engine.connect() as conn:
        cols = [r[1] for r in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()]
        name = col_def.split()[0]
        if name not in cols:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_def}"))
            conn.commit()

# Apply once per startup; safe if columns already exist
for _col in [
    "sport TEXT DEFAULT 'gymnastics'",
    "discipline_or_apparatus TEXT DEFAULT 'floor'",
    "focus_skill TEXT DEFAULT ''",
    "focus_phase TEXT DEFAULT 'full_routine'",
    "hero_feature TEXT DEFAULT 'posture_correction'",
    "primary_kpi TEXT DEFAULT 'execution'",
    "target_value REAL DEFAULT 0.0",
    "code_of_points_year INTEGER DEFAULT 2022",
    "injury_history_json TEXT DEFAULT ''",
    "risk_tolerance TEXT DEFAULT 'medium'",
    "camera_fps INTEGER DEFAULT 60",
    "camera_resolution TEXT DEFAULT '1080p'",
    "feedback_mode TEXT DEFAULT 'both'",
    "consent_data_use INTEGER DEFAULT 0",
]:
    _ensure_column("profiles", _col)

# ---------- CRUD HELPERS ----------
def get_session() -> Session:
    return Session(bind=engine, future=True)

# ---- Profile (single row, id=1) ----
def get_profile() -> Optional[ProfileORM]:
    with get_session() as s:
        return s.get(ProfileORM, 1)

def upsert_profile(
    *,
    name: str,
    age: int,
    height_cm: int,
    weight_kg: float,
    gender: str,
    preferred_style: str,
    fitness_level: str,
    goal: str,
    schedule_days: Iterable[str],
    schedule_time_of_day: str,
    schedule_session_minutes: int,
    # NEW:
    sport: str,
    discipline_or_apparatus: str,
    focus_skill: str,
    focus_phase: str,
    hero_feature: str,
    primary_kpi: str,
    target_value: float,
    code_of_points_year: int,
    injury_history_json: str,
    risk_tolerance: str,
    camera_fps: int,
    camera_resolution: str,
    feedback_mode: str,
    consent_data_use: int,
) -> ProfileORM:
    days_csv = ",".join(schedule_days)
    with get_session() as s:
        obj = s.get(ProfileORM, 1)
        if obj is None:
            obj = ProfileORM(
                id=1,
                name=name,
                age=age,
                height_cm=height_cm,
                weight_kg=int(round(weight_kg)),  # keep it simple
                gender=gender,
                preferred_style=preferred_style,
                fitness_level=fitness_level,
                goal=goal,
                schedule_days_csv=days_csv,
                schedule_time_of_day=schedule_time_of_day,
                schedule_session_minutes=schedule_session_minutes,
                # NEW
                sport=sport,
                discipline_or_apparatus=discipline_or_apparatus,
                focus_skill=focus_skill,
                focus_phase=focus_phase,
                hero_feature=hero_feature,
                primary_kpi=primary_kpi,
                target_value=float(target_value),
                code_of_points_year=int(code_of_points_year),
                injury_history_json=injury_history_json,
                risk_tolerance=risk_tolerance,
                camera_fps=int(camera_fps),
                camera_resolution=camera_resolution,
                feedback_mode=feedback_mode,
                consent_data_use=int(consent_data_use),
            )
            s.add(obj)
        else:
            obj.name = name
            obj.age = age
            obj.height_cm = height_cm
            obj.weight_kg = int(round(weight_kg))
            obj.gender = gender
            obj.preferred_style = preferred_style
            obj.fitness_level = fitness_level
            obj.goal = goal
            obj.schedule_days_csv = days_csv
            obj.schedule_time_of_day = schedule_time_of_day
            obj.schedule_session_minutes = schedule_session_minutes
            # NEW
            obj.sport = sport
            obj.discipline_or_apparatus = discipline_or_apparatus
            obj.focus_skill = focus_skill
            obj.focus_phase = focus_phase
            obj.hero_feature = hero_feature
            obj.primary_kpi = primary_kpi
            obj.target_value = float(target_value)
            obj.code_of_points_year = int(code_of_points_year)
            obj.injury_history_json = injury_history_json
            obj.risk_tolerance = risk_tolerance
            obj.camera_fps = int(camera_fps)
            obj.camera_resolution = camera_resolution
            obj.feedback_mode = feedback_mode
            obj.consent_data_use = int(consent_data_use)

        s.commit()
        s.refresh(obj)
        return obj

# ---- Plan (store latest; return most recent) ----
def save_plan(payload: dict) -> int:
    with get_session() as s:
        row = WeeklyPlanORM(payload_json=json.dumps(payload, ensure_ascii=False))
        s.add(row)
        s.commit()
        return row.id

def get_latest_plan() -> Optional[dict]:
    with get_session() as s:
        row = s.scalars(select(WeeklyPlanORM).order_by(WeeklyPlanORM.id.desc())).first()
        if not row:
            return None
        return json.loads(row.payload_json)

# ---- Dashboard (store latest; return most recent) ----
def save_dashboard(payload: dict) -> int:
    with get_session() as s:
        row = DashboardORM(payload_json=json.dumps(payload, ensure_ascii=False))
        s.add(row)
        s.commit()
        return row.id

def get_latest_dashboard() -> Optional[dict]:
    with get_session() as s:
        row = s.scalars(select(DashboardORM).order_by(DashboardORM.id.desc())).first()
        if not row:
            return None
        return json.loads(row.payload_json)
