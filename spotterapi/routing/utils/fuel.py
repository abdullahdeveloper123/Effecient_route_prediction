from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple
import csv
import json
import os
from .geocode import geocode_location


@dataclass
class Station:
    id: str
    name: str
    latitude: float
    longitude: float
    price_per_gallon_usd: float


def _load_json(path: str) -> Dict[str, Tuple[float, float]]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {k: (float(v[0]), float(v[1])) for k, v in data.items()}
    except Exception:
        return {}


def _save_json(path: str, data: Dict[str, Tuple[float, float]]) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({k: [v[0], v[1]] for k, v in data.items()}, f)
    except Exception:
        pass


def _load_from_opis_format(csv_path: str, geocode_cache_path: str) -> List[Station]:
    """Load OPIS-format CSV and geocode Address/City/State to lat/lon.

    Expected headers (case-sensitive per screenshot):
    - OPIS Truckstop ID
    - Truckstop Name
    - Address
    - City
    - State
    - Retail Price
    Other columns are ignored.
    """
    stations: List[Station] = []
    cache = _load_json(geocode_cache_path)

    def detect_delimiter(path: str) -> str:
        try:
            with open(path, "r", encoding="utf-8", newline="") as tf:
                sample = tf.read(4096)
                header = sample.splitlines()[0] if sample else ""
                if "\t" in header:
                    return "\t"
                if ";" in header:
                    return ";"
                return ","
        except Exception:
            return ","

    try:
        delimiter = detect_delimiter(csv_path)
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=delimiter)
            fieldnames = reader.fieldnames or []
            required_headers = {
                "OPIS Truckstop ID",
                "Truckstop Name",
                "Address",
                "City",
                "State",
                "Retail Price",
            }
            # Rack ID may be present; not required for planning
            has_required = required_headers.issubset(set(fieldnames))
            if not has_required:
                return []

            for idx, row in enumerate(reader, start=1):
                station_id = str(row.get("OPIS Truckstop ID", "")).strip() or str(idx)
                name = (row.get("Truckstop Name") or f"Station {idx}").strip()
                address = (row.get("Address") or "").strip()
                city = (row.get("City") or "").strip()
                state = (row.get("State") or "").strip()
                price_raw = row.get("Retail Price")
                try:
                    price = float(price_raw)
                except Exception:
                    continue

                if station_id in cache:
                    lat, lon = cache[station_id]
                else:
                    # Try address + city + state first
                    attempts = [
                        ", ".join([p for p in [address, city, state, "USA"] if p]),
                        ", ".join([p for p in [city, state, "USA"] if p]),
                        state + ", USA" if state else "USA",
                    ]
                    coord = None
                    for q in attempts:
                        if not q:
                            continue
                        coord = geocode_location(q)
                        if coord:
                            break
                    if not coord:
                        continue
                    lat, lon = coord
                    cache[station_id] = (lat, lon)

                stations.append(
                    Station(
                        id=station_id,
                        name=name,
                        latitude=float(lat),
                        longitude=float(lon),
                        price_per_gallon_usd=float(price),
                    )
                )
    finally:
        # Persist cache even if some rows failed
        _save_json(geocode_cache_path, cache)

    return stations


def load_fuel_prices(csv_path: str) -> List[Station]:
    stations: List[Station] = []
    try:
        # Detect delimiter first
        def detect_delimiter(path: str) -> str:
            try:
                with open(path, "r", encoding="utf-8", newline="") as tf:
                    sample = tf.read(4096)
                    header = sample.splitlines()[0] if sample else ""
                    if "\t" in header:
                        return "\t"
                    if ";" in header:
                        return ";"
                    return ","
            except Exception:
                return ","

        delim = detect_delimiter(csv_path)
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=delim)
            headers = reader.fieldnames or []

            # If the file is in OPIS format (with or without Rack ID), handle via geocoding + cache
            if set([
                "OPIS Truckstop ID",
                "Truckstop Name",
                "Address",
                "City",
                "State",
                "Retail Price",
            ]).issubset(set(headers)):
                # Get the project root directory (current working directory)
                import os
                project_root = os.getcwd()
                geocode_cache_path = os.path.join(project_root, "data", "geocode_cache.json")
                
                return _load_from_opis_format(
                    csv_path=csv_path,
                    geocode_cache_path=geocode_cache_path,
                )

        # Fallback: generic CSV with lat/lon available
        with open(csv_path, newline="", encoding="utf-8") as f2:
            reader2 = csv.DictReader(f2, delimiter=delim)
            for row in reader2:
                try:
                    station = Station(
                        id=str(row.get("id") or row.get("station_id") or row.get("StationID") or ""),
                        name=str(row.get("name") or row.get("station_name") or row.get("Name") or "Station"),
                        latitude=float(row.get("latitude") or row.get("lat")),
                        longitude=float(row.get("longitude") or row.get("lon") or row.get("lng")),
                        price_per_gallon_usd=float(row.get("price") or row.get("price_usd") or row.get("PriceUSD")),
                    )
                except Exception:
                    continue
                stations.append(station)
    except FileNotFoundError:
        return []
    return stations





