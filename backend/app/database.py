"""SQLAlchemy 2 database engine and session helper supporting MySQL 8 and SQLite."""
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from .config import PROJECT_ROOT, settings


def _normalize_db_url(url: str) -> str:
    if url.startswith("sqlite:///./"):
        rel = url[len("sqlite:///./"):]
        return f"sqlite:///{(PROJECT_ROOT / rel).as_posix()}"
    return url


def _build_engine():
    url = _normalize_db_url(settings.database_url)
    connect_args = {}
    engine_kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    else:
        engine_kwargs["pool_recycle"] = 1800
    eng = create_engine(url, connect_args=connect_args, **engine_kwargs)

    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist (useful for local SQLite or quick start)."""
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
