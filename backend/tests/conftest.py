"""Cấu hình pytest cho backend (dùng SQLite tạm và không tải mô hình thật)."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_chat.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("LOAD_MODELS_ON_STARTUP", "false")

    from app.config import get_settings
    from app.db.database import init_db, reset_engine
    from app.main import create_app
    from app.service import chatbot_service

    get_settings.cache_clear()
    reset_engine()
    chatbot_service.reset()

    app = create_app()
    init_db()
    with TestClient(app) as test_client:
        yield test_client

    chatbot_service.reset()
    reset_engine()
    get_settings.cache_clear()
