# Installation Guide - Sonic Log Processing Platform

## System Requirements

- **Python**: 3.8 or higher
- **Operating Systems**: Windows, macOS, Linux
- **RAM**: Minimum 2GB (4GB recommended)
- **Disk Space**: Minimum 500MB for application, plus space for data files
- **Browser**: Modern browser (Chrome, Firefox, Safari, Edge)

## Installation Steps

### Step 1: Navigate to Project Directory

```bash
cd "c:\Users\abhay dwivedi\Desktop\parta_project"
```

### Step 2: Create Python Virtual Environment

A virtual environment keeps project dependencies isolated from your system Python.

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

After activation, your command prompt should show `(venv)` prefix.

### Step 3: Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs all required packages including:

- Django web framework
- Django REST Framework
- Data processing libraries (pandas, numpy, scipy)
- Visualization (plotly, matplotlib)
- Database drivers
- Task queue (celery)

**Installation time**: ~5-10 minutes depending on internet speed.

### Step 5: Navigate to Project Folder

```bash
cd sonic_processor
```

### Step 6: Initialize Database

```bash
python manage.py migrate
```

This creates the SQLite database and tables.

### Step 7: Create Admin User

```bash
python manage.py createsuperuser
```

You'll be prompted for:

- **Username**: (e.g., `admin`)
- **Email**: (e.g., `admin@example.com`)
- **Password**: (choose a strong password)

Example:

```
Username: admin
Email: admin@sonicprocessor.local
Password: ****
Password (again): ****
Superuser created successfully.
```

### Step 8: Generate Sample Data (Optional but Recommended)

```bash
python manage.py generate_sample_data
```

This creates:

- Two sample sonic wells with synthetic data
- 300+ data points per well
- Complete elastic property calculations
- Quality metrics

This is useful for testing and learning the platform.

### Step 9: Collect Static Files

```bash
python manage.py collectstatic --noinput
```

This gathers CSS, JavaScript, and image files for serving.

### Step 10: Run Development Server

```bash
python manage.py runserver
```

You should see output:

```
Starting development server at http://127.0.0.1:8000/
```

## Accessing the Application

### Web Interface

1. **Homepage**: http://localhost:8000/
2. **Admin Panel**: http://localhost:8000/admin/
3. **Dashboard**: http://localhost:8000/dashboard/ (after login)
4. **API Root**: http://localhost:8000/api/

### Default Credentials (if sample data generated)

- **Username**: `admin`
- **Password**: `admin123`

### Logging In

1. Click "Login" on the homepage or visit `/admin/`
2. Enter username and password
3. Click "Sign In"
4. You'll be redirected to the admin panel

## Verification Checklist

After installation, verify everything works:

- [ ] Server starts without errors
- [ ] Can access http://localhost:8000/
- [ ] Can login with admin credentials
- [ ] Dashboard shows "2 Total Wells" if sample data generated
- [ ] Can view sample well details
- [ ] Can visualize data (charts load correctly)
- [ ] Static files load (CSS styling applies, icons show)
- [ ] API is accessible at /api/sonic-logs/

## Testing the Installation

### Upload Test Data

1. Create a CSV file named `test_data.csv`:

```csv
Depth,VP,VS,Density
1000,2500,1400,2.20
1010,2510,1410,2.21
1020,2530,1430,2.22
1030,2550,1450,2.23
1040,2570,1470,2.24
```

2. Login to admin panel
3. Go to "Upload Data"
4. Fill in well information
5. Upload the CSV file
6. Click "Upload & Process"
7. Navigate to the well and view visualizations

### API Test

```bash
# Get list of sonic logs (add Authorization header if needed)
curl http://localhost:8000/api/sonic-logs/

# Get specific well data
curl http://localhost:8000/api/sonic-logs/1/

# Get data points for a well
curl http://localhost:8000/api/sonic-logs/1/data_points/
```

## Troubleshooting

### Common Issues & Solutions

#### Issue: Port 8000 Already in Use

**Solution**: Run server on different port

