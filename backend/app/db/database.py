"""Kết nối cơ sở dữ liệu SQLAlchemy 2 (PostgreSQL hoặc SQLite)."""

import logging
from pathlib import Path
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


_engine = None
_SessionLocal: Optional[sessionmaker] = None


def _ensure_engine():
    global _engine, _SessionLocal
    if _engine is not None and _SessionLocal is not None:
        return _engine, _SessionLocal

    settings = get_settings()
    url = settings.database_url_sqlalchemy
    connect_args = {}
    if url.startswith("sqlite:///"):
        db_file = url[len("sqlite:///"):]
        if db_file and db_file != ":memory:":
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)
        connect_args["check_same_thread"] = False

    _engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _engine, _SessionLocal


def reset_engine() -> None:
    """Dùng cho unit test khi thay đổi DATABASE_URL."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None


def get_session() -> Session:
    _, session_factory = _ensure_engine()
    return session_factory()


def init_db() -> None:
    """Tạo bảng nếu chưa tồn tại (bắt lỗi nhẹ để không chặn server khởi động)."""
    try:
        from app.db import models  # noqa: F401

        engine, _ = _ensure_engine()
        Base.metadata.create_all(bind=engine)
        logger.info("Đã khởi tạo cơ sở dữ liệu thành công.")
    except Exception as exc:
        logger.warning("Không thể khởi tạo cơ sở dữ liệu (server vẫn chạy): %s", exc)
