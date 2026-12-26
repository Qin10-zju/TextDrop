"""In-process HTTP handler tests. Never press a key or read user configuration."""
import asyncio
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

from starlette.requests import Request

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from textdrop import server
from textdrop.delivery import DeliveryGate, DeliveryUncertain, InputBusy, TargetChanged
from textdrop.clipboard import ClipboardRestoreError, ClipboardUnavailable


def request(raw=b"", etag=""):
    async def receive():
        return {"type": "http.request", "body": raw}

    headers = [(b"if-none-match", etag.encode())] if etag else []
    return Request({"type": "http", "headers": headers}, receive)


def data(response):
    return json.loads(response.body)


async def main(root):
    token, mode, epoch = "test", "quicker", 0
    writes = []
    state = server.ServerState(
        get_token=lambda: token, get_language=lambda: "zh", get_auto_enter=lambda: "ctrl+enter",
        paste_text=lambda *args: writes.append(args), press_key=lambda key: writes.append(key),
        mark_client_connected=lambda: None, get_prompt_mode=lambda: mode, get_prompt_epoch=lambda: epoch,
    )
    endpoints = {r.path: r.endpoint for r in server.create_app(state).routes}

    async def write(values, kind="send", credential="test"):
        raw = json.dumps(values).encode() if not isinstance(values, bytes) else values
        return await endpoints["/api/" + kind](request(raw), token=credential)

    for bad in [b"\xff", b"{", [], {}, {"text": 5}, {"text": "", "replace": 1},
                {"text": "", "request_id": 12}, {"text": "", "apply_auto_enter": "yes"}]:
        assert (await write(bad)).status_code == 400
    assert (await write({"text": "test"}, credential="")).status_code == 403
    assert (await write({"key": "invalid"}, "key")).status_code == 400
    assert (await write({"text": "x" * 102401})).status_code == 413
    assert not writes
    assert (await write({"text": "x" * 102400})).status_code == 200
    writes.clear()
    for replace in (False, True):
        for send in (False, True):
            for text in ["  文本\n", ""]:
                response = await write(dict(text=text, replace=replace, apply_auto_enter=send))
                assert data(response) == {"ok": True}
                assert writes[-1] == (text, "enter" if send else "", replace)
    print("PASS desktop semantics, empty draft, UTF-8 boundary, validation and authorization")

    writes.clear()
    message = {"text": "one", "request_id": "a" * 32}
    for _ in range(2):
        assert data(await write(message)) == {"ok": True}
    assert len(writes) == 1
    await write(dict(message, request_id="b" * 32))
    assert len(writes) == 2
    for _ in range(2):
        assert data(await write({"key": "enter", "request_id": "c" * 32}, "key"))["ok"]
    assert writes.count("enter") == 1
    for error, status, name in [
        (ClipboardUnavailable, 409, "clipboard_unavailable"),
        (InputBusy, 409, "busy"),
        (TargetChanged, 409, "target_changed"),
        (DeliveryUncertain, 500, "delivery_uncertain"),
        (RuntimeError, 500, "delivery_uncertain"),
        (ClipboardRestoreError, 200, "clipboard_restore_failed"),
    ]:
        with patch.object(state, "paste_text", side_effect=error):
            response = await write({"text": "test"})
        assert response.status_code == status
        assert data(response)["warning" if status == 200 else "error"] == name
    print("PASS replay, distinct user actions, busy/target/uncertain/clipboard classifications")

    ready, release = threading.Event(), threading.Event()
    def held(*args):
        ready.set()
        assert release.wait(3)
        writes.append("held")

    with patch.object(state, "paste_text", held):
        held_message = dict(message, request_id="d"*32)
        task = asyncio.create_task(write(held_message))
        try:
            assert await asyncio.to_thread(ready.wait, 2)
            assert data(await write(held_message))["error"] == "delivery_uncertain"
            assert data(await write({"key": "enter"}, "key"))["error"] == "busy"
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        finally:
            release.set()
        for _ in range(50):
            if not state.gate._active:
                break
            await asyncio.sleep(.02)
        assert data(await write(held_message))["ok"] and writes.count("held") == 1
    gate = DeliveryGate(lifetime=.05, capacity=2)
    async def gated(index, delay=1):
        return await gate.execute("key", str(index), lambda: writes.append(index),
                                  lambda: True, time.monotonic() + delay)
    assert (await gated(8, -1)).error == "busy" and 8 not in writes
    for index in (1, 2, 3):
        await gated(index)
    assert len(gate._receipts) == 2
    await asyncio.sleep(.08)
    await gated(3)
    assert writes.count(3) == 2
    print("PASS in-flight duplicate, request cancellation, expiry and bounded receipts")

    async def health():
        return data(await endpoints["/api/health"](token=token, prompts=True))

    async def prompts(etag=""):
        return await endpoints["/api/prompts"](request(etag=etag), token=token)

    library = root / "Quicker" / "PromptQuickInput" / "library.json"
    library.parent.mkdir(parents=True)
    assert (await health())["prompt_error"] == "missing"
    library.write_text(json.dumps({"Items":[{"Title":"Mock title","Body":"Fake private body",
                                             "Code":"Do not send this shortcut"}]}), encoding="utf8")
    metadata = await health()
    assert metadata["prompt_available"] and "Fake" not in str(metadata) and "Mock" not in str(metadata)
    response = await prompts()
    body = data(response)
    assert body["items"][0]["body"] == "Fake private body" and "code" not in body["items"][0]
    assert metadata["prompt_version"] == body["version"] and metadata["prompt_scope"] == body["scope"]
    assert (await prompts(response.headers["etag"])).status_code == 304
    epoch += 1
    assert (await prompts(response.headers["etag"])).status_code == 200
    library.write_text("{", encoding="utf8")
    assert (await health())["prompt_error"] == "prompts_unavailable"
    assert (await prompts()).status_code == 503
    with patch.object(server, "read_prompt_source", side_effect=AssertionError("Private source opened")):
        mode = "demo"
        assert (await health())["prompt_available"] and len(data(await prompts())["items"]) == 3
        mode = "off"
        assert not (await health())["prompt_available"]
        assert data(await prompts())["error"] == "prompts_disabled"
    print("PASS health has no bodies, source validation, refresh, off, demo and ETags")

    def change_while_reading():
        nonlocal mode, epoch
        mode, epoch = "off", epoch + 1
        return server.demo_source("zh")

    mode = "quicker"
    with patch.object(server, "read_prompt_source", change_while_reading):
        assert data(await prompts())["error"] == "prompts_disabled"
    def expire():
        nonlocal token
        token = "different"
        return server.demo_source("zh")

    mode = "quicker"
    with patch.object(server, "read_prompt_source", expire):
        assert data(await prompts())["error"] == "token_invalid"
    print("PASS in-flight sharing changes and credential refresh invalidate responses")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, LOCALAPPDATA=tmp, APPDATA=tmp):
        asyncio.run(main(Path(tmp)))
