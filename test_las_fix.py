#!/usr/bin/env python
"""
Test script to verify the LAS file parsing fix for Ichthys 2AST2.las
"""

import sys
import os
import numpy as np
import pandas as pd

# Direct implementation of parse_las_format to avoid Django dependencies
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
    
    # Extract NULL value from Well section
    null_value = -999.25  # Default fallback
    if well_idx is not None:
        for line_idx in range(well_idx + 1, min(curve_idx if curve_idx else data_idx, well_idx + 20)):
            line = lines[line_idx].strip()
            if line.upper().startswith('NULL'):
                # Format: NULL . -999.250000 :
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        null_value = float(parts[2])
                        print(f"[DEBUG] Extracted NULL value from LAS header: {null_value}")
                    except ValueError:
                        pass
    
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
    print(f"[DEBUG] Using NULL value: {null_value}")
    
    # Parse data section
    data_rows = []
    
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
                        # Replace null value with NaN (use approximate comparison for floating point)
                        if abs(fval - null_value) < 0.0001:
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

def test_las_parsing():
    las_file = r"c:\Users\abhay dwivedi\Desktop\sonic_log project\Ichthys 2AST2.las"
    
    print("=" * 80)
    print("Testing LAS File Parsing Fix")
    print("=" * 80)
    
    print(f"\n[TEST] Reading file: {las_file}")
    
    try:
        df = parse_las_format(las_file)
        
        if df is None:
            print("[FAIL] parse_las_format returned None")
            return False
        
        print(f"[PASS] File parsed successfully")
        print(f"\n[INFO] DataFrame shape: {df.shape}")
        print(f"[INFO] Columns: {list(df.columns)}")
        
        # Check if DT and DTSH columns exist
        has_dt = 'dt' in df.columns
        has_dtsh = 'dtsh' in df.columns
        
        print(f"\n[INFO] DT column present: {has_dt}")
        print(f"[INFO] DTSH column present: {has_dtsh}")
        
        if not has_dt or not has_dtsh:
            print("[WARNING] Expected DT/DTSH columns not found")
            return False
        
        # Check data in DT/DTSH columns
        dt_col = df['dt']
        dtsh_col = df['dtsh']
        
        print(f"\n[INFO] DT column stats:")
        print(f"  - Total values: {len(dt_col)}")
        print(f"  - Non-null values: {dt_col.notna().sum()}")
        print(f"  - Null values: {dt_col.isna().sum()}")
        if dt_col.notna().any():
            print(f"  - Value range: {dt_col.min():.2f} to {dt_col.max():.2f}")
            print(f"  - Sample values: {dt_col[dt_col.notna()].head(5).tolist()}")
        
        print(f"\n[INFO] DTSH column stats:")
        print(f"  - Total values: {len(dtsh_col)}")
        print(f"  - Non-null values: {dtsh_col.notna().sum()}")
        print(f"  - Null values: {dtsh_col.isna().sum()}")
        if dtsh_col.notna().any():
            print(f"  - Value range: {dtsh_col.min():.2f} to {dtsh_col.max():.2f}")
            print(f"  - Sample values: {dtsh_col[dtsh_col.notna()].head(5).tolist()}")
        
        # Check if we have any valid data
        if dt_col.notna().sum() == 0 and dtsh_col.notna().sum() == 0:
            print("\n[FAIL] No valid DT/DTSH data found")
            return False
        
        print("\n[PASS] LAS file parsed correctly with valid DT/DTSH data")
        
        # Print first few rows
        print("\n[INFO] First 10 rows of data:")
        print(df.iloc[:10])
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Exception during parsing: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_las_parsing()
    print("\n" + "=" * 80)
    if success:
        print("✓ Test PASSED")
    else:
        print("✗ Test FAILED")
    print("=" * 80)
    sys.exit(0 if success else 1)
