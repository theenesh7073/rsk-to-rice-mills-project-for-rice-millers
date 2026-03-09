#!/usr/bin/env python3
"""
Test Google Distance Matrix API with specific coordinates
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
print("TESTING GOOGLE DISTANCE MATRIX API")
print("=" * 80)
print(f"\nOrigin: {origin}")
print(f"Destination: {destination}")
print("\n" + "=" * 80)

try:
    # Make API call with same parameters as your code
    result = gmaps.distance_matrix(
        origins=[origin],
        destinations=[destination],
        mode='driving',  # 4-wheeler vehicles
        units='metric'
    )
    
    print("\n✅ API IS LIVE AND WORKING!\n")
    print("=" * 80)
    print("FULL API RESPONSE:")
    print("=" * 80)
    print(json.dumps(result, indent=2))
    
    # Extract the element
    if result['status'] == 'OK':
        element = result['rows'][0]['elements'][0]
        
        if element['status'] == 'OK':
            print("\n" + "=" * 80)
            print("EXTRACTED VALUES:")
            print("=" * 80)
            
            # DISTANCE
            distance_meters = element['distance']['value']
            distance_km = distance_meters / 1000
            distance_text = element['distance']['text']
            
            print(f"\n📏 DISTANCE:")
            print(f"   - Raw value: {distance_meters} meters")
            print(f"   - Converted: {distance_km:.2f} km")
            print(f"   - Human readable: {distance_text}")
            
            # DURATION (TIME)
            duration_seconds = element['duration']['value']
            duration_minutes = duration_seconds / 60
            duration_hours = duration_minutes / 60
            duration_text = element['duration']['text']
            
            print(f"\n⏱️  DURATION (TRAVEL TIME):")
            print(f"   - Raw value: {duration_seconds} seconds")
            print(f"   - Converted: {duration_minutes:.2f} minutes")
            print(f"   - Converted: {duration_hours:.2f} hours")
            print(f"   - Human readable: {duration_text}")
            
            print("\n" + "=" * 80)
            print("WHAT YOUR CURRENT CODE USES:")
            print("=" * 80)
            print(f"\n❌ USES DISTANCE: {distance_km:.2f} km")
            print(f"   (Sorts and selects based on kilometers)")
            
            print("\n" + "=" * 80)
            print("WHAT IT SHOULD USE FOR FASTEST DELIVERY:")
            print("=" * 80)
            print(f"\n✅ SHOULD USE DURATION: {duration_seconds} seconds ({duration_text})")
            print(f"   (Sorts and selects based on travel time)")
            
            print("\n" + "=" * 80)
            
        else:
            print(f"\n❌ Error getting route: {element['status']}")
    else:
        print(f"\n❌ API Error: {result['status']}")
        
except Exception as e:
    print(f"\n❌ ERROR: {str(e)}")

print("\n" + "=" * 80)
