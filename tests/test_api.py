import jwt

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
