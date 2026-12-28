#!/usr/bin/env bash
# Build the RefGuardian desktop program on macOS or Linux (the build must run on the system it is for).
# Result: RefGuardian-macOS.zip (RefGuardian.app) or RefGuardian-Linux.tar.gz. Users need no Python.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
[ -x .build-venv/bin/python ] || "$PY" -m venv .build-venv
.build-venv/bin/python -m pip install -q --upgrade pip
.build-venv/bin/python -m pip install -q -r requirements-lock.txt pyinstaller
.build-venv/bin/pyinstaller desktop/refguardian.spec --noconfirm
if [ "$(uname)" = "Darwin" ]; then
  ditto -c -k --keepParent dist/RefGuardian.app RefGuardian-macOS.zip && echo "Done: RefGuardian-macOS.zip"
else
  tar -czf RefGuardian-Linux.tar.gz -C dist RefGuardian && echo "Done: RefGuardian-Linux.tar.gz"
fi
