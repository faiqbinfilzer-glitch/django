from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import PredictionForm
from .models import Prediction


class PredictionFormTests(TestCase):
    def test_rejects_out_of_range_area(self):
        form = PredictionForm(
            data={
                "city": "Pune",
                "area_sqft": 100,
                "bedrooms": 2,
                "bathrooms": 1,
                "floors": 1,
                "age_years": 2,
                "parking": "yes",
                "property_type": "Apartment",
                "distance_km": 4,
                "nearby_facilities": 3,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("area_sqft", form.errors)

    def test_converts_valid_parking_to_boolean(self):
        form = PredictionForm(
            data={
                "city": "Pune",
                "area_sqft": 1200,
                "bedrooms": 2,
                "bathrooms": 2,
                "floors": 1,
                "age_years": 2,
                "parking": "yes",
                "property_type": "Apartment",
                "distance_km": 4.5,
                "nearby_facilities": 3,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIs(form.as_model_input()["parking"], True)


class PredictionAccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="Strong-pass-123")
        self.other = User.objects.create_user(username="other", password="Strong-pass-123")
        self.prediction = Prediction.objects.create(
            user=self.owner,
            city="Pune",
            area_sqft=1200,
            predicted_price=8500000,
            price_per_sqft=7083.33,
            property_details={"property_type": "Apartment"},
            model_name="Linear Regression",
        )

    def test_users_cannot_view_another_users_result(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("result", args=[self.prediction.pk]))
        self.assertEqual(response.status_code, 404)

    def test_owner_can_view_result_and_dashboard(self):
        self.client.force_login(self.owner)
        result_response = self.client.get(reverse("result", args=[self.prediction.pk]))
        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertEqual(result_response.status_code, 200)
        self.assertContains(result_response, "Linear Regression")
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertEqual(dashboard_response.context["total_predictions"], 1)

    def test_delete_requires_post(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("delete_prediction", args=[self.prediction.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Prediction.objects.filter(pk=self.prediction.pk).exists())

    def test_owner_can_delete_history_with_post(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("delete_prediction", args=[self.prediction.pk]))
        self.assertRedirects(response, reverse("history"))
        self.assertFalse(Prediction.objects.filter(pk=self.prediction.pk).exists())

    def test_valid_submission_uses_model_and_saves_for_current_user(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("predict"),
            {
                "city": "Pune",
                "area_sqft": 1200,
                "bedrooms": 2,
                "bathrooms": 2,
                "floors": 1,
                "age_years": 2,
                "parking": "yes",
                "property_type": "Apartment",
                "distance_km": 4.5,
                "nearby_facilities": 3,
            },
        )
        self.assertEqual(response.status_code, 302)
        created = Prediction.objects.exclude(pk=self.prediction.pk).get(user=self.owner)
        self.assertGreater(created.predicted_price, 0)
        self.assertIn(created.model_name, {"Linear Regression", "Random Forest Regressor"})
        self.assertEqual(response.url, reverse("result", args=[created.pk]))


class AccountAndPageTests(TestCase):
    def test_home_and_about_render(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("about")).status_code, 200)

    def test_login_page_renders(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log in to HOMESCOUT")

    def test_registration_creates_and_logs_in_account(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newhomeowner",
                "email": "new@example.com",
                "password1": "A-strong-example-password-92!",
                "password2": "A-strong-example-password-92!",
            },
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(User.objects.filter(username="newhomeowner").exists())
