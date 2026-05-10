# Quick Render Deployment Checklist

## Before Deployment

- [ ] Push code to GitHub
- [ ] Update `settings.py` (already done ✓)
- [ ] Add `requirements.txt` with `dj-database-url` (already done ✓)
- [ ] Create `Procfile` (already done ✓)
- [ ] Create `build.sh` (already done ✓)
- [ ] Create `runtime.txt` (already done ✓)
- [ ] Generate a strong SECRET_KEY (see below)

## Generate SECRET_KEY

Run this in Python:

```python
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

## Render Deployment Steps

### 1. Create Web Service

- Go to https://render.com/dashboard
- New → Web Service
- Connect GitHub repo
- Choose branch (usually `main`)

### 2. Configure Service

- **Name**: sonic-log-processor
- **Root Directory**: sonic_processor (leave blank if root)
- **Environment**: Python 3
- **Build Command**: `pip install -r requirements.txt && bash build.sh`
- **Start Command**: `cd sonic_processor && gunicorn sonic_processor.wsgi:application --bind 0.0.0.0:$PORT --workers 3`

### 3. Environment Variables (Add these)

```
DEBUG=False
SECRET_KEY=<your-generated-key>
ALLOWED_HOSTS=your-service.onrender.com
USE_POSTGRES=True
DATABASE_URL=<get-from-postgres-service>
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
CORS_ALLOWED_ORIGINS=https://your-service.onrender.com
```

### 4. Create PostgreSQL Database (Recommended)

- New → PostgreSQL
- **Name**: sonic-log-db
- **PostgreSQL Version**: 15
- After creation, copy the `DATABASE_URL` to your web service

### 5. Deploy

- Click **Create Web Service**
- Monitor logs in Dashboard

### 6. Post-Deployment

After successful deployment:

```bash
# Via Render Shell (in dashboard):
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --no-input
```

## Monitoring

- **Logs**: Dashboard → Service → Logs tab
- **Metrics**: Dashboard → Service → Metrics tab
- **Errors**: Check logs for any 500 errors

## Common Issues

**"No module named 'decouple'"**
→ Run `pip install -r requirements.txt`

**Database connection failed**
→ Verify DATABASE_URL is set and PostgreSQL service is running

**Static files 404 errors**
→ Run `python manage.py collectstatic --no-input`

**CORS errors**
→ Update `CORS_ALLOWED_ORIGINS` with your domain

**DEBUG=True errors**
→ Ensure DEBUG=False in environment variables

## Useful Commands (via Render Shell)

```bash
# Check database
python manage.py dbshell

# List migrations
python manage.py showmigrations

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic --no-input

# Test production settings
python manage.py check --deploy
```

## Next Steps After Deployment

1. Create a superuser account
2. Upload your LAS files and data
3. Configure any external integrations
4. Test the API endpoints
5. Set up monitoring/alerts in Render dashboard

## Documentation Links

- [Render Deployment](https://render.com/docs)
- [Django Deployment](https://docs.djangoproject.com/en/4.2/howto/deployment/)
- [Gunicorn](https://docs.gunicorn.org/)
