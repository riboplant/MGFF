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
    allow_methods=["GET"],
    allow_headers=["*"],
)

from routers import flows, countries  # noqa: E402
app.include_router(flows.router, prefix="/api")
app.include_router(countries.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
