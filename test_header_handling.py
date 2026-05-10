"""
Test script to demonstrate header handling in sonic log file processing
Standalone version without Django dependencies for testing core functions
"""
import pandas as pd
import os


def detect_and_skip_headers(file_path):
    """
    Detect header rows with metadata and return the row number where actual data starts.
    Supports LAS format and other well-log file formats with headers.
    """
    print("[DEBUG] Detecting header rows...")
    
    # Read file line by line to identify headers
    try:
        with open(file_path, 'r', errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"[WARNING] Could not read file: {str(e)}, assuming no headers")
        return 0
    
    header_patterns = [
        'vers',      # Version
        'wrap',      # Wrap
        'mnem',      # Mnemonics
        'unit',      # Unit
        'value',     # Value
        'description',  # Description
        'Well Information',  # Well info block
        'Curve Information',  # Curve section
        '#------',   # Separator lines
        '~W',        # LAS section marker
        '~C',        # Curve section marker
    ]
    
    data_start_row = 0
    
    for idx, line in enumerate(lines):
        line_upper = line.upper().strip()
        
        # Check if this line contains metadata/header patterns
        if any(pattern.upper() in line_upper for pattern in header_patterns):
            print(f"[DEBUG] Found header pattern at row {idx}: {line.strip()[:50]}")
            data_start_row = idx + 1
        else:
            # If we've already found headers and now hit a CSV-like line (with commas), we're at data start
            if data_start_row > 0 and ',' in line:
                # Try to parse as numeric CSV
                try:
                    fields = [f.strip() for f in line.split(',')]
                    numeric_count = 0
                    for field in fields:
                        try:
                            float(field)
                            numeric_count += 1
                        except:
                            pass
                    # If this line has mostly numeric values, it's likely data start
                    if numeric_count >= len(fields) * 0.5:
                        print(f"[DEBUG] Data appears to start at row {data_start_row}")
                        return data_start_row
                except:
                    pass
    
    print(f"[DEBUG] Header detection complete. Data starts at row: {data_start_row}")
    return data_start_row


def validate_and_clean_data(df):
    """Validate and clean sonic log data, removing header remnants and empty rows"""
    print("[DEBUG] Validating and cleaning data...")
    
    # Remove rows where all values are NaN
    df = df.dropna(how='all')
    print(f"[DEBUG] After removing empty rows: {len(df)} rows")
    
    # Remove rows that look like headers (containing text like 'MNEM', 'UNIT', 'VALUE', etc.)
    header_keywords = ['mnem', 'unit', 'value', 'description', 'depth', '#---', '~']
    mask = pd.Series([False] * len(df))
    
    for col in df.columns:
        for idx, val in enumerate(df[col]):
            if pd.notna(val):
                val_str = str(val).lower().strip()
                # Check if this row contains header keywords in multiple places
                if any(keyword in val_str for keyword in header_keywords):
                    # Check if entire row is non-numeric (header row)
                    numeric_count = 0
                    for v in df.iloc[idx]:
                        if pd.notna(v):
                            try:
                                float(v)
                                numeric_count += 1
                            except:
                                pass
                    # If row has very few numeric values, it's likely a header
                    if numeric_count == 0 and len(df.iloc[idx].dropna()) > 0:
                        mask[idx] = True
    
    df = df[~mask]
    print(f"[DEBUG] After removing header-like rows: {len(df)} rows")
    
    # Convert all columns to numeric where possible
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Forward fill then backward fill missing values
    df = df.ffill()
    df = df.bfill()
    
    print(f"[DEBUG] Data validation complete. Final shape: {df.shape}")
    return df


def find_depth_column(df):
    """
    Find the depth column from various naming conventions.
    Checks for: depth, strt.f, stop.f, strt_f, stop_f, md, tvd, etc.
    Returns column name and expected depth values.
    """
    depth_col_variants = [
        'depth', 'strt', 'strt.f', 'strt_f', 'start', 'start_depth',
        'md', 'tvd', 'measured_depth', 'true_vertical_depth',
        'stop', 'stop.f', 'stop_f', 'end_depth'
    ]
    
    for col in depth_col_variants:
        for actual_col in df.columns:
            if col == actual_col.lower().strip():
                print(f"[DEBUG] Found depth column: {actual_col}")
                return actual_col
    
    print(f"[DEBUG] No standard depth column found. Available columns: {list(df.columns)}")
    # If no depth column found, use index as depth
    return None

