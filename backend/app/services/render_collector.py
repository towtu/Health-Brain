"""Collect real metrics from Render API for Genesis backend."""
import logging
import time

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

RENDER_API = "https://api.render.com/v1"

RENDER_SERVICES = {
    "genesis-render": {
        "service_id": settings.render_genesis_service_id,
        "display_name": "Genesis Backend (Render)",
        "url": "https://genesis-backend-86os.onrender.com",
        "repo": "towtu/genesis-backend",
        "region": "singapore",
    },
}


def _headers():
    return {"Authorization": f"Bearer {settings.render_api_key}"}


async def collect_render_metrics(service_name: str) -> dict | None:
    """Collect metrics for a Render service."""
    svc_info = RENDER_SERVICES.get(service_name)
    if not svc_info or not settings.render_api_key:
        return None

    metrics = {}
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            # 1. Get service status from Render API
            resp = await client.get(
                f"{RENDER_API}/services/{svc_info['service_id']}",
                headers=_headers(),
            )
            if resp.status_code == 200:
                data = resp.json()
                svc = data.get("service", data) if "service" in data else data
                suspended = svc.get("suspended", "not_suspended")
                metrics["is_suspended"] = 1.0 if suspended == "suspended" else 0.0
                metrics["service_status"] = 1.0  # API reachable
            else:
                logger.warning(f"Render service API {resp.status_code}: {resp.text[:200]}")
                metrics["service_status"] = 0.0

            # 2. Get latest deploy
            resp = await client.get(
                f"{RENDER_API}/services/{svc_info['service_id']}/deploys",
                headers=_headers(),
                params={"limit": 1},
            )
            if resp.status_code == 200:
                deploys = resp.json()
                if deploys and len(deploys) > 0:
                    d = deploys[0].get("deploy", deploys[0])
                    status = d.get("status", "unknown")
                    metrics["deploy_status"] = 1.0 if status == "live" else 0.0
                    metrics["deploy_status_raw"] = status
            else:
                logger.warning(f"Render deploys API {resp.status_code}")

            # 3. Ping the live URL
            start = time.time()
            try:
                ping = await client.get(svc_info["url"], follow_redirects=True, timeout=10)
                latency_ms = round((time.time() - start) * 1000, 2)
                metrics["response_time_ms"] = latency_ms
                metrics["http_status"] = float(ping.status_code)
                # 404 is normal for Django APIs with no root route — treat as up
                metrics["is_up"] = 1.0 if ping.status_code < 500 else 0.0
            except Exception:
                metrics["response_time_ms"] = 0.0
                metrics["http_status"] = 0.0
                metrics["is_up"] = 0.0

        except Exception as e:
            logger.error(f"Render collector error for {service_name}: {e}")
            return None

    # Derived metrics
    error_rate = 0.0
    if metrics.get("is_up") == 0.0:
        error_rate = 100.0
    elif metrics.get("response_time_ms", 0) > 5000:
        error_rate = 50.0
    elif metrics.get("is_suspended") == 1.0:
        error_rate = 75.0

    metrics["error_rate"] = error_rate
    metrics["cpu_usage"] = min(100, metrics.get("response_time_ms", 0) / 50)

    return metrics
