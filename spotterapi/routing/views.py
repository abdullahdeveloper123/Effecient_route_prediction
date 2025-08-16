import json
import os
from typing import List, Tuple, Dict, Any

from django.http import JsonResponse, HttpRequest
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from .utils.geocode import geocode_location
from .utils.route import get_route_osrm
from .utils.fuel import load_fuel_prices, Station
from .utils.optimize import plan_refuels
from .utils.maprender import render_static_map


def _parse_location(value):
    # Accept {lat, lon} or [lat, lon] or "lat,lon" or free-text
    if isinstance(value, dict) and "lat" in value and "lon" in value:
        return (float(value["lat"]), float(value["lon"]))
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return (float(value[0]), float(value[1]))
    if isinstance(value, str) and "," in value:
        try:
            lat_str, lon_str = value.split(",", 1)
            return (float(lat_str.strip()), float(lon_str.strip()))
        except Exception:
            pass
    # Fallback to geocoding
    return geocode_location(str(value))


@csrf_exempt
@require_http_methods(["GET"])
def debug_paths(request: HttpRequest):
    """Debug endpoint to check path resolution and fuel loading."""
    try:
        # Get the project root directory (current working directory)
        project_root = os.getcwd()
        default_prices_path = os.path.join(project_root, "data", "fuel_prices.csv")
        
        # Check if files exist
        data_dir = os.path.join(project_root, "data")
        fuel_csv_exists = os.path.exists(default_prices_path)
        data_dir_exists = os.path.exists(data_dir)
        
        # Try to load fuel prices
        stations = load_fuel_prices(default_prices_path)
        station_count = len(stations) if stations else 0
        
        debug_info = {
            "current_file": __file__,
            "project_root": project_root,
            "data_dir": data_dir,
            "data_dir_exists": data_dir_exists,
            "default_prices_path": default_prices_path,
            "fuel_csv_exists": fuel_csv_exists,
            "station_count": station_count,
            "working_directory": os.getcwd(),
        }
        
        if stations:
            debug_info["sample_stations"] = [
                {
                    "id": s.id,
                    "name": s.name,
                    "lat": s.latitude,
                    "lon": s.longitude,
                    "price": s.price_per_gallon_usd
                } for s in stations[:3]
            ]
        
        return JsonResponse(debug_info)
        
    except Exception as e:
        return JsonResponse({"error": str(e), "traceback": str(e.__traceback__)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def optimize_fuel_route(request: HttpRequest):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    start = payload.get("start")
    end = payload.get("end")
    if not start or not end:
        return JsonResponse({"error": "Missing 'start' or 'end'"}, status=400)

    # Parameters
    mpg = float(payload.get("mpg", 10))
    max_range_miles = float(payload.get("max_range_miles", 500))
    # Get the project root directory (current working directory)
    project_root = os.getcwd()
    default_prices_path = os.path.join(project_root, "data", "fuel_prices.csv")
    
    prices_path = payload.get(
        "prices_path",
        default_prices_path,
    )

    # 1) Geocode
    start_coord = _parse_location(start)
    end_coord = _parse_location(end)
    if not start_coord or not end_coord:
        return JsonResponse({"error": "Geocoding failed"}, status=400)

    # 2) Route (single call)
    route = get_route_osrm(start_coord, end_coord)
    if route is None:
        return JsonResponse({"error": "Routing failed"}, status=502)

    # 3) Load stations
    stations = load_fuel_prices(prices_path)
    if not stations:
        return JsonResponse({"error": "No fuel stations found in price file"}, status=400)

    # 4) Optimize refuels
    plan = plan_refuels(
        polyline_points=route["geometry_points"],
        distance_miles=route["distance_miles"],
        stations=stations,
        mpg=mpg,
        max_range_miles=max_range_miles,
    )

    if plan is None:
        return JsonResponse({"error": "Could not plan refuels"}, status=500)

    # 5) Render static map with route and stops
    map_url = None
    if payload.get("generate_map", True):
        # Get the project root directory (current working directory)
        project_root = os.getcwd()
        media_root_path = os.path.join(project_root, "spotterapi", "media", "maps")
        
        map_path = render_static_map(
            polyline_points=route["geometry_points"],
            stops=plan["stops"],
            media_root_path=media_root_path,
        )
        map_url = request.build_absolute_uri(f"/media/maps/{map_path.split('/')[-1]}")

    response = {
        "route": {
            "distance_miles": route["distance_miles"],
            "duration_minutes": route["duration_minutes"],
            "polyline": route["geometry_polyline"],
            "bbox": route["bbox"],
        },
        "refuel_plan": {
            "total_cost_usd": plan["total_cost_usd"],
            "stops": [
                {
                    "mile_marker": stop["mile_marker"],
                    "location": stop["location"],
                    "station": stop["station"],
                    "gallons": stop["gallons"],
                    "cost_usd": stop["cost_usd"],
                }
                for stop in plan["stops"]
            ],
        },
        "map_image_url": map_url,
    }
    return JsonResponse(response)

