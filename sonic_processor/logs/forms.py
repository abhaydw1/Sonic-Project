from django import forms
from .models import SonicLogFile, InterpretationReport


class SonicLogUploadForm(forms.ModelForm):
    """Form for uploading sonic log files"""
    
    class Meta:
        model = SonicLogFile
        fields = ['name', 'description', 'file', 'well_name', 'well_location', 
                  'well_type', 'depth_reference']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter file name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter description (optional)',
                'rows': 3
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.txt,.las,.xlsx'
            }),
            'well_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter well name'
            }),
            'well_location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter well location (e.g., Block A, Field B)'
            }),
            'well_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'depth_reference': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Depth reference (KB, SL, etc.)'
            }),
        }


class InterpretationReportForm(forms.ModelForm):
    """Form for creating interpretation reports"""
    
    class Meta:
        model = InterpretationReport
        fields = ['title', 'report_type', 'description', 'recommendations']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter report title'
            }),
            'report_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter detailed findings',
                'rows': 4
            }),
            'recommendations': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter recommendations (optional)',
                'rows': 3
            }),
        }


class DataFilterForm(forms.Form):
    """Form for filtering and analyzing sonic log data"""
    
    ANALYSIS_TYPE_CHOICES = [
        ('', '-- Select Analysis Type --'),
        ('sonic_measurements', 'Sonic Measurements (DT & DTS)'),
        ('gamma_ray', 'Gamma Ray (GR)'),
        ('porosity', 'Sonic Porosity (SPHI)'),
        ('caliper', 'Caliper (CALI)'),
        ('transit_times', 'Transit Times (TT1-TT4)'),
        ('integrated_transit_time', 'Integrated Transit Time (ITT)'),
        ('velocity_distribution', 'Velocity Distribution (VP & VS)'),
        ('impedance_analysis', 'Acoustic Impedance'),
        ('elastic_properties', 'Elastic Properties (Vp/Vs Ratio)'),
        ('quality_control', 'Quality Control'),
        ('lithology_prediction', 'Lithology Prediction'),
        ('anomaly_detection', 'Anomaly Detection'),
    ]
    
    analysis_type = forms.ChoiceField(
        choices=ANALYSIS_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    depth_min = forms.FloatField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min depth'
        })
    )
    
    depth_max = forms.FloatField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max depth'
        })
    )
    
    include_quality_filter = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
