from django.contrib import admin

from .models import Facility, Lodging, Park, ParkFeature, ParkState, State


class ParkStateInline(admin.TabularInline):
    model = ParkState
    extra = 1


class FacilityInline(admin.TabularInline):
    model = Facility
    extra = 0


class LodgingInline(admin.TabularInline):
    model = Lodging
    extra = 0


class ParkFeatureInline(admin.TabularInline):
    model = ParkFeature
    extra = 0


@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = ("abbrev", "name", "region")
    search_fields = ("name", "abbrev")


@admin.register(Park)
class ParkAdmin(admin.ModelAdmin):
    list_display = ("park_id", "name", "established", "entrance_fee", "size")
    search_fields = ("park_id", "name")
    inlines = [ParkStateInline, FacilityInline, LodgingInline, ParkFeatureInline]
