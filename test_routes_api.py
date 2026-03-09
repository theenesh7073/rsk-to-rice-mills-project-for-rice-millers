#!/usr/bin/env python3
"""
Test Google Routes API (newer API) to get shortest DISTANCE route
"""
import requests
import json
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

api_key = os.getenv('GOOGLE_MAPS_API_KEY')

# Test coordinates
origin = {"latitude": 16.0247672, "longitude": 80.9144298}
destination = {"latitude": 17.074474, "longitude": 82.100555}

print("=" * 80)
print("TESTING GOOGLE ROUTES API (NEW) FOR SHORTEST DISTANCE")
print("=" * 80)
print(f"\nOrigin: {origin['latitude']},{origin['longitude']}")
print(f"Destination: {destination['latitude']},{destination['longitude']}")
print("\n" + "=" * 80)

try:
    # Routes API endpoint
    url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,routes.description"
    }
    
    # Request with computeAlternativeRoutes to get multiple options
    data = {
        "origin": {
            "location": {
                "latLng": origin
            }
        },
        "destination": {
            "location": {
                "latLng": destination
            }
        },
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_UNAWARE",
        "computeAlternativeRoutes": True,  # Get multiple route options
        "routeModifiers": {
            "avoidTolls": False,
            "avoidHighways": False,
            "avoidFerries": False
        },
        "units": "METRIC"
    }
    
    response = requests.post(url, headers=headers, json=data)
    
    if response.status_code == 200:
        result = response.json()
        
        if 'routes' in result:
            print(f"\n✅ API RETURNED {len(result['routes'])} ROUTE OPTIONS!\n")
            print("=" * 80)
            
            routes_info = []
            
            for i, route in enumerate(result['routes']):
                distance_meters = route.get('distanceMeters', 0)
                distance_km = distance_meters / 1000
                
                # Duration is in format like "16826s"
                duration_str = route.get('duration', '0s')
                duration_seconds = int(duration_str.rstrip('s'))
                duration_mins = duration_seconds / 60
                duration_hrs = duration_mins / 60
                
                description = route.get('description', 'N/A')
                
                routes_info.append({
                    'route_num': i + 1,
                    'distance_km': distance_km,
                    'duration_seconds': duration_seconds,
                    'duration_mins': duration_mins,
                    'duration_hrs': duration_hrs,
                    'description': description
                })
                
                print(f"ROUTE {i+1}:")
                print(f"  Description: {description}")
                print(f"  Distance: {distance_km:.2f} km")
                print(f"  Duration: {duration_hrs:.2f} hours ({duration_mins:.0f} minutes)")
                print()
            
            # Find shortest DISTANCE route
            shortest_distance_route = min(routes_info, key=lambda x: x['distance_km'])
            
            # Find shortest TIME route
            shortest_time_route = min(routes_info, key=lambda x: x['duration_seconds'])
            
            print("=" * 80)
            print("ANALYSIS:")
            print("=" * 80)
            
            print(f"\n🏆 SHORTEST DISTANCE ROUTE:")
            print(f"   Route #{shortest_distance_route['route_num']}")
            print(f"   Distance: {shortest_distance_route['distance_km']:.2f} km")
            print(f"   Time: {shortest_distance_route['duration_hrs']:.2f} hours")
            
            print(f"\n⚡ SHORTEST TIME ROUTE:")
            print(f"   Route #{shortest_time_route['route_num']}")
            print(f"   Distance: {shortest_time_route['distance_km']:.2f} km")
            print(f"   Time: {shortest_time_route['duration_hrs']:.2f} hours")
            
            print("\n" + "=" * 80)
            print("CONCLUSION:")
            print("=" * 80)
            print("\n✅ YES! Routes API can get SHORTEST DISTANCE route")
            print("   By requesting computeAlternativeRoutes and selecting min(distance)")
            
        else:
            print(f"\n❌ No routes in response")
            print(json.dumps(result, indent=2))
    else:
        print(f"\n❌ HTTP Error {response.status_code}")
        print(response.text)
        
except Exception as e:
    print(f"\n❌ ERROR: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
