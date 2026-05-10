from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.db.models import Min, Max
import json
import numpy as np
from datetime import datetime

from .models import SonicLogFile, SonicLogData, QualityMetrics, InterpretationReport, ProcessingJob
from .forms import SonicLogUploadForm, InterpretationReportForm, DataFilterForm
from .utils import (process_sonic_log_file, calculate_quality_metrics, analyze_acoustic_impedance, 
                    detect_anomalies, generate_interpretation_zones)


def home(request):
    """Homepage with dashboard overview"""
    context = {
        'total_wells': SonicLogFile.objects.count(),
        'recent_uploads': SonicLogFile.objects.all()[:5],
        'total_data_points': SonicLogData.objects.count(),
    }
    
    if request.user.is_authenticated:
        context['user_uploads'] = SonicLogFile.objects.filter(uploaded_by=request.user).count()
    
    return render(request, 'index.html', context)


def dashboard(request):
    """Main dashboard view"""
    if not request.user.is_authenticated:
        return redirect('django.contrib.auth.views.login')
    
    # Get user's sonic logs
    sonic_logs = SonicLogFile.objects.filter(uploaded_by=request.user)
    
    # Statistics
    stats = {
        'total_wells': sonic_logs.count(),
        'processed_wells': sonic_logs.filter(status='completed').count(),
        'pending_wells': sonic_logs.filter(status='pending').count(),
        'total_data_points': SonicLogData.objects.filter(sonic_log__uploaded_by=request.user).count(),
    }
    
    # Paginate
    paginator = Paginator(sonic_logs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'stats': stats,
        'page_obj': page_obj,
        'sonic_logs': page_obj.object_list,
    }
    
    return render(request, 'dashboard.html', context)


@login_required
def upload_sonic_log(request):
    """View for uploading sonic log files"""
    if request.method == 'POST':
        print("[DEBUG] POST request received for upload")
        form = SonicLogUploadForm(request.POST, request.FILES)
        if form.is_valid():
            print("[DEBUG] Form is valid, saving...")
            sonic_log = form.save(commit=False)
            sonic_log.uploaded_by = request.user
            sonic_log.save()
            print(f"[DEBUG] Sonic log saved with ID: {sonic_log.id}")
            
            # Process the file asynchronously (simulated)
            try:
                print(f"[DEBUG] Starting file processing for sonic_log {sonic_log.id}")
                process_sonic_log_file(sonic_log)
                print(f"[DEBUG] File processing completed successfully")
                messages.success(request, f"Successfully uploaded and processed: {sonic_log.name}")
            except Exception as e:
                print(f"[ERROR] File processing failed: {str(e)}")
                import traceback
                print(f"[ERROR] Upload traceback: {traceback.format_exc()}")
                sonic_log.status = 'failed'
                sonic_log.error_message = str(e)
                sonic_log.save()
                messages.error(request, f"Error processing file: {str(e)}")
            
            return redirect('logs:log_detail', pk=sonic_log.id)
        else:
            print(f"[ERROR] Form is not valid: {form.errors}")
    else:
        form = SonicLogUploadForm()
    
    return render(request, 'upload.html', {'form': form})


@login_required
def log_detail(request, pk):
    """View for displaying sonic log details"""
    sonic_log = get_object_or_404(SonicLogFile, pk=pk, uploaded_by=request.user)
    
    # Get quality metrics
    try:
        quality_metrics = QualityMetrics.objects.get(sonic_log=sonic_log)
    except QualityMetrics.DoesNotExist:
        quality_metrics = None
    
    # Get interpretation reports
    interpretations = sonic_log.interpretations.all()
    
    # Get data points count
    data_points_count = sonic_log.data_points.count()
    
    # Get depth range
    if data_points_count > 0:
        depth_info = sonic_log.data_points.aggregate(
            min_depth=Min('depth'),
            max_depth=Max('depth')
        )
    else:
        depth_info = {'min_depth': None, 'max_depth': None}
    
    # Format dates explicitly for template
    if sonic_log.uploaded_at:
        uploaded_at_formatted = sonic_log.uploaded_at.strftime("%m %d, %Y %H:%M")
    else:
        uploaded_at_formatted = "N/A"
    
    if sonic_log.processed_at:
        processed_at_formatted = sonic_log.processed_at.strftime("%m %d, %Y %H:%M")
    else:
        processed_at_formatted = "N/A"
    
    # Format depth values
    if depth_info['min_depth'] is not None:
        depth_start_formatted = f"{int(depth_info['min_depth'])} m"
    else:
        depth_start_formatted = "-"
    
    if depth_info['max_depth'] is not None:
        depth_end_formatted = f"{int(depth_info['max_depth'])} m"
    else:
        depth_end_formatted = "-"
    
    # Format quality metrics
    quality_metrics_formatted = {
        'completion_percentage': '0.0',
        'valid_samples': 0,
        'missing_samples': 0,
        'progress_width': 0
    }
    if quality_metrics:
        quality_metrics_formatted = {
            'completion_percentage': f"{quality_metrics.completion_percentage:.1f}",
            'valid_samples': quality_metrics.valid_samples,
            'missing_samples': quality_metrics.missing_samples,
            'progress_width': int(quality_metrics.completion_percentage)
        }
    
    context = {
        'sonic_log': sonic_log,
        'quality_metrics': quality_metrics,
        'quality_metrics_formatted': quality_metrics_formatted,
        'interpretations': interpretations,
        'data_points_count': data_points_count,
        'depth_info': depth_info,
        'uploaded_at_formatted': uploaded_at_formatted,
        'processed_at_formatted': processed_at_formatted,
        'depth_start_formatted': depth_start_formatted,
        'depth_end_formatted': depth_end_formatted,
    }
    
    return render(request, 'log_detail.html', context)


