#!/usr/bin/env python3
import sys
import os

# Add the spotterapi directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'spotterapi'))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'spotterapi.settings')

import django
django.setup()

from routing.utils.fuel import load_fuel_prices

def main():
    print("Testing fuel loading...")
    
    # Test with relative path
    csv_path = "data/fuel_prices.csv"
    print(f"Loading from: {csv_path}")
    
    if not os.path.exists(csv_path):
        print(f"ERROR: File {csv_path} does not exist!")
        return
    
    print(f"File exists, size: {os.path.getsize(csv_path)} bytes")
    
    # Read and display the first few lines
    with open(csv_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        print(f"First 5 lines of CSV:")
        for i, line in enumerate(lines[:5]):
            print(f"  {i+1}: {line.strip()}")
    
    # Try to load fuel prices
    try:
        stations = load_fuel_prices(csv_path)
        print(f"Loaded {len(stations)} stations")
        
        if stations:
            for station in stations[:3]:
                print(f"  Station: {station.id} - {station.name} at ({station.latitude}, {station.longitude}) - ${station.price_per_gallon_usd}/gallon")
        else:
            print("No stations loaded!")
            
    except Exception as e:
        print(f"ERROR loading fuel prices: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
