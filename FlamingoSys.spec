# -*- mode: python ; coding: utf-8 -*-
#
# Empaquetado de Flamingo Sys como ejecutable de Windows (PyInstaller).
#
#   .venv\Scripts\python.exe -m PyInstaller FlamingoSys.spec --noconfirm
#
# Resultado: dist\FlamingoSys\FlamingoSys.exe (copiar la carpeta entera).
# Los datos NO van dentro: el programa usa %LOCALAPPDATA%\FlamingoSys\data y
# lee la conexión a la nube de %LOCALAPPDATA%\FlamingoSys\.env o de un .env
# junto al .exe. Nunca se empaqueta el .env del proyecto.

from PyInstaller.utils.hooks import collect_data_files

datas = [("src/assets/images", "assets/images")]
datas += collect_data_files("customtkinter")
datas += collect_data_files("CTkMessagebox")

a = Analysis(
    ["src/main.py"],
    pathex=["src"],
    datas=datas,
    hiddenimports=["setup_db"],
    excludes=["pytest"],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FlamingoSys",
    icon="src/assets/images/flamingo.ico",
    console=False,          # sin ventana de consola
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="FlamingoSys", upx=False)
