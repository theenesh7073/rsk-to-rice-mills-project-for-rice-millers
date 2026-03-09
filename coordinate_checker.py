#!/usr/bin/env python3
"""
Coordinate Checker Tool
Test specific coordinates to see why Google Maps API returns ZERO_RESULTS
"""

import os
from dotenv import load_dotenv
import googlemaps
from datetime import datetime

# Load environment variables
load_dotenv()

def check_coordinates():
    """Interactive tool to check coordinates and routes."""
    
    api_key = os.environ.get('GOOGLE_MAPS_API_KEY')
    if not api_key:
        print("❌ Google Maps API key not found in .env file")
        return
    
    gmaps = googlemaps.Client(key=api_key)
    
    print("🔍 Coordinate & Route Checker")
    print("=" * 40)
    
    while True:
        print("\nOptions:")
        print("1. Check single coordinate")
        print("2. Test route between two points")
        print("3. Check problematic RSKs")
        print("4. Exit")
        
        choice = input("\nSelect option (1-4): ").strip()
        
        if choice == "1":
            check_single_coordinate(gmaps)
        elif choice == "2":
            test_route(gmaps)
        elif choice == "3":
            check_problematic_rsks(gmaps)
        elif choice == "4":
            break
        else:
            print("Invalid choice")

def check_single_coordinate(gmaps):
    """Check a single coordinate."""
    try:
        lat = float(input("Enter latitude: "))
        lng = float(input("Enter longitude: "))
        
        print(f"\n🌍 Checking coordinates: {lat}, {lng}")
        print(f"🔗 Google Maps link: https://www.google.com/maps/search/{lat},{lng}")
        
        # Try reverse geocoding to get address
        try:
            result = gmaps.reverse_geocode((lat, lng))
            if result:
                address = result[0]['formatted_address']
                print(f"📍 Address: {address}")
            else:
                print("⚠️  No address found for these coordinates")
        except Exception as e:
            print(f"⚠️  Geocoding error: {e}")
            
    except ValueError:
        print("❌ Invalid coordinates entered")

def test_route(gmaps):
    """Test a route between two coordinates."""
    try:
        print("\n🚀 Origin coordinates:")
        orig_lat = float(input("  Latitude: "))
        orig_lng = float(input("  Longitude: "))
        
        print("\n🎯 Destination coordinates:")
        dest_lat = float(input("  Latitude: "))
        dest_lng = float(input("  Longitude: "))
        
        print(f"\n🧪 Testing route from ({orig_lat}, {orig_lng}) to ({dest_lat}, {dest_lng})")
        
        # Test the route
        result = gmaps.distance_matrix(
            origins=[(orig_lat, orig_lng)],
            destinations=[(dest_lat, dest_lng)],
            mode="driving",
            units="metric"
        )
        
        if result['status'] == 'OK':
            element = result['rows'][0]['elements'][0]
            if element['status'] == 'OK':
                distance = element['distance']['text']
                duration = element['duration']['text']
                print(f"✅ Route found!")
                print(f"   Distance: {distance}")
                print(f"   Duration: {duration}")
            else:
                print(f"❌ Route failed: {element['status']}")
                print("   This explains why you got ZERO_RESULTS")
        else:
            print(f"❌ API error: {result['status']}")
            
    except ValueError:
        print("❌ Invalid coordinates entered")
    except Exception as e:
        print(f"❌ Error: {e}")

def check_problematic_rsks(gmaps):
    """Check the specific RSKs that had ZERO_RESULTS."""
    
    problematic_rsks = [
        {"name": "RSK - EDURUMONDI", "lat": 15.837593, "lng": 80.889022},
        {"name": "RSK - NACHUGUNTA", "lat": 15.787784, "lng": 80.888147}
    ]
    
    mills = [
        {"name": "Sri Krishna Kireeti Food Products", "lat": 16.7625708, "lng": 81.9866183},
        {"name": "Sri Rudra Enterprises Mandapeta", "lat": 16.7125708, "lng": 81.9366183},
        {"name": "Sri Anantha Lakshmi RM, Gummileru", "lat": 16.6625708, "lng": 81.8866183}
    ]
    
    print("\n🔍 Checking problematic RSKs...")
    
    for rsk in problematic_rsks:
        print(f"\n📍 {rsk['name']} at ({rsk['lat']}, {rsk['lng']})")
        print(f"🔗 Google Maps: https://www.google.com/maps/search/{rsk['lat']},{rsk['lng']}")
        
        for mill in mills:
            print(f"\n  → Testing route to {mill['name']}")
            try:
                result = gmaps.distance_matrix(
                    origins=[(rsk['lat'], rsk['lng'])],
                    destinations=[(mill['lat'], mill['lng'])],
                    mode="driving",
                    units="metric"
                )
                
                if result['status'] == 'OK':
                    element = result['rows'][0]['elements'][0]
                    if element['status'] == 'OK':
                        print(f"    ✅ Route found: {element['distance']['text']}, {element['duration']['text']}")
                    else:
                        print(f"    ❌ {element['status']}: No driving route available")
                else:
                    print(f"    ❌ API error: {result['status']}")
            except Exception as e:
                print(f"    ❌ Error: {e}")

if __name__ == "__main__":
    check_coordinates()