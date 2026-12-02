'''
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : Admin management page for Trippy
'''

from django.contrib import admin

# Register your models here.
from .models import Trip, Traveler, FlightLeg, Reservation
admin.site.register(Trip)
admin.site.register(Traveler)
admin.site.register(FlightLeg)
admin.site.register(Reservation)
