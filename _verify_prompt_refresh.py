"""Edge touch regression against an isolated TextDrop server and synthetic Quicker files.

Run .venv/Scripts/python.exe -B _verify_prompt_refresh.py with websocket-client installed.
"""
import hashlib
import json
import os
import secrets
import socket
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import uvicorn

from _verify_fullscreen import browser, tap

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


@contextmanager
def local_app(writes):
    from textdrop.server import ServerState, create_app

    token = secrets.token_hex()
    app = create_app(ServerState(
        get_token=lambda: token, get_language=lambda: "zh", get_auto_enter=lambda: "",
        paste_text=lambda *_: writes.append("paste"), press_key=lambda *_: writes.append("key"),
        mark_client_connected=lambda: None,
    ))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started, "Loopback server failed to start"
            yield f"http://127.0.0.1:{sock.getsockname()[1]}/?token={token}"
        finally:
            server.should_exit = True
            thread.join(timeout=5)


def save(path, **values):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"Version": 1, **values}), encoding="utf-8-sig")
    temporary.replace(path)


def verify(cdp, root, url, writes):
    def wait(expression, timeout=7):
        limit = time.monotonic() + timeout
        while time.monotonic() < limit:
            if cdp.eval(expression):
                return
            time.sleep(.06)
        raise AssertionError(expression)

    def foreground(change):
        other = cdp.send("Target.createTarget", url="about:blank")["targetId"]
        wait("document.hidden", 2)
        change()
        cdp.send("Page.bringToFront")
        wait("!document.hidden", 2)
        cdp.send("Target.closeTarget", targetId=other)

    library = root / "library.json"
    catalog = root / "categories-v1.json"
    rows = [dict(Id=f"{i+1:032x}", Title=f"提示词{i}", Body=f"测试正文{i}", Category="甲")
            for i in range(26)]
    rows[-1]["Category"] = "乙"
    categories = [dict(Id="b" * 32, Name="乙"), dict(Id="a" * 32, Name="甲")]
    save(library, Items=rows)
    save(catalog, Categories=categories)
    cdp.send("Emulation.setDeviceMetricsOverride", width=390, height=844, mobile=True, deviceScaleFactor=1)
    cdp.send("Emulation.setTouchEmulationEnabled", enabled=True)
    cdp.send("Page.navigate", url=url)
    js = cdp.eval
    wait("document.querySelector('#promptsButton')?.offsetHeight > 0")
    # Full responses for these 26 records exceed 2KB. Small version checks do not count.
    js("""window.hits = (path, min=0) => performance.getEntriesByType('resource')
        .filter(e => new URL(e.name).pathname===path && e.decodedBodySize>=min).length;
        window.fullLoads = () => hits('/api/prompts', 2048);
        window.cats = () => [...document.querySelectorAll('.prompt-cat')].map(b=>b.dataset.cat).join();
        textInput.value='草稿  ';""")
    wait("hits('/api/health')>=1", 2)
    assert js("hits('/api/prompts')===0 && !promptData"), "Prompt bodies fetched on landing"
    rows[0].update(Title="改名")
    rows[1].update(Archived=True, Pinned=True)
    rows[2].update(Pinned=True)
    rows.append(dict(Id="f" * 32, Title="新增", Body="新增正文", Category="乙"))
    save(library, Items=rows)
    tap(cdp, "#promptsButton")
    wait("promptItems.textContent.includes('改名') && promptItems.textContent.includes('新增')", 2)
    assert js(f"""cats()==='乙,甲,' && promptPinList.querySelector('.prompt-pin').dataset.id==='{rows[2]["Id"]}'
        && !promptSheet.querySelector('[data-id="{rows[1]["Id"]}"]') && fullLoads()===1""")
    print("PASS open refresh, pin, archive, add and category order")

    tap(cdp, "#promptPinsToggle")
    tap(cdp, "#promptFilter")
    tap(cdp, '.prompt-cat[data-cat="甲"]')
    js("promptItems.scrollTop=320")
    assert js("promptItems.scrollTop===320")
    rows[10]["Body"] = "更新正文"
    save(library, Items=rows)
    wait("promptItems.textContent.includes('更新正文')")
    assert js("""Math.abs(promptItems.scrollTop-320)<2 && textInput.value==='草稿  ' &&
        promptFilter.classList.contains('filtered') && !!promptItems.querySelector('#promptAll')""")
    tap(cdp, f'.prompt-item[data-id="{rows[10]["Id"]}"]')
    assert js(r"textInput.value==='草稿  \n更新正文'")
    tap(cdp, "#promptUndo")
    tap(cdp, "#promptsButton")
    js("promptItems.scrollTop=0")
    tap(cdp, "#promptAll")
    assert js("promptPinsToggle.getAttribute('aria-expanded')==='false' && textInput.value==='草稿  '")
    health = js("hits('/api/health')")
    wait(f"hits('/api/health')>{health}")
    time.sleep(.3)
    assert js("fullLoads()===2"), "Unchanged library downloaded again"
    print("PASS heartbeat, filter, scroll position, fold, insert, undo and no duplicate full response")

    foreground(lambda: save(catalog, Categories=categories[::-1]))
    wait("cats()==='甲,乙,'", 2)
    library.write_text("{", encoding="utf-8")
    wait("toastBackdrop.classList.contains('show') && toast.textContent.length>0")
    assert js("promptItems.textContent.includes('更新正文') && textInput.value==='草稿  '")
    rows[10]["Body"] = "修复正文"
    save(library, Items=rows)
    wait("promptItems.textContent.includes('修复正文')")
    wait("!toastBackdrop.classList.contains('show')")
    print("PASS foreground refresh, metadata-only change, malformed file warning and recovery")

    tap(cdp, "#promptSheetClose")
    foreground(lambda: save(library, Items=[]))
    wait("promptsButton.hidden", 2)
    save(library, Items=rows[:1])
    wait("!promptsButton.hidden")
    tap(cdp, "#promptsButton")
    wait("promptItems.textContent.includes('改名')", 2)
    print("PASS empty library and first addition")

    profiles = root.with_suffix(".profiles")
    selected = profiles / "selected.json"
    scope = hashlib.sha256(b"PromptQuickInput.Sync.2:library:test").hexdigest()[:32]
    account = profiles / scope
    account.mkdir(parents=True)
    save(account / "sync-connection-v1.json", Schema=2, Account="test", Device="d" * 32, Space=scope)
    save(account / "library.json", Items=[dict(Id="e" * 32, Title="独立账号", Body="测试正文", Category="丙")])
    foreground(lambda: selected.write_text(json.dumps(scope), encoding="utf-8"))
    wait("promptItems.textContent.includes('独立账号') && !promptSheet.textContent.includes('改名')", 2)
    foreground(lambda: selected.write_text(json.dumps("bad"), encoding="utf-8"))
    wait("promptsButton.hidden && !promptSheet.querySelector('[data-id]')", 2)
    foreground(selected.unlink)
    wait("!promptsButton.hidden && promptItems.textContent.includes('改名')", 2)
    wait("!toastBackdrop.classList.contains('show')")
    tap(cdp, "#promptSheetClose")
    assert js("textInput.value==='草稿  '") and writes == []
    tap(cdp, "#dropSendButton")
    wait("textInput.value===''")
    assert writes == ["paste"]
    print("PASS profile switch, invalid pointer, recovery and one intentional stub delivery")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, browser() as client:
        root = Path(tmp) / "Quicker" / "PromptQuickInput"
        root.mkdir(parents=True)
        writes = []
        with patch.dict(os.environ, LOCALAPPDATA=tmp), local_app(writes) as url:
            verify(client, root, url, writes)