@login_required
def multitrack_log_view(request, pk):
    """Professional multi-track sonic log visualization with LAS standard columns"""
    sonic_log = get_object_or_404(SonicLogFile, pk=pk, uploaded_by=request.user)
    
    # Get quality metrics
    try:
        quality_metrics = QualityMetrics.objects.get(sonic_log=sonic_log)
    except QualityMetrics.DoesNotExist:
        quality_metrics = None
    
    # Get data points
    data_points = sonic_log.data_points.all().order_by('depth')
    data_points_count = data_points.count()
    
    # Extract LAS standard columns from CSV (skip invalid depths)
    depths = []
    dt_list = []  # DT - Compressional slowness
    dts_list = []  # DTS - Shear slowness
    itt_list = []  # ITT - Integrated transit time
    sphi_list = []  # SPHI - Sonic porosity
    gr_list = []  # GR - Gamma ray
    cali_list = []  # CALI - Caliper
    tt1_list = []  # TT1 - Transit time 1
    tt2_list = []  # TT2 - Transit time 2
    tt3_list = []  # TT3 - Transit time 3
    tt4_list = []  # TT4 - Transit time 4
    dtst_list = []  # DTST - Stoneley wave travel time
    vp_list = []  # VP - Compressional velocity
    vs_list = []  # VS - Shear velocity
    
    for point in data_points:
        # Skip points with invalid depths
        if point.depth is None or point.depth <= 0:
            continue
            
        depths.append(point.depth)
        dt_list.append(point.sonic_travel_time if point.sonic_travel_time else 0)
        dts_list.append(point.shear_travel_time if point.shear_travel_time else 0)
        itt_list.append(point.integrated_transit_time if point.integrated_transit_time else 0)
        sphi_list.append(point.sonic_porosity if point.sonic_porosity else 0)
        gr_list.append(point.gamma_ray if point.gamma_ray else 0)
        cali_list.append(point.caliper if point.caliper else 0)
        tt1_list.append(point.transit_time_1 if point.transit_time_1 else 0)
        tt2_list.append(point.transit_time_2 if point.transit_time_2 else 0)
        tt3_list.append(point.transit_time_3 if point.transit_time_3 else 0)
        tt4_list.append(point.transit_time_4 if point.transit_time_4 else 0)
        dtst_list.append(point.stoneley_travel_time if point.stoneley_travel_time else 0)
        vp_list.append(point.compressional_velocity if point.compressional_velocity else 0)
        vs_list.append(point.shear_velocity if point.shear_velocity else 0)
    
    # Calculate summary statistics
    total_thickness = sonic_log.depth_end - sonic_log.depth_start if sonic_log.depth_end and sonic_log.depth_start else 0
    avg_gr = np.mean([g for g in gr_list if g > 0]) if any(g > 0 for g in gr_list) else 0
    avg_dt = np.mean([d for d in dt_list if d > 0]) if any(d > 0 for d in dt_list) else 0
    avg_sphi = np.mean([s for s in sphi_list if s > 0]) if any(s > 0 for s in sphi_list) else 0
    
    # Generate interpretation zones
    zones = generate_interpretation_zones(sonic_log)
    
    # Format dates
    if sonic_log.uploaded_at:
        uploaded_at_formatted = sonic_log.uploaded_at.strftime("%m %d, %Y %H:%M")
    else:
        uploaded_at_formatted = "N/A"
    
    if sonic_log.processed_at:
        processed_at_formatted = sonic_log.processed_at.strftime("%m %d, %Y %H:%M")
    else:
        processed_at_formatted = "N/A"
    
    # Format depth values
    if sonic_log.depth_start is not None:
        depth_start_formatted = f"{sonic_log.depth_start:.1f}"
    else:
        depth_start_formatted = "-"
    
    if sonic_log.depth_end is not None:
        depth_end_formatted = f"{sonic_log.depth_end:.1f}"
    else:
        depth_end_formatted = "-"
    
    # Prepare visualization data with LAS standard columns
    visualization_data = {
        'depths': depths,
        'dt': dt_list,
        'dts': dts_list,
        'itt': itt_list,
        'sphi': sphi_list,
        'gr': gr_list,
        'cali': cali_list,
        'tt1': tt1_list,
        'tt2': tt2_list,
        'tt3': tt3_list,
        'tt4': tt4_list,
        'dtst': dtst_list,
        'vp': vp_list,
        'vs': vs_list,
    }
    
    # Prepare header information
    header_info = {
        'well_name': sonic_log.well_name or 'N/A',
        'well_location': sonic_log.well_location or 'N/A',
        'well_type': sonic_log.get_well_type_display() if sonic_log.well_type else 'N/A',
        'depth_reference': sonic_log.depth_reference or 'KB',
        'depth_start': depth_start_formatted,
        'depth_end': depth_end_formatted,
        'total_thickness': f"{total_thickness:.1f}",
        'total_data_points': data_points_count,
        'uploaded_date': uploaded_at_formatted,
        'processed_date': processed_at_formatted,
        'operator': 'Sonic Processor',
        'service_company': 'Advanced Log Processing',
        'data_quality': f"{quality_metrics.completion_percentage:.1f}%" if quality_metrics else "N/A",
    }
    
    context = {
        'sonic_log': sonic_log,
        'quality_metrics': quality_metrics,
        'data_points_count': data_points_count,
        'total_thickness': total_thickness,
        'avg_gamma_ray': avg_gr,
        'avg_dt': avg_dt,
        'avg_sphi': avg_sphi,
        'zones': zones,
        'uploaded_at_formatted': uploaded_at_formatted,
        'processed_at_formatted': processed_at_formatted,
        'depth_start_formatted': depth_start_formatted,
        'depth_end_formatted': depth_end_formatted,
        'header_info': header_info,
        'visualization_data': json.dumps(visualization_data),
    }
    
    return render(request, 'multitrack_log.html', context)


