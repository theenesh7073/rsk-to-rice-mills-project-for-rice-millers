#!/usr/bin/env python3
"""
Test the paired calculator with a small subset of data first
"""

import os
from dotenv import load_dotenv
from rsk_mill_paired_calculator import RSKMillPairedDistanceCalculator

load_dotenv()

def test_small_batch():
    """Test with just the first 100 pairs to validate the approach."""
    
    API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY')
    INPUT_FILE = "FOR DISTANCE 25.12.2025.xlsx"
    
    if not API_KEY:
        print("❌ API key not found")
        return
        
    print("🧪 Testing with first 100 pairs...")
    
    try:
        calculator = RSKMillPairedDistanceCalculator(API_KEY, INPUT_FILE, "test_100_pairs.xlsx")
        
        # Load data
        if not calculator.load_paired_data():
            print("❌ Failed to load data")
            return
            
        print(f"📊 Total pairs loaded: {len(calculator.paired_data)}")
        
        # Test with just first 100 pairs
        calculator.paired_data = calculator.paired_data.head(100)
        calculator.calculation_stats['total_pairs'] = len(calculator.paired_data)
        
        print(f"🧪 Testing with {len(calculator.paired_data)} pairs")
        
        # Run calculation
        success = calculator.calculate_distances(batch_size=1, delay=0.2)
        
        if success:
            calculator.create_output_excel()
            print("✅ Test successful! Creating full output...")
            
        print(f"Success: {calculator.calculation_stats['successful_calculations']}")
        print(f"Failed: {calculator.calculation_stats['failed_calculations']}")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_small_batch()