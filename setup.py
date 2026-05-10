"""
Quick start setup script for Sonic Log Processing Platform
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
django.setup()

from django.core.management import call_command
from django.contrib.auth.models import User

def main():
    print("\n" + "="*60)
    print("SONIC LOG PROCESSING PLATFORM - SETUP")
    print("="*60 + "\n")
    
    # Check if database needs migration
    print("1. Running database migrations...")
    try:
        call_command('migrate', interactive=False)
        print("   ✓ Database migrated successfully\n")
    except Exception as e:
        print(f"   ✗ Migration error: {e}\n")
        return False
    
    # Create superuser
    print("2. Creating admin user...")
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@sonicprocessor.local', 'admin123')
        print("   ✓ Admin user created (username: admin, password: admin123)\n")
    else:
        print("   → Admin user already exists\n")
    
    # Generate sample data
    print("3. Generating sample data...")
    try:
        call_command('generate_sample_data')
        print("   ✓ Sample data generated successfully\n")
    except Exception as e:
        print(f"   ✗ Sample data generation error: {e}\n")
    
    print("="*60)
    print("SETUP COMPLETE!")
    print("="*60)
    print("\nNext steps:")
    print("1. Run server: python sonic_processor/manage.py runserver")
    print("2. Open browser: http://localhost:8000/")
    print("3. Access admin: http://localhost:8000/admin/ (admin/admin123)\n")
    
    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
