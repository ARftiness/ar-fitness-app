from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import redis.asyncio as aioredis

from app.config import get_settings
from app.api import events, contracts, predictions, intelligence, alerts

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.state.redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    yield
    # Shutdown
    await app.state.redis.close()


app = FastAPI(
    title="RECON - Disaster Response Procurement Intelligence",
    description="Correlates real-time disaster events with government procurement opportunities",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.cors_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(events.router, prefix="/api/v1", tags=["events"])
app.include_router(contracts.router, prefix="/api/v1", tags=["contracts"])
app.include_router(predictions.router, prefix="/api/v1", tags=["predictions"])
app.include_router(intelligence.router, prefix="/api/v1", tags=["intelligence"])
app.include_router(alerts.router, prefix="/api/v1", tags=["alerts"])


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "recon-api"}


@app.get("/ready")
async def readiness_check():
    from sqlalchemy import text
    from app.database import async_session

    checks = {"database": False, "redis": False}
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
            checks["database"] = True
    except Exception:
        pass

    try:
        await app.state.redis.ping()
        checks["redis"] = True
    except Exception:
        pass

    all_ready = all(checks.values())
    return {"status": "ready" if all_ready else "degraded", "checks": checks}
