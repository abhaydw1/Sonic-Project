"""
Smart column detection and mapping for sonic log files.
Analyzes column statistics to intelligently map unknown column names to data types.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional


# Known column name patterns
COLUMN_PATTERNS = {
    'depth': {
        'patterns': ['depth', 'dept', 'strt', 'md', 'tvd', 'true_vertical_depth', 'measured_depth', 'start', 'stop'],
        'data_type': 'numeric',
        'expected_range': (0, 10000),  # Usually 0 to ~5000 meters
    },
    'sonic_travel_time': {
        'patterns': ['dt', 'dtc', 'dtco', 'ac', 'sonic', 'sonic_log', 'travel_time', 'compressional_slowness', 'dtc_gold', 'dtc_pred', 'dtp', 'dtp_gold', 'dt_pred', 'dt_gold'],
        'data_type': 'numeric',
        'expected_range': (40, 250),  # µs/ft typically 50-200
    },
    'gamma_ray': {
        'patterns': ['gr', 'gr_gold', 'gr_pred', 'gamma_ray', 'gamma ray', 'grur', 'gamma'],
        'data_type': 'numeric',
        'expected_range': (0, 200),  # API units 0-150
    },
    'compressional_velocity': {
        'patterns': ['vp', 'vp_gold', 'vp_pred', 'p_wave', 'pwave', 'p_velocity', 'compressional', 'velocity_p'],
        'data_type': 'numeric',
        'expected_range': (1500, 6000),  # m/s
    },
    'shear_velocity': {
        'patterns': ['vs', 'vs_gold', 'vs_pred', 's_wave', 'swave', 's_velocity', 'shear', 'velocity_s'],
        'data_type': 'numeric',
        'expected_range': (500, 3000),  # m/s
    },
    'density': {
        'patterns': ['rhob', 'rhob_gold', 'rhob_pred', 'density', 'rho', 'bulk_density', 'dens'],
        'data_type': 'numeric',
        'expected_range': (1.5, 3.0),  # g/cm³
    },
    'mono_delta_t': {
        'patterns': ['mndt', 'mndt.uspf', 'mono_delta_t', 'mono_dt'],
        'data_type': 'numeric',
        'expected_range': (40, 250),
    },
    'dip_x_delta_t': {
        'patterns': ['dxdt', 'dxdt.uspf', 'dip_x_delta_t', 'dip_x_dt'],
        'data_type': 'numeric',
        'expected_range': (40, 250),
    },
    'dip_y_delta_t': {
        'patterns': ['dydt', 'dydt.uspf', 'dip_y_delta_t', 'dip_y_dt'],
        'data_type': 'numeric',
        'expected_range': (40, 250),
    },
    'shear_travel_time': {
        'patterns': ['dts', 'dtsm', 'dtsh', 'shear_travel_time', 'shear_slowness', 'dts_gold', 'dts_pred', 'dts_m', 'dts_h', 'dts', 'dtso'],
        'data_type': 'numeric',
        'expected_range': (80, 350),  # µs/ft typically 100-200
    },
}


def score_column_match(col_name: str, col_data: pd.Series, column_type: str) -> Tuple[float, str]:
    """
    Score how well a column matches a data type.
    Returns (confidence_score: 0-100, reason: string)
    """
    col_name_lower = col_name.lower().strip()
    score = 0
    reasons = []
    
    config = COLUMN_PATTERNS.get(column_type, {})
    patterns = config.get('patterns', [])
    expected_range = config.get('expected_range', None)
    
    # 1. Name matching (40 points max)
    for pattern in patterns:
        if pattern in col_name_lower:
            match_length = len(pattern)
            partial_score = min(40, 20 + match_length * 2)
            if partial_score > score:
                score = partial_score
                reasons.append(f"Name contains '{pattern}'")
            break
    
    # 2. Data type validation (20 points)
    try:
        numeric_count = 0
        valid_values = col_data.dropna()
        
        if len(valid_values) > 0:
            for val in valid_values.head(100):  # Sample first 100
                try:
                    float(val)
                    numeric_count += 1
                except:
                    pass
            
            numeric_ratio = numeric_count / min(len(valid_values), 100)
            if numeric_ratio > 0.9:
                score += 20
                reasons.append("Mostly numeric values")
            elif numeric_ratio > 0.7:
                score += 10
                reasons.append("Mostly numeric (some missing)")
    except:
        pass
    
    # 3. Range validation (30 points)
    if expected_range and len(valid_values) > 0:
        try:
            numeric_vals = pd.to_numeric(valid_values, errors='coerce').dropna()
            if len(numeric_vals) > 0:
                min_val = numeric_vals.min()
                max_val = numeric_vals.max()
                range_min, range_max = expected_range
                
                # Check if values are within expected range
                in_range = (min_val >= range_min * 0.5) and (max_val <= range_max * 2)
                
                if in_range:
                    score += 30
                    reasons.append(f"Values in expected range ({min_val:.1f}-{max_val:.1f})")
                else:
                    score += 10
                    reasons.append(f"Values outside typical range ({min_val:.1f}-{max_val:.1f})")
        except:
            pass
    
    # 4. Completeness bonus (10 points)
    null_ratio = col_data.isna().sum() / len(col_data)
    if null_ratio < 0.1:
        score += 10
        reasons.append(f"Data is {(1-null_ratio)*100:.0f}% complete")
    elif null_ratio < 0.3:
        score += 5
        reasons.append(f"Data is {(1-null_ratio)*100:.0f}% complete")
    
    return min(100, score), "; ".join(reasons)


def analyze_columns(file_path: str, encoding: str = 'utf-8', skip_rows: int = 0) -> Dict:
    """
    Analyze columns in a file and suggest mappings to known data types.
    
    Args:
        file_path: Path to CSV/TXT/XLSX file
        encoding: File encoding
        skip_rows: Number of header rows to skip
    
    Returns:
        {
            'columns': [list of column names],
            'suggestions': {
                'column_name': {
                    'type': 'depth' | 'sonic_travel_time' | etc,
                    'confidence': 0-100,
                    'reason': explanation,
                    'sample_values': [first 5 non-null values]
                }
            },
            'status': 'success' | 'error',
            'error': error message if any
        }
    """
    try:
        print(f"[MAPPER] Analyzing columns from: {file_path}")
        
        # Read file
        if file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path, skiprows=skip_rows)
        else:
            df = pd.read_csv(file_path, skiprows=skip_rows, encoding=encoding, on_bad_lines='skip', engine='python')
        
        # Standardize column names
        df.columns = df.columns.str.lower().str.strip()
        
        print(f"[MAPPER] Found {len(df.columns)} columns: {list(df.columns)}")
        
        # Analyze each column
        suggestions = {}
        
        for col in df.columns:
            col_data = df[col]
            best_match = None
            best_score = 0
            best_reason = ""
            
            # Try matching against each data type
            for data_type in COLUMN_PATTERNS.keys():
                score, reason = score_column_match(col, col_data, data_type)
                
                if score > best_score:
                    best_score = score
                    best_match = data_type
                    best_reason = reason
            
            # Get sample values
            valid_values = col_data.dropna().head(5).tolist()
            sample_values = [str(v)[:20] for v in valid_values]  # Truncate for display
            
            confidence_level = "High" if best_score >= 70 else "Medium" if best_score >= 50 else "Low"
            
            suggestions[col] = {
                'type': best_match if best_score > 30 else 'unknown',
                'confidence': best_score,
                'confidence_level': confidence_level,
                'reason': best_reason,
                'sample_values': sample_values,
                'null_count': int(col_data.isna().sum()),
                'total_count': len(col_data),
            }
            
            print(f"[MAPPER]   {col:20} → {best_match:25} (confidence: {best_score:3.0f}) {confidence_level}")
        
        return {
            'columns': list(df.columns),
            'suggestions': suggestions,
            'total_rows': len(df),
            'status': 'success',
        }
        
    except Exception as e:
        print(f"[MAPPER ERROR] {str(e)}")
        return {
            'columns': [],
            'suggestions': {},
            'status': 'error',
            'error': str(e),
        }


def get_column_mapping_summary(analysis: Dict) -> Dict:
    """
    Get a summary of suggested mappings, grouping by confidence level.
    """
    if analysis.get('status') != 'success':
        return {'status': 'error', 'error': analysis.get('error', 'Unknown error')}
    
    suggestions = analysis.get('suggestions', {})
    
    # Group by confidence
    high_confidence = {}
    medium_confidence = {}
    low_confidence = {}
    unmapped = {}
    
    for col, suggestion in suggestions.items():
        if suggestion['type'] == 'unknown':
            unmapped[col] = suggestion
        elif suggestion['confidence'] >= 70:
            high_confidence[col] = suggestion
        elif suggestion['confidence'] >= 50:
            medium_confidence[col] = suggestion
        else:
            low_confidence[col] = suggestion
    
    return {
        'status': 'success',
        'total_columns': len(suggestions),
        'high_confidence': high_confidence,
        'medium_confidence': medium_confidence,
        'low_confidence': low_confidence,
        'unmapped': unmapped,
        'summary': f"{len(high_confidence)} high-confidence, {len(medium_confidence)} medium, {len(low_confidence)} low, {len(unmapped)} unmapped",
    }
