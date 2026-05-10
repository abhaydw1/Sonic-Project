# Quick Start Guide

Get up and running in 5 minutes!

## Prerequisites Check

- Python 3.8+ installed: `python --version`
- Git installed (if cloning)
- ~2GB free disk space

## 60-Second Setup

### 1. Create Virtual Environment

```bash
cd "c:\Users\abhay dwivedi\Desktop\parta_project"
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Setup Database

```bash
cd sonic_processor
python manage.py migrate
```

### 4. Create Admin Account

```bash
python manage.py createsuperuser
# Enter username (e.g., admin)
# Enter email (e.g., admin@test.com)
# Enter password
```

### 5. Generate Sample Data

```bash
python manage.py generate_sample_data
```

### 6. Run Server

```bash
python manage.py runserver
```

## Access the Application

- **Web Address**: http://localhost:8000
- **Admin Panel**: http://localhost:8000/admin
- **Default Login**: admin / admin123 (if sample data generated)

## First Steps

### 1. Login

- Visit http://localhost:8000/admin
- Enter credentials created in step 4

### 2. View Dashboard

- Click "Dashboard" in sidebar
- See 2 sample wells with processed data

### 3. Explore a Well

- Click "View" on any sample well
- See well details and data summary

### 4. Visualize Data

- Click "Visualize Data" button
- Interactive charts appear
- Try zooming and panning

### 5. Upload Your Data

#### Prepare Your File

Create or use your CSV with columns:

```
Depth, VP, VS, Density
1000, 2500, 1400, 2.20
1010, 2510, 1410, 2.21
```

#### Upload Steps

1. Click "Upload Data" in sidebar
2. Enter Well Name (e.g., "Well A")
3. Select your CSV file
4. Click "Upload & Process"
5. Wait for processing to complete
6. View results in dashboard

## Common Tasks

### View Quality Metrics

1. Go to Dashboard
2. Click "Quality Control" for a well
3. See data completeness percentage
4. Review any detected issues

### Generate Report

1. Select a well
2. Click "Analysis Report"
3. Fill in report details
4. Click "Create Report"

### Download Data via API

```bash
# Get all wells (JSON format)
curl http://localhost:8000/api/sonic-logs/

# Get specific well data
curl http://localhost:8000/api/sonic-logs/1/data_points/
```

### Stop Server

```bash
# Press Ctrl+C in terminal
# Server stops immediately
```

## Troubleshooting

| Problem           | Solution                                                         |
| ----------------- | ---------------------------------------------------------------- |
| Port 8000 in use  | Run: `python manage.py runserver 8001`                           |
| Database error    | Run: `python manage.py migrate --run-syncdb`                     |
| No CSS/icons      | Run: `python manage.py collectstatic --noinput`                  |
| File upload fails | Check file size <100MB and columns match: Depth, VP, VS          |
| Can't login       | Ensure you created superuser: `python manage.py createsuperuser` |

## File Format Examples

### CSV Format

```csv
Depth,VP,VS,Density
1000,2500,1400,2.20
1010,2510,1410,2.21
1020,2530,1430,2.22
```

### Alternative Column Names

The system accepts:

- Depth / MD / TVD
- VP / Compressional_Velocity / VCompression
- VS / Shear_Velocity / VShear
- Density / RHOB / Rho

## API Examples

### List Wells

```bash
curl http://localhost:8000/api/sonic-logs/
```

### Get Well Details

```bash
curl http://localhost:8000/api/sonic-logs/1/
```

### Get Quality Report

```bash
curl http://localhost:8000/api/sonic-logs/1/quality_report/
```

### Get Anomalies

```bash
curl http://localhost:8000/api/sonic-logs/1/anomalies/
```

## Next Steps

1. **Explore Features**: Try each menu option
2. **Upload Real Data**: Test with your own files
3. **Review Documentation**: See README.md for details
4. **Check API**: Visit /api/ for full API documentation
5. **Configure Settings**: Admin panel for customization

## Getting Help

- **Installation Issues**: See INSTALLATION.md
- **Feature Details**: See FEATURES.md
- **Full Documentation**: See README.md
- **Error Messages**: Check browser console (F12)

## Project Structure at Glance

```
project/
├── requirements.txt      # Dependencies
├── setup.py             # Setup script
├── README.md            # Full documentation
├── INSTALLATION.md      # Setup guide
├── FEATURES.md          # Feature list
├── QUICKSTART.md        # This file
└── sonic_processor/
    ├── manage.py        # Django management
    ├── db.sqlite3       # Database
    ├── sonic_processor/ # Settings
    ├── logs/            # Main app
    ├── templates/       # HTML pages
    └── static/          # CSS/JS
```

## System Teardown

To remove everything:

```bash
# Deactivate environment
deactivate

# Delete virtual environment
rmdir /s venv

# Database automatically deleted on project delete
```

## Performance Tips

- **First load**: May take 10-15 seconds
- **Large files**: 50MB files need 2-3 minutes processing
- **Charts**: Plotly renders 1000+ points smoothly
- **Multiple users**: Consider PostgreSQL for production

## Keyboard Shortcuts

| Shortcut          | Action          |
| ----------------- | --------------- |
| Ctrl+K            | Search          |
| Ctrl+B            | Back            |
| Ctrl+F            | Find on page    |
| F12               | Developer tools |
| Ctrl+Shift+Delete | Clear cache     |

## What's Included

✅ Full Django application
✅ Interactive web interface
✅ REST API
✅ 2 sample wells with real data
✅ Quality control system
✅ Interactive visualization
✅ Admin panel
✅ Report generation
✅ Static analysis tools
✅ Complete documentation

## Production Notes

For production deployment:

1. Change `DEBUG = False` in settings
2. Set strong `SECRET_KEY`
3. Use PostgreSQL instead of SQLite
4. Use Gunicorn + Nginx
5. Set up SSL/HTTPS
6. Configure email settings
7. Set `ALLOWED_HOSTS`

See README.md for production setup.

---

**You're ready to go! Enjoy exploring Sonic Log Processing Platform!** 🚀
