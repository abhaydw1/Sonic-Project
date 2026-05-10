# Advanced Sonic Log Processing, Visualization & Interpretation

A professional Django-based web application for processing, visualizing, and interpreting sonic well log data with advanced analysis capabilities.

## Features

### 📊 Data Processing

- **Multi-format Support**: Upload CSV, Excel, TXT, and LAS sonic log files
- **Automatic Data Validation**: Real-time detection and correction of common data issues
- **Elastic Property Calculation**: Automated computation of:
  - Compressional (P-wave) velocity
  - Shear (S-wave) velocity
  - Acoustic impedance
  - Poisson's ratio
  - Young's modulus
  - Bulk modulus
  - Shear modulus

### 🎨 Interactive Visualization

- **Plotly-based 2D/3D Charts**: Interactive, zoomable visualizations
- **Multiple Analysis Views**:
  - Velocity Distribution (VP/VS)
  - Acoustic Impedance Analysis
  - Elastic Properties Distribution
  - Quality Control Plots
  - Lithology Prediction
  - Anomaly Detection
- **Real-time Filtering**: Depth-based and quality-based data filtering

### ✅ Quality Control

- **Automated QC Metrics**:
  - Data completeness percentage
  - Statistical summary (min, max, mean, std dev)
  - Trend consistency analysis
  - Spike point detection
  - Anomaly identification
- **Quality Rating System**: 5-star rating based on data quality
- **Issue Detection**: Identifies missing data, unrealistic values, and sudden jumps

### 📋 Interpretation & Reporting

- **Automatic Statistical Analysis**: AI-powered data summarization
- **Custom Report Generation**: Create and manage interpretation reports
- **Multiple Report Types**:
  - Lithology Prediction
  - Fracture Detection
  - Fluid Type Prediction
  - Stress State Analysis
  - Geomechanical Properties
- **Expert Recommendations**: Contextual suggestions for data quality issues

### 🔌 REST API

- **Complete API Access**: RESTful endpoints for programmatic access
- **Filtering & Searching**: Advanced query capabilities
- **Data Export**: JSON format data retrieval
- **Batch Operations**: Process multiple wells simultaneously

### 👥 User Management

- **Role-based Access**: User-specific data isolation
- **Admin Dashboard**: Full Django admin interface
- **Audit Trail**: Track all data uploads and modifications

## Technology Stack

- **Backend**: Django 4.2, Django REST Framework
- **Frontend**: HTML5, Bootstrap 5, Plotly.js
- **Database**: SQLite (development), PostgreSQL ready
- **Data Processing**: Pandas, NumPy, SciPy, Scikit-learn
- **Server**: Gunicorn, WhiteNoise
- **Task Queue**: Celery (optional)

## Project Structure

```
sonic_processor/
├── sonic_processor/           # Project settings
│   ├── settings.py           # Django configuration
│   ├── urls.py               # URL routing
│   ├── wsgi.py               # WSGI configuration
│   └── asgi.py               # ASGI configuration
├── logs/                      # Main app
│   ├── models.py             # Database models
│   ├── views.py              # View logic
│   ├── forms.py              # Form definitions
│   ├── api_views.py          # API endpoints
│   ├── serializers.py        # API serializers
│   ├── utils.py              # Processing utilities
│   ├── admin.py              # Admin configuration
│   ├── urls.py               # App URL routing
│   ├── api_urls.py           # API URL routing
│   └── management/
│       └── commands/
│           └── generate_sample_data.py  # Sample data generator
├── templates/                # HTML templates
│   ├── base.html            # Base template
│   ├── index.html           # Homepage
│   ├── dashboard.html       # User dashboard
│   ├── upload.html          # Upload page
│   ├── log_detail.html      # Log details
│   ├── visualize.html       # Visualization
│   ├── analysis_report.html # Report generation
│   └── quality_control.html # QC dashboard
├── static/                   # Static assets
│   ├── css/
│   └── js/
├── media/                    # User uploads
└── manage.py                # Django CLI
```

## Installation & Setup

### Prerequisites

- Python 3.8+
- pip or conda
- Git

### Step 1: Clone or Create Project

```bash
cd "c:\Users\abhay dwivedi\Desktop\parta_project"
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Database Setup

```bash
cd sonic_processor
python manage.py migrate
```

### Step 5: Create Superuser

```bash
python manage.py createsuperuser
# Follow the prompts to create admin user
```

### Step 6: Generate Sample Data (Optional)

```bash
python manage.py generate_sample_data
# Creates sample sonic logs for testing
# Default admin user: admin / admin123
```

### Step 7: Run Development Server

```bash
python manage.py runserver
```

Access the application at: **http://localhost:8000**

## Usage Guide

### 1. Admin Login

- URL: `http://localhost:8000/admin/`
- Manage users, logs, and system settings

### 2. Upload Sonic Log Data

- Navigate to "Upload Data"
- Select your CSV/Excel file
- Fill in well information
- System automatically processes and validates data

