from datetime import datetime, timezone
from typing import Optional

_sessions: dict =  {}  

def create_session(session_id: str, **fields) -> dict:
    session = {
        "session_id": session_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "uploaded",
        **fields
    }
    _sessions[session_id] = session
    return session

def get_session(session_id: str) -> Optional[dict]:
    return _sessions.get(session_id)

def delete_session(session_id: str) -> Optional[dict]:
    return _sessions.pop(session_id, None)