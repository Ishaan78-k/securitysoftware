from __future__ import annotations

import os
from collections.abc import Generator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def normalize_database_url(value: str) -> str:
    """Accept common DATABASE_URL forms while selecting an installed SQLAlchemy driver."""
    if value.startswith("sqlite"):
        return value
    if value.startswith("mysql://"):
        value = value.replace("mysql://", "mysql+pymysql://", 1)
    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql://") and "+" not in value.split(":", 1)[0]:
        value = value.replace("postgresql://", "postgresql+psycopg://", 1)
    # The managed connection URL uses a Node-style JSON `ssl` query parameter.
    # PyMySQL expects SSL as a dict in connect_args, so remove only that adapter hint
    # from the URL and apply the equivalent TLS requirement below.
    parts = urlsplit(value)
    query = [(key, item) for key, item in parse_qsl(parts.query, keep_blank_values=True) if key != "ssl"]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


DATABASE_URL = normalize_database_url(os.getenv("DATABASE_URL", "sqlite:///./secureexam.db"))
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif DATABASE_URL.startswith("mysql"):
    connect_args = {"ssl": {"check_hostname": True}}
else:
    connect_args = {}
engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=240,
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
