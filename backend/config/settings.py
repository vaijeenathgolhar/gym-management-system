import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent.parent
SECRET_KEY=os.environ['DJANGO_SECRET_KEY']
DEBUG=os.getenv('DEBUG')=='1'
ALLOWED_HOSTS=os.getenv('ALLOWED_HOSTS','localhost,127.0.0.1').split(',')
INSTALLED_APPS=['django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','rest_framework','gym']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware']
ROOT_URLCONF='config.urls'
DATABASES={'default':{'ENGINE':'django.db.backends.postgresql','NAME':os.getenv('POSTGRES_DB','gym'),'USER':os.getenv('POSTGRES_USER','gym'),'PASSWORD':os.environ['POSTGRES_PASSWORD'],'HOST':os.getenv('POSTGRES_HOST','localhost'),'PORT':os.getenv('POSTGRES_PORT','5432')}}
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
USE_TZ=True
TIME_ZONE='Asia/Kolkata'
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SECURE=not DEBUG
CSRF_COOKIE_SECURE=not DEBUG
REST_FRAMEWORK={'DEFAULT_PERMISSION_CLASSES':['rest_framework.permissions.IsAuthenticated'],'DEFAULT_AUTHENTICATION_CLASSES':['rest_framework.authentication.SessionAuthentication']}
AUTH_PASSWORD_VALIDATORS=[{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator'},{'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'}]
EMAIL_HOST=os.getenv('EMAIL_HOST','')
EMAIL_PORT=int(os.getenv('EMAIL_PORT','587'))
EMAIL_HOST_USER=os.getenv('EMAIL_HOST_USER','')
EMAIL_HOST_PASSWORD=os.getenv('EMAIL_HOST_PASSWORD','')
EMAIL_USE_TLS=True
EMAIL_TIMEOUT=15
DEFAULT_FROM_EMAIL=os.getenv('DEFAULT_FROM_EMAIL','')

# Production defaults; TLS must terminate at a trusted ingress.
MIDDLEWARE.insert(1, 'gym.security.SecurityMiddleware')
SECURE_SSL_REDIRECT = not DEBUG and os.getenv('SECURE_SSL_REDIRECT','1') == '1'
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
MIDDLEWARE.append('django.middleware.clickjacking.XFrameOptionsMiddleware')
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 28800
DATA_UPLOAD_MAX_MEMORY_SIZE = 1048576
AUTH_PASSWORD_VALIDATORS += [{'NAME':'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'}, {'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'}]
REST_FRAMEWORK.update({'DEFAULT_THROTTLE_CLASSES':['rest_framework.throttling.UserRateThrottle'], 'DEFAULT_THROTTLE_RATES':{'user':'600/min'}})

WSGI_APPLICATION = 'config.wsgi.application'
if os.getenv('TRUST_TLS_PROXY') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [x.strip() for x in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if x.strip()]

REQUIRE_STAFF_MFA = os.getenv('REQUIRE_STAFF_MFA', '0' if DEBUG else '1') == '1'
if os.getenv('REDIS_URL'):
    CACHES = {'default': {'BACKEND':'django.core.cache.backends.redis.RedisCache','LOCATION':os.environ['REDIS_URL']}}
if not DEBUG:
    from django.core.exceptions import ImproperlyConfigured
    if not os.getenv('FIELD_ENCRYPTION_KEYS') or not os.getenv('REDIS_URL'):
        raise ImproperlyConfigured('Production requires FIELD_ENCRYPTION_KEYS and REDIS_URL')

if not DEBUG:
    if len(SECRET_KEY) < 50 or SECRET_KEY.startswith('replace-'):
        raise ImproperlyConfigured('Use a random production secret of at least 50 characters')
    if os.environ['POSTGRES_PASSWORD'].startswith('replace-'):
        raise ImproperlyConfigured('Replace the example database password')
    if '*' in ALLOWED_HOSTS:
        raise ImproperlyConfigured('Explicit production hosts required')
    if not REQUIRE_STAFF_MFA or not SECURE_SSL_REDIRECT:
        raise ImproperlyConfigured('Production requires staff MFA and HTTPS redirect')
    from cryptography.fernet import Fernet
    try:
        for key in os.environ['FIELD_ENCRYPTION_KEYS'].split(','):
            Fernet(key.strip())
    except (ValueError, TypeError) as exc:
        raise ImproperlyConfigured('Invalid field encryption key configuration') from exc

TRUST_GYM_PROXY = os.getenv('TRUST_GYM_PROXY') == '1'
