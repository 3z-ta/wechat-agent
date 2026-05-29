from contextlib import contextmanager
from typing import Optional

from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import Session, sessionmaker
from loguru import logger

from .models import Base, init_db

_engine: Optional[Engine] = None
_SessionFactory: Optional[sessionmaker] = None


def get_engine(db_path: str = "data/articles.db") -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(f"sqlite:///{db_path}", echo=False)
    return _engine


def initialize(db_path: str = "data/articles.db") -> None:
    global _engine, _SessionFactory
    _engine = init_db(db_path)
    _SessionFactory = sessionmaker(bind=_engine)
    logger.info("Database session factory initialized")


def get_session() -> Session:
    global _SessionFactory
    if _SessionFactory is None:
        raise RuntimeError("Database not initialized. Call initialize() first.")
    return _SessionFactory()


@contextmanager
def session_scope():
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
