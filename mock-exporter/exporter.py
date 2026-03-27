"""
Mock metrics exporter that generates realistic fake infrastructure metrics.
Each service has cpu_usage, memory_usage, request_latency_p99, error_rate, request_rate.
Periodically injects anomalies to test the ML pipeline.
"""
import math
import random
import time
import threading

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Mock Exporter")

# Default services with baseline metrics
SERVICES = {
    "auth-service": {
        "cpu_usage": 25.0, "memory_usage": 512.0,
        "request_latency_p99": 45.0, "error_rate": 0.5, "request_rate": 120.0,
    },
    "payments-service": {
        "cpu_usage": 35.0, "memory_usage": 768.0,
        "request_latency_p99": 80.0, "error_rate": 0.2, "request_rate": 60.0,
    },
    "api-gateway": {
        "cpu_usage": 40.0, "memory_usage": 640.0,
        "request_latency_p99": 30.0, "error_rate": 0.3, "request_rate": 500.0,
    },
    "user-service": {
        "cpu_usage": 20.0, "memory_usage": 384.0,
        "request_latency_p99": 35.0, "error_rate": 0.1, "request_rate": 200.0,
    },
    "notification-service": {
        "cpu_usage": 15.0, "memory_usage": 256.0,
        "request_latency_p99": 25.0, "error_rate": 0.8, "request_rate": 80.0,
    },
    "worker-service": {
        "cpu_usage": 55.0, "memory_usage": 1024.0,
        "request_latency_p99": 200.0, "error_rate": 1.0, "request_rate": 30.0,
    },
}

# Active anomalies: {service_name: {metric, start_time, ramp_minutes, target_value, baseline}}
_active_anomalies: dict[str, dict] = {}
_lock = threading.Lock()


def _noise(base: float, pct: float = 0.1) -> float:
    """Add realistic noise to a metric."""
    return base * (1 + random.gauss(0, pct))


def _time_pattern(base: float) -> float:
    """Add time-of-day pattern (sinusoidal)."""
    hour_frac = (time.time() % 86400) / 86400
    pattern = math.sin(hour_frac * 2 * math.pi) * 0.15
    return base * (1 + pattern)


def _get_anomaly_multiplier(service_name: str, metric_name: str) -> float:
    """Get the current anomaly effect for a service's metric."""
    with _lock:
        anomaly = _active_anomalies.get(service_name)
        if not anomaly or anomaly["metric"] != metric_name:
            return 1.0

        elapsed = (time.time() - anomaly["start_time"]) / 60.0
        ramp = anomaly["ramp_minutes"]

        if elapsed >= ramp * 2:
            # Anomaly resolves after 2x ramp time
            del _active_anomalies[service_name]
            return 1.0

        progress = min(1.0, elapsed / ramp)
        target_ratio = anomaly["target_value"] / anomaly["baseline"]
        return 1.0 + (target_ratio - 1.0) * progress


def generate_metrics(service_name: str) -> dict:
    """Generate current metrics for a service."""
    baselines = SERVICES.get(service_name)
    if not baselines:
        return {}

    metrics = {}
    for metric, base in baselines.items():
        value = _time_pattern(base)
        value = _noise(value)
        multiplier = _get_anomaly_multiplier(service_name, metric)
        value *= multiplier
        # Clamp to reasonable ranges
        if metric == "cpu_usage":
            value = max(0.0, min(100.0, value))
        elif metric == "error_rate":
            value = max(0.0, min(100.0, value))
        elif metric in ("memory_usage", "request_latency_p99", "request_rate"):
            value = max(0.0, value)
        metrics[metric] = round(value, 2)

    return metrics


# Background anomaly injector
def _anomaly_injector():
    """Periodically inject random anomalies."""
    while True:
        time.sleep(random.randint(180, 420))  # Every 3-7 minutes
        service = random.choice(list(SERVICES.keys()))
        metric = random.choice(list(SERVICES[service].keys()))
        baseline = SERVICES[service][metric]

        # Ramp the metric to 2-5x its baseline
        target = baseline * random.uniform(2.0, 5.0)
        ramp = random.uniform(2.0, 5.0)

        with _lock:
            _active_anomalies[service] = {
                "metric": metric,
                "start_time": time.time(),
                "ramp_minutes": ramp,
                "target_value": target,
                "baseline": baseline,
            }


_injector_thread = threading.Thread(target=_anomaly_injector, daemon=True)
_injector_thread.start()


@app.get("/metrics/{service_name}")
async def get_metrics(service_name: str):
    """Return current metrics for a service."""
    if service_name not in SERVICES:
        return {"error": f"Unknown service: {service_name}"}
    return generate_metrics(service_name)


@app.get("/metrics")
async def get_all_metrics():
    """Return current metrics for all services."""
    return {name: generate_metrics(name) for name in SERVICES}


@app.get("/services")
async def list_services():
    """List all available mock services."""
    return list(SERVICES.keys())


class InjectRequest(BaseModel):
    service: str
    metric: str
    ramp_minutes: float = 5.0
    target_value: float


@app.post("/inject")
async def inject_anomaly(req: InjectRequest):
    """Manually inject an anomaly for demo purposes."""
    if req.service not in SERVICES:
        return {"error": f"Unknown service: {req.service}"}
    if req.metric not in SERVICES[req.service]:
        return {"error": f"Unknown metric: {req.metric}"}

    baseline = SERVICES[req.service][req.metric]
    with _lock:
        _active_anomalies[req.service] = {
            "metric": req.metric,
            "start_time": time.time(),
            "ramp_minutes": req.ramp_minutes,
            "target_value": req.target_value,
            "baseline": baseline,
        }

    return {"status": "injected", "service": req.service, "metric": req.metric}


@app.get("/anomalies")
async def list_anomalies():
    """List currently active anomalies."""
    with _lock:
        return {k: {**v, "elapsed_s": time.time() - v["start_time"]} for k, v in _active_anomalies.items()}


@app.get("/")
async def root():
    return {"service": "mock-exporter", "services": list(SERVICES.keys())}
