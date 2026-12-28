"""Desktop launcher helpers (the PyInstaller build itself is tested by the Desktop builds workflow)."""
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "desktop"))
import launcher  # noqa: E402


def test_base_dir_from_source_is_repository_root():
    assert (launcher.base_dir() / "app.py").exists()
    assert (launcher.base_dir() / "examples").is_dir()


def test_free_port_skips_a_port_in_use():
    s = socket.socket()
    s.bind(("127.0.0.1", 0)); s.listen(1)
    taken = s.getsockname()[1]
    try:
        assert launcher.free_port(taken) != taken
    finally:
        s.close()


def test_spec_binds_to_this_computer_only():
    src = (Path(launcher.__file__)).read_text(encoding="utf-8")
    assert "--server.address=127.0.0.1" in src and "gatherUsageStats=false" in src
