"""Ranks sessions for teacher review. Scores are not proof of cheating."""
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import staff
from .db import get_db
from .models import ActivityEvent, ExaminationSession, Student

router = APIRouter(prefix="/api/ml", dependencies=[Depends(staff)])
NAMES = ["focus_lost", "away_seconds", "app_switches", "usb", "blocked_apps"]
TYPES = {"FOCUS_LOST": 0, "APP_SWITCH": 2, "USB_CONNECTED": 3, "RESTRICTED_APP": 4}


@router.get("/scores")
def scores(db: Session = Depends(get_db)):
    from sklearn.ensemble import IsolationForest, RandomForestClassifier
    from sklearn.model_selection import GroupKFold, cross_val_score

    ids, X, groups, labels, people = [], [], [], [], {}
    for s in db.scalars(select(ExaminationSession).where(ExaminationSession.status == "submitted")):
        events = db.scalars(select(ActivityEvent).where(ActivityEvent.examination_session_id == s.id)).all()
        row = [0] * len(NAMES)
        for e in events:
            if e.event_type in TYPES:
                row[TYPES[e.event_type]] += 1
            found = re.search(r"away (\d+)s", e.evidence.get("detail", ""))
            if found:
                row[1] += int(found[1])
        states = {e.review_status for e in events}
        labels.append(1 if "escalated" in states else 0 if states and "unreviewed" not in states else None)
        student = db.get(Student, s.student_id)
        people[s.id] = f"{student.roll_number} · {student.full_name}"
        ids.append(s.id)
        X.append(row)
        groups.append(s.student_id)

    result = {"sessions": len(ids), "needed": 10, "rows": [], "forest": "Needs 20 reviewed sessions, with at least 5 escalated and 5 not",
              "version": "iforest-1", "at": datetime.now(timezone.utc).isoformat()}
    if len(ids) < 10:
        return result
    model = IsolationForest(random_state=42).fit(X)
    anomaly = -model.score_samples(X)
    flags = model.predict(X)

    known = [i for i, y in enumerate(labels) if y is not None]
    y = [labels[i] for i in known]
    risk = None
    if len(known) >= 20 and min(y.count(0), y.count(1)) >= 5:
        Xk, gk = [X[i] for i in known], [groups[i] for i in known]
        forest = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)
        result["forest"] = "Trained; too few students to evaluate"
        if len(set(gk)) >= 5:
            acc = cross_val_score(forest, Xk, y, groups=gk, cv=GroupKFold(5), error_score=float("nan")).mean()
            result["forest"] = f"Trained on {len(y)} sessions; grouped accuracy {acc:.0%}" if acc == acc else result["forest"]
        risk = forest.fit(Xk, y).predict_proba(X)[:, 1]

    result["rows"] = sorted([{
        "student": people[sid], "score": round(float(anomaly[i]), 3), "unusual": bool(flags[i] == -1),
        "risk": None if risk is None else round(float(risk[i]), 2), "evidence": dict(zip(NAMES, X[i]))}
        for i, sid in enumerate(ids)], key=lambda r: -r["score"])
    return result
