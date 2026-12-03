
import json
import urllib.request
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "glucose_sequences.npz"
API_URL = "http://127.0.0.1:8000/api/glucose/predict"

# Load one real, held-out test window.
with np.load(DATA_PATH) as data:
    history = (
        data["X_test"][0] * data["feature_std"]
        + data["feature_mean"]
    )

# Send raw values; the API applies the training scaler.
payload = {
    "history": history.tolist()
}

request = urllib.request.Request(
    API_URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))

    print("API prediction request: PASS")
    print("Forecast horizons:", result["forecast_minutes"])
    print("Predicted glucose:", result["predicted_glucose"])
    print("Units:", result.get("units", "Not specified"))
    print("Status:", result.get("status", "Not specified"))

    assert len(result["forecast_minutes"]) == 12
    assert len(result["predicted_glucose"]) == 12
    assert np.isfinite(result["predicted_glucose"]).all()

    print("Output validation: PASS")

except Exception as exc:
    print("API prediction test: FAILED")
    print(type(exc).__name__ + ":", exc)
    raise
