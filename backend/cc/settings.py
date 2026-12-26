import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEBUG = os.getenv("DEBUG", "0") == "1"
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("SECRET_KEY must be configured when DEBUG is disabled.")
    SECRET_KEY = "development-only-not-for-production"
ALLOWED_HOSTS = os.getenv(
    "ALLOWED_HOSTS",
    ",".join(filter(None, ["localhost", "127.0.0.1", os.getenv("RAILWAY_PUBLIC_DOMAIN")])),
).split(",")
if os.getenv("RAILWAY_ENVIRONMENT"):
    ALLOWED_HOSTS.append("healthcheck.railway.app")  # Host header of Railway's deploy health check
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes",
                  "rest_framework", "rest_framework.authtoken", "core"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware",
              "django.middleware.common.CommonMiddleware"]
ROOT_URLCONF = "cc.urls"
DB_NAME = os.getenv("DB_NAME") or os.getenv("PGDATABASE")
if DB_NAME:
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql",
        "NAME": DB_NAME,
        "USER": os.getenv("DB_USER") or os.getenv("PGUSER", ""),
        "PASSWORD": os.getenv("DB_PASSWORD") or os.getenv("PGPASSWORD", ""),
        "HOST": os.getenv("DB_HOST") or os.getenv("PGHOST", ""),
        "PORT": os.getenv("DB_PORT") or os.getenv("PGPORT", "5432")}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [{"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"}]
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"]}
USE_TZ = True
TIME_ZONE = "Africa/Accra"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
