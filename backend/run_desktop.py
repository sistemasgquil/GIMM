import os
import threading
import webbrowser

from waitress import serve

# Utilizar la configuración independiente de escritorio.
os.environ.setdefault(
    'DJANGO_SETTINGS_MODULE',
    'config.settings_desktop'
)

from config.wsgi import application

HOST = '127.0.0.1'
PORT = 8765
URL = f'http://{HOST}:{PORT}/'


def abrir_gimm():
    webbrowser.open(URL)


if __name__ == '__main__':
    print('=' * 45)
    print('       GIMM - SISTEMA DE GESTION')
    print('=' * 45)
    print(f'GIMM está iniciando en: {URL}')
    print('Para cerrar GIMM, utiliza Ctrl + C.')
    print('=' * 45)

    threading.Timer(2, abrir_gimm).start()

    serve(
        application,
        host=HOST,
        port=PORT,
        threads=4
    )
