## SpotterAI Fuel-Optimized Routing API (Django 3.2.23)

An API that computes a driving route within the USA and selects cost-effective refueling stops along the route given fuel station prices. It also computes the total fuel cost and can render a static map image with the route and stop markers.

### Highlights
- Uses free services: [Nominatim (OpenStreetMap)](https://nominatim.org/) for geocoding and [OSRM Project](http://project-osrm.org/) for routing.
- Exactly one routing API call per request (to OSRM). Geocoding calls are optional if you pass coordinates.
- Greedy, fast refueling heuristic; supports default assumptions: 500-mile range, 10 MPG.
- Optional static map rendering (OpenStreetMap tiles), can be disabled to minimize external requests.
- In-memory caching to avoid repeated geocode/route calls.

---

## Quick Start

### Prerequisites
- Python 3.10+
- pip

### Install dependencies

Option A: Using a virtual environment (recommended)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Option B: User-level install (if venv is unavailable)
```bash
python3 -m pip install --user -r requirements.txt
```

### Run the server
```bash
cd spotterapi
python3 manage.py migrate
python3 manage.py runserver 127.0.0.1:8000
```

### Fuel prices data
Place your CSV at:
`/home/abdullah/Desktop/Spotterai/data/fuel_prices.csv`

The app now natively accepts the strict OPIS format shown in the exercise and will geocode addresses automatically:

Required headers (tab-, semicolon-, or comma-delimited; delimiter is auto-detected):
```
OPIS Truckstop ID    Truckstop Name    Address    City    State    Rack ID    Retail Price
```

Example (tab-delimited):
```
OPIS Truckstop ID	Truckstop Name	Address	City	State	Rack ID	Retail Price
7	WOODSHED OF BIG CABIN	I-44, EXIT 283 & US-69	Big Cabin	OK	307	3.00733333
9	KWIK TRIP #796	I-94, EXIT 143 & US-12 & SR-21	Tomah	WI	420	3.28733333
20	PILOT TRAVEL CENTER #1243	I-8, EXIT 119 & SR-85	Gila Bend	AZ	930	3.899
```

Behavior:
- The loader geocodes `Address + City + State + USA` to `latitude/longitude` and caches coordinates at `/home/abdullah/Desktop/Spotterai/data/geocode_cache.json` to keep responses fast.
- `Rack ID` is accepted but ignored by the planner.

Also supported (legacy/alternative) CSV with explicit coordinates:
```csv
id,name,latitude,longitude,price
stn_001,Example Fuel A,40.7128,-74.0060,3.59
stn_002,Example Fuel B,41.8781,-87.6298,3.29
```
Header aliases supported: `station_id`/`StationID`, `station_name`/`Name`, `lat`, `lon`/`lng`, `price_usd`/`PriceUSD`.

---

## API

### Endpoint
`POST /api/optimize-fuel`

### Request body
```json
{
  "start": "New York, NY",             
  "end": "Boston, MA",                 
  "mpg": 10,                            
  "max_range_miles": 500,               
  "prices_path": "/home/abdullah/Desktop/Spotterai/data/fuel_prices.csv",
  "generate_map": true                  
}
```

`start` and `end` can be:
- Free-text (geocodes via Nominatim)
- "lat,lon" string, e.g. `"40.7128,-74.0060"`
- Object with `{ "lat": number, "lon": number }`

Defaults:
- `mpg`: 10
- `max_range_miles`: 500
- `prices_path`: `/home/abdullah/Desktop/Spotterai/data/fuel_prices.csv`
- `generate_map`: true

### Response body
```json
{
  "route": {
    "distance_miles": 213.61,
    "duration_minutes": 281.64,
    "polyline": "<encoded polyline>",
    "bbox": [40.68, -74.02, 42.36, -71.06]
  },
  "refuel_plan": {
    "total_cost_usd": 70.19,
    "stops": [
      {
        "mile_marker": 213.36,
        "location": {"lat": 42.2626, "lon": -71.8023},
        "station": {
          "id": "ma1",
          "name": "Worcester Fuel",
          "price_per_gallon_usd": 3.29
        },
        "gallons": 21.34,
        "cost_usd": 70.19
      }
    ]
  },
  "map_image_url": "http://127.0.0.1:8000/media/maps/route_map.png"
}
```

### Status codes
- 200: Success
- 400: Invalid input or geocoding failed
- 502: Routing failed
- 500: Refuel planning failed

---

## Examples

### Free-text input (disable map for speed)
```bash
curl -X POST http://127.0.0.1:8000/api/optimize-fuel \
  -H "Content-Type: application/json" \
  -d '{
    "start": "New York, NY",
    "end": "Boston, MA",
    "generate_map": false
  }'
```

### Coordinate input (avoids geocoding calls)
```bash
curl -X POST http://127.0.0.1:8000/api/optimize-fuel \
  -H "Content-Type: application/json" \
  -d '{
    "start": {"lat": 40.7128, "lon": -74.0060},
    "end": {"lat": 42.3601, "lon": -71.0589},
    "generate_map": false
  }'
```

### Postman
- Import a new request: `POST http://127.0.0.1:8000/api/optimize-fuel`
- Set Body to raw JSON using one of the examples above.
- To get a rendered map, set `"generate_map": true`.

---

## How it works
- Geocoding: [Nominatim](https://nominatim.org/) returns `(lat, lon)` for free-text `start`/`end`. In-memory LRU cache prevents repeated calls.
- Routing: [OSRM](http://project-osrm.org/) single call with `overview=full` returns an encoded polyline and time/distance. In-memory LRU cache prevents repeated calls for the same start/end.
- Fuel prices: loaded from the CSV into an in-memory list of stations.
- Optimization:
  - If the entire trip fits in one tank, choose the cheapest station near the route corridor and fill once.
  - Otherwise, use a greedy heuristic: as you approach tank range, choose the cheapest reachable station within a local window near the route and refuel to full.
- Map: Optional static PNG rendering using OSM tiles with route line and red markers for stops.

---

## Performance and External Calls
- Exactly one call to OSRM per request.
- Up to two Nominatim calls (if both `start` and `end` are free-text). Avoid them by passing coordinates.
- Static map tile fetches only when `generate_map=true`. Disable to minimize calls and latency.
- In-memory LRU cache for geocode and route results speeds up repeated queries.

---

## Assumptions and Limitations
- Assumes a vehicle with `max_range_miles` (default 500) and `mpg` (default 10). You can override these.
- Heuristic approach, not a formal global optimization. Prioritizes speed and minimal API usage.
- Station proximity to route: candidates are selected near a target point along the route (± window) with a search radius. You can adjust the CSV to reflect realistic coverage along your route.
- Static map is a convenience preview (not meant for navigation accuracy). Requires internet access to OSM tiles.

---

## Project Structure
```
Spotterai/
  README.md
  requirements.txt
  data/
    fuel_prices.csv
  spotterapi/
    manage.py
    spotterapi/
      settings.py
      urls.py
      wsgi.py
    routing/
      urls.py
      views.py
      utils/
        geocode.py
        route.py
        fuel.py
        optimize.py
        maprender.py
      management/
        commands/
          preprocess_fuel_csv.py
```

---

## Loom Walkthrough (<= 5 minutes)
- Show Postman making a `POST /api/optimize-fuel` call with free-text inputs.
- Show a second call using `{lat, lon}` to avoid geocoding.
- Explain the response payload briefly (route, refuel_plan, optional map URL).
- Show code layout in `routing/` (utils for geocoding, route, optimization, map rendering).
- Note the single OSRM call, optional map rendering, and caching.

---

## Notes
- Respect the terms of use for [Nominatim](https://nominatim.org/usage-policy/) and the [OSRM demo server](http://project-osrm.org/). For production, host your own services or use a provider with SLAs.
- If your environment lacks `venv`, use the `--user` installation method shown above.

---

## Preprocess a provided fuel CSV (address/city/state)
If your CSV looks like the provided screenshot (columns such as `OPIS Truckstop ID`, `Truckstop Name`, `Address`, `City`, `State`, `Retail Price`), convert it once into the API-ready format with latitude/longitude.

Run:
```bash
cd spotterapi
python3 manage.py preprocess_fuel_csv \
  /path/to/raw_fuel.csv \
  /home/abdullah/Desktop/Spotterai/data/fuel_prices.csv
```

Notes:
- The command geocodes each row with Nominatim, so the first run may take a bit. The output CSV will contain `id,name,latitude,longitude,price` columns used by the API.
- You only need to run this when the input file changes. Afterwards, the API reads `/home/abdullah/Desktop/Spotterai/data/fuel_prices.csv` directly.



