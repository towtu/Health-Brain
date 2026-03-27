"""Collect real metrics from Supabase for TrackBing and Lakbay."""
import logging
import time

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

SUPABASE_PROJECTS = {
    "trackbing-supabase": {
        "url": settings.supabase_trackbing_url,
        "anon_key": settings.supabase_trackbing_anon_key,
        "display_name": "TrackBing DB",
    },
    "lakbay-supabase": {
        "url": settings.supabase_lakbay_url,
        "anon_key": settings.supabase_lakbay_anon_key,
        "display_name": "Lakbay DB",
    },
}


async def collect_supabase_metrics(service_name: str) -> dict | None:
    """Collect metrics for a Supabase project by pinging its REST API."""
    project_info = SUPABASE_PROJECTS.get(service_name)
    if not project_info or not project_info["url"]:
        return None

    metrics = {}
    headers = {
        "apikey": project_info["anon_key"],
        "Authorization": f"Bearer {project_info['anon_key']}",
    }

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            # 1. Ping the REST API endpoint (response time = DB health indicator)
            start = time.time()
            resp = await client.get(
                f"{project_info['url']}/rest/v1/",
                headers=headers,
                follow_redirects=True,
            )
            latency_ms = round((time.time() - start) * 1000, 2)

            metrics["rest_response_time_ms"] = latency_ms
            metrics["rest_status_code"] = float(resp.status_code)
            metrics["rest_is_up"] = 1.0 if resp.status_code < 500 else 0.0

            # 2. Ping the auth endpoint
            start = time.time()
            resp = await client.get(
                f"{project_info['url']}/auth/v1/settings",
                headers={"apikey": project_info["anon_key"]},
            )
            auth_latency = round((time.time() - start) * 1000, 2)
            metrics["auth_response_time_ms"] = auth_latency
            metrics["auth_is_up"] = 1.0 if resp.status_code < 500 else 0.0

            # 3. Ping realtime/storage health
            start = time.time()
            resp = await client.get(
                f"{project_info['url']}/storage/v1/bucket",
                headers=headers,
            )
            storage_latency = round((time.time() - start) * 1000, 2)
            metrics["storage_response_time_ms"] = storage_latency
            metrics["storage_is_up"] = 1.0 if resp.status_code < 500 else 0.0

        except Exception as e:
            logger.error(f"Supabase collector error for {service_name}: {e}")
            metrics["rest_response_time_ms"] = 0.0
            metrics["rest_is_up"] = 0.0
            metrics["auth_is_up"] = 0.0
            metrics["storage_is_up"] = 0.0

    # Derived metrics
    avg_latency = (
        metrics.get("rest_response_time_ms", 0) +
        metrics.get("auth_response_time_ms", 0) +
        metrics.get("storage_response_time_ms", 0)
    ) / 3.0

    services_up = (
        metrics.get("rest_is_up", 0) +
        metrics.get("auth_is_up", 0) +
        metrics.get("storage_is_up", 0)
    )

    metrics["avg_latency_ms"] = round(avg_latency, 2)
    metrics["services_up_count"] = services_up
    metrics["error_rate"] = round((3.0 - services_up) / 3.0 * 100, 1)
    metrics["cpu_usage"] = min(100, avg_latency / 10)  # Synthetic health proxy

    return metrics
