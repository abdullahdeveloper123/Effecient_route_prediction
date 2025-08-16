import time
from typing import Optional, Tuple
from functools import lru_cache
import requests


@lru_cache(maxsize=256)
def geocode_location(query: str) -> Optional[Tuple[float, float]]:
    """Geocode using Nominatim (OpenStreetMap). Returns (lat, lon)."""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": query,
        "format": "json",
        "limit": 1,
        "countrycodes": "us",
        "addressdetails": 0,
    }
    headers = {"User-Agent": "spotterapi/1.0 (demo)"}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        if resp.status_code != 200:
            return None
        data = resp.json()
        if not data:
            return None
        lat = float(data[0]["lat"]) 
        lon = float(data[0]["lon"])
        return (lat, lon)
    except Exception:
        return None


