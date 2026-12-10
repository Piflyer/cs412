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
from django.db.models import Count, Sum, Avg, F, Q, ExpressionWrapper, DurationField
from django.views import View
from datetime import timedelta
import plotly
import plotly.graph_objs as go
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView, TemplateView
from .models import Traveler, Trip, FlightLeg, Reservation
from .flightaware import find_flight, apply_flight, FlightAwareError, apply_inbound, get_flight_by_id
from .forms import CreateTravelerForm, CreateTripForm, UpdateTripForm, FlightLegForm, CreateReservationForm, UpdateReservationForm, UpdateFlightLegForm, FlightLookupForm, UpdateTravelerForm


class CustomLoginRequiredMixin(LoginRequiredMixin):
    '''Custom Mixin for self.request user and login url'''
    def get_login_url(self) -> str:
        '''returns login page URL for users who aren't logged in'''
        return reverse('trippy_login')

    def get_traveler(self):
        '''get the Traveler tied to the logged in user, or None if they haven't set one up'''
        return Traveler.objects.filter(user=self.request.user).first()
    
    def dispatch(self, request, *args, **kwargs):
        '''
        Send logged in suers with no travler info to setup page
        takes incoming request and does the routing
        '''
        if request.user.is_authenticated and not self.get_traveler():
            return redirect('setup_traveler')
        return super().dispatch(request, *args, **kwargs)


class SetupTravelerView(LoginRequiredMixin, CreateView):
    '''Existing users (no Traveler yet) fill in their travel info'''
    form_class = CreateTravelerForm
    template_name = 'trippy/setup_traveler_form.html'

    def get_login_url(self) -> str:
        '''returns login page URL for users who aren't logged in'''
        return reverse('trippy_login')

    def dispatch(self, request, *args, **kwargs):
        '''
        sends users home if already a traveler
        takes a request and routes
        '''
        if request.user.is_authenticated and Traveler.objects.filter(user=request.user).exists():
            return redirect('show_trips')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        '''
        Checks for validity of the form with user already logged in
        args:
            form: submitted CreateTravelerForm
        '''
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        '''move to home page after setup'''
        return reverse('show_trips')
class CreateTravelerView(CreateView):
    '''Create a new account and traveler'''
    template_name = 'trippy/create_traveler_form.html'
    form_class = CreateTravelerForm

    def get_context_data(self, **kwargs):
        '''adds in username/password form next to next to travler info'''
        context = super().get_context_data(**kwargs)
        context['form_input'] = UserCreationForm(self.request.POST or None)
        return context

    def form_valid(self, form):
        '''
        Creates a user account, logs them in, save a new Traveler class
        args:
            Form: submitted Form
        '''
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

class UpdateTravelerView(CustomLoginRequiredMixin, UpdateView):
    '''Let Logged-in travelers edit home airport/loyalty'''
    model = Traveler
    form_class = UpdateTravelerForm
    template_name = "trippy/update_traveler_form.html"
    def get_object(self):
        # get travelers ID
        return self.get_traveler()

class ShowTripsView(CustomLoginRequiredMixin, ListView):
    '''Show the logged in traveler's upcoming and previous trips'''
    model = Trip
    template_name = "trippy/show_trips.html"
    context_object_name = "trips"

    def get_queryset(self):
        '''Only the logged-in traveler's trips and query through'''
        trips =  Trip.objects.filter(traveler=self.get_traveler())
        q = self.request.GET.get('q')
        if q:
            trips = trips.filter(Q(destination__icontains=q) | Q(notes__icontains=q) | Q(flightleg__flight_number__icontains=q) | Q(reservation__name__icontains=q)).distinct()
        return trips

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        '''
        Splint the traveler trips into upcoming and previous
        args: kwargs
        '''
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
        '''
        Creates a Trip class and save it
        args:
            Form: submitted Form
        '''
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
        #return query set of the matching trips of our users
        return Trip.objects.filter(traveler=self.get_traveler())

