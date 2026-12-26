# TextDrop Compose · AGPLv3. See LICENSE and CHANGELOG.md.
"""Bounded, in-memory delivery receipts. Never retain drafts or exception text."""

from __future__ import annotations

import asyncio
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Callable

from .clipboard import ClipboardRestoreError, ClipboardUnavailable


class InputBusy(RuntimeError):
    """Another operation is running. No keys were pressed."""


class TargetChanged(RuntimeError):
    """The foreground window changed before the first keystroke."""


class DeliveryUncertain(RuntimeError):
    """Input may already have reached Windows."""


@dataclass(frozen=True)
class Receipt:
    status: int = 200
    error: str = ""
    warning: str = ""

    def payload(self) -> dict:
        data = {"ok": not self.error}
        if self.error:
            data["error"] = self.error
        if self.warning:
            data["warning"] = self.warning
        return data


class DeliveryGate:
    """One input operation per desktop, shared across server restarts.

    A duplicate in flight is uncertain. A completed duplicate replays only its
    outcome. A new ID is a new user action even if the text is identical.
    """

    def __init__(self, lifetime: float = 90, capacity: int = 512):
        self._lock = threading.Lock()
        self._active: tuple[str, str] | None = None
        self._receipts: OrderedDict[tuple[str, str], tuple[float, Receipt]] = OrderedDict()
        self._lifetime = lifetime
        self._capacity = capacity

    async def execute(
        self, kind: str, request_id: str, operation: Callable[[], None],
        authorized: Callable[[], bool], deadline: float,
    ) -> Receipt:
        key = (kind, request_id)
        with self._lock:
            now = time.monotonic()
            while self._receipts and next(iter(self._receipts.values()))[0] <= now:
                self._receipts.popitem(last=False)
            if request_id and key in self._receipts:
                return self._receipts[key][1]
            if self._active is not None:
                if request_id and key == self._active:
                    return Receipt(409, "delivery_uncertain")
                return Receipt(409, "busy")
            if now >= deadline:
                return Receipt(409, "busy")
            self._active = key

        cancelled = threading.Event()

        def run() -> Receipt:
            result = Receipt(500, "delivery_uncertain")
            try:
                if not authorized():
                    result = Receipt(403, "token_invalid")
                elif cancelled.is_set() or time.monotonic() >= deadline:
                    result = Receipt(409, "busy")
                else:
                    operation()
                    result = Receipt()
            except InputBusy:
                result = Receipt(409, "busy")
            except TargetChanged:
                result = Receipt(409, "target_changed")
            except ClipboardUnavailable:
                result = Receipt(409, "clipboard_unavailable")
            except ClipboardRestoreError:
                result = Receipt(warning="clipboard_restore_failed")
            except Exception:
                # Do not log input text, and do not imply that retrying is safe.
                result = Receipt(500, "delivery_uncertain")
            finally:
                with self._lock:
                    if request_id:
                        self._receipts[key] = (time.monotonic() + self._lifetime, result)
                        while len(self._receipts) > self._capacity:
                            self._receipts.popitem(last=False)
                    self._active = None
            return result

        # Closing a browser cannot undo keystrokes. Keep the worker's receipt
        # even if its caller disappears while Windows is handling the action.
        try:
            future = asyncio.get_running_loop().run_in_executor(None, run)
        except RuntimeError:
            with self._lock:
                self._active = None
            return Receipt(409, "busy")
        try:
            return await asyncio.shield(future)
        except asyncio.CancelledError:
            cancelled.set()
            raise
