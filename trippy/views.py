'''
Author : Tim Nguyen
Email : tim7@bu.edu
Desc : Views for trippy
'''
from django.views.generic import TemplateView

class HomeView(TemplateView):
    '''Landing page for trippy'''
    template_name = "trippy/home.html"
