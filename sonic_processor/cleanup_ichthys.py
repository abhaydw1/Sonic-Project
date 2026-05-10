import os
import sys
import django

sys.path.insert(0, ".")
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
django.setup()

from logs.models import SonicLogFile, SonicLogData

# Find and delete old Ichthys logs
ichthys_logs = SonicLogFile.objects.filter(file__icontains='ichthys')
print(f"Found {ichthys_logs.count()} Ichthys logs")

for log in ichthys_logs:
    print(f"\nDeleting: {log.name} ({log.file})")
    # Delete associated data points
    SonicLogData.objects.filter(sonic_log=log).delete()
    # Delete the log
    log.delete()
    print(f"  ✓ Deleted")

print(f"\n\nRemaining logs: {SonicLogFile.objects.count()}")
print("Ready to re-upload Ichthys file!")
