'''
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : Manager for showing a traveler's trips and creating/updating them
'''

from typing import Any
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models.query import QuerySet
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView
from .models import Traveler, Trip, FlightLeg, Reservation
from .forms import CreateTravelerForm, CreateTripForm, UpdateTripForm, FlightLegForm, CreateReservationForm, UpdateReservationForm, UpdateFlightLegForm


class CustomLoginRequiredMixin(LoginRequiredMixin):
    '''Custom Mixin for self.request user and login url'''
    def get_login_url(self) -> str:
        # move to login url
        return reverse('trippy_login')

    def get_traveler(self):
        # get the traveler tied to the logged in user
        return Traveler.objects.filter(user=self.request.user).first()

    def dispatch(self, request, *args, **kwargs):
        # logged in but no traveler yet (e.g. account made in mini_insta) -> set one up
        if request.user.is_authenticated and not self.get_traveler():
            return redirect('setup_traveler')
        return super().dispatch(request, *args, **kwargs)


class SetupTravelerView(LoginRequiredMixin, CreateView):
    '''Existing users (no Traveler yet) fill in their travel info'''
    form_class = CreateTravelerForm
    template_name = 'trippy/setup_traveler_form.html'

    def get_login_url(self) -> str:
        return reverse('trippy_login')

    def dispatch(self, request, *args, **kwargs):
        # already set up -> go home
        if request.user.is_authenticated and Traveler.objects.filter(user=request.user).exists():
            return redirect('show_trips')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        # tie the traveler to the logged in user
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('show_trips')
class CreateTravelerView(CreateView):
    '''Create a new account and traveler'''
    template_name = 'trippy/create_traveler_form.html'
    form_class = CreateTravelerForm

    def get_context_data(self, **kwargs):
        # get new form input context
        context = super().get_context_data(**kwargs)
        context['form_input'] = UserCreationForm(self.request.POST or None)
        return context

    def form_valid(self, form):
        user_form = UserCreationForm(self.request.POST)
        # if the username/password is invalid, show the page again with errors
        if not user_form.is_valid():
            return self.form_invalid(form)
        # save form
        user = user_form.save()
        login(self.request, user, backend='django.contrib.auth.backends.ModelBackend')
        form.instance.user = user
        return super().form_valid(form)

    def get_success_url(self):
        '''go to the trips page after signing up'''
        return reverse('show_trips')


class ShowTripsView(CustomLoginRequiredMixin, ListView):
    '''Show the logged in traveler's upcoming and previous trips'''
    model = Trip
    template_name = "trippy/show_trips.html"
    context_object_name = "trips"

    def get_queryset(self):
        '''Only the logged-in traveler's trips'''
        return Trip.objects.filter(traveler=self.get_traveler())

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        # split trips into upcoming and previous
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        trips = self.get_queryset()
        context['traveler'] = self.get_traveler()
        context['today'] = today
        context['upcoming_trips'] = trips.filter(end_date__gte=today).order_by('start_date')
        context['previous_trips'] = trips.filter(end_date__lt=today).order_by('-start_date')
        return context


class CreateTripView(CustomLoginRequiredMixin, CreateView):
    '''Create a new trip for a traveler'''
    form_class = CreateTripForm
    template_name = "trippy/create_trip_form.html"

    def form_valid(self, form):
        # attach the trip to the logged in traveler
        form.instance.traveler = self.get_traveler()
        return super().form_valid(form)


class UpdateTripView(CustomLoginRequiredMixin, UpdateView):
    '''
    Handles trip Updates
    '''
    model = Trip
    form_class = UpdateTripForm
    template_name = "trippy/update_trip_form.html"
    context_object_name = "trip"

    def get_queryset(self):
        '''Only allow the logged-in traveler's own trips'''
        return Trip.objects.filter(traveler=self.get_traveler())

class TripDetailView(CustomLoginRequiredMixin, DetailView):
    '''
    See Each trip's extended info
    '''
    model = Trip
    template_name = "trippy/trip.html"
    context_object_name = "trip"
    
    def get_queryset(self) -> QuerySet[Any, Any]:
        return Trip.objects.filter(traveler=self.get_traveler())

