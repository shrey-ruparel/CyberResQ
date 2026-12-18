#!/usr/bin/env bash
# Render build step: install, collect static files, migrate, seed starter content.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py setup_data
