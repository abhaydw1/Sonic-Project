"""
Test LAS file parsing
"""
import pandas as pd
import numpy as np

def parse_las_format(file_path, encoding='utf-8'):
    """
    Parse LAS (Log ASCII Standard) format files.
    Handles headers, curve definitions, and space-separated data.
    Returns a DataFrame with proper columns.
    """
    print("[DEBUG] Parsing LAS format file...")
    
    try:
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"[ERROR] Could not read LAS file: {str(e)}")
        return None
    
    # Find sections
    version_idx = None
    well_idx = None
    param_idx = None
    curve_idx = None
    data_idx = None
    
    for idx, line in enumerate(lines):
        line_upper = line.upper().strip()
        if line_upper.startswith('~V'):
            version_idx = idx
        elif line_upper.startswith('~W'):
            well_idx = idx
        elif line_upper.startswith('~P'):
            param_idx = idx
        elif line_upper.startswith('~C'):
            curve_idx = idx
        elif line_upper.startswith('~A'):
            data_idx = idx
            break
    
    print(f"[DEBUG] LAS sections - Version: {version_idx}, Well: {well_idx}, Curve: {curve_idx}, Data: {data_idx}")
    
    if data_idx is None:
        print("[WARNING] Could not find data section in LAS file")
        return None
    
    # Parse curve definitions (names and order)
    curves = []
    if curve_idx is not None:
        for line_idx in range(curve_idx + 1, data_idx):
            line = lines[line_idx].strip()
            if not line or line.startswith('#') or line.startswith('~'):
                continue
            # Extract curve name (first field before dot or space)
            parts = line.split()
            if parts:
                curve_name = parts[0].split('.')[0].strip()
                if curve_name:
                    curves.append(curve_name.lower())
    
    print(f"[DEBUG] Found {len(curves)} curves: {curves[:10]}...")
    
    # Parse data section
    data_rows = []
    null_value = -999.25
    
    for line_idx in range(data_idx + 1, len(lines)):
        line = lines[line_idx].strip()
        if not line or line.startswith('~'):
            continue
        
        # Split by whitespace for space-separated values
        values = line.split()
        if values:
            try:
                # Convert to floats, replacing null values with NaN
                row_data = []
                for val in values:
                    try:
                        fval = float(val)
                        # Replace null value with NaN
                        if fval == null_value:
                            row_data.append(np.nan)
                        else:
                            row_data.append(fval)
                    except ValueError:
                        row_data.append(np.nan)
                
                if row_data:  # Only add non-empty rows
                    data_rows.append(row_data)
            except Exception as e:
                print(f"[WARNING] Could not parse line {line_idx}: {str(e)}")
                continue
    
    print(f"[DEBUG] Parsed {len(data_rows)} data rows")
    
    # Create DataFrame
    if not data_rows:
        print("[ERROR] No data rows found in LAS file")
        return None
    
    # Ensure all rows have same number of columns
    max_cols = max(len(row) for row in data_rows)
    normalized_rows = []
    for row in data_rows:
        while len(row) < max_cols:
            row.append(np.nan)
        normalized_rows.append(row[:max_cols])
    
    # Use curve names as column names, or generate default names
    if len(curves) == max_cols:
        column_names = curves
    else:
        print(f"[WARNING] Curve count ({len(curves)}) doesn't match data columns ({max_cols}), using generic names")
        column_names = [f'col_{i}' for i in range(max_cols)]
    
    df = pd.DataFrame(normalized_rows, columns=column_names)
    
    print(f"[DEBUG] Created DataFrame with shape: {df.shape}")
    print(f"[DEBUG] Columns: {list(df.columns)}")
    
    return df


print("=" * 80)
print("Testing LAS File Parsing")
print("=" * 80)

file_path = r"c:\Users\abhay dwivedi\Downloads\rnm.csv"

df = parse_las_format(file_path)

if df is not None:
    print("\n✓ File parsed successfully!")
    print(f"\nDataFrame Info:")
    print(f"  Shape: {df.shape}")
    print(f"  Columns: {list(df.columns)}")
    print(f"\nFirst 10 rows:")
    print(df.head(10))
    print(f"\nData types:")
    print(df.dtypes)
    print(f"\nNull values per column:")
    print(df.isnull().sum())
else:
    print("\n✗ Failed to parse file")
