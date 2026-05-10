# Header Handling in Sonic Log File Processing

## Overview
The project has been enhanced to automatically detect and skip header rows/metadata that may be present in uploaded sonic log files, particularly files in LAS (Log ASCII Standard) format or similar well-log formats.

## Changes Made

### 1. **New Function: `detect_and_skip_headers(file_path)`**
   - **Location**: `sonic_processor/logs/utils.py`
   - **Purpose**: Automatically detects header rows containing metadata like version info, well information, and curve definitions
   - **Approach**: 
     - Reads file line-by-line to avoid CSV parsing errors on malformed headers
     - Searches for common header patterns: VERS, WRAP, MNEM, UNIT, VALUE, DESCRIPTION, Well Information, Curve Information, etc.
     - Identifies the first line of actual numeric CSV data after headers
     - Returns the row number where actual data begins

   **Supported Formats**:
   - LAS format files (with VERS, WRAP, MNEM sections)
   - Files with Well Information blocks
   - Files with metadata comments and headers
   - Both CSV and XLSX formats

### 2. **New Function: `find_depth_column(df)`**
   - **Location**: `sonic_processor/logs/utils.py`
   - **Purpose**: Intelligently detects the depth column from various naming conventions
   - **Supports**:
     - Standard names: `depth`, `strt`, `strt.f`, `start`, `start_depth`
     - Measured depth: `md`, `measured_depth`
     - True vertical depth: `tvd`, `true_vertical_depth`
     - Well-log specific: `strt.f`, `stop.f` (for depth ranges)

   **Fallback**: Uses row index as depth if no standard depth column is found

### 3. **Enhanced: `validate_and_clean_data(df)`**
   - **Location**: `sonic_processor/logs/utils.py`
   - **Improvements**:
     - Now detects and removes remaining header-like rows after initial skip
     - Filters out rows containing header keywords (mnem, unit, value, description, etc.)
     - Converts all columns to numeric values where possible
     - Better handling of malformed data rows
     - Improved logging for debugging

### 4. **Updated: `process_sonic_log_file(sonic_log)`**
   - **Location**: `sonic_processor/logs/utils.py`
   - **Changes**:
     - Automatically calls `detect_and_skip_headers()` before reading data
     - Uses `skiprows` parameter in pandas to skip detected header rows
     - Calls `find_depth_column()` to intelligently locate depth data
     - More robust column name standardization
     - Enhanced debug logging for troubleshooting

## How It Works

### Processing Flow:
```
1. Upload File
   ↓
2. detect_and_skip_headers() 
   → Scans file for metadata patterns
   → Returns header row count
   ↓
3. Read File with skiprows
   → Skips identified header rows
   → Loads only actual data section
   ↓
4. validate_and_clean_data()
   → Removes any remaining header rows
   → Converts to numeric values
   → Fills missing data
   ↓
5. find_depth_column()
   → Identifies depth column from various names
   → Standardizes column naming
   ↓
6. Extract Data Points
   → Processes rows with proper depth values
   → Calculates derived properties
   → Saves to database
```

## Supported Header Formats

### LAS Format Headers (Recognized Patterns):
```
VERS. 2.0: CWLS log ASCII Standard - VERSION 2.0
WRAP. NO: One line per depth step

~Well Information Block
#MNEM.UNIT VALUE/NAME DESCRIPTION
STRT.F 189.50: START DEPTH
STOP.F 11497.50: STOP DEPTH

~Curve Information Block
#MNEM.UNIT API CODE VALUE DESCRIPTION
DEPTH .F 00 001 00000 DEPTH
DT USEC/F 60 001 00000 SONIC TRAVEL TIME
GR API 60 001 00000 GAMMA RAY

Actual Data Start Here
DEPTH,DT,GR,RHOB,POROSITY
189.5,189.5,45.0,2.25,0.15
...
```

### Example Well-Log Headers:
- Version Information sections (VERS, WRAP, MNEM)
- Well Information blocks
- Curve Information blocks  
- Parameter definitions
- Metadata comments

## Column Name Variations Supported

The system now handles multiple naming conventions:

| Standard | Alternatives |
|----------|---------------|
| depth | strt, strt.f, strt_f, start, start_depth, md, tvd, measured_depth, true_vertical_depth |
| dt | sonic, sonic_log, compressional_velocity |
| gr | gamma_ray, gamma ray |
| rhob | density, rho |
| porosity | - |
| vp | p_wave_velocity, pwave_velocity |
| vs | s_wave_velocity, shear_velocity, swave_velocity |

## Testing

A test script has been created to validate the header handling:

```bash
cd "c:\Users\abhay dwivedi\Desktop\sonic_log project"
python test_header_handling.py
```

Test Results:
- ✓ Header detection works correctly
- ✓ Data extraction after skipping headers succeeds
- ✓ Column name standardization works
- ✓ Data cleaning removes header remnants
- ✓ Depth column detection handles various formats

## Usage

### For Users:
Simply upload well-log files in any of the supported formats. The system will:
1. Automatically detect and skip metadata headers
2. Extract the actual well-log data
3. Identify depth columns regardless of naming convention
4. Process the data normally

### Files Modified:
- `sonic_processor/logs/utils.py` - Core processing functions

### New Files:
- `test_header_handling.py` - Test suite for header handling

## Backward Compatibility

The changes are fully backward compatible:
- Files without headers still work (detection returns 0 rows to skip)
- Files with standard CSV format continue to work normally
- All existing column naming conventions are still supported
- No changes to models or database schema required

## Error Handling

The system includes robust error handling:
- If header detection fails, assumes no headers (skiprows=0)
- Invalid depth columns fall back to row index
- Missing or invalid numeric values are handled gracefully
- Comprehensive debug logging for troubleshooting

## Future Improvements

Potential enhancements:
- Support for more well-log formats (e.g., SEG-Y)
- Extraction and storage of metadata from headers
- Automatic unit conversion based on header information
- Support for non-ASCII encoded files
