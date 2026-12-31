"""AYUVIA API entry point."""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.modules.admin.knowledge import router as admin_knowledge_router
from app.modules.admin.router import router as admin_router
from app.modules.admin.sources import router as admin_sources_router
from app.modules.appointments.router import router as appointments_router
from app.modules.auth.router import router as auth_router
from app.modules.conditions.router import router as conditions_router
from app.modules.doctors.router import router as doctors_router
from app.modules.hospitals.router import router as hospitals_router
from app.modules.medical_content.router import router as articles_router
from app.modules.medicines.router import router as medicines_router
from app.modules.patients.router import router as patients_router
from app.modules.specialties.router import router as specialties_router
from app.modules.symptom_checker.router import router as symptom_checker_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("ayuvia")

settings = get_settings()
settings.validate_for_runtime()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Healthcare discovery, appointments and reviewed health information for India.",
    docs_url="/docs",
    openapi_url="/api/v1/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "Accept-Language"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    # Log the type and path only; request bodies may hold personal or health information.
    log.error("Unhandled %s on %s %s", type(exc).__name__, request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong. Please try again."})


API = "/api/v1"
for r in (auth_router, patients_router, specialties_router, doctors_router, hospitals_router,
          appointments_router, articles_router, conditions_router, medicines_router, symptom_checker_router,
          admin_router, admin_knowledge_router, admin_sources_router):
    app.include_router(r, prefix=API)


@app.get(f"{API}/health", tags=["meta"])
def health() -> dict:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get(f"{API}/meta", tags=["meta"])
def meta() -> dict:
    return {
        "name": "AYUVIA",
        "environment": settings.environment,
        "demo_data": settings.environment != "production",
        "languages": ["en", "hi"],
        "emergency_numbers": {"national_emergency": "112", "ambulance": "108", "mother_child_ambulance": "102",
                              "tele_manas_mental_health": "14416"},
    }
