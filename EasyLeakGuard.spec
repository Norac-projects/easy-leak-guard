# Build with: pyinstaller EasyLeakGuard.spec

a = Analysis(
    ["main.py"],
    pathex=["src"],
    binaries=[],
    datas=[],
    hiddenimports=[],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="EasyLeakGuard",
    console=False,
    upx=True,
    uac_admin=True,
)
