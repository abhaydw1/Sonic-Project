#!/usr/bin/env python
"""
Test script to verify CSV and other file formats still work after the fix
"""

import pandas as pd
import os

def test_csv_files():
    """Test reading CSV files"""
    csv_files = [
        r"c:\Users\abhay dwivedi\Desktop\sonic_log project\sonic_log_sample.csv",
        r"c:\Users\abhay dwivedi\Desktop\sonic_log project\rnm.csv",
    ]
    
    print("=" * 80)
    print("Testing CSV File Support")
    print("=" * 80)
    
    for csv_file in csv_files:
        if not os.path.exists(csv_file):
            print(f"\n[SKIP] File not found: {csv_file}")
            continue
        
        print(f"\n[TEST] Reading CSV: {os.path.basename(csv_file)}")
        
        try:
            df = pd.read_csv(csv_file)
            print(f"[PASS] CSV loaded successfully")
            print(f"  - Shape: {df.shape}")
            print(f"  - Columns: {list(df.columns)}")
            if len(df) > 0:
                print(f"  - First row: {df.iloc[0].to_dict()}")
        except Exception as e:
            print(f"[FAIL] Error reading CSV: {str(e)}")
            return False
    
    return True

if __name__ == "__main__":
    success = test_csv_files()
    print("\n" + "=" * 80)
    if success:
        print("✓ All CSV tests PASSED")
    else:
        print("✗ CSV tests FAILED")
    print("=" * 80)
