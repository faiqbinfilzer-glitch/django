from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


CITY_CHOICES = [
    ("Ahmedabad", "Ahmedabad"),
    ("Bengaluru", "Bengaluru"),
    ("Chennai", "Chennai"),
    ("Delhi", "Delhi"),
    ("Hyderabad", "Hyderabad"),
    ("Jaipur", "Jaipur"),
    ("Kolkata", "Kolkata"),
    ("Mumbai", "Mumbai"),
    ("Pune", "Pune"),
]

PROPERTY_TYPE_CHOICES = [
    ("Apartment", "Apartment"),
    ("Independent House", "Independent house"),
    ("Villa", "Villa"),
]


class PredictionForm(forms.Form):
    city = forms.ChoiceField(choices=CITY_CHOICES, label="City")
    area_sqft = forms.IntegerField(
        label="Property area",
        min_value=350,
        max_value=6000,
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 1,200", "step": "1"}),
    )
    bedrooms = forms.IntegerField(
        label="Bedrooms",
        min_value=1,
        max_value=8,
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 3"}),
    )
    bathrooms = forms.IntegerField(
        label="Bathrooms",
        min_value=1,
        max_value=8,
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 2"}),
    )
    floors = forms.IntegerField(
        label="Floors",
        min_value=1,
        max_value=7,
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 2"}),
    )
    age_years = forms.IntegerField(
        label="Property age (years)",
        min_value=0,
        max_value=50,
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 5"}),
    )
    parking = forms.ChoiceField(
        label="Parking availability",
        choices=[("yes", "Available"), ("no", "Not available")],
        widget=forms.RadioSelect,
    )
    property_type = forms.ChoiceField(
        label="Property type",
        choices=PROPERTY_TYPE_CHOICES,
    )
    distance_km = forms.FloatField(
        label="Distance from city centre (km)",
        min_value=0.5,
        max_value=35,
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 8.5", "step": "0.1"}),
    )
    nearby_facilities = forms.IntegerField(
        label="Nearby facilities",
        min_value=0,
        max_value=15,
        help_text="Count schools, hospitals, transit stops and other useful facilities nearby.",
        widget=forms.NumberInput(attrs={"placeholder": "e.g. 6"}),
    )

    def as_model_input(self):
        if not self.is_bound or not self.is_valid():
            raise ValueError("Validate the form before creating model input.")
        return {
            "city": self.cleaned_data["city"],
            "area_sqft": self.cleaned_data["area_sqft"],
            "bedrooms": self.cleaned_data["bedrooms"],
            "bathrooms": self.cleaned_data["bathrooms"],
            "floors": self.cleaned_data["floors"],
            "age_years": self.cleaned_data["age_years"],
            "parking": self.cleaned_data["parking"] == "yes",
            "property_type": self.cleaned_data["property_type"],
            "distance_km": self.cleaned_data["distance_km"],
            "nearby_facilities": self.cleaned_data["nearby_facilities"],
        }


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user
