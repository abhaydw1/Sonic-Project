import os, sys, django
sys.path.insert(0, '.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
django.setup()

from logs.models import SonicLogFile, SonicLogData
from django.db import models

log = SonicLogFile.objects.get(name='Ichthys 1A')
print(f'Log: {log.name}')
print(f'Status: {log.status}')
print(f'Total points: {log.total_points}')
print(f'Depth: {log.depth_start} - {log.depth_end}')

dt_points = SonicLogData.objects.filter(sonic_log=log).exclude(sonic_travel_time__isnull=True)
dts_points = SonicLogData.objects.filter(sonic_log=log).exclude(shear_travel_time__isnull=True)

print(f'\nDT points: {dt_points.count()}')
if dt_points.count() > 0:
    stats = dt_points.aggregate(min=models.Min('sonic_travel_time'), max=models.Max('sonic_travel_time'), avg=models.Avg('sonic_travel_time'))
    print(f"  Min: {stats.get('min'):.2f}, Max: {stats.get('max'):.2f}, Avg: {stats.get('avg'):.2f}")
    sample = dt_points.first()
    print(f'  Sample: Depth {sample.depth}m = {sample.sonic_travel_time:.4f} us/ft')

print(f'\nDTS points: {dts_points.count()}')
if dts_points.count() > 0:
    stats = dts_points.aggregate(min=models.Min('shear_travel_time'), max=models.Max('shear_travel_time'), avg=models.Avg('shear_travel_time'))
    print(f"  Min: {stats.get('min'):.2f}, Max: {stats.get('max'):.2f}, Avg: {stats.get('avg'):.2f}")
    sample = dts_points.first()
    print(f'  Sample: Depth {sample.depth}m = {sample.shear_travel_time:.4f} us/ft')
