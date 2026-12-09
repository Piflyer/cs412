'''
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : Form management to create travelers and create/update trips
'''

from django import forms
from .models import *

class CreateTravelerForm(forms.ModelForm):
    '''Create a traveler form'''
    class Meta:
        model = Traveler
        fields = ["home_airport", "airline_loyalty"]
        widgets = {
            "home_airport": forms.TextInput(), #doing this so don't have a giant word box
            "airline_loyalty": forms.TextInput(),
        }

class CreateTripForm(forms.ModelForm):
    '''Create a form to add a trip'''
    class Meta:
        '''associate this form with the model from our database'''
        model = Trip
        fields = ["destination", "start_date", "end_date", "notes"]
        widgets = {
            "destination": forms.TextInput(),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        '''make sure the trip doesn't end before it starts'''
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            raise forms.ValidationError("End date must be on or after the start date.")
        return cleaned

class UpdateTravelerForm(forms.ModelForm):
    '''Update traveler info'''
    class Meta:
        model = Traveler
        fields = ['home_airport', 'airline_loyalty']

class UpdateTripForm(CreateTripForm):
    '''Update an existing trip, same fields and validation as create'''
    class Meta(CreateTripForm.Meta):
        pass

class FlightLegForm(forms.ModelForm):
    '''Create a form to add a flighLeg'''
    class Meta:
        model = FlightLeg
        fields = ["airline", "flight_number", "flight_date", "origin_city", "destination_city", "scheduled_departure", "scheduled_arrival", "departure_gate", "aircraft_type"]
        widgets = {
            "airline": forms.TextInput(),
            "origin_city": forms.TextInput(),
            "destination_city": forms.TextInput(),
            "departure_gate": forms.TextInput(),
            "aircraft_type": forms.TextInput(),
            "flight_date": forms.DateInput(attrs={"type": "date"}),
            "scheduled_departure": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "scheduled_arrival": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


class CreateReservationForm(forms.ModelForm):
    '''Create a form to add a trip'''
    class Meta:
        '''associate this form with the model from our database'''
        model = Reservation
        fields = ["category", "name", "confirmation_code", "address", "start_date", "end_date"]
        widgets = {
            "name": forms.TextInput(),
            "confirmation_code": forms.TextInput(),
            "address": forms.TextInput(),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


    def clean(self):
        '''make sure the trip doesn't end before it starts'''
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            raise forms.ValidationError("End date must be on or after the start date.")
        return cleaned

class UpdateReservationForm(CreateReservationForm):
    '''Update an existing trip, same fields and validation as create'''
    class Meta(CreateReservationForm.Meta):
        pass

class UpdateFlightLegForm(FlightLegForm):
    '''Update an existing trip, same fields and validation as create'''
    class Meta(FlightLegForm.Meta):
        pass

class FlightLookupForm(forms.ModelForm):
    '''Look up by flight number and date'''
    class Meta:
        model = FlightLeg
        fields = ["airline", "flight_number", "flight_date", "confirmation_code"]
        labels = {"airline": "Airline code (e.g. UA, DL, B6)", "confirmation_code": "Confirmation code (optional)"}
        widgets = {
            "airline": forms.TextInput(attrs={"placeholder": "UA", "maxlength": 3}),
            "flight_number": forms.NumberInput(attrs={"placeholder": "1234"}),
            "flight_date": forms.DateInput(attrs={"type": "date"}),
            "confirmation_code": forms.TextInput(attrs={"placeholder": "ABC123", "style": "text-transform: uppercase"}),
        }