```bash
python manage.py runserver 8001
# Or specify IP and port
python manage.py runserver 127.0.0.1:8000
```

#### Issue: "ModuleNotFoundError: No module named 'django'"

**Solution**: Activate virtual environment and reinstall dependencies

```bash
# Activate venv first
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux

# Reinstall
pip install -r requirements.txt
```

#### Issue: Database Locked Error

**Solution**: Delete and recreate database

```bash
# Remove old database
rm db.sqlite3

# Recreate
python manage.py migrate
python manage.py createsuperuser
```

#### Issue: Static Files Not Loading (No CSS/Icons)

**Solution**: Collect static files

```bash
python manage.py collectstatic --noinput
```

#### Issue: Permission Denied on Linux/macOS

**Solution**: Make Python files executable

```bash
chmod +x manage.py
```

#### Issue: Import Errors with numpy/scipy

**Solution**: Install build tools and reinstall

```bash
# Windows: Different issue - check Python version (3.8+)
python --version

# Linux
apt-get install build-essential python3-dev
pip install --upgrade numpy scipy

# macOS
brew install python@3.9
```

#### Issue: CSV Upload Fails

**Checklist:**

- File size < 100MB
- Format is CSV or Excel
- Columns named: Depth, VP, VS, Density (or similar)
- No special characters in values
- Depth values in increasing order

#### Issue: Visualization Charts Not Appearing

**Solution:**

- Check browser console for JavaScript errors (F12)
- Ensure Plotly.js loaded: Check Network tab in DevTools
- Clear browser cache (Ctrl+Shift+Delete)
- Try different browser

### Getting Help

If issues persist:

1. **Check logs**: Look in console output for error messages
2. **Verify Python version**: `python --version` (should be 3.8+)
3. **Check installed packages**: `pip list | grep -E "Django|djangorestframework|pandas"`
4. **Try in fresh venv**: Create new virtual environment and reinstall

## Environment Setup for Production

### Using Environment Variables

Create `.env` file:

```env
DEBUG=False
SECRET_KEY=your-very-secure-random-key-here
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DATABASE_URL=postgresql://user:password@db:5432/sonic_processor
```

Load in settings.py using `python-decouple`:

```bash
pip install python-decouple
```

### Setting Up PostgreSQL

```bash
# Install PostgreSQL
# macOS: brew install postgresql
# Ubuntu: apt-get install postgresql-client
# Windows: Download from postgresql.org

# Create database
createdb sonic_processor

# Update DATABASE_URL
# DATABASE_URL=postgresql://postgres:password@localhost/sonic_processor

# Run migrations
python manage.py migrate
```

### Production Deployment

```bash
# Install production server
pip install gunicorn

# Collect static files
python manage.py collectstatic

# Run with gunicorn
gunicorn sonic_processor.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

## Next Steps

1. **Explore the Interface**: Spend time navigating the application
2. **Upload Real Data**: Test with your own sonic log files
3. **Create Reports**: Generate interpretation reports
4. **Check Documentation**: Review README.md for features
5. **API Testing**: Explore REST API endpoints

## Uninstallation

To remove the application:

```bash
# Deactivate virtual environment
deactivate

# Remove virtual environment
rm -rf venv  # macOS/Linux
rmdir /s venv  # Windows

# Keep the project directory or delete it
rm -rf sonic_processor
```

## Support Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Plotly Documentation](https://plotly.com/python/)
- [Pandas Documentation](https://pandas.pydata.org/)

## Quick Reference Commands

```bash
# Activate virtual environment
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Deactivate virtual environment
deactivate

# Run development server
python manage.py runserver

# Create database migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Generate sample data
python manage.py generate_sample_data

# Collect static files
python manage.py collectstatic

# Run tests
python manage.py test

# Django shell
python manage.py shell

# Export data
python manage.py dumpdata > data.json

# Import data
python manage.py loaddata data.json
```

---

**Installation Complete!** You're ready to start using the Sonic Log Processing Platform.
