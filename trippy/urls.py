"""
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : URLs management for trippy
"""
from django.urls import path
from django.contrib.auth import views as auth_views
from .views import ShowTripsView, CreateTripView, UpdateTripView, CreateTravelerView, SetupTravelerView, CreateFlightView, FlightLegDetailView, TripDetailView, CreateReservation, UpdateFlight, DeleteFlightView, UpdateReservation, DeleteReservation, DeleteTripView, RefreshFlightView, UpdateTravelerView, StatsView

urlpatterns = [
    path('', ShowTripsView.as_view(), name="show_trips"),
    path('trip/create', CreateTripView.as_view(), name="create_trip"),
    path('trip/<int:pk>/update', UpdateTripView.as_view(), name="update_trip"),
    path('trip/<int:pk>/flight/create', CreateFlightView.as_view(), name="create_flight"),
    path('trip/<int:pk>', TripDetailView.as_view(), name="view_trip"),
    path('flight/<int:pk>', FlightLegDetailView.as_view(), name="view_flight"),
    path('trip/<int:pk>/reservation/create', CreateReservation.as_view(), name="create_reservation"),
    path('login/', auth_views.LoginView.as_view(template_name='trippy/login.html', next_page='show_trips'), name='trippy_login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='trippy_login'), name='trippy_logout'),
    path('create_traveler', CreateTravelerView.as_view(), name='create_traveler'),
    path('setup', SetupTravelerView.as_view(), name='setup_traveler'),
    path('flight/<int:pk>/update', UpdateFlight.as_view(), name="update_flight"),
    path('flight/<int:pk>/delete', DeleteFlightView.as_view(), name="delete_flight"),
    path('reservation/<int:pk>/update', UpdateReservation.as_view(), name="update_reservation"),
    path('reservation/<int:pk>/delete', DeleteReservation.as_view(), name="delete_reservation"),
    path('trip/<int:pk>/delete', DeleteTripView.as_view(), name="delete_trip"),
    path('flight/<int:pk>/refresh', RefreshFlightView.as_view(), name="refresh_flight"),
    path('profile/update', UpdateTravelerView.as_view(), name="update_traveler"),
    path('stats', StatsView.as_view(), name='stats'),
]
