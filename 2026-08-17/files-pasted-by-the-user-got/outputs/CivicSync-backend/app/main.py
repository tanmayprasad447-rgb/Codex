from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401 - loads every model before metadata creation
from app.core.config import get_settings
from app.database import Base, engine
from app.routes import ai, assignments, auth, complaints, dashboard, escalations, officials
from app.seed import seed_demo_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.seed_demo_data and settings.environment != "production":
        from app.database import SessionLocal

        with SessionLocal() as session:
            seed_demo_data(session)
    yield


app = FastAPI(
    title="CivicSync API",
    version="0.1.0",
    description="Civic infrastructure monitoring and accountability API. AI recommendations are transparent, reviewable rules until a verified model is integrated.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(officials.router)
app.include_router(assignments.router)
app.include_router(ai.router)
app.include_router(dashboard.router)
app.include_router(escalations.router)


@app.get("/", tags=["health"])
def root() -> dict[str, str]:
    return {"service": "CivicSync API", "status": "online", "data_notice": "No live government data is connected by default."}


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.environment}
