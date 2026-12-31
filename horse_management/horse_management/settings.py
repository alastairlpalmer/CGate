"""
Django settings for horse_management project.
"""

import os
import sys
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

import environ
from celery.schedules import crontab

from .database_url import database_url_for

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Initialize environment variables
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ['localhost', '127.0.0.1']),
)

# Read .env file if it exists
env_file = BASE_DIR / '.env'
if env_file.exists():
    environ.Env.read_env(str(env_file))

# SECURITY WARNING: keep the secret key used in production secret!
# No default — the app will refuse to start without a real SECRET_KEY.
SECRET_KEY = env('SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env('DEBUG', default=False)
# Hard-off on Vercel regardless of env: DEBUG=True serves static files through
# Django, renders full tracebacks, and accumulates query logs in memory.
if os.environ.get('VERCEL'):
    DEBUG = False

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1', '.vercel.app'])
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[
    'http://localhost:8000',
    'https://*.vercel.app',
    'https://c-gate-ten.vercel.app',
])

# Auto-add Vercel deployment URLs
VERCEL_URL = os.environ.get('VERCEL_URL')
if VERCEL_URL:
    if VERCEL_URL not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(VERCEL_URL)
    CSRF_TRUSTED_ORIGINS.append(f'https://{VERCEL_URL}')

VERCEL_PRODUCTION_URL = os.environ.get('VERCEL_PROJECT_PRODUCTION_URL')
if VERCEL_PRODUCTION_URL:
    if VERCEL_PRODUCTION_URL not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(VERCEL_PRODUCTION_URL)
    CSRF_TRUSTED_ORIGINS.append(f'https://{VERCEL_PRODUCTION_URL}')

# When running on Vercel, always allow any *.vercel.app hostname so branch
# preview deployments work (their auto-generated URLs are not in the env's
# ALLOWED_HOSTS list and VERCEL_URL doesn't always match the browser URL).
if os.environ.get('VERCEL'):
    if '.vercel.app' not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append('.vercel.app')
    if 'https://*.vercel.app' not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append('https://*.vercel.app')

# Auto-add Railway deployment URLs (RAILWAY_* vars are injected by Railway)
RAILWAY_PUBLIC_DOMAIN = os.environ.get('RAILWAY_PUBLIC_DOMAIN')
if RAILWAY_PUBLIC_DOMAIN:
    if RAILWAY_PUBLIC_DOMAIN not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(RAILWAY_PUBLIC_DOMAIN)
    CSRF_TRUSTED_ORIGINS.append(f'https://{RAILWAY_PUBLIC_DOMAIN}')

# Railway's deployment healthcheck sends Host: healthcheck.railway.app
if os.environ.get('RAILWAY_ENVIRONMENT'):
    if 'healthcheck.railway.app' not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append('healthcheck.railway.app')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    # For FORM_RENDERER below: the built-in widget templates.
    'django.forms',

    # Third party
    'django_htmx',
    'crispy_forms',
    'crispy_tailwind',
    'axes',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_static',
    'simple_history',

    # Local apps
    'core.apps.CoreConfig',
    'invoicing.apps.InvoicingConfig',
    'health.apps.HealthConfig',
    'billing.apps.BillingConfig',
    'cvet.apps.CvetConfig',
    'training.apps.TrainingConfig',
    # Racing yards: racing colours, then door tags (docs/DOOR_TAGS_PLAN.md).
    'racing.apps.RacingConfig',
    'staff.apps.StaffConfig',
    'pedigree.apps.PedigreeConfig',
    'notifications.apps.NotificationsConfig',
    'xero_integration.apps.XeroIntegrationConfig',
    'marketing.apps.MarketingConfig',
    'owner_updates.apps.OwnerUpdatesConfig',
    # The yards one platform serves (multi-tenancy, docs/MULTI_TENANCY_PLAN.md).
    'organisations.apps.OrganisationsConfig',
    # Photos and notes from Telegram (docs/MESSAGING_CAPTURE_PLAN.md).
    'messaging.apps.MessagingConfig',
    # Online payments: a link for each invoice, paid with Stripe Connect
    # (docs/payments/PAYMENT_PORTAL_PLAN.md).
    'payments.apps.PaymentsConfig',
]

# The yard manager (organisations/managers.py): what a query on yard data
# does when there is no current organisation. 'warn' (wave 0): not filtered,
# and each place in the code is logged once ('organisations.scope').
# 'strict' (wave 3): refused. 'quiet': as 'warn', with no log. The default
# is 'quiet' on a developer's computer (DEBUG): each manage.py command would
# log every form that builds a yard list at import.
ORGANISATION_SCOPE = env.str('ORGANISATION_SCOPE', default='quiet' if DEBUG else 'warn')
if ORGANISATION_SCOPE not in ('warn', 'quiet', 'strict'):
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured(
        f"ORGANISATION_SCOPE must be warn, quiet or strict, not {ORGANISATION_SCOPE!r}"
    )

# Postgres row-level security under the yard manager (organisations/rls.py):
# a policy on each yard table, and the yard set in front of each statement.
# Off in production until wave 3, which gives the app a database user that
# cannot bypass it. CI runs the Postgres tests with it on (test_settings_pg).
ORGANISATION_RLS = env.bool('ORGANISATION_RLS', default=False)

# Only add celery apps when not on Vercel (no worker process there)
if not os.environ.get('VERCEL'):
    INSTALLED_APPS += [
        'django_celery_beat',
        'django_celery_results',
    ]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # First, so an oversized body is refused before anything reads it.
    'core.middleware.RequestSizeLimitMiddleware',
    'core.middleware.PermissionsPolicyMiddleware',
    # X-Robots-Tag: only the public pages on SITE_URL's host may be in
    # search results. Near the top, so it sees every answer, even one that
    # a later middleware gives (a sign-in redirect, a static file).
    'marketing.middleware.SearchIndexMiddleware',
    # Compress responses: the map pages carry field geometry as JSON and
    # gzip cuts them to a fifth. Django masks the CSRF token per request,
    # which is what makes compressing pages with forms safe (BREACH).
    'django.middleware.gzip.GZipMiddleware',
    # On staging only: a "Staging" band at the top of each page
    # (core/staging.py). After GZip in this list, so it reads the page
    # before it is compressed.
    'core.staging.BandMiddleware',
    # The pop-up's refresh gets only the parts it swaps (X-Main-Only: 1).
    # After GZip in this list, so it runs on the page before it is compressed.
    'core.middleware.MainOnlyMiddleware',
    'core.middleware.ServerTimingMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    # Django's, except that a background poll does not count as activity.
    'core.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # Caps a session at SESSION_ABSOLUTE_AGE from sign-in (see below).
    'core.middleware.AbsoluteSessionLifetimeMiddleware',
    # Two-step sign-in. OTPMiddleware records whether this session has
    # passed a code; MFAMiddleware holds the user at the code page until it
    # has (core.mfa).
    'django_otp.middleware.OTPMiddleware',
    'core.middleware.MFAMiddleware',
    # Makes the request's yard current (organisations.context). After
    # MFAMiddleware: the yard comes from the signed-in person (wave 2).
    'organisations.middleware.CurrentOrganisationMiddleware',
    # A request that may change data gives the Dashboard's kept list a
    # new version (core/dashboard/kept.py). After the yard is current.
    'core.middleware.DashboardChangeMiddleware',
    # Keeps a farrier's login on the farrier page (core.permissions
    # .is_provider_only). After MFAMiddleware: the code page comes first.
    'core.middleware.ProviderPortalMiddleware',
    # Keeps a practice login (the Vet role) on C-vet. After MFAMiddleware.
    'cvet.middleware.VetPortalMiddleware',
    # Records the signed-in user on every history row (core/audit.py).
    'simple_history.middleware.HistoryRequestMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
    # An htmx request that is sent to the sign-in page loads that page in
    # full; before, it left an empty screen. After HtmxMiddleware.
    'core.middleware.SignInRedirectMiddleware',
    # A page with a form, asked for by the pop-up sheet, is put in the
    # sheet; its save closes the sheet. Inside SignInRedirectMiddleware.
    'core.middleware.PopupPageMiddleware',
    # Tells an open page which version the server runs (X-App-Version).
    'core.middleware.AppVersionMiddleware',
    # A tap gets the page without its frame (base.html, slim_page). This
    # keeps a browser from showing that short page for a page load.
    'core.middleware.SlimPageCacheMiddleware',
    # Content-Security-Policy. Report-only for now (see CSP settings below),
    # so it adds a header and never blocks a response.
    'csp.middleware.CSPMiddleware',
    # django-axes must be LAST: it wraps the response to record the outcome
    # of a sign-in attempt, so every other middleware has to have run first.
    'axes.middleware.AxesMiddleware',
]

ROOT_URLCONF = 'horse_management.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.permissions.feature_access_context',
                'organisations.context_processors.yards',
                'core.analytics.template_context',
                'core.context_processors.location_maps',
                'core.context_processors.barns',
                'core.context_processors.training',
                'racing.access.context',
                'core.context_processors.owner_updates',
                'core.context_processors.google_sign_in',
                'core.context_processors.apple_sign_in',
                'core.context_processors.page_frame',
                'core.context_processors.native_app',
                'core.user_photos.context',
                'marketing.context_processors.marketing',
            ],
            'loaders': [
                ('django.template.loaders.cached.Loader', [
                    'django.template.loaders.filesystem.Loader',
                    'django.template.loaders.app_directories.Loader',
                ]),
            ] if not DEBUG else [
                'django.template.loaders.filesystem.Loader',
                'django.template.loaders.app_directories.Loader',
            ],
        },
    },
]

# Widget templates come from TEMPLATES, so templates/django/forms/ can
# override one (the blank select option, UX plan F1).
FORM_RENDERER = 'django.forms.renderers.TemplatesSetting'

WSGI_APPLICATION = 'horse_management.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases
# MIGRATE_DATABASE_URL: the table owner, for ``migrate`` only (wave 3,
# horse_management/database_url.py). Not set: ``migrate`` uses DATABASE_URL.
DATABASE_URL = database_url_for(
    sys.argv,
    env('DATABASE_URL', default=None),
    env('MIGRATE_DATABASE_URL', default=''),
)

