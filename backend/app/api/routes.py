import io
import os 
import uuid 
from pathlib import Path

from fastapi import APIRouter,  File, UploadFile
from PIL import Image

from app import config, store
from app.errors import ApiError

from app.engines.metadata import analyze_metadata

router = APIRouter(prefix="/api/v1")

def _validate_image(data: bytes, declared_mime: str | None) -> str:
    """FR-1.1, FR-1.3, FR-1.5: Check actual image content."""

    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            img.verify()

    except Exception:
        raise ApiError(
            422,
            "invalid_image",
            "The file is corrupted or not a valid image."
        )

    if fmt not in config.ALLOWED_FORMATS:
        raise ApiError(
            422,
            "unsupported_format",
            "Only JPEG, PNG, and WebP formats are supported."
        )

    expected = config.ALLOWED_FORMATS[fmt]["mime"]

    if declared_mime and declared_mime != expected:
        raise ApiError(
            422,
            "content_mismatch",
            "The file content does not match the declared type."
        )

    return fmt

@router.post("/upload",status_code=201)
async def upload(file: UploadFile = File(...)):
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ApiError(413, "file_too_large", f"The file exceeds the maximum allowed size of {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    if not data:
        raise ApiError(422, "empty_file", "The uploaded file is empty.")
        
    fmt = _validate_image(data, file.content_type)

    session_id = str(uuid.uuid4())
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = config.UPLOAD_DIR / f"{uuid.uuid4().hex}{config.ALLOWED_FORMATS[fmt]['ext']}"
    path.write_bytes(data)

    store.create_session(
        session_id,
        path=str(path),
        original_filename=os.path.basename(file.filename or ""),
        format=fmt,
        size_bytes=len(data),
    )
    return {"session_id":session_id}

def _session_or_404(session_id: str) -> dict:
    session = store.get_session(session_id)
    if session is None:
        raise ApiError(404, "session_not_found", f"No session found with ID {session_id}.")
    return session



@router.get("/analyze/status/{session_id}")
def status(session_id: str):
    session = _session_or_404(session_id)
    return {"session_id": session_id, "status": session["status"]}

@router.delete("/sessions/{session_id}",status_code=204)
def delete_session(session_id: str):
    session = _session_or_404(session_id)
    Path(session["path"]).unlink(missing_ok=True)
    store.delete_session(session_id)


# Temporary development route
@router.get("/dev/metadata/{session_id}")
def dev_metadata(session_id: str):
    session = _session_or_404(session_id)
    return analyze_metadata(Path(session["path"]), 
session["original_filename"])