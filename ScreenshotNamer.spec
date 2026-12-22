# Build on Windows from the repository root with: pyinstaller ScreenshotNamer.spec
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

datas = collect_data_files('rapidocr_onnxruntime')
binaries = collect_dynamic_libs('onnxruntime')
a = Analysis(['main.py'], pathex=[], binaries=binaries, datas=datas,
             hiddenimports=['rapidocr_onnxruntime', 'onnxruntime', 'win32timezone'],
             hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='ScreenshotNamer',
         debug=False, bootloader_ignore_signals=False, strip=False, upx=True, console=False)
