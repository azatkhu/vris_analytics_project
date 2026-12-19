import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.auth import get_current_user
from app.database import Base, get_db
from app.models.users import Users


@pytest.fixture
def db_session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture
def client(monkeypatch, db_session):
    from app import seed
    monkeypatch.setattr(seed, "init_db", lambda: None)
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def user_client(client):
    from app.main import app
    app.dependency_overrides[get_current_user] = lambda: Users(id=1, username="u", password="x", role="user")
    return client


@pytest.fixture
def admin_client(client):
    from app.main import app
    app.dependency_overrides[get_current_user] = lambda: Users(id=2, username="a", password="x", role="admin")
    return client
    