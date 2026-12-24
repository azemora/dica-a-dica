#!/usr/bin/env bash
# Build no Render (plano free). Migrações e cartas rodam no start, que já tem o banco.
set -o errexit
pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