class CreateFlightView(CustomLoginRequiredMixin, CreateView):
    '''Create a new FlightLeg for each trip'''
    form_class = FlightLegForm
    template_name = "trippy/create_flight_leg.html"

    def get_trip(self):
        # get trip from IRL, if its been logged in
        return get_object_or_404(Trip, pk=self.kwargs['pk'], traveler=self.get_traveler())
    
    def get_context_data(self, **kwargs):
        #pass trip into the template
        context = super().get_context_data(**kwargs)
        context['trip'] = self.get_trip()
        return context
    
    def form_valid(self, form):
        #attach the FlightLeg to the trip
        form.instance.trip = self.get_trip()
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('show_trips')

class FlightLegDetailView(CustomLoginRequiredMixin, DetailView):
    '''
    See Each trip's extended info
    '''
    model = FlightLeg
    template_name = "trippy/flight.html"
    context_object_name = "flight"
    
    def get_queryset(self):
        return FlightLeg.objects.filter(trip__traveler=self.get_traveler())

class CreateReservation(CustomLoginRequiredMixin, CreateView):
    '''Create a new FlightLeg for each trip'''
    form_class = CreateReservationForm
    template_name = "trippy/create_reservation.html"

    def get_trip(self):
        # get trip from IRL, if its been logged in
        return get_object_or_404(Trip, pk=self.kwargs['pk'], traveler=self.get_traveler())
    
    def get_context_data(self, **kwargs):
        #pass trip into the template
        context = super().get_context_data(**kwargs)
        context['trip'] = self.get_trip()
        return context
    
    def form_valid(self, form):
        #attach the FlightLeg to the trip
        form.instance.trip = self.get_trip()
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('view_trip', kwargs={'pk': self.kwargs['pk']})

class UpdateReservation(CustomLoginRequiredMixin, UpdateView):
    '''
    Handles trip Updates
    '''
    model = Reservation
    form_class = UpdateReservationForm
    template_name = "trippy/update_reservation.html"
    context_object_name = "res"
    
    def get_queryset(self):
        '''Only allow reservations on the logged-in traveler's own trips'''
        return Reservation.objects.filter(trip__traveler=self.get_traveler())
    
    def get_success_url(self):
        # go back to the trip this reservation belongs to
        return reverse('view_trip', kwargs={'pk': self.object.trip.pk})

class UpdateFlight(CustomLoginRequiredMixin, UpdateView):
    '''
    Handles trip Updates
    '''
    model = FlightLeg
    form_class = UpdateFlightLegForm
    template_name = "trippy/update_flight_leg.html"
    context_object_name = "flight"
    
    def get_queryset(self):
        '''Only allow reservations on the logged-in traveler's own trips'''
        return FlightLeg.objects.filter(trip__traveler=self.get_traveler())
    
    def get_success_url(self):
        # go back to the trip this reservation belongs to
        return reverse('view_trip', kwargs={'pk': self.object.trip.pk})

class DeleteFlightView(CustomLoginRequiredMixin, DeleteView):
    '''Delete a flight leg (triggered from the update page)'''
    model = FlightLeg
    http_method_names = ['post']
    
    def get_queryset(self):
        return FlightLeg.objects.filter(trip__traveler=self.get_traveler())
    
    def get_success_url(self):
        return reverse('view_trip', kwargs={'pk': self.object.trip.pk})

class DeleteReservation(CustomLoginRequiredMixin, DeleteView):
    '''Delete a reservation (triggered from the update page)'''
    model = Reservation
    http_method_names = ['post']
    
    def get_queryset(self):
        return Reservation.objects.filter(trip__traveler=self.get_traveler())
    
    def get_success_url(self):
        return reverse('view_trip', kwargs={'pk': self.object.trip.pk})

class DeleteTripView(CustomLoginRequiredMixin, DeleteView):
    '''Delete a trip (triggered from the update page). Its flights and reservations go with it.'''
    model = Trip
    http_method_names = ['post']

    def get_queryset(self):
        '''Only allow the logged-in traveler's own trips'''
        return Trip.objects.filter(traveler=self.get_traveler())

    def get_success_url(self):
        # the trip page no longer exists, so go back to the trips list
        return reverse('show_trips')
