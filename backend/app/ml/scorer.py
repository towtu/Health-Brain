import logging
from collections import defaultdict

from app.ml.isolation_forest import AnomalyDetector

logger = logging.getLogger(__name__)

# In-memory score history for temporal smoothing
_score_history: dict[str, list[float]] = defaultdict(list)
_detectors: dict[str, AnomalyDetector] = {}

SMOOTHING_WINDOW = 12  # 12 x 15s = 3 minutes


def get_detector(service_name: str) -> AnomalyDetector:
    if service_name not in _detectors:
        _detectors[service_name] = AnomalyDetector(service_name)
    return _detectors[service_name]


def smooth_score(current_score: float, history: list[float], window: int = SMOOTHING_WINDOW) -> float:
    """Smooth anomaly scores to reduce false positives from transient spikes."""
    all_scores = history[-window:] + [current_score]
    return round(sum(all_scores) / len(all_scores), 2)


def rule_based_score(metrics: dict) -> tuple[float, list[str]]:
    """
    Score based on actual metric values when no ML model is available.
    Works for Vercel, Supabase, and Render metrics.
    Returns (score 0-100, list of contributing metric names).
    """
    score = 0.0
    contributors = []

    # --- Uptime checks ---
    for key in ("is_up", "rest_is_up", "auth_is_up", "storage_is_up"):
        if key in metrics and metrics[key] == 0.0:
            score += 40.0
            contributors.append(key)

    # --- HTTP status codes (only 5xx is a real problem; 404 is normal for APIs) ---
    for key in ("status_code", "http_status", "rest_status_code"):
        val = metrics.get(key)
        if val is not None:
            if val >= 500:
                score += 30.0
                contributors.append(key)

    # --- Response time (ms) ---
    for key in ("response_time_ms", "rest_response_time_ms", "avg_latency_ms"):
        val = metrics.get(key)
        if val is not None:
            if val > 5000:
                score += 35.0
                contributors.append(key)
            elif val > 3000:
                score += 20.0
                contributors.append(key)
            elif val > 1500:
                score += 10.0
                contributors.append(key)
            elif val > 800:
                score += 5.0

    # --- Deploy state ---
    if metrics.get("deploy_state") == 0.0:
        score += 15.0
        contributors.append("deploy_state")
    if metrics.get("deploy_status") == 0.0:
        score += 15.0
        contributors.append("deploy_status")

    # --- Suspended (Render) ---
    if metrics.get("is_suspended") == 1.0:
        score += 40.0
        contributors.append("is_suspended")

    # --- Error rate ---
    error_rate = metrics.get("error_rate")
    if error_rate is not None:
        if error_rate >= 50:
            score += 30.0
            contributors.append("error_rate")
        elif error_rate >= 20:
            score += 15.0
            contributors.append("error_rate")
        elif error_rate >= 5:
            score += 5.0

    # --- Supabase sub-services down ---
    services_up = metrics.get("services_up_count")
    if services_up is not None and services_up < 3:
        score += (3 - services_up) * 15.0
        contributors.append("services_up_count")

    return min(100.0, score), contributors[:3]


def compute_anomaly_score(service_name: str, service_tier: str, metrics: dict) -> dict:
    """
    Run the full scoring pipeline for a service.
    Uses ML model if trained, otherwise falls back to rule-based scoring.
    """
    detector = get_detector(service_name)

    if detector.model is not None:
        # ML-based scoring
        if_score = detector.score(metrics)
        contributing = detector.get_contributing_metrics(metrics)
        score_source = "isolation_forest"
    else:
        # Rule-based scoring for real services without trained models
        if_score, contributing = rule_based_score(metrics)
        score_source = "rule_based"

    # Temporal smoothing
    history = _score_history[service_name]
    smoothed = smooth_score(if_score, history)
    history.append(if_score)
    if len(history) > SMOOTHING_WINDOW * 2:
        _score_history[service_name] = history[-SMOOTHING_WINDOW * 2:]

    # Determine health status
    if smoothed < 15:
        health_status = "healthy"
    elif smoothed < 40:
        health_status = "degraded"
    elif smoothed < 70:
        health_status = "warning"
    else:
        health_status = "critical"

    return {
        "anomaly_score": smoothed,
        "health_status": health_status,
        "contributing_metrics": contributing,
        "raw_if_score": if_score,
        "details": {
            "score_source": score_source,
            "raw_score": if_score,
            "smoothed_score": smoothed,
            "contributing_metrics": contributing,
        },
    }
