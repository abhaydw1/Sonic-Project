#!/bin/bash
set -e

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Running migrations..."
cd sonic_processor
python manage.py migrate
python manage.py collectstatic --no-input

cd ..
echo "Build completed successfully!"
