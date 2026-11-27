"""Generate the labelled demo data and train/evaluate regression pipelines."""

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "dataset" / "house_prices.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "saved_model"
FEATURES = [
    "city",
    "area_sqft",
    "bedrooms",
    "bathrooms",
    "floors",
    "age_years",
    "parking",
    "property_type",
    "distance_km",
    "nearby_facilities",
]
CATEGORICAL_FEATURES = ["city", "property_type"]
NUMERIC_FEATURES = [feature for feature in FEATURES if feature not in CATEGORICAL_FEATURES]
CITIES = {
    "Ahmedabad": 5700,
    "Bengaluru": 9200,
    "Chennai": 8200,
    "Delhi": 11000,
    "Hyderabad": 7800,
    "Jaipur": 5900,
    "Kolkata": 6800,
    "Mumbai": 14500,
    "Pune": 8500,
}
PROPERTY_TYPES = ["Apartment", "Independent House", "Villa"]


def generate_synthetic_dataset(path=DATASET_PATH, rows=2400, seed=42):
    """Write a reproducible, explicitly synthetic Indian property dataset."""
    rng = np.random.default_rng(seed)
    cities = rng.choice(list(CITIES), size=rows)
    area = rng.integers(350, 6001, size=rows)
    bedrooms = np.clip(np.rint(area / 650 + rng.normal(0.5, 0.8, rows)), 1, 8).astype(int)
    bathrooms = np.clip(bedrooms + rng.integers(-1, 2, rows), 1, 8).astype(int)
    floors = rng.integers(1, 8, size=rows)
    age = rng.integers(0, 51, size=rows)
    parking = rng.integers(0, 2, size=rows)
    property_type = rng.choice(PROPERTY_TYPES, size=rows, p=[0.58, 0.29, 0.13])
    distance = np.round(rng.uniform(0.5, 35, size=rows), 1)
    facilities = rng.integers(0, 16, size=rows)

    type_premium = np.select(
        [property_type == "Independent House", property_type == "Villa"],
        [1.08, 1.18],
        default=1.0,
    )
    city_rate = np.array([CITIES[city] for city in cities], dtype=float)
    location_factor = np.clip(1.13 - distance * 0.009 + facilities * 0.008, 0.65, 1.45)
    price = (
        area
        * city_rate
        * type_premium
        * location_factor
        * (1 + parking * 0.035)
        * np.maximum(0.68, 1 - age * 0.0035)
        + bedrooms * 180000
        + bathrooms * 115000
        + floors * 35000
        + rng.normal(0, 0.075, rows) * area * city_rate
    )
    data = pd.DataFrame(
        {
            "dataset_type": "synthetic demonstration data",
            "city": cities,
            "area_sqft": area,
            "bedrooms": bedrooms,
            "bathrooms": bathrooms,
            "floors": floors,
            "age_years": age,
            "parking": parking,
            "property_type": property_type,
            "distance_km": distance,
            "nearby_facilities": facilities,
            "price_inr": np.maximum(price, 100000).round(2),
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(path, index=False)
    return data


def build_pipeline(model):
    categorical = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    numeric = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    preprocessing = ColumnTransformer(
        transformers=[
            ("categorical", categorical, CATEGORICAL_FEATURES),
            ("numeric", numeric, NUMERIC_FEATURES),
        ]
    )
    return Pipeline([("preprocessing", preprocessing), ("regressor", model)])


def evaluate(y_true, y_pred):
    mse = mean_squared_error(y_true, y_pred)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": float(mse),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def train(dataset_path=DATASET_PATH, output_dir=OUTPUT_DIR, generate_synthetic=False):
    if generate_synthetic:
        data = generate_synthetic_dataset(dataset_path)
    elif not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {dataset_path}. Run with --generate-synthetic "
            "to create the labelled demonstration dataset."
        )
    else:
        data = pd.read_csv(dataset_path)

    missing_columns = set(FEATURES + ["price_inr"]) - set(data.columns)
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_columns)}")
    data = data.dropna(subset=["price_inr"])
    data["price_inr"] = pd.to_numeric(data["price_inr"], errors="coerce")
    data = data.dropna(subset=["price_inr"])
    if len(data) < 20:
        raise ValueError("At least 20 rows with valid prices are required for training.")

    X = data[FEATURES].copy()
    X["parking"] = pd.to_numeric(X["parking"], errors="coerce")
    for column in NUMERIC_FEATURES:
        X[column] = pd.to_numeric(X[column], errors="coerce")
    y = data["price_inr"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    candidates = {
        "Linear Regression": build_pipeline(LinearRegression()),
        "Random Forest Regressor": build_pipeline(
            RandomForestRegressor(
                n_estimators=180,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1,
            )
        ),
    }
    metrics = {}
    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        metrics[name] = evaluate(y_test, pipeline.predict(X_test))

    best_name = max(metrics, key=lambda name: (metrics[name]["r2"], -metrics[name]["rmse"]))
    output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": candidates[best_name],
            "model_name": best_name,
            "features": FEATURES,
        },
        output_dir / "house_price_model.joblib",
    )
    report = {
        "dataset_type": "synthetic demonstration data"
        if generate_synthetic
        else "user-provided dataset",
        "dataset_rows": int(len(data)),
        "training_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "selected_model": best_name,
        "metrics": metrics,
    }
    (output_dir / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--generate-synthetic",
        action="store_true",
        help="Create the documented synthetic CSV before training.",
    )
    args = parser.parse_args()
    try:
        report = train(generate_synthetic=args.generate_synthetic)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Training failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
