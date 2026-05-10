#!/bin/bash
set -e

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Running migrations..."
cd sonic_processor
python manage.py migrate

echo "Creating superuser..."
python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(username='abhay').exists():
    User.objects.create_superuser('abhay', 'abhay@example.com', 'AAaa123@')
    print('✓ Superuser created')
else:
    print('✓ Superuser already exists')
"

python manage.py collectstatic --no-input

cd ..
echo "Build completed successfully!"