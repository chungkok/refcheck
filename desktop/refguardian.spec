# PyInstaller recipe for the RefGuardian desktop build. Run from the repository root:
#   pyinstaller desktop/refguardian.spec --noconfirm
# Output: dist/RefGuardian/ (a folder with the RefGuardian program and everything it needs).
import sys
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules, copy_metadata

ROOT = SPECPATH + "/.."
sys.path.insert(0, ROOT)          # so the refcheck package and everything it imports is traced
# app.py runs as a script inside Streamlit, so PyInstaller cannot see its imports: list them.
datas = [(ROOT + "/app.py", "."), (ROOT + "/refcheck", "refcheck"), (ROOT + "/examples", "examples"),
         (ROOT + "/.streamlit", ".streamlit"), (ROOT + "/LICENSE", "."), (ROOT + "/docs/PRIVACY.md", "docs")]
binaries, hidden = [], []
d, b, h = collect_all("streamlit")                # its web files, static assets and dynamic imports
datas += d; binaries += b; hidden += h
datas += collect_data_files("docx")                 # python-docx's default Word template
datas += collect_data_files("altair")               # chart schemas used by streamlit
for pkg in ("streamlit", "pandas", "python-docx", "pypdf", "openpyxl", "requests"):
    datas += copy_metadata(pkg)

a = Analysis([ROOT + "/desktop/launcher.py"], pathex=[ROOT], binaries=binaries, datas=datas,
             hiddenimports=hidden + collect_submodules("refcheck") + ["docx", "pypdf", "openpyxl", "lxml.etree"], excludes=["tkinter", "matplotlib", "IPython", "pytest", "pandas.tests", "numpy.tests",
                       "pyarrow.tests", "scipy", "sklearn", "torch", "notebook", "jupyter"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="RefGuardian", console=True,
          icon=None, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="RefGuardian", upx=False)
app = BUNDLE(coll, name="RefGuardian.app", bundle_identifier="org.refguardian.app") if __import__("sys").platform == "darwin" else None
