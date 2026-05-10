import csv
import numpy as np
import pandas as pd
from datetime import datetime
import json
import traceback
from django.db.models import Min, Max
from .models import SonicLogFile, SonicLogData, QualityMetrics, ProcessingJob


def slowness_to_velocity(slowness_value, unit='us_per_ft'):
    """
    Convert sonic slowness (DT, DTS) to velocity (Vp, Vs)
    
    Args:
        slowness_value: Travel time / slowness value (µs/ft or µs/m depending on unit)
        unit: 'us_per_ft' (µs/ft) or 'us_per_m' (µs/m)
    
    Returns:
        float: Velocity in m/s, or None if conversion fails
        
    Formula:
        If DT in µs/ft: Vp (m/s) = (1,000,000 / DT) * 0.3048
        If DT in µs/m: Vp (m/s) = 1,000,000 / DT
    """
    if slowness_value is None or slowness_value <= 0:
        return None
    
    try:
        slowness = float(slowness_value)
        if slowness <= 0:
            return None
        
        if unit == 'us_per_ft':
            # µs/ft to m/s: divide by 1 million and multiply by 0.3048 (ft to m)
            velocity = (1_000_000 / slowness) * 0.3048
        else:  # us_per_m
            # µs/m to m/s: divide by 1 million
            velocity = 1_000_000 / slowness
        
        return velocity
    except (ValueError, TypeError, ZeroDivisionError):
        return None


def detect_slowness_unit(slowness_value, velocity_type='compressional'):
    """
    Detect whether slowness is in µs/ft or µs/m by checking against physical constraints
    
    Args:
        slowness_value: The slowness value to test
        velocity_type: 'compressional' (Vp) or 'shear' (Vs)
    
    Returns:
        str: 'us_per_ft', 'us_per_m', or 'unknown'
        
    Physical constraints:
        Vp: typically 2000-8000 m/s (sand 3000-5000, shale 4000-6000)
        Vs: typically 1000-4000 m/s (40-60% of Vp)
    """
    if slowness_value is None or slowness_value <= 0:
        return 'unknown'
    
    vp_from_ft = slowness_to_velocity(slowness_value, 'us_per_ft')
    vp_from_m = slowness_to_velocity(slowness_value, 'us_per_m')
    
    if velocity_type == 'compressional':
        valid_min, valid_max = 2000, 8000  # m/s
    else:  # shear
        valid_min, valid_max = 1000, 4000  # m/s
    
    # Check which interpretation is physically valid
    ft_valid = valid_min < vp_from_ft < valid_max if vp_from_ft else False
    m_valid = valid_min < vp_from_m < valid_max if vp_from_m else False
    
    if ft_valid and not m_valid:
        return 'us_per_ft'
    elif m_valid and not ft_valid:
        return 'us_per_m'
    elif ft_valid and m_valid:
        # Both valid - prefer ft since it's more common in LAS files
        return 'us_per_ft'
    else:
        return 'unknown'


def parse_las_format(file_path, encoding='utf-8'):
    """
    Parse LAS (Log ASCII Standard) format files.
    Handles headers, curve definitions, and space-separated data.
    Returns a DataFrame with proper columns.
    """
    print("[DEBUG] Parsing LAS format file...")
    
    try:
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"[ERROR] Could not read LAS file: {str(e)}")
        return None
    
    # Find sections
    version_idx = None
    well_idx = None
    param_idx = None
    curve_idx = None
    data_idx = None
    
    for idx, line in enumerate(lines):
        line_upper = line.upper().strip()
        if line_upper.startswith('~V'):
            version_idx = idx
        elif line_upper.startswith('~W'):
            well_idx = idx
        elif line_upper.startswith('~P'):
            param_idx = idx
        elif line_upper.startswith('~C'):
            curve_idx = idx
        elif line_upper.startswith('~A'):  # Matches both ~A and ~Ascii
            data_idx = idx
            break
    
    print(f"[DEBUG] LAS sections - Version: {version_idx}, Well: {well_idx}, Curve: {curve_idx}, Data: {data_idx}")
    
    if data_idx is None:
        print("[WARNING] Could not find data section in LAS file")
        return None
    
    # Extract NULL value from Well section
    null_value = -999.25  # Default fallback
    if well_idx is not None:
        for line_idx in range(well_idx + 1, min(curve_idx if curve_idx else data_idx, well_idx + 20)):
            line = lines[line_idx].strip()
            if line.upper().startswith('NULL'):
                # Format: NULL . -999.250000 :
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        null_value = float(parts[2])
                        print(f"[DEBUG] Extracted NULL value from LAS header: {null_value}")
                    except ValueError:
                        pass
    
    # Parse curve definitions (names and order)
    curves = []
    if curve_idx is not None:
        for line_idx in range(curve_idx + 1, data_idx):
            line = lines[line_idx].strip()
            if not line or line.startswith('#') or line.startswith('~'):
                continue
            # Extract curve name (first field before dot or space)
            parts = line.split()
            if parts:
                curve_name = parts[0].split('.')[0].strip()
                if curve_name:
                    curves.append(curve_name.lower())
    
    print(f"[DEBUG] Found {len(curves)} curves: {curves[:10]}...")
    print(f"[DEBUG] Using NULL value: {null_value}")
    
    # Parse data section
    data_rows = []
    
    for line_idx in range(data_idx + 1, len(lines)):
        line = lines[line_idx].strip()
        if not line or line.startswith('~'):
            continue
        
        # Split by whitespace for space-separated values
        values = line.split()
        if values:
            try:
                # Convert to floats, replacing null values with NaN
                row_data = []
                for val in values:
                    try:
                        fval = float(val)
                        # Replace null value with NaN (use approximate comparison for floating point)
                        if abs(fval - null_value) < 0.0001:
                            row_data.append(np.nan)
                        else:
                            row_data.append(fval)
                    except ValueError:
                        row_data.append(np.nan)
                
                if row_data:  # Only add non-empty rows
                    data_rows.append(row_data)
            except Exception as e:
                print(f"[WARNING] Could not parse line {line_idx}: {str(e)}")
                continue
    
    print(f"[DEBUG] Parsed {len(data_rows)} data rows")
    
    # Create DataFrame
    if not data_rows:
        print("[ERROR] No data rows found in LAS file")
        return None
    
    # Ensure all rows have same number of columns
    max_cols = max(len(row) for row in data_rows)
    normalized_rows = []
    for row in data_rows:
        while len(row) < max_cols:
            row.append(np.nan)
        normalized_rows.append(row[:max_cols])
    
    # Use curve names as column names, or generate default names
    if len(curves) == max_cols:
        column_names = curves
    else:
        print(f"[WARNING] Curve count ({len(curves)}) doesn't match data columns ({max_cols}), using generic names")
        column_names = [f'col_{i}' for i in range(max_cols)]
    
    df = pd.DataFrame(normalized_rows, columns=column_names)
    
    print(f"[DEBUG] Created DataFrame with shape: {df.shape}")
    print(f"[DEBUG] Columns: {list(df.columns)}")
    
    return df


def detect_file_encoding(file_path, encoding='utf-8'):
    """
    Detect file encoding by trying common encodings in order.
    Returns the detected encoding or falls back to utf-8 with error handling.
    """
    print("[DEBUG] Detecting file encoding...")
    
    # Try common encodings in order
    encodings_to_try = [
        'utf-8',
        'latin-1',
        'iso-8859-1',
        'windows-1252',
        'cp1252',
        'utf-16',
        'ascii'
    ]
    
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                f.read(1024)  # Try reading first 1KB
            print(f"[DEBUG] File encoding detected: {encoding}")
            return encoding
        except (UnicodeDecodeError, LookupError):
            continue
    
    print(f"[WARNING] Could not detect encoding, will use utf-8 with error handling")
    return 'utf-8'


