# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import os
import subprocess

project = Path(SPECPATH).resolve()
helper = Path(workpath).resolve() / 'GearControl.exe'
helper.parent.mkdir(parents=True, exist_ok=True)
csc = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework/v4.0.30319/csc.exe'
subprocess.run([csc, '/nologo', '/utf8output', '/optimize+', '/platform:x86',
                f'/out:{helper}', project / 'native/GearControl.cs'], check=True)

a = Analysis(
    [str(project / 'GroupBattleUI.py')],
    pathex=[],
    binaries=[],
    datas=[(str(project / 'assets/moonlit-mountains.png'), 'assets'), (str(helper), 'native')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='JinshuGroupBattle-v9',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
