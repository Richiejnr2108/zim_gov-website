#!/usr/bin/env bash
# Render build script
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
# Create/update the admin account from DJANGO_SUPERUSER_* environment variables
python manage.py ensure_superuser
