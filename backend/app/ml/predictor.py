import logging

import numpy as np
from scipy.optimize import curve_fit

logger = logging.getLogger(__name__)


def predict_ttf(score_history: list[float], failure_threshold: float = 95.0) -> float | None:
    """
    Fit an exponential growth curve to recent anomaly scores.
    Returns predicted minutes until failure, or None if stable/declining.
    """
    if len(score_history) < 10:
        return None

    recent = score_history[-10:]
    if recent[-1] <= recent[0]:
        return None

    def exp_growth(t, a, b, c):
        return a * np.exp(b * t) + c

    try:
        t = np.arange(len(score_history), dtype=float)
        # Each point is ~15 seconds apart
        t_minutes = t * 0.25

        popt, _ = curve_fit(
            exp_growth, t_minutes, score_history,
            p0=[1, 0.01, score_history[0]], maxfev=5000
        )
        a, b, c = popt
        if b <= 0 or a <= 0:
            return None

        t_failure = np.log((failure_threshold - c) / a) / b
        current_t = t_minutes[-1]
        minutes_remaining = t_failure - current_t

        if 0 < minutes_remaining < 1440:
            return round(float(minutes_remaining), 1)
    except Exception:
        pass

    return None
