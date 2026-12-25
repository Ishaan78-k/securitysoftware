from fastapi.testclient import TestClient

from backend.app.auth import create_token, hash_password
from backend.app.db import SessionLocal
from backend.app.main import app
from backend.app.models import User


def test_roles_and_exam_session_flow() -> None:
    with TestClient(app) as client:
        with SessionLocal() as db:
            admin = User(email="a@x.com", display_name="Admin", role="admin", password_hash=hash_password("password1"))
            db.add(admin)
            db.commit()
            staff = {"Authorization": f"Bearer {create_token(admin)}"}
        assert client.get("/api/students").status_code == 401
        student = {"email": "s@x.com", "password": "password1", "full_name": "Stu", "roll_number": "10", "class_name": "BCA"}
        assert client.post("/api/students", json=student, headers=staff).status_code == 201
        token = client.post("/api/auth/login", json={"email": "s@x.com", "password": "password1"}).json()["token"]
        pupil = {"Authorization": f"Bearer {token}"}
        assert client.get("/api/students", headers=pupil).status_code == 403
        bad = {"name": "Bad", "subject": "Testing", "total_marks": 20, "passing_marks": 21}
        assert client.post("/api/examinations", json=bad, headers=staff).status_code == 422
        exam = client.post("/api/examinations", json={"name": "Mid", "subject": "DSA"}, headers=staff).json()["id"]
        assert client.post(f"/api/examinations/{exam}/assignments", json={"class_name": "BCA"}, headers=staff).json() == {"assigned": 1}
        session = client.get("/api/my/exams", headers=pupil).json()[0]["session_id"]
        url = f"/api/my/sessions/{session}/start"
        assert client.post(url, json={"policy_acknowledged": True}, headers=pupil).status_code == 409
        client.patch(f"/api/examinations/{exam}/status", json={"status": "active"}, headers=staff)
        assert client.post(url, json={"policy_acknowledged": True}, headers=pupil).status_code == 200
        assert client.post(f"/api/my/sessions/{session}/submit", headers=pupil).json() == {"status": "submitted"}
