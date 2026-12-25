from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .auth import create_token, current_user, hash_password, require_role, staff, verify_password
from .extra import router
from .ml import router as ml_router
from .db import Base, engine, get_db
from .models import ActivityEvent, Examination, ExaminationSession, MLModelVersion, MonitoringAgent, Student, User

app = FastAPI(title="SecureExam Monitor API", version="0.1.0")
app.include_router(router)
app.include_router(ml_router)
origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"]
)


class ExaminationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    subject: str = Field(min_length=2, max_length=120)
    examination_type: str = Field(default="theory", pattern="^(theory|practical)$")
    duration_minutes: int = Field(default=60, ge=1, le=600)
    total_marks: int = Field(default=100, ge=1, le=10000)
    passing_marks: int = Field(default=40, ge=0, le=10000)
    instructions: str = Field(default="", max_length=10000)


class Login(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=128)


class AccountCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)


class StudentCreate(AccountCreate):
    roll_number: str = Field(min_length=1, max_length=80)
    class_name: str = Field(min_length=1, max_length=120)


class StatusChange(BaseModel):
    status: str


class Assignment(BaseModel):
    class_name: str = Field(min_length=1, max_length=120)


class StartSession(BaseModel):
    policy_acknowledged: bool


def public_user(user: User) -> dict[str, str]:
    return {"id": user.id, "name": user.display_name, "email": user.email, "role": user.role}


def new_account(db: Session, payload: AccountCreate, role: str) -> User:
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, display_name=payload.full_name, role=role, password_hash=hash_password(payload.password))
    db.add(user)
    db.flush()
    return user


