"""Réglages du POC Django — Annuaire TSA.

DEBUG est désactivé par défaut. Les secrets viennent uniquement de l'environnement.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name)
    if raw == "":
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def _env_list(name: str, default: str = "") -> list[str]:
    raw = _env(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


DEBUG = _env_bool("DJANGO_DEBUG", False)

SECRET_KEY = _env("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "django-poc-dev-only-not-for-production"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY est obligatoire lorsque DEBUG est désactivé.")

ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG else "")
if not ALLOWED_HOSTS:
    raise RuntimeError("DJANGO_ALLOWED_HOSTS est obligatoire (liste stricte, sans joker).")
if "*" in ALLOWED_HOSTS:
    raise RuntimeError("DJANGO_ALLOWED_HOSTS ne doit pas contenir de joker.")

CSRF_TRUSTED_ORIGINS = _env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

ADMIN_PATH = _env("DJANGO_ADMIN_PATH", "gestion-interne").strip("/")
if not ADMIN_PATH or ADMIN_PATH == "admin":
    # En production on refuse le chemin par défaut, trop scanné.
    if not DEBUG:
        raise RuntimeError("DJANGO_ADMIN_PATH doit être un chemin non standard (pas « admin »).")
    ADMIN_PATH = ADMIN_PATH or "gestion-interne"

ADMIN_ALLOWED_CIDRS = _env_list("DJANGO_ADMIN_ALLOWED_CIDRS")
# Figé au chargement : le runner de tests Django passe ensuite DEBUG à False.
ADMIN_RESEAU_OBLIGATOIRE = not DEBUG
if ADMIN_RESEAU_OBLIGATOIRE and not ADMIN_ALLOWED_CIDRS:
    raise RuntimeError(
        "DJANGO_ADMIN_ALLOWED_CIDRS est obligatoire hors DEBUG. "
        "Indiquer les IP NetBird des postes d'administration, pas toute la plage 100.64.0.0/10."
    )

TRUSTED_PROXY_CIDRS = _env_list("DJANGO_TRUSTED_PROXY_CIDRS")
BEHIND_PROXY = _env_bool("DJANGO_BEHIND_PROXY", False)
if not DEBUG and BEHIND_PROXY and not TRUSTED_PROXY_CIDRS:
    raise RuntimeError(
        "DJANGO_TRUSTED_PROXY_CIDRS est obligatoire si DJANGO_BEHIND_PROXY=1 hors DEBUG "
        "(IP NetBird du VPS qui porte NPMplus)."
    )

ADMIN_2FA_OBLIGATOIRE = _env_bool("DJANGO_ADMIN_2FA", not DEBUG)
ANTI_SPAM_AGE_MIN = int(_env("DJANGO_ANTI_SPAM_AGE_MIN", "3") or "3")

PUBLIC_BASE_URL = _env("DJANGO_PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")

DATA_DIR = Path(_env("DJANGO_DATA_DIR", str(BASE_DIR / "data")))
DB_PATH = Path(_env("DJANGO_DB_PATH", str(DATA_DIR / "annuaire.sqlite3")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
(DATA_DIR / "media").mkdir(parents=True, exist_ok=True)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "annuaire.apps.AnnuaireConfig",
]

MIDDLEWARE = [
    "config.middleware.TrustedProxyHeadersMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "config.middleware.SecurityHeadersMiddleware",
    "config.middleware.AdminNetworkMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "config.middleware.AdminLoginRateLimitMiddleware",
    "config.middleware.AdminTOTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.MaintenanceMiddleware",
    "config.middleware.StripTrailingSlashMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "annuaire.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DB_PATH,
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
            "init_command": (
                "PRAGMA journal_mode=WAL;"
                "PRAGMA synchronous=NORMAL;"
                "PRAGMA foreign_keys=ON;"
                "PRAGMA busy_timeout=20000;"
            ),
        },
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = []
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = DATA_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

APPEND_SLASH = False

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
SESSION_COOKIE_AGE = 7200
SESSION_SAVE_EVERY_REQUEST = False
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Strict"
CSRF_FAILURE_VIEW = "django.views.csrf.csrf_failure"

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

if BEHIND_PROXY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    USE_X_FORWARDED_HOST = True

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = _env_bool("DJANGO_SSL_REDIRECT", False)
else:
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
    SECURE_SSL_REDIRECT = False

_hsts_defaut = "0" if DEBUG else "31536000"
SECURE_HSTS_SECONDS = int(_env("DJANGO_HSTS_SECONDS", _hsts_defaut) or "0")
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_SECONDS > 0
SECURE_HSTS_PRELOAD = False

EMAIL_BACKEND = _env(
    "DJANGO_EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend" if DEBUG else "django.core.mail.backends.smtp.EmailBackend",
)
if not DEBUG and EMAIL_BACKEND.endswith("console.EmailBackend"):
    raise RuntimeError("Le backend e-mail console est interdit hors DEBUG : les messages iraient dans les journaux.")
EMAIL_HOST = _env("DJANGO_EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(_env("DJANGO_EMAIL_PORT", "587") or "587")
EMAIL_HOST_USER = _env("DJANGO_EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = _env("DJANGO_EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = _env_bool("DJANGO_EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = _env("DJANGO_DEFAULT_FROM_EMAIL", "Annuaire TSA <annuaire.tsa@gmail.com>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

LOGIN_URL = f"/{ADMIN_PATH}/login/"

# Journalisation sobre : pas de données de formulaire.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
