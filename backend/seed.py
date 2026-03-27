"""Seed the database with default mock services and dependencies."""
import asyncio
from app.database import async_session, engine, Base
from app.models import Service, ServiceDependency


SERVICES = [
    {"name": "trackbing-vercel", "display_name": "TrackBing (Vercel)", "tier": "critical", "service_type": "vercel"},
    {"name": "lakbay-vercel", "display_name": "Lakbay (Vercel)", "tier": "critical", "service_type": "vercel"},
    {"name": "genesis-vercel", "display_name": "Genesis Frontend (Vercel)", "tier": "critical", "service_type": "vercel"},
    {"name": "trackbing-supabase", "display_name": "TrackBing DB (Supabase)", "tier": "critical", "service_type": "supabase"},
    {"name": "lakbay-supabase", "display_name": "Lakbay DB (Supabase)", "tier": "critical", "service_type": "supabase"},
    {"name": "genesis-render", "display_name": "Genesis Backend (Render)", "tier": "critical", "service_type": "render"},
]

DEPENDENCIES = [
    ("trackbing-vercel", "trackbing-supabase", "calls"),
    ("lakbay-vercel", "lakbay-supabase", "calls"),
    ("genesis-vercel", "genesis-render", "calls"),
]


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as db:
        # Check if already seeded
        from sqlalchemy import select
        result = await db.execute(select(Service).limit(1))
        if result.scalar_one_or_none():
            print("Database already seeded.")
            return

        # Create services
        svc_map = {}
        for data in SERVICES:
            svc = Service(**data)
            db.add(svc)
            svc_map[data["name"]] = svc

        await db.flush()

        # Create dependencies
        for source_name, target_name, dep_type in DEPENDENCIES:
            dep = ServiceDependency(
                source_service_id=svc_map[source_name].id,
                target_service_id=svc_map[target_name].id,
                dependency_type=dep_type,
            )
            db.add(dep)

        await db.commit()
        print(f"Seeded {len(SERVICES)} services and {len(DEPENDENCIES)} dependencies.")


if __name__ == "__main__":
    asyncio.run(seed())
