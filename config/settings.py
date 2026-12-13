
import os
from pathlib import Path

from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY is missing from .env")

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "accounts",
    "academics",
    "complaints",
    "notifications",
    "voice",
    "meetings",
    "issues",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "accounts.middleware.SessionMarkerMiddleware",
    "accounts.middleware.StudentRegistrationMiddleware",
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
                "accounts.navigation.navigation",
                "notifications.context_processors.notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.getenv("DB_NAME"),
        "USER": os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
        },
        "CONN_MAX_AGE": 60,
    }
}

# A demo server without MySQL (DEC-368: PythonAnywhere's free plan has no MySQL): DB_ENGINE=sqlite keeps the
# data in one SQLite file (DB_NAME, by default db.sqlite3 in the project folder). The test suite already runs on
# SQLite in CI. SQLite has no row locks (the select_for_update protections become no-ops) and serialises writes
# with its own file lock: fine for a demo, not for a departmental pilot, which stays on MySQL.
if os.getenv("DB_ENGINE", "mysql").strip().lower() == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.getenv("DB_NAME") or str(BASE_DIR / "db.sqlite3"),
            "OPTIONS": {"timeout": 20},
        }
    }

AUTH_USER_MODEL = "accounts.User"


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


def env_bool(name, default):
    return os.getenv(name, str(default)).strip().lower() == "true"


# --- Authentication: Google sign-in for every role (DEC-010) ---------------------------

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "home"
ACCOUNT_LOGOUT_REDIRECT_URL = "account_login"

# allauth: Google sign-in only. Local password login, sign-up and reset are disabled.
SOCIALACCOUNT_ONLY = True
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*"]
ACCOUNT_EMAIL_VERIFICATION = "none"  # Google verifies the email; the adapter checks the claim.
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_LOGOUT_ON_GET = False

# Polish v2: the sun / moon theme toggle in the top bar. Set to False to hide it (for example for
# a demo) without touching any template; a stored choice still applies.
SHOW_THEME_TOGGLE = env_bool("SHOW_THEME_TOGGLE", True)
ACCOUNT_ADAPTER = "accounts.adapters.PortalAccountAdapter"
SOCIALACCOUNT_ADAPTER = "accounts.adapters.PortalSocialAccountAdapter"
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_LOGIN_ON_GET = False  # Sign-in starts with a CSRF-protected POST.
SOCIALACCOUNT_STORE_TOKENS = False  # Only the identity is needed, not Google API access.
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False  # Account linking is decided by our adapter.

GOOGLE_OAUTH_CLIENT_ID = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
GOOGLE_OAUTH_CLIENT_SECRET = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "")

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": ["openid", "email", "profile"],
        "AUTH_PARAMS": {"prompt": "select_account"},
        "OAUTH_PKCE_ENABLED": True,
    }
}
if GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET:
    SOCIALACCOUNT_PROVIDERS["google"]["APP"] = {
        "client_id": GOOGLE_OAUTH_CLIENT_ID,
        "secret": GOOGLE_OAUTH_CLIENT_SECRET,
        "key": "",
    }

# UOL identity rules (see accounts/identity.py). Staff emails are <name>@<code>.uol.edu.pk for an
# active Department, managed in Configuration (DEC-348); there is no staff-domain setting.
# Require Google's hosted-domain (hd) claim, which only Google Workspace accounts carry.
UOL_GOOGLE_REQUIRE_HOSTED_DOMAIN = env_bool("UOL_GOOGLE_REQUIRE_HOSTED_DOMAIN", True)
# Accepted hd values. An active Department's own domain (for example <code>.uol.edu.pk) is
# accepted as well; which hd a real department account sends is not verified yet.
UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS = env_list(
    "UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS", "student.uol.edu.pk,uol.edu.pk"
)
# The first Super Admin's email for `manage.py bootstrap_super_admin` when --email is not given.
UOL_FIRST_SUPER_ADMIN_EMAIL = os.getenv("UOL_FIRST_SUPER_ADMIN_EMAIL", "").strip()
# Demo staff addresses (DEC-327): used while DEBUG is True, or on a demo server where UOL_DEMO_MODE is True
# (DEC-368: the course demo online, until real @<code>.uol.edu.pk staff accounts exist). Only these exact
# addresses are let in as staff; every other staff address still needs an active department's email.
DEMO_STAFF_EMAILS = env_list("DEMO_STAFF_EMAILS")
DEMO_MODE = env_bool("UOL_DEMO_MODE", False)

# --- Hosting (DEC-368) -----------------------------------------------------------------
# Behind a proxy that ends HTTPS (PythonAnywhere), trust its X-Forwarded-Proto so Django builds https
# links (Google's redirect URI must match exactly) and redirects plain http to https.
if env_bool("DJANGO_BEHIND_HTTPS_PROXY", False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

# --- Sessions and cookies --------------------------------------------------------------

# Idle timeout (DEC-327): 30 minutes without activity. Every request extends it.
SESSION_COOKIE_AGE = int(os.getenv("DJANGO_SESSION_COOKIE_AGE", "1800"))
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"  # Lax keeps the session on Google's top-level redirect back.
SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", not DEBUG)
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"

USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Application CSS, self-hosted fonts and vendored Bootstrap 5.3.3 (DEC-100).
STATICFILES_DIRS = [BASE_DIR / "static"]
# Cache-busting: in production (DEBUG off) collectstatic writes hashed file names, so a changed
# app.css or app.js always has a new URL. In DEBUG the `versioned` template tag
# (accounts/templatetags/assets.py) appends the file's modification time instead.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage" if DEBUG
        else "config.storage.HashedStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Batch Advisors are notified of what students start in their classes (DEC-369). The older
# student-side notification tests turn it off to keep their counts exact.
ADVISOR_NOTIFICATIONS = env_bool("ADVISOR_NOTIFICATIONS", True)
