import asyncio
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import engine, Base, async_session
from app.routers import services, alerts, graph, ws

logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

_bg_task = None


async def seed_database():
    """Seed with default services if empty."""
    from sqlalchemy import select, text
    from app.models import Service, ServiceDependency

    # Real apps
    SERVICES = [
        {"name": "trackbing-vercel", "display_name": "TrackBing (Vercel)", "tier": "critical", "service_type": "vercel"},
        {"name": "lakbay-vercel", "display_name": "Lakbay (Vercel)", "tier": "critical", "service_type": "vercel"},
        {"name": "genesis-vercel", "display_name": "Genesis Frontend (Vercel)", "tier": "critical", "service_type": "vercel"},
        {"name": "trackbing-supabase", "display_name": "TrackBing DB (Supabase)", "tier": "critical", "service_type": "supabase"},
        {"name": "lakbay-supabase", "display_name": "Lakbay DB (Supabase)", "tier": "critical", "service_type": "supabase"},
        {"name": "genesis-render", "display_name": "Genesis Backend (Render)", "tier": "critical", "service_type": "render"},
    ]
    DEPS = [
        # TrackBing: frontend -> database
        ("trackbing-vercel", "trackbing-supabase", "calls"),
        # Lakbay: frontend -> database
        ("lakbay-vercel", "lakbay-supabase", "calls"),
        # Genesis: frontend -> backend -> (external DB on Render)
        ("genesis-vercel", "genesis-render", "calls"),
    ]

    async with async_session() as db:
        result = await db.execute(select(Service).limit(1))
        if result.scalar_one_or_none():
            logger.info("Database already seeded")
            return

        svc_map = {}
        for data in SERVICES:
            svc = Service(**data)
            db.add(svc)
            svc_map[data["name"]] = svc
        await db.flush()

        for src, tgt, dep_type in DEPS:
            dep = ServiceDependency(
                source_service_id=svc_map[src].id,
                target_service_id=svc_map[tgt].id,
                dependency_type=dep_type,
            )
            db.add(dep)
        await db.commit()
        logger.info(f"Seeded {len(SERVICES)} services and {len(DEPS)} dependencies")


async def metric_collection_loop():
    """Background loop that collects metrics every 15 seconds (replaces Celery in local mode)."""
    from app.services.metric_collector import collect_all_metrics
    from app.services.alert_service import check_and_create_alert, auto_resolve_alerts
    from app.models import Service
    from sqlalchemy import select

    await asyncio.sleep(3)  # Wait for startup
    logger.info("Starting background metric collection loop (every 15s)")

    while True:
        try:
            async with async_session() as db:
                snapshots = await collect_all_metrics(db)
                logger.info(f"Collected {len(snapshots)} snapshots")

                # Check alerts
                result = await db.execute(select(Service))
                svc_list = result.scalars().all()
                svc_by_id = {s.id: s for s in svc_list}

                for snap in snapshots:
                    svc = svc_by_id.get(snap.service_id)
                    if svc and snap.anomaly_score is not None:
                        await check_and_create_alert(db, svc, snap)
                        await auto_resolve_alerts(db, svc, snap.anomaly_score)
        except Exception as e:
            logger.error(f"Metric collection error: {e}")

        await asyncio.sleep(15)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _bg_task
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_database()

    if settings.use_local_mode:
        _bg_task = asyncio.create_task(metric_collection_loop())

    yield

    # Shutdown
    if _bg_task:
        _bg_task.cancel()
        try:
            await _bg_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Health Brain API",
    description="ML-powered infrastructure health monitoring",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(services.router)
app.include_router(alerts.router)
app.include_router(graph.router)
app.include_router(ws.router)


@app.get("/")
async def root():
    return {"service": "health-brain", "status": "running", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}
