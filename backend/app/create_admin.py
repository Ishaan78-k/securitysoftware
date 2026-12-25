"""Run once: python -m backend.app.create_admin you@example.com "Your Name" """
import sys
from getpass import getpass

from .auth import hash_password
from .db import Base, SessionLocal, engine
from .models import User

email, name = sys.argv[1].lower(), sys.argv[2]
password = getpass("Password (min 8 characters): ")
if len(password) < 8:
    sys.exit("Password too short")
Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    db.add(User(email=email, display_name=name, role="admin", password_hash=hash_password(password)))
    db.commit()
print("Admin created")
