from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings


def _database_url(url: str) -> str:
    # Neon / Vercel Postgres hand out postgres:// URLs; SQLAlchemy wants postgresql://.
    if url.startswith("postgres://"):
        return "postgresql://" + url.removeprefix("postgres://")
    return url


# Serverless instances are short-lived: don't hold pooled connections between invocations
# (use the provider's pooled connection string instead).
_engine_kwargs = {"poolclass": NullPool} if settings.is_serverless else {"pool_pre_ping": True}
engine = create_engine(_database_url(settings.DATABASE_URL), future=True, **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
