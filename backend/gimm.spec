# -*- mode: python ; coding: utf-8 -*-

import os

from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = []
binaries = []
hiddenimports = []

# Dependencias principales.
paquetes = [
    'django',
    'rest_framework',
    'whitenoise',
    'waitress',
    'weasyprint',
]

for paquete in paquetes:
    paquete_datas, paquete_bins, paquete_hidden = collect_all(paquete)

    datas += paquete_datas
    binaries += paquete_bins
    hiddenimports += paquete_hidden


# Módulos propios de GIMM.
hiddenimports += collect_submodules('accounts')
hiddenimports += collect_submodules('config')


# Añadir carpetas completas como pares (archivo, carpeta destino).
def agregar_carpeta(origen, destino):
    if not os.path.isdir(origen):
        raise FileNotFoundError(
            f'No se encontró la carpeta: {origen}'
        )

    for raiz, directorios, archivos in os.walk(origen):
        ruta_relativa = os.path.relpath(raiz, origen)

        if ruta_relativa == '.':
            carpeta_destino = destino
        else:
            carpeta_destino = os.path.join(
                destino,
                ruta_relativa
            )

        for archivo in archivos:
            ruta_origen = os.path.join(raiz, archivo)
            datas.append((ruta_origen, carpeta_destino))


# Plantillas y archivos estáticos.
agregar_carpeta(
    'config/templates',
    'config/templates'
)

agregar_carpeta(
    'accounts/templates',
    'accounts/templates'
)

agregar_carpeta(
    'accounts/static',
    'accounts/static'
)

agregar_carpeta(
    'staticfiles_desktop',
    'staticfiles_desktop'
)


a = Analysis(
    ['run_desktop.py'],
    pathex=['.'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GIMM',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='GIMM',
)
