"""Collect real metrics from Vercel API for your apps."""
import logging
import time

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

VERCEL_API = "https://api.vercel.com"

# Your Vercel projects
VERCEL_PROJECTS = {
    "trackbing-vercel": {
        "project_name": "track-bing",
        "display_name": "TrackBing (Vercel)",
        "url": "https://track-bing.vercel.app",
        "repo": "towtu/TrackBing",
    },
    "lakbay-vercel": {
        "project_name": "lakbay",
        "display_name": "Lakbay (Vercel)",
        "url": "https://lakbay-eosin.vercel.app",
        "repo": "towtu/Lakbay",
    },
    "genesis-vercel": {
        "project_name": "genesis",
        "display_name": "Genesis Frontend (Vercel)",
        "url": "https://genesis-woad.vercel.app",
        "repo": "towtu/genesis-frontend",
    },
}


def _headers():
    return {"Authorization": f"Bearer {settings.vercel_token}"}


async def collect_vercel_metrics(service_name: str) -> dict | None:
    """Collect metrics for a Vercel project."""
    project_info = VERCEL_PROJECTS.get(service_name)
    if not project_info or not settings.vercel_token:
        return None

    metrics = {}
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            # 1. Get latest deployment status
            resp = await client.get(
                f"{VERCEL_API}/v6/deployments",
                headers=_headers(),
                params={"projectId": project_info["project_name"], "limit": 1, "target": "production"},
            )
            if resp.status_code == 200:
                deploys = resp.json().get("deployments", [])
                if deploys:
                    d = deploys[0]
                    metrics["deploy_state"] = 1.0 if d.get("readyState") == "READY" else 0.0
                    metrics["deploy_age_hours"] = round(
                        (time.time() * 1000 - d.get("createdAt", 0)) / 3600000, 1
                    )
                else:
                    metrics["deploy_state"] = 0.0
                    metrics["deploy_age_hours"] = 0.0
            else:
                logger.warning(f"Vercel deployments API {resp.status_code} for {service_name}")

            # 2. Ping the live URL to measure response time
            start = time.time()
            try:
                ping = await client.get(project_info["url"], follow_redirects=True, timeout=10)
                latency_ms = round((time.time() - start) * 1000, 2)
                metrics["response_time_ms"] = latency_ms
                metrics["status_code"] = float(ping.status_code)
                metrics["is_up"] = 1.0 if ping.status_code < 400 else 0.0
            except Exception:
                metrics["response_time_ms"] = 0.0
                metrics["status_code"] = 0.0
                metrics["is_up"] = 0.0

            # 3. Get project info
            resp = await client.get(
                f"{VERCEL_API}/v9/projects/{project_info['project_name']}",
                headers=_headers(),
            )
            if resp.status_code == 200:
                proj = resp.json()
                targets = proj.get("targets", {})
                prod = targets.get("production", {})
                metrics["has_production"] = 1.0 if prod else 0.0
            else:
                logger.warning(f"Vercel project API {resp.status_code} for {service_name}")

        except Exception as e:
            logger.error(f"Vercel collector error for {service_name}: {e}")
            return None

    # Derive a synthetic "health score" from metrics
    error_rate = 0.0
    if metrics.get("is_up") == 0.0:
        error_rate = 100.0
    elif metrics.get("response_time_ms", 0) > 3000:
        error_rate = 50.0
    elif metrics.get("response_time_ms", 0) > 1500:
        error_rate = 20.0

    metrics["error_rate"] = error_rate
    metrics["cpu_usage"] = min(100, metrics.get("response_time_ms", 0) / 50)  # Synthetic

    return metrics
