from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("parks/", views.ParkListView.as_view(), name="park_list"),
    path("parks/new/", views.ParkCreateView.as_view(), name="park_create"),
    path("parks/<str:pk>/edit/", views.ParkUpdateView.as_view(), name="park_update"),
    path("parks/<str:pk>/delete/", views.ParkDeleteView.as_view(), name="park_delete"),
    path("parks/<str:pk>/", views.ParkDetailView.as_view(), name="park_detail"),
    path("report/", views.park_report, name="park_report"),
]
