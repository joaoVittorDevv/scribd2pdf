# scribd2pdf.spec — build do executável Windows (PyInstaller)
#   pyinstaller scribd2pdf.spec
# Gera dist\scribd2pdf\scribd2pdf.exe (pasta única, pronta para o Inno Setup).
from pathlib import Path

# O hook oficial do Playwright inclui seu driver Node no executável.
datas = [("tessdata", "tessdata")]
if Path("vendor/tesseract").is_dir():          # opcional: tesseract embutido
    datas.append(("vendor/tesseract", "vendor/tesseract"))

a = Analysis(
    ["gui.py"],
    pathex=["."],
    datas=datas,
    hiddenimports=["scribd2pdf", "PIL._tkinter_finder", "img2pdf", "ocrmypdf"],
    excludes=["pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="scribd2pdf",
          console=False, icon=None)
coll = COLLECT(exe, a.binaries, a.datas, name="scribd2pdf")
