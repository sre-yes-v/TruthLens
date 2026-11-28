from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.api.routes import router
from app.errors import ApiError, api_error_handler

app = FastAPI(title="TruthLens API", description="API for TruthLens application", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(ApiError, api_error_handler)
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok"}


