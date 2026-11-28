from fastapi import Request
from fastapi.responses import JSONResponse

class ApiError(Exception):
    def __init__(self, status_code: int,error_code: str, message: str, session_id: str | None = None):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.session_id = session_id

async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.error_code,
            "message": exc.message,
            "session_id": exc.session_id
        },
    )   