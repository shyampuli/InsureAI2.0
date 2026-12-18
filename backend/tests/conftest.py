pytest_plugins = ["tests.pytest_report_plugin"]

import os
from pathlib import Path

TEST_DB = Path(__file__).resolve().parent / "test_insureai.db"
TEST_DB.unlink(missing_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-for-insureai-32-bytes-minimum"
os.environ["LANGFUSE_ENABLED"] = "false"
os.environ["NVIDIA_API_KEY"] = ""
os.environ["NVIDIA_MODEL"] = ""
os.environ["SARVAM_API_KEY"] = ""

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.config import settings
from app.db.seed import seed_database

settings.SECRET_KEY = os.environ["SECRET_KEY"]


@pytest.fixture(scope="session", autouse=True)
def seeded_database():
    seed_database()
    yield
    from app.db.session import engine
    engine.dispose()
    TEST_DB.unlink(missing_ok=True)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def token(client):
    response = client.post("/api/auth/login", json={"customer_number": "CUST1001", "password": "Demo@123"})
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer_b_token(client):
    response = client.post("/api/auth/login", json={"customer_number": "CUST1002", "password": "Demo@123"})
    assert response.status_code == 200
    return response.json()["access_token"]
