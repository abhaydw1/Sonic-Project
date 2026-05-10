import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')

import django
django.setup()

from logs.models import SonicLogFile
from logs.utils import process_sonic_log_file
import traceback

# Test with the problematic file
file_path = r'c:\Users\abhay dwivedi\Desktop\copy_project\Titanichthys_1_logs_depth - Copy.las'

try:
    # Create a test sonic log entry
    sonic_log = SonicLogFile.objects.create(
        name='Test Titanichthys Processing',
        file=file_path,  # This should work if the file is in the media directory
        uploaded_by_id=1,  # Adjust if needed
        status='pending'
    )
    
    print(f"[TEST] Created sonic log: {sonic_log.id}")
    
    # Process the file
    print(f"[TEST] Starting file processing...")
    result = process_sonic_log_file(sonic_log)
    
    print(f"[TEST] Processing completed: {result}")
    print(f"[TEST] Sonic log status: {sonic_log.status}")
    print(f"[TEST] Data points extracted: {sonic_log.total_points}")
    
    if sonic_log.status == 'completed':
        print("\n✓ SUCCESS! File processed completely without errors")
    else:
        print(f"\n✗ FAILED - Status: {sonic_log.status}")
        print(f"Error: {sonic_log.error_message}")
        
except Exception as e:
    print(f"[ERROR] Test failed: {str(e)}")
    traceback.print_exc()
