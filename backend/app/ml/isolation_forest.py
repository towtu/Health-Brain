import os
import logging

import numpy as np
import joblib
from sklearn.ensemble import IsolationForest

from app.config import settings

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Isolation Forest-based anomaly detector for service metrics."""

    def __init__(self, service_name: str):
        self.service_name = service_name
        self.model: IsolationForest | None = None
        self.feature_names: list[str] = []
        self._score_mean: float = 0.0
        self._score_std: float = 1.0
        self._model_path = os.path.join(settings.model_weights_dir, f"if_{service_name}.joblib")
        self._load_model()

    def _load_model(self):
        if os.path.exists(self._model_path):
            try:
                data = joblib.load(self._model_path)
                self.model = data["model"]
                self.feature_names = data["feature_names"]
                self._score_mean = data.get("score_mean", 0.0)
                self._score_std = data.get("score_std", 1.0)
                logger.info(f"Loaded IF model for {self.service_name} (mean={self._score_mean:.4f}, std={self._score_std:.4f})")
            except Exception as e:
                logger.warning(f"Failed to load IF model for {self.service_name}: {e}")

    def train(self, metric_rows: list[dict]) -> dict:
        """Train on historical metric snapshots. Each row is a metrics dict."""
        if len(metric_rows) < 50:
            logger.warning(f"Not enough data to train IF for {self.service_name}: {len(metric_rows)} rows")
            return {"status": "insufficient_data", "rows": len(metric_rows)}

        self.feature_names = sorted(metric_rows[0].keys())
        X = np.array([[row.get(f, 0.0) for f in self.feature_names] for row in metric_rows])

        self.model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
        self.model.fit(X)

        scores = self.model.decision_function(X)
        self._score_mean = float(scores.mean())
        self._score_std = float(scores.std()) or 1.0

        os.makedirs(os.path.dirname(self._model_path), exist_ok=True)
        joblib.dump({
            "model": self.model,
            "feature_names": self.feature_names,
            "score_mean": self._score_mean,
            "score_std": self._score_std,
        }, self._model_path)

        logger.info(f"Trained IF for {self.service_name}, score range: [{scores.min():.3f}, {scores.max():.3f}], mean={self._score_mean:.4f}, std={self._score_std:.4f}")
        return {"status": "trained", "rows": len(metric_rows), "score_range": [float(scores.min()), float(scores.max())]}

    def score(self, metrics: dict) -> float:
        """Score a single metrics snapshot. Returns 0-100 (0=normal, 100=anomalous)."""
        if self.model is None:
            return 0.0

        features = np.array([[metrics.get(f, 0.0) for f in self.feature_names]])
        raw_score = self.model.decision_function(features)[0]

        # Isolation Forest decision_function: negative = more anomalous
        # Normal data: raw ~ -0.005, anomalous: ~ -0.09, extreme: ~ -0.18
        # Map so normal -> ~5, threshold(70) at ~ -0.10, extreme -> 100
        normalized = max(0.0, min(100.0, (-raw_score - 0.003) * 700.0))
        return round(normalized, 2)

    def get_contributing_metrics(self, metrics: dict, top_n: int = 3) -> list[str]:
        """Identify which metrics contribute most to the anomaly score."""
        if self.model is None:
            return []

        base_score = self.score(metrics)
        contributions = {}

        for feature in self.feature_names:
            modified = metrics.copy()
            # Replace with a neutral value (mean of training data approximation)
            modified[feature] = 0.0
            new_score = self.score(modified)
            contributions[feature] = abs(base_score - new_score)

        sorted_features = sorted(contributions, key=contributions.get, reverse=True)
        return sorted_features[:top_n]