if DATABASE_URL:
    DATABASES = {
        'default': environ.Env.db_url_config(DATABASE_URL)
    }
    # Persistent connections are safe on always-on hosts (Railway) and save a
    # TLS handshake per request. On serverless (Vercel) they must be 0 —
    # connections can't be reused across invocations and would leak through
    # the Supabase pooler.
    CONN_MAX_AGE = env.int('CONN_MAX_AGE', default=600)
    if os.environ.get('VERCEL'):
        CONN_MAX_AGE = 0
    DATABASES['default']['CONN_MAX_AGE'] = CONN_MAX_AGE
    DATABASES['default']['CONN_HEALTH_CHECKS'] = True
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True  # Required for Supabase pooler (pgbouncer transaction mode)
    # Encrypt the connection to the database. Supabase accepts TLS on the
    # pooler and directly. 'require' encrypts but does not check the
    # certificate; set DATABASE_SSLMODE=verify-full (with the provider's
    # root certificate in PGSSLROOTCERT) for that as well. A local database
    # (localhost, or a socket) usually has no TLS, so it is left alone. An
    # sslmode in DATABASE_URL itself wins over both.
    _db = DATABASES['default']
    _db_is_local = (_db.get('HOST') or 'localhost') in ('localhost', '127.0.0.1', '::1') or str(_db.get('HOST', '')).startswith('/')
    DATABASE_SSLMODE = env('DATABASE_SSLMODE', default='' if _db_is_local else 'require')
    if 'postgresql' in _db.get('ENGINE', '') and DATABASE_SSLMODE:
        _db.setdefault('OPTIONS', {}).setdefault('sslmode', DATABASE_SSLMODE)
else:
    if not DEBUG:
        # A missing/typo'd DATABASE_URL on a real host must fail loudly.
        # The old silent SQLite fallback booted "successfully" against a
        # fresh ephemeral file — the app accepted data and lost all of it
        # on the next redeploy.
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(
            'DATABASE_URL is not set. Production runs (DEBUG=False) must '
            'point at a real database — the SQLite fallback is dev-only.'
        )
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-gb'
TIME_ZONE = 'Europe/London'
USE_I18N = True
USE_TZ = True

# Media files (uploads)
# ---------------------
# Two ways to hold uploads, chosen by whether MEDIA_S3_BUCKET is set.
#
# Object store (preferred in production). Uploads go straight to an
# S3-compatible bucket, so no service holds the only copy on a local disk.
# That matters here for a specific reason: a host volume attaches to ONE
# service, so with uploads on a volume the backup job — which runs on the
# worker — cannot read files written by the web service, and quietly backs
# up nothing. An object store is reachable from every service.
#
# Local disk (development, and any deployment that has not moved yet).
# MEDIA_ROOT can point at a mounted volume, e.g. MEDIA_ROOT=/data/media.
MEDIA_URL = '/media/'
MEDIA_ROOT = Path(env('MEDIA_ROOT', default=str(BASE_DIR / 'media')))

# Uploads include passports, insurance documents and vet records. The
# bucket MUST be private: no public development URL, no custom domain.
# Access is through short-lived signed links generated per request, which
# is what querystring_auth below turns on.
MEDIA_S3_BUCKET = env('MEDIA_S3_BUCKET', default='')
MEDIA_S3_ENDPOINT = env('MEDIA_S3_ENDPOINT', default='')
MEDIA_S3_ACCESS_KEY = env('MEDIA_S3_ACCESS_KEY', default='')
MEDIA_S3_SECRET_KEY = env('MEDIA_S3_SECRET_KEY', default='')
MEDIA_S3_REGION = env('MEDIA_S3_REGION', default='auto')
# Seconds a signed media link stays valid. Long enough for a page to load
# and a document to open, short enough that a copied link is not a lasting
# handout of someone's passport.
MEDIA_S3_SIGNED_URL_TTL = env.int('MEDIA_S3_SIGNED_URL_TTL', default=900)

MEDIA_ON_S3 = bool(MEDIA_S3_BUCKET and MEDIA_S3_ACCESS_KEY and MEDIA_S3_SECRET_KEY)

# Some MEDIA_S3_* set but not all: before, uploads went to the local disk
# with no word, and were lost at the next deploy (pre-launch review).
_media_s3_set = [name for name, value in (
    ('MEDIA_S3_BUCKET', MEDIA_S3_BUCKET), ('MEDIA_S3_ACCESS_KEY', MEDIA_S3_ACCESS_KEY),
    ('MEDIA_S3_SECRET_KEY', MEDIA_S3_SECRET_KEY),
) if value]
if _media_s3_set and not MEDIA_ON_S3:
    _media_s3_missing = sorted(
        {'MEDIA_S3_BUCKET', 'MEDIA_S3_ACCESS_KEY', 'MEDIA_S3_SECRET_KEY'} - set(_media_s3_set)
    )
    _media_message = (
        'MEDIA_S3_* is only partly set (missing: ' + ', '.join(_media_s3_missing) + '). '
        'Uploads would go to the local disk and be lost at the next deploy.'
    )
    if not DEBUG:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(_media_message + ' Set all three, or none.')
    import warnings
    warnings.warn(_media_message, stacklevel=1)

if MEDIA_ON_S3:
    _media_storage = {
        # S3Storage that marks non-PDF, non-image files as downloads.
        'BACKEND': 'core.storage.MediaStorage',
        'OPTIONS': {
            'bucket_name': MEDIA_S3_BUCKET,
            # Cloudflare R2 and Backblaze B2 need an endpoint; plain AWS S3
            # works it out from the region.
            'endpoint_url': MEDIA_S3_ENDPOINT or None,
            'access_key': MEDIA_S3_ACCESS_KEY,
            'secret_key': MEDIA_S3_SECRET_KEY,
            'region_name': MEDIA_S3_REGION,
            # R2 has no ACL support, and an ACL is the wrong tool anyway —
            # the bucket is private and links are signed. Sending one makes
            # R2 reject the upload outright.
            'default_acl': None,
            'querystring_auth': True,
            'querystring_expire': MEDIA_S3_SIGNED_URL_TTL,
            # Keep Django's collision handling: a second upload of the same
            # name gets a suffix rather than overwriting the first.
            'file_overwrite': False,
            'signature_version': 's3v4',
            'addressing_style': 'path',
        },
    }
else:
    _media_storage = {'BACKEND': 'django.core.files.storage.FileSystemStorage'}

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    # Defining STORAGES replaces Django's built-in dict entirely, so the
    # 'default' media storage must be declared too — without it every
    # file upload save raises InvalidStorageError.
    'default': _media_storage,
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}
# Finders serve files from the app folders, uncompressed and with no long
# cache. Only for local runs; production serves the collected, compressed files.
WHITENOISE_USE_FINDERS = DEBUG
WHITENOISE_MAX_AGE = 31536000 if not DEBUG else 0  # 1 year in production, no cache in dev

# Serve media files through Django even when DEBUG=False. WhiteNoise only
# handles static files, so on hosts without an object store / CDN in front
# (e.g. Railway with a volume) set SERVE_MEDIA=True. Off by default; never
# needed on Vercel.
#
# Forced off once uploads are on S3: there is no local file to serve, and
# leaving the route wired would answer every media URL with a 404 that
# looks like a missing document rather than a misconfiguration.
SERVE_MEDIA = env.bool('SERVE_MEDIA', default=False) and not MEDIA_ON_S3

# Upload limits — 10MB max per file, 12MB max request body
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024   # 12MB
# A whole request, files included (core.middleware.RequestSizeLimitMiddleware).
MAX_REQUEST_BYTES = env.int('MAX_REQUEST_BYTES', default=30 * 1024 * 1024)

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Crispy forms
CRISPY_ALLOWED_TEMPLATE_PACKS = 'tailwind'
CRISPY_TEMPLATE_PACK = 'tailwind'

