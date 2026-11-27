"""Load the trained regression pipeline and produce property estimates."""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd


class ModelArtifactError(RuntimeError):
    """Raised when a trained model artifact is missing or invalid."""


MODEL_PATH = Path(__file__).resolve().parent / "saved_model" / "house_price_model.joblib"


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.is_file():
        raise ModelArtifactError(
            "Trained model artifact is missing. Run "
            "`python machine_learning/train_model.py --generate-synthetic`."
        )
    try:
        artifact = joblib.load(MODEL_PATH)
    except (OSError, EOFError, ValueError) as exc:
        raise ModelArtifactError(f"Could not load trained model at {MODEL_PATH}.") from exc
    if not isinstance(artifact, dict) or not {"model", "model_name", "features"} <= artifact.keys():
        raise ModelArtifactError(f"Model artifact at {MODEL_PATH} has an invalid format.")
    return artifact


def predict_price(details):
    artifact = load_model()
    row = pd.DataFrame([{feature: details[feature] for feature in artifact["features"]}])
    estimate = float(artifact["model"].predict(row)[0])
    if estimate <= 0:
        raise RuntimeError("The trained model returned a non-positive estimate.")
    return estimate, artifact["model_name"]
