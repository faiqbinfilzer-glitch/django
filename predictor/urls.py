from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("predict/", views.predict, name="predict"),
    path("result/<int:prediction_id>/", views.result, name="result"),
    path("about/", views.about, name="about"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("history/", views.history, name="history"),
    path("history/<int:prediction_id>/delete/", views.delete_prediction, name="delete_prediction"),
    path("register/", views.register, name="register"),
]
