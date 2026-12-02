"""
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : URL management for trippy
"""
from django.urls import path
from .views import *

urlpatterns = [
    path('', HomeView.as_view(), name="trippy_home"),
]
