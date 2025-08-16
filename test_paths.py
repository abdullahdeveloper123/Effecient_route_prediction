import os

# Simulate what the Django server is doing (from spotterapi/routing/views.py)
current_file = __file__
print(f"Current file: {current_file}")

# This is what the Django server is doing now (corrected)
project_root = os.path.dirname(os.path.abspath(current_file))
print(f"Project root (from views.py): {project_root}")

# Check if the data directory exists
data_dir = os.path.normpath(os.path.join(project_root, "..", "data"))
print(f"Data directory: {data_dir}")
print(f"Data directory exists: {os.path.exists(data_dir)}")

# Check if the fuel_prices.csv exists
fuel_csv = os.path.join(data_dir, "fuel_prices.csv")
print(f"Fuel CSV path: {fuel_csv}")
print(f"Fuel CSV exists: {os.path.exists(fuel_csv)}")

# Check if the geocode_cache.json exists
geocode_cache = os.path.join(data_dir, "geocode_cache.json")
print(f"Geocode cache path: {geocode_cache}")
print(f"Geocode cache exists: {os.path.exists(geocode_cache)}")

# List contents of data directory
if os.path.exists(data_dir):
    print(f"Contents of data directory:")
    for item in os.listdir(data_dir):
        print(f"  - {item}")

# Also test the fuel.py path resolution
print("\n--- Testing fuel.py path resolution ---")
fuel_project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(current_file))))
fuel_data_dir = os.path.normpath(os.path.join(fuel_project_root, "data"))
print(f"Fuel.py project root: {fuel_project_root}")
print(f"Fuel.py data directory: {fuel_data_dir}")
print(f"Fuel.py data directory exists: {os.path.exists(fuel_data_dir)}")
