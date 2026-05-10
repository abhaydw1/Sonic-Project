#!/usr/bin/env python
"""
Test script to verify DT and DTS column mapping for Ichthys 1A.las file
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'sonic_processor'))

from sonic_processor.logs.utils import parse_las_format
from sonic_processor.logs.column_mapper import analyze_columns
import pandas as pd

# Test the LAS file parsing
las_file = r"c:\Users\abhay dwivedi\Desktop\sonic_log project\Ichthys 1A.las"

print("=" * 80)
print("Testing Ichthys 1A.las file for DT and DTS column mapping")
print("=" * 80)

# Parse the LAS file
print("\n1. Parsing LAS file...")
df = parse_las_format(las_file)

if df is None:
    print("[ERROR] Failed to parse LAS file")
    sys.exit(1)

print(f"✓ Successfully parsed LAS file")
print(f"  Shape: {df.shape}")
print(f"  Columns: {list(df.columns)}")

# Check if DTC_GOLD and DTS_GOLD columns exist
print("\n2. Checking for sonic log columns...")
if 'dtc_gold' in df.columns:
    print(f"✓ Found 'dtc_gold' column")
    print(f"  Sample values (first 5 non-null): {df['dtc_gold'].dropna().head(5).values}")
    print(f"  Data range: {df['dtc_gold'].min():.2f} - {df['dtc_gold'].max():.2f}")
else:
    print(f"✗ 'dtc_gold' column not found")

if 'dts_gold' in df.columns:
    print(f"✓ Found 'dts_gold' column")
    print(f"  Sample values (first 5 non-null): {df['dts_gold'].dropna().head(5).values}")
    print(f"  Data range: {df['dts_gold'].min():.2f} - {df['dts_gold'].max():.2f}")
else:
    print(f"✗ 'dts_gold' column not found")

# Analyze columns
print("\n3. Running column analysis...")
analysis = analyze_columns(las_file)

if analysis['status'] == 'success':
    print(f"✓ Column analysis completed")
    print(f"\n  DTC_GOLD Analysis:")
    if 'dtc_gold' in analysis['suggestions']:
        dtc_suggestion = analysis['suggestions']['dtc_gold']
        print(f"    Type: {dtc_suggestion['type']}")
        print(f"    Confidence: {dtc_suggestion['confidence']:.0f}%")
        print(f"    Reason: {dtc_suggestion['reason']}")
    
    print(f"\n  DTS_GOLD Analysis:")
    if 'dts_gold' in analysis['suggestions']:
        dts_suggestion = analysis['suggestions']['dts_gold']
        print(f"    Type: {dts_suggestion['type']}")
        print(f"    Confidence: {dts_suggestion['confidence']:.0f}%")
        print(f"    Reason: {dts_suggestion['reason']}")
else:
    print(f"✗ Column analysis failed: {analysis.get('error')}")

print("\n4. Data Validation Check...")
# Check if data looks reasonable (not all same values - straight line issue)
if 'dtc_gold' in df.columns:
    dtc_std = df['dtc_gold'].std()
    dtc_unique = df['dtc_gold'].nunique()
    if dtc_std > 0 and dtc_unique > 1:
        print(f"✓ DTC_GOLD data has variation (std: {dtc_std:.2f}, unique values: {dtc_unique})")
    else:
        print(f"✗ DTC_GOLD data appears to be constant (std: {dtc_std}, unique: {dtc_unique})")

if 'dts_gold' in df.columns:
    dts_std = df['dts_gold'].std()
    dts_unique = df['dts_gold'].nunique()
    if dts_std > 0 and dts_unique > 1:
        print(f"✓ DTS_GOLD data has variation (std: {dts_std:.2f}, unique values: {dts_unique})")
    else:
        print(f"✗ DTS_GOLD data appears to be constant (std: {dts_std}, unique: {dts_unique})")

print("\n" + "=" * 80)
print("TEST COMPLETE")
print("=" * 80)
