# RSK-Mill Distance Calculator

A comprehensive Python solution for calculating road distances between Rural Service Kiosks (RSKs) and Mills using Google Distance Matrix API.

## Features

### 🔧 Core Functionality
- **4-Wheeler Vehicles ONLY**: All distances calculated exclusively for cars/trucks/vans (no other vehicle types)
- **All Road Types**: Includes all roads accessible to 4-wheelers including toll roads
- **Dynamic Processing**: Automatically detects any number of RSKs and mills in input file
- **Accurate Distance Calculation**: Uses Google Distance Matrix API for actual road distances
- **Complete Pairwise Calculation**: Calculates distance from EVERY RSK to EVERY mill
- **Sorted Output**: For each RSK, shows distances to ALL mills sorted from closest to farthest

### 📊 Comprehensive Output
Creates Excel file with multiple sheets:

1. **All_Sorted_Distances** (Primary Sheet): Every RSK-Mill combination sorted by RSK name and distance
2. **Closest_Mills**: Only the closest mill for each RSK
3. **Statistics_by_Mandal**: Analysis by administrative region
4. **Statistics_by_Mill**: Analysis by mill
5. **Processing_Summary**: Calculation statistics and metadata
6. **Original Data Sheets**: Preserved input data for reference
7. **Raw_Results**: All calculation results including failed attempts

### 🛡️ Robust Design
- **Error Handling**: Graceful handling of API errors and rate limiting
- **Progress Tracking**: Real-time display of calculation progress
- **Logging**: Comprehensive logging to file and console
- **Data Validation**: Automatic coordinate validation and cleaning
- **Flexible Configuration**: Adjustable batch sizes and API rate limiting

## Installation

1. **Install Python 3.7+**

2. **Install required packages:**
```bash
pip install -r requirements.txt
```

3. **Get Google Maps API Key:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Enable Distance Matrix API
   - Create an API key
   - Set billing (required for API usage)

## Usage

### Method 1: Interactive Mode (Recommended)
```bash
python interactive_calculator.py
```

The interactive mode will guide you through:
- API key configuration
- Input file selection
- Data preview
- Processing options
- Results viewing

### Method 2: Direct Script Mode
```bash
python rsk_mill_distance_calculator.py
```

Edit the main() function in the script to set your API key and file paths.

### Method 3: Create Sample Data (For Testing)
```bash
python create_sample_data.py
```

This creates a sample "for distance.xlsx" file for testing the system.

## Input File Format

Your Excel file should contain exactly two sheets:

### Sheet 1: RSKs
| Mandal | Cluster RSK for Procurement | LATITUDE | LONGITUDE |
|--------|------------------------------|----------|-----------|
| Mandal_A | RSK_001_Location | 17.3850 | 78.4867 |

### Sheet 2: Mills  
| S No | District | MILL_NAME | USER ID | LATITUDE | LONGITUDE |
|------|----------|-----------|---------|----------|-----------|
| 1 | District_X | Central Mill | MILL_001 | 17.4000 | 78.5000 |

## Configuration Options

### API Rate Limiting
- **Conservative**: 25 destinations per call, 0.2s delay (recommended)
- **Moderate**: 25 destinations per call, 0.1s delay  
- **Aggressive**: 25 destinations per call, 0.05s delay (high API limits only)
- **Custom**: User-defined settings

### Environment Variables
Set your API key as an environment variable:
```bash
# Windows
set GOOGLE_MAPS_API_KEY=your_api_key_here

# Linux/Mac
export GOOGLE_MAPS_API_KEY=your_api_key_here
```

## Output Details

### All_Sorted_Distances Sheet Columns:
- **RSK Information**: Name, Mandal, Coordinates
- **Mill Information**: Name, District, User ID, Coordinates  
- **Distance Data**: 
  - Rank (1 = closest, 2 = next closest, etc.)
  - Distance in kilometers
  - Distance in text format ("195 km")
  - Duration in text format ("3 hours 30 mins")
  - Calculation timestamp

### Statistics Sheets:
- **By Mandal**: Average distances, closest mills, RSK counts
- **By Mill**: Service areas, closest RSKs, distance ranges

## Cost Estimation

Google Distance Matrix API pricing (as of 2024):
- ~$0.005 per element (origin-destination pair)
- For 10 RSKs × 5 Mills = 50 calculations = ~$0.25
- For 100 RSKs × 20 Mills = 2,000 calculations = ~$10.00

## Error Handling

The system handles:
- Invalid coordinates
- API rate limiting
- Network connectivity issues
- Missing data
- File format errors

All errors are logged to `distance_calculation.log`

## Sample Usage Scenarios

### Small Scale (7 RSKs × 5 Mills = 35 calculations)
- Expected time: 1-2 minutes
- Expected cost: ~$0.18
- API calls: ~7 requests

### Medium Scale (25 RSKs × 15 Mills = 375 calculations)
- Expected time: 5-8 minutes  
- Expected cost: ~$1.88
- API calls: ~25 requests

### Large Scale (100 RSKs × 50 Mills = 5,000 calculations)
- Expected time: 20-30 minutes
- Expected cost: ~$25.00
- API calls: ~200 requests

## Troubleshooting

### Common Issues:

1. **API Key Error**: 
   - Verify API key is correct
   - Check that Distance Matrix API is enabled
   - Ensure billing is set up

2. **File Format Error**:
   - Check sheet names (should be Sheet 1 and Sheet 2, or adjust code)
   - Verify column names match exactly
   - Ensure coordinates are in decimal degrees

3. **Rate Limiting**:
   - Increase delay between API calls
   - Reduce batch size
   - Check your API quotas

4. **Coordinate Issues**:
   - Ensure latitude is between -90 and 90
   - Ensure longitude is between -180 and 180
   - Use decimal degrees format (not DMS)

## Files Description

- **`rsk_mill_distance_calculator.py`**: Core calculation engine
- **`interactive_calculator.py`**: User-friendly interactive interface  
- **`create_sample_data.py`**: Generates sample data for testing
- **`requirements.txt`**: Python package dependencies
- **`distance_calculation.log`**: Detailed operation logs
- **`for distance.xlsx`**: Input file (your data or sample)
- **`RSK_Mill_Distances_YYYYMMDD_HHMMSS.xlsx`**: Output file with results

## Support

For issues or questions:
1. Check the log file for detailed error messages
2. Verify your Google Maps API setup and billing
3. Test with the sample data first
4. Review the console output for progress information

## License

This project is for educational and operational use. Please respect Google Maps API terms of service and usage limits.