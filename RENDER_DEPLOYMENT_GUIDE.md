# Render Deployment Guide for Sonic Log Processor

## Prerequisites

- GitHub account with your repository pushed
- Render account (https://render.com)
- Environment variables ready

## Step 1: Prepare Your Repository

### 1.1 Update .gitignore

Ensure your `.gitignore` includes:

```
venv/
venv_new/
*.sqlite3
*.pyc
__pycache__/
.env
.env.local
staticfiles/
*.log
.DS_Store
db.sqlite3
```

### 1.2 Add Runtime Configuration

Create `runtime.txt` in the root directory:

```
python-3.11.8
```

### 1.3 Create Procfile

Create `Procfile` in the root directory:

```
web: cd sonic_processor && gunicorn sonic_processor.wsgi:application --bind 0.0.0.0:$PORT --workers 3
```

### 1.4 Create Build Script

Create `build.sh` in the root directory:

```bash
#!/bin/bash
set -e

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Running migrations..."
cd sonic_processor
python manage.py migrate
python manage.py collectstatic --no-input

cd ..
```

Make it executable:

```bash
chmod +x build.sh
```

## Step 2: Update Django Settings

Update `sonic_processor/sonic_processor/settings.py` with production configuration:

1. **Import decouple for environment variables** (already in requirements)
2. **Update DEBUG and SECRET_KEY**:

   ```python
   from decouple import config, Csv

   DEBUG = config('DEBUG', default=False, cast=bool)
   SECRET_KEY = config('SECRET_KEY', default='change-me-in-production')
   ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())
   ```

3. **Update Database Configuration**:

   ```python
   import dj_database_url

   if config('USE_POSTGRES', default=False, cast=bool):
       DATABASES = {
           'default': dj_database_url.config(
               default=config('DATABASE_URL'),
               conn_max_age=600,
               conn_health_checks=True,
           )
       }
   else:
       DATABASES = {
           'default': {
               'ENGINE': 'django.db.backends.sqlite3',
               'NAME': BASE_DIR / 'db.sqlite3',
           }
       }
   ```

4. **Update CORS settings**:

   ```python
   CORS_ALLOWED_ORIGINS = config(
       'CORS_ALLOWED_ORIGINS',
       default='http://localhost:3000,http://localhost:8000',
       cast=Csv()
   )
   ```

5. **Add Security Settings**:
   ```python
   SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=False, cast=bool)
   SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=False, cast=bool)
   CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=False, cast=bool)
   SECURE_BROWSER_XSS_FILTER = True
   SECURE_CONTENT_SECURITY_POLICY = {
       "default-src": ("'self'",),
   }
   ```

## Step 3: Update requirements.txt

Add missing dependencies for Render deployment:

```
dj-database-url==2.1.0
```

Your requirements.txt should already have `gunicorn` and `whitenoise`.

## Step 4: Deploy on Render

### 4.1 Create a New Web Service

1. Go to https://dashboard.render.com
2. Click **New +** > **Web Service**
3. Connect your GitHub repository
4. Choose the repository where your code is stored

### 4.2 Configure the Service

**Basic Settings:**

- **Name**: `sonic-log-processor` (or your preferred name)
- **Environment**: `Python 3`
- **Region**: Choose closest to your users
- **Branch**: `main` (or your deployment branch)

**Build & Deploy:**

- **Build Command**: `pip install -r requirements.txt && bash build.sh`
- **Start Command**: `cd sonic_processor && gunicorn sonic_processor.wsgi:application --bind 0.0.0.0:$PORT --workers 3`

**Environment Variables:**
Click **Add Environment Variable** and add these:

```
DEBUG=False
SECRET_KEY=your-secure-random-string-here
ALLOWED_HOSTS=your-domain.onrender.com,www.your-domain.onrender.com
USE_POSTGRES=True
DATABASE_URL=<Render will provide this automatically if using Render Postgres>
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
CORS_ALLOWED_ORIGINS=https://your-domain.onrender.com,https://www.your-domain.onrender.com
```

### 4.3 Add PostgreSQL Database (Optional but Recommended)

1. In Render dashboard, click **New +** > **PostgreSQL**
2. Configure the database:
   - **Name**: `sonic-log-db` (or preferred name)
   - **PostgreSQL Version**: 15
   - **Region**: Same as your web service
   - **Pricing Plan**: Choose based on your needs

3. After creation, Render will provide a `DATABASE_URL` - copy it
4. Add to your web service's environment variables

### 4.4 Link Database to Web Service

1. In your web service settings, scroll to **Environment**
2. The `DATABASE_URL` will be automatically available if using Render Postgres
3. Set `USE_POSTGRES=True`

## Step 5: Deploy

1. Click **Deploy** button
2. Monitor the deployment logs
3. Once successful, your app will be live at `https://your-service-name.onrender.com`

## Step 6: Post-Deployment

### Run Migrations

After first deployment:

```bash
# Access your service's shell via Render dashboard
python manage.py migrate
python manage.py createsuperuser
```

Or use Render's built-in shell to run these commands.

### Collect Static Files

```bash
python manage.py collectstatic --no-input
```

## Troubleshooting

### Common Issues:

**1. "ModuleNotFoundError" errors:**

- Ensure all imports in settings.py and models.py are available
- Check requirements.txt has all dependencies

**2. Database connection errors:**

- Verify DATABASE_URL is correctly set
- Check PostgreSQL service is running
- Ensure `dj-database-url` is in requirements.txt

**3. Static files not loading:**

- Verify `STATIC_ROOT` and `STATICFILES_STORAGE` settings
- Run `collectstatic` after deployment

**4. CORS errors:**

- Update `CORS_ALLOWED_ORIGINS` with your actual domain
- Check both www and non-www versions

**5. DEBUG=True in production:**

- Never leave DEBUG=True in production
- Always set DEBUG=False via environment variable

## Environment Variables Summary

| Variable              | Purpose                                 | Example                           |
| --------------------- | --------------------------------------- | --------------------------------- |
| DEBUG                 | Enable/disable debug mode               | False                             |
| SECRET_KEY            | Django secret key                       | your-long-random-string           |
| ALLOWED_HOSTS         | Allowed host domains                    | your-domain.onrender.com          |
| DATABASE_URL          | PostgreSQL connection string            | postgres://user:pass@host:5432/db |
| USE_POSTGRES          | Use PostgreSQL (True) or SQLite (False) | True                              |
| SECURE_SSL_REDIRECT   | Force HTTPS                             | True                              |
| SESSION_COOKIE_SECURE | Secure session cookies                  | True                              |
| CSRF_COOKIE_SECURE    | Secure CSRF cookies                     | True                              |
| CORS_ALLOWED_ORIGINS  | Allowed CORS origins                    | https://your-domain.onrender.com  |

## Monitoring & Maintenance

1. **View Logs**: Dashboard > Web Service > Logs
2. **Metrics**: Dashboard > Web Service > Metrics
3. **Scale**: Dashboard > Web Service > Pricing Plan
4. **Custom Domain**: Dashboard > Web Service > Custom Domain
5. **Auto-deploy**: Enabled by default on git push

## Additional Resources

- [Render Docs](https://render.com/docs)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/)
- [Gunicorn Configuration](https://docs.gunicorn.org/)
