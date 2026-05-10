import os
import sys
import django

sys.path.insert(0, ".")
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
django.setup()

from logs.models import SonicLogFile, SonicLogData

logs = SonicLogFile.objects.all()
for log in logs:
    if log.file and ('1A.las' in str(log.file) or 'ichthys' in str(log.file).lower()):
        print(f'Found: {log.name} - {log.file.path}')
        print(f'Status: {log.status}')
        print(f'Data points: {log.total_points}')
        
        # Get first few data points
        points = SonicLogData.objects.filter(sonic_log=log)[:10]
        print(f'Total data points: {SonicLogData.objects.filter(sonic_log=log).count()}')
        
        for p in points:
            print(f'  Depth {p.depth}: DT={p.sonic_travel_time}, DTS={p.shear_travel_time}')
        
        # Check for any DT data
        dt_points = SonicLogData.objects.filter(sonic_log=log).exclude(sonic_travel_time__isnull=True)
        dts_points = SonicLogData.objects.filter(sonic_log=log).exclude(shear_travel_time__isnull=True)
        
        print(f'\nDT non-null: {dt_points.count()}')
        print(f'DTS non-null: {dts_points.count()}')
