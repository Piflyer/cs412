"""
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : URLs management for trippy
"""
from django.urls import path
from django.contrib.auth import views as auth_views
from .views import ShowTripsView, CreateTripView, UpdateTripView, CreateTravelerView, SetupTravelerView

urlpatterns = [
    path('', ShowTripsView.as_view(), name="show_trips"),
    path('trip/create', CreateTripView.as_view(), name="create_trip"),
    path('trip/<int:pk>/update', UpdateTripView.as_view(), name="update_trip"),
    path('login/', auth_views.LoginView.as_view(template_name='trippy/login.html', next_page='show_trips'), name='trippy_login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='trippy_login'), name='trippy_logout'),
    path('create_traveler', CreateTravelerView.as_view(), name='create_traveler'),
    path('setup', SetupTravelerView.as_view(), name='setup_traveler'),
]
