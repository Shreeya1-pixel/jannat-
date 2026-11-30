from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401
    from sqlalchemy import text

    Base.metadata.create_all(bind=engine)
    # Lightweight SQLite column adds for existing demo DBs
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(outreach_drafts)")).fetchall()}
        if "channel" not in cols:
            conn.execute(text("ALTER TABLE outreach_drafts ADD COLUMN channel VARCHAR(40) DEFAULT 'gmail'"))
        if "contact_handle" not in cols:
            conn.execute(text("ALTER TABLE outreach_drafts ADD COLUMN contact_handle VARCHAR(200) DEFAULT ''"))
        task_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(tasks)")).fetchall()}
        if "verdict" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN verdict VARCHAR(40) DEFAULT 'commit'"))
        if "tier" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN tier INTEGER DEFAULT 1"))
        if "xai_json" not in task_cols:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN xai_json TEXT DEFAULT ''"))