from django.urls import path
from .views import optimize_fuel_route, debug_paths

urlpatterns = [
    path('optimize-fuel', optimize_fuel_route, name='optimize_fuel_route'),
    path('debug-paths', debug_paths, name='debug_paths'),
]



