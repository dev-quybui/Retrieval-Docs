import os
import tempfile
from collections.abc import Generator

import pytest

_tmp = tempfile.mkdtemp(prefix="retrieval-docs-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["AUTO_CREATE_TABLES"] = "false"
os.environ["SIMILARITY_THRESHOLD"] = "0.0"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def db(reset_db: None) -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(reset_db: None) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client
