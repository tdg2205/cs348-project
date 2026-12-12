from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import ParkForm, ParkReportForm
from .models import Facility, Lodging, Park, ParkFeature


def home(request):
    return render(request, "parks/home.html", {"park_count": Park.objects.count()})


# ---------------------------------------------------------------------
# Requirement 1: insert, update, and delete parks
# ---------------------------------------------------------------------
class ParkListView(ListView):
    model = Park
    template_name = "parks/park_list.html"
    context_object_name = "parks"

    def get_queryset(self):
        queryset = Park.objects.prefetch_related("states").order_by("name")
        self.q = self.request.GET.get("q", "").strip()
        if self.q:
            queryset = queryset.filter(Q(name__icontains=self.q) | Q(park_id__iexact=self.q))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = self.q
        return context


class ParkDetailView(DetailView):
    """Read-only page showing a park's states, facilities, lodging, and features."""

    model = Park
    template_name = "parks/park_detail.html"

    def get_queryset(self):
        return Park.objects.prefetch_related(
            "states",
            Prefetch("facilities", queryset=Facility.objects.order_by("facility_type", "name")),
            Prefetch("lodging", queryset=Lodging.objects.order_by("lodging_type", "name")),
            Prefetch("features", queryset=ParkFeature.objects.order_by("feature_type", "name")),
        )


class ParkCreateView(CreateView):
    model = Park
    form_class = ParkForm
    template_name = "parks/park_form.html"
    success_url = reverse_lazy("park_list")

    def form_valid(self, form):
        park_id = form.cleaned_data["park_id"]
        try:
            # The park row and its state links are saved together, or not at all.
            with transaction.atomic():
                self.object = form.save(commit=False)
                # force_insert matters because the primary key is typed in by the user.
                # A plain save() would try an UPDATE first, and would silently
                # overwrite a park that another user created after validation ran.
                # With force_insert the database primary key rejects the duplicate.
                self.object.save(force_insert=True)
                form.save_m2m()
        except IntegrityError:
            # The atomic block has already rolled back, so nothing was saved.
            self.object = None
            if Park.objects.filter(pk=park_id).exists():
                form.add_error("park_id", f"A park with code {park_id} already exists.")
            else:
                form.add_error(None, "The park could not be saved because related data changed. Please try again.")
            return self.form_invalid(form)
        messages.success(self.request, f"Added {self.object.name} ({self.object.pk}).")
        return HttpResponseRedirect(self.get_success_url())


class ParkUpdateView(UpdateView):
    model = Park
    form_class = ParkForm
    template_name = "parks/park_form.html"
    success_url = reverse_lazy("park_list")

    def form_valid(self, form):
        try:
            # Updating the park and replacing its state links happen in one transaction.
            with transaction.atomic():
                response = super().form_valid(form)
        except IntegrityError:
            # For example, a selected state was deleted after the form loaded.
            form.add_error(None, "The changes could not be saved because related data changed. Please review and try again.")
            return self.form_invalid(form)
        messages.success(self.request, f"Saved changes to {self.object.name} ({self.object.pk}).")
        return response


class ParkDeleteView(DeleteView):
    model = Park
    template_name = "parks/park_confirm_delete.html"
    success_url = reverse_lazy("park_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        park = self.object
        context["related_counts"] = {
            "state links": park.state_links.count(),
            "facilities": park.facilities.count(),
            "lodging entries": park.lodging.count(),
            "features": park.features.count(),
        }
        return context

    def form_valid(self, form):
        name = self.object.name
        # Django deletes the linked rows too (on_delete=CASCADE), in one transaction.
        _, per_model = self.object.delete()
        summary = ", ".join(
            f"{count} {label.split('.')[-1]}" for label, count in per_model.items() if count
        )
        messages.success(self.request, f"Deleted {name}. Removed: {summary}.")
        return HttpResponseRedirect(self.get_success_url())


# ---------------------------------------------------------------------
# Requirement 2: filter parks by ranges and show a report
# ---------------------------------------------------------------------
def apply_report_filters(queryset, data):
    if data.get("established_from"):
        queryset = queryset.filter(established__gte=data["established_from"])
    if data.get("established_to"):
        queryset = queryset.filter(established__lte=data["established_to"])
    if data.get("min_fee") is not None:
        queryset = queryset.filter(entrance_fee__gte=data["min_fee"])
    if data.get("max_fee") is not None:
        queryset = queryset.filter(entrance_fee__lte=data["max_fee"])
    if data.get("min_size") is not None:
        queryset = queryset.filter(size__gte=data["min_size"])
    if data.get("max_size") is not None:
        queryset = queryset.filter(size__lte=data["max_size"])
    if data.get("state"):
        queryset = queryset.filter(states=data["state"])
    if data.get("features"):
        queryset = queryset.filter(features__feature_type__in=data["features"]).distinct()
    return queryset


def park_report(request):
    form = ParkReportForm(request.GET or None)
    show_results = not form.is_bound or form.is_valid()

    parks, report_sql = [], ""
    if show_results:
        queryset = Park.objects.all()
        if form.is_bound:
            queryset = apply_report_filters(queryset, form.cleaned_data)
        queryset = queryset.prefetch_related("states").order_by("name")
        # The SQL with placeholders, plus the values bound to them. Shown on the page for the demo.
        sql, params = queryset.query.sql_with_params()
        report_sql = f"{sql}\n\nparameters: {list(params)}"
        parks = list(queryset)

    return render(request, "parks/report.html", {
        "form": form,
        "parks": parks,
        "report_sql": report_sql,
        "show_results": show_results,
        "generated_at": timezone.localtime().strftime("%H:%M:%S"),
    })
