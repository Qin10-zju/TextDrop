"""Exercise normal and abnormal Edge cleanup without touching existing profiles."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import psutil

from _verify_fullscreen import browser, test_directory


def processes(root):
    """Observe only. The test never terminates processes discovered by name or PID."""
    found = set()
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() != "msedge.exe":
            continue
        try:
            if any(arg.startswith(f"--user-data-dir={root}{os.sep}") for arg in p.cmdline()):
                found.add(p.pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return found


def crash(root):
    with patch.object(tempfile, "tempdir", root), browser() as cdp:
        assert cdp.eval("1+1") == 2 and processes(root)
        os._exit(17)  # Deliberately skip Python cleanup in this disposable worker.


def verify(root):
    assert not processes(root)
    with patch.object(tempfile, "tempdir", root):
        with browser() as outer:
            original = processes(root)
            assert original
            with browser() as inner:
                assert inner.eval("1+1") == 2
                second = processes(root) - original
                assert second
            assert not second.intersection(processes(root))
            assert outer.eval("1+1") == 2
        assert not processes(root) and not list(Path(root).iterdir())
        print("PASS normal close and two independent browsers")

        for kind in ["startup", "assertion", "disconnect"]:
            def fail_connect(_):
                raise ConnectionError("fixture")

            try:
                with (browser(fail_connect) if kind == "startup" else browser()) as cdp:
                    if kind == "assertion":
                        raise AssertionError("fixture")
                    cdp.close()  # No working CDP channel during finalization.
            except (ConnectionError, AssertionError) as exc:
                assert str(exc) == "fixture"
            else:
                assert kind == "disconnect"
            assert not processes(root) and not list(Path(root).iterdir()), kind
            print("PASS", kind)

    child = subprocess.run([sys.executable, "-B", __file__, "--crash", root], timeout=40)
    assert child.returncode == 17
    deadline = time.monotonic() + 8
    while processes(root) and time.monotonic() < deadline:
        time.sleep(.1)
    assert not processes(root), "Edge survived the test runner"
    print("PASS abrupt worker exit, no test browser left")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--crash":
        crash(sys.argv[2])
    else:
        with test_directory(prefix="textdrop-lifecycle-") as root:
            verify(root)
