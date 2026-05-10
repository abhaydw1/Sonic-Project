# Smart Column Detection Feature

## Overview
The sonic log processor now includes an intelligent column detection system that can automatically identify data columns even when they have unexpected names. This is essential for handling data from your course instructor with unknown column naming conventions.

## How It Works

### 1. **Automatic Column Analysis**
When you upload a file, the system analyzes each column to determine its purpose based on:
- **Column Name Matching**: Looks for known patterns (dt, sonic, vp, vs, depth, etc.)
- **Data Type Validation**: Checks if values are numeric
- **Range Validation**: Verifies values fall within expected physical ranges
  - Depth: 0-10,000 meters
  - DT (Sonic Travel Time): 40-250 µs/ft
  - Velocity (Vp): 1,500-6,000 m/s
  - Velocity (Vs): 500-3,000 m/s
  - Density: 1.5-3.0 g/cm³
  - Gamma Ray: 0-200 API units
- **Data Completeness**: Scores based on how complete the data is

### 2. **Confidence Levels**
Each column receives a confidence score:
- **HIGH (70-100%)**: Ready to use automatically
- **MEDIUM (50-70%)**: Review recommended, but should work
- **LOW (<50%)**: Manual mapping may be needed
- **UNMAPPED**: Column type cannot be determined

## Usage

### From Command Line
Test column detection on any file:
```bash
python sonic_processor/manage.py detect_columns <file_path> [--skip-rows N]
```

Examples:
```bash
# Analyze a CSV file
python sonic_processor/manage.py detect_columns media/sample_data/test_well_log.csv

# Skip first 5 header rows
python sonic_processor/manage.py detect_columns data/well_log.csv --skip-rows 5

# Output as JSON
python sonic_processor/manage.py detect_columns data/well_log.csv --json
```

### From API
Check column suggestions before processing:
```
GET /api/sonic-logs/{id}/preview_columns/?skip_rows=0
```

Response:
```json
{
  "status": "success",
  "file": "well_A.csv",
  "total_rows": 500,
  "analysis": {
    "total_columns": 5,
    "high_confidence": {
      "depth": {
        "type": "depth",
        "confidence": 90,
        "reason": "Name contains 'depth'; numeric values; range OK"
      },
      "p_wave_velocity": {
        "type": "compressional_velocity",
        "confidence": 84,
        "reason": "Name contains 'vp'; numeric values; range OK"
      }
    },
    "medium_confidence": {},
    "low_confidence": {},
    "unmapped": {}
  }
}
```

## Example: Handling Unknown Column Names

### Scenario: Instructor's file has unusual names
```
File: instructor_data.csv
Columns: MD, P-WAVE, S-WAVE, BULK_RHO, GAMMA, MONO_DT, DIP_DT_X, DIP_DT_Y
```

### Detection Result
```
✓ Analysis Complete
Total columns: 8
Summary: 7 high-confidence, 1 medium, 0 low, 0 unmapped

HIGH CONFIDENCE (Ready to use):
  • MD                       → depth                    (92%)
  • P-WAVE                   → compressional_velocity   (88%)
  • S-WAVE                   → shear_velocity           (88%)
  • BULK_RHO                 → density                  (96%)
  • GAMMA                    → gamma_ray                (90%)
  • MONO_DT                  → mono_delta_t             (85%)
  • DIP_DT_X                 → dip_x_delta_t            (82%)

MEDIUM CONFIDENCE (Review recommended):
  • DIP_DT_Y                 → dip_y_delta_t            (68%)
```

All columns are automatically mapped and ready to use!

## Technical Details

### Supported Data Types
1. **depth** - Measured depth or true vertical depth
2. **sonic_travel_time** - DT values
3. **gamma_ray** - GR values
4. **compressional_velocity** - P-wave velocity
5. **shear_velocity** - S-wave velocity
6. **density** - Bulk density (RHOB)
7. **mono_delta_t** - MonoDeltaT values
8. **dip_x_delta_t** - DipX DeltaT values
9. **dip_y_delta_t** - DipY DeltaT values

### Configuration
Column patterns and expected ranges are defined in `column_mapper.py`:
```python
COLUMN_PATTERNS = {
    'depth': {
        'patterns': ['depth', 'dept', 'strt', 'md', 'tvd', ...],
        'expected_range': (0, 10000),
    },
    ...
}
```

You can add more patterns here if you encounter new column naming conventions.

## For Demo/Course Presentation

When your instructor uploads data:
1. File is uploaded
2. System automatically analyzes columns
3. You can show the confidence breakdown
4. If needed, you can manually correct column mapping
5. Processing proceeds with verified mappings

This demonstrates:
✅ Robust data handling
✅ Flexibility with different data formats
✅ Transparency in column identification
✅ Quality assurance before processing

## Troubleshooting

### Column not detected correctly?
Add the column pattern to `COLUMN_PATTERNS` in `column_mapper.py`:
```python
'your_type': {
    'patterns': ['col_name_1', 'col_name_2', ...],
    'expected_range': (min, max),
}
```

### Need to skip header rows?
Use the `--skip-rows` parameter:
```bash
python sonic_processor/manage.py detect_columns file.csv --skip-rows 10
```

### Manual override needed?
The system is designed to be flexible - the confidence scores help you decide if auto-mapping is safe or if manual review is needed.
