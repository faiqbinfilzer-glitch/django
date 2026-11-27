from django.contrib import admin

from .models import Prediction


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ("user", "city", "area_sqft", "predicted_price", "model_name", "created_at")
    list_filter = ("city", "model_name", "created_at")
    search_fields = ("user__username", "city")
    readonly_fields = ("created_at",)
