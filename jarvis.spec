# jarvis.spec - PyInstaller configuration for building JARVIS.exe
# Build with: pyinstaller jarvis.spec

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[str(Path('.').resolve())],
    binaries=[],
    datas=[
        # Include OpenCV Haar cascades
        ('modules', 'modules'),
        ('data', 'data'),
    ],
    hiddenimports=[
        'speech_recognition',
        'pyttsx3',
        'pyttsx3.drivers',
        'pyttsx3.drivers.sapi5',   # Windows TTS driver
        'cv2',
        'pyautogui',
        'psutil',
        'pystray',
        'PIL',
        'anthropic',
        'tkinter',
        'tkinter.ttk',
        'tkinter.scrolledtext',
        'comtypes',                # Required by pyttsx3 on Windows
        'comtypes.client',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'numpy.testing',
        'scipy',
        'pandas',
        'IPython',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='JARVIS',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # No console window (background operation)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,              # Add icon='assets/jarvis.ico' if you have one
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='JARVIS',
)
