@echo off
REM Build the RefGuardian desktop program on Windows. Needs Python 3.10 or newer, once, on the build machine.
REM Result: RefGuardian-Windows.zip. Users unzip it and double click RefGuardian.exe (no Python needed).
cd /d "%~dp0\.."
if not exist ".build-venv\Scripts\python.exe" python -m venv .build-venv || goto :error
".build-venv\Scripts\python.exe" -m pip install -q --upgrade pip
".build-venv\Scripts\python.exe" -m pip install -q -r requirements-lock.txt pyinstaller || goto :error
".build-venv\Scripts\pyinstaller.exe" desktop\refguardian.spec --noconfirm || goto :error
powershell -NoProfile -Command "Compress-Archive -Force dist\RefGuardian RefGuardian-Windows.zip" || goto :error
echo Done: RefGuardian-Windows.zip
goto :eof
:error
echo Build failed.
pause
