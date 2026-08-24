# build/windows/scribd2pdf.spec — build do executável Windows (PyInstaller)
# Execute a partir da raiz do repositório:
#   pyinstaller --clean -y --workpath build/.pyinstaller build/windows/scribd2pdf.spec
# Gera dist\scribd2pdf\scribd2pdf.exe (pasta única, pronta para o Inno Setup).
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parents[1]  # raiz do repositório

# O hook oficial do Playwright inclui seu driver Node no executável.
datas = [(str(ROOT / "scribd2pdf" / "tessdata"), "tessdata")]
if (ROOT / "vendor/tesseract").is_dir():     # opcional: tesseract embutido
    datas.append((str(ROOT / "vendor/tesseract"), "vendor/tesseract"))

a = Analysis(
    [str(ROOT / "scribd2pdf" / "windows.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=["scribd2pdf", "PIL._tkinter_finder", "img2pdf", "ocrmypdf"],
    excludes=["pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="scribd2pdf",
          console=False, icon=None)
coll = COLLECT(exe, a.binaries, a.datas, name="scribd2pdf")
