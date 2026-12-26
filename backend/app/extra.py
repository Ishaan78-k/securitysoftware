from __future__ import annotations

import io
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import JSON, ForeignKey, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_role, staff
from .db import Base, get_db
from .models import ActivityEvent, Examination, ExaminationSession, MonitoringAgent, Student, User, new_id

router = APIRouter(prefix="/api")
SHOTS = Path("screenshots")
now = lambda: datetime.now(timezone.utc)
utc = lambda d: d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    examination_id: Mapped[str] = mapped_column(ForeignKey("examinations.id"), index=True)
    text: Mapped[str] = mapped_column(String(2000))
    options: Mapped[list] = mapped_column(JSON)
    correct: Mapped[int]
    marks: Mapped[int]


class Answer(Base):
    __tablename__ = "answers"
    session_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    question_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    choice: Mapped[int]


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    event_id: Mapped[str] = mapped_column(ForeignKey("activity_events.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(String(36))
    status: Mapped[str] = mapped_column(String(32))
    note: Mapped[str] = mapped_column(String(2000))
    at: Mapped[datetime] = mapped_column(default=now)


class Shot(Base):
    __tablename__ = "screenshots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(String(36), index=True)
    teacher_id: Mapped[str] = mapped_column(String(36))
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    at: Mapped[datetime] = mapped_column(default=now)


class Series(Base):
    __tablename__ = "screenshot_series"
    session_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    teacher_id: Mapped[str] = mapped_column(String(36))
    reason: Mapped[str] = mapped_column(String(500))


class ExamRule(Base):
    __tablename__ = "exam_rules"
    examination_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    mode: Mapped[str] = mapped_column(String(16), default="theory")


def mode_of(db: Session, eid: str) -> str:
    rule = db.get(ExamRule, eid)
    return rule.mode if rule else "theory"


class ShotView(Base):
    __tablename__ = "screenshot_access_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shot_id: Mapped[str] = mapped_column(String(36))
    user_id: Mapped[str] = mapped_column(String(36))
    at: Mapped[datetime] = mapped_column(default=now)


def me(user: User = Depends(require_role("student")), db: Session = Depends(get_db)) -> Student:
    row = db.scalar(select(Student).where(Student.user_id == user.id, Student.is_active.is_(True)))
    if not row:
        raise HTTPException(403, "No student record")
    return row


def deadline(db: Session, s: ExaminationSession) -> datetime:
    return utc(s.started_at) + timedelta(minutes=db.get(Examination, s.examination_id).duration_minutes)


def active(db: Session, sid: str, student: Student) -> ExaminationSession:
    s = db.get(ExaminationSession, sid)
    if not s or s.student_id != student.id:
        raise HTTPException(404, "Session not found")
    if s.status != "active" or db.get(Examination, s.examination_id).status != "active":
        raise HTTPException(409, "Examination is not active")
    return s


class QuestionIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=6)
    correct: int = Field(ge=0, le=5)
    marks: int = Field(ge=1, le=100)


@router.post("/examinations/{eid}/questions", dependencies=[Depends(staff)])
def add_question(eid: str, q: QuestionIn, db: Session = Depends(get_db)):
    exam = db.get(Examination, eid)
    if not exam or exam.status != "draft" or q.correct >= len(q.options):
        raise HTTPException(409, "Add valid questions while the exam is a draft")
    db.add(Question(examination_id=eid, **q.model_dump()))
    db.commit()
    return {"ok": True}


@router.get("/my/sessions/{sid}/paper")
def paper(sid: str, st: Student = Depends(me), db: Session = Depends(get_db)):
    s = active(db, sid, st)
    qs = db.scalars(select(Question).where(Question.examination_id == s.examination_id).order_by(Question.id))
    saved = db.scalars(select(Answer).where(Answer.session_id == sid))
    return {
        "mode": mode_of(db, s.examination_id),
        "seconds_left": max(0, int((deadline(db, s) - now()).total_seconds())),
        "questions": [{"id": q.id, "text": q.text, "options": q.options, "marks": q.marks} for q in qs],
        "answers": {a.question_id: a.choice for a in saved},
    }


class AnswerIn(BaseModel):
    question_id: str
    choice: int = Field(ge=0, le=5)


@router.put("/my/sessions/{sid}/answers")
def save(sid: str, a: AnswerIn, st: Student = Depends(me), db: Session = Depends(get_db)):
    s = active(db, sid, st)
    q = db.get(Question, a.question_id)
    if not q or q.examination_id != s.examination_id or now() > deadline(db, s) + timedelta(seconds=10):
        raise HTTPException(409, "Answer not accepted")
    db.merge(Answer(session_id=sid, question_id=q.id, choice=a.choice))
    db.commit()
    return {"ok": True}


class EventIn(BaseModel):
    event_type: str = Field(pattern="^(FOCUS_LOST|FOCUS_RETURNED|USB_CONNECTED|USB_REMOVED|RESTRICTED_APP|APP_SWITCH)$")
    detail: str = Field(default="", max_length=200)


@router.post("/my/sessions/{sid}/events")
def event(sid: str, e: EventIn, st: Student = Depends(me), db: Session = Depends(get_db)):
    active(db, sid, st)
    db.add(ActivityEvent(
        examination_session_id=sid, event_type=e.event_type, evidence={"detail": e.detail}, occurred_at=now(),
        severity="info" if e.event_type in ("FOCUS_RETURNED", "USB_REMOVED") else "warning",
        source="browser" if e.event_type.startswith("FOCUS") else "agent"))
    if e.event_type in ("FOCUS_LOST", "APP_SWITCH", "USB_CONNECTED"):
        last = db.scalar(select(Shot).where(Shot.session_id == sid, Shot.reason.like("Auto:%")).order_by(Shot.at.desc()).limit(1))
        if not last or now() - utc(last.at) >= timedelta(seconds=3):
            db.add(Shot(session_id=sid, teacher_id="system", reason=f"Auto: {e.event_type}"))
    db.commit()
    return {"ok": True}


@router.get("/agent/state")
def agent_state(device: str, st: Student = Depends(me), db: Session = Depends(get_db)):
    agent = db.scalar(select(MonitoringAgent).where(MonitoringAgent.student_id == st.id))
    if not agent:
        agent = MonitoringAgent(student_id=st.id, device_name=device[:200], version="0.1")
        db.add(agent)
    agent.status, agent.last_heartbeat_at = "connected", now()
    db.commit()
    s = db.scalar(select(ExaminationSession).join(Examination, Examination.id == ExaminationSession.examination_id)
                  .where(ExaminationSession.student_id == st.id, ExaminationSession.status == "active", Examination.status == "active"))
    series = db.get(Series, s.id) if s else None
    if series:
        last = db.scalar(select(Shot).where(Shot.session_id == s.id).order_by(Shot.at.desc()).limit(1))
        if not last or (last.status in ("completed", "failed") and now() - utc(last.at) >= timedelta(seconds=10)):
            db.add(Shot(session_id=s.id, teacher_id=series.teacher_id, reason=series.reason))
            db.commit()
    shots = db.scalars(select(Shot.id).where(Shot.session_id == s.id, Shot.status.in_(["pending", "accepted"]))).all() if s else []
    instant = bool(shots) and db.get(Shot, shots[0]).reason.startswith("Auto:")
    return {"instant": instant, "session_id": s.id if s else None, "shots": shots, "live": bool(series), "mode": mode_of(db, s.examination_id) if s else None}


class Reason(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


@router.post("/sessions/{sid}/screenshots")
def request_shot(sid: str, r: Reason, user: User = Depends(staff), db: Session = Depends(get_db)):
    s = db.get(ExaminationSession, sid)
    if not s or s.status != "active" or db.get(Examination, s.examination_id).status != "active":
        raise HTTPException(409, "Screenshots are allowed only during an active examination")
    db.add(Shot(session_id=sid, teacher_id=user.id, reason=r.reason))
    db.commit()
    return {"ok": True}


@router.post("/sessions/{sid}/capture/start")
def start_capture(sid: str, r: Reason, user: User = Depends(staff), db: Session = Depends(get_db)):
    s = db.get(ExaminationSession, sid)
    if not s or s.status != "active" or db.get(Examination, s.examination_id).status != "active":
        raise HTTPException(409, "Screenshots are allowed only during an active examination")
    db.merge(Series(session_id=sid, teacher_id=user.id, reason=r.reason))
    db.commit()
    return {"ok": True}


@router.post("/sessions/{sid}/capture/stop", dependencies=[Depends(staff)])
def stop_capture(sid: str, db: Session = Depends(get_db)):
    series = db.get(Series, sid)
    if series:
        db.delete(series)
    for shot in db.scalars(select(Shot).where(Shot.session_id == sid, Shot.status.in_(["pending", "accepted"]))):
        db.delete(shot)
    db.commit()
    return {"ok": True}


@router.delete("/sessions/{sid}/screenshots", dependencies=[Depends(staff)])
def delete_shots(sid: str, db: Session = Depends(get_db)):
    s = db.get(ExaminationSession, sid)
    if not s or db.get(Examination, s.examination_id).status not in ("completed", "cancelled"):
        raise HTTPException(409, "Complete the examination before deleting screenshots")
    shots = db.scalars(select(Shot).where(Shot.session_id == sid)).all()
    for shot in shots:
        for ext in ("jpg", "png"):
            (SHOTS / f"{shot.id}.{ext}").unlink(missing_ok=True)
        db.delete(shot)
    db.commit()
    return {"deleted": len(shots)}


def own_shot(db: Session, shot_id: str, st: Student) -> Shot:
    shot = db.get(Shot, shot_id)
    if not shot or shot.status == "completed":
        raise HTTPException(404, "Request not found")
    active(db, shot.session_id, st)
    return shot


@router.post("/agent/screenshots/{shot_id}/accepted")
def accept(shot_id: str, st: Student = Depends(me), db: Session = Depends(get_db)):
    own_shot(db, shot_id, st).status = "accepted"
    db.commit()
    return {"ok": True}


@router.post("/agent/screenshots/{shot_id}")
async def upload(shot_id: str, request: Request, st: Student = Depends(me), db: Session = Depends(get_db)):
    shot = own_shot(db, shot_id, st)
    data = await request.body()
    if not data.startswith(b"\x89PNG") or len(data) > 10_000_000:
        shot.status = "failed"
    else:
        SHOTS.mkdir(exist_ok=True)
        try:
            from PIL import Image
            image = Image.open(io.BytesIO(data)).convert("RGB")
            image.thumbnail((1280, 1280))
            image.save(SHOTS / f"{shot.id}.jpg", "JPEG", quality=60, optimize=True)
            shot.status = "completed"
        except Exception:
            shot.status = "failed"
    db.commit()
    return {"status": shot.status}


@router.get("/screenshots/{shot_id}")
def view(shot_id: str, user: User = Depends(staff), db: Session = Depends(get_db)):
    shot = db.get(Shot, shot_id)
    if not shot or shot.status != "completed":
        raise HTTPException(404, "Not available")
    db.add(ShotView(shot_id=shot.id, user_id=user.id))
    db.commit()
    path = SHOTS / f"{shot.id}.jpg"
    return FileResponse(path if path.exists() else SHOTS / f"{shot.id}.png")


class ReviewIn(BaseModel):
    status: str = Field(pattern="^(reviewed|dismissed|escalated)$")
    note: str = Field(default="", max_length=2000)


@router.post("/events/{event_id}/review")
def review(event_id: str, r: ReviewIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    e = db.get(ActivityEvent, event_id)
    if not e:
        raise HTTPException(404, "Event not found")
    e.review_status = r.status
    db.add(Review(event_id=e.id, reviewer_id=user.id, status=r.status, note=r.note))
    db.commit()
    return {"ok": True}


@router.get("/live", dependencies=[Depends(staff)])
def live(db: Session = Depends(get_db)):
    out = []
    rows = db.execute(select(ExaminationSession, Student, Examination)
                      .join(Student, Student.id == ExaminationSession.student_id)
                      .join(Examination, Examination.id == ExaminationSession.examination_id)).all()
    for s, st, ex in rows:
        agent = db.scalar(select(MonitoringAgent).where(MonitoringAgent.student_id == st.id))
        qs = db.scalars(select(Question).where(Question.examination_id == ex.id)).all()
        ans = {a.question_id: a.choice for a in db.scalars(select(Answer).where(Answer.session_id == s.id))}
        events = db.scalars(select(ActivityEvent).where(ActivityEvent.examination_session_id == s.id).order_by(ActivityEvent.occurred_at.desc()))
        out.append({
            "exam_status": ex.status, "id": s.id, "name": st.full_name, "roll": st.roll_number, "class_name": st.class_name, "exam": ex.name, "status": s.status,
            "agent": bool(agent and agent.last_heartbeat_at and now() - utc(agent.last_heartbeat_at) < timedelta(seconds=15)),
            "score": f"{sum(q.marks for q in qs if ans.get(q.id) == q.correct)}/{sum(q.marks for q in qs)}" if s.status == "submitted" else "",
            "events": [{"id": e.id, "type": e.event_type, "detail": e.evidence.get("detail", ""), "at": utc(e.occurred_at).isoformat(), "review": e.review_status} for e in events],
            "live": db.get(Series, s.id) is not None,
            "shots": [{"id": x.id, "status": x.status, "reason": x.reason, "at": utc(x.at).isoformat()} for x in db.scalars(select(Shot).where(Shot.session_id == s.id).order_by(Shot.at.desc()))],
        })
    return out


class RuleIn(BaseModel):
    mode: str = Field(pattern="^(theory|practical)$")


@router.get("/examinations/{eid}/rule", dependencies=[Depends(staff)])
def get_rule(eid: str, db: Session = Depends(get_db)):
    return {"mode": mode_of(db, eid)}


@router.post("/examinations/{eid}/rule", dependencies=[Depends(staff)])
def set_rule(eid: str, r: RuleIn, db: Session = Depends(get_db)):
    exam = db.get(Examination, eid)
    if not exam or exam.status != "draft":
        raise HTTPException(409, "Change the type while the exam is a draft")
    db.merge(ExamRule(examination_id=eid, mode=r.mode))
    db.commit()
    return {"mode": r.mode}


PATTERN = re.compile(
    r"^\s*\d+[.)]\s*(.+?)\n\s*A[.)]\s*(.+?)\n\s*B[.)]\s*(.+?)\n\s*C[.)]\s*(.+?)\n\s*D[.)]\s*(.+?)\n\s*Answer\s*[:\-]\s*([A-D])\b",
    re.M | re.S | re.I)


@router.post("/examinations/{eid}/questions/pdf", dependencies=[Depends(staff)])
async def import_pdf(eid: str, request: Request, db: Session = Depends(get_db)):
    exam = db.get(Examination, eid)
    if not exam or exam.status != "draft":
        raise HTTPException(409, "Import questions while the exam is a draft")
    data = await request.body()
    if len(data) > 5_000_000:
        raise HTTPException(413, "PDF must be under 5 MB")
    try:
        from pypdf import PdfReader
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    except Exception as exc:
        raise HTTPException(422, "Could not read this PDF") from exc
    found = PATTERN.findall(text)
    if not found:
        raise HTTPException(422, "No questions found. Use: 1. Question, A) B) C) D), Answer: B")
    for question, a, b, c, d, key in found:
        db.add(Question(examination_id=eid, text=" ".join(question.split())[:2000],
                        options=[" ".join(o.split()) for o in (a, b, c, d)], correct="ABCD".index(key.upper()), marks=1))
    db.commit()
    return {"added": len(found)}
