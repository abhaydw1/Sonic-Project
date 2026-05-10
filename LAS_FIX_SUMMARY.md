# LAS File Reading Fix - Summary

## Problem Identified
The attached LAS file (Ichthys 2AST2.las) was unable to be read properly. The DT (sonic travel time) and DTSH (shear travel time) columns were all showing as NaN/null values instead of displaying the valid data.

## Root Causes
1. **Null Value Mismatch**: The LAS parser was hardcoded to look for `-999.25` as the null value, but the file defined `-999.250000` (with more precision). This caused all null values to not be properly detected and converted to NaN.

2. **Incorrect NULL Extraction**: The NULL value parsing from the LAS header was using `parts[1]` instead of `parts[2]`, getting the separator (`.`) instead of the actual value.

3. **Broken Column Lookup**: The data extraction logic used `row.get()` which doesn't work correctly with pandas Series objects, especially when column names don't match exactly.

4. **NaN Handling Issues**: The `or` operator chains failed when encountering NaN values because NaN is truthy in Python.

## Solutions Implemented

### 1. Enhanced LAS Parser (`parse_las_format` function)
- Now dynamically extracts the NULL value from the LAS well section header
- Uses floating-point comparison (`abs(fval - null_value) < 0.0001`) for tolerance in comparison
- Correctly parses the NULL value from format: `NULL . -999.250000 :`

### 2. Added Helper Functions
Two new helper functions for robust column extraction:

```python
def find_column_by_pattern(df, patterns):
    """Find a column using exact or substring matching"""
    # Supports flexible pattern matching

def get_column_value(row, df, patterns, default=None):
    """Safely extract values with proper NaN handling"""
    # Returns None immediately if value is NaN (using pd.isna())
```

### 3. Fixed Data Extraction Logic
- Replaced all `row.get()` calls with `get_column_value()` calls
- Column pattern lists now include common naming variations:
  - DT: `['dt', 'dtc', 'dtco', 'sonic', 'sonic_log', 'compressional_velocity']`
  - DTS: `['dts', 'dtsh', 'dtsm', 'shear_travel_time', 'shear_slowness']`
  - And similar variations for all other sonic log parameters

## Test Results
✓ Successfully parsed Ichthys 2AST2.las file:
- 29,383 total data rows
- 24 curves/columns identified
- **DT column: 14,488 valid values (previously all null)**
- **DTSH column: 14,441 valid values (previously all null)**
- Value ranges verified as reasonable

## Files Modified
- [sonic_processor/logs/utils.py](sonic_processor/logs/utils.py) - Main parsing and extraction logic

## Verification
Run the test script to verify the fix:
```bash
python test_las_fix.py
```

Expected output shows valid DT and DTSH data with proper value ranges.
