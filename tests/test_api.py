import os
import subprocess
import sys
from pathlib import Path

import jwt
import pytest

ROOT = Path(__file__).resolve().parent.parent

INGEST = "/api/v1/documents/ingest"
BODY = {"doc_id": "d1", "text": "synthetic text"}


def bearer(secret="test-only-secret-not-used-anywhere-else", **claims):
    return {"Authorization": "Bearer " + jwt.encode({"sub": "tester", **claims}, secret, algorithm="HS256")}


def test_ingest_without_token_is_rejected(client, queued):
    assert client.post(INGEST, json=BODY).status_code in (401, 403)
    assert queued == []


def test_ingest_with_wrong_signature_is_rejected(client, queued):
    headers = bearer(secret="some-other-secret-that-is-long-enough")
    assert client.post(INGEST, json=BODY, headers=headers).status_code == 401
    assert queued == []


def test_ingest_with_expired_token_is_rejected(client, queued):
    assert client.post(INGEST, json=BODY, headers=bearer(exp=1)).status_code == 401
    assert queued == []


def test_valid_ingest_is_accepted_and_queued(client, queued):
    response = client.post(INGEST, json=BODY, headers=bearer())
    assert response.status_code == 202
    assert response.json() == {"task_id": "task-1", "status": "PENDING"}
    assert queued == [("d1", "synthetic text")]


def test_stored_record_is_pending_and_holds_no_raw_text(client, queued):
    client.post(INGEST, json=BODY, headers=bearer())
    record = client.get("/api/v1/document/d1", headers=bearer()).json()
    assert record["status"] == "PENDING"
    assert record["sanitized_text"] is None
    assert "synthetic text" not in str(record)


def test_no_endpoint_hands_out_tokens(client):
    assert client.get("/api/v1/dev/generate-token").status_code == 404


@pytest.mark.parametrize("value", [None, ""])
def test_app_refuses_to_start_without_a_secret(value):
    env = {k: v for k, v in os.environ.items() if k != "JWT_SECRET"}
    if value is not None:
        env["JWT_SECRET"] = value
    code = "import sys, types; sys.modules['tasks'] = types.SimpleNamespace(mask_pii_document=None); import main"
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "JWT_SECRET is not set" in result.stderr
