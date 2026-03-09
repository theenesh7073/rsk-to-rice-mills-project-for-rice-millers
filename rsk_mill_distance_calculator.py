import pandas as pd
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


class RSKMillDistanceCalculator:
    """
    A comprehensive system to calculate road distances between Rural Service Kiosks (RSKs) 
    and Mills using Google Distance Matrix API.
    
    IMPORTANT: This system is designed EXCLUSIVELY for 4-wheeler vehicles only:
    - Cars, trucks, vans, and similar 4-wheel vehicles
    - Road distances accessible to 4-wheelers (including toll roads)
    - NOT for walking, cycling, motorcycles, or public transport
    - Suitable for logistics and procurement operations using 4-wheel vehicles
    """
    
    def __init__(self, api_key: str, input_file: str, output_file: str = None):
        """
        Initialize the calculator with API key and file paths.
        
        Args:
            api_key: Google Maps API key
            input_file: Path to input Excel file
            output_file: Path to output Excel file (optional)
        """
        self.api_key = api_key
        self.input_file = input_file
        self.output_file = output_file or f"RSK_Mill_Distances_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        self.gmaps = googlemaps.Client(key=api_key)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('distance_calculation.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Data storage
        self.rsks_data = None
        self.mills_data = None
        self.distance_results = []
        self.calculation_stats = {
            'total_combinations': 0,
            'successful_calculations': 0,
            'failed_calculations': 0,
            'start_time': None,
            'end_time': None
        }
        
        # Vehicle routing configuration - EXCLUSIVELY FOR 4-WHEELER VEHICLES
        self.vehicle_config = {
            'mode': 'driving',          # 4-wheeler vehicles ONLY (cars/trucks/vans)
            'units': 'metric',          # Kilometers for distance
            'avoid': None,              # No restrictions - include toll roads
            'vehicle_type': '4-wheeler-only'  # EXPLICITLY for 4-wheelers
        }
    
    def load_data(self) -> bool:
        """
        Load RSK and Mill data from Excel file.
        
        Returns:
            bool: True if data loaded successfully, False otherwise
        """
        try:
            self.logger.info(f"Loading data from {self.input_file}")
            
            # Read RSKs data (Sheet 1)
            self.rsks_data = pd.read_excel(self.input_file, sheet_name=0)
            self.logger.info(f"Loaded {len(self.rsks_data)} RSKs")
            
            # Read Mills data (Sheet 2)
            self.mills_data = pd.read_excel(self.input_file, sheet_name=1)
            self.logger.info(f"Loaded {len(self.mills_data)} Mills")
            
            # Validate required columns
            required_rsk_cols = ['Mandal', 'Cluster RSK for Procurement', 'LATITUDE', 'LONGITUDE']
            required_mill_cols = ['S No', 'District', 'MILL_NAME', 'USER ID', 'LATITUDE', 'LONGITUDE']
            
            missing_rsk_cols = [col for col in required_rsk_cols if col not in self.rsks_data.columns]
            missing_mill_cols = [col for col in required_mill_cols if col not in self.mills_data.columns]
            
            if missing_rsk_cols:
                self.logger.error(f"Missing RSK columns: {missing_rsk_cols}")
                return False
            
            if missing_mill_cols:
                self.logger.error(f"Missing Mill columns: {missing_mill_cols}")
                return False
            
            # Clean and validate coordinates
            self.rsks_data = self._clean_coordinates(self.rsks_data)
            self.mills_data = self._clean_coordinates(self.mills_data)
            
            self.calculation_stats['total_combinations'] = len(self.rsks_data) * len(self.mills_data)
            self.logger.info(f"Total RSK-Mill combinations to calculate: {self.calculation_stats['total_combinations']}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading data: {str(e)}")
            return False
    
    def configure_vehicle_routing(self, include_tolls: bool = True, avoid_ferries: bool = False):
        """
        Configure routing options for 4-wheeler vehicles ONLY.
        
        Args:
            include_tolls: Whether to include toll roads (default: True - no toll avoidance)
            avoid_ferries: Whether to avoid ferries (optional for certain regions)
        
        Note: This system is designed EXCLUSIVELY for 4-wheeler vehicles.
        """
        self.logger.info("Configuring routing for 4-wheeler vehicles ONLY")
        
        avoid_list = []
        if not include_tolls:
            avoid_list.append("tolls")
        if avoid_ferries:
            avoid_list.append("ferries")
            
        self.vehicle_config.update({
            'mode': 'driving',                      # ONLY for 4-wheeler vehicles
            'units': 'metric',                      # Kilometers for distance
            'avoid': "|".join(avoid_list) if avoid_list else None,
            'vehicle_type': '4-wheeler-only'
        })
        
        self.logger.info(f"4-wheeler vehicle configuration: {self.vehicle_config}")
    
    def _clean_coordinates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate coordinate data.
        
        Args:
            df: DataFrame with LATITUDE and LONGITUDE columns
            
        Returns:
            DataFrame with cleaned coordinates
        """
        # Remove rows with missing coordinates
        initial_count = len(df)
        df = df.dropna(subset=['LATITUDE', 'LONGITUDE'])
        
        # Validate coordinate ranges
        df = df[
            (df['LATITUDE'].between(-90, 90)) & 
            (df['LONGITUDE'].between(-180, 180))
        ]
        
        final_count = len(df)
        if initial_count != final_count:
            self.logger.warning(f"Removed {initial_count - final_count} rows with invalid coordinates")
        
        return df
    
    def calculate_distances(self, batch_size: int = 25, delay: float = 0.1) -> bool:
        """
        Calculate distances between all RSK-Mill combinations using Google Distance Matrix API.
        
        Args:
            batch_size: Number of destinations per API call (max 25 for Google)
            delay: Delay between API calls to avoid rate limiting
            
        Returns:
            bool: True if calculations completed successfully
        """
        try:
            self.logger.info("Starting distance calculations...")
            self.calculation_stats['start_time'] = datetime.now()
            
            total_combinations = len(self.rsks_data) * len(self.mills_data)
            
            with tqdm(total=total_combinations, desc="Calculating distances") as pbar:
                for rsk_idx, rsk_row in self.rsks_data.iterrows():
                    rsk_location = f"{rsk_row['LATITUDE']},{rsk_row['LONGITUDE']}"
                    
                    # Process mills in batches
                    for batch_start in range(0, len(self.mills_data), batch_size):
                        batch_end = min(batch_start + batch_size, len(self.mills_data))
                        batch_mills = self.mills_data.iloc[batch_start:batch_end]
                        
                        # Prepare destinations for this batch
                        destinations = []
                        for mill_idx, mill_row in batch_mills.iterrows():
                            destinations.append(f"{mill_row['LATITUDE']},{mill_row['LONGITUDE']}")
                        
                        # Make API call - EXCLUSIVELY FOR 4-WHEELER VEHICLES ONLY
                        # This ensures road distances suitable ONLY for cars/trucks/vans
                        try:
                            result = self.gmaps.distance_matrix(
                                origins=[rsk_location],
                                destinations=destinations,
                                mode=self.vehicle_config['mode'],      # 4-wheeler vehicles ONLY
                                units=self.vehicle_config['units'],    # Kilometers and meters
                                # Note: No toll avoidance - include all roads accessible to 4-wheelers
                            )
                            
                            # Process results
                            if result['status'] == 'OK':
                                self._process_batch_results(rsk_row, batch_mills, result)
                                self.calculation_stats['successful_calculations'] += len(destinations)
                            else:
                                self.logger.error(f"API error for RSK {rsk_row['Cluster RSK for Procurement']}: {result['status']}")
                                self.calculation_stats['failed_calculations'] += len(destinations)
                        
                        except Exception as e:
                            self.logger.error(f"Error calculating distances for RSK {rsk_row['Cluster RSK for Procurement']}: {str(e)}")
                            self.calculation_stats['failed_calculations'] += len(destinations)
                        
                        # Update progress bar
                        pbar.update(len(destinations))
                        
                        # Add delay to avoid rate limiting
                        time.sleep(delay)
            
            self.calculation_stats['end_time'] = datetime.now()
            self.logger.info(f"Distance calculations completed. Success: {self.calculation_stats['successful_calculations']}, Failed: {self.calculation_stats['failed_calculations']}")
            
            return len(self.distance_results) > 0
            
        except Exception as e:
            self.logger.error(f"Error in distance calculations: {str(e)}")
            return False
    
    def _process_batch_results(self, rsk_row: pd.Series, batch_mills: pd.DataFrame, api_result: dict):
        """
        Process results from a single API batch call.
        
        Args:
            rsk_row: RSK data row
            batch_mills: Batch of mill data
            api_result: Google Distance Matrix API response
        """
        elements = api_result['rows'][0]['elements']
        
        for idx, (mill_idx, mill_row) in enumerate(batch_mills.iterrows()):
            element = elements[idx]
            
            distance_data = {
                # RSK Information
                'RSK_Mandal': rsk_row['Mandal'],
                'RSK_Name': rsk_row['Cluster RSK for Procurement'],
                'RSK_Latitude': rsk_row['LATITUDE'],
                'RSK_Longitude': rsk_row['LONGITUDE'],
                
                # Mill Information
                'Mill_Serial_No': mill_row['S No'],
                'Mill_District': mill_row['District'],
                'Mill_Name': mill_row['MILL_NAME'],
                'Mill_User_ID': mill_row['USER ID'],
                'Mill_Latitude': mill_row['LATITUDE'],
                'Mill_Longitude': mill_row['LONGITUDE'],
                
                # Distance and Duration
                'Status': element['status'],
                'Distance_Meters': None,
                'Distance_KM': None,
                'Distance_Text': None,
                'Duration_Seconds': None,
                'Duration_Text': None,
                'Calculation_Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            if element['status'] == 'OK':
                distance_data.update({
                    'Distance_Meters': element['distance']['value'],
                    'Distance_KM': round(element['distance']['value'] / 1000, 2),
                    'Distance_Text': element['distance']['text'],
                    'Duration_Seconds': element['duration']['value'],
                    'Duration_Text': element['duration']['text']
                })
            else:
                self.logger.warning(f"Distance calculation failed for RSK {rsk_row['Cluster RSK for Procurement']} to Mill {mill_row['MILL_NAME']}: {element['status']}")
            
            self.distance_results.append(distance_data)
    
    def create_output_excel(self):
        """
        Create comprehensive Excel output with multiple sheets.
        """
        try:
            self.logger.info(f"Creating output Excel file: {self.output_file}")
            
            # Convert results to DataFrame
            results_df = pd.DataFrame(self.distance_results)
            
            # Filter successful calculations only for main analysis
            successful_results = results_df[results_df['Status'] == 'OK'].copy()
            
            if len(successful_results) == 0:
                self.logger.error("No successful distance calculations found!")
                return False
            
            with pd.ExcelWriter(self.output_file, engine='xlsxwriter') as writer:
                # 1. All Sorted Distances (Primary Sheet)
                sorted_distances = self._create_all_sorted_distances(successful_results)
                sorted_distances.to_excel(writer, sheet_name='All_Sorted_Distances', index=False)
                
                # 2. Closest Mills
                closest_mills = self._create_closest_mills(successful_results)
                closest_mills.to_excel(writer, sheet_name='Closest_Mills', index=False)
                
                # 3. Statistics by Mandal
                mandal_stats = self._create_mandal_statistics(successful_results)
                mandal_stats.to_excel(writer, sheet_name='Statistics_by_Mandal', index=False)
                
                # 4. Statistics by Mill
                mill_stats = self._create_mill_statistics(successful_results)
                mill_stats.to_excel(writer, sheet_name='Statistics_by_Mill', index=False)
                
                # 5. Processing Summary
                summary = self._create_processing_summary()
                summary.to_excel(writer, sheet_name='Processing_Summary', index=False)
                
                # 6. Original RSK Data
                self.rsks_data.to_excel(writer, sheet_name='Original_RSK_Data', index=False)
                
                # 7. Original Mill Data
                self.mills_data.to_excel(writer, sheet_name='Original_Mill_Data', index=False)
                
                # 8. Raw Results (including failed calculations)
                results_df.to_excel(writer, sheet_name='Raw_Results', index=False)
            
            # Apply formatting
            self._format_excel_output()
            
            self.logger.info(f"Excel file created successfully: {self.output_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating Excel output: {str(e)}")
            return False
    
    def _create_all_sorted_distances(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create the main sorted distances sheet."""
        # Add ranking for each RSK
        df_sorted = df.sort_values(['RSK_Name', 'Distance_KM']).copy()
        df_sorted['Rank'] = df_sorted.groupby('RSK_Name')['Distance_KM'].rank(method='min').astype(int)
        
        # Reorder columns for better readability
        columns_order = [
            'RSK_Name', 'RSK_Mandal', 'RSK_Latitude', 'RSK_Longitude',
            'Mill_Name', 'Mill_District', 'Mill_User_ID', 'Mill_Latitude', 'Mill_Longitude',
            'Rank', 'Distance_KM', 'Distance_Text', 'Duration_Text',
            'Calculation_Timestamp'
        ]
        
        return df_sorted[columns_order]
    
    def _create_closest_mills(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create the closest mills sheet (one mill per RSK)."""
        closest = df.loc[df.groupby('RSK_Name')['Distance_KM'].idxmin()].copy()
        
        columns_order = [
            'RSK_Name', 'RSK_Mandal', 'RSK_Latitude', 'RSK_Longitude',
            'Mill_Name', 'Mill_District', 'Mill_User_ID', 'Mill_Latitude', 'Mill_Longitude',
            'Distance_KM', 'Distance_Text', 'Duration_Text'
        ]
        
        return closest[columns_order].sort_values('RSK_Name')
    
    def _create_mandal_statistics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create statistics by Mandal."""
        mandal_stats = df.groupby(['RSK_Mandal']).agg({
            'RSK_Name': 'count',
            'Distance_KM': ['min', 'max', 'mean', 'median']
        }).round(2)
        
        # Flatten column names
        mandal_stats.columns = ['RSK_Count', 'Min_Distance_KM', 'Max_Distance_KM', 'Avg_Distance_KM', 'Median_Distance_KM']
        mandal_stats = mandal_stats.reset_index()
        
        # Add closest mill information for each mandal
        closest_by_mandal = df.loc[df.groupby('RSK_Mandal')['Distance_KM'].idxmin()]
        mandal_stats = mandal_stats.merge(
            closest_by_mandal[['RSK_Mandal', 'Mill_Name', 'Distance_KM']].rename(
                columns={'Mill_Name': 'Closest_Mill', 'Distance_KM': 'Closest_Distance_KM'}
            ),
            on='RSK_Mandal',
            how='left'
        )
        
        return mandal_stats
    
    def _create_mill_statistics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create statistics by Mill."""
        mill_stats = df.groupby(['Mill_Name', 'Mill_District']).agg({
            'RSK_Name': 'count',
            'Distance_KM': ['min', 'max', 'mean', 'median']
        }).round(2)
        
        # Flatten column names
        mill_stats.columns = ['RSK_Count', 'Min_Distance_KM', 'Max_Distance_KM', 'Avg_Distance_KM', 'Median_Distance_KM']
        mill_stats = mill_stats.reset_index()
        
        # Add closest RSK information for each mill
        closest_by_mill = df.loc[df.groupby('Mill_Name')['Distance_KM'].idxmin()]
        mill_stats = mill_stats.merge(
            closest_by_mill[['Mill_Name', 'RSK_Name', 'Distance_KM']].rename(
                columns={'RSK_Name': 'Closest_RSK', 'Distance_KM': 'Closest_Distance_KM'}
            ),
            on='Mill_Name',
            how='left'
        )
        
        return mill_stats
    
    def _create_processing_summary(self) -> pd.DataFrame:
        """Create processing summary statistics."""
        duration = (self.calculation_stats['end_time'] - self.calculation_stats['start_time']).total_seconds()
        
        summary_data = {
            'Metric': [
                'Total RSKs Processed',
                'Total Mills Processed',
                'Total Combinations Calculated',
                'Successful Calculations',
                'Failed Calculations',
                'Success Rate (%)',
                'Processing Start Time',
                'Processing End Time',
                'Total Processing Duration (minutes)',
                'Average Time per Calculation (seconds)',
                'Google Maps API Key Used',
                'Output File Created'
            ],
            'Value': [
                len(self.rsks_data),
                len(self.mills_data),
                self.calculation_stats['total_combinations'],
                self.calculation_stats['successful_calculations'],
                self.calculation_stats['failed_calculations'],
                round((self.calculation_stats['successful_calculations'] / self.calculation_stats['total_combinations']) * 100, 2),
                self.calculation_stats['start_time'].strftime('%Y-%m-%d %H:%M:%S'),
                self.calculation_stats['end_time'].strftime('%Y-%m-%d %H:%M:%S'),
                round(duration / 60, 2),
                round(duration / self.calculation_stats['total_combinations'], 3),
                f"***{self.api_key[-4:]}" if self.api_key else "Not provided",
                self.output_file
            ]
        }
        
        return pd.DataFrame(summary_data)
    
    def _format_excel_output(self):
        """Apply formatting to the Excel output file."""
        try:
            workbook = load_workbook(self.output_file)
            
            # Define styles
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            center_alignment = Alignment(horizontal="center", vertical="center")
            
            for sheet_name in workbook.sheetnames:
                worksheet = workbook[sheet_name]
                
                # Format headers
                for cell in worksheet[1]:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = center_alignment
                
                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            workbook.save(self.output_file)
            
        except Exception as e:
            self.logger.warning(f"Error formatting Excel file: {str(e)}")
    
    def run_complete_analysis(self, batch_size: int = 25, delay: float = 0.1) -> bool:
        """
        Run the complete analysis pipeline.
        
        Args:
            batch_size: API batch size for distance calculations
            delay: Delay between API calls
            
        Returns:
            bool: True if analysis completed successfully
        """
        try:
            self.logger.info("Starting complete RSK-Mill distance analysis...")
            
            # Step 1: Load data
            if not self.load_data():
                return False
            
            # Step 2: Calculate distances
            if not self.calculate_distances(batch_size, delay):
                return False
            
            # Step 3: Create output
            if not self.create_output_excel():
                return False
            
            self.logger.info("Analysis completed successfully!")
            self.logger.info(f"Results saved to: {self.output_file}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error in complete analysis: {str(e)}")
            return False


def main():
    """
    Main function to run the RSK-Mill distance calculator.
    You need to provide your Google Maps API key and input file path.
    """
    # Configuration
    API_KEY = "YOUR_GOOGLE_MAPS_API_KEY"  # Replace with your actual API key
    INPUT_FILE = "for distance.xlsx"  # Path to your input Excel file
    OUTPUT_FILE = None  # Will auto-generate if None
    
    print("=" * 60)
    print("RSK-Mill Distance Calculator")
    print("=" * 60)
    
    # Validate inputs
    if API_KEY == "YOUR_GOOGLE_MAPS_API_KEY":
        print("ERROR: Please set your Google Maps API key in the API_KEY variable")
        return
    
    if not os.path.exists(INPUT_FILE):
        print(f"ERROR: Input file '{INPUT_FILE}' not found")
        return
    
    try:
        # Initialize calculator
        calculator = RSKMillDistanceCalculator(API_KEY, INPUT_FILE, OUTPUT_FILE)
        
        # Run complete analysis
        success = calculator.run_complete_analysis(
            batch_size=25,  # Adjust based on your API limits
            delay=0.1       # Adjust based on your API rate limits
        )
        
        if success:
            print(f"\n✅ Analysis completed successfully!")
            print(f"📊 Results saved to: {calculator.output_file}")
            print(f"📈 Success rate: {(calculator.calculation_stats['successful_calculations'] / calculator.calculation_stats['total_combinations']) * 100:.1f}%")
        else:
            print("\n❌ Analysis failed. Check the log file for details.")
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")


if __name__ == "__main__":
    main()