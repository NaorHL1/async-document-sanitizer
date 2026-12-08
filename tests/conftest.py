import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["JWT_SECRET"] = "test-only-secret-not-used-anywhere-else"


class FakeTask:
    """Stands in for the Celery task so tests need no broker and no NLP model."""

    def __init__(self):
        self.calls = []

    def delay(self, doc_id, text):
        self.calls.append((doc_id, text))
        return types.SimpleNamespace(id="task-1")


fake_task = FakeTask()
sys.modules["tasks"] = types.SimpleNamespace(mask_pii_document=fake_task)


@pytest.fixture
def queued():
    fake_task.calls.clear()
    return fake_task.calls


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from sqlmodel import Session, SQLModel, create_engine
    from sqlmodel.pool import StaticPool

    import database
    import main

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)

    def sqlite_session():
        with Session(engine) as session:
            yield session

    main.app.dependency_overrides[database.get_session] = sqlite_session
    # No "with" block: the app lifespan would try to reach PostgreSQL.
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()
