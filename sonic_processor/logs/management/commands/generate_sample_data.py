from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
import csv
from pathlib import Path
from logs.models import SonicLogFile, SonicLogData, QualityMetrics
from logs.utils import process_sonic_log_file
import numpy as np


class Command(BaseCommand):
    help = 'Generate sample sonic log data for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before generating new samples',
        )

    def handle(self, *args, **options):
        # Get or create admin user
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@sonicprocessor.local',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS(f'Created admin user (password: admin123)'))

        # Clear existing data if requested
        if options.get('clear'):
            SonicLogFile.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared existing data'))

        # Create sample CSV file
        self.stdout.write('Generating sample sonic log data...')
        
        sample_data_dir = Path('media/sample_data')
        sample_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate synthetic sonic log data
        depths = np.arange(1000, 4001, 10)  # 1000m to 4000m with 10m intervals
        vp = 2500 + np.random.normal(0, 100, len(depths)) + 0.2 * depths  # Increasing trend
        vs = 1500 + np.random.normal(0, 50, len(depths)) + 0.1 * depths
        density = 2.2 + np.random.normal(0, 0.05, len(depths)) + 0.0001 * depths
        
        # Create CSV file
        csv_file = sample_data_dir / 'sample_well_log.csv'
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Depth', 'VP', 'VS', 'Density'])
            for d, vp_val, vs_val, rho in zip(depths, vp, vs, density):
                writer.writerow([f'{d:.0f}', f'{vp_val:.1f}', f'{vs_val:.1f}', f'{rho:.2f}'])
        
        self.stdout.write(self.style.SUCCESS(f'Created sample data file: {csv_file}'))
        
        # Create sample sonic log files
        sample_logs = [
            {
                'name': 'Well A - Main Survey',
                'well_name': 'Well A',
                'well_location': 'Block 1, Field North',
                'description': 'Primary sonic survey in main wellbore',
            },
            {
                'name': 'Well B - Deviated',
                'well_name': 'Well B',
                'well_location': 'Block 2, Field South',
                'description': 'Deviated well with high angle sections',
                'well_type': 'deviated',
            },
        ]
        
        for log_data in sample_logs:
            sonic_log = SonicLogFile.objects.create(
                name=log_data['name'],
                well_name=log_data['well_name'],
                well_location=log_data['well_location'],
                description=log_data.get('description', ''),
                well_type=log_data.get('well_type', 'vertical'),
                uploaded_by=admin_user,
                file=f'sonic_data/2024/01/sample_well_log.csv'
            )
            
            # Create synthetic data points
            for d, vp_val, vs_val, rho in zip(depths, vp, vs, density):
                vp_val = max(1500, min(6000, vp_val))  # Clamp to realistic ranges
                vs_val = max(1000, min(3500, vs_val))
                rho = max(2.0, min(3.0, rho))
                
                sonic_data = SonicLogData.objects.create(
                    sonic_log=sonic_log,
                    depth=float(d),
                    compressional_velocity=float(vp_val),
                    shear_velocity=float(vs_val),
                    density=float(rho),
                )
                
                # Calculate derived properties
                if sonic_data.compressional_velocity and sonic_data.shear_velocity:
                    sonic_data.vp_vs_ratio = sonic_data.compressional_velocity / sonic_data.shear_velocity
                    ratio_term = sonic_data.vp_vs_ratio ** 2
                    sonic_data.poisson_ratio = (ratio_term - 2) / (2 * (ratio_term - 1))
                
                if sonic_data.compressional_velocity and sonic_data.density:
                    sonic_data.acoustic_impedance = sonic_data.compressional_velocity * sonic_data.density
                
                if sonic_data.compressional_velocity and sonic_data.shear_velocity and sonic_data.density:
                    sonic_data.shear_modulus = sonic_data.density * (sonic_data.shear_velocity ** 2)
                    lame_lambda = sonic_data.density * (sonic_data.compressional_velocity ** 2 - 2 * sonic_data.shear_velocity ** 2)
                    sonic_data.bulk_modulus = lame_lambda + (2/3) * sonic_data.shear_modulus
                    sonic_data.youngs_modulus = (9 * sonic_data.bulk_modulus * sonic_data.shear_modulus) / (3 * sonic_data.bulk_modulus + sonic_data.shear_modulus)
                
                sonic_data.save()
            
            # Update log status and metadata
            sonic_log.status = 'completed'
            sonic_log.total_points = SonicLogData.objects.filter(sonic_log=sonic_log).count()
            sonic_log.depth_start = depths[0]
            sonic_log.depth_end = depths[-1]
            sonic_log.save()
            
            # Create quality metrics
            from logs.utils import calculate_quality_metrics
            calculate_quality_metrics(sonic_log)
            
            self.stdout.write(self.style.SUCCESS(f'Created sample sonic log: {sonic_log.well_name}'))
        
        self.stdout.write(self.style.SUCCESS('✓ Sample data generation complete!'))
        self.stdout.write(self.style.WARNING('\nNext steps:'))
        self.stdout.write('1. Run: python manage.py runserver')
        self.stdout.write('2. Visit: http://localhost:8000/admin/')
        self.stdout.write('3. Login with: admin / admin123')