class CreateFlightView(CustomLoginRequiredMixin, CreateView):
    '''Add a flight by number + '''
    form_class = FlightLookupForm
    template_name = "trippy/create_flight_leg.html"

    def get_trip(self):
        # get the specific to link flight under
        return get_object_or_404(Trip, pk=self.kwargs['pk'], traveler=self.get_traveler())

    def get_context_data(self, **kwargs):
        # load trip for UI
        context = super().get_context_data(**kwargs)
        context['trip'] = self.get_trip()
        return context

    def form_valid(self, form):
        # validate if the form is valid
        # takes in form and does a sanity check for data validity
        leg = form.instance
        leg.trip = self.get_trip()
        leg.airline = leg.airline.upper()
        try:
            #find the flight on FlightAware
            flight = find_flight(leg.airline, leg.flight_number, form.cleaned_data["flight_date"].date())
        except FlightAwareError as e:
            # show the problem on the form instead of crashing
            form.add_error(None, str(e))
            return self.form_invalid(form)
        #flightaware helper to update flight
        apply_flight(leg, flight)
        return super().form_valid(form)

    def get_success_url(self):
        #return back to homepage
        return reverse('view_flight', kwargs={'pk': self.object.pk})

class FlightLegDetailView(CustomLoginRequiredMixin, DetailView):
    '''
    See Each trip's extended info
    '''
    model = FlightLeg
    template_name = "trippy/flight.html"
    context_object_name = "flight"

    def get_queryset(self):
        '''Only allow reservations on the logged-in traveler's own trips'''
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
        # go back to the trip this reservation belongs to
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
        '''Only allow reservations on the logged-in traveler's own trips'''
        return FlightLeg.objects.filter(trip__traveler=self.get_traveler())

    def get_success_url(self):
        # navigate back to trips
        return reverse('view_trip', kwargs={'pk': self.object.trip.pk})

class DeleteReservation(CustomLoginRequiredMixin, DeleteView):
    '''Delete a reservation (triggered from the update page)'''
    model = Reservation
    http_method_names = ['post']

    def get_queryset(self):
        # filter by traveler
        return Reservation.objects.filter(trip__traveler=self.get_traveler())

    def get_success_url(self):
        # link back to trips after deleting reservation
        return reverse('view_trip', kwargs={'pk': self.object.trip.pk})

class DeleteTripView(CustomLoginRequiredMixin, DeleteView):
    '''Delete a trip.'''
    model = Trip
    http_method_names = ['post']

    def get_queryset(self):
        '''Only allow the logged-in traveler's own trips'''
        return Trip.objects.filter(traveler=self.get_traveler())

    def get_success_url(self):
        # go back to the trips list after deletion
        return reverse('show_trips')

class RefreshFlightView(CustomLoginRequiredMixin, View):
    '''
    Pull the latest status, gate, and times from FlightAware
    args:
            request: the POST from the Refresh button
            pk: id of the FlightLeg to refresh
        output: redirect to the flight page
    '''
    def post(self, request, pk):
        # get the latest updates
        leg = get_object_or_404(FlightLeg, pk=pk, trip__traveler=self.get_traveler())
        try:
            #there could be errors
            if leg.fa_flight_id:
                # search by exact flight
                flight = get_flight_by_id(leg.fa_flight_id)
            else:
                flight = find_flight(leg.airline, leg.flight_number, timezone.localtime(leg.flight_date).date())
            apply_flight(leg, flight)
            if leg.status in (FlightLeg.FlightStatus.ONTIME, FlightLeg.FlightStatus.DELAYED):
                apply_inbound(leg)
                #Still scheduled flight
            leg.save()
        except FlightAwareError:
            pass
        return redirect('view_flight', pk=pk)

