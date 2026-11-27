# HOMESCOUT — House Price Predictor

A responsive Django application that estimates an Indian property's price from ten property features. It includes accounts, private prediction history, an analytics dashboard, and a reproducible scikit-learn training pipeline.

> **Dataset and estimate note:** The included `dataset/house_prices.csv` is synthetic demonstration data, generated from a documented formula with random variation. It is not sourced from actual property listings or transactions. Estimates are educational outputs, not appraisals or financial advice.

## Requirements

- Python 3.10 or later (use a Python release supported by the installed scientific Python wheels)
- pip

## Install

Run these commands from the project root in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = (python -c "import secrets; print(secrets.token_urlsafe(48))")
```

If PowerShell prevents environment activation, allow it for the current terminal with `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again. Set a new `DJANGO_SECRET_KEY` each time you open a development terminal. Do not commit the key or use `DJANGO_DEBUG=true` in production.

## Train the model

Generate the included, clearly labelled 2,400-row synthetic dataset and train both algorithms:

```powershell
python machine_learning\train_model.py --generate-synthetic
```

The training pipeline handles missing values with imputers, one-hot encodes city and property type, splits data into training and test partitions, then evaluates Linear Regression and Random Forest Regressor using MAE, MSE, RMSE and R². The model with the highest held-out R² (and lower RMSE as a tie-breaker) is saved at `machine_learning/saved_model/house_price_model.joblib`; the evaluation report is written to `machine_learning/saved_model/metrics.json`.

To train from another CSV, replace `dataset/house_prices.csv` with data containing these columns:

`city, area_sqft, bedrooms, bathrooms, floors, age_years, parking, property_type, distance_km, nearby_facilities, price_inr`

Then run `python machine_learning\train_model.py`. The model pipeline is persisted with Joblib and loaded by Django for all estimates; predictions are not hardcoded.

## Database and server

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Create a regular user account through **Get started**, then log in to submit estimates. The Django admin is available at `/admin/`.

### Render deployment

The included `render.yaml` configures the correct Gunicorn WSGI module and has Render generate `DJANGO_SECRET_KEY` while disabling debug mode. Create or sync a Render Blueprint from this repository to apply it. The app also adds Render's `RENDER_EXTERNAL_HOSTNAME` to `ALLOWED_HOSTS`; for a manually configured web service, set `DJANGO_SECRET_KEY` in its Environment settings and use `gunicorn house_price_predictor.wsgi:application --bind 0.0.0.0:$PORT` as its Start Command. Do not use `config.wsgi`.

## Test

```powershell
python manage.py test
python manage.py check
```

The tests cover form validation, parking feature conversion, result privacy between users, and POST-only history deletion. Estimates, dashboard data, and history are scoped to the signed-in user.

## Pages

- **Home / About** — project introduction, feature overview and synthetic-data disclosure.
- **Predict** — validated form for city, area, rooms, floors, age, parking, type, distance and nearby facilities.
- **Result** — model estimate, price per square foot, input details and model name.
- **Dashboard** — per-user prediction counts, mean/high estimate, recent results and a Chart.js activity chart.
- **History** — private, dated predictions with result links and POST/CSRF-protected deletion.
- **Accounts** — registration and Django's built-in login/logout views.

## Security notes

Django CSRF middleware protects form submissions. Prediction, dashboard, history, results and deletion require authentication; queries constrain records to the current user. The Django secret key is required from the environment, rather than stored in source. For deployment, configure a strong secret, `DJANGO_DEBUG=false`, appropriate `DJANGO_ALLOWED_HOSTS`, HTTPS and production-grade static-file hosting.
