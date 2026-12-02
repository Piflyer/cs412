'''
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : Managing backend connections between travelers with their itenerary and flights
'''

from django.db import models
from django.urls import reverse
from django.contrib.auth.models import User

class Traveler(models.Model):
    '''
    Traveler class for each user in the app with the following attributes:
    user, home_airport, airline_loyalty
    '''
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    home_airport = models.TextField(blank=False)
    airline_loyalty = models.TextField(blank=True)
    '''Traveller Stringified'''
    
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

class FlightLeg(models.Model):
    '''
    FlightLeg class for each flight that is linked to a trip class, has the following attributes:
    trip, airline, flight_number, flight_date, origin_city, desitnation_city, status, scheduled_departure, estimated_actual_departure, scheduled_arrival, estimated_actaul_arrival, departure_gate, aircraft_type, inbound_flight, cabin, seat
    '''
    class FlightStatus(models.TextChoices):
        '''
        List of flight status to accurately map out
        '''
        ONTIME = 'ontime'
        DELAYED = 'delayed'
        ARRIVED = 'arrived'
        CANCELLED = 'cancelled'
        DEPARTED = 'departed'
    trip = models.ForeignKey("Trip", on_delete=models.CASCADE)
    airline = models.TextField(blank=False)
    flight_number = models.IntegerField(blank=False)
    flight_date = models.DateTimeField(blank=False)
    origin_city = models.TextField(blank=False)
    destination_city = models.TextField(blank=False)
    status = models.CharField(choices=FlightStatus.choices, default=FlightStatus.ONTIME)
    scheduled_departure = models.DateTimeField(blank=False)
    estimated_actual_departure = models.DateTimeField(blank=False)
    scheduled_arrival = models.DateTimeField(blank=False)
    estimated_actual_arrival = models.DateTimeField(blank=False)
    departure_gate = models.TextField(blank=True)
    aircraft_type = models.TextField(blank=True)
    inbound_flight = models.TextField(blank=True)

class Reservation(models.Model):
    '''
    Reservation class for each additional part of a trip:
    trip, category (hotel, car, etc), confirmation_code, address, start_date, end_date
    '''
    trip = models.TextField(blank=False)
    category = models.TextField(blank=False)
    confirmation_code = models.TextField(blank=True)
    address = models.TextField(blank=True)
    start_date = models.DateTimeField(blank=True)
    end_date = models.DateTimeField(blank=True)
