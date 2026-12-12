from django.core.validators import MinValueValidator, RegexValidator
from django.db import models


class State(models.Model):
    """Lookup table of states. The primary key is the two-letter code."""

    abbrev = models.CharField("State code", max_length=2, primary_key=True)
    name = models.CharField(max_length=50)
    region = models.CharField(max_length=30)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Park(models.Model):
    """A national park. The primary key is the NPS four-letter code (e.g. YELL)."""

    park_id = models.CharField(
        "Park code",
        max_length=4,
        primary_key=True,
        validators=[
            RegexValidator(r"^[A-Z]{4}$", "Park code must be exactly 4 capital letters, such as YELL."),
        ],
        help_text="NPS four-letter code, such as YELL.",
    )
    name = models.CharField(max_length=100)
    established = models.DateField(null=True, blank=True)
    entrance_fee = models.DecimalField(
        "Entrance fee ($)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    size = models.DecimalField(
        "Size (acres)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    # A park can lie in several states, so the link goes through ParkState.
    states = models.ManyToManyField(State, through="ParkState", related_name="parks")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "parks"
        indexes = [
            # Report range filters (apply_report_filters in views.py).
            models.Index(fields=["established"], name="park_established_idx"),
            models.Index(fields=["entrance_fee"], name="park_fee_idx"),
            models.Index(fields=["size"], name="park_size_idx"),
            # ORDER BY name on the park list and the report.
            models.Index(fields=["name"], name="park_name_idx"),
        ]

    def __str__(self):
        return self.name


class ParkState(models.Model):
    """Junction table: one row per (park, state) pair. Yellowstone has three."""

    park = models.ForeignKey(Park, on_delete=models.CASCADE, related_name="state_links")
    # PROTECT: a state that still has parks cannot be deleted by accident.
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name="park_links")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["park", "state"], name="unique_park_state"),
        ]
        indexes = [
            # The unique constraint above starts with park, so it cannot answer
            # "which parks are in state X". This one starts with state and also
            # holds park_id, so the report's state filter never touches the table.
            models.Index(fields=["state", "park"], name="parkstate_idx"),
        ]

    def __str__(self):
        return f"{self.park_id} in {self.state_id}"


class Facility(models.Model):
    facility_type = models.CharField(max_length=50, help_text="Campground, Visitor Center, Restroom, ...")
    name = models.CharField(max_length=100)
    hours = models.CharField(max_length=100, blank=True)
    park = models.ForeignKey(Park, on_delete=models.CASCADE, related_name="facilities")

    class Meta:
        verbose_name_plural = "facilities"

    def __str__(self):
        return self.name


class Lodging(models.Model):
    lodging_type = models.CharField(max_length=50, help_text="Campground, Lodge, Hotel, Motel, ...")
    name = models.CharField(max_length=100)
    park = models.ForeignKey(Park, on_delete=models.CASCADE, related_name="lodging")

    class Meta:
        verbose_name_plural = "lodging"

    def __str__(self):
        return self.name


class ParkFeature(models.Model):
    class FeatureType(models.TextChoices):
        WATER = "Water", "Water"
        EARTH = "Earth", "Earth"
        AIR = "Air", "Air"

    # The choices limit what can be saved. The report's checkboxes are read
    # from the database, not from this list.
    feature_type = models.CharField(max_length=10, choices=FeatureType.choices)
    name = models.CharField(max_length=100, help_text="Rivers, mountains, cliffs, etc.")
    park = models.ForeignKey(Park, on_delete=models.CASCADE, related_name="features")

    class Meta:
        indexes = [
            # Report "has a feature of type" filter, and the SELECT DISTINCT
            # feature_type query that builds the report's checkboxes.
            models.Index(fields=["feature_type", "park"], name="feature_type_park_idx"),
        ]

    def __str__(self):
        return self.name
