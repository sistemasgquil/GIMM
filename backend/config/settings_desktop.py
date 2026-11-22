from pathlib import Path
import os

from .settings import *

# ==========================================
# CONFIGURACIÓN GIMM ESCRITORIO
# ==========================================

# Directorio permanente de datos del usuario.
DATA_DIR = Path(
    os.environ.get(
        'XDG_DATA_HOME',
        str(Path.home() / '.local' / 'share')
    )
) / 'GIMM'

DATA_DIR.mkdir(parents=True, exist_ok=True)

# Base de datos SQLite independiente.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': DATA_DIR / 'gimm_desktop.sqlite3',
        'OPTIONS': {
            'timeout': 30,
        },
    }
}

# Archivos multimedia y respaldos.
MEDIA_ROOT = DATA_DIR / 'media'
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

BACKUP_DIR = DATA_DIR / 'backups'
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# Servidor local.
DEBUG = True

ALLOWED_HOSTS = [
    '127.0.0.1',
    'localhost',
]

# Archivos estáticos incluidos en el paquete.
STATIC_ROOT = BASE_DIR / 'staticfiles_desktop'