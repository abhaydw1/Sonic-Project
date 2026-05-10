from django.contrib import admin
from .models import SonicLogFile, SonicLogData, QualityMetrics, InterpretationReport, ProcessingJob


@admin.register(SonicLogFile)
class SonicLogFileAdmin(admin.ModelAdmin):
    list_display = ['name', 'well_name', 'status', 'uploaded_by', 'uploaded_at', 'total_points']
    list_filter = ['status', 'well_type', 'uploaded_at']
    search_fields = ['name', 'well_name', 'well_location']
    readonly_fields = ['total_points', 'depth_start', 'depth_end', 'uploaded_at', 'processed_at']
    
    fieldsets = (
        ('File Information', {
            'fields': ('name', 'description', 'file', 'uploaded_by', 'uploaded_at')
        }),
        ('Well Information', {
            'fields': ('well_name', 'well_location', 'well_type', 'depth_reference')
        }),
        ('Processing Status', {
            'fields': ('status', 'error_message', 'processed_at')
        }),
        ('Data Summary', {
            'fields': ('total_points', 'depth_start', 'depth_end')
        }),
    )


@admin.register(SonicLogData)
class SonicLogDataAdmin(admin.ModelAdmin):
    list_display = ['sonic_log', 'depth', 'compressional_velocity', 'shear_velocity', 'lithology']
    list_filter = ['sonic_log', 'lithology', 'quality_flag']
    search_fields = ['sonic_log__name', 'sonic_log__well_name']
    readonly_fields = ['acoustic_impedance', 'vp_vs_ratio', 'poisson_ratio']
    
    fieldsets = (
        ('Location', {
            'fields': ('sonic_log', 'depth')
        }),
        ('Velocities', {
            'fields': ('compressional_velocity', 'shear_velocity')
        }),
        ('Density & Impedance', {
            'fields': ('density', 'acoustic_impedance')
        }),
        ('Elastic Properties', {
            'fields': ('vp_vs_ratio', 'poisson_ratio', 'youngs_modulus', 'bulk_modulus', 'shear_modulus')
        }),
        ('Attributes', {
            'fields': ('lithology', 'quality_flag')
        }),
    )


@admin.register(QualityMetrics)
class QualityMetricsAdmin(admin.ModelAdmin):
    list_display = ['sonic_log', 'completion_percentage', 'vp_mean', 'spike_points']
    readonly_fields = ['total_samples', 'valid_samples', 'missing_samples']


@admin.register(InterpretationReport)
class InterpretationReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'sonic_log', 'report_type', 'created_by', 'created_at']
    list_filter = ['report_type', 'created_at']
    search_fields = ['title', 'description', 'sonic_log__well_name']


@admin.register(ProcessingJob)
class ProcessingJobAdmin(admin.ModelAdmin):
    list_display = ['job_type', 'sonic_log', 'status', 'progress_percentage', 'started_at']
    list_filter = ['status', 'job_type', 'started_at']
    readonly_fields = ['started_at', 'completed_at', 'duration_seconds']
