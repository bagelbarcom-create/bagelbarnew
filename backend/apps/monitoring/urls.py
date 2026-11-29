from django.urls import path

from . import views

urlpatterns = [
    path("activity/<slug:action>/", views.activity_beacon, name="activity-beacon"),
    path("visitors/", views.VisitorListView.as_view(), name="visitor-list"),
    path("visitors/<int:pk>/", views.VisitorDetailView.as_view(), name="visitor-detail"),
    path("events/", views.RequestEventListView.as_view(), name="event-list"),
]
