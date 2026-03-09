import os
import sys
from dotenv import load_dotenv
from rsk_mill_distance_calculator import RSKMillDistanceCalculator

# Load environment variables from .env file
load_dotenv()


def get_api_key():
    """Get Google Maps API key from user input or environment variable."""
    # First, try to get from environment variable
    api_key = os.environ.get('GOOGLE_MAPS_API_KEY')
    
    if not api_key:
        print("Google Maps API Key required!")
        print("You can either:")
        print("1. Set environment variable: GOOGLE_MAPS_API_KEY")
        print("2. Enter it now")
        api_key = input("\nEnter your Google Maps API key: ").strip()
    
    if not api_key:
        print("ERROR: API key is required!")
        return None
    
    return api_key


def get_input_file():
    """Get input Excel file path from user."""
    default_file = "for distance.xlsx"
    
    if os.path.exists(default_file):
        use_default = input(f"\nFound '{default_file}' in current directory. Use this file? (y/n): ").strip().lower()
        if use_default == 'y':
            return default_file
    
    while True:
        file_path = input("\nEnter path to your Excel file: ").strip()
        if os.path.exists(file_path):
            return file_path
        else:
            print(f"File '{file_path}' not found. Please try again.")


def configure_processing_options():
    """Configure processing options."""
    print("\n" + "="*50)
    print("PROCESSING CONFIGURATION")
    print("="*50)
    
    # API rate limiting options
    print("\nAPI Rate Limiting Options:")
    print("1. Conservative (25 destinations per call, 0.2s delay) - Recommended for most users")
    print("2. Moderate (25 destinations per call, 0.1s delay)")
    print("3. Aggressive (25 destinations per call, 0.05s delay) - Only if you have high API limits")
    print("4. Custom")
    
    choice = input("\nSelect option (1-4): ").strip()
    
    if choice == "1":
        return 25, 0.2
    elif choice == "2":
        return 25, 0.1
    elif choice == "3":
        return 25, 0.05
    elif choice == "4":
        try:
            batch_size = int(input("Enter batch size (1-25): "))
            delay = float(input("Enter delay between calls (seconds): "))
            return max(1, min(25, batch_size)), max(0.01, delay)
        except ValueError:
            print("Invalid input, using conservative settings")
            return 25, 0.2
    else:
        print("Invalid choice, using conservative settings")
        return 25, 0.2


def display_preview(calculator):
    """Display data preview before processing."""
    print("\n" + "="*50)
    print("DATA PREVIEW & CALCULATION MODE")
    print("="*50)
    
    print("🚛 VEHICLE TYPE: 4-WHEELER VEHICLES ONLY (Cars/Trucks/Vans)")
    print("📍 ROUTING MODE: Driving on roads accessible to 4-wheelers")
    print("🛣️  ROAD TYPES: All roads including toll roads (no restrictions)")
    print("📏 DISTANCE TYPE: Actual road distances for 4-wheeler logistics planning")
    
    print(f"\n📍 RSKs loaded: {len(calculator.rsks_data)}")
    print("\nFirst 3 RSKs:")
    for i, row in calculator.rsks_data.head(3).iterrows():
        print(f"  {i+1}. {row['Cluster RSK for Procurement']} ({row['Mandal']})")
    
    print(f"\n🏭 Mills loaded: {len(calculator.mills_data)}")
    print("\nFirst 3 Mills:")
    for i, row in calculator.mills_data.head(3).iterrows():
        print(f"  {i+1}. {row['MILL_NAME']} ({row['District']})")
    
    print(f"\n📊 Total 4-wheeler distance calculations needed: {len(calculator.rsks_data) * len(calculator.mills_data):,}")
    
    # Estimate cost and time
    total_calls = len(calculator.rsks_data) * ((len(calculator.mills_data) - 1) // 25 + 1)
    estimated_cost = total_calls * 0.005  # $0.005 per call (approximate)
    estimated_time_minutes = total_calls * 0.2 / 60  # Assuming 0.2s per call
    
    print(f"📈 Estimated Google Maps API calls: {total_calls}")
    print(f"💰 Estimated cost: ${estimated_cost:.2f}")
    print(f"⏱️ Estimated time: {estimated_time_minutes:.1f} minutes")


def main():
    """Enhanced main function with interactive configuration."""
    print("=" * 60)
    print("🚀 RSK-MILL DISTANCE CALCULATOR")
    print("=" * 60)
    print("This tool calculates road distances between Rural Service Kiosks")
    print("and Mills using Google Distance Matrix API.")
    print("=" * 60)
    
    try:
        # Step 1: Get API key
        print("\n📋 STEP 1: Google Maps API Configuration")
        api_key = get_api_key()
        if not api_key:
            return
        
        # Step 2: Get input file
        print("\n📂 STEP 2: Input File Selection")
        input_file = get_input_file()
        
        # Step 3: Initialize and load data
        print("\n🔄 STEP 3: Loading Data...")
        calculator = RSKMillDistanceCalculator(api_key, input_file)
        
        if not calculator.load_data():
            print("❌ Failed to load data. Please check your Excel file format.")
            return
        
        # Step 4: Display preview
        display_preview(calculator)
        
        # Step 5: Confirm processing
        print("\n" + "="*50)
        proceed = input("\nProceed with distance calculations? (y/n): ").strip().lower()
        if proceed != 'y':
            print("Operation cancelled.")
            return
        
        # Step 6: Configure processing
        batch_size, delay = configure_processing_options()
        
        # Step 7: Run analysis
        print("\n🔥 STEP 4: Starting Distance Calculations...")
        print("This may take several minutes depending on the number of RSKs and Mills.")
        print("Progress will be displayed below...")
        
        success = calculator.run_complete_analysis(batch_size=batch_size, delay=delay)
        
        # Step 8: Display results
        if success:
            print("\n" + "="*60)
            print("🎉 ANALYSIS COMPLETED SUCCESSFULLY!")
            print("="*60)
            print(f"📊 Results saved to: {calculator.output_file}")
            print(f"📈 Success rate: {(calculator.calculation_stats['successful_calculations'] / calculator.calculation_stats['total_combinations']) * 100:.1f}%")
            print(f"⏱️ Processing time: {(calculator.calculation_stats['end_time'] - calculator.calculation_stats['start_time']).total_seconds() / 60:.1f} minutes")
            
            print("\n📋 Output file contains the following sheets:")
            print("  1. All_Sorted_Distances - Main results (all RSK-Mill combinations)")
            print("  2. Closest_Mills - Nearest mill for each RSK")
            print("  3. Statistics_by_Mandal - Analysis by administrative region")
            print("  4. Statistics_by_Mill - Analysis by mill")
            print("  5. Processing_Summary - Calculation statistics")
            print("  6-8. Original data and raw results")
            
            # Ask if user wants to open the file
            open_file = input(f"\nWould you like to open the results file? (y/n): ").strip().lower()
            if open_file == 'y':
                try:
                    os.startfile(calculator.output_file)  # Windows
                except AttributeError:
                    os.system(f"open '{calculator.output_file}'")  # macOS
                except:
                    print(f"Please manually open: {calculator.output_file}")
        
        else:
            print("\n❌ ANALYSIS FAILED")
            print("Please check the log file 'distance_calculation.log' for detailed error information.")
    
    except KeyboardInterrupt:
        print("\n\n⏹️ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        print("Please check the log file 'distance_calculation.log' for more details.")


if __name__ == "__main__":
    main()