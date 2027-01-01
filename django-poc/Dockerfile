# Image minimale, processus non root, gunicorn.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=0 \
    DJANGO_DATA_DIR=/data \
    DJANGO_DB_PATH=/data/annuaire.sqlite3

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home /app --shell /usr/sbin/nologin app \
    && mkdir -p /app /data /tmp \
    && chown -R app:app /app /data

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY --chown=app:app . /app
COPY --chown=app:app docker/entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh \
    && DJANGO_SECRET_KEY=collectstatic-only \
       DJANGO_ALLOWED_HOSTS=localhost \
       DJANGO_ADMIN_PATH=gestion-interne \
       DJANGO_ADMIN_ALLOWED_CIDRS=127.0.0.1/32 \
       python manage.py collectstatic --noinput \
    && chown -R app:app /app/staticfiles

USER app
EXPOSE 8000
VOLUME ["/data"]

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--timeout", "30", "--access-logfile", "-", "--error-logfile", "-"]
