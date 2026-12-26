"""Run the Windows checks with synthetic inputs and isolated browser profiles."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
TESTS = [
    "server", "desktop", "clipboard", "edge_cleanup", "delivery_ui", "draft_clear",
    "prompt_panel", "prompt_refresh", "prompt_workflow", "fixes", "keypad",
    "readonly_focus", "fullscreen", "buttons",
]


def main():
    from _verify_prompt_refresh import local_app

    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONUTF8="1", NO_PROXY="localhost,127.0.0.1")
    env.pop("TEXTDROP_TEST_SHOTS", None)
    env.pop("TEXTDROP_TEST_PORT", None)
    failures = []

    def run(name):
        print(f"\n--- {name} ---", flush=True)
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / f"_verify_{name}.py")],
                              cwd=ROOT, env=env, timeout=150)
        if proc.returncode:
            failures.append(name)
            if name == "edge_cleanup":
                raise RuntimeError("Stop: browser lifecycle regression.")

    for name in TESTS[:-2]:
        run(name)
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, LOCALAPPDATA=tmp, APPDATA=tmp):
        writes = []
        with local_app(writes) as url:
            env["TEXTDROP_TEST_PORT"] = str(urlsplit(url).port)
            for name in TESTS[-2:]:
                run(name)
        if writes:
            failures.append("unexpected requests")
    if failures:
        raise SystemExit(f"Failed: {', '.join(failures)}")
    print(f"\nPASS {len(TESTS)} isolated suites")


if __name__ == "__main__":
    main()