@app.post("/api/auth/login")
def login(payload: Login, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": create_token(user), "user": public_user(user)}


@app.get("/api/auth/me")
def auth_me(user: User = Depends(current_user)) -> dict[str, str]:
    return public_user(user)


@app.post("/api/teachers", status_code=201, dependencies=[Depends(require_role("admin"))])
def create_teacher(payload: AccountCreate, db: Session = Depends(get_db)) -> dict[str, str]:
    user = new_account(db, payload, "teacher")
    db.commit()
    return public_user(user)


@app.post("/api/students", status_code=201, dependencies=[Depends(staff)])
def create_student(payload: StudentCreate, db: Session = Depends(get_db)) -> dict[str, str]:
    if db.scalar(select(Student).where(Student.roll_number == payload.roll_number)):
        raise HTTPException(409, "Roll number already registered")
    user = new_account(db, payload, "student")
    row = Student(user_id=user.id, roll_number=payload.roll_number, full_name=payload.full_name, class_name=payload.class_name)
    db.add(row)
    db.commit()
    return {"id": row.id}


TRANSITIONS = {"draft": {"active", "cancelled"}, "scheduled": {"active", "cancelled"}, "active": {"completed", "cancelled"}}


@app.patch("/api/examinations/{exam_id}/status", dependencies=[Depends(staff)])
def change_status(exam_id: str, payload: StatusChange, db: Session = Depends(get_db)) -> dict[str, str]:
    exam = db.get(Examination, exam_id)
    if not exam:
        raise HTTPException(404, "Examination not found")
    if payload.status not in TRANSITIONS.get(exam.status, set()):
        raise HTTPException(409, f"Cannot change {exam.status} to {payload.status}")
    exam.status = payload.status
    db.commit()
    return {"id": exam.id, "status": exam.status}


@app.post("/api/examinations/{exam_id}/assignments", dependencies=[Depends(staff)])
def assign_class(exam_id: str, payload: Assignment, db: Session = Depends(get_db)) -> dict[str, int]:
    exam = db.get(Examination, exam_id)
    if not exam or exam.status in ("completed", "cancelled"):
        raise HTTPException(409, "Examination is not open for assignment")
    students = db.scalars(select(Student).where(Student.class_name == payload.class_name, Student.is_active.is_(True))).all()
    if not students:
        raise HTTPException(404, "No active students in that class")
    existing = set(db.scalars(select(ExaminationSession.student_id).where(ExaminationSession.examination_id == exam_id)))
    added = [ExaminationSession(examination_id=exam_id, student_id=s.id) for s in students if s.id not in existing]
    db.add_all(added)
    db.commit()
    return {"assigned": len(added)}


def own_student(user: User = Depends(require_role("student")), db: Session = Depends(get_db)) -> Student:
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student or not student.is_active:
        raise HTTPException(403, "No active student record")
    return student


def own_session(session_id: str, student: Student, db: Session) -> ExaminationSession:
    row = db.get(ExaminationSession, session_id)
    if not row or row.student_id != student.id:
        raise HTTPException(404, "Session not found")
    return row


@app.get("/api/my/exams")
def my_exams(student: Student = Depends(own_student), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.execute(
        select(ExaminationSession, Examination)
        .join(Examination, Examination.id == ExaminationSession.examination_id)
        .where(ExaminationSession.student_id == student.id)
    ).all()
    return [
        {"session_id": s.id, "status": s.status, "name": e.name, "subject": e.subject, "exam_status": e.status,
         "duration_minutes": e.duration_minutes, "instructions": e.instructions}
        for s, e in rows
    ]


@app.post("/api/my/sessions/{session_id}/start")
def start_session(session_id: str, payload: StartSession, student: Student = Depends(own_student), db: Session = Depends(get_db)) -> dict[str, str]:
    row = own_session(session_id, student, db)
    if not payload.policy_acknowledged:
        raise HTTPException(422, "Acknowledge the monitoring policy first")
    exam = db.get(Examination, row.examination_id)
    if exam.status != "active" or row.status != "not_started":
        raise HTTPException(409, "This examination cannot be started")
    row.status = "active"
    row.started_at = row.policy_acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": row.status}


@app.post("/api/my/sessions/{session_id}/submit")
def submit_session(session_id: str, student: Student = Depends(own_student), db: Session = Depends(get_db)) -> dict[str, str]:
    row = own_session(session_id, student, db)
    if row.status != "active":
        raise HTTPException(409, "Session is not active")
    row.status = "submitted"
    row.submitted_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": row.status}


@app.on_event("startup")
def create_tables() -> None:
    # This is intentionally limited to the first milestone. Alembic migrations replace it before production release.
    Base.metadata.create_all(bind=engine)


def count(db: Session, model: Any, *criteria: Any) -> int:
    statement = select(func.count()).select_from(model)
    for criterion in criteria:
        statement = statement.where(criterion)
    return int(db.scalar(statement) or 0)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "secureexam-api", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/api/dashboard/summary", dependencies=[Depends(staff)])
def dashboard_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    return {
        "total_examinations": count(db, Examination),
        "active_examinations": count(db, Examination, Examination.status == "active"),
        "registered_students": count(db, Student, Student.is_active.is_(True)),
        "connected_agents": count(db, MonitoringAgent, MonitoringAgent.status == "connected"),
        "completed_sessions": count(db, ExaminationSession, ExaminationSession.status == "submitted"),
        "events_requiring_review": count(db, ActivityEvent, ActivityEvent.review_status == "unreviewed"),
        "agent_disconnections": count(db, ActivityEvent, ActivityEvent.event_type == "AGENT_DISCONNECTED"),
        "activity_trend": [],
        "data_source": "database",
    }


@app.get("/api/activity/recent", dependencies=[Depends(staff)])
def recent_activity(
    limit: int = Query(default=8, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(select(ActivityEvent).order_by(ActivityEvent.occurred_at.desc()).limit(limit)).all()
    return [
        {
            "id": row.id,
            "event_type": row.event_type,
            "severity": row.severity,
            "source": row.source,
            "occurred_at": row.occurred_at.isoformat() if row.occurred_at else None,
            "review_status": row.review_status,
            "evidence": row.evidence,
        }
        for row in rows
    ]


@app.get("/api/examinations", dependencies=[Depends(staff)])
def examinations(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Examination).order_by(Examination.created_at.desc())).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "subject": row.subject,
            "type": row.examination_type,
            "status": row.status,
            "duration_minutes": row.duration_minutes,
            "total_marks": row.total_marks,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]


@app.post("/api/examinations", status_code=201, dependencies=[Depends(staff)])
def create_examination(payload: ExaminationCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if payload.passing_marks > payload.total_marks:
        raise HTTPException(status_code=422, detail="Passing marks cannot exceed total marks")
    row = Examination(
        name=payload.name,
        subject=payload.subject,
        examination_type=payload.examination_type,
        duration_minutes=payload.duration_minutes,
        total_marks=payload.total_marks,
        passing_marks=payload.passing_marks,
        instructions=payload.instructions,
        status="draft",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "name": row.name,
        "subject": row.subject,
        "type": row.examination_type,
        "status": row.status,
        "duration_minutes": row.duration_minutes,
        "total_marks": row.total_marks,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@app.get("/api/students", dependencies=[Depends(staff)])
def students(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Student).order_by(Student.full_name.asc())).all()
    return [
        {
            "id": row.id,
            "full_name": row.full_name,
            "roll_number": row.roll_number,
            "class_name": row.class_name,
            "is_active": row.is_active,
        }
        for row in rows
    ]


@app.get("/api/monitoring/sessions", dependencies=[Depends(staff)])
def monitoring_sessions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(ExaminationSession).order_by(ExaminationSession.started_at.desc())).all()
    return [
        {
            "id": row.id,
            "examination_id": row.examination_id,
            "student_id": row.student_id,
            "status": row.status,
            "started_at": row.started_at.isoformat() if row.started_at else None,
            "monitoring_gap_seconds": row.monitoring_gap_seconds,
        }
        for row in rows
    ]


@app.get("/api/ml/overview", dependencies=[Depends(staff)])
def ml_overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    models = db.scalars(select(MLModelVersion).order_by(MLModelVersion.trained_at.desc())).all()
    return {
        "models": [
            {
                "id": row.id,
                "model_type": row.model_type,
                "version": row.version,
                "status": row.status,
                "precision": row.precision,
                "recall": row.recall,
                "f1_score": row.f1_score,
                "trained_at": row.trained_at.isoformat() if row.trained_at else None,
            }
            for row in models
        ],
        "disclaimer": "Predictions are reviewable signals and never establish cheating or determine a result automatically.",
    }


@app.get("/api/capabilities")
def capabilities() -> dict[str, Any]:
    return {
        "browser": {
            "dashboard": True,
            "examination_management": False,
            "realtime_monitoring": False,
            "reports": False,
        },
        "windows_agent": {
            "available_in_preview": False,
            "note": "USB storage and focus monitoring require the separately installed, disclosed Windows agent.",
        },
    }


@app.get("/api/unsupported")
def unsupported() -> list[dict[str, str]]:
    return [
        {"feature": "Universal browser-tab inspection", "reason": "Not reliably available across unmanaged browsers."},
        {"feature": "Unmanaged Windows lockdown", "reason": "Requires supported kiosk or managed-device policy; a normal website cannot guarantee it."},
        {"feature": "Covert monitoring", "reason": "Intentionally not implemented. Monitoring must be disclosed and session-bound."},
    ]


# Serves the built website, so lab computers only need a browser.
from pathlib import Path

from fastapi.responses import FileResponse

WEB = Path("dist").resolve()


@app.get("/{path:path}", include_in_schema=False)
def website(path: str) -> FileResponse:
    if path.startswith("api/") or not (WEB / "index.html").exists():
        raise HTTPException(404, "Not found")
    target = (WEB / path).resolve()
    return FileResponse(target if target.is_relative_to(WEB) and target.is_file() else WEB / "index.html")
