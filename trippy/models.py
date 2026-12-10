'''
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : Managing backend connections between travelers with their itenerary and flights
'''

from django.db import models
from django.urls import reverse
from django.contrib.auth.models import User
from django.conf import settings

class Traveler(models.Model):
    '''
    Traveler class for each user in the app with the following attributes:
    user, home_airport, airline_loyalty
    '''
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    home_airport = models.TextField(blank=False)
    airline_loyalty = models.TextField(blank=True)
    def get_absolute_url(self):
        '''return the URL to go to after creating/updating a trip'''
        return reverse('show_trips')

class Trip(models.Model):
    '''
    Trip class for each trip created by users with the following attributes:
    traveler, destination, start_date, end_date, notes
    '''
    traveler = models.ForeignKey("Traveler", on_delete=models.CASCADE)
    destination = models.TextField(blank=False)
    start_date = models.DateField(blank=False)
    end_date = models.DateField(blank=False)
    notes = models.TextField(blank=True)

    def __str__(self):
        '''Trip Stringified'''
        return f"{self.destination}, from {self.start_date} to {self.end_date}."

    def get_absolute_url(self):
        '''return the URL to go to after creating/updating a trip'''
        return reverse('show_trips')

    def get_flights(self):
        '''Return this trip's flight legs in departure order'''
        return FlightLeg.objects.filter(trip=self).order_by('scheduled_departure')

    def get_reservations(self):
        '''Return this trip's reservations in start-date order'''
        return Reservation.objects.filter(trip=self).order_by('start_date')

class FlightLeg(models.Model):
    '''
    FlightLeg class for each flight that is linked to a trip class, has the following attributes:
    trip, airline, flight_number, flight_date, origin_city, desitnation_city, status, scheduled_departure, estimated_actual_departure, scheduled_arrival, estimated_actaul_arrival, departure_gate, aircraft_type, inbound_flight, confirmation code
    FlightAware fields: fa_flight_id, terminal, arrival_gate, last_refreshed, inbound_ident, inbound_origin, inbound_status, inbound_arrival, origin_tz, destination_tz 
    '''
    class FlightStatus(models.TextChoices):
        '''
        List of flight status to accurately map out
        '''
        ONTIME = 'ontime', 'On time'
        DELAYED = 'delayed', 'Delayed'
        ARRIVED = 'arrived', 'Arrived'
        CANCELLED = 'cancelled', 'Cancelled'
        DEPARTED = 'departed', 'In the air'
    trip = models.ForeignKey("Trip", on_delete=models.CASCADE)
    airline = models.TextField(blank=False)
    flight_number = models.IntegerField(blank=False)
    flight_date = models.DateTimeField(blank=False)
    origin_city = models.TextField(blank=False)
    destination_city = models.TextField(blank=False)
    status = models.CharField(choices=FlightStatus.choices, default=FlightStatus.ONTIME)
    scheduled_departure = models.DateTimeField(blank=False)
    estimated_actual_departure = models.DateTimeField(blank=True, null=True)
    scheduled_arrival = models.DateTimeField(blank=False)
    estimated_actual_arrival = models.DateTimeField(blank=True, null=True)
    departure_gate = models.TextField(blank=True)
    aircraft_type = models.TextField(blank=True)
    inbound_flight = models.TextField(blank=True)
    confirmation_code = models.TextField(blank=True)
    #Flightaware API goodies
    fa_flight_id = models.TextField(blank=True)              # Flightaware ID
    terminal = models.TextField(blank=True)
    arrival_gate = models.TextField(blank=True)
    last_refreshed = models.DateTimeField(blank=True, null=True)
    inbound_ident = models.TextField(blank=True)
    inbound_origin = models.TextField(blank=True)
    inbound_status = models.TextField(blank=True)
    inbound_arrival = models.DateTimeField(blank=True, null=True)
    origin_tz = models.TextField(blank=True)
    destination_tz = models.TextField(blank=True)
    @property
    def origin_zone(self):
        '''Departure airport's time zone (falls back to the site's)'''
        return self.origin_tz or settings.TIME_ZONE

    @property
    def destination_zone(self):
        '''Arrival airport's time zone (falls back to the site's)'''
        return self.destination_tz or settings.TIME_ZONE

    def departure_delay(self):
        '''Minutes late leaving (0 if on time / unknown)'''
        if self.estimated_actual_departure and self.scheduled_departure:
            return max(0, int((self.estimated_actual_departure - self.scheduled_departure).total_seconds() // 60))
        return 0

    def arrival_delay(self):
        '''Minutes late arriving (0 if on time / unknown)'''
        if self.estimated_actual_arrival and self.scheduled_arrival:
            return max(0, int((self.estimated_actual_arrival - self.scheduled_arrival).total_seconds() // 60))
        return 0

    def flightaware_url(self):
        '''This flight's page on flightaware.com'''
        if self.fa_flight_id:
            return f"https://www.flightaware.com/live/flight/id/{self.fa_flight_id}"
        return f"https://www.flightaware.com/live/flight/{self.airline}{self.flight_number}"

    def inbound_url(self):
        '''The inbound plane's page on flightaware.com'''
        if self.inbound_flight:
            return f"https://www.flightaware.com/live/flight/id/{self.inbound_flight}"
        return ""

    def inbound_turn_minutes(self):
        '''Minutes between the inbound plane landing and our departure'''
        departs = self.estimated_actual_departure or self.scheduled_departure
        if self.inbound_arrival and departs:
            return int((departs - self.inbound_arrival).total_seconds() // 60)
        return None

    def has_departed(self):
        '''estimated_actual_departure flip from estimated to actual'''
        return self.status in (self.FlightStatus.DEPARTED, self.FlightStatus.ARRIVED)

    def has_arrived(self):
        '''estimated_actual_arrival flip from estimated to actual'''
        return self.status == self.FlightStatus.ARRIVED

    def departure_label(self):
        '''set departure label'''
        if self.has_departed():
            return "Departed"
        if self.estimated_actual_departure:
            return "Estimated"
        return "Scheduled"

    def arrival_label(self):
        '''set arrival label'''
        if self.has_arrived():
            return "Arrived"
        if self.estimated_actual_arrival:
            return "Estimated"
        return "Scheduled"

    def __str__(self):
        # stringified model
        return f"{self.airline} {self.flight_number}: {self.origin_city} → {self.destination_city}"

class Reservation(models.Model):
    '''
    Reservation class for each additional part of a trip:
    trip, category (hotel, car, etc), confirmation_code, address, start_date, end_date
    '''
    class Category(models.TextChoices):
        # options for reservations for sanity
        HOTEL = 'hotel', 'Hotel'
        CAR = 'car', 'Rental car'
        RESTAURANT = 'restaurant', 'Restaurant'
        ACTIVITY = 'activity', 'Activity'
        OTHER = 'other', 'Other'
    trip = models.ForeignKey("Trip", on_delete=models.CASCADE)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.HOTEL)
    name = models.TextField(blank=True)
    confirmation_code = models.TextField(blank=True)
    address = models.TextField(blank=True)
    start_date = models.DateTimeField(blank=True, null=True)
    end_date = models.DateTimeField(blank=True, null=True)