class StatsView(CustomLoginRequiredMixin, TemplateView):
    '''View for showing our stats from our trips and flights'''
    template_name = "trippy/stats.html"
    def get_year(self):
        '''Get year from URL, returns as INT'''
        year = self.request.GET.get('year')
        if not year:
            return None
        try:
            return int(year)
        except ValueError:
            #invalid response
            return None
    
    def get_trips(self, year):
        '''
        Return traveler's trips this year
        args:
            year: only trips starting in this year, or None for every year
        output: Trip queryset
        '''
        trips = Trip.objects.filter(traveler=self.get_traveler())
        if year:
            trips = trips.filter(start_date__year=year)
        return trips
    
    def get_flights(self, year):
        '''
        Return the logged-in traveler's arrived flights
        args:
            year: only flights on trips starting in this year, or None for every year
        output: FlightLeg queryset
        '''
        flights = FlightLeg.objects.filter(trip__traveler=self.get_traveler()).filter(status="arrived")
        if year:
            flights = flights.filter(trip__start_date__year=year)
        return flights
    
    def summary_stats(self, trips, flights):
        '''
        Count trips and flights and add up days travelling and hours in the air
        args:
            trips: Trip queryset from get_trips
            flights: FlightLeg queryset from get_flights
        output: dict with total_trips, total_flights, total_trip_days, total_flight_time (hours)
        '''
        total_trips = trips.count()
        total_flights = flights.count()
        total_trip_days = trips.aggregate(
            days=Sum(F("end_date") - F("start_date"))
        )
        if total_trip_days['days'] is None:
            total_trip_days = 0
        else:
            total_trip_days = total_trip_days['days'].days
        total_flight_time = flights.aggregate(
            time=Sum(F("estimated_actual_arrival") - F("estimated_actual_departure"))
        )
        if total_flight_time['time']  is None:
            total_flight_time = 0
        else:
            total_flight_time = total_flight_time['time'].total_seconds() / 3600
        return {
            "total_trips": total_trips,
            "total_flights": total_flights,
            "total_trip_days": total_trip_days,
            "total_flight_time": total_flight_time
        }
    
    def on_time_stats(self, flights):
        '''
        ontime and how much time spent delated
        args:
            flights: FlightLeg queryset from get_flights
        output: dict with on_time_counter (percent) and late (minutes); both None if there are no flights
        '''
        on_time_counter = flights.aggregate(
            total=Count('id'),
            on_time=Count('id', filter=Q(estimated_actual_arrival__lte=F('scheduled_arrival') + timedelta(minutes=15)))
        )
        if on_time_counter['total'] == 0:
            return {
            "on_time_counter": None,
            "late": None
        }
        if on_time_counter is not None and on_time_counter['total'] > 0:
            on_time_counter = round((on_time_counter['on_time']/ on_time_counter['total']) * 100)
        
        late = flights.aggregate(
            total_delay=Sum(
                F('estimated_actual_arrival') - F('scheduled_arrival'),
                filter=Q(estimated_actual_arrival__gt=F('scheduled_arrival')),
            )
        )
        if late['total_delay']  is None:
            late = 0
        else:
            late = late['total_delay'].total_seconds() / 60
        return {
            "on_time_counter": on_time_counter,
            "late": late
        }
    
    def place_stats(self, flights):
        '''
        Get a list of stats of the cities flown from and too
        args:
            flights: FlightLeg queryset from get_flights
        output: dict with chart_cities (HTML div for the template), or None if there are no flights
        '''
        cities = flights.values('origin_city', 'destination_city').annotate(n=Count('id')).order_by('-n')
        if not cities:
            return {
                "chart_cities": None
            }
        names = [row['destination_city'] for row in cities]
        counts = [row['n'] for row in cities]
        bar = go.Bar(x=counts, y=names, orientation='h', marker_color='#f2b632')
        
        layout = dict(
            title_text="Cities you flew to",
            font=dict(family="IBM Plex Sans, system-ui, sans-serif", color="#1f2a44"),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=40, b=10),
            yaxis=dict(autorange="reversed"),
            xaxis=dict(dtick=1),
        )
        chart = plotly.offline.plot(
            {"data": [bar], "layout": layout},
            auto_open=False, output_type="div",
            include_plotlyjs=False, config={'displayModeBar': False},
        )
        return {"chart_cities": chart}
    
    def get_context_data(self, **kwargs):
        '''Get and return our data and charts for the frontend'''
        context = super().get_context_data(**kwargs)
        year = self.get_year()
        trips = self.get_trips(year)
        flights = self.get_flights(year)
        summary_stats = self.summary_stats(trips=trips, flights=flights)
        on_time_stats = self.on_time_stats(flights)
        place_stats = self.place_stats(flights)
        context = context | summary_stats | on_time_stats | place_stats
        context['year'] = year
        context['years'] = [d.year for d in self.get_trips(None).dates('start_date', 'year')]
        return context
