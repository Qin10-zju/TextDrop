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
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import uvicorn
from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from .constants import ALLOWED_KEYS, MAX_TEXT_BYTES
from .delivery import DeliveryGate
from .library import READ_ERRORS, demo_source, prompt_status, read_prompt_source
from .mobile_page import render_mobile_page


@dataclass
class ServerState:
    get_token: Callable[[], str]
    get_language: Callable[[], str]
    get_auto_enter: Callable[[], str]  # Legacy constructor, fixed Enter on the two send actions.
    paste_text: Callable[[str, str, bool], None]
    press_key: Callable[[str], None]
    mark_client_connected: Callable[[], None]
    get_prompt_mode: Callable[[], str] = lambda: "quicker"
    get_prompt_epoch: Callable[[], int] = lambda: 0
    gate: DeliveryGate = field(default_factory=DeliveryGate)


_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
_ID = re.compile(r"[A-Za-z0-9_-]{8,80}")


def _error(name: str, status: int) -> JSONResponse:
    return JSONResponse({"ok": False, "error": name}, status_code=status, headers=_HEADERS)


def _read_library(mode: str, epoch: int, language: str, full: bool, etag: str = "") -> Response:
    # Health and desktop status keep only a count. A phone receives prompt bodies
    # solely after an explicit panel open, and never if sharing has been disabled.
    if mode == "off":
        if full:
            return _error("prompts_disabled", 403)
        return JSONResponse(dict(ok=True, language=language, prompt_mode="off", prompt_available=False,
                                 prompt_scope="", prompt_version="", prompt_error=""), headers=_HEADERS)

    source = demo_source(language) if mode == "demo" else read_prompt_source()
    scope = f"{epoch}-{source.scope}" if source.scope else ""
    version = f"{epoch}-{source.version}" if source.version else ""
    if not full:
        count, error = prompt_status(source)
        return JSONResponse(dict(ok=True, language=language, prompt_mode=mode, prompt_available=bool(count),
                                 prompt_scope=scope, prompt_version=version, prompt_error=error), headers=_HEADERS)

    if not source.error:
        headers = {**_HEADERS, "ETag": f'"{version}"'}
        if etag == headers["ETag"]:
            return Response(status_code=304, headers=headers)
        try:
            return JSONResponse({**source.payload(), "version": version, "scope": scope, "prompt_mode": mode}, headers=headers)
        except READ_ERRORS:
            pass
    return JSONResponse({"error": source.error or "prompts_unavailable", "scope": scope},
                        status_code=503, headers=_HEADERS)


async def _payload(request: Request) -> dict | JSONResponse:
    # The text limit applies to decoded UTF-8. Allow JSON escaping and metadata.
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_TEXT_BYTES * 6 + 2048:
            return _error("too_large", 413)
        raw.extend(chunk)
    try:
        data = json.loads(raw.decode("utf-8"))
        if isinstance(data, dict):
            return data
    except (ValueError, RecursionError):
        pass
    return _error("bad_request", 400)


def create_app(state: ServerState) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/", response_class=HTMLResponse)
    async def index() -> Response:
        return HTMLResponse(render_mobile_page(state.get_language()), headers=_HEADERS)

    def authorized(token: str) -> bool:
        return bool(token) and token == state.get_token()

    def settings() -> tuple[str, int, str]:
        mode = state.get_prompt_mode()
        return (mode if mode in ("quicker", "demo") else "off",
                state.get_prompt_epoch(), state.get_language())

    async def library_response(token: str, full: bool, etag: str = "") -> Response:
        # Retry once if the desktop changed the selected source while reading.
        for _ in range(2):
            captured = settings()
            response = await asyncio.to_thread(_read_library, *captured, full, etag)
            if not authorized(token):
                return _error("token_invalid", 403)
            if captured == settings():
                return response
        return _error("prompts_disabled", 403) if settings()[0] == "off" else _error("profile_invalid", 503)

    @app.get("/api/health")
    async def health(token: str = Query(default=""), prompts: bool = False) -> Response:
        if not authorized(token):
            return _error("token_invalid", 403)
        state.mark_client_connected()
        if prompts:
            return await library_response(token, False)
        return JSONResponse({"ok": True, "language": state.get_language()}, headers=_HEADERS)

    @app.get("/api/prompts")
    async def prompts(request: Request, token: str = Query(default="")) -> Response:
        if not authorized(token):
            return _error("token_invalid", 403)
        state.mark_client_connected()
        return await library_response(token, True, request.headers.get("if-none-match", ""))

    async def deliver(request: Request, token: str, kind: str) -> JSONResponse:
        if not authorized(token):
            return _error("token_invalid", 403)
        state.mark_client_connected()
        deadline = time.monotonic() + 1.5
        payload = await _payload(request)
        if isinstance(payload, JSONResponse):
            return payload
        request_id = payload.get("request_id", "")
        if not isinstance(request_id, str) or (request_id and not _ID.fullmatch(request_id)):
            return _error("bad_request", 400)
        if kind == "key":
            key = payload.get("key")
            if not isinstance(key, str) or key not in ALLOWED_KEYS:
                return _error("bad_request", 400)

            def operation():
                state.press_key(key)
        else:
            text = payload.get("text")
            apply_auto_enter = payload.get("apply_auto_enter", True)
            replace = payload.get("replace", False)
            if not isinstance(text, str) or not isinstance(apply_auto_enter, bool) or not isinstance(replace, bool):
                return _error("bad_request", 400)
            try:
                if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
                    return _error("too_large", 413)
            except UnicodeEncodeError:
                return _error("bad_request", 400)

            def operation():
                state.paste_text(text, "enter" if apply_auto_enter else "", replace)

        if not authorized(token):
            return _error("token_invalid", 403)
        result = await state.gate.execute(kind, request_id, operation, lambda: authorized(token), deadline)
        return JSONResponse(result.payload(), status_code=result.status, headers=_HEADERS)

    @app.post("/api/send")
    async def send(request: Request, token: str = Query(default="")) -> JSONResponse:
        return await deliver(request, token, "send")

    @app.post("/api/key")
    async def press_key(request: Request, token: str = Query(default="")) -> JSONResponse:
        return await deliver(request, token, "key")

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

    def is_ready(self) -> bool:
        return self.is_running() and self._server.started and not self._server.should_exit

    def stop(self) -> None:
        self._server.should_exit = True
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