### 3. View Dashboard

- See all uploaded wells
- Quick access to processing tools
- Real-time data statistics

### 4. Visualize Data

- Interactive 2D velocity plots
- Acoustic impedance analysis
- Elastic property distributions
- Custom depth-based filtering

### 5. Quality Control

- Review data quality metrics
- Identify and analyze anomalies
- Get automated recommendations

### 6. Generate Reports

- Create custom interpretation reports
- Multiple report types
- Save findings and recommendations

### 7. API Access

- Base URL: `http://localhost:8000/api/`
- Example endpoints:
  - GET/POST `/api/sonic-logs/`
  - GET `/api/sonic-logs/{id}/data_points/`
  - GET `/api/sonic-logs/{id}/quality_report/`
  - GET `/api/sonic-logs/{id}/anomalies/`

## Data Format

### Expected CSV Column Names

```csv
Depth, VP, VS, Density
Depth, Compressional_Velocity, Shear_Velocity, RHOB
Depth, VCompression, VShear, Density
MD, VP, VS, Density
```

### Example Data Structure

```
Depth (m) | VP (m/s) | VS (m/s) | Density (g/cm³)
---------|----------|----------|----------------
1000     | 2500     | 1400     | 2.20
1010     | 2510     | 1410     | 2.21
1020     | 2530     | 1430     | 2.22
```

## API Examples

### Upload Data (Web Interface)

```
POST /upload/
Content-Type: multipart/form-data
- name: Well A Main Survey
- well_name: Well A
- well_location: Block 1
- file: sonic_data.csv
```

### Fetch Sonic Logs

```bash
curl -H "Authorization: Token YOUR_TOKEN" \
  http://localhost:8000/api/sonic-logs/
```

### Get Data Points

```bash
curl -H "Authorization: Token YOUR_TOKEN" \
  http://localhost:8000/api/sonic-logs/1/data_points/
```

### Get Quality Metrics

```bash
curl -H "Authorization: Token YOUR_TOKEN" \
  http://localhost:8000/api/sonic-logs/1/quality_report/
```

### Detect Anomalies

```bash
curl -H "Authorization: Token YOUR_TOKEN" \
  http://localhost:8000/api/sonic-logs/1/anomalies/
```

## Database Models

### SonicLogFile

- File metadata
- Processing status
- Well information
- Upload tracking

### SonicLogData

- Individual depth measurements
- Velocity properties
- Elastic parameters
- Quality flags

### QualityMetrics

- Data completeness
- Statistical summaries
- Trend consistency
- Anomaly counts

### InterpretationReport

- Custom analysis notes
- Report types
- Key findings
- Recommendations

### ProcessingJob

- Background task tracking
- Processing status
- Error handling
- Performance metrics

## Troubleshooting

### Common Issues

**Issue**: ModuleNotFoundError: No module named 'django'

```bash
pip install -r requirements.txt
```

**Issue**: Migration errors

```bash
python manage.py makemigrations
python manage.py migrate --run-syncdb
```

**Issue**: Static files not loading

```bash
python manage.py collectstatic --no-input
```

**Issue**: File upload fails

- Check file size (max 100MB)
- Verify file format (CSV/Excel/TXT/LAS)
- Check column names match expected format

## Performance Optimization

### For Production

1. Use PostgreSQL instead of SQLite
2. Configure Gunicorn with multiple workers
3. Set up Celery for async processing
4. Enable caching (Redis)
5. Configure CDN for static assets
6. Use SSL/HTTPS

### Database Indexing

The application includes indexes on:

- `sonic_log` (foreign key)
- `depth` (frequently queried)

## Scale Considerations

- Designed to handle 1000+ wells
- Supports datasets with 100k+ points per well
- Async processing for large file imports
- Pagination on all list views

## Security

- CSRF protection enabled
- SQL injection prevention via ORM
- XSS protection in templates
- Secure file upload validation
- User authentication required
- Role-based access control

## Development

### Running Tests

```bash
python manage.py test
```

### Code Style

Following PEP 8 and Django conventions

### Contributing

1. Create feature branch
2. Make changes
3. Run tests
4. Submit pull request

## Deployment

### Using Gunicorn

```bash
gunicorn sonic_processor.wsgi:application --bind 0.0.0.0:8000
```

### Using Docker (Future)

```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "sonic_processor.wsgi:application"]
```

## Documentation

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Plotly.js Documentation](https://plotly.com/javascript/)

## Support

For issues or questions:

1. Check the FAQ in the application
2. Review logs in media/logs/
3. Check Django debug toolbar (if DEBUG=True)
4. Review database migrations

## License

This project is provided as-is for educational and professional use.

## Changelog

### Version 1.0.0

- Initial release
- Core processing pipeline
- Interactive visualization
- Quality control system
- REST API
- Admin interface
- Sample data generator

---

**Project Status**: Production Ready  
**Last Updated**: 2024-2026  
**Version**: 1.0.0
