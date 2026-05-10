import os
import sys
import django
import pandas as pd
from django.db import models

# Add sonic_processor to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'sonic_processor'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
os.chdir(os.path.join(os.path.dirname(__file__), 'sonic_processor'))
django.setup()

from logs.models import SonicLogFile, SonicLogData
from logs.utils import parse_las_format
import numpy as np

# First, check the raw LAS file
las_file = "../Ichthys 1A.las"

print("=" * 80)
print("CHECKING RAW LAS FILE")
print("=" * 80)

# Parse the LAS file
df = parse_las_format(las_file)

if df is not None:
    print(f"\nDataFrame shape: {df.shape}")
    print(f"\nColumn names (first 20):")
    for i, col in enumerate(df.columns[:20]):
        print(f"  {i}: {col}")
    
    # Look for DT and DTS columns
    print(f"\n\nSearching for DT/DTS columns...")
    dt_cols = [col for col in df.columns if 'dt' in col.lower()]
    dts_cols = [col for col in df.columns if 'dts' in col.lower()]
    
    print(f"\nColumns containing 'DT': {dt_cols}")
    print(f"Columns containing 'DTS': {dts_cols}")
    
    # Check data in these columns
    if 'dtc_gold' in df.columns:
        print(f"\n\nDTC_GOLD column statistics:")
        print(f"  Type: {df['dtc_gold'].dtype}")
        print(f"  Non-null count: {df['dtc_gold'].notna().sum()}")
        print(f"  Min: {df['dtc_gold'].min()}")
        print(f"  Max: {df['dtc_gold'].max()}")
        print(f"  Mean: {df['dtc_gold'].mean()}")
        print(f"  First 10 values:")
        print(f"  {df['dtc_gold'].head(10).tolist()}")
    
    if 'dts_gold' in df.columns:
        print(f"\n\nDTS_GOLD column statistics:")
        print(f"  Type: {df['dts_gold'].dtype}")
        print(f"  Non-null count: {df['dts_gold'].notna().sum()}")
        print(f"  Min: {df['dts_gold'].min()}")
        print(f"  Max: {df['dts_gold'].max()}")
        print(f"  Mean: {df['dts_gold'].mean()}")
        print(f"  First 10 values:")
        print(f"  {df['dts_gold'].head(10).tolist()}")

print("\n\n" + "=" * 80)
print("CHECKING DATABASE")
print("=" * 80)

# Check SonicLogFile database
logs = SonicLogFile.objects.all()
print(f"\nTotal logs in database: {logs.count()}")

for log in logs:
    print(f"\n\nLog: {log.name}")
    print(f"  Status: {log.status}")
    print(f"  Total points: {log.total_points}")
    
    # Get data points
    data_points = SonicLogData.objects.filter(sonic_log=log)
    print(f"  Data points count: {data_points.count()}")
    
    if data_points.count() > 0:
        # Check sonic_travel_time (DT)
        dt_points = data_points.exclude(sonic_travel_time__isnull=True)
        dts_points = data_points.exclude(shear_travel_time__isnull=True)
        
        print(f"\n  Sonic Travel Time (DT):")
        print(f"    Non-null count: {dt_points.count()}")
        if dt_points.count() > 0:
            dt_stats = dt_points.aggregate(min=models.Min('sonic_travel_time'), max=models.Max('sonic_travel_time'), avg=models.Avg('sonic_travel_time'))
            print(f"    Min: {dt_stats.get('min')}")
            print(f"    Max: {dt_stats.get('max')}")
            print(f"    Avg: {dt_stats.get('avg')}")
            
            first_dt = dt_points.first()
            if first_dt:
                print(f"    Sample values (first 5):")
                for dp in dt_points[:5]:
                    print(f"      Depth {dp.depth}: {dp.sonic_travel_time}")
        
        print(f"\n  Shear Travel Time (DTS):")
        print(f"    Non-null count: {dts_points.count()}")
        if dts_points.count() > 0:
            dts_stats = dts_points.aggregate(min=models.Min('shear_travel_time'), max=models.Max('shear_travel_time'), avg=models.Avg('shear_travel_time'))
            print(f"    Min: {dts_stats.get('min')}")
            print(f"    Max: {dts_stats.get('max')}")
            print(f"    Avg: {dts_stats.get('avg')}")
            
            first_dts = dts_points.first()
            if first_dts:
                print(f"    Sample values (first 5):")
                for dp in dts_points[:5]:
                    print(f"      Depth {dp.depth}: {dp.shear_travel_time}")

print("\n" + "=" * 80)
