# PyInstaller build recipe for Steadeye (Windows).
# Build:  python -m PyInstaller steadeye.spec --noconfirm --distpath ..\dist --workpath ..\build
# Result: ..\dist\Steadeye\Steadeye.exe  (a folder app; zip the folder to share it)
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

datas = collect_data_files("mediapipe")          # face-mesh model files
datas += [("LICENSE", "."), ("THIRD_PARTY_NOTICES.md", "."), ("README.md", "."), ("assets/steadeye.ico", "assets")]
binaries = collect_dynamic_libs("mediapipe")
binaries += [("camera_ds/dist/bin/x64/softcam.dll", "camera_ds")]   # Steadeye Camera (build camera_ds/softcam.sln first)

a = Analysis(
    ["steadeye.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=["filters.eye_contact", "filters.base", "core.camera_manager", "camera_out",
                   "pygrabber.dshow_graph", "comtypes"],
    excludes=["jax", "jaxlib", "IPython", "tkinter.test"],   # matplotlib/scipy: mediapipe imports them
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Steadeye",
    console=False,              # no black console window
    icon="assets/steadeye.ico",
    upx=False,                  # UPX makes antivirus false alarms more likely
)
coll = COLLECT(exe, a.binaries, a.datas, name="Steadeye", upx=False)
