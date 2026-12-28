"""RefGuardian desktop launcher: starts the app on this computer only and opens the browser.

Used by the one click builds (PyInstaller). It runs the same app.py as run_app.sh, bound to
127.0.0.1, so nothing is reachable from other computers. Close this window to stop RefGuardian.
"""
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def base_dir() -> Path:
    # PyInstaller unpacks data next to the executable (sys._MEIPASS); from source, the repo root
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def free_port(start: int = 8501) -> int:
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise SystemExit("No free port between 8501 and 8550.")


def open_when_ready(url: str, port: int) -> None:
    for _ in range(120):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                if os.environ.get("REFCHECK_NO_BROWSER") != "1":
                    webbrowser.open(url)
                return
        time.sleep(0.5)


def main() -> None:
    root = base_dir()
    os.chdir(root)                                   # app.py finds examples/ and .streamlit/ here
    os.environ.setdefault("REFCHECK_DEPLOYMENT", "local")
    port = int(os.environ.get("REFCHECK_PORT") or free_port())
    url = f"http://127.0.0.1:{port}"
    print(f"RefGuardian is running at {url}  (close this window to stop it)")
    threading.Thread(target=open_when_ready, args=(url, port), daemon=True).start()
    from streamlit.web import cli as stcli
    sys.argv = ["streamlit", "run", str(root / "app.py"), "--server.address=127.0.0.1",
                f"--server.port={port}", "--server.headless=true", "--browser.gatherUsageStats=false",
                "--global.developmentMode=false"]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