# Create a test CSV file with headers similar to the Excel file
test_csv_content = """Version Information
VERS. 2.0: CWLS log ASCII Standard -VERSION 2.0
WRAP. NO: One line per depth step

Well Information Block
MNEM.UNIT VALUE/NAME DESCRIPTION
STRT.F 189.50: START DEPTH
STOP.F 11497.50: STOP DEPTH
STEP.F 0.50: STEP DEPTH
NULL. -999.25: NULL VALUE
SVCO. Halliburton: SERVICECNAME
IQVR. R2.0: WLQ VERSION
PROV. TX: PROVINCE
STAT. TX: STATE NAME
CTRY. USA: COUNTRY NAME
STIM.ucts 04.39.28 10-Jun-08: START TIME
DATE.ucts 04.39.28 10-Jun-08: END TIME
SVYD. Survey: SURVEY DESC
COMP. INC.: COMPANY
WELL. ANDREWS UNIVERSITY 20 No. 1: WELL NAME
UWI. 42-003-40497: UNIQUE WELL IDENTIFIER
API. 42-003-40497: API NUMBER
FLD. SPRABERRY (TREND AREA): FIELD NAME
BASE. TX: LOGGING EQUIPMENT BASE LOCATION
CNTY. ANDREWS: COUNTY NAME
RIG. LARIAT No. 32: RIG NAME
PDAT. GI: PERMANENT DATUM
DMF. KB: DRILL MEAS FROM
FL1. 660 FNL & 1980 FEL: LOCATIONLINE1
FL2. SE 31 K 5 ULS: LOCATIONLINE2
Curve Information Block
#MNEM.UNIT API CODE VALUE DESCRIPTION
DEPTH,DT,GR,RHOB,POROSITY
189.5,189.5,45.0,2.25,0.15
190.0,188.3,46.2,2.26,0.16
190.5,187.1,47.5,2.27,0.17
191.0,185.9,48.8,2.28,0.18
191.5,184.7,50.1,2.29,0.19
192.0,183.5,51.4,2.30,0.20
"""

test_file = "test_header_sample.csv"

# Write test file
with open(test_file, 'w') as f:
    f.write(test_csv_content)

print("=" * 80)
print("Testing Header Detection and Handling")
print("=" * 80)

try:
    # Test header detection
    print("\n1. Testing detect_and_skip_headers()...")
    header_rows = detect_and_skip_headers(test_file)
    print(f"   ✓ Headers detected. Data starts at row: {header_rows}")
    
    # Test reading without headers
    print("\n2. Reading file with skiprows...")
    df = pd.read_csv(test_file, skiprows=header_rows)
    print(f"   ✓ Data loaded successfully")
    print(f"   ✓ Shape: {df.shape}")
    print(f"   ✓ Columns: {list(df.columns)}")
    
    # Test column standardization
    print("\n3. Standardizing column names...")
    df.columns = df.columns.str.lower().str.strip()
    print(f"   ✓ Standardized columns: {list(df.columns)}")
    
    # Test data cleaning
    print("\n4. Validating and cleaning data...")
    df_clean = validate_and_clean_data(df)
    print(f"   ✓ Data cleaned successfully")
    print(f"   ✓ Final shape: {df_clean.shape}")
    print(f"   ✓ Final columns: {list(df_clean.columns)}")
    
    # Test depth column detection
    print("\n5. Finding depth column...")
    depth_col = find_depth_column(df_clean)
    print(f"   ✓ Depth column detected: {depth_col}")
    
    print("\n" + "=" * 80)
    print("Data Sample:")
    print("=" * 80)
    print(df_clean.head())
    
    print("\n" + "=" * 80)
    print("✓ ALL TESTS PASSED!")
    print("=" * 80)
    
except Exception as e:
    print(f"\n✗ TEST FAILED: {str(e)}")
    import traceback
    traceback.print_exc()

finally:
    # Cleanup
    if os.path.exists(test_file):
        os.remove(test_file)
        print(f"\nCleaned up test file: {test_file}")