@login_required
def visualize_log(request, pk):
    """View for interactive visualization of sonic logs"""
    sonic_log = get_object_or_404(SonicLogFile, pk=pk, uploaded_by=request.user)
    
    # Get filter form
    filter_form = DataFilterForm(request.GET or None)
    
    # Get analysis type from request - default to sonic measurements (raw CSV columns)
    analysis_type = request.GET.get('analysis_type', 'sonic_measurements')
    
    # Get data points
    data_points = sonic_log.data_points.all().order_by('depth')
    
    # Apply depth filter if provided
    depth_min = request.GET.get('depth_min')
    depth_max = request.GET.get('depth_max')
    
    if depth_min:
        data_points = data_points.filter(depth__gte=float(depth_min))
    if depth_max:
        data_points = data_points.filter(depth__lte=float(depth_max))
    
    # Prepare data for visualization
    visualization_data = prepare_visualization_data(sonic_log, data_points, analysis_type)
    
    context = {
        'sonic_log': sonic_log,
        'filter_form': filter_form,
        'analysis_type': analysis_type,
        'visualization_data': json.dumps(visualization_data),
        'data_points_count': data_points.count(),
    }
    
    return render(request, 'visualize.html', context)


@login_required
def analysis_report(request, pk):
    """View for generating and displaying analysis reports"""
    sonic_log = get_object_or_404(SonicLogFile, pk=pk, uploaded_by=request.user)
    
    if request.method == 'POST':
        form = InterpretationReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.sonic_log = sonic_log
            report.created_by = request.user
            report.save()
            messages.success(request, "Report created successfully!")
            return redirect('logs:analysis_report', pk=pk)
    else:
        form = InterpretationReportForm()
    
    # Generate automatic analysis
    auto_analysis = generate_automatic_analysis(sonic_log)
    
    interpretations = sonic_log.interpretations.all()
    
    # Generate interpretation zones
    zones = generate_interpretation_zones(sonic_log)
    
    context = {
        'sonic_log': sonic_log,
        'form': form,
        'auto_analysis': auto_analysis,
        'interpretations': interpretations,
        'zones': zones,
    }
    
    return render(request, 'analysis_report.html', context)


@login_required
def quality_control(request, pk):
    """View for quality control and data validation"""
    sonic_log = get_object_or_404(SonicLogFile, pk=pk, uploaded_by=request.user)
    
    try:
        quality_metrics = QualityMetrics.objects.get(sonic_log=sonic_log)
    except QualityMetrics.DoesNotExist:
        quality_metrics = calculate_quality_metrics(sonic_log)
    
    # Get problematic data points
    anomalies = detect_anomalies(sonic_log)
    
    context = {
        'sonic_log': sonic_log,
        'quality_metrics': quality_metrics,
        'anomalies': anomalies,
    }
    
    return render(request, 'quality_control.html', context)


