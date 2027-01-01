#!/bin/sh
set -eu

mkdir -p /data/media

python manage.py migrate --noinput
python manage.py createcachetable
python manage.py reconstruire_fts

exec "$@"
