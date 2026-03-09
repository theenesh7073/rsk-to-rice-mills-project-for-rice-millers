#!/usr/bin/env python3
"""
RSK-Mill Distance Calculator
Calculates SHORTEST DISTANCE (not fastest time) between RSKs and Mills
Supports 2-sheet format: RSKs sheet + Mills sheet (creates all combinations)
Uses Google Directions API with alternatives=True to find shortest distance route
"""

import pandas as pd
from itertools import product
import googlemaps
import numpy as np
from datetime import datetime
import time
import os
import logging
from typing import List, Dict, Tuple, Optional
from tqdm import tqdm
import xlsxwriter
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils.dataframe import dataframe_to_rows
from dotenv import load_dotenv
import warnings
warnings.filterwarnings('ignore')

# Load environment variables from .env file
load_dotenv()


class RSKMillPairedDistanceCalculator:
    """
    Calculator for RSK-Mill distances with 2-sheet Excel format:
    - RSKs sheet: Mandal | Cluster RSK for Procurement | LATITUDE | LONGITUDE
    - Mills sheet: S No | Mandal | MILL_NAME | LATITUDE | LONGITUDE
    
    Creates ALL combinations (RSKs × Mills) and calculates SHORTEST DISTANCE routes
    Uses Google Directions API with alternatives=True to find shortest distance (not fastest time)
    """
    
    def __init__(self, api_key: str, input_file: str, output_file: str = None):
        """Initialize the paired calculator."""
        self.api_key = api_key
        self.input_file = input_file
        self.output_file = output_file or f"RSK_Mill_Paired_Distances_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        self.gmaps = googlemaps.Client(key=api_key)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('rsk_mill_paired_calculator.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Data storage
        self.paired_data = None
        self.distance_results = []
        
        # Statistics tracking
        self.calculation_stats = {
            'total_pairs': 0,
            'successful_calculations': 0,
            'failed_calculations': 0,
            'start_time': None,
            'end_time': None
        }
        
        # Vehicle routing configuration - EXCLUSIVELY FOR 4-WHEELER VEHICLES
        # USES DIRECTIONS API with alternatives=True to find SHORTEST DISTANCE (not fastest time)
        self.vehicle_config = {
            'mode': 'driving',          # 4-wheeler vehicles ONLY (cars/trucks/vans)
            'units': 'metric',          # Kilometers for distance
            'alternatives': True,       # Get multiple route options
            'optimize_for': 'distance', # Select route with SHORTEST DISTANCE
            'vehicle_type': '4-wheeler-only'  # EXPLICITLY for 4-wheelers
        }

    def load_paired_data(self) -> bool:
        """Load RSK and Mill data from 2-sheet Excel file and create all combinations."""
        try:
            self.logger.info(f"Loading data from {self.input_file}")
            
            # Read both sheets
            xl = pd.ExcelFile(self.input_file)
            self.logger.info(f"Found sheets: {xl.sheet_names}")
            
            # Load RSKs sheet
            df_rsks = pd.read_excel(xl, sheet_name='RSKs')
            self.logger.info(f"RSKs sheet columns: {df_rsks.columns.tolist()}")
            self.logger.info(f"Loaded {len(df_rsks)} RSKs")
            
            # Load Mills sheet
            df_mills = pd.read_excel(xl, sheet_name='Mills')
            self.logger.info(f"Mills sheet columns: {df_mills.columns.tolist()}")
            self.logger.info(f"Loaded {len(df_mills)} Mills")
            
            # Standardize RSK columns
            df_rsks = df_rsks.rename(columns={
                'Mandal': 'RSK_Mandal',
                'Cluster RSK for Procurement': 'RSK_Name',
                'LATITUDE': 'RSK_Latitude',
                'LONGITUDE': 'RSK_Longitude'
            })
            
            # Standardize Mill columns
            df_mills = df_mills.rename(columns={
                'Mandal': 'Mill_Mandal',
                'MILL_NAME': 'Mill_Name',
                'LATITUDE': 'Mill_Latitude',
                'LONGITUDE': 'Mill_Longitude'
            })
            
            # Clean and validate coordinates
            for col in ['RSK_Latitude', 'RSK_Longitude']:
                df_rsks[col] = pd.to_numeric(df_rsks[col], errors='coerce')
            for col in ['Mill_Latitude', 'Mill_Longitude']:
                df_mills[col] = pd.to_numeric(df_mills[col], errors='coerce')
            
            # Remove rows with invalid coordinates
            df_rsks = df_rsks.dropna(subset=['RSK_Latitude', 'RSK_Longitude'])
            df_mills = df_mills.dropna(subset=['Mill_Latitude', 'Mill_Longitude'])
            
            self.logger.info(f"Valid RSKs: {len(df_rsks)}, Valid Mills: {len(df_mills)}")
            
            # Create ALL combinations of RSKs × Mills
            self.logger.info(f"Creating all RSK-Mill combinations ({len(df_rsks)} × {len(df_mills)} = {len(df_rsks) * len(df_mills)} pairs)...")
            
            pairs = []
            for _, rsk in df_rsks.iterrows():
                for _, mill in df_mills.iterrows():
                    pairs.append({
                        'RSK_Mandal': rsk['RSK_Mandal'],
                        'RSK_Name': rsk['RSK_Name'],
                        'RSK_Latitude': rsk['RSK_Latitude'],
                        'RSK_Longitude': rsk['RSK_Longitude'],
                        'Mill_Mandal': mill['Mill_Mandal'],
                        'Mill_Name': mill['Mill_Name'],
                        'Mill_Latitude': mill['Mill_Latitude'],
                        'Mill_Longitude': mill['Mill_Longitude']
                    })
            
            self.paired_data = pd.DataFrame(pairs)
            
            self.calculation_stats['total_pairs'] = len(self.paired_data)
            self.logger.info(f"Created {len(self.paired_data)} RSK-Mill pairs for calculation")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading data: {str(e)}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False

    def calculate_distances(self, delay: float = 0.15) -> bool:
        """Calculate SHORTEST DISTANCE for all RSK-Mill pairs using Directions API with alternatives."""
        try:
            self.logger.info("Starting SHORTEST DISTANCE calculations using Directions API...")
            self.logger.info("Note: This finds the route with minimum kilometers, not fastest time")
            self.calculation_stats['start_time'] = datetime.now()
            
            # Directions API requires individual calls (no batch processing)
            # Each call gets multiple route alternatives and selects shortest distance
            with tqdm(total=len(self.paired_data), desc="Calculating shortest distances") as pbar:
                for idx, row in self.paired_data.iterrows():
                    try:
                        origin = f"{row['RSK_Latitude']},{row['RSK_Longitude']}"
                        destination = f"{row['Mill_Latitude']},{row['Mill_Longitude']}"
                        
                        # Get multiple route alternatives using Directions API
                        routes = self.gmaps.directions(
                            origin=origin,
                            destination=destination,
                            mode=self.vehicle_config['mode'],      # 4-wheeler driving
                            units=self.vehicle_config['units'],    # Metric units
                            alternatives=True                      # Get multiple route options
                        )
                        
                        if routes and len(routes) > 0:
                            # Find the route with SHORTEST DISTANCE (not fastest time)
                            shortest_route = None
                            min_distance = float('inf')
                            
                            for route in routes:
                                # Calculate total distance for this route
                                total_distance = sum(leg['distance']['value'] for leg in route['legs'])
                                
                                if total_distance < min_distance:
                                    min_distance = total_distance
                                    shortest_route = route
                            
                            # Extract data from shortest distance route
                            if shortest_route:
                                total_distance_meters = sum(leg['distance']['value'] for leg in shortest_route['legs'])
                                total_duration_seconds = sum(leg['duration']['value'] for leg in shortest_route['legs'])
                                
                                distance_km = total_distance_meters / 1000
                                duration_hours = total_duration_seconds / 3600
                                duration_mins = total_duration_seconds / 60
                                
                                # Format duration as human-readable
                                hours = int(duration_hours)
                                mins = int(duration_mins % 60)
                                if hours > 0:
                                    duration_text = f"{hours} hour{'s' if hours > 1 else ''} {mins} min{'s' if mins != 1 else ''}"
                                else:
                                    duration_text = f"{mins} min{'s' if mins != 1 else ''}"
                                
                                route_summary = shortest_route.get('summary', 'N/A')
                                
                                result_record = {
                                    **row.to_dict(),
                                    'Road Distance (km)': distance_km,
                                    'Distance (human)': f"{distance_km:.2f} km",
                                    'Duration': duration_text,
                                    'Route Summary': route_summary,
                                    'Total Alternatives': len(routes),
                                    'Calculation Status': 'OK',
                                    'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                }
                                
                                self.distance_results.append(result_record)
                                self.calculation_stats['successful_calculations'] += 1
                            else:
                                raise Exception("No valid route found")
                        else:
                            # No routes found
                            self.logger.warning(f"No routes found for {row['RSK_Name']} to {row['Mill_Name']}")
                            
                            result_record = {
                                **row.to_dict(),
                                'Road Distance (km)': None,
                                'Distance (human)': 'N/A',
                                'Duration': 'N/A',
                                'Route Summary': 'N/A',
                                'Total Alternatives': 0,
                                'Calculation Status': 'ZERO_RESULTS',
                                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            }
                            
                            self.distance_results.append(result_record)
                            self.calculation_stats['failed_calculations'] += 1
                    
                    except Exception as e:
                        self.logger.error(f"Error calculating distance for {row['RSK_Name']} -> {row['Mill_Name']}: {str(e)}")
                        
                        result_record = {
                            **row.to_dict(),
                            'Road Distance (km)': None,
                            'Distance (human)': 'N/A',
                            'Duration': 'N/A',
                            'Route Summary': 'N/A',
                            'Total Alternatives': 0,
                            'Calculation Status': 'ERROR',
                            'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        }
                        
                        self.distance_results.append(result_record)
                        self.calculation_stats['failed_calculations'] += 1
                    
                    # Update progress bar
                    pbar.update(1)
                    
                    # Add delay to avoid rate limiting
                    time.sleep(delay)
            
            self.calculation_stats['end_time'] = datetime.now()
            self.logger.info(f"SHORTEST DISTANCE calculations completed. Success: {self.calculation_stats['successful_calculations']}, Failed: {self.calculation_stats['failed_calculations']}")
            
            return len(self.distance_results) > 0
            
        except Exception as e:
            self.logger.error(f"Error in distance calculations: {str(e)}")
            return False

    # Old Distance Matrix API methods removed - now using Directions API with alternatives

    def create_output_excel(self) -> bool:
        """Create the comprehensive output Excel file."""
        try:
            self.logger.info(f"Creating output Excel file: {self.output_file}")
            
            # Convert results to DataFrame
            df_all = pd.DataFrame(self.distance_results)
            
            if df_all.empty:
                self.logger.error("No results to write to Excel")
                return False
            
            # Sort by distance (closest first, NaN values last)
            df_all = df_all.sort_values('Road Distance (km)', na_position='last')
            
            # Add rank based on distance
            df_all['Rank'] = df_all['Road Distance (km)'].rank(method='min', na_option='bottom')
            
            # Create different views of the data
            # Filter out NaN distances for closest calculations
            df_valid = df_all.dropna(subset=['Road Distance (km)'])
            
            if len(df_valid) > 0:
                df_closest_per_rsk = df_valid.loc[df_valid.groupby('RSK_Name')['Road Distance (km)'].idxmin()].copy()
                df_closest_per_mill = df_valid.loc[df_valid.groupby('Mill_Name')['Road Distance (km)'].idxmin()].copy()
            else:
                # Fallback if no valid distances
                df_closest_per_rsk = pd.DataFrame()
                df_closest_per_mill = pd.DataFrame()
            
            # Statistics by Mandal (RSK Mandal) - only use valid distances
            if 'RSK_Mandal' in df_all.columns:
                mandal_stats = df_valid.groupby('RSK_Mandal').agg({
                    'Road Distance (km)': ['mean', 'min', 'max', 'count'],
                    'RSK_Name': 'nunique'
                }).round(2)
                mandal_col = 'RSK_Mandal'
            elif 'Mandal Name' in df_all.columns:
                mandal_stats = df_valid.groupby('Mandal Name').agg({
                    'Road Distance (km)': ['mean', 'min', 'max', 'count'],
                    'RSK_Name': 'nunique'
                }).round(2) 
                mandal_col = 'Mandal Name'
            else:
                # Create dummy mandal stats if no mandal column exists
                mandal_stats = pd.DataFrame(columns=['Mandal', 'Avg Distance (km)', 'Min Distance (km)', 'Max Distance (km)', 'Total Pairs', 'Unique RSKs'])
                mandal_col = None
            
            if mandal_col and len(mandal_stats) > 0:
                mandal_stats.columns = ['Avg Distance (km)', 'Min Distance (km)', 'Max Distance (km)', 'Total Pairs', 'Unique RSKs']
                mandal_stats = mandal_stats.reset_index()
            
            # Statistics by Mill - only use valid distances
            mill_stats = df_valid.groupby('Mill_Name').agg({
                'Road Distance (km)': ['mean', 'min', 'max', 'count'],
                'RSK_Name': 'nunique'
            }).round(2)
            mill_stats.columns = ['Avg Distance (km)', 'Min Distance (km)', 'Max Distance (km)', 'Total Pairs', 'Unique RSKs']
            mill_stats = mill_stats.reset_index()
            
            # Processing summary
            processing_time = (self.calculation_stats['end_time'] - self.calculation_stats['start_time']).total_seconds() / 60
            summary_data = {
                'Metric': [
                    'Total Pairs Processed',
                    'Successful Calculations', 
                    'Failed Calculations',
                    'Success Rate (%)',
                    'Processing Time (minutes)',
                    'Vehicle Type',
                    'Calculation Date'
                ],
                'Value': [
                    self.calculation_stats['total_pairs'],
                    self.calculation_stats['successful_calculations'],
                    self.calculation_stats['failed_calculations'],
                    round((self.calculation_stats['successful_calculations'] / self.calculation_stats['total_pairs']) * 100, 2),
                    round(processing_time, 2),
                    self.vehicle_config['vehicle_type'],
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            
            # Write to Excel with multiple sheets
            with pd.ExcelWriter(self.output_file, engine='xlsxwriter') as writer:
                # Main results - all pairs sorted by distance
                df_all.to_excel(writer, sheet_name='All_Sorted_Distances', index=False)
                
                # Closest mill for each RSK (for procurement routing)
                df_closest_per_rsk.to_excel(writer, sheet_name='Closest_Mills_per_RSK', index=False)
                
                # Closest RSK for each mill (for mill capacity planning)
                df_closest_per_mill.to_excel(writer, sheet_name='Closest_RSKs_per_Mill', index=False)
                
                # Statistics sheets
                mandal_stats.to_excel(writer, sheet_name='Statistics_by_Mandal', index=False)
                mill_stats.to_excel(writer, sheet_name='Statistics_by_Mill', index=False)
                summary_df.to_excel(writer, sheet_name='Processing_Summary', index=False)
                
                # Original data for reference
                self.paired_data.to_excel(writer, sheet_name='Original_Paired_Data', index=False)
                
                # Raw results (including failed calculations)
                df_all.to_excel(writer, sheet_name='Raw_Results', index=False)
            
            self.logger.info(f"Excel file created successfully: {self.output_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating Excel file: {str(e)}")
            return False

    def run_complete_analysis(self, delay: float = 0.15) -> bool:
        """Run the complete analysis pipeline using Directions API for shortest distance."""
        try:
            self.logger.info("Starting complete RSK-Mill SHORTEST DISTANCE analysis...")
            
            # Load paired data
            if not self.load_paired_data():
                return False
            
            # Calculate shortest distances using Directions API
            if not self.calculate_distances(delay=delay):
                return False
            
            # Create output Excel
            if not self.create_output_excel():
                return False
            
            self.logger.info("SHORTEST DISTANCE analysis completed successfully!")
            self.logger.info(f"Results saved to: {self.output_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error in complete analysis: {str(e)}")
            return False


def main():
    """Main function to run the distance calculator."""
    # Configuration
    API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY')
    INPUT_FILE = "for distance 11.01.26.xlsx"  # 2-sheet format: RSKs + Mills
    OUTPUT_FILE = None  # Will auto-generate if None
    
    print("=" * 60)
    print("RSK-Mill SHORTEST DISTANCE Calculator")
    print("Uses Directions API to find shortest distance (not fastest time)")
    print("=" * 60)
    
    # Validate inputs
    if not API_KEY:
        print("ERROR: Please set your Google Maps API key in the .env file")
        return
    
    if not os.path.exists(INPUT_FILE):
        print(f"ERROR: Input file '{INPUT_FILE}' not found")
        return
    
    try:
        # Initialize calculator
        calculator = RSKMillPairedDistanceCalculator(API_KEY, INPUT_FILE, OUTPUT_FILE)
        
        # Run complete analysis with Directions API (no batching)
        success = calculator.run_complete_analysis(
            delay=0.05      # Minimal delay for fastest processing (20 req/sec)
        )
        
        if success:
            print(f"\n✅ Analysis completed successfully!")
            print(f"📊 Results saved to: {calculator.output_file}")
            print(f"📈 Success rate: {(calculator.calculation_stats['successful_calculations'] / calculator.calculation_stats['total_pairs']) * 100:.1f}%")
        else:
            print("\n❌ Analysis failed. Check the log file for details.")
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")


if __name__ == "__main__":
    main()