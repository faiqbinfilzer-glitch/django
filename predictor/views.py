import logging
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from machine_learning.prediction import ModelArtifactError, predict_price

from .forms import PredictionForm, RegistrationForm
from .models import Prediction

logger = logging.getLogger(__name__)


def home(request):
    return render(request, "home.html")


@login_required
def predict(request):
    if request.method == "POST":
        form = PredictionForm(request.POST)
        if form.is_valid():
            try:
                details = form.as_model_input()
                predicted_price, model_name = predict_price(details)
            except ModelArtifactError:
                logger.exception("Prediction model is unavailable.")
                messages.error(
                    request,
                    "The prediction model is not ready. Please contact the site administrator.",
                )
            except (ValueError, RuntimeError):
                logger.exception("Prediction failed for validated property input.")
                messages.error(request, "We couldn't calculate this estimate. Please try again.")
            else:
                prediction = Prediction.objects.create(
                    user=request.user,
                    city=details["city"],
                    area_sqft=details["area_sqft"],
                    predicted_price=Decimal(str(predicted_price)).quantize(Decimal("0.01")),
                    price_per_sqft=(
                        Decimal(str(predicted_price / details["area_sqft"])).quantize(
                            Decimal("0.01")
                        )
                    ),
                    property_details=details,
                    model_name=model_name,
                )
                return redirect("result", prediction_id=prediction.pk)
    else:
        form = PredictionForm()
    return render(request, "predict.html", {"form": form})


@login_required
def result(request, prediction_id):
    prediction = get_object_or_404(
        Prediction.objects.filter(user=request.user),
        pk=prediction_id,
    )
    return render(request, "result.html", {"prediction": prediction})


def about(request):
    return render(request, "about.html")


@login_required
def dashboard(request):
    predictions = Prediction.objects.filter(user=request.user)
    recent = predictions[:5]
    aggregates = predictions.aggregate(
        average_price=Avg("predicted_price"),
        highest_price=Max("predicted_price"),
    )
    chart_predictions = list(predictions[:30])
    chart_predictions.reverse()
    return render(
        request,
        "dashboard.html",
        {
            "total_predictions": predictions.count(),
            "average_price": aggregates["average_price"],
            "highest_price": aggregates["highest_price"],
            "recent_predictions": recent,
            "chart_labels": [item.created_at.strftime("%d %b") for item in chart_predictions],
            "chart_values": [float(item.predicted_price) for item in chart_predictions],
        },
    )


@login_required
def history(request):
    predictions = Prediction.objects.filter(user=request.user)
    return render(request, "history.html", {"predictions": predictions})


@login_required
def delete_prediction(request, prediction_id):
    if request.method != "POST":
        raise Http404
    prediction = get_object_or_404(
        Prediction.objects.filter(user=request.user),
        pk=prediction_id,
    )
    prediction.delete()
    messages.success(request, "Prediction removed from your history.")
    return redirect("history")


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Your account is ready. Welcome!")
            return redirect("dashboard")
    else:
        form = RegistrationForm()
    return render(request, "register.html", {"form": form})
