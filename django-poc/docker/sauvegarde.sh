#!/bin/sh
set -eu
# Boucle de sauvegarde : une copie WAL-safe par jour, 14 fichiers conservés.
while true; do
  python manage.py sauvegarder_sqlite --dossier /backups --garder 14
  sleep 86400
done
