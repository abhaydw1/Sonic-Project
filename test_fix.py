import os
import sys
import django

# Add sonic_processor to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'sonic_processor'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
os.chdir(os.path.join(os.path.dirname(__file__), 'sonic_processor'))
django.setup()

from logs.models import SonicLogFile
from logs.utils import process_sonic_log_file

# Get the failed upload
try:
    sonic_log = SonicLogFile.objects.get(name='mag_sRXKh8u')
    print(f"Found log: {sonic_log.id}")
    print(f"Current status: {sonic_log.status}")
    print(f"File path: {sonic_log.file.path}")
    
    # Reset status and try processing again
    sonic_log.status = 'pending'
    sonic_log.error_message = ''
    sonic_log.save()
    
    print("\nProcessing file...")
    process_sonic_log_file(sonic_log)
    
    print(f"\nFinal status: {sonic_log.status}")
    print(f"Data points: {sonic_log.total_points}")
    
except SonicLogFile.DoesNotExist:
    print("Log not found - trying to find any failed logs...")
    failed_logs = SonicLogFile.objects.filter(status='failed')
    if failed_logs.exists():
        print(f"Found {failed_logs.count()} failed logs:")
        for log in failed_logs:
            print(f"  - {log.id}: {log.name} - {log.error_message[:80]}")
    else:
        print("No failed logs found")
except Exception as e:
    print(f"Error: {str(e)}")
    import traceback
    traceback.print_exc()
