# -*- mode: python ; coding: utf-8 -*-
# Батя Downloader — PyInstaller spec (v4.0 Linux x64)
# Copyright © Borodachamba Studio by Nick Antonov. All rights reserved.

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, collect_all

# collect_all захватывает datas + binaries (.so) + hiddenimports для PIL
pil_datas, pil_binaries, pil_hiddenimports = collect_all('PIL')

datas = (
    collect_data_files('customtkinter')
    + collect_data_files('tkinter')
    + pil_datas
    + [('img/yarlik_progi.png', 'img')]
)

hiddenimports = (
    collect_submodules('customtkinter')
    + collect_submodules('tkinter')
    + pil_hiddenimports
    + [
        '_tkinter',
        'tkinter',
        'tkinter.filedialog',
        'tkinter.font',
        'tkinter.ttk',
        'tkinter.messagebox',
        'yt_dlp',
        'yt_dlp.extractor',
        'yt_dlp.extractor.youtube',
    ]
)

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[
        ('bin/ffmpeg', '.'),
        ('bin/ffprobe', '.'),
    ] + pil_binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='BatyaDownloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='BatyaDownloader',
)
