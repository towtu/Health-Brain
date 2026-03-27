"""Bootstrap Isolation Forest models using synthetic data from the mock exporter."""
import httpx
import time
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app.ml.isolation_forest import AnomalyDetector
from app.config import settings

MOCK_URL = settings.mock_exporter_url
SAMPLES = 200  # Need at least 50


def main():
    print(f"Collecting {SAMPLES} samples from mock exporter at {MOCK_URL}...")
    service_data: dict[str, list[dict]] = {}

    for i in range(SAMPLES):
        resp = httpx.get(f"{MOCK_URL}/metrics")
        resp.raise_for_status()
        all_metrics = resp.json()

        for svc_name, metrics in all_metrics.items():
            if svc_name not in service_data:
                service_data[svc_name] = []
            service_data[svc_name].append(metrics)

        if (i + 1) % 50 == 0:
            print(f"  Collected {i + 1}/{SAMPLES} samples...")
        time.sleep(0.05)  # Small delay for metric variation

    print(f"\nTraining models for {len(service_data)} services...")
    os.makedirs(settings.model_weights_dir, exist_ok=True)

    for svc_name, rows in service_data.items():
        detector = AnomalyDetector(svc_name)
        result = detector.train(rows)
        print(f"  {svc_name}: {result}")

    print("\nDone! Models saved to", settings.model_weights_dir)


if __name__ == "__main__":
    main()
