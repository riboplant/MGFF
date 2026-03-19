from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Financial Flows API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

from routers import flows, countries  # noqa: E402

app.include_router(flows.router, prefix="/api")
app.include_router(countries.router, prefix="/api")

from services import db as _db  # noqa: E402
from services import cache as _cache  # noqa: E402


@app.post("/api/admin/reload")
def reload_data():
    # Dev-only endpoint — no authentication. Do NOT expose in production.
    # Guarded by APP_ENV check; returns 404 in any non-development environment.
    if os.getenv("APP_ENV", "development") != "development":
        from fastapi import HTTPException

        raise HTTPException(status_code=404)
    _db.reset()
    _cache.clear()
    return {"status": "reloaded"}


@app.get("/health")
def health():
    return {"status": "ok"}