@login_required
def delete_log(request, pk):
    """Delete a sonic log file"""
    sonic_log = get_object_or_404(SonicLogFile, pk=pk, uploaded_by=request.user)
    
    if request.method == 'POST':
        name = sonic_log.name
        sonic_log.delete()
        messages.success(request, f"Successfully deleted: {name}")
        return redirect('logs:dashboard')
    
    return render(request, 'confirm_delete.html', {'sonic_log': sonic_log})


# Helper functions
def prepare_visualization_data(sonic_log, data_points, analysis_type):
    """Prepare data for visualization based on analysis type"""
    # Include all LAS standard columns plus derived properties
    data = data_points.values_list(
        'depth', 
        'sonic_travel_time',  # DT
        'shear_travel_time',  # DTS
        'integrated_transit_time',  # ITT
        'sonic_porosity',  # SPHI
        'gamma_ray',  # GR
        'caliper',  # CALI
        'transit_time_1',  # TT1
        'transit_time_2',  # TT2
        'transit_time_3',  # TT3
        'transit_time_4',  # TT4
        'stoneley_travel_time',  # DTST
        'compressional_velocity',  # VP (derived)
        'shear_velocity',  # VS (derived)
        'acoustic_impedance',
        'vp_vs_ratio'
    )
    
    depths = []
    dt_values = []
    dts_values = []
    itt_values = []
    sphi_values = []
    gr_values = []
    cali_values = []
    tt1_values = []
    tt2_values = []
    tt3_values = []
    tt4_values = []
    dtst_values = []
    vp_values = []
    vs_values = []
    impedance_values = []
    vp_vs_ratios = []
    
    for row in data:
        depths.append(float(row[0]) if row[0] else None)
        dt_values.append(float(row[1]) if row[1] else None)
        dts_values.append(float(row[2]) if row[2] else None)
        itt_values.append(float(row[3]) if row[3] else None)
        sphi_values.append(float(row[4]) if row[4] else None)
        gr_values.append(float(row[5]) if row[5] else None)
        cali_values.append(float(row[6]) if row[6] else None)
        tt1_values.append(float(row[7]) if row[7] else None)
        tt2_values.append(float(row[8]) if row[8] else None)
        tt3_values.append(float(row[9]) if row[9] else None)
        tt4_values.append(float(row[10]) if row[10] else None)
        dtst_values.append(float(row[11]) if row[11] else None)
        vp_values.append(float(row[12]) if row[12] else None)
        vs_values.append(float(row[13]) if row[13] else None)
        impedance_values.append(float(row[14]) if row[14] else None)
        vp_vs_ratios.append(float(row[15]) if row[15] else None)
    
    visualization_data = {
        'analysis_type': analysis_type,
        'depths': depths,
        # LAS standard columns
        'dt': dt_values,
        'dts': dts_values,
        'itt': itt_values,
        'sphi': sphi_values,
        'gr': gr_values,
        'cali': cali_values,
        'tt1': tt1_values,
        'tt2': tt2_values,
        'tt3': tt3_values,
        'tt4': tt4_values,
        'dtst': dtst_values,
        # Derived properties
        'vp': vp_values,
        'vs': vs_values,
        'impedance': impedance_values,
        'vp_vs_ratio': vp_vs_ratios,
        'well_name': sonic_log.well_name,
    }
    
    return visualization_data


def generate_automatic_analysis(sonic_log):
    """Generate automatic analysis of sonic log data"""
    data_points = sonic_log.data_points.all()
    
    if not data_points.exists():
        return None
    
    # Calculate statistics
    vp_values = [d.compressional_velocity for d in data_points if d.compressional_velocity]
    vs_values = [d.shear_velocity for d in data_points if d.shear_velocity]
    impedance_values = [d.acoustic_impedance for d in data_points if d.acoustic_impedance]
    
    analysis = {
        'vp_statistics': {
            'min': min(vp_values) if vp_values else None,
            'max': max(vp_values) if vp_values else None,
            'mean': np.mean(vp_values) if vp_values else None,
            'std': np.std(vp_values) if vp_values else None,
        },
        'vs_statistics': {
            'min': min(vs_values) if vs_values else None,
            'max': max(vs_values) if vs_values else None,
            'mean': np.mean(vs_values) if vs_values else None,
            'std': np.std(vs_values) if vs_values else None,
        },
        'impedance_statistics': {
            'min': min(impedance_values) if impedance_values else None,
            'max': max(impedance_values) if impedance_values else None,
            'mean': np.mean(impedance_values) if impedance_values else None,
        },
        'total_samples': data_points.count(),
        'depth_range': {
            'start': data_points.first().depth if data_points.exists() else None,
            'end': data_points.last().depth if data_points.exists() else None,
        }
    }
    
    return analysis
