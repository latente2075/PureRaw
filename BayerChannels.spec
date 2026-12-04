from PyInstaller.utils.hooks import collect_all, collect_submodules

# Collect package data, binaries and import metadata needed by rawpy and
# tkinterdnd2. Pillow image plugins are collected explicitly as hidden modules.
rawpy_data = collect_all('rawpy')
dnd_data = collect_all('tkinterdnd2')

rawpy_datas, rawpy_binaries, rawpy_hiddenimports = rawpy_data
dnd_datas, dnd_binaries, dnd_hiddenimports = dnd_data

datas = rawpy_datas + dnd_datas
binaries = rawpy_binaries + dnd_binaries
hiddenimports = (
    rawpy_hiddenimports
    + dnd_hiddenimports
    + collect_submodules('PIL')
    + ['rawpy', 'tkinterdnd2']
)

a = Analysis(
    ['bayer_gui_en.py'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=[
        'IPython',
        'jupyter',
        'notebook',
        'pytest',
        'sphinx',
        'matplotlib',
        'pandas',
        'scipy',
        'PyQt5',
        'PyQt6',
        'PySide2',
        'PySide6'
    ],
    optimize=2,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='PureRaw',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)