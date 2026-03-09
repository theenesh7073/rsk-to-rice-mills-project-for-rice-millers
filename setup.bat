@echo off
echo RSK-Mill Distance Calculator - Setup Script
echo ==========================================

echo.
echo Installing required Python packages...
pip install -r requirements.txt

echo.
echo Creating sample data file for testing...
python create_sample_data.py

echo.
echo Setup complete!
echo.
echo To run the calculator:
echo   1. For interactive mode: python interactive_calculator.py
echo   2. For direct mode: python rsk_mill_distance_calculator.py
echo.
echo Don't forget to:
echo   - Get your Google Maps API key from Google Cloud Console
echo   - Enable Distance Matrix API
echo   - Set up billing (required for API usage)
echo.
pause