def detect_and_skip_headers(file_path, encoding='utf-8'):
    """
    Detect header rows with metadata and return the row number where actual data starts.
    Supports LAS format and other well-log file formats with headers.
    """
    print("[DEBUG] Detecting header rows...")
    
    # Read file line by line to identify headers
    try:
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"[WARNING] Could not read file with encoding {encoding}: {str(e)}, assuming no headers")
        return 0
    
    header_patterns = [
        'vers',      # Version
        'wrap',      # Wrap
        'mnem',      # Mnemonics
        'unit',      # Unit
        'value',     # Value
        'description',  # Description
        'Well Information',  # Well info block
        'Curve Information',  # Curve section
        '#------',   # Separator lines
        '~W',        # LAS section marker
        '~C',        # Curve section marker
    ]
    
    data_start_row = 0
    
    for idx, line in enumerate(lines):
        line_upper = line.upper().strip()
        
        # Check if this line contains metadata/header patterns
        if any(pattern.upper() in line_upper for pattern in header_patterns):
            print(f"[DEBUG] Found header pattern at row {idx}: {line.strip()[:50]}")
            data_start_row = idx + 1
        else:
            # If we've already found headers and now hit a CSV-like line (with commas), we're at data start
            if data_start_row > 0 and ',' in line:
                # Try to parse as numeric CSV
                try:
                    fields = [f.strip() for f in line.split(',')]
                    numeric_count = 0
                    for field in fields:
                        try:
                            float(field)
                            numeric_count += 1
                        except:
                            pass
                    # If this line has mostly numeric values, it's likely data start
                    if numeric_count >= len(fields) * 0.5:
                        print(f"[DEBUG] Data appears to start at row {data_start_row}")
                        return data_start_row
                except:
                    pass
    
    print(f"[DEBUG] Header detection complete. Data starts at row: {data_start_row}")
    return data_start_row


def find_depth_column(df):
    """
    Find the depth column from various naming conventions.
    Checks for: depth, dept, strt.f, stop.f, strt_f, stop_f, md, tvd, etc.
    Returns column name and expected depth values.
    """
    depth_col_variants = [
        'depth', 'dept', 'strt', 'strt.f', 'strt_f', 'start', 'start_depth',
        'md', 'tvd', 'measured_depth', 'true_vertical_depth',
        'stop', 'stop.f', 'stop_f', 'end_depth'
    ]
    
    print(f"[DEBUG] Available columns in DataFrame: {list(df.columns)}")
    
    for col in depth_col_variants:
        for actual_col in df.columns:
            actual_col_lower = actual_col.lower().strip()
            if col == actual_col_lower:
                print(f"[DEBUG] Found depth column: '{actual_col}' (matched variant: '{col}')")
                return actual_col
    
    print(f"[DEBUG] No standard depth column found. Available columns: {list(df.columns)}")
    # If no depth column found, use index as depth
    return None


