import os

from fastapi.testclient import TestClient

from app import config, store
from app.main import app 
from tests.conftest import image_bytes

client = TestClient(app)

def upload(data,name="photo.jpg",mime="image/jpeg"):
    return client.post(
        "/api/v1/upload",
        files={"file": (name, data, mime)}
    )

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_upload_valid_jpeg():
    r = upload(image_bytes())
    assert r.status_code == 201
    sid = r.json()["session_id"]
    assert store.get_session(sid)["format"] == "JPEG"
    assert client.get(f"/api/v1/analyze/status/{sid}").json()["status"] == "uploaded"

def test_upload_files_gets_a_random_name():
    sid = upload(image_bytes(), name="../../evil name.jpg").json()["session_id"]
    saved = store.get_session(sid)["path"]
    assert "evil" not in saved
    assert store.get_session(sid)["original_filename"] == "evil name.jpg"

def test_upload_png_and_webp():
    assert upload(image_bytes(fmt="PNG"), "a.png", "image/png").status_code == 201
    assert upload(image_bytes(fmt="WEBP"), "a.webp", 
"image/webp").status_code == 201
def test_rejects_corrupted_file():
    r = upload(b"this is not an image")
    assert r.status_code == 422
    assert r.json()["error_code"] == "invalid_image"
    assert set(r.json()) == {"error_code", "message", "session_id"}
def test_rejects_unsupported_format():
    r = upload(image_bytes(fmt="GIF"), "a.gif", "image/gif")
    assert r.status_code == 422
    assert r.json()["error_code"] == "unsupported_format"
def test_rejects_disguised_file():
    # a PNG sent with a JPEG name and type
    r = upload(image_bytes(fmt="PNG"), "a.jpg", "image/jpeg")
    assert r.status_code == 422
    assert r.json()["error_code"] == "content_mismatch"

def test_rejects_too_large(monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 1000)
    r = upload(image_bytes(size=(600, 600)))
    assert r.status_code == 413

def test_unknown_session_is_404():
    r = client.get("/api/v1/analyze/status/does-not-exist")
    assert r.status_code == 404
    assert r.json()["error_code"] == "session_not_found"

def test_delete_session_removes_file():
    sid = upload(image_bytes()).json()["session_id"]
    path = store.get_session(sid)["path"]
    assert os.path.exists(path)
    assert client.delete(f"/api/v1/sessions/{sid}").status_code == 204
    assert store.get_session(sid) is None
    assert not os.path.exists(path)