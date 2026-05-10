from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import SonicLogFile, SonicLogData, InterpretationReport
from .serializers import SonicLogFileSerializer, SonicLogDataSerializer, InterpretationReportSerializer
from .utils import analyze_acoustic_impedance, detect_anomalies
from .column_mapper import analyze_columns, get_column_mapping_summary


class SonicLogFileViewSet(viewsets.ModelViewSet):
    """
    API endpoint for sonic log files
    """
    serializer_class = SonicLogFileSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'well_type']
    search_fields = ['name', 'well_name', 'well_location']
    ordering_fields = ['uploaded_at', 'name']
    ordering = ['-uploaded_at']
    
    def get_queryset(self):
        return SonicLogFile.objects.filter(uploaded_by=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)
    
    @action(detail=True, methods=['get'])
    def data_points(self, request, pk=None):
        """Get data points for a sonic log"""
        sonic_log = self.get_object()
        data_points = sonic_log.data_points.all()
        
        # Apply depth filtering
        depth_min = request.query_params.get('depth_min')
        depth_max = request.query_params.get('depth_max')
        
        if depth_min:
            data_points = data_points.filter(depth__gte=float(depth_min))
        if depth_max:
            data_points = data_points.filter(depth__lte=float(depth_max))
        
        serializer = SonicLogDataSerializer(data_points, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def quality_report(self, request, pk=None):
        """Get quality metrics for a sonic log"""
        sonic_log = self.get_object()
        try:
            metrics = sonic_log.quality_metrics
            from .serializers import QualityMetricsSerializer
            serializer = QualityMetricsSerializer(metrics)
            return Response(serializer.data)
        except:
            return Response({'error': 'Quality metrics not available'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['get'])
    def anomalies(self, request, pk=None):
        """Detect anomalies in sonic log data"""
        sonic_log = self.get_object()
        anomalies = detect_anomalies(sonic_log)
        return Response({'anomalies': anomalies})
    
    @action(detail=True, methods=['get'])
    def impedance_analysis(self, request, pk=None):
        """Analyze acoustic impedance"""
        sonic_log = self.get_object()
        analysis = analyze_acoustic_impedance(sonic_log)
        return Response(analysis if analysis else {'error': 'Insufficient data'})
    
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """Get data statistics"""
        sonic_log = self.get_object()
        data_points = sonic_log.data_points.all()
        
        stats = {
            'total_points': data_points.count(),
            'depth_range': {
                'min': data_points.order_by('depth').first().depth if data_points.exists() else None,
                'max': data_points.order_by('-depth').first().depth if data_points.exists() else None,
            },
            'vp_range': {
                'min': data_points.filter(compressional_velocity__isnull=False).order_by('compressional_velocity').first(),
                'max': data_points.filter(compressional_velocity__isnull=False).order_by('-compressional_velocity').first(),
            }
        }
        
        return Response(stats)
    
    @action(detail=True, methods=['get'])
    def preview_columns(self, request, pk=None):
        """Preview and analyze columns in uploaded file before processing"""
        sonic_log = self.get_object()
        
        try:
            file_path = sonic_log.file.path
            skip_rows = int(request.query_params.get('skip_rows', 0))
            
            # Analyze columns
            analysis = analyze_columns(file_path, skip_rows=skip_rows)
            
            if analysis['status'] != 'success':
                return Response(analysis, status=status.HTTP_400_BAD_REQUEST)
            
            # Get summary
            summary = get_column_mapping_summary(analysis)
            
            return Response({
                'status': 'success',
                'file': sonic_log.name,
                'total_rows': analysis.get('total_rows'),
                'analysis': summary,
                'detailed_suggestions': analysis.get('suggestions'),
            })
            
        except Exception as e:
            return Response({
                'status': 'error',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SonicLogDataViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for sonic log data points
    """
    serializer_class = SonicLogDataSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['sonic_log', 'lithology']
    search_fields = ['lithology']
    ordering_fields = ['depth']
    ordering = ['depth']
    
    def get_queryset(self):
        return SonicLogData.objects.filter(sonic_log__uploaded_by=self.request.user)


class InterpretationReportViewSet(viewsets.ModelViewSet):
    """
    API endpoint for interpretation reports
    """
    serializer_class = InterpretationReportSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['sonic_log', 'report_type']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return InterpretationReport.objects.filter(sonic_log__uploaded_by=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
