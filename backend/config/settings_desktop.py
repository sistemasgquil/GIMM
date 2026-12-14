from pathlib import Path
import os

from .settings import *

# ==========================================
# CONFIGURACIÓN GIMM ESCRITORIO
# ==========================================

# ==========================================
# CARPETA PERMANENTE DE DATOS
# ==========================================

if os.name == 'nt':
    # Windows: C:\Users\Usuario\AppData\Roaming\GIMM
    DATA_DIR = Path(
        os.environ.get(
            'APPDATA',
            str(Path.home() / 'AppData' / 'Roaming')
        )
    ) / 'GIMM'
else:
    # Linux: ~/.local/share/GIMM
    DATA_DIR = Path(
        os.environ.get(
            'XDG_DATA_HOME',
            str(Path.home() / '.local' / 'share')
        )
    ) / 'GIMM'

DATA_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# BASE DE DATOS SQLITE
# ==========================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': DATA_DIR / 'gimm_desktop.sqlite3',
        'OPTIONS': {
            'timeout': 30,
        },
    }
}

# ==========================================
# ARCHIVOS MULTIMEDIA Y RESPALDOS
# ==========================================

MEDIA_ROOT = DATA_DIR / 'media'
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

BACKUP_DIR = DATA_DIR / 'backups'
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# SERVIDOR LOCAL
# ==========================================

DEBUG = False

ALLOWED_HOSTS = [
    '127.0.0.1',
    'localhost',
]

# ==========================================
# ARCHIVOS ESTÁTICOS
# ==========================================

STATIC_URL = '/static/'

STATIC_ROOT = BASE_DIR / 'staticfiles_desktop'
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}