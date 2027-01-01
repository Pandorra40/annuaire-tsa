# Image minimale, processus non root, gunicorn.
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=0 \
    DJANGO_DATA_DIR=/data \
    DJANGO_DB_PATH=/data/annuaire.sqlite3

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home /app --shell /usr/sbin/nologin app \
    && mkdir -p /app /data /backups /tmp \
    && chown -R app:app /app /data /backups

WORKDIR /app

COPY requirements.lock /app/requirements.lock
RUN pip install --no-cache-dir --require-hashes -r /app/requirements.lock

COPY --chown=app:app . /app
COPY --chown=app:app docker/entrypoint.sh /entrypoint.sh
COPY --chown=app:app docker/sauvegarde.sh /app/docker/sauvegarde.sh
RUN chmod 755 /entrypoint.sh /app/docker/sauvegarde.sh \
    && DJANGO_SECRET_KEY=collectstatic-only \
       DJANGO_ALLOWED_HOSTS=localhost \
       DJANGO_ADMIN_PATH=gestion-interne \
       DJANGO_ADMIN_ALLOWED_CIDRS=127.0.0.1/32 \
       DJANGO_EMAIL_HOST_USER=build@example.invalid \
       python manage.py collectstatic --noinput \
    && chown -R app:app /app/staticfiles

USER app
EXPOSE 8000
VOLUME ["/data", "/backups"]

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--timeout", "30", "--access-logfile", "-", "--access-logformat", "%(h)s %(m)s %(U)s %(s)s %(b)s", "--error-logfile", "-"]
