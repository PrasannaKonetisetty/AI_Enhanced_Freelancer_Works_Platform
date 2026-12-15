from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import text
from app.database.connection import Base, engine
from app.models import models
from app.routes import auth, freelancer, client, projects, applications, portfolio
from app.routes import genai, agentic

app = FastAPI(title="AI-Enhanced Freelancer Works Platform", version="2.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    # Lightweight additive migration for existing Phase 1 PostgreSQL databases.
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE freelancer_profiles ADD COLUMN IF NOT EXISTS preferred_categories TEXT NOT NULL DEFAULT ''"
            ))
            connection.execute(text(
                "ALTER TABLE freelancer_profiles ADD COLUMN IF NOT EXISTS budget_min NUMERIC(10,2)"
            ))
            connection.execute(text(
                "ALTER TABLE freelancer_profiles ADD COLUMN IF NOT EXISTS budget_max NUMERIC(10,2)"
            ))

for router in (auth.router, freelancer.router, client.router, projects.router,
               applications.router, portfolio.router, genai.router, agentic.router):
    app.include_router(router, prefix="/api")

FRONTEND_DIR = PROJECT_ROOT / "Frontend"
if FRONTEND_DIR.exists():
    for folder in ("assets", "css", "js", "freelancer", "client"):
        path = FRONTEND_DIR / folder
        if path.exists():
            app.mount(f"/{folder}", StaticFiles(directory=path, html=folder in {"freelancer", "client"}), name=f"{folder}_files")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND_DIR / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "service": "freelancer-platform-phase2"}
