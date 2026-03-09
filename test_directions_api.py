#!/usr/bin/env python3
"""
Test Google Directions API to get shortest DISTANCE route
"""
import googlemaps
import json
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize Google Maps client
api_key = os.getenv('GOOGLE_MAPS_API_KEY')
gmaps = googlemaps.Client(key=api_key)

# Test coordinates
origin = "16.0247672,80.9144298"
destination = "17.074474,82.100555"

print("=" * 80)
print("TESTING GOOGLE DIRECTIONS API FOR SHORTEST DISTANCE")
print("=" * 80)
print(f"\nOrigin: {origin}")
print(f"Destination: {destination}")
print("\n" + "=" * 80)

try:
    # Request ALTERNATIVE ROUTES to find shortest distance
    result = gmaps.directions(
        origin=origin,
        destination=destination,
        mode='driving',
        units='metric',
        alternatives=True  # THIS IS KEY - get multiple route options
    )
    
    print(f"\n✅ API RETURNED {len(result)} ROUTE OPTIONS!\n")
    print("=" * 80)
    
    # Analyze all routes
    routes_info = []
    
    for i, route in enumerate(result):
        # Get total distance and duration for this route
        total_distance = 0
        total_duration = 0
        
        for leg in route['legs']:
            total_distance += leg['distance']['value']  # meters
            total_duration += leg['duration']['value']  # seconds
        
        distance_km = total_distance / 1000
        duration_mins = total_duration / 60
        duration_hrs = duration_mins / 60
        
        routes_info.append({
            'route_num': i + 1,
            'distance_meters': total_distance,
            'distance_km': distance_km,
            'duration_seconds': total_duration,
            'duration_mins': duration_mins,
            'duration_hrs': duration_hrs,
            'summary': route.get('summary', 'N/A')
        })
        
        print(f"ROUTE {i+1}:")
        print(f"  Summary: {route.get('summary', 'N/A')}")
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
    print(f"   Summary: {shortest_distance_route['summary']}")
    
    print(f"\n⚡ SHORTEST TIME ROUTE:")
    print(f"   Route #{shortest_time_route['route_num']}")
    print(f"   Distance: {shortest_time_route['distance_km']:.2f} km")
    print(f"   Time: {shortest_time_route['duration_hrs']:.2f} hours")
    print(f"   Summary: {shortest_time_route['summary']}")
    
    if shortest_distance_route['route_num'] != shortest_time_route['route_num']:
        diff_km = shortest_time_route['distance_km'] - shortest_distance_route['distance_km']
        diff_mins = shortest_distance_route['duration_mins'] - shortest_time_route['duration_mins']
        
        print(f"\n📊 DIFFERENCE:")
        print(f"   Shortest distance is {diff_km:.2f} km SHORTER")
        print(f"   But takes {diff_mins:.0f} minutes LONGER")
    else:
        print(f"\n✅ Same route is both shortest distance AND shortest time!")
    
    print("\n" + "=" * 80)
    print("CONCLUSION:")
    print("=" * 80)
    print("\n✅ YES! Directions API can get SHORTEST DISTANCE route")
    print("   By requesting alternatives=True and selecting min(distance)")
    
    print("\n" + "=" * 80)
        
except Exception as e:
    print(f"\n❌ ERROR: {str(e)}")
    import traceback
    traceback.print_exc()

print()
