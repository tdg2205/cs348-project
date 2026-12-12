from django import forms

from .models import ParkFeature, Park, State

DATE_WIDGET = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")

# (from field, to field, label) for each range the report supports.
RANGE_PAIRS = [
    ("established_from", "established_to", "Established"),
    ("min_fee", "max_fee", "Entrance fee"),
    ("min_size", "max_size", "Size"),
]


class ParkForm(forms.ModelForm):
    class Meta:
        model = Park
        fields = ["park_id", "name", "established", "entrance_fee", "size", "states"]
        labels = {"park_id": "Park code", "name": "Park name"}
        widgets = {
            "established": DATE_WIDGET,
            "states": forms.CheckboxSelectMultiple,
        }
        help_texts = {
            "states": "Choices are loaded from the State table.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A primary key cannot change after the park exists.
        if self.instance.pk:
            self.fields["park_id"].disabled = True

    def clean_park_id(self):
        return self.cleaned_data["park_id"].strip().upper()


class ParkReportForm(forms.Form):
    established_from = forms.DateField(required=False, label="From", widget=DATE_WIDGET)
    established_to = forms.DateField(required=False, label="To", widget=DATE_WIDGET)
    min_fee = forms.DecimalField(required=False, min_value=0, label="Min fee ($)")
    max_fee = forms.DecimalField(required=False, min_value=0, label="Max fee ($)")
    min_size = forms.DecimalField(required=False, min_value=0, label="Min size (acres)")
    max_size = forms.DecimalField(required=False, min_value=0, label="Max size (acres)")
    # Dropdown built from the State table.
    state = forms.ModelChoiceField(
        queryset=State.objects.all(),
        required=False,
        empty_label="Any state",
    )
    # Checkboxes: the choices are filled in __init__ from the database.
    features = forms.MultipleChoiceField(
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Has a feature of type",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        feature_types = (
            ParkFeature.objects.values_list("feature_type", flat=True)
            .distinct()
            .order_by("feature_type")
        )
        self.fields["features"].choices = [(ft, ft) for ft in feature_types]

    def clean(self):
        cleaned = super().clean()
        for low, high, label in RANGE_PAIRS:
            lo, hi = cleaned.get(low), cleaned.get(high)
            if lo is not None and hi is not None and lo > hi:
                self.add_error(high, f"{label}: the 'to' value must not be less than the 'from' value.")
        return cleaned
