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

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable
from uuid import uuid4

from .constants import CONFIG_DIR_NAME, CONFIG_FILE_NAME
from .tokens import generate_token


@dataclass
class AppConfig:
    token: str
    language: str = "zh"
    selected_address: str | None = None
    use_https: bool = False
    prompt_mode: str = "quicker"
    temporary_session: bool = False


def config_path() -> Path:
    return config_dir_path() / CONFIG_FILE_NAME


def config_dir_path() -> Path:
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / ".config"
    return base / CONFIG_DIR_NAME


def load_config(on_recovered: Callable[[], None] | None = None) -> AppConfig:
    path = config_path()
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        config = AppConfig(token=generate_token())
        save_config(config)
        return config

    try:
        data = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("Expected config object")
        if not all(isinstance(data.get(key, False), bool) for key in ("use_https", "temporary_session")):
            raise ValueError("Invalid connection settings")
        if data.get("prompt_mode", "quicker") not in ("off", "demo", "quicker"):
            raise ValueError("Invalid prompt mode")
    except (ValueError, RecursionError):
        # Keep the original if rebuilding fails. Never re-enable sharing on recovery.
        backup = path.with_name(f"config.damaged-{uuid4().hex}.json")
        backup.write_bytes(raw)
        config = AppConfig(token=generate_token(), prompt_mode="off", temporary_session=True)
        save_config(config)
        if on_recovered:
            on_recovered()
        return config

    temporary = data.get("temporary_session", False)
    token = data.get("token")
    address = data.get("selected_address")
    # Old configs may contain auto_enter. The send actions always use plain Enter.
    config = AppConfig(
        token=token if not temporary and isinstance(token, str) and token else generate_token(),
        language="en" if data.get("language") == "en" else "zh",
        selected_address=address if isinstance(address, str) else None,
        use_https=data.get("use_https", False),
        prompt_mode=data.get("prompt_mode", "quicker"),
        temporary_session=temporary,
    )
    if (temporary and "token" in data) or (not temporary and token != config.token):
        save_config(config)
    return config


def save_config(config: AppConfig) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(config)
    if config.temporary_session:
        payload.pop("token")
    # Stage next to the destination to keep the replacement on one volume.
    staged = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False, dir=path.parent)
    try:
        with staged:
            json.dump(payload, staged, ensure_ascii=False, indent=2)
            staged.flush()
            os.fsync(staged.fileno())
        os.replace(staged.name, path)
    finally:
        Path(staged.name).unlink(missing_ok=True)
