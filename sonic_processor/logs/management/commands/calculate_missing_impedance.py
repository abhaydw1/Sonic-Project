from django.core.management.base import BaseCommand
from django.db.models import F, Q
from logs.models import SonicLogData
from logs.utils import estimate_density_from_velocity, estimate_density_from_porosity
import numpy as np


class Command(BaseCommand):
    help = 'Calculate missing VP (velocity) from DT and acoustic impedance from VP and density'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=5000,
            help='Batch size for bulk updates'
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        
        # Step 1: Calculate VP from DT (sonic travel time)
        self.stdout.write(self.style.SUCCESS('\n=== STEP 1: Calculating VP from DT ==='))
        self.calculate_vp_from_dt_bulk(batch_size)
        
        # Step 2: Calculate acoustic impedance using raw SQL for speed
        self.stdout.write(self.style.SUCCESS('\n=== STEP 2: Calculating acoustic impedance ==='))
        self.calculate_impedance_bulk()
        
        self.stdout.write(self.style.SUCCESS('\n✓ All calculations completed!'))

    def calculate_vp_from_dt_bulk(self, batch_size):
        """Calculate VP from DT using efficient bulk update"""
        from django.db import connection
        from decimal import Decimal
        
        # Records with DT but no VP
        records_to_update = SonicLogData.objects.filter(
            sonic_travel_time__isnull=False,
            compressional_velocity__isnull=True
        )
        
        total_count = records_to_update.count()
        self.stdout.write(f"Found {total_count} records with DT but no VP")
        
        if total_count == 0:
            return
        
        # Use raw SQL for bulk update - much faster
        try:
            with connection.cursor() as cursor:
                # VP (m/s) = 304800 / DT (µs/ft)
                # Filter: DT > 0 (valid) and VP should be 1000-6000 m/s
                query = """
                UPDATE logs_soniclogdata 
                SET compressional_velocity = 304800.0 / sonic_travel_time
                WHERE sonic_travel_time IS NOT NULL 
                  AND sonic_travel_time > 0 
                  AND compressional_velocity IS NULL
                  AND (304800.0 / sonic_travel_time) BETWEEN 1000 AND 6000
                """
                cursor.execute(query)
                updated = cursor.rowcount
            
            self.stdout.write(self.style.SUCCESS(f"✓ Updated {updated} records with calculated VP"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error in bulk VP calculation: {str(e)}"))

    def calculate_impedance_bulk(self):
        """Calculate acoustic impedance using efficient bulk update"""
        from django.db import connection
        
        # First, ensure we have density for records with VP
        self.stdout.write("Setting default density (2.4 kg/m³) for records with VP but no density...")
        try:
            with connection.cursor() as cursor:
                query = """
                UPDATE logs_soniclogdata 
                SET density = 2400
                WHERE compressional_velocity IS NOT NULL 
                  AND density IS NULL
                """
                cursor.execute(query)
                updated = cursor.rowcount
            self.stdout.write(f"Set default density for {updated} records")
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"Error setting default density: {str(e)}"))
        
        # Calculate acoustic impedance
        self.stdout.write("Calculating acoustic impedance...")
        try:
            with connection.cursor() as cursor:
                # Acoustic Impedance = VP (m/s) × RHOB (kg/m³)
                # If density is in g/cm³ (< 10), convert to kg/m³ by multiplying by 1000
                query = """
                UPDATE logs_soniclogdata 
                SET acoustic_impedance = 
                    CASE 
                        WHEN density < 10 THEN compressional_velocity * density * 1000
                        ELSE compressional_velocity * density
                    END
                WHERE compressional_velocity IS NOT NULL 
                  AND density IS NOT NULL
                  AND acoustic_impedance IS NULL
                """
                cursor.execute(query)
                updated = cursor.rowcount
            self.stdout.write(self.style.SUCCESS(f"✓ Calculated acoustic impedance for {updated} records"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error calculating impedance: {str(e)}"))
        
        # Final verification
        final_count = SonicLogData.objects.filter(acoustic_impedance__isnull=False).count()
        vp_count = SonicLogData.objects.filter(compressional_velocity__isnull=False).count()
        density_count = SonicLogData.objects.filter(density__isnull=False).count()
        
        self.stdout.write(self.style.SUCCESS(f"\n📊 FINAL RESULTS:"))
        self.stdout.write(f"  • VP records: {vp_count}")
        self.stdout.write(f"  • Density records: {density_count}")
        self.stdout.write(f"  • Acoustic Impedance records: {final_count}")

