from rest_framework import serializers
from django.utils.dateformat import format as date_format
from .models import SonicLogFile, SonicLogData, QualityMetrics, InterpretationReport


class SonicLogDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = SonicLogData
        fields = [
            'id', 'depth', 'sonic_travel_time', 'gamma_ray',
            'mono_delta_t', 'dip_x_delta_t', 'dip_y_delta_t',
            'compressional_velocity', 'shear_velocity',
            'density', 'acoustic_impedance', 'vp_vs_ratio', 'poisson_ratio',
            'youngs_modulus', 'bulk_modulus', 'shear_modulus', 'lithology'
        ]


class QualityMetricsSerializer(serializers.ModelSerializer):
    class Meta:
        model = QualityMetrics
        fields = '__all__'


class InterpretationReportSerializer(serializers.ModelSerializer):
    created_at = serializers.SerializerMethodField()
    
    def get_created_at(self, obj):
        return date_format(obj.created_at, 'M d, Y H:i')
    
    class Meta:
        model = InterpretationReport
        fields = ['id', 'title', 'report_type', 'description', 'findings', 'recommendations', 'created_at']


class SonicLogFileSerializer(serializers.ModelSerializer):
    data_points = SonicLogDataSerializer(many=True, read_only=True)
    quality_metrics = QualityMetricsSerializer(read_only=True)
    interpretations = InterpretationReportSerializer(many=True, read_only=True)
    uploaded_at = serializers.SerializerMethodField()
    processed_at = serializers.SerializerMethodField()
    
    def get_uploaded_at(self, obj):
        if obj.uploaded_at:
            return date_format(obj.uploaded_at, 'M d, Y H:i')
        return None
    
    def get_processed_at(self, obj):
        if obj.processed_at:
            return date_format(obj.processed_at, 'M d, Y H:i')
        return None
    
    class Meta:
        model = SonicLogFile
        fields = [
            'id', 'name', 'description', 'status', 'well_name', 'well_location',
            'well_type', 'depth_reference', 'total_points', 'depth_start', 'depth_end',
            'uploaded_at', 'processed_at', 'data_points', 'quality_metrics', 'interpretations'
        ]
        read_only_fields = ['id', 'uploaded_at', 'processed_at', 'total_points']
