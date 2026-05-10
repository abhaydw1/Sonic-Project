from django.db import models
from django.contrib.auth.models import User
import os


class SonicLogFile(models.Model):
    """Model for storing uploaded sonic log files"""
    STATUS_CHOICES = [
        ('pending', 'Pending Processing'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    WELL_TYPE_CHOICES = [
        ('vertical', 'Vertical'),
        ('deviated', 'Deviated'),
        ('horizontal', 'Horizontal'),
    ]
    
    name = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='sonic_data/%Y/%m/%d/')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Metadata
    well_name = models.CharField(max_length=200, blank=True)
    well_location = models.CharField(max_length=500, blank=True)
    well_type = models.CharField(max_length=20, choices=WELL_TYPE_CHOICES, default='vertical')
    depth_reference = models.CharField(max_length=100, default='KB')  # KB, SL, etc.
    
    # Processing metadata
    total_points = models.IntegerField(default=0)
    depth_start = models.FloatField(null=True, blank=True)
    depth_end = models.FloatField(null=True, blank=True)
    
    error_message = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.name} - {self.well_name}"
    
    def get_file_name(self):
        return os.path.basename(self.file.name)


class SonicLogData(models.Model):
    """Model for storing processed sonic log data points"""
    sonic_log = models.ForeignKey(SonicLogFile, on_delete=models.CASCADE, related_name='data_points')
    
    depth = models.FloatField()  # Depth (MD or TVD)
    
    # Raw sonic log measurements (LAS standard columns)
    sonic_travel_time = models.FloatField(null=True, blank=True)  # DT/DTC/DTCO (µs/ft or µs/m) - Compressional slowness
    shear_travel_time = models.FloatField(null=True, blank=True)  # DTS/DTSM (µs/ft or µs/m) - Shear slowness
    integrated_transit_time = models.FloatField(null=True, blank=True)  # ITT - Integrated transit time (sum of DT)
    sonic_porosity = models.FloatField(null=True, blank=True)  # SPHI - Sonic porosity (0-1 or 0-100%)
    gamma_ray = models.FloatField(null=True, blank=True)  # GR (API units)
    caliper = models.FloatField(null=True, blank=True)  # CALI - Borehole diameter
    
    # Individual transit times (quality indicators)
    transit_time_1 = models.FloatField(null=True, blank=True)  # TT1 - Receiver 1
    transit_time_2 = models.FloatField(null=True, blank=True)  # TT2 - Receiver 2
    transit_time_3 = models.FloatField(null=True, blank=True)  # TT3 - Receiver 3
    transit_time_4 = models.FloatField(null=True, blank=True)  # TT4 - Receiver 4
    
    # Advanced waveform columns
    stoneley_travel_time = models.FloatField(null=True, blank=True)  # DTST - Stoneley wave travel time
    
    # Legacy delta-T measurements (for backward compatibility)
    mono_delta_t = models.FloatField(null=True, blank=True)  # MNDT.uspf - Mono DeltaT
    dip_x_delta_t = models.FloatField(null=True, blank=True)  # DXDT.uspf - Dip X DeltaT
    dip_y_delta_t = models.FloatField(null=True, blank=True)  # DYDT.uspf - Dip Y DeltaT
    
    # Derived properties
    compressional_velocity = models.FloatField(null=True, blank=True)  # P-wave velocity (m/s)
    shear_velocity = models.FloatField(null=True, blank=True)  # S-wave velocity
    density = models.FloatField(null=True, blank=True)  # RHOB (g/cm³)
    porosity = models.FloatField(null=True, blank=True)  # Calculated porosity (fraction 0-1)
    acoustic_impedance = models.FloatField(null=True, blank=True)
    vp_vs_ratio = models.FloatField(null=True, blank=True)
    poisson_ratio = models.FloatField(null=True, blank=True)
    youngs_modulus = models.FloatField(null=True, blank=True)
    bulk_modulus = models.FloatField(null=True, blank=True)
    shear_modulus = models.FloatField(null=True, blank=True)
    
    # Interpretation flags
    lithology = models.CharField(max_length=100, blank=True)  # sand, shale, limestone, etc.
    reservoir_quality = models.CharField(max_length=50, blank=True)  # excellent, good, poor, etc.
    interpretation_note = models.TextField(blank=True)
    quality_flag = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['depth']
        indexes = [
            models.Index(fields=['sonic_log', 'depth']),
        ]
    
    def __str__(self):
        return f"Depth {self.depth}m - {self.sonic_log.well_name}"


class QualityMetrics(models.Model):
    """Model for storing data quality metrics"""
    sonic_log = models.OneToOneField(SonicLogFile, on_delete=models.CASCADE, related_name='quality_metrics')
    
    # Data completeness
    total_samples = models.IntegerField(default=0)
    valid_samples = models.IntegerField(default=0)
    missing_samples = models.IntegerField(default=0)
    completion_percentage = models.FloatField(default=0.0)
    
    # Statistical metrics
    vp_min = models.FloatField(null=True, blank=True)
    vp_max = models.FloatField(null=True, blank=True)
    vp_mean = models.FloatField(null=True, blank=True)
    vp_std = models.FloatField(null=True, blank=True)
    
    vs_min = models.FloatField(null=True, blank=True)
    vs_max = models.FloatField(null=True, blank=True)
    vs_mean = models.FloatField(null=True, blank=True)
    vs_std = models.FloatField(null=True, blank=True)
    
    # Data quality indicators
    spike_points = models.IntegerField(default=0)
    trend_consistency = models.FloatField(default=0.0)  # 0-100%
    
    class Meta:
        verbose_name_plural = "Quality Metrics"
    
    def __str__(self):
        return f"QA Metrics - {self.sonic_log.well_name}"


class InterpretationReport(models.Model):
    """Model for storing interpretation reports and analysis"""
    REPORT_TYPE_CHOICES = [
        ('lithology', 'Lithology Prediction'),
        ('fracture', 'Fracture Detection'),
        ('fluid', 'Fluid Type Prediction'),
        ('stress', 'Stress State Analysis'),
        ('geomechanics', 'Geomechanical Properties'),
    ]
    
    sonic_log = models.ForeignKey(SonicLogFile, on_delete=models.CASCADE, related_name='interpretations')
    title = models.CharField(max_length=300)
    report_type = models.CharField(max_length=50, choices=REPORT_TYPE_CHOICES)
    description = models.TextField()
    
    # Key findings
    findings = models.JSONField(default=dict)  # Store summary findings
    recommendations = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.sonic_log.well_name}"


class ProcessingJob(models.Model):
    """Model for tracking processing jobs"""
    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    sonic_log = models.ForeignKey(SonicLogFile, on_delete=models.CASCADE, related_name='processing_jobs')
    job_type = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    
    parameters = models.JSONField(default=dict)
    result = models.JSONField(null=True, blank=True)
    error = models.TextField(blank=True)
    
    progress_percentage = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.job_type} - {self.sonic_log.name}"
