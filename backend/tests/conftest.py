import os
import shutil
from pathlib import Path

os.environ["AC_ENVIRONMENT"] = "development"  # so the API returns the OTP (no SMS in tests)
os.environ.setdefault("AC_DATABASE_URL", "sqlite:///:memory:")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import app.models  # noqa: E402,F401
from app.core.database import Base, get_db, make_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(scope="session")
def seeded_template(tmp_path_factory) -> Path:
    """Seed once (password hashing is slow on purpose), then copy the file for each test."""
    path = tmp_path_factory.mktemp("tpl") / "template.db"
    engine = make_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        seed(db)
    engine.dispose()
    return path


@pytest.fixture
def session_factory(seeded_template, tmp_path):
    db_path = tmp_path / "test.db"
    shutil.copy(seeded_template, db_path)
    engine = make_engine(f"sqlite:///{db_path}")
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    yield factory
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def client(session_factory) -> TestClient:
    return TestClient(app)


def login(client: TestClient, phone: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"identifier": phone, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def patient(client):
    return login(client, "9000000002", "Patient@123")


@pytest.fixture
def admin(client):
    return login(client, "9000000001", "Admin@12345")


@pytest.fixture
def doctor(client):
    """Dr. Ananya Rao, cardiology, Demo Care Mumbai."""
    return login(client, "9100000001", "Doctor@123")


@pytest.fixture
def hospital_admin(client):
    """Administers the Mumbai demo hospital only."""
    return login(client, "9000000004", "Hospital@123")


def register_patient(client: TestClient, phone: str, name: str = "Test Patient") -> dict[str, str]:
    r = client.post("/api/v1/auth/register", json={
        "full_name": name, "phone": phone, "password": "Secret123", "accept_terms": True})
    assert r.status_code == 201, r.text
    r = client.post("/api/v1/auth/verify-otp", json={"phone": phone, "code": r.json()["dev_otp"]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
