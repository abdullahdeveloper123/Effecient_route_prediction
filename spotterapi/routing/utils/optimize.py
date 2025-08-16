from typing import List, Dict, Any, Optional, Tuple
from haversine import haversine, Unit
from .fuel import Station


def miles_between(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return haversine(a, b, unit=Unit.MILES)


def cumulative_miles_along_route(points: List[Tuple[float, float]]) -> List[float]:
    miles: List[float] = [0.0]
    for i in range(1, len(points)):
        miles.append(miles[-1] + miles_between(points[i - 1], points[i]))
    return miles


def find_stations_near_point(
    point: Tuple[float, float],
    stations: List[Station],
    radius_miles: float = 5.0,
) -> List[Station]:
    nearby: List[Station] = []
    for s in stations:
        if miles_between(point, (s.latitude, s.longitude)) <= radius_miles:
            nearby.append(s)
    # sort by price
    nearby.sort(key=lambda s: s.price_per_gallon_usd)
    return nearby


def plan_refuels(
    polyline_points: List[Tuple[float, float]],
    distance_miles: float,
    stations: List[Station],
    mpg: float,
    max_range_miles: float,
) -> Optional[Dict[str, Any]]:
    if not polyline_points or distance_miles <= 0 or mpg <= 0 or max_range_miles <= 0:
        return None

    cum_miles = cumulative_miles_along_route(polyline_points)
    total_distance = cum_miles[-1]
    # Safety: allow small discrepancy from OSRM distance vs haversine cum
    total_distance = max(total_distance, distance_miles)

    stops: List[Dict[str, Any]] = []
    current_miles = 0.0
    tank_range = max_range_miles

    # If one tank can cover the whole trip, pick the cheapest station along the route corridor
    if total_distance <= tank_range:
        if not stations:
            return None

        # Build a sampled set of route points for proximity test (performance)
        step = max(1, len(polyline_points) // 200)
        sampled_points = polyline_points[::step]

        def min_distance_to_route(station: Station) -> float:
            s_point = (station.latitude, station.longitude)
            return min(miles_between(s_point, p) for p in sampled_points)

        # Consider stations within a 15-mile corridor
        corridor: List[Station] = []
        for s in stations:
            if min_distance_to_route(s) <= 15.0:
                corridor.append(s)
        if not corridor:
            # Fallback: use overall cheapest station if none near route
            corridor = stations

        corridor.sort(key=lambda s: s.price_per_gallon_usd)
        station = corridor[0]

        gallons = total_distance / mpg
        cost = gallons * station.price_per_gallon_usd
        stops.append(
            {
                "mile_marker": float(total_distance),
                "location": {"lat": station.latitude, "lon": station.longitude},
                "station": {
                    "id": station.id,
                    "name": station.name,
                    "price_per_gallon_usd": station.price_per_gallon_usd,
                },
                "gallons": float(gallons),
                "cost_usd": float(cost),
            }
        )
        return {"stops": stops, "total_cost_usd": float(cost)}

    # Strategy: Start full tank (no cost yet). When we approach the range, find cheapest station within next tank_range miles window and stop there, refuel to full.
    # This is a greedy heuristic that avoids over-calling APIs and is fast.
    while current_miles + tank_range < total_distance:
        # We must stop before exceeding range. Determine target mile within window [current_miles, current_miles + tank_range]
        target_mile = current_miles + tank_range * 0.9  # aim to stop before empty, 90% window

        # Find the route point nearest to target mile
        # Linear scan is fine; route size is manageable for OSRM full overview
        idx = min(range(len(cum_miles)), key=lambda i: abs(cum_miles[i] - target_mile))
        route_point = polyline_points[idx]

        # Search for nearby stations within 5 miles around this point (and slightly ahead)
        candidate_stations = find_stations_near_point(route_point, stations, radius_miles=10.0)
        if not candidate_stations:
            # Widen search by looking slightly ahead on the route within next 50 miles
            widened_candidates: List[Station] = []
            for j in range(idx, len(polyline_points)):
                if cum_miles[j] - current_miles > 50:
                    break
                widened_candidates.extend(
                    find_stations_near_point(
                        polyline_points[j], stations, radius_miles=8.0
                    )
                )
            # Deduplicate by station id and sort by price
            id_to_station = {}
            for s in widened_candidates:
                id_to_station[s.id] = s
            candidate_stations = sorted(
                id_to_station.values(), key=lambda s: s.price_per_gallon_usd
            )

        if not candidate_stations:
            # Cannot find a station; fail planning
            return None

        station = candidate_stations[0]

        # How many miles to next segment cap
        miles_to_go = total_distance - current_miles
        # Fill to full tank each stop; gallons = tank_range / mpg, but cap by remaining miles
        miles_to_cover = min(tank_range, miles_to_go)
        gallons = miles_to_cover / mpg
        cost = gallons * station.price_per_gallon_usd

        stops.append(
            {
                "mile_marker": float(min(current_miles + miles_to_cover, total_distance)),
                "location": {"lat": station.latitude, "lon": station.longitude},
                "station": {
                    "id": station.id,
                    "name": station.name,
                    "price_per_gallon_usd": station.price_per_gallon_usd,
                },
                "gallons": float(gallons),
                "cost_usd": float(cost),
            }
        )

        current_miles += miles_to_cover

    total_cost = sum(s["cost_usd"] for s in stops)
    return {"stops": stops, "total_cost_usd": float(total_cost)}


