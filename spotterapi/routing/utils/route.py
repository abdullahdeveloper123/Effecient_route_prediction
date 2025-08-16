from typing import Optional, Dict, Any, List, Tuple
from functools import lru_cache
import requests
import polyline as polyline_lib


@lru_cache(maxsize=256)
def get_route_osrm(start: Tuple[float, float], end: Tuple[float, float]) -> Optional[Dict[str, Any]]:
    """Route using OSRM public server. Returns dict with distance, duration, geometry."""
    # OSRM expects lon,lat
    start_str = f"{start[1]},{start[0]}"
    end_str = f"{end[1]},{end[0]}"
    url = f"https://router.project-osrm.org/route/v1/driving/{start_str};{end_str}"
    params = {
        "overview": "full",
        "geometries": "polyline",
        "alternatives": "false",
        "annotations": "false",
        "steps": "false",
    }
    try:
        resp = requests.get(url, params=params, timeout=20)
        if resp.status_code != 200:
            return None
        data = resp.json()
        if data.get("code") != "Ok" or not data.get("routes"):
            return None
        route = data["routes"][0]
        distance_meters = route["distance"]
        duration_seconds = route["duration"]
        geometry_polyline = route["geometry"]
        points = polyline_lib.decode(geometry_polyline)

        # Build bbox
        lats = [p[0] for p in points]
        lons = [p[1] for p in points]
        bbox = [min(lats), min(lons), max(lats), max(lons)]

        return {
            "distance_miles": distance_meters / 1609.344,
            "duration_minutes": duration_seconds / 60.0,
            "geometry_polyline": geometry_polyline,
            "geometry_points": points,  # list of (lat, lon)
            "bbox": bbox,
        }
    except Exception:
        return None


