# Copyright (C) 2026  alone-tree
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from __future__ import annotations

import asyncio
import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import uvicorn
from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from .clipboard import ClipboardRestoreError, ClipboardUnavailable
from .constants import ALLOWED_KEYS, MAX_TEXT_BYTES
from .library import READ_ERRORS, read_prompt_source
from .mobile_page import render_mobile_page


@dataclass
class ServerState:
    get_token: Callable[[], str]
    get_language: Callable[[], str]
    get_auto_enter: Callable[[], str]
    paste_text: Callable[[str, str, bool], None]
    press_key: Callable[[str], None]
    mark_client_connected: Callable[[], None]


def create_app(state: ServerState) -> FastAPI:
    app = FastAPI()

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        return render_mobile_page(state.get_language())

    @app.get("/api/health")
    async def health(token: str = Query(default=""), prompts: bool = False) -> JSONResponse:
        if token != state.get_token():
            return JSONResponse({"ok": False, "error": "token_invalid"}, status_code=403)
        state.mark_client_connected()
        data = {"ok": True, "language": state.get_language()}
        # 仅在手机需要时搭载版本号。投递前的连通性检查不依赖词库。
        if prompts:
            data["prompt_version"] = (await asyncio.to_thread(read_prompt_source)).version
        return JSONResponse(data, headers={"Cache-Control": "no-store"})

    @app.get("/api/prompts")
    async def prompts(request: Request, token: str = Query(default="")) -> Response:
        headers = {"Cache-Control": "no-store"}
        if token != state.get_token():
            return JSONResponse({"ok": False, "error": "token_invalid"}, status_code=403, headers=headers)
        state.mark_client_connected()
        source = await asyncio.to_thread(read_prompt_source)
        if not source.error:
            etag = f'"{source.version}"'
            if request.headers.get("if-none-match") == etag:
                return Response(status_code=304, headers={**headers, "ETag": etag})
            try:
                payload = await asyncio.to_thread(source.payload)
                return JSONResponse({**payload, "version": source.version, "scope": source.scope},
                                    headers={**headers, "ETag": etag})
            except READ_ERRORS:
                pass  # 文件暂时损坏时，不能用空列表覆盖手机内的有效词库。
        return JSONResponse({"error": source.error or "prompts_unavailable", "scope": source.scope},
                            status_code=503, headers=headers)

    @app.post("/api/send")
    async def send(request: Request, token: str = Query(default="")) -> JSONResponse:
        if token != state.get_token():
            return JSONResponse({"ok": False, "error": "token_invalid"}, status_code=403)
        state.mark_client_connected()

        raw = await request.body()
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {"text": ""}
        except json.JSONDecodeError:
            return JSONResponse({"ok": False, "error": "bad_request"}, status_code=400)

        text = payload.get("text", "")
        if not isinstance(text, str):
            return JSONResponse({"ok": False, "error": "bad_request"}, status_code=400)
        if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
            return JSONResponse({"ok": False, "error": "too_large"}, status_code=413)

        apply_auto_enter = payload.get("apply_auto_enter", True)
        if not isinstance(apply_auto_enter, bool):
            return JSONResponse({"ok": False, "error": "bad_request"}, status_code=400)

        replace = payload.get("replace", False)
        if not isinstance(replace, bool):
            return JSONResponse({"ok": False, "error": "bad_request"}, status_code=400)

        try:
            auto_enter = "enter" if apply_auto_enter else ""
            await asyncio.to_thread(state.paste_text, text, auto_enter, replace)
        except ClipboardUnavailable:
            return JSONResponse({"ok": False, "error": "clipboard_unavailable"}, status_code=409)
        except ClipboardRestoreError:
            return JSONResponse({"ok": True, "warning": "clipboard_restore_failed"})
        except Exception:
            return JSONResponse({"ok": False, "error": "paste_failed"}, status_code=500)

        return JSONResponse({"ok": True})

    @app.post("/api/key")
    async def press_key(request: Request, token: str = Query(default="")) -> JSONResponse:
        if token != state.get_token():
            return JSONResponse({"ok": False, "error": "token_invalid"}, status_code=403)
        state.mark_client_connected()

        raw = await request.body()
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except json.JSONDecodeError:
            return JSONResponse({"ok": False, "error": "bad_request"}, status_code=400)

        key = payload.get("key", "")
        if not isinstance(key, str) or key not in ALLOWED_KEYS:
            return JSONResponse({"ok": False, "error": "bad_request"}, status_code=400)

        try:
            await asyncio.to_thread(state.press_key, key)
        except Exception:
            return JSONResponse({"ok": False, "error": "key_failed"}, status_code=500)

        return JSONResponse({"ok": True})

    return app


class LocalServer:
    def __init__(self, port: int, state: ServerState, ssl_certfile: Path | None = None, ssl_keyfile: Path | None = None):
        self.port = port
        config_kwargs = {
            "app": create_app(state),
            "host": "0.0.0.0",
            "port": port,
            "log_level": "warning",
            "access_log": False,
            "log_config": None,
        }
        if ssl_certfile and ssl_keyfile:
            config_kwargs["ssl_certfile"] = str(ssl_certfile)
            config_kwargs["ssl_keyfile"] = str(ssl_keyfile)

        self._server = uvicorn.Server(
            uvicorn.Config(**config_kwargs)
        )
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def stop(self) -> None:
        self._server.should_exit = True
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
