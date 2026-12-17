# Published as part of the TextDrop community fork under AGPLv3.
# Changes documented in CHANGELOG.md.

"""Read the selected Quicker prompt library without writing to its workspace."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

UNCATEGORIZED = "未分类"
FILE_LIMIT = 8_000_000  # PromptLibrary.FileLimit
READ_ERRORS = (OSError, ValueError, RecursionError)


@dataclass
class Prompt:
    id: str
    code: str
    title: str
    body: str
    category: str
    pinned: bool


def _read(path: Path) -> bytes | None:
    """Missing is distinct from an unreadable, empty or damaged file."""
    try:
        with path.open("rb") as handle:
            size = os.fstat(handle.fileno()).st_size
            if size > FILE_LIMIT:
                raise ValueError("Quicker file exceeds size limit")
            data = handle.read(size + 1)
    except FileNotFoundError:
        return None
    if len(data) != size:
        raise OSError("Quicker file changed during read")
    return data


def _json(data: bytes):
    return json.loads(data.decode("utf-8-sig"))


def _identifier(value: object) -> bool:
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{32}", value)) and value != "0" * 32


def library_path() -> Path:
    """Match Quicker SyncProfiles.Selected. Never fall back from an invalid profile."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    home = Path(base) / "Quicker" / "PromptQuickInput"
    profiles = home.with_suffix(".profiles")
    pointer = _read(profiles / "selected.json")
    selected = "" if pointer is None else _json(pointer)
    if selected == "":
        return home / "library.json"
    if not _identifier(selected):
        raise ValueError("Invalid Quicker profile")
    folder = profiles / selected
    if folder.resolve().parent != profiles.resolve():
        raise ValueError("Invalid Quicker directory")
    connection = _json(_read(folder / "sync-connection-v1.json") or b"{}")
    if not isinstance(connection, dict):
        raise ValueError("Invalid Quicker connection")
    account = connection.get("Account")
    schema = connection.get("Schema")
    if not isinstance(account, str) or not account or type(schema) is not int or schema not in (1, 2):
        raise ValueError("Invalid Quicker account")
    expected = hashlib.sha256(("PromptQuickInput.Sync.2:library:" + account).encode()).hexdigest()[:32]
    if (
        expected != selected
        or not _identifier(connection.get("Device"))
        or not _identifier(connection.get("Space"))
        or (schema == 2 and connection["Space"] != selected)
    ):
        raise ValueError("Quicker account mismatch")
    return folder / "library.json"


def _stamp(path: Path) -> tuple[int, int, int] | None:
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return info.st_ino, info.st_size, info.st_mtime_ns


def _workspace_state(path: Path) -> tuple:
    # 跨文件提交或还原期间不发布混合版本；这几个标志由 Quicker 自行清理。
    root = path.parent
    if (
        (root / "sync-commit-journal-v1.json").exists()
        or Path(f"{root}.restore.lock").exists()
        or Path(f"{root}.restore-rollback").exists()
    ):
        raise OSError("Quicker workspace busy")
    return _stamp(path), _stamp(root / "categories-v1.json")


@dataclass(frozen=True)
class PromptSource:
    scope: str
    version: str
    library: bytes | None = None
    catalog: bytes | None = None
    error: str = ""

    def payload(self) -> dict:
        if self.library is None:
            return {"items": [], "categories": [], "missing": True}
        prompts = _parse_prompts(self.library)
        order = []
        if self.catalog is not None:
            for row in _rows(self.catalog, "Categories"):
                name = row.get("Name")
                if not isinstance(name, str):
                    raise ValueError("Invalid category name")
                order.append(name or UNCATEGORIZED)
        return to_payload(prompts, order)


def read_prompt_source() -> PromptSource:
    """Hash the same bytes that will be parsed. No prompt text or account ID in health."""
    try:
        path = library_path()
        scope = hashlib.sha256(path.parent.name.encode()).hexdigest()[:24]
        try:
            before = _workspace_state(path)
            data = _read(path)
            catalog = _read(path.with_name("categories-v1.json")) if data is not None else None
            if before != _workspace_state(path):
                raise OSError("Quicker workspace changed during read")
        except READ_ERRORS:
            return PromptSource(scope, "", error="prompts_unavailable")
        if library_path() != path:
            raise ValueError("Quicker profile changed during read")
    except READ_ERRORS:
        return PromptSource("", "", error="profile_invalid")

    # A same-length in-place edit can have the old timestamp. Hashing also catches that
    # case; unchanged requests never need to parse or return the full JSON.
    digest = hashlib.sha256(scope.encode())
    for content in (data, catalog):
        digest.update(b"-" if content is None else hashlib.sha256(content).digest())
    return PromptSource(scope, digest.hexdigest(), data, catalog)


def _rows(data: bytes, field: str) -> list[dict]:
    document = _json(data)
    if not isinstance(document, dict) or document.get("Version", 1) != 1:
        raise ValueError("Invalid Quicker document")
    rows = document.get(field)
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Invalid Quicker records")
    return rows


def _as_text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _parse_prompts(data: bytes) -> list[Prompt]:
    prompts = []
    names = {}
    for raw in _rows(data, "Items"):
        if not isinstance(raw.get("Archived", False), bool):
            raise ValueError("Invalid archive flag")
        if raw.get("Archived"):
            continue
        body = raw.get("Body")
        if not isinstance(body, str):
            raise ValueError("Invalid prompt body")
        if not body.strip():
            continue
        name = _as_text(raw.get("Category")) or UNCATEGORIZED
        prompts.append(
            Prompt(
                id=_as_text(raw.get("Id")),
                code=_as_text(raw.get("Code")),
                title=_as_text(raw.get("Title")) or body.strip().splitlines()[0][:40],
                body=body,
                category=names.setdefault(name.casefold(), name),
                pinned=bool(raw.get("Pinned")),
            )
        )
    return prompts


def load_prompts() -> list[Prompt]:
    """Convenience reader for local tools. HTTP callers distinguish failures from empty."""
    try:
        data = read_prompt_source().library
        return _parse_prompts(data) if data is not None else []
    except READ_ERRORS:
        return []


def category_order(prompts: list[Prompt], order: list[str] | None = None) -> list[str]:
    """Follow Quicker's catalog for populated groups, with stable first-seen fallback."""
    rank = {name.casefold(): i for i, name in enumerate(order or [])}
    return sorted(dict.fromkeys(p.category for p in prompts), key=lambda name: rank.get(name.casefold(), -1))


def to_payload(prompts: list[Prompt], order: list[str] | None = None) -> dict:
    """Keep notes, aliases, tags and account metadata on the PC."""
    return {
        "categories": category_order(prompts, order),
        "items": [
            {
                "id": prompt.id,
                "code": prompt.code,
                "title": prompt.title,
                "body": prompt.body,
                "category": prompt.category,
                "pinned": prompt.pinned,
            }
            for prompt in prompts
        ],
    }