def process_sonic_log_file(sonic_log):
    """
    Process uploaded sonic log file and extract data.
    Supports CSV, TXT, and XLSX formats.
    Automatically handles header rows and metadata.
    """
    print(f"[DEBUG] Starting process for sonic_log: {sonic_log.id} - {sonic_log.name}")
    sonic_log.status = 'processing'
    sonic_log.save()
    
    try:
        # Create processing job
        print("[DEBUG] Creating processing job...")
        job = ProcessingJob.objects.create(
            sonic_log=sonic_log,
            job_type='file_parsing',
            status='running',
            started_at=datetime.now()
        )
        print(f"[DEBUG] Job created with ID: {job.id}")
        
        # Read the file
        print("[DEBUG] Reading file...")
        file_path = sonic_log.file.path
        print(f"[DEBUG] File path: {file_path}")
        
        # Check if it's a LAS format file
        is_las = file_path.endswith('.las') or file_path.endswith('.csv')  # .csv might be LAS format
        if is_las and file_path.endswith('.csv'):
            # Check file content to see if it's actually LAS format
            with open(file_path, 'r', errors='ignore') as f:
                first_line = f.readline()
                is_las = first_line.strip().startswith('~')
        
        print(f"[DEBUG] File type: {'LAS format' if is_las else 'CSV/XLSX format'}")
        
        # Parse based on format
        if is_las:
            print("[DEBUG] Using LAS format parser...")
            try:
                data_df = parse_las_format(file_path)
                if data_df is None:
                    raise ValueError("Failed to parse LAS format file")
            except Exception as e:
                print(f"[ERROR] LAS parsing failed: {str(e)}")
                raise
        else:
            # Detect encoding for non-LAS files
            detected_encoding = detect_file_encoding(file_path)
            
            # Detect and skip header rows
            print("[DEBUG] Detecting header rows...")
            header_rows = detect_and_skip_headers(file_path, detected_encoding)
            
            if file_path.endswith('.csv') or file_path.endswith('.txt'):
                print(f"[DEBUG] Reading as CSV/TXT, skipping {header_rows} header rows with encoding: {detected_encoding}...")
                try:
                    data_df = pd.read_csv(file_path, skiprows=header_rows, encoding=detected_encoding)
                except UnicodeDecodeError:
                    # Fallback: try with error handling
                    print(f"[WARNING] Failed with {detected_encoding}, retrying with utf-8 and error handling...")
                    data_df = pd.read_csv(file_path, skiprows=header_rows, encoding='utf-8', on_bad_lines='skip', engine='python')
            elif file_path.endswith('.xlsx'):
                print(f"[DEBUG] Reading as XLSX, skipping {header_rows} header rows...")
                data_df = pd.read_excel(file_path, skiprows=header_rows)
            else:
                raise ValueError("Unsupported file format. Please use CSV, TXT, LAS, or XLSX.")
        
        print(f"[DEBUG] Data loaded. Shape: {data_df.shape}")
        print(f"[DEBUG] Columns: {list(data_df.columns)}")
        
        # Standardize column names
        print("[DEBUG] Standardizing column names...")
        data_df.columns = data_df.columns.str.lower().str.strip()
        print(f"[DEBUG] Standardized columns: {list(data_df.columns)}")
        
        # Validate and clean data
        print("[DEBUG] Validating and cleaning data...")
        try:
            data_df = validate_and_clean_data(data_df)
            print(f"[DEBUG] Data validation complete. Shape after cleaning: {data_df.shape}")
        except Exception as e:
            print(f"[ERROR] Data validation failed: {str(e)}")
            raise
        
        # Find depth column
        depth_col = find_depth_column(data_df)
        print(f"[DEBUG] Using depth column: {depth_col if depth_col else 'using actual depth values from data'}")
        
        # Optimize for large files: sample if more than 5000 rows
        total_rows = len(data_df)
        if total_rows > 5000:
            print(f"[DEBUG] Large file detected ({total_rows} rows). Will process every {max(1, total_rows // 1000)} rows...")
            sample_interval = max(1, total_rows // 1000)  # Keep ~1000 data points for large files
            indices_to_process = range(0, total_rows, sample_interval)
            data_df_to_process = data_df.iloc[indices_to_process].reset_index(drop=True)
        else:
            print(f"[DEBUG] Processing all {total_rows} rows...")
            data_df_to_process = data_df
            sample_interval = 1
        
        # Extract sonic log data with batch processing
        print("[DEBUG] Starting data extraction...")
        data_count = 0
        batch_size = 100
        batch_data = []
        
        try:
            for batch_idx, (idx, row) in enumerate(data_df_to_process.iterrows()):
                try:
                    # Handle multiple column name variations
                    if batch_idx % 1000 == 0:
                        print(f"[DEBUG] Processing row {idx} ({batch_idx}/{len(data_df_to_process)})...")
                    
                    # Get depth value - try the detected column first, then fall back to alternatives
                    depth_val = None
                    if depth_col:
                        try:
                            depth_val = row[depth_col]
                        except (KeyError, TypeError):
                            pass
                    
                    # If still no depth, try common depth column names
                    if depth_val is None or pd.isna(depth_val):
                        for alt_col in ['depth', 'dept', 'strt', 'strt.f', 'start', 'md', 'tvd']:
                            if alt_col in data_df.columns:
                                try:
                                    depth_val = row[alt_col]
                                    if depth_val is not None and not pd.isna(depth_val):
                                        break
                                except (KeyError, TypeError):
                                    pass
                    
                    # Convert depth to float
                    try:
                        depth_val = float(depth_val) if depth_val is not None else None
                    except (ValueError, TypeError):
                        depth_val = None
                    
                    # Skip rows without depth
                    if depth_val is None:
                        continue
                    
                    # Sonic travel time (DT) - primary input
                    # Try standard DT columns first, then fall back to delta-T measurements
                        dt_val = None
                    for col in ['dt', 'dtc', 'dtco', 'dt_gold', 'dt_pred', 'dtc_gold', 'dtc_pred']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            dt_val = row.get(col)
                            break
                    
                    if dt_val is None:
                        for col in ['sonic', 'sonic_log', 'compressional_velocity']:
                            if col in data_df.columns and not pd.isna(row.get(col)):
                                dt_val = row.get(col)
                                break
                    
                    # If no standard DT, try MonoDeltaT (MNDT) as fallback
                    if dt_val is None:
                        for col in ['mndt', 'mono_delta_t']:
                            if col in data_df.columns and not pd.isna(row.get(col)):
                                dt_val = row.get(col)
                                break
                    
                    # Shear travel time (DTS)
                    dts_val = None
                    for col in ['dts', 'dtsh', 'dtsm', 'dtso', 'dts_gold', 'dts_pred']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            dts_val = row.get(col)
                            break
                    
                    if dts_val is None:
                        for col in ['shear_travel_time', 'shear_slowness']:
                            if col in data_df.columns and not pd.isna(row.get(col)):
                                dts_val = row.get(col)
                                break
                    
                    # Integrated transit time (ITT)
                    itt_val = None
                    if 'itt' in data_df.columns and not pd.isna(row.get('itt')):
                        itt_val = row.get('itt')
                    elif 'integrated_transit_time' in data_df.columns and not pd.isna(row.get('integrated_transit_time')):
                        itt_val = row.get('integrated_transit_time')
                    
                    # Sonic porosity (SPHI)
                    sphi_val = None
                    for col in ['sphi', 'sonic_porosity', 'porosity_sonic']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            sphi_val = row.get(col)
                            break
                    
                    # Caliper (CALI)
                    cali_val = None
                    for col in ['cali', 'caliper', 'cal']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            cali_val = row.get(col)
                            break
                    
                    # Transit times (TT1, TT2, TT3, TT4)
                    tt1_val = None
                    for col in ['tt1', 'transit_time_1']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            tt1_val = row.get(col)
                            break
                    
                    tt2_val = None
                    for col in ['tt2', 'transit_time_2']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            tt2_val = row.get(col)
                            break
                    
                    tt3_val = None
                    for col in ['tt3', 'transit_time_3']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            tt3_val = row.get(col)
                            break
                    
                    tt4_val = None
                    for col in ['tt4', 'transit_time_4']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            tt4_val = row.get(col)
                            break
                    
                    # Stoneley wave travel time (DTST)
                    dtst_val = None
                    for col in ['dtst', 'stoneley_travel_time', 'stoneley']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            dtst_val = row.get(col)
                            break
                    
                    # Gamma ray
                    gr_val = None
                    for col in ['gr', 'gamma_ray', 'gamma ray', 'grur', 'gr_gold', 'gr_pred']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            gr_val = row.get(col)
                            break
                    
                    # Delta-T measurements
                    mndt_val = None
                    for col in ['mndt', 'mono_delta_t']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            mndt_val = row.get(col)
                            break
                    
                    dxdt_val = None
                    for col in ['dxdt', 'dip_x_delta_t']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            dxdt_val = row.get(col)
                            break
                    
                    dydt_val = None
                    for col in ['dydt', 'dip_y_delta_t']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            dydt_val = row.get(col)
                            break
                    
                    # Legacy velocity columns
                    vp_val = None
                    for col in ['vp', 'p_wave_velocity', 'pwave_velocity']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            vp_val = row.get(col)
                            break
                    
                    vs_val = None
                    for col in ['vs', 's_wave_velocity', 'shear_velocity', 'swave_velocity']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            vs_val = row.get(col)
                            break
                    
                    # Density
                    density_val = None
                    for col in ['density', 'rhob', 'rho', 'dens']:
                        if col in data_df.columns and not pd.isna(row.get(col)):
                            density_val = row.get(col)
                            break
                    
                    # CRITICAL: Convert DT (slowness) to Vp velocity if Vp not directly available
                    # DT is in µs/ft or µs/m (transit time per unit distance)
                    # Velocity = reciprocal of slowness
                    if vp_val is None and dt_val is not None:
                        try:
                            # Auto-detect the slowness unit and convert
                            unit = detect_slowness_unit(dt_val, 'compressional')
                            if unit != 'unknown':
                                vp_val = slowness_to_velocity(dt_val, unit)
                                if vp_val:
                                    print(f"[INFO] Converted DT ({dt_val} {unit}) to Vp: {vp_val:.1f} m/s")
                        except Exception as e:
                            print(f"[WARNING] DT to Vp conversion failed: {str(e)}")
                            pass
                    
                    # CRITICAL: Convert DTS (shear slowness) to Vs velocity if Vs not directly available
                    # Vs is typically 40-60% of Vp
                    if vs_val is None and dts_val is not None:
                        try:
                            # Auto-detect the slowness unit and convert
                            unit = detect_slowness_unit(dts_val, 'shear')
                            if unit != 'unknown':
                                vs_val = slowness_to_velocity(dts_val, unit)
                                if vs_val:
                                    print(f"[INFO] Converted DTS ({dts_val} {unit}) to Vs: {vs_val:.1f} m/s")
                        except Exception as e:
                            print(f"[WARNING] DTS to Vs conversion failed: {str(e)}")
                            pass
                    
                    # Create sonic data object
                    sonic_data = SonicLogData(
                        sonic_log=sonic_log,
                        depth=float(depth_val),
                        sonic_travel_time=parse_float(dt_val),
                        shear_travel_time=parse_float(dts_val),
                        integrated_transit_time=parse_float(itt_val),
                        sonic_porosity=parse_float(sphi_val),
                        gamma_ray=parse_float(gr_val),
                        caliper=parse_float(cali_val),
                        transit_time_1=parse_float(tt1_val),
                        transit_time_2=parse_float(tt2_val),
                        transit_time_3=parse_float(tt3_val),
                        transit_time_4=parse_float(tt4_val),
                        stoneley_travel_time=parse_float(dtst_val),
                        mono_delta_t=parse_float(mndt_val),
                        dip_x_delta_t=parse_float(dxdt_val),
                        dip_y_delta_t=parse_float(dydt_val),
                        compressional_velocity=parse_float(vp_val),
                        shear_velocity=parse_float(vs_val),
                        density=parse_float(density_val),
                    )
                    
                    # Use porosity from CSV if provided, otherwise calculate from sonic travel time (Wyllie equation)
                    if not sonic_data.porosity:
                        if sonic_data.sonic_travel_time:
                            sonic_data.porosity = calculate_porosity_wyllie(sonic_data.sonic_travel_time)
                    else:
                        # Convert CSV porosity from percentage (1-100) to fraction (0-1) if needed
                        if sonic_data.porosity > 1:
                            sonic_data.porosity = sonic_data.porosity / 100.0
                    
                    # Estimate density if not provided in CSV
                    if not sonic_data.density:
                        # Try Gardner's equation if VP is available
                        if sonic_data.compressional_velocity:
                            sonic_data.density = estimate_density_from_velocity(sonic_data.compressional_velocity)
                        # Fallback: estimate from porosity if available
                        elif sonic_data.porosity is not None:
                            sonic_data.density = estimate_density_from_porosity(sonic_data.porosity)
                    
                    # Calculate derived properties from velocity if available
                    if sonic_data.compressional_velocity and sonic_data.shear_velocity:
                        sonic_data.vp_vs_ratio = sonic_data.compressional_velocity / sonic_data.shear_velocity
                        sonic_data.poisson_ratio = (sonic_data.vp_vs_ratio**2 - 2) / (2 * (sonic_data.vp_vs_ratio**2 - 1))
                    
                    if sonic_data.compressional_velocity and sonic_data.density:
                        sonic_data.acoustic_impedance = sonic_data.compressional_velocity * sonic_data.density
                    
                    # Calculate elastic moduli
                    if sonic_data.compressional_velocity and sonic_data.shear_velocity and sonic_data.density:
                        sonic_data.shear_modulus = sonic_data.density * sonic_data.shear_velocity ** 2
                        wavelength = sonic_data.compressional_velocity ** 2 - 2 * sonic_data.shear_velocity ** 2
                        sonic_data.bulk_modulus = sonic_data.density * wavelength
                        sonic_data.youngs_modulus = (9 * sonic_data.bulk_modulus * sonic_data.shear_modulus) / \
                                                    (3 * sonic_data.bulk_modulus + sonic_data.shear_modulus)
                    
                    # Generate interpretation for this data point
                    if sonic_data.porosity is not None and sonic_data.gamma_ray is not None:
                        lithology_info = get_lithology_interpretation(sonic_data.porosity, sonic_data.gamma_ray)
                        sonic_data.lithology = lithology_info['lithology']
                        sonic_data.reservoir_quality = lithology_info.get('reservoir_quality', 'Unknown')
                        sonic_data.interpretation_note = lithology_info['interpretation']
                    
                    batch_data.append(sonic_data)
                    data_count += 1
                    
                    # Save batch when it reaches batch_size
                    if len(batch_data) >= batch_size:
                        SonicLogData.objects.bulk_create(batch_data, batch_size=100)
                        print(f"[DEBUG] Saved batch of {len(batch_data)} records. Total so far: {data_count}")
                        batch_data = []
                
                except Exception as row_error:
                    if batch_idx % 1000 == 0:
                        print(f"[WARNING] Error processing row {idx}: {str(row_error)}")
                    continue
        except Exception as extraction_error:
            print(f"[ERROR] Fatal error during data extraction: {str(extraction_error)}")
            print(f"[ERROR] Extraction traceback: {traceback.format_exc()}")
            # Continue to save what we have processed so far
        
        # Save any remaining batch data
        if batch_data:
            try:
                SonicLogData.objects.bulk_create(batch_data, batch_size=100)
                print(f"[DEBUG] Saved final batch of {len(batch_data)} records. Total: {data_count}")
            except Exception as batch_error:
                print(f"[WARNING] Error saving final batch: {str(batch_error)}")
        
        # Update sonic log metadata
        print(f"[DEBUG] Extracted {data_count} data points. Updating metadata...")
        sonic_log.total_points = data_count
        depth_info = SonicLogData.objects.filter(sonic_log=sonic_log).aggregate(
            min_depth=Min('depth'),
            max_depth=Max('depth')
        )
        sonic_log.depth_start = depth_info['min_depth']
        sonic_log.depth_end = depth_info['max_depth']
        print(f"[DEBUG] Depth range: {sonic_log.depth_start} - {sonic_log.depth_end}")
        print("[DEBUG] Saving sonic log with completed status...")
        sonic_log.status = 'completed'
        sonic_log.processed_at = datetime.now()
        sonic_log.save()
        print("[DEBUG] Sonic log saved successfully")
        
        # Calculate quality metrics
        print("[DEBUG] Calculating quality metrics...")
        try:
            calculate_quality_metrics(sonic_log)
            print("[DEBUG] Quality metrics calculated successfully")
        except Exception as qm_error:
            print(f"[WARNING] Quality metrics calculation failed: {str(qm_error)}")
            print(f"[WARNING] QM traceback: {traceback.format_exc()}")
            # Continue processing even if metrics fail
        
        # Update job
        print("[DEBUG] Updating job status...")
        try:
            job.status = 'completed'
            job.completed_at = datetime.now()
            job.progress_percentage = 100
            job.result = {'data_count': data_count}
            job.save()
            print(f"[DEBUG] Job completed successfully. Processed {data_count} data points.")
        except Exception as job_error:
            print(f"[WARNING] Could not update job: {str(job_error)}")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Fatal error in process_sonic_log_file: {str(e)}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        
        sonic_log.status = 'failed'
        sonic_log.error_message = str(e)
        sonic_log.save()
        
        try:
            job.status = 'failed'
            job.error = str(e)
            job.save()
        except:
            print("[ERROR] Could not update job status")
        
        raise


def validate_and_clean_data(df):
    """Validate and clean sonic log data, removing header remnants and empty rows"""
    print("[DEBUG] Validating and cleaning data...")
    
    try:
        # Remove rows where all values are NaN
        df = df.dropna(how='all')
        print(f"[DEBUG] After removing empty rows: {len(df)} rows")
        
        # Remove rows that look like headers (containing text like 'MNEM', 'UNIT', 'VALUE', etc.)
        header_keywords = ['mnem', 'unit', 'value', 'description', '#---', '~']
        mask = pd.Series([False] * len(df))
        
        for col in df.columns:
            for idx, val in enumerate(df[col]):
                if pd.notna(val):
                    try:
                        val_str = str(val).lower().strip()
                        # Check if this row contains header keywords in multiple places
                        if any(keyword in val_str for keyword in header_keywords):
                            # Check if entire row is non-numeric (header row)
                            numeric_count = 0
                            for v in df.iloc[idx]:
                                if pd.notna(v):
                                    try:
                                        float(v)
                                        numeric_count += 1
                                    except:
                                        pass
                            # If row has very few numeric values, it's likely a header
                            if numeric_count == 0 and len(df.iloc[idx].dropna()) > 0:
                                mask[idx] = True
                    except Exception as e:
                        print(f"[WARNING] Error checking row {idx}: {str(e)}")
                        continue
        
        df = df[~mask]
        print(f"[DEBUG] After removing header-like rows: {len(df)} rows")
        
        # Convert all columns to numeric where possible
        for col in df.columns:
            try:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            except Exception as e:
                print(f"[WARNING] Could not convert column {col} to numeric: {str(e)}")
                continue
        
        # Forward fill then backward fill missing values
        df = df.ffill()
        df = df.bfill()
        
        # Reset index to ensure clean sequential index
        df = df.reset_index(drop=True)
        
        print(f"[DEBUG] Data validation complete. Final shape: {df.shape}")
        return df
    except Exception as e:
        print(f"[ERROR] Error in validate_and_clean_data: {str(e)}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        return df  # Return original dataframe if cleaning fails


def parse_float(value):
    """Safely parse a float value"""
    if value is None or pd.isna(value):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def calculate_quality_metrics(sonic_log):
    """Calculate data quality metrics for sonic log"""
    data_points = sonic_log.data_points.all()
    
    total_samples = data_points.count()
    vp_data = data_points.exclude(compressional_velocity__isnull=True)
    vs_data = data_points.exclude(shear_velocity__isnull=True)
    valid_samples = vp_data.count()
    
    vp_values = [d.compressional_velocity for d in vp_data]
    vs_values = [d.shear_velocity for d in vs_data]
    
    metrics, created = QualityMetrics.objects.get_or_create(sonic_log=sonic_log)
    
    metrics.total_samples = total_samples
    metrics.valid_samples = valid_samples
    metrics.missing_samples = total_samples - valid_samples
    metrics.completion_percentage = (valid_samples / total_samples * 100) if total_samples > 0 else 0
    
    if vp_values:
        vp_array = np.array(vp_values, dtype=float)
        metrics.vp_min = float(np.min(vp_array))
        metrics.vp_max = float(np.max(vp_array))
        metrics.vp_mean = float(np.mean(vp_array))
        metrics.vp_std = float(np.std(vp_array))
    
    if vs_values:
        vs_array = np.array(vs_values, dtype=float)
        metrics.vs_min = float(np.min(vs_array))
        metrics.vs_max = float(np.max(vs_array))
        metrics.vs_mean = float(np.mean(vs_array))
        metrics.vs_std = float(np.std(vs_array))
    
    # Detect spike points
    spike_points = detect_spike_points(data_points)
    metrics.spike_points = len(spike_points)
    
    # Calculate trend consistency
    if len(vp_values) > 1:
        try:
            vp_array = np.array(vp_values, dtype=float)
            differences = np.diff(vp_array)
            if len(differences) > 0:
                sign_changes = np.sum(np.diff(np.sign(differences)) != 0)
                metrics.trend_consistency = 100 * (1 - sign_changes / len(differences))
            else:
                metrics.trend_consistency = 100
        except Exception as e:
            print(f"[WARNING] Error calculating trend consistency: {str(e)}")
            metrics.trend_consistency = 100
    
    metrics.save()
    
    return metrics


def detect_spike_points(data_points):
    """Detect anomalous spike points in data"""
    vp_list = [d.compressional_velocity for d in data_points if d.compressional_velocity is not None]
    
    if len(vp_list) < 3:
        return []
    
    try:
        vp_values = np.array(vp_list, dtype=float)
        
        # Use Z-score method
        std_dev = np.std(vp_values)
        if std_dev == 0:  # Handle case where all values are the same
            return []
        
        z_scores = np.abs((vp_values - np.mean(vp_values)) / std_dev)
        spike_indices = np.where(z_scores > 3)[0]
        
        return spike_indices.tolist()
    except Exception as e:
        print(f"[WARNING] Error in detect_spike_points: {str(e)}")
        return []


def detect_anomalies(sonic_log):
    """Detect anomalies in sonic log data"""
    data_points = sonic_log.data_points.all()
    
    anomalies = []
    
    # Check for missing data
    missing_data = data_points.filter(compressional_velocity__isnull=True)
    if missing_data.exists():
        anomalies.append({
            'type': 'missing_data',
            'description': f'{missing_data.count()} data points missing VP values',
            'severity': 'warning',
            'count': missing_data.count()
        })
    
    # Check for unrealistic values
    unrealistic = data_points.filter(
        compressional_velocity__lt=1000
    ) | data_points.filter(compressional_velocity__gt=6000)
    
    if unrealistic.exists():
        anomalies.append({
            'type': 'unrealistic_values',
            'description': f'{unrealistic.count()} data points with unrealistic VP values',
            'severity': 'error',
            'count': unrealistic.count()
        })
    
    # Check for sudden jumps
    vp_data = list(data_points.filter(compressional_velocity__isnull=False).order_by('depth').values_list(
        'depth', 'compressional_velocity'
    ))
    
    if len(vp_data) > 1:
        for i in range(1, len(vp_data)):
            prev_depth, prev_vp = vp_data[i-1]
            curr_depth, curr_vp = vp_data[i]
            
            depth_diff = curr_depth - prev_depth
            if depth_diff > 0:
                velocity_gradient = (curr_vp - prev_vp) / depth_diff
                
                if abs(velocity_gradient) > 2:  # Threshold for excessive velocity change
                    anomalies.append({
                        'type': 'sudden_jump',
                        'description': f'Sudden velocity change at depth {curr_depth}m',
                        'severity': 'warning',
                        'depth': float(curr_depth),
                        'gradient': float(velocity_gradient)
                    })
    
    return anomalies[:10]  # Return top 10 anomalies


def analyze_acoustic_impedance(sonic_log):
    """Analyze acoustic impedance variations"""
    data_points = sonic_log.data_points.filter(acoustic_impedance__isnull=False).order_by('depth')
    
    impedances = [d.acoustic_impedance for d in data_points]
    depths = [d.depth for d in data_points]
    
    if not impedances:
        return None
    
    try:
        impedance_array = np.array(impedances, dtype=float)
        depths_array = np.array(depths, dtype=float)
        
        mean_impedance = float(np.mean(impedance_array))
        std_impedance = float(np.std(impedance_array))
        
        impedance_gradient = 0
        if len(depths_array) > 1:
            try:
                impedance_gradient = float(np.polyfit(depths_array, impedance_array, 1)[0])
            except Exception:
                impedance_gradient = 0
        
        analysis = {
            'min_impedance': float(np.min(impedance_array)),
            'max_impedance': float(np.max(impedance_array)),
            'mean_impedance': mean_impedance,
            'std_impedance': std_impedance,
            'impedance_gradient': impedance_gradient,
            'high_impedance_zones': [d.depth for d in data_points if d.acoustic_impedance > mean_impedance + std_impedance],
            'low_impedance_zones': [d.depth for d in data_points if d.acoustic_impedance < mean_impedance - std_impedance],
        }
    except Exception as e:
        print(f"[WARNING] Error in analyze_acoustic_impedance: {str(e)}")
        return None
    
    return analysis


def estimate_density_from_velocity(compressional_velocity):
    """
    Estimate formation density from compressional velocity using Gardner's equation
    RHOB = 0.23 * VP^0.25 (SI units: kg/m³ from m/s)
    
    This is a widely used empirical relationship in geophysics
    
    Args:
        compressional_velocity: VP in m/s
    
    Returns:
        Estimated density in kg/m³
    """
    if compressional_velocity is None or compressional_velocity <= 0:
        return None
    
    try:
        # Gardner equation: RHOB (kg/m³) = 0.23 * VP(m/s)^0.25
        density = 0.23 * (compressional_velocity ** 0.25)
        # Typical density range check (1500-3000 kg/m³ for sedimentary rocks)
        if 1500 <= density <= 3000:
            return density
        return None
    except:
        return None


def estimate_density_from_porosity(porosity, porosity_weight=2.65, fluid_density=1.0):
    """
    Estimate formation density from porosity using average density formula
    RHOB = (1-PHI)*RHOma + PHI*RHOfl
    
    Args:
        porosity: Porosity fraction (0-1)
        porosity_weight: Matrix density (g/cm³), default 2.65 for quartz sand
        fluid_density: Fluid density (g/cm³), default 1.0 for water
    
    Returns:
        Estimated density in g/cm³
    """
    if porosity is None:
        return None
    
    try:
        # Clamp porosity
        phi = max(0, min(1, porosity))
        density = (1 - phi) * porosity_weight + phi * fluid_density
        return density
    except:
        return None


def calculate_porosity_wyllie(sonic_travel_time, matrix_travel_time=55.5, fluid_travel_time=189):
    """
    Calculate porosity using Wyllie equation (time-average equation)
    DT = DTma * (1 - PHI) + DTfl * PHI
    
    Solving for porosity (PHI):
    PHI = (DTma - DT) / (DTma - DTfl)
    
    Args:
        sonic_travel_time: DT value (µs/ft)
        matrix_travel_time: DTma - typical 55.5 µs/ft for sandstone
        fluid_travel_time: DTfl - typical 189 µs/ft for water
    
    Returns:
        Porosity fraction (0-1)
    """
    if sonic_travel_time is None or sonic_travel_time <= 0:
        return None
    
    try:
        porosity = (matrix_travel_time - sonic_travel_time) / (matrix_travel_time - fluid_travel_time)
        # Clamp porosity between 0 and 1
        porosity = max(0, min(1, porosity))
        return porosity
    except:
        return None


def get_lithology_interpretation_with_sonic(porosity, gamma_ray, vp=None, vs=None, vp_vs_ratio=None, acoustic_impedance=None, density=None):
    """
    Interpret lithology using sonic log data combined with porosity and gamma ray
    Sonic data provides superior discrimination power for lithology
    
    Args:
        porosity: Porosity value (0-1)
        gamma_ray: Gamma ray value (API units)
        vp: Compressional velocity (m/s)
        vs: Shear velocity (m/s)
        vp_vs_ratio: Vp/Vs ratio
        acoustic_impedance: Acoustic impedance (kg/m²/s)
        density: Bulk density (g/cm³)
    
    Returns:
        dict: lithology, interpretation, confidence, sonic_indicators
    """
    if porosity is None or gamma_ray is None:
        return {
            'lithology': 'Unknown',
            'interpretation': 'Insufficient data',
            'confidence': 0,
            'reservoir_quality': 'Unknown'
        }
    
    # Start with basic interpretation
    base_interp = get_lithology_interpretation(porosity, gamma_ray)
    
    # Enhance with sonic data if available
    if vp is not None and vs is not None:
        # Sonic-based discrimination is most effective
        if vp_vs_ratio is not None:
            # Vp/Vs ratios are excellent lithology discriminators:
            # Sand: 1.7-2.2, Shale: 1.5-1.8, Limestone: 2.0-2.5
            if vp_vs_ratio < 1.65:
                # Very low ratio - indicates shale/clay
                base_interp['lithology'] = 'Shale'
                base_interp['sonic_indicator'] = f'Very low Vp/Vs ratio ({vp_vs_ratio:.2f}) indicates clay-rich shale'
                base_interp['confidence'] = min(95, base_interp.get('confidence', 0) + 10)
            elif vp_vs_ratio >= 1.65 and vp_vs_ratio < 1.85:
                # Low to moderate ratio - shale to sandy shale
                if base_interp['lithology'] != 'Sandstone':
                    base_interp['lithology'] = 'Shale'
                base_interp['sonic_indicator'] = f'Low Vp/Vs ratio ({vp_vs_ratio:.2f}) confirms clay content'
                base_interp['confidence'] = min(90, base_interp.get('confidence', 0) + 5)
            elif vp_vs_ratio >= 1.85 and vp_vs_ratio <= 2.15:
                # Moderate ratio - primarily sandstone
                base_interp['lithology'] = 'Sandstone'
                base_interp['sonic_indicator'] = f'Moderate Vp/Vs ratio ({vp_vs_ratio:.2f}) indicates sandstone'
                base_interp['confidence'] = min(95, base_interp.get('confidence', 0) + 15)
            elif vp_vs_ratio > 2.15:
                # High ratio - indicates carbonate or tight formation
                if vp > 5500:
                    base_interp['lithology'] = 'Limestone/Carbonate'
                    base_interp['sonic_indicator'] = f'High Vp/Vs ratio ({vp_vs_ratio:.2f}) with high Vp suggests carbonate'
                    base_interp['confidence'] = min(92, base_interp.get('confidence', 0) + 12)
        
        # Additional velocity-based checks
        if vp < 3200:  # Very low velocity
            base_interp['lithology'] = 'Unconsolidated/Shale'
            base_interp['sonic_indicator'] = f'Very low Vp ({vp:.0f} m/s) indicates soft formation'
            base_interp['confidence'] = min(85, base_interp.get('confidence', 0) + 5)
        elif 3200 <= vp <= 4500 and gamma_ray < 50:  # Clean sand velocities
            base_interp['lithology'] = 'Sandstone'
            base_interp['sonic_indicator'] = f'Vp {vp:.0f} m/s in sand range with low GR'
            base_interp['confidence'] = min(92, base_interp.get('confidence', 0) + 10)
        elif vp > 5500 and gamma_ray < 40:  # High velocity, low GR
            base_interp['lithology'] = 'Limestone/Carbonate'
            base_interp['sonic_indicator'] = f'High Vp ({vp:.0f} m/s) with low GR indicates carbonate'
            base_interp['confidence'] = min(90, base_interp.get('confidence', 0) + 10)
        elif vp > 5000 and gamma_ray > 70:  # High velocity, high GR
            base_interp['lithology'] = 'Shale'
            base_interp['sonic_indicator'] = f'High Vp ({vp:.0f} m/s) with high GR indicates indurated shale'
            base_interp['confidence'] = min(92, base_interp.get('confidence', 0) + 10)
    
    return base_interp


def get_lithology_interpretation(porosity, gamma_ray):
    """
    Interpret lithology based on porosity and gamma ray
    
    Args:
        porosity: Porosity value (0-1)
        gamma_ray: Gamma ray value (API units)
    
    Returns:
        dict: lithology, interpretation, confidence
    """
    if porosity is None or gamma_ray is None:
        return {
            'lithology': 'Unknown',
            'interpretation': 'Insufficient data',
            'confidence': 0
        }
    
    # Interpretation logic
    if gamma_ray > 80:
        # High GR = Shale
        return {
            'lithology': 'Shale',
            'interpretation': 'High GR indicates clay/shale dominant',
            'confidence': 90
        }
    elif gamma_ray < 30:
        # Low GR = Clean sand/limestone
        if porosity > 0.25:
            return {
                'lithology': 'Sandstone',
                'interpretation': 'Clean sand with good porosity - Excellent Reservoir',
                'confidence': 85,
                'reservoir_quality': 'Excellent'
            }
        elif porosity > 0.15:
            return {
                'lithology': 'Sandstone',
                'interpretation': 'Clean sand with moderate porosity - Good Reservoir',
                'confidence': 85,
                'reservoir_quality': 'Good'
            }
        else:
            return {
                'lithology': 'Limestone/Cemented Sand',
                'interpretation': 'Low porosity, hardened formation',
                'confidence': 75,
                'reservoir_quality': 'Poor'
            }
    else:
        # Mixed lithology
        if porosity > 0.25:
            return {
                'lithology': 'Mixed Formation (Sand + Shale)',
                'interpretation': 'Mixed lithology with good porosity',
                'confidence': 70,
                'reservoir_quality': 'Good'
            }
        elif porosity > 0.1:
            return {
                'lithology': 'Mixed Formation (Sand + Shale)',
                'interpretation': 'Mixed lithology with moderate porosity',
                'confidence': 70,
                'reservoir_quality': 'Moderate'
            }
        else:
            return {
                'lithology': 'Mixed Formation (Tight)',
                'interpretation': 'Mixed formation with low porosity - Tight',
                'confidence': 70,
                'reservoir_quality': 'Poor'
            }


def get_reservoir_quality(porosity, lithology=None, gamma_ray=None, vp=None, vs=None, acoustic_impedance=None, density=None):
    """
    Classify reservoir quality based on lithology, gamma ray, porosity, and sonic properties
    Sonic data significantly improves discrimination power
    
    Args:
        porosity: Porosity value (0-1)
        lithology: Lithology type (e.g., 'Shale', 'Sandstone')
        gamma_ray: Gamma ray value (API units)
        vp: Compressional velocity (m/s) - helps discriminate tight vs productive formations
        vs: Shear velocity (m/s)
        acoustic_impedance: Acoustic impedance (kg/m²/s)
        density: Bulk density (g/cm³)
    
    Returns:
        str: Quality classification
    """
    if porosity is None:
        return 'Unknown'
    
    # Seal rocks and non-reservoir formations are always Poor
    if lithology:
        if 'Shale' in lithology:
            # Shale is a seal rock, poor reservoir (good seal)
            return 'Poor'
        elif 'Tight' in lithology:
            return 'Poor'
        elif 'Limestone' in lithology and porosity < 0.15:
            return 'Poor'
    
    # High gamma ray (>80 API) indicates high clay content = poor reservoir
    if gamma_ray and gamma_ray > 80:
        return 'Poor'
    
    # Sonic-based quality enhancement for sandstone
    if lithology and 'Sandstone' in lithology:
        # Use velocity to detect cementation and compaction
        if vp is not None:
            # High velocity in sandstone indicates high cementation/compaction
            if vp > 4800:  # Heavily cemented/compacted sand
                # Reduce quality by one level
                if porosity > 0.25:
                    quality = 'Very Good'
                elif porosity > 0.20:
                    quality = 'Good'
                elif porosity > 0.15:
                    quality = 'Moderate'
                elif porosity > 0.10:
                    quality = 'Moderate'
                else:
                    quality = 'Poor'
            else:  # Lower velocity = less cemented, better quality potential
                if porosity > 0.25:
                    quality = 'Excellent'
                elif porosity > 0.20:
                    quality = 'Very Good'
                elif porosity > 0.15:
                    quality = 'Good'
                elif porosity > 0.10:
                    quality = 'Moderate'
                else:
                    quality = 'Poor'
            return quality
        else:
            # Fallback to porosity-only classification
            if porosity > 0.25:
                return 'Excellent'
            elif porosity > 0.20:
                return 'Very Good'
            elif porosity > 0.15:
                return 'Good'
            elif porosity > 0.10:
                return 'Moderate'
            else:
                return 'Poor'
    
    # Mixed formations - use sonic to discriminate
    if lithology and 'Mixed' in lithology:
        if vp is not None and vp > 5000:
            # High velocity in mixed formation = shale-rich, reduce quality
            if porosity > 0.25:
                quality = 'Good'
            elif porosity > 0.20:
                quality = 'Moderate'
            elif porosity > 0.15:
                quality = 'Moderate'
            elif porosity > 0.10:
                quality = 'Poor'
            else:
                quality = 'Poor'
        else:
            # Standard mixed formation classification
            if porosity > 0.30:
                quality = 'Excellent'
            elif porosity > 0.25:
                quality = 'Very Good'
            elif porosity > 0.20:
                quality = 'Good'
            elif porosity > 0.15:
                quality = 'Moderate'
            elif porosity > 0.10:
                quality = 'Moderate'
            else:
                quality = 'Poor'
        return quality
    
    # Default classification with sonic enhancement
    if vp is not None:
        # Use velocity as a compaction/cementation proxy
        if vp > 5500:  # Very high velocity = potential tight formation
            # Penalize quality estimation
            if porosity > 0.30:
                return 'Good'
            elif porosity > 0.25:
                return 'Good'
            elif porosity > 0.20:
                return 'Moderate'
            elif porosity > 0.15:
                return 'Moderate'
            elif porosity > 0.10:
                return 'Poor'
            else:
                return 'Very Poor'
        elif vp < 3500:  # Very low velocity = unconsolidated/weak
            # Reduce quality for weak formations
            if porosity > 0.25:
                return 'Good'
            elif porosity > 0.20:
                return 'Moderate'
            elif porosity > 0.15:
                return 'Moderate'
            elif porosity > 0.10:
                return 'Poor'
            else:
                return 'Very Poor'
    
    # Fallback porosity-only classification
    if porosity > 0.25:
        return 'Excellent'
    elif porosity > 0.20:
        return 'Very Good'
    elif porosity > 0.15:
        return 'Good'
    elif porosity > 0.10:
        return 'Moderate'
    elif porosity > 0.05:
        return 'Poor'
    else:
        return 'Very Poor'


def generate_interpretation_zones(sonic_log):
    """
    Generate interpretation zones based on sonic log data with sonic property weightage
    Identifies reservoir zones, shale layers, tight formations using SONIC LOG DATA
    
    This enhanced version uses compressional velocity (Vp), shear velocity (Vs),
    Vp/Vs ratio, and acoustic impedance for superior lithology discrimination
    and reservoir quality assessment.
    
    Args:
        sonic_log: SonicLogFile instance
    
    Returns:
        list: Zone interpretations with sonic parameters
    """
    data_points = sonic_log.data_points.filter(porosity__isnull=False).order_by('depth')
    
    if not data_points.exists():
        return []
    
    zones = []
    current_zone = None
    zone_start = None
    zone_depths = []
    zone_porosities = []
    zone_grs = []
    zone_vps = []  # Compressional velocities
    zone_vss = []  # Shear velocities
    zone_vp_vs_ratios = []  # Vp/Vs ratios
    zone_impedances = []  # Acoustic impedances
    zone_densities = []  # Bulk densities
    
    for point in data_points:
        porosity = point.porosity
        gamma_ray = point.gamma_ray or 50  # Default GR if not available
        depth = point.depth
        
        # Extract sonic properties - these provide discrimination power
        vp = point.compressional_velocity  # m/s
        vs = point.shear_velocity  # m/s
        vp_vs_ratio = point.vp_vs_ratio
        acoustic_impedance = point.acoustic_impedance
        density = point.density
        
        # Use enhanced lithology interpretation with sonic data
        lithology_info = get_lithology_interpretation_with_sonic(
            porosity, gamma_ray, vp, vs, vp_vs_ratio, acoustic_impedance, density
        )
        lithology = lithology_info['lithology']
        
        # Start new zone if lithology changes
        if current_zone != lithology:
            # Save previous zone
            if zone_start is not None and zone_depths:
                # Calculate zone averages, filtering out None/NaN values
                try:
                    porosity_vals = np.array([p for p in zone_porosities if p is not None and not pd.isna(p)], dtype=float)
                    gr_vals = np.array([g for g in zone_grs if g is not None and not pd.isna(g)], dtype=float)
                    vp_vals = np.array([v for v in zone_vps if v is not None and not pd.isna(v)], dtype=float)
                    vs_vals = np.array([v for v in zone_vss if v is not None and not pd.isna(v)], dtype=float)
                    vp_vs_vals = np.array([r for r in zone_vp_vs_ratios if r is not None and not pd.isna(r)], dtype=float)
                    imp_vals = np.array([i for i in zone_impedances if i is not None and not pd.isna(i)], dtype=float)
                    dens_vals = np.array([d for d in zone_densities if d is not None and not pd.isna(d)], dtype=float)
                    
                    avg_porosity = float(np.mean(porosity_vals)) if len(porosity_vals) > 0 else 0
                    avg_gr = float(np.mean(gr_vals)) if len(gr_vals) > 0 else 50
                    avg_vp = float(np.mean(vp_vals)) if len(vp_vals) > 0 else None
                    avg_vs = float(np.mean(vs_vals)) if len(vs_vals) > 0 else None
                    avg_vp_vs = float(np.mean(vp_vs_vals)) if len(vp_vs_vals) > 0 else None
                    avg_impedance = float(np.mean(imp_vals)) if len(imp_vals) > 0 else None
                    avg_density = float(np.mean(dens_vals)) if len(dens_vals) > 0 else None
                    
                except Exception as e:
                    print(f"[WARNING] Error calculating zone averages: {str(e)}")
                    avg_porosity = 0
                    avg_gr = 50
                    avg_vp = None
                    avg_vs = None
                    avg_vp_vs = None
                    avg_impedance = None
                    avg_density = None
                
                # Get reservoir quality using sonic data for discrimination
                quality = get_reservoir_quality(avg_porosity, current_zone, avg_gr, avg_vp, avg_vs, avg_impedance, avg_density)
                
                # Build zone record
                zone_record = {
                    'depth_start': zone_start,
                    'depth_end': zone_depths[-1],
                    'thickness': zone_depths[-1] - zone_start,
                    'lithology': current_zone,
                    'average_porosity': round(avg_porosity, 4),
                    'average_gr': round(avg_gr, 2),
                    'average_vp': round(avg_vp, 0) if avg_vp is not None else None,
                    'average_vs': round(avg_vs, 0) if avg_vs is not None else None,
                    'average_vp_vs_ratio': round(avg_vp_vs, 2) if avg_vp_vs is not None else None,
                    'average_acoustic_impedance': round(avg_impedance, 0) if avg_impedance is not None else None,
                    'average_density': round(avg_density, 2) if avg_density is not None else None,
                    'interpretation': get_zone_interpretation_sonic(
                        current_zone, avg_porosity, avg_gr, avg_vp, avg_vs, avg_vp_vs
                    ),
                    'reservoir_quality': quality,
                    'sonic_discriminator': format_sonic_indicators(avg_vp, avg_vs, avg_vp_vs, current_zone)
                }
                zones.append(zone_record)
            
            # Start new zone
            current_zone = lithology
            zone_start = depth
            zone_depths = [depth]
            zone_porosities = [porosity]
            zone_grs = [gamma_ray]
            zone_vps = [vp]
            zone_vss = [vs]
            zone_vp_vs_ratios = [vp_vs_ratio]
            zone_impedances = [acoustic_impedance]
            zone_densities = [density]
        else:
            # Add to current zone
            zone_depths.append(depth)
            zone_porosities.append(porosity)
            zone_grs.append(gamma_ray)
            zone_vps.append(vp)
            zone_vss.append(vs)
            zone_vp_vs_ratios.append(vp_vs_ratio)
            zone_impedances.append(acoustic_impedance)
            zone_densities.append(density)
    
    # Add last zone
    if zone_start is not None and zone_depths:
        try:
            porosity_vals = np.array([p for p in zone_porosities if p is not None and not pd.isna(p)], dtype=float)
            gr_vals = np.array([g for g in zone_grs if g is not None and not pd.isna(g)], dtype=float)
            vp_vals = np.array([v for v in zone_vps if v is not None and not pd.isna(v)], dtype=float)
            vs_vals = np.array([v for v in zone_vss if v is not None and not pd.isna(v)], dtype=float)
            vp_vs_vals = np.array([r for r in zone_vp_vs_ratios if r is not None and not pd.isna(r)], dtype=float)
            imp_vals = np.array([i for i in zone_impedances if i is not None and not pd.isna(i)], dtype=float)
            dens_vals = np.array([d for d in zone_densities if d is not None and not pd.isna(d)], dtype=float)
            
            avg_porosity = float(np.mean(porosity_vals)) if len(porosity_vals) > 0 else 0
            avg_gr = float(np.mean(gr_vals)) if len(gr_vals) > 0 else 50
            avg_vp = float(np.mean(vp_vals)) if len(vp_vals) > 0 else None
            avg_vs = float(np.mean(vs_vals)) if len(vs_vals) > 0 else None
            avg_vp_vs = float(np.mean(vp_vs_vals)) if len(vp_vs_vals) > 0 else None
            avg_impedance = float(np.mean(imp_vals)) if len(imp_vals) > 0 else None
            avg_density = float(np.mean(dens_vals)) if len(dens_vals) > 0 else None
            
        except Exception as e:
            print(f"[WARNING] Error calculating final zone averages: {str(e)}")
            avg_porosity = 0
            avg_gr = 50
            avg_vp = None
            avg_vs = None
            avg_vp_vs = None
            avg_impedance = None
            avg_density = None
        
        # Get reservoir quality using sonic data
        quality = get_reservoir_quality(avg_porosity, current_zone, avg_gr, avg_vp, avg_vs, avg_impedance, avg_density)
        
        zone_record = {
            'depth_start': zone_start,
            'depth_end': zone_depths[-1],
            'thickness': zone_depths[-1] - zone_start,
            'lithology': current_zone,
            'average_porosity': round(avg_porosity, 4),
            'average_gr': round(avg_gr, 2),
            'average_vp': round(avg_vp, 0) if avg_vp is not None else None,
            'average_vs': round(avg_vs, 0) if avg_vs is not None else None,
            'average_vp_vs_ratio': round(avg_vp_vs, 2) if avg_vp_vs is not None else None,
            'average_acoustic_impedance': round(avg_impedance, 0) if avg_impedance is not None else None,
            'average_density': round(avg_density, 2) if avg_density is not None else None,
            'interpretation': get_zone_interpretation_sonic(
                current_zone, avg_porosity, avg_gr, avg_vp, avg_vs, avg_vp_vs
            ),
            'reservoir_quality': quality,
            'sonic_discriminator': format_sonic_indicators(avg_vp, avg_vs, avg_vp_vs, current_zone)
        }
        zones.append(zone_record)
    
    return zones


def format_sonic_indicators(vp, vs, vp_vs_ratio, lithology):
    """
    Format sonic properties as human-readable discriminators
    Shows why sonic log data supports the interpretation
    
    Args:
        vp: Compressional velocity (m/s)
        vs: Shear velocity (m/s)
        vp_vs_ratio: Vp/Vs ratio
        lithology: Interpreted lithology
    
    Returns:
        str: Formatted sonic indicators
    """
    if vp is None or vs is None:
        return "Insufficient sonic data"
    
    indicators = []
    
    if vp_vs_ratio is not None:
        if vp_vs_ratio < 1.65:
            indicators.append(f"Very low Vp/Vs ({vp_vs_ratio:.2f}) → Clay/Shale")
        elif vp_vs_ratio < 1.85:
            indicators.append(f"Low Vp/Vs ({vp_vs_ratio:.2f}) → Shale to Sandstone")
        elif vp_vs_ratio <= 2.15:
            indicators.append(f"Moderate Vp/Vs ({vp_vs_ratio:.2f}) → Sandstone")
        else:
            indicators.append(f"High Vp/Vs ({vp_vs_ratio:.2f}) → Carbonate/Dense")
    
    if vp < 3200:
        indicators.append(f"Low Vp ({vp:.0f} m/s) → Weak/Unconsolidated")
    elif 3200 <= vp <= 4500:
        indicators.append(f"Moderate Vp ({vp:.0f} m/s) → Clean Sand")
    elif 4500 < vp <= 5500:
        indicators.append(f"High Vp ({vp:.0f} m/s) → Indurated/Compacted")
    else:
        indicators.append(f"Very high Vp ({vp:.0f} m/s) → Dense/Carbonate/Tight")
    
    return " | ".join(indicators) if indicators else "Sonic data available"


def get_zone_interpretation_sonic(lithology, porosity, gamma_ray, vp=None, vs=None, vp_vs_ratio=None):
    """
    Get detailed interpretation text for a zone with SONIC DATA EMPHASIS
    Combines lithology, porosity, GR, and sonic properties for robust interpretation
    
    Args:
        lithology: Lithology type
        porosity: Porosity value (0-1)
        gamma_ray: Gamma ray value (API units)
        vp: Compressional velocity (m/s)
        vs: Shear velocity (m/s)
        vp_vs_ratio: Vp/Vs ratio
    
    Returns:
        str: Interpretation with sonic weighting
    """
    base_interp = get_zone_interpretation(lithology, porosity, gamma_ray)
    
    # Enhance with sonic data
    if vp is not None and vs is not None:
        if lithology == 'Shale':
            if vp > 5000:
                return f'{base_interp} [Sonic confirmed: High Vp ({vp:.0f} m/s) indicates indurated shale]'
            else:
                return f'{base_interp} [Sonic note: Lower Vp ({vp:.0f} m/s) indicates softer shale]'
        
        elif lithology == 'Sandstone':
            if vp > 4800:
                if porosity > 0.20:
                    return f'{base_interp} [Sonic reveals cementation: High Vp ({vp:.0f} m/s) despite good porosity]'
                else:
                    return f'{base_interp} [Sonic confirmed: High Vp ({vp:.0f} m/s) indicates cemented tight sand]'
            else:
                return f'{base_interp} [Sonic favorable: Lower Vp ({vp:.0f} m/s) indicates uncemented sand]'
        
        elif 'Limestone' in lithology or 'Carbonate' in lithology:
            if vp > 5500:
                return f'{base_interp} [Sonic confirmed: High Vp ({vp:.0f} m/s) confirms carbonate]'
            else:
                return f'{base_interp} [Sonic note: Vp ({vp:.0f} m/s) suggests diagenetic changes in carbonate]'
        
        elif 'Mixed' in lithology:
            if vp_vs_ratio is not None:
                if vp_vs_ratio > 2.0:
                    return f'{base_interp} [Sonic reveals shale content: Vp/Vs ({vp_vs_ratio:.2f}) indicates high clay fraction]'
                else:
                    return f'{base_interp} [Sonic indicates sand-rich: Vp/Vs ({vp_vs_ratio:.2f}) shows lower clay content]'
            else:
                return f'{base_interp} [Sonic properties: Vp={vp:.0f} m/s, Vs={vs:.0f} m/s]'
        else:
            vp_vs_str = f'{vp_vs_ratio:.2f}' if vp_vs_ratio is not None else 'N/A'
            return f'{base_interp} [Sonic data: Vp={vp:.0f} m/s, Vp/Vs={vp_vs_str}]'
    
    return base_interp


def get_zone_interpretation(lithology, porosity, gamma_ray):
    """
    Get detailed interpretation text for a zone based on lithology, porosity, and gamma ray
    Considers geophysical properties for reservoir potential and seal capacity
    """
    if lithology == 'Shale':
        if gamma_ray > 100:
            return 'High GR shale - Effective seal/source rock with high clay content'
        elif gamma_ray > 80:
            return 'Shale seal/source rock - Non-reservoir formation'
        else:
            return 'Silty shale - Poor reservoir, good seal rock'
    
    elif lithology == 'Sandstone':
        if gamma_ray < 20:
            # Very clean sand
            if porosity > 0.30:
                return 'Excellent clean sand reservoir - High porosity, very low clay content'
            elif porosity > 0.25:
                return 'Excellent reservoir - High porosity clean sand, minimal clay'
            elif porosity > 0.20:
                return 'Very good reservoir - High porosity clean sand'
            elif porosity > 0.15:
                return 'Good reservoir - Moderate to good porosity clean sand'
            elif porosity > 0.10:
                return 'Moderate reservoir - Low clay, moderate porosity'
            else:
                return 'Poor to tight clean sand - Cemented formation'
        elif gamma_ray < 40:
            # Relatively clean sand with some clay
            if porosity > 0.25:
                return 'Very good sand reservoir - Good porosity, low-moderate clay content'
            elif porosity > 0.20:
                return 'Good sand reservoir - Moderate porosity with some clay'
            elif porosity > 0.15:
                return 'Moderate sand reservoir - Moderate porosity, clay-bearing'
            else:
                return 'Poor sand - High clay content reducing reservoir quality'
        else:
            # Sandy formation with significant clay
            if porosity > 0.25:
                return 'Sand with clay content - Fair reservoir potential'
            elif porosity > 0.15:
                return 'Clayey sand - Moderate porosity but poor permeability'
            else:
                return 'Tight sandy shale - Poor reservoir quality'
    
    elif 'Limestone' in lithology:
        if porosity > 0.20:
            return 'Excellent carbonate reservoir - Good porosity in limestone'
        elif porosity > 0.15:
            return 'Good carbonate reservoir - Moderate porosity limestone'
        elif porosity > 0.10:
            return 'Moderate carbonate porosity - Fair reservoir quality'
        else:
            return 'Tight limestone - Cemented carbonate with poor porosity'
    
    elif 'Mixed Formation' in lithology:
        if 'Tight' in lithology:
            return 'Tight mixed formation - Low porosity, poor reservoir quality'
        else:
            # Sand + Shale mixture
            if gamma_ray > 70:
                # Shale-rich mixture
                if porosity > 0.25:
                    return 'Shaly sand with good porosity - Fair reservoir, poor seal'
                elif porosity > 0.15:
                    return 'Shaly sand - Mixed formation, moderate porosity'
                else:
                    return 'Shaly formation - Poor reservoir, moderate seal capacity'
            else:
                # Sand-rich mixture
                if porosity > 0.25:
                    return 'Mixed formation with decent reservoir potential - Good porosity'
                elif porosity > 0.20:
                    return 'Mixed formation - Good porosity, balanced sand-shale ratio'
                elif porosity > 0.15:
                    return 'Mixed formation with moderate reservoir quality'
                elif porosity > 0.10:
                    return 'Mixed formation - Moderate to low porosity'
                else:
                    return 'Tight mixed formation - Poor reservoir potential'
    else:
        # Default interpretation
        if gamma_ray > 80:
            return 'Clay-rich formation - Poor reservoir quality, good seal'
        elif porosity > 0.20:
            return 'Formation with good porosity - Fair to good reservoir potential'
        elif porosity > 0.10:
            return 'Formation with moderate porosity'
        else:
            return 'Tight formation - Poor reservoir quality'
