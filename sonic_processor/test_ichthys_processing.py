import os
import sys
import django
from django.db import models

sys.path.insert(0, ".")
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
django.setup()

from logs.models import SonicLogFile, SonicLogData
from logs.utils import process_sonic_log_file
import shutil

# Copy the original Ichthys file to media folder
src_file = "../Ichthys 1A.las"
dst_dir = "media/sonic_data/2026/05/03"
os.makedirs(dst_dir, exist_ok=True)
dst_file = os.path.join(dst_dir, "Ichthys_1A.las")

print(f"Copying {src_file} to {dst_file}...")
shutil.copy(src_file, dst_file)

# Create SonicLogFile record
print("\nCreating SonicLogFile record...")
sonic_log = SonicLogFile.objects.create(
    name="Ichthys 1A",
    file="sonic_data/2026/05/03/Ichthys_1A.las",
    uploaded_by_id=1,  # Assuming admin user has id=1
    status='pending'
)
print(f"Created log with ID: {sonic_log.id}")

# Process the file
print("\nProcessing file with updated code...")
try:
    process_sonic_log_file(sonic_log)
    print(f"\n✓ Processing complete!")
    print(f"Status: {sonic_log.status}")
    print(f"Total points: {sonic_log.total_points}")
    print(f"Depth range: {sonic_log.depth_start} - {sonic_log.depth_end}")
    
    # Check for DT and DTS data
    dt_points = SonicLogData.objects.filter(sonic_log=sonic_log).exclude(sonic_travel_time__isnull=True)
    dts_points = SonicLogData.objects.filter(sonic_log=sonic_log).exclude(shear_travel_time__isnull=True)
    
    print(f"\nDT (Sonic Travel Time) data points: {dt_points.count()}")
    if dt_points.count() > 0:
        dt_sample = dt_points.first()
        print(f"  Sample: Depth {dt_sample.depth}m = {dt_sample.sonic_travel_time} µs/ft")
        dt_stats = dt_points.aggregate(min=models.Min('sonic_travel_time'), max=models.Max('sonic_travel_time'), avg=models.Avg('sonic_travel_time'))
        print(f"  Min: {dt_stats.get('min'):.2f}, Max: {dt_stats.get('max'):.2f}, Avg: {dt_stats.get('avg'):.2f}")
    
    print(f"\nDTS (Shear Travel Time) data points: {dts_points.count()}")
    if dts_points.count() > 0:
        dts_sample = dts_points.first()
        print(f"  Sample: Depth {dts_sample.depth}m = {dts_sample.shear_travel_time} µs/ft")
        dts_stats = dts_points.aggregate(min=models.Min('shear_travel_time'), max=models.Max('shear_travel_time'), avg=models.Avg('shear_travel_time'))
        print(f"  Min: {dts_stats.get('min'):.2f}, Max: {dts_stats.get('max'):.2f}, Avg: {dts_stats.get('avg'):.2f}")
    
except Exception as e:
    print(f"✗ Error: {str(e)}")
    import traceback
    traceback.print_exc()
    sonic_log.status = 'failed'
    sonic_log.error_message = str(e)
    sonic_log.save()
