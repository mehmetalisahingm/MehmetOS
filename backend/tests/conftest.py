import os
import shutil
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB = Path(__file__).parent / "test_mehmets_os.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-only-secret-that-is-long-enough"
os.environ["ALLOWED_ROOTS"] = str(Path(__file__).parents[1])

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def tmp_path() -> Path:
    safe_temp_root = Path(__file__).parent / ".tmp"
    safe_temp_root.mkdir(exist_ok=True)
    created = Path(tempfile.mkdtemp(dir=safe_temp_root))
    try:
        yield created
    finally:
        shutil.rmtree(created, ignore_errors=True)


@pytest.fixture
def raw_client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client(raw_client: TestClient):
    response = raw_client.post("/auth/setup", json={"username": "admin", "password": "safe-test-password-123"})
    assert response.status_code == 200, response.text
    raw_client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return raw_client


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    del session, exitstatus
    engine.dispose()
    TEST_DB.unlink(missing_ok=True)
