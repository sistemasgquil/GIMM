"""
Configuración principal de GIMM.
Compatible con Linux, Docker y Windows 11.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# =====================================================
# RUTAS DEL PROYECTO
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

# Cargar variables de entorno desde backend/.env
load_dotenv(BASE_DIR / '.env')


# =====================================================
# SEGURIDAD
# =====================================================

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'clave-temporal-solo-desarrollo-gimm'
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() == 'true'

# Leer los hosts personalizados desde .env
#ALLOWED_HOSTS = [
 #   host.strip()
  #  for host in os.environ.get(
   #     'DJANGO_ALLOWED_HOSTS',
    #    '127.0.0.1,localhost,192.168.1.101,192.168.1.102,192.168.1.103,192.168.1.104,192.168.1.105,192.168.1.106,192.168.1.107,192.168.1.108,192.168.1.109,192.168.1.110'
    #).split(',')
    #if host.strip()
#]
ALLOWED_HOSTS = ['*']

# Garantizar que estos hosts siempre estén permitidos
for host in ['localhost', '127.0.0.1', '192.168.1.105']:
    if host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(host)


# =====================================================
# APLICACIONES
# =====================================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Aplicaciones GIMM
    'accounts',

    # API REST para Flutter
    'rest_framework',
    'rest_framework.authtoken',
]


# =====================================================
# MIDDLEWARE
# =====================================================

MIDDLEWARE = [
    'accounts.middleware.PrivateNetworkHostMiddleware',

    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# =====================================================
# CONFIGURACIÓN GENERAL
# =====================================================

ROOT_URLCONF = 'config.urls'

WSGI_APPLICATION = 'config.wsgi.application'


# =====================================================
# PLANTILLAS
# =====================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',

        'DIRS': [
            BASE_DIR / 'config' / 'templates',
        ],

        'APP_DIRS': True,

        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


# =====================================================
# BASE DE DATOS POSTGRESQL
# =====================================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',

        'NAME': os.environ.get('DB_NAME', 'gimm'),

        'USER': os.environ.get('DB_USER', 'gimm_user'),

        # La contraseña se obtiene de backend/.env
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),

        'HOST': os.environ.get('DB_HOST', '127.0.0.1'),

        'PORT': os.environ.get('DB_PORT', '5432'),

        'CONN_MAX_AGE': 60,
    }
}


# =====================================================
# VALIDACIÓN DE CONTRASEÑAS
# =====================================================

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


# =====================================================
# IDIOMA Y ZONA HORARIA
# =====================================================

LANGUAGE_CODE = 'es-ec'

TIME_ZONE = 'America/Guayaquil'

USE_I18N = True

USE_TZ = True


# =====================================================
# ARCHIVOS ESTÁTICOS
# =====================================================

STATIC_URL = '/static/'

STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },

    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}


# =====================================================
# ARCHIVOS MULTIMEDIA
# =====================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# =====================================================
# AUTENTICACIÓN
# =====================================================

LOGIN_URL = '/login/'

LOGIN_REDIRECT_URL = '/socios/'

LOGOUT_REDIRECT_URL = '/login/'


# =====================================================
# CONFIGURACIÓN DE CORREO ELECTRÓNICO
# =====================================================

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

EMAIL_HOST = os.environ.get(
    'EMAIL_HOST',
    'smtp.gmail.com'
)

EMAIL_PORT = int(
    os.environ.get('EMAIL_PORT', '587')
)

EMAIL_USE_TLS = True

EMAIL_HOST_USER = os.environ.get(
    'EMAIL_HOST_USER',
    ''
)

EMAIL_HOST_PASSWORD = os.environ.get(
    'EMAIL_HOST_PASSWORD',
    ''
)

DEFAULT_FROM_EMAIL = EMAIL_HOST_USER


# =====================================================
# API REST PARA FLUTTER
# =====================================================

REST_FRAMEWORK = {

    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],

    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],

    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],

}


# =====================================================
# CONFIGURACIÓN ADICIONAL
# =====================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# =====================================================
# SEGURIDAD HTTP
# =====================================================

if not DEBUG:

    SECURE_CONTENT_TYPE_NOSNIFF = True

    SESSION_COOKIE_SECURE = True

    CSRF_COOKIE_SECURE = True

    SECURE_REFERRER_POLICY = 'same-origin'