# Email settings
EMAIL_BACKEND = env('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
if not DEBUG and EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
    # The console backend "succeeds" into worker logs: invoices get marked
    # SENT and reminders count as delivered while nobody receives anything.
    # Keep booting (some deploys genuinely run email-less) but say so loudly.
    import logging as _logging
    _logging.getLogger(__name__).warning(
        'EMAIL_BACKEND is the console backend with DEBUG=False — outgoing '
        'email (invoices, reminders) is NOT being delivered. Set '
        'EMAIL_BACKEND/EMAIL_HOST for real delivery.'
    )
EMAIL_HOST = env('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
# Without a timeout a wedged SMTP connection blocks the reminder loop (and
# its Celery worker slot) until the task time limit kills it.
EMAIL_TIMEOUT = env.int('EMAIL_TIMEOUT', default=30)
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@cgate.local')
# Every email goes through core/outbound.py. It takes off the addresses that
# must not get the email (on staging; at a test domain such as example.com;
# in a demo yard, every address that is not one of the yard's own people),
# then sends with OUTBOUND_EMAIL_BACKEND: the EMAIL_BACKEND variable.
OUTBOUND_EMAIL_BACKEND = EMAIL_BACKEND
EMAIL_BACKEND = 'core.outbound.EmailBackend'
if OUTBOUND_EMAIL_BACKEND == EMAIL_BACKEND:
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured(
        'EMAIL_BACKEND is core.outbound.EmailBackend. Set it to the backend that sends, for '
        'example django.core.mail.backends.smtp.EmailBackend: the app puts core.outbound in front.'
    )
# True: email to a test domain (example.com, *.test, ...) goes out. On a
# developer's machine (DEBUG), the console backend shows it.
EMAIL_TO_TEST_DOMAINS = env.bool('EMAIL_TO_TEST_DOMAINS', default=DEBUG)

# Off-site backups (core/backup/)
# ------------------------------
# A database backup does NOT include the uploaded media — horse photos,
# passports, insurance documents and receipts live on a volume. Both are
# backed up here, and both are needed for a restore that works.
#
# Use an object store from a DIFFERENT provider than the database. One
# provider is one suspended account away from losing both copies.
BACKUP_ENABLED = env.bool('BACKUP_ENABLED', default=False)
BACKUP_INCLUDE_MEDIA = env.bool('BACKUP_INCLUDE_MEDIA', default=True)

# S3-compatible destination. Cloudflare R2 and Backblaze B2 both work.
# Leave BACKUP_S3_ENDPOINT empty for plain AWS S3.
BACKUP_S3_ENDPOINT = env('BACKUP_S3_ENDPOINT', default='')
BACKUP_S3_BUCKET = env('BACKUP_S3_BUCKET', default='')
BACKUP_S3_ACCESS_KEY = env('BACKUP_S3_ACCESS_KEY', default='')
BACKUP_S3_SECRET_KEY = env('BACKUP_S3_SECRET_KEY', default='')
BACKUP_S3_REGION = env('BACKUP_S3_REGION', default='auto')

# pg_dump connects with this if set. Useful when the app talks to the
# database through a connection pooler (Supabase's pgbouncer) that
# pg_dump cannot use — point this at the direct connection instead.
BACKUP_DATABASE_URL = env('BACKUP_DATABASE_URL', default='')
# Encrypt each backup before upload (core/backup/crypto.py). Make a key with
# `python manage.py backup --new-key`, and keep a copy off the server: a
# lost key makes every backup unreadable. Earlier keys, comma-separated, go
# in BACKUP_DECRYPTION_KEYS so older backups can still be restored.
BACKUP_ENCRYPTION_KEY = env('BACKUP_ENCRYPTION_KEY', default='')
BACKUP_DECRYPTION_KEYS = env('BACKUP_DECRYPTION_KEYS', default='')

# The restore test (core/backup/restore.py). Both must name somewhere
# scratch: the module refuses to run if the database matches DATABASE_URL
# or BACKUP_DATABASE_URL by host and name, or if the bucket is the live
# media or backup one. There is no default and no fallback — a restore
# overwrites whatever it is aimed at, so it must be aimed deliberately.
RESTORE_TEST_DATABASE_URL = env('RESTORE_TEST_DATABASE_URL', default='')
RESTORE_TEST_MEDIA_BUCKET = env('RESTORE_TEST_MEDIA_BUCKET', default='')

# Credentials for writing the scratch media bucket. They default to the
# live media ones so a single-bucket setup needs no extra configuration,
# but a token scoped to one bucket cannot write another — so give the
# restore test its own scoped token rather than widening the live one,
# which would leave production media writable by a testing credential
# long after the test finished.
RESTORE_TEST_S3_ENDPOINT = env('RESTORE_TEST_S3_ENDPOINT', default='') or MEDIA_S3_ENDPOINT
RESTORE_TEST_S3_ACCESS_KEY = env('RESTORE_TEST_S3_ACCESS_KEY', default='') or MEDIA_S3_ACCESS_KEY
RESTORE_TEST_S3_SECRET_KEY = env('RESTORE_TEST_S3_SECRET_KEY', default='') or MEDIA_S3_SECRET_KEY
RESTORE_TEST_S3_REGION = env('RESTORE_TEST_S3_REGION', default='') or MEDIA_S3_REGION

# Seconds. A yard-sized database dumps in seconds; this is the backstop
# for a wedged connection, not a target.
BACKUP_PG_DUMP_TIMEOUT = env.int('BACKUP_PG_DUMP_TIMEOUT', default=1800)

# Grandfather-father-son retention: every backup from the last week, then
# one a week, then one a month. Answers both "undo yesterday" and "we only
# noticed two months later" without keeping 365 copies.
BACKUP_KEEP_DAILY = env.int('BACKUP_KEEP_DAILY', default=7)
BACKUP_KEEP_WEEKLY = env.int('BACKUP_KEEP_WEEKLY', default=4)
BACKUP_KEEP_MONTHLY = env.int('BACKUP_KEEP_MONTHLY', default=12)

# When the nightly backup runs (Europe/London). Before the 05:00 Xero
# sweep and the 06:00-07:00 invoice and reminder window, so the copy is of
# a quiet database.
BACKUP_HOUR = env.int('BACKUP_HOUR', default=2)

# Error monitoring (Sentry)
# ------------------------
# Off entirely until SENTRY_DSN is set, so local runs and the test suite
# report nothing. See core/monitoring.py for what is scrubbed before an
# event leaves this process — the app holds personal data and the default
# Sentry configuration would send more of it than is acceptable.
SENTRY_DSN = env('SENTRY_DSN', default='')

# Which deployment an error came from. Without this, a staging stack trace
# and a production one land in the same list and read the same.
SENTRY_ENVIRONMENT = env(
    'SENTRY_ENVIRONMENT',
    default='production' if not DEBUG else 'development',
)

# Ties an error to the commit that caused it. Railway injects the SHA, so
# this needs no configuration there.
SENTRY_RELEASE = env(
    'SENTRY_RELEASE',
    default=os.environ.get('RAILWAY_GIT_COMMIT_SHA', ''),
)

# Performance tracing. 0.0 = errors only, which is what a yard-sized app
# needs; tracing every request burns the free-tier quota in days and the
# ServerTimingMiddleware already reports slow requests.
SENTRY_TRACES_SAMPLE_RATE = env.float('SENTRY_TRACES_SAMPLE_RATE', default=0.0)

# Encryption of secrets stored in the database (core/encryption.py).
# Comma-separated Fernet keys, newest first. The first key encrypts; all of
# them are tried when decrypting, which is what allows rotation. Leave it
# empty to derive a key from SECRET_KEY instead.
FIELD_ENCRYPTION_KEYS = env.list('FIELD_ENCRYPTION_KEYS', default=[])

# Xero OAuth2
XERO_CLIENT_ID = env('XERO_CLIENT_ID', default='')
XERO_CLIENT_SECRET = env('XERO_CLIENT_SECRET', default='')
XERO_REDIRECT_URI = env('XERO_REDIRECT_URI', default='')
# accounting.payments.read: overpayments and prepayments, for client credit
# (xero_integration/credits.py). A yard that connected before December 2026
# must connect again once to give it.
XERO_SCOPES = (
    'openid profile email accounting.invoices accounting.contacts accounting.payments.read offline_access'
)
# Send the Payroll month to Xero Payroll (UK) as timesheets
# (docs/OWNERS_AND_STAFF_FEEDBACK_PLAN.md, 5). Off until a yard has tried
# it on a real Xero account. On: Connect asks for these permissions too, so
# a yard that connected before must connect again once.
XERO_PAYROLL_ENABLED = env.bool('XERO_PAYROLL_ENABLED', default=False)
XERO_PAYROLL_SCOPES = env(
    'XERO_PAYROLL_SCOPES', default='payroll.employees.read payroll.timesheets payroll.settings.read',
)

# Product analytics (PostHog)
# --------------------------
# Off entirely until POSTHOG_API_KEY is set, so local runs and the test suite
# send nothing. The key is a *public* project key (phc_...) and is embedded in
# the page on purpose — it can only write events, never read them.
POSTHOG_API_KEY = env('POSTHOG_API_KEY', default='')

# EU cloud by default. A UK livery business keeps personal data inside the EEA
# with far less paperwork than the US region. Switch to https://us.i.posthog.com
# (assets https://us-assets.i.posthog.com, UI https://us.posthog.com) if the
# project was created in the US region.
POSTHOG_HOST = env('POSTHOG_HOST', default='https://eu.i.posthog.com')
POSTHOG_ASSET_HOST = env('POSTHOG_ASSET_HOST', default='https://eu-assets.i.posthog.com')
POSTHOG_UI_HOST = env('POSTHOG_UI_HOST', default='https://eu.posthog.com')

# Session replay. Inputs and page text are always masked (see
# templates/includes/posthog.html); this switch turns recording off outright.
POSTHOG_SESSION_RECORDING = env.bool('POSTHOG_SESSION_RECORDING', default=True)

# Usernames in person profiles. Off by default because people can sign in with
# an email address, which is personal data.
POSTHOG_SEND_USERNAMES = env.bool('POSTHOG_SEND_USERNAMES', default=False)

# Send server-side events on the request thread. Needed on serverless hosts,
# where the function freezes before a background flush thread can run.
POSTHOG_SYNC_MODE = env.bool(
    'POSTHOG_SYNC_MODE', default=bool(os.environ.get('VERCEL'))
)

# Verbose posthog-js logging in the browser console.
POSTHOG_DEBUG = env.bool('POSTHOG_DEBUG', default=False)

# Route browser traffic through this app at /ingest/ instead of straight to
# posthog.com. Ad blockers block posthog.com by default, so without this anyone
# running one is invisible. The proxy view is core.views.posthog_proxy; the
# path here must match the route in urls.py.
POSTHOG_PROXY = env.bool('POSTHOG_PROXY', default=True)
POSTHOG_PROXY_PATH = '/ingest'

# Bulk invoice sending: queue one Celery task per invoice instead of
# rendering every PDF and blocking on SMTP inside the request (a 40-owner
# yard could hit the worker timeout part-way through). Off on Vercel, which
# has no worker process — there the bulk action sends inline as before.
INVOICE_SEND_ASYNC = env.bool(
    'INVOICE_SEND_ASYNC', default=not bool(os.environ.get('VERCEL'))
)

# C-vet, the vet's app (docs/C_VET_PLAN.md). Off by default: every /c-vet/
# address is a 404. The practice and clinical-note tables exist either
# way; this turns the pages on and off, not the data rules.
CVET_ENABLED = env.bool('CVET_ENABLED', default=False)
# While True, every note C-vet stores is marked as a test note: it is not
# a clinical record, the app says so on the screen, and an administrator
# can delete the test notes of a practice (Django admin, C-vet,
# Practices). Set False when the trial with real clinical notes starts.
CVET_TEST_MODE = env.bool('CVET_TEST_MODE', default=True)
# How long a Vet-role login stays signed in on a phone: with no use, and
# in total from sign-in. Long, because a vet who is asked for a password
# at the yard has no signal to sign in with. To end a lost phone's
# access at once, untick the login in its practice (Django admin).
CVET_SESSION_IDLE_AGE = env.int('CVET_SESSION_IDLE_AGE', default=90 * 24 * 60 * 60)
CVET_SESSION_ABSOLUTE_AGE = env.int('CVET_SESSION_ABSOLUTE_AGE', default=90 * 24 * 60 * 60)

# Passport scan on Add horse (docs/PASSPORT_SCAN.md, core/passport_scan.py).
# Off until the server has a key and the yard has switched it on in
# Settings. The key says who reads the photos: Groq (console.groq.com) or
# Claude (platform.claude.com). With both keys, Groq reads them.
GROQ_API_KEY = env('GROQ_API_KEY', default='').strip()
ANTHROPIC_API_KEY = env('ANTHROPIC_API_KEY', default='').strip()
# Empty: the usual model of that company (core/passport_scan.py).
PASSPORT_SCAN_MODEL = env('PASSPORT_SCAN_MODEL', default='').strip()
# Seconds to wait for one try (Claude can have two). A person is waiting.
PASSPORT_SCAN_TIMEOUT = env.float('PASSPORT_SCAN_TIMEOUT', default=45)
# Photos that one yard can have read in 24 hours.
PASSPORT_SCAN_DAILY_LIMIT = env.int('PASSPORT_SCAN_DAILY_LIMIT', default=200)

# Location mapping (coordinates, the nearest-location chip, the map tab
# and the Near you dashboard card). Off by default in every environment;
# the edit form's coordinate picker and the backfill command work
# regardless, so coordinates can be entered before anything is shown.
LOCATION_MAPS_ENABLED = env.bool('LOCATION_MAPS_ENABLED', default=False)
# The site a map opens on for someone who has not chosen one. The
# Locations map uses it on a computer only. The dashboard's Near you card
# uses it on any device when GPS does not place the person on a site (no
# GPS, or miles away). Empty, or a name no site has, means the first site
# with boundaries drawn (core.dashboard.board.default_map_site).
DEFAULT_MAP_SITE = env('DEFAULT_MAP_SITE', default='').strip()
# Inside this distance of a location's point the nearest-location chip
# names it. Tune per yard once real readings are in.
LOCATION_NEAR_RADIUS_M = env.int('LOCATION_NEAR_RADIUS_M', default=150)

# Barns and stables (docs/BARNS_AND_STABLES_PLAN.md). Off until phase 2b
# is merged: a barn plan with no horses on it is no use to a yard. With it
# off nothing offers a barn; a location that is already a barn keeps
# working as one. Temporary — to be removed once the feature is in use.
BARNS_ENABLED = env.bool('BARNS_ENABLED', default=False)

# Training (docs/TRAINING_MODULE_PLAN.md): the lot board, the planner and the
# training log. The server switch, off by default. Each yard has its own
# switch too, which only platform staff change (Organisations in the Django
# admin; organisations/modules.py): Training shows in a yard only when both
# are on. Off here: no yard sees Training, and every Training URL answers 404.
TRAINING_ENABLED = env.bool('TRAINING_ENABLED', default=False)

# Racing yards (docs/DOOR_TAGS_PLAN.md): racing colours on the owner page
# and door tags. The server switch, on by default. Each yard has its own
# switch too, which only platform staff change (Organisations in the Django
# admin; organisations/modules.py): racing shows in a yard only when both
# are on. Off here: no yard sees racing, and every Racing URL answers 404.
RACING_ENABLED = env.bool('RACING_ENABLED', default=True)

# Owner updates (docs/OWNER_UPDATES.md): a weekly update drafted for each
# horse, quick updates from a phone, race news, and a page for each owner
# from a link. With it off no Updates link shows, nothing is drafted and
# every Updates URL answers 404.
OWNER_UPDATES_ENABLED = env.bool('OWNER_UPDATES_ENABLED', default=False)
# A charge of this much or more holds the weekly update for a personal word.
OWNER_UPDATES_LARGE_COST = env.int('OWNER_UPDATES_LARGE_COST', default=250)
# No update email goes between these hours (local time). One sent then
# waits for the end of them.
OWNER_UPDATES_QUIET_START = env.int('OWNER_UPDATES_QUIET_START', default=21)
OWNER_UPDATES_QUIET_END = env.int('OWNER_UPDATES_QUIET_END', default=7)
# An owner's link runs out this many days after the last update it came with.
OWNER_UPDATES_LINK_DAYS = env.int('OWNER_UPDATES_LINK_DAYS', default=90)
# Days with no update before a horse is on the dashboard.
OWNER_UPDATES_STALE_DAYS = env.int('OWNER_UPDATES_STALE_DAYS', default=14)

# Online payments (docs/payments/PAYMENT_PORTAL_PLAN.md, section 7). With
# PAYMENTS_ENABLED off, no payment link shows and every /payments/ and
# /pay/ URL answers 404.
PAYMENTS_ENABLED = env.bool('PAYMENTS_ENABLED', default=False)
# 'stripe', or 'fake' (no network: tests, a demo).
PAYMENTS_PROVIDER = env.str('PAYMENTS_PROVIDER', default='stripe')
# The platform's secret key, and the signing secret of the Connect webhook
# endpoint (/payments/webhooks/stripe/). Secrets: set them only in the host.
STRIPE_SECRET_KEY = env.str('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = env.str('STRIPE_WEBHOOK_SECRET', default='')
# Empty: the version that the installed stripe library is built for.
STRIPE_API_VERSION = env.str('STRIPE_API_VERSION', default='')
# The platform's fee on each payment, as a percent of it, with a cap in
# pence (0: no cap). The yard sees both before it connects.
PAYMENTS_PLATFORM_FEE_PERCENT = env.str('PAYMENTS_PLATFORM_FEE_PERCENT', default='0.5')
PAYMENTS_PLATFORM_FEE_CAP_PENCE = env.int('PAYMENTS_PLATFORM_FEE_CAP_PENCE', default=0)
# Days before a payment link stops. Sending the invoice again makes it last longer.
PAYMENTS_LINK_DAYS = env.int('PAYMENTS_LINK_DAYS', default=120)

# Celery Configuration
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='django-db')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
# Runaway-task backstop: the longest legitimate task is the nightly Xero
# sweep, which paces itself at ~1 call/second plus up to three 60s
# rate-limit waits — 30 minutes is generous headroom for a large yard while
# still killing a genuinely hung task (e.g. stuck SMTP/HTTP socket) the
# same night instead of stalling the worker indefinitely.
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60
CELERY_TASK_TIME_LIMIT = 30 * 60
# Acknowledge a task only when it has finished, so a worker that dies or
# is redeployed mid-task gives the message back to the queue instead of
# losing it. Each task must then be safe to run twice: the sends claim
# their rows first, and scheduled tasks claim their day (core/jobs.py).
# One message at a time per worker process, so a crash returns at most one.
# Slow tasks have their own queue, so that they do not hold up the fast
# ones. The Xero tasks wait about 1.1 s after each call to stay under
# Xero's limit: one yard's sweep of 500 invoices takes about 9 minutes,
# and beat queues one sweep for each yard at the same hour. On the
# "celery" queue they held both worker processes, and invoice emails,
# owner updates and phone notifications waited behind them.
# The worker takes the queues in WORKER_QUEUES (railway/worker.json):
# both, until a second worker service takes "slow" (docs/CUTOVER.md, "The slow queue").
CELERY_TASK_DEFAULT_QUEUE = 'celery'
SLOW_QUEUE = 'slow'
CELERY_TASK_ROUTES = {
    'xero_integration.tasks.sync_xero_invoice_statuses': {'queue': SLOW_QUEUE},
    'xero_integration.tasks.read_payments_each_hour': {'queue': SLOW_QUEUE},
    'xero_integration.tasks.read_payments_now': {'queue': SLOW_QUEUE},
    'xero_integration.tasks.push_invoices_to_xero': {'queue': SLOW_QUEUE},
    'xero_integration.tasks.send_payroll_month_to_xero': {'queue': SLOW_QUEUE},
}
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
# Redis hands an unacknowledged message to another worker after this long.
# It must be longer than the longest task (CELERY_TASK_TIME_LIMIT) and the
# longest retry wait, or a slow task would run twice.
CELERY_BROKER_TRANSPORT_OPTIONS = {'visibility_timeout': 2 * 60 * 60}
# A URL with {task} in it that each scheduled task calls when it finishes,
# for an outside monitor that alerts when a call is late (core/jobs.py).
# Empty: no calls.
CRON_HEARTBEAT_URL = env('CRON_HEARTBEAT_URL', default='')
# /_health/ reports scheduled tasks as stale when none has finished in this
# many hours. Something runs every day (backup, Xero sweep, invoice status).
SCHEDULED_TASK_STALE_HOURS = env.int('SCHEDULED_TASK_STALE_HOURS', default=26)
# /_health/ reports the backup as stale when the last good one is older.
BACKUP_STALE_HOURS = env.int('BACKUP_STALE_HOURS', default=26)

# Staging: a test copy of C-Gate (core/staging.py, docs/STAGING.md)
# -------------------------------------------------------------------
# True on the copy only. It must never reach the real people of a yard,
# even with a copy of the live data in it (a rehearsal), so:
# - email goes only to STAGING_EMAIL_ALLOWED (core/outbound.py): whole
#   addresses, or "@" and a domain, for example
#   "you@yourmail.example,@c-gate.app". Empty: no email at all.
#   Notifications to a phone follow the same list;
# - no backups, no heartbeat ping, no usage events, and Xero is off
#   (STAGING_XERO=True turns it on: connect the Xero Demo Company only);
# - Telegram is off (STAGING_TELEGRAM=True turns it on: a second bot only,
#   see the Telegram settings below);
# - the bucket for uploads must have "staging" in its name, so the copy
#   cannot change or delete the live files;
# - each page shows a "Staging" band, and search engines keep out.
STAGING = env.bool('STAGING', default=False)
STAGING_EMAIL_ALLOWED = tuple(
    entry.strip().lower() for entry in env.list('STAGING_EMAIL_ALLOWED', default=[]) if entry.strip()
)
STAGING_XERO = env.bool('STAGING_XERO', default=False)
if STAGING:
    BACKUP_ENABLED = False
    CRON_HEARTBEAT_URL = ''
    POSTHOG_API_KEY = ''
    if not env('SENTRY_ENVIRONMENT', default=''):
        SENTRY_ENVIRONMENT = 'staging'
    if not STAGING_XERO:
        XERO_CLIENT_ID = XERO_CLIENT_SECRET = ''
    if MEDIA_S3_BUCKET and 'staging' not in MEDIA_S3_BUCKET.lower():
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(
            f'STAGING is on, and MEDIA_S3_BUCKET is "{MEDIA_S3_BUCKET}". A staging copy must use '
            'its own bucket, with "staging" in its name, so that it cannot change the live files '
            '(docs/STAGING.md).'
        )

# Celery Beat schedule
# ---------------------
# Times are in CELERY_TIMEZONE (Europe/London) and configurable via env vars
# so they can be changed in the Railway dashboard without a deploy:
#   REMINDER_HOUR / REMINDER_MINUTE   — when the reminder emails go out
#   REMINDER_DAYS_OF_WEEK             — crontab day spec, e.g. 'mon-fri' or '*'
#   INVOICE_STATUS_HOUR               — daily invoice status promotion
#   XERO_SYNC_HOUR                    — nightly Xero payment-status sweep
#   XERO_READ_HOURS                   — hours of the day to read Xero payments
#   MONTHLY_INVOICE_HOUR              — draft generation on the 1st (at :30)
# The reminder tasks are staggered 5 minutes apart from the base time.
#
# NOTE: django-celery-beat's DatabaseScheduler syncs these entries into the
# database when beat starts. Entries named below are re-written from this
# definition on every beat restart, so change the env vars (or this dict)
# rather than editing these rows in the Django admin. Extra schedules added
# in the admin under different names are untouched.
REMINDER_HOUR = env.int('REMINDER_HOUR', default=7)
REMINDER_MINUTE = env.int('REMINDER_MINUTE', default=0)


def _staggered(offset_minutes):
    """Reminder-task stagger with hour carry.

    A plain (minute + offset) % 60 wraps: REMINDER_MINUTE=56 would run the
    'later' tasks up to 55 minutes *earlier* than the vaccination task.
    """
    total = REMINDER_HOUR * 60 + REMINDER_MINUTE + offset_minutes
    return {'hour': (total // 60) % 24, 'minute': total % 60}
REMINDER_DAYS_OF_WEEK = env('REMINDER_DAYS_OF_WEEK', default='mon-fri')
INVOICE_STATUS_HOUR = env.int('INVOICE_STATUS_HOUR', default=6)
XERO_SYNC_HOUR = env.int('XERO_SYNC_HOUR', default=5)
XERO_READ_HOURS = env('XERO_READ_HOURS', default='7-20')
MONTHLY_INVOICE_HOUR = env.int('MONTHLY_INVOICE_HOUR', default=5)

CELERY_BEAT_SCHEDULE = {
    # Off-site backup of the database and the uploaded media. First in the
    # night's run so it copies a quiet database, before the Xero sweep and
    # the invoice and reminder window touch anything. A no-op unless
    # BACKUP_ENABLED is set.
    'nightly-backup': {
        'task': 'core.tasks.run_nightly_backup',
        'schedule': crontab(hour=BACKUP_HOUR, minute=0),
    },
    # Remove what has been in Recently Deleted for longer than
    # SOFT_DELETE_RETENTION_DAYS. After the backup, so the backup taken
    # just before a purge still holds the rows.
    # A dated rate price change comes into effect on screens (billing
    # already prices each day from RatePrice).
    'apply-rate-prices': {
        'task': 'core.tasks.apply_rate_prices',
        'schedule': crontab(hour=0, minute=5),
    },
    'purge-soft-deleted': {
        'task': 'core.tasks.purge_soft_deleted',
        'schedule': crontab(hour=BACKUP_HOUR, minute=30),
    },
    # Uncropped copies of photos that came before them (core/tasks.py).
    'refresh-photo-copies': {
        'task': 'core.tasks.refresh_photo_copies',
        'schedule': crontab(hour=BACKUP_HOUR, minute=40),
    },
    # Anonymise owners past OWNER_RETENTION_YEARS and drop old account
    # events (core/gdpr.py). Weekly is plenty for a rule counted in years.
    'data-retention': {
        'task': 'core.tasks.apply_data_retention',
        'schedule': crontab(hour=BACKUP_HOUR, minute=45, day_of_week='sun'),
    },
    # Delete messages from the public Contact page that are older than
    # MARKETING_ENQUIRY_RETENTION_DAYS. Weekly, after the retention job
    # above: the rule is counted in years.
    'delete-old-enquiries': {
        'task': 'marketing.tasks.delete_old_enquiries',
        'schedule': crontab(hour=BACKUP_HOUR, minute=50, day_of_week='sun'),
    },
    # Poll Xero for payments on pushed invoices. Runs daily before the
    # invoice-status promotion and reminder windows, so freshly-paid
    # invoices are marked paid before any overdue email could go out.
    'sync-xero-invoice-statuses': {
        'task': 'xero_integration.tasks.sync_xero_invoice_statuses',
        'schedule': crontab(hour=XERO_SYNC_HOUR, minute=0),
    },
    # The payments of every client, in the day, so that each Payment history
    # is up to date without a click. Not at night: the sweep above does it.
    'read-xero-payments': {
        'task': 'xero_integration.tasks.read_payments_each_hour',
        'schedule': crontab(hour=XERO_READ_HOURS, minute=10),
    },
    # Create draft invoices for the month just ended, on the 1st.
    # Duplicate-safe (already-invoiced owners are skipped) and drafts-only;
    # can be disabled in Settings (auto_generate_invoices).
    'generate-monthly-invoices': {
        'task': 'invoicing.tasks.generate_monthly_draft_invoices',
        'schedule': crontab(day_of_month='1', hour=MONTHLY_INVOICE_HOUR, minute=30),
    },
    # Recurring yard costs: make the copies due today (billing/recurring.py).
    # Early, so the morning's cost list and finance pages include them.
    'create-recurring-yard-costs': {
        'task': 'billing.tasks.create_recurring_yard_costs',
        'schedule': crontab(hour=0, minute=40),
    },
    # C-vet: the vet practice's monthly bill to the yard, for a practice
    # that bills once a month (docs/C_VET_PLAN.md, section 7e). Before the yard's own
    # invoices above are sent, so the yard has the vet's bill first.
    'cvet-monthly-bills': {
        'task': 'cvet.tasks.bill_monthly',
        'schedule': crontab(day_of_month='1', hour=MONTHLY_INVOICE_HOUR, minute=0),
    },
    # Owner updates (docs/OWNER_UPDATES.md). Each does nothing while
    # OWNER_UPDATES_ENABLED is off. The weekly drafts are ready on Friday
    # morning; the updates sent in quiet hours go when they end.
    'draft-owner-updates': {
        'task': 'owner_updates.tasks.draft_weekly_owner_updates',
        'schedule': crontab(hour=6, minute=10, day_of_week='fri'),
    },
    'send-queued-owner-updates': {
        'task': 'owner_updates.tasks.send_queued_owner_updates',
        'schedule': crontab(minute='*/15'),
    },
    # Promote SENT invoices past their due date to OVERDUE. Runs every day
    # (including weekends) before the reminder window.
    'check-invoice-status': {
        'task': 'notifications.tasks.check_invoice_status',
        'schedule': crontab(hour=INVOICE_STATUS_HOUR, minute=0),
    },
    'send-vaccination-reminders': {
        'task': 'notifications.tasks.send_vaccination_reminders',
        'schedule': crontab(
            hour=REMINDER_HOUR, minute=REMINDER_MINUTE,
            day_of_week=REMINDER_DAYS_OF_WEEK,
        ),
    },
    'send-farrier-reminders': {
        'task': 'notifications.tasks.send_farrier_reminders',
        'schedule': crontab(
            **_staggered(5),
            day_of_week=REMINDER_DAYS_OF_WEEK,
        ),
    },
    'send-overdue-invoice-reminders': {
        'task': 'notifications.tasks.send_overdue_invoice_reminders',
        'schedule': crontab(
            **_staggered(10),
            day_of_week=REMINDER_DAYS_OF_WEEK,
        ),
    },
    'send-ehv-reminders': {
        'task': 'notifications.tasks.send_ehv_reminders',
        'schedule': crontab(
            **_staggered(15),
            day_of_week=REMINDER_DAYS_OF_WEEK,
        ),
    },
    'send-breeding-reminders': {
        'task': 'notifications.tasks.send_breeding_reminders',
        'schedule': crontab(
            **_staggered(17),
            day_of_week=REMINDER_DAYS_OF_WEEK,
        ),
    },
    # The notification centre (notifications/centre.py): copy the
    # dashboard's Needs action list into each person's notifications every
    # hour, so the badge is right when they next open the app.
    'sync-action-notifications': {
        'task': 'notifications.tasks.sync_action_notifications',
        'schedule': crontab(minute=20),
    },
    # One email a morning to each person who asked for Needs action by
    # email, after the hourly sync above has run for the morning.
    'send-action-digests': {
        'task': 'notifications.tasks.send_action_digests',
        'schedule': crontab(**_staggered(25)),
    },
    # The day's summary of work to each phone that asked for it
    # (notifications/push.py). Each hour, because each person chooses
    # their own hour; after the hourly sync above.
    'send-push-summaries': {
        'task': 'notifications.tasks.send_push_summaries',
        'schedule': crontab(minute=35),
    },
    # Documents (passports, insurance) expiring within 30 days — one summary
    # email to the business address, one reminder per document.
    'send-document-expiry-reminders': {
        'task': 'notifications.tasks.send_document_expiry_reminders',
        'schedule': crontab(
            **_staggered(20),
            day_of_week=REMINDER_DAYS_OF_WEEK,
        ),
    },
}

# Scheduled tasks that run every hour. core/jobs.py claims these once an
# hour instead of once a day.
HOURLY_SCHEDULED_TASKS = {
    'xero_integration.tasks.read_payments_each_hour',
    'notifications.tasks.sync_action_notifications',
    'notifications.tasks.send_push_summaries',
}

# Scheduled tasks that run every 15 minutes. core/jobs.py claims these
# once a quarter hour (00, 15, 30, 45). Keep each schedule on those
# minutes: two runs in one quarter hour run once.
QUARTER_HOURLY_SCHEDULED_TASKS = {
    'owner_updates.tasks.send_queued_owner_updates',
}

# Notifications to a phone (notifications/push.py, docs/MOBILE_APP_PLAN.md
# item D5). The app makes its own key pair and keeps it in the database,
# so there is nothing more to set. False turns it off: the profile shows
# no phone column, and nothing is sent.
WEB_PUSH_ENABLED = env.bool('WEB_PUSH_ENABLED', default=True)
# True: each message is made, encrypted and signed, and then not sent.
# For a developer's computer and the browser tests (e2e/run.py).
WEB_PUSH_DRY_RUN = env.bool('WEB_PUSH_DRY_RUN', default=False)
# Who a push service can ask about the messages (the "sub" of RFC 8292):
# an https or mailto address. Empty: the app's own address.
WEB_PUSH_CONTACT = env('WEB_PUSH_CONTACT', default='')
# More push service hosts to accept, if a browser uses one that
# notifications/push.py does not list.
WEB_PUSH_EXTRA_HOSTS = [h.strip().lower() for h in env.list('WEB_PUSH_EXTRA_HOSTS', default=[]) if h.strip()]

# The C-Gate iPhone app (ios-app/README.md).
# The Apple developer team: 10 characters, in the Apple developer account
# under Membership details. Not a secret: Apple's file for email links
# (/.well-known/apple-app-site-association, core/views/well_known.py)
# shows it. Empty: that file is not served, and email links open Safari.
# APNS_TEAM_ID, its first name, is still read.
APPLE_TEAM_ID = (env('APPLE_TEAM_ID', default='') or env('APNS_TEAM_ID', default='')).strip()
# The app's bundle ID. Apple sends notifications to this app only, and
# email links open this app only.
APPLE_BUNDLE_ID = env('APPLE_BUNDLE_ID', default='app.cgate.yard').strip()

# Notifications to the iPhone app, through Apple (notifications/apns.py,
# docs/TESTFLIGHT_PLAN.md item N2). Apple gives the key: in the Apple
# developer account, Certificates, Identifiers & Profiles, then Keys, a key
# with "Apple Push Notifications service". The key, its ID and
# APPLE_TEAM_ID all set: the app's Notifications tab offers notifications
# in the iPhone app. One empty: it does not, and nothing goes to Apple.
# WEB_PUSH_ENABLED=False also stops it.
# The key ID (10 characters).
APNS_KEY_ID = env('APNS_KEY_ID', default='').strip()
APNS_TEAM_ID = APPLE_TEAM_ID
# The text of the .p8 file, with its BEGIN and END lines. A secret: set it
# in Railway's variables, never in the code. "\n" in place of each line
# break is also accepted.
APNS_PRIVATE_KEY = env('APNS_PRIVATE_KEY', default='')
APNS_BUNDLE_ID = APPLE_BUNDLE_ID
# True: Apple's test service, for a build that Xcode put on a phone. A
# TestFlight or App Store build uses the normal service (False).
APNS_SANDBOX = env.bool('APNS_SANDBOX', default=False)

# Login settings
# Users can sign in with their email address (or legacy username).
# AxesStandaloneBackend must come first. It refuses a locked-out identity
# before any password is checked, so a lockout cannot be bypassed by a
# backend further down the list.
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'core.auth_backends.EmailOrUsernameBackend',
    # Checks nothing itself; it only names a session that signed in with
    # Google (core/views/google.py).
    'core.auth_backends.GoogleBackend',
    # The same for a session that signed in with Apple (core/views/apple.py).
    'core.auth_backends.AppleBackend',
    # Checks nothing itself; it only names a session that signed in by
    # picking a farrier's name after scanning the yard's QR code
    # (health/farrier_views.who). It loads farrier-only logins only.
    'core.auth_backends.FarrierQRBackend',
]

# Sign in with Google (core/google_oidc.py, docs/GOOGLE_SIGN_IN_PLAN.md).
# Off until both values are set: no button is shown and the addresses
# under /accounts/google/ answer 404. The values come from an OAuth client
# of type "Web application" in the Google Cloud console, with
# https://<site>/accounts/google/callback/ as an authorised redirect URI.
# Google sign-in never creates a user; an Administrator still does that.
GOOGLE_OAUTH_CLIENT_ID = env('GOOGLE_OAUTH_CLIENT_ID', default='').strip()
GOOGLE_OAUTH_CLIENT_SECRET = env('GOOGLE_OAUTH_CLIENT_SECRET', default='').strip()
GOOGLE_SIGN_IN_ENABLED = bool(GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET)
# Starts of the Google flow from one IP address in the window. The form is
# public, like password reset; a yard office shares one address.
GOOGLE_SIGN_IN_LIMIT_PER_IP = env.int('GOOGLE_SIGN_IN_LIMIT_PER_IP', default=30)
GOOGLE_SIGN_IN_LIMIT_WINDOW = 60 * 60
# A Google sign-in counts as the second step: the app does not also ask
# for an authenticator code, and an Administrator who only signs in with
# Google need not set one up (core.mfa.passed_by_provider). A password
# sign-in is not affected. The app cannot see whether a Google account
# has 2-Step Verification; set to False to ask for the code again.
GOOGLE_SIGN_IN_SKIPS_TWO_STEP = env.bool('GOOGLE_SIGN_IN_SKIPS_TWO_STEP', default=True)
# Sign in with Apple (core/apple_sign_in.py, docs/APPLE_SIGN_IN.md). Like
# Google, it never creates a user. Apple gives the key: in the Apple
# developer account, Certificates, Identifiers & Profiles, then Keys, a key
# with "Sign in with Apple" (one key can have this and push notifications).
# The key ID (10 characters).
APPLE_SIGN_IN_KEY_ID = env('APPLE_SIGN_IN_KEY_ID', default='').strip()
# The text of the .p8 file, with its BEGIN and END lines. A secret: set it
# in Railway's variables, never in the code. "\n" in place of each line
# break is also accepted.
APPLE_SIGN_IN_PRIVATE_KEY = env('APPLE_SIGN_IN_PRIVATE_KEY', default='')
# The Services ID for the website (for example app.cgate.yard.web), with
# https://<site>/accounts/apple/callback/ as its return URL. Empty: no
# Apple button in a browser; the iPhone app still has one.
APPLE_SIGN_IN_SERVICES_ID = env('APPLE_SIGN_IN_SERVICES_ID', default='').strip()
# The key, its ID and APPLE_TEAM_ID set: the iPhone app shows "Sign in with
# Apple" (Apple's own sheet, for the app APPLE_BUNDLE_ID). With the
# Services ID too, the website shows it. One empty: no button, and the
# addresses under /accounts/apple/ answer 404.
APPLE_SIGN_IN_APP = bool(
    APPLE_TEAM_ID and APPLE_SIGN_IN_KEY_ID and APPLE_SIGN_IN_PRIVATE_KEY.strip() and APPLE_BUNDLE_ID
)
APPLE_SIGN_IN_WEB = bool(APPLE_SIGN_IN_APP and APPLE_SIGN_IN_SERVICES_ID)
# Apple asks for two-factor authentication on each Apple ID that uses Sign
# in with Apple, so a sign-in with Apple counts as the second step, as
# Google's does (core.mfa.passed_by_provider). False: ask for the code.
APPLE_SIGN_IN_SKIPS_TWO_STEP = env.bool('APPLE_SIGN_IN_SKIPS_TWO_STEP', default=True)
# The iPhone app (docs/TESTFLIGHT_PLAN.md): its own address scheme, the
# app's bundle ID. A Google sign-in that the app started in the system
# sign-in sheet comes back to <scheme>://google-sign-in (core/views/google.py).
NATIVE_APP_URL_SCHEME = 'app.cgate.yard'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/accounts/login/'
LOGIN_URL = '/accounts/login/'

# The public marketing pages at / for a visitor who is not signed in
# (marketing/views.py). Off: / is the dashboard or the sign-in page, as
# before, and /features/, /pricing/, /about/ and /contact/ are not found.
MARKETING_SITE_ENABLED = env.bool('MARKETING_SITE_ENABLED', default=False)
# Where messages from the public Contact page are emailed (comma-separated).
# Every message is also saved, and listed in the admin under Marketing site.
MARKETING_CONTACT_EMAIL = env('MARKETING_CONTACT_EMAIL', default='')
# Where a yard writes to the platform (EquiTab itself): on the page that the
# people of a suspended or closed yard see (organisations/middleware.py).
PLATFORM_SUPPORT_EMAIL = env('PLATFORM_SUPPORT_EMAIL', default='')
MARKETING_CONTACT_LIMIT_PER_HOUR = env.int('MARKETING_CONTACT_LIMIT_PER_HOUR', default=5)
# Where the films of the feature pages are (marketing/videos.py): a folder
# on a storage bucket or CDN that holds <name>.mp4 and <name>.webm. Empty:
# the pages show each film's poster only.
MARKETING_VIDEO_URL = env('MARKETING_VIDEO_URL', default='')
# Proof for Google Search Console and Bing Webmaster Tools that the site is
# yours, by the "HTML tag" method (GO_LIVE_CHECKLIST.md 8.3 and 8.4): the
# code from each tag. Empty: no tag. The public pages carry the tags.
GOOGLE_SITE_VERIFICATION = env('GOOGLE_SITE_VERIFICATION', default='')
BING_SITE_VERIFICATION = env('BING_SITE_VERIFICATION', default='')
# IndexNow (docs/AI_SEARCH_PLAN.md). Bing and the other IndexNow search
# engines read this key at /<key>.txt, to check that a list of changed
# pages comes from this site. Not a secret: anyone can read the file.
INDEXNOW_KEY = env('INDEXNOW_KEY', default='')
# Messages from the Contact page are deleted this many days after they
# arrive (marketing.tasks.delete_old_enquiries, docs/DATA_RETENTION.md).
# The privacy policy (templates/core/privacy.html) gives the same period.
MARKETING_ENQUIRY_RETENTION_DAYS = env.int('MARKETING_ENQUIRY_RETENTION_DAYS', default=2 * 365)

# Where the Django admin is mounted.
# ----------------------------------
# The admin is the one place a single compromised account reaches every
# table at once, and at the default path every scanner on the internet
# already knows to try it. Moving it does not make the admin safe — the
# password and the role checks still do that — but it takes the site out
# of the untargeted sweeps that fill the django-axes lockout table.
#
# Set ADMIN_URL in production to something unguessable, e.g.
# ADMIN_URL=yard-office-7f3a/. The default keeps existing links working.
# A trailing slash is added if it is missing; a leading one is stripped,
# because Django's path() wants neither.
ADMIN_URL = env('ADMIN_URL', default='admin/').strip().lstrip('/')
if not ADMIN_URL:
    # An empty value would mount the admin at the site root, shadowing the
    # dashboard. Refuse it rather than serve the admin from '/'.
    ADMIN_URL = 'admin/'
if not ADMIN_URL.endswith('/'):
    ADMIN_URL += '/'

# Session security
# ----------------
# Seven days of inactivity, not thirty. A session cookie is a bearer
# credential: whoever holds it is signed in, with no password prompt. The
# window in which a cookie copied from a shared or lost device still works
# is what this setting controls, and a month of it is more than a yard
# needs — staff who use the app weekly are not signed out.
#
# Rolling expiry stays on, so the seven days count from the last request
# rather than from sign-in. That means an attacker actively using a stolen
# cookie keeps it alive; what this closes is the far more likely case of a
# cookie sitting unused on a device somebody else now has.
SESSION_COOKIE_AGE = env.int('SESSION_COOKIE_AGE', default=7 * 24 * 60 * 60)
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True  # rolling expiry — each request resets the window
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# Password reset links. Django's default is 3 days, which leaves a link
# usable for a long time in a mailbox somebody else may read. A link
# already works only once: the token is tied to the password hash and
# last_login, so it stops working as soon as it is used.
PASSWORD_RESET_TIMEOUT = env.int('PASSWORD_RESET_TIMEOUT', default=60 * 60)

# Absolute session lifetime. SESSION_COOKIE_AGE above is an idle timeout
# that rolls forward with every request, so a stolen cookie that is kept
# in use never expires on its own. This caps a session at 30 days from
# sign-in, however busy it is (core.middleware.AbsoluteSessionLifetimeMiddleware).
SESSION_ABSOLUTE_AGE = env.int('SESSION_ABSOLUTE_AGE', default=30 * 24 * 60 * 60)

# Idle window for a Farrier-role login (core.middleware.ProviderPortalMiddleware).
# The farrier comes to the yard every few weeks and should not type a
# password in a field (docs/FARRIER_PAGE_PLAN.md, section 9). The absolute
# cap above still signs the session out 30 days after sign-in.
PROVIDER_SESSION_IDLE_AGE = env.int('PROVIDER_SESSION_IDLE_AGE', default=30 * 24 * 60 * 60)

# Password reset requests (core.views.account). The form is public, so
# without a limit anyone can make it send mail to a staff address over and
# over. Per address: a few requests an hour is plenty for a real person.
# Per IP: higher, because behind a proxy many people can share one address.
PASSWORD_RESET_LIMIT_PER_EMAIL = env.int('PASSWORD_RESET_LIMIT_PER_EMAIL', default=3)
PASSWORD_RESET_LIMIT_PER_IP = env.int('PASSWORD_RESET_LIMIT_PER_IP', default=20)
PASSWORD_RESET_LIMIT_WINDOW = 60 * 60

# The client's address for rate limits and the audit log (core.audit.client_ip):
# the number of proxies in front of the app that append to X-Forwarded-For.
# Railway and Vercel: 1. Set 0 when the app is reached with no proxy.
CLIENT_IP_PROXY_COUNT = env.int('CLIENT_IP_PROXY_COUNT', default=1)

# "Who is on the yard today?" (the farrier QR code page): name picks and
# wrong QR secrets from one address in each window.
FARRIER_QR_LIMIT_PER_IP = env.int('FARRIER_QR_LIMIT_PER_IP', default=20)
FARRIER_QR_LIMIT_WINDOW = 15 * 60

# The QR code on a door tag (docs/DOOR_TAG_QR_PLAN.md): wrong keys, and
# pages for visitors, from one address in each window. A yard's own
# people are not counted.
TAG_SCAN_WRONG_LIMIT_PER_IP = env.int('TAG_SCAN_WRONG_LIMIT_PER_IP', default=20)
TAG_SCAN_GUEST_LIMIT_PER_IP = env.int('TAG_SCAN_GUEST_LIMIT_PER_IP', default=120)
TAG_SCAN_LIMIT_WINDOW = 15 * 60

# Invitation links for new users (Settings → Users → Add user, password
# left blank). Longer than a reset link, because a new starter may not
# read the email the same day.
INVITE_TIMEOUT = env.int('INVITE_TIMEOUT', default=3 * 24 * 60 * 60)

# Cache. Local memory by default, which is per process. Set CACHE_URL to a
# Redis URL (for example redis://host:6379/1) so rate-limit counters are
# shared by every web process.
CACHES = {'default': env.cache('CACHE_URL', default='locmemcache://')}
# The Dashboard keeps its list of what needs doing for this long, until a
# change in the yard (core/dashboard/kept.py). Only with a cache that every
# web process shares: with local memory, a change in one process would not
# reach the others.
DASHBOARD_KEEP_SECONDS = env.int(
    'DASHBOARD_KEEP_SECONDS',
    default=0 if 'locmem' in CACHES['default']['BACKEND'].lower() else 5 * 60,
)

# Soft delete (core.softdelete). Deleted charges, yard costs and documents
# can be restored for this many days, then the nightly purge removes them
# (and their files) for good.
SOFT_DELETE_RETENTION_DAYS = env.int('SOFT_DELETE_RETENTION_DAYS', default=30)

# Data retention (core/gdpr.py, docs/DATA_RETENTION.md). An archived
# owner is anonymised this many years after their newest invoice: HMRC
# needs invoices, with the name and address on them, kept for six years.
OWNER_RETENTION_YEARS = env.int('OWNER_RETENTION_YEARS', default=6)
# A member of staff who left is deleted this many years after the day they
# left (staff/gdpr.py). Their emergency contact goes on the day they leave.
STAFF_RETENTION_YEARS = env.int('STAFF_RETENTION_YEARS', default=6)
# Hours, holiday and absence days, and the saved weeks of current staff are
# deleted this many years after the day (staff/gdpr.py): minimum wage
# records are kept for at least 6 years (staff/rules.py).
STAFF_RECORDS_YEARS = env.int('STAFF_RECORDS_YEARS', default=6)
# Rota shifts (a plan, not a record of hours) are deleted this many years
# after the day (staff/gdpr.py).
STAFF_ROTA_YEARS = env.int('STAFF_ROTA_YEARS', default=2)
# Sign-in and account events (core.models.AuditEvent) are kept this long.
AUDIT_EVENT_RETENTION_DAYS = env.int('AUDIT_EVENT_RETENTION_DAYS', default=2 * 365)
# Background task records (core/jobs.py), removed by the nightly purge:
# finished scheduled runs, and failed tasks that someone has dealt with.
SCHEDULED_RUN_RETENTION_DAYS = env.int('SCHEDULED_RUN_RETENTION_DAYS', default=90)
FAILED_TASK_RETENTION_DAYS = env.int('FAILED_TASK_RETENTION_DAYS', default=90)

# Overdue invoice reminders (notifications.tasks): days past the due date
# for each reminder. The last is worded as a final notice; nothing is sent
# after it.
OVERDUE_REMINDER_DAYS = [int(d) for d in env.list('OVERDUE_REMINDER_DAYS', default=['1', '14', '30'])]

# The public address of the app, for links in emails sent by scheduled
# tasks (no request to read the host from). Falls back to the first real
# ALLOWED_HOSTS entry over https.
SITE_URL = env('SITE_URL', default='')

# Bounce and complaint webhooks from the email provider
# (notifications/webhooks.py). Postmark: a secret token in the webhook URL.
# Resend: the signing secret (whsec_...) from the webhook page.
EMAIL_WEBHOOK_TOKEN = env('EMAIL_WEBHOOK_TOKEN', default='')
RESEND_WEBHOOK_SECRET = env('RESEND_WEBHOOK_SECRET', default='')

# Photos and notes from Telegram (docs/MESSAGING_CAPTURE_PLAN.md). Off, and
# each of its URLs 404, until the token and the secret are set. The token is
# from @BotFather. The secret is a long random text that you make: Telegram
# sends it back with each message (letters, digits, - and _ only).
TELEGRAM_BOT_TOKEN = env('TELEGRAM_BOT_TOKEN', default='')
TELEGRAM_BOT_USERNAME = env('TELEGRAM_BOT_USERNAME', default='').lstrip('@')
TELEGRAM_WEBHOOK_SECRET = env('TELEGRAM_WEBHOOK_SECRET', default='')
# A staging copy has no bot, unless STAGING_TELEGRAM=True. With the live
# bot's token, one "connect" on staging moves the live bot's messages to the
# copy (setWebhook). For staging, make a second bot with @BotFather.
STAGING_TELEGRAM = env.bool('STAGING_TELEGRAM', default=False)
if STAGING and not STAGING_TELEGRAM:
    TELEGRAM_BOT_TOKEN = TELEGRAM_WEBHOOK_SECRET = ''

# Two-step sign-in (core.mfa). Administrators must use it: their account
# reaches every record and every other account. Set to False only to get a
# yard back in during an emergency, and set it back afterwards.
MFA_REQUIRED_FOR_ADMINS = env.bool('MFA_REQUIRED_FOR_ADMINS', default=True)
# After a correct code, a device can be remembered: for this many days the
# next sign-in on it asks for the password only (core.mfa, "Remember this
# device"). A change of password, a new or removed authenticator, and
# "sign out everywhere" all end it sooner. 0 turns it off: each sign-in
# then asks for a code.
MFA_REMEMBER_DAYS = env.int('MFA_REMEMBER_DAYS', default=14)
# The name authenticator apps show next to the six-digit code.
OTP_TOTP_ISSUER = env('OTP_TOTP_ISSUER', default='EquiTab')

# The main app's service worker (core.views.app_shell): it keeps the
# styles, scripts, fonts and icons on the phone and shows a "No signal"
# page. False is the way out if it gives trouble: pages stop registering
# it, and /sw.js becomes a worker that removes itself and its store from
# each phone the next time that phone asks for it.
APP_WORKER_ENABLED = env.bool('APP_WORKER_ENABLED', default=True)

# CSRF cookie
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'

# Clickjacking protection
X_FRAME_OPTIONS = 'DENY'

# Where to report a security problem: an email address or an https URL.
# Published at /.well-known/security.txt (404 while empty) and named in
# SECURITY.md. Use an address that more than one person reads.
SECURITY_CONTACT = env('SECURITY_CONTACT', default='')

# Browser features each page may use (core.middleware.PermissionsPolicyMiddleware).
# 'self' allows this site only; an empty list turns the feature off.
# No 'bluetooth': Chrome does not know it and printed a warning on every page
# (16 December 2026), so it did nothing there.
PERMISSIONS_POLICY = {
    'geolocation': ['self'],   # "Near you" chip and the maps.
    'camera': ['self'],        # Taking a horse photo.
    'microphone': [],
    'payment': [],
    'usb': [],
    'serial': [],
    'midi': [],
    'magnetometer': [],
    'gyroscope': [],
    'accelerometer': [],
    'display-capture': [],
    'browsing-topics': [],
}

# Brute-force protection (django-axes)
# -----------------------------------
# Before this, sign-in accepted unlimited password guesses. A yard's owner
# email addresses are on its invoices, so the username half of a guess is
# not secret and only the password stands in the way.
#
# Locking on the username (not the IP address) is the deliberate choice
# here. The app sits behind Railway and, usually, Cloudflare, so the IP
# address Django sees is a proxy's unless the forwarded-header chain is
# configured exactly right — a lockout keyed on it is either useless (every
# request looks like one IP) or wrong (it locks out a whole office). The
# username is always accurate.
#
# The cost of that choice: someone who knows a colleague's email address can
# lock them out on purpose. AXES_COOLOFF_TIME bounds the damage — the lock
# lifts by itself, and an administrator can clear it sooner with
# `python manage.py axes_reset_username <email>`.
AXES_ENABLED = env.bool('AXES_ENABLED', default=True)
AXES_FAILURE_LIMIT = env.int('AXES_FAILURE_LIMIT', default=5)
AXES_COOLOFF_TIME = timedelta(minutes=env.int('AXES_COOLOFF_MINUTES', default=30))
AXES_LOCKOUT_PARAMETERS = ['username']
# A correct password clears the counter, so five typos spread over a month
# never add up to a lockout.
AXES_RESET_ON_SUCCESS = True
# Sign-in accepts an email address or a username, case-insensitively (see
# core.auth_backends). Without this, 'Sam@yard.co' and 'sam@yard.co' would
# count as two separate identities and each get its own five attempts.
AXES_USERNAME_FORM_FIELD = 'username'
AXES_USERNAME_CALLABLE = 'core.axes_username.normalise_username'
AXES_LOCKOUT_TEMPLATE = 'registration/lockout.html'
# 429 is the honest status for "too many attempts, try later". The default
# is 403, which reads as "forbidden forever".
AXES_HTTP_RESPONSE_CODE = 429
# axes.W006 warns that AXES_LOCKOUT_PARAMETERS has no 'ip_address', on the
# grounds that an attacker could rotate identifiers to dodge the limit.
# That warning does not apply to a username-only lockout: rotating IP
# address, user agent or cookies changes nothing, because the counter keys
# on the account being attacked. The real trade-off (deliberate lockout of
# a known colleague) is documented above and bounded by AXES_COOLOFF_TIME.
SILENCED_SYSTEM_CHECKS = ['axes.W006']

# Content-Security-Policy (django-csp)
# -----------------------------------
# REPORT-ONLY on purpose. The browser reports what a policy WOULD block and
# blocks nothing, so this cannot break a page. Watch the browser console for
# a week, then move this dict to CONTENT_SECURITY_POLICY to enforce it.
#
# Every script this app serves is self-hosted (htmx, Alpine and Leaflet are
# vendored under static/js), and PostHog is proxied through /ingest/ on this
# origin, so 'self' covers almost everything.
#
# KNOWN WEAK POINT: script-src still allows 'unsafe-inline' and
# 'unsafe-eval'. base.html and six other templates carry inline <script>
# blocks and Django's json_script filter emits more, and Alpine.js evaluates
# its x- attributes with new Function(). Removing these two needs per-tag
# nonces and Alpine's CSP build. Until then the real protection comes from
# the other directives: connect-src and img-src stop an injected script
# sending data anywhere off this origin, and form-action stops it retargeting
# a form post.
CSP_POLICY = {
    'DIRECTIVES': {
        'default-src': ["'self'"],
        'script-src': ["'self'", "'unsafe-inline'", "'unsafe-eval'"],
        # Inline style="..." attributes appear across the templates.
        'style-src': ["'self'", "'unsafe-inline'"],
        # data: for inline SVG icons, blob: for the client-side image
        # preview on photo upload, and the OpenStreetMap tile server for
        # the optional map layer (see static/js/location_map.js).
        'img-src': ["'self'", 'data:', 'blob:', 'https://tile.openstreetmap.org'],
        'font-src': ["'self'"],
        # This is the directive that matters most against an injected
        # script: it decides where the page may send data.
        'connect-src': ["'self'"],
        # 'self' for one frame: the invoice list's pane shows an invoice's
        # PDF (invoicing.views.invoice_pdf with ?inline=1). No other site
        # can be framed, and frame-ancestors below still stops any site
        # framing this one; only that PDF response relaxes it to 'self'.
        'frame-src': ["'self'"],
        'object-src': ["'none'"],
        'base-uri': ["'self'"],
        # Stops an injected <form> posting credentials to another host.
        'form-action': ["'self'"],
        # Same intent as X_FRAME_OPTIONS above, in the modern header.
        'frame-ancestors': ["'none'"],
    },
}

# When the PostHog proxy is off, browsers talk to posthog.com directly and
# need those hosts allowed. With the proxy on (the default) they never do.
if POSTHOG_API_KEY and not POSTHOG_PROXY:
    CSP_POLICY['DIRECTIVES']['connect-src'] += [POSTHOG_HOST, POSTHOG_ASSET_HOST]
    CSP_POLICY['DIRECTIVES']['script-src'] += [POSTHOG_ASSET_HOST]

# The films of the feature pages, when they are on another host.
if MARKETING_VIDEO_URL.startswith(('https://', 'http://')):
    _video_host = urlsplit(MARKETING_VIDEO_URL)
    CSP_POLICY['DIRECTIVES']['media-src'] = ["'self'", f'{_video_host.scheme}://{_video_host.netloc}']

# The "Sign in with Google" button posts a form to this site, which answers
# with a redirect to Google. Chrome applies form-action to that redirect
# too, so Google's sign-in host has to be allowed or the button is blocked.
if GOOGLE_SIGN_IN_ENABLED:
    CSP_POLICY['DIRECTIVES']['form-action'] += ['https://accounts.google.com']
# The same for "Sign in with Apple" on the website.
if APPLE_SIGN_IN_WEB:
    CSP_POLICY['DIRECTIVES']['form-action'] += ['https://appleid.apple.com']
# The Pay button and "Connect Stripe" post here, then go on to Stripe's
# hosted pages (Checkout, and Connect onboarding).
if PAYMENTS_ENABLED:
    CSP_POLICY['DIRECTIVES']['form-action'] += ['https://checkout.stripe.com', 'https://connect.stripe.com']

# Set CSP_ENFORCE=True to switch from reporting to blocking. Do that only
# after the report-only console is quiet.
if env.bool('CSP_ENFORCE', default=False):
    CONTENT_SECURITY_POLICY = CSP_POLICY
else:
    CONTENT_SECURITY_POLICY_REPORT_ONLY = CSP_POLICY

# Logging — surface slow-request warnings AND unhandled-exception
# tracebacks in the host's console logs. Django's default console handler
# only fires when DEBUG=True, which leaves production 500s invisible.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    # Root logger: every app module (invoicing, notifications, xero_integration,
    # health, billing...) logs through it. Without this only 'django' and
    # 'core' had a handler, so a logger.exception() in a Celery task or a
    # view outside core fell through to Python's last-resort handler —
    # WARNING and above only, and with no formatting.
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'performance': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'core': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Security settings for production (applied when DEBUG=False)
if not DEBUG:
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # Both Railway and Vercel terminate TLS at the edge and forward the
    # original scheme in X-Forwarded-Proto, so this header is what makes
    # request.is_secure() correct behind them. It must be set *before*
    # SECURE_SSL_REDIRECT, or every HTTPS request looks like plain HTTP
    # and redirects to itself forever.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    # Redirect plain HTTP to HTTPS. On by default; set SECURE_SSL_REDIRECT=False
    # in the environment to switch it off without a deploy if a proxy in front
    # ever stops sending X-Forwarded-Proto.
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)
    # Railway's platform healthcheck reaches the container over plain HTTP
    # with no X-Forwarded-Proto. Without this exemption it gets a 301 and
    # the deploy is marked unhealthy. Paths are regexes without the leading
    # slash. The view returns no data beyond {"status": "ok"}.
    SECURE_REDIRECT_EXEMPT = [r'^_health/$', r'^_health/web/$']
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    # Trim the referer sent to third parties (the PostHog CDN, any external
    # link) to the origin. Full URLs here carry record IDs.
    SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# Debug toolbar (only in DEBUG mode)
if DEBUG:
    INSTALLED_APPS += ['debug_toolbar']
    # After GZipMiddleware, or the toolbar cannot read compressed responses.
    MIDDLEWARE.insert(
        MIDDLEWARE.index('django.middleware.gzip.GZipMiddleware') + 1,
        'debug_toolbar.middleware.DebugToolbarMiddleware',
    )
    INTERNAL_IPS = ['127.0.0.1']
# QA runs: keep DEBUG on but drop the toolbar so it can't intercept clicks.
if DEBUG and os.environ.get('QA_NO_TOOLBAR'):
    INSTALLED_APPS = [a for a in INSTALLED_APPS if a != 'debug_toolbar']
    MIDDLEWARE = [m for m in MIDDLEWARE if 'debug_toolbar' not in m]


# Start Sentry last, so every setting it reads is already defined. A no-op
# when SENTRY_DSN is empty.
from core import monitoring as _monitoring  # noqa: E402

_monitoring.init(
    dsn=SENTRY_DSN,
    environment=SENTRY_ENVIRONMENT,
    release=SENTRY_RELEASE,
    traces_sample_rate=SENTRY_TRACES_SAMPLE_RATE,
)
