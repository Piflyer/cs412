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

class CreateTripForm(forms.ModelForm):
    '''Create a form to add a trip'''
    class Meta:
        '''associate this form with the model from our database'''
        model = Trip
        fields = ["destination", "start_date", "end_date", "notes"]
        widgets = {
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

class UpdateTripForm(CreateTripForm):
    '''Update an existing trip, same fields and validation as create'''
    class Meta(CreateTripForm.Meta):
        pass
