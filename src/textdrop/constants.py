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

DEFAULT_PORT = 8765
MAX_TEXT_BYTES = 100 * 1024
REQUEST_TIMEOUT_SECONDS = 3
CONFIG_DIR_NAME = "TextDrop"
CONFIG_FILE_NAME = "config.json"

# 手机端常用电脑按键，以及「电脑按键」面板中的补充键。
PRIMARY_KEYS = [("enter", "Enter")]
SPECIAL_KEYS = [
    ("left", "←"), ("up", "↑"), ("down", "↓"), ("right", "→"),
    ("tab", "Tab"), ("home", "Home"), ("end", "End"), ("delete", "Del"),
    ("pageup", "PgUp"), ("pagedown", "PgDn"), ("space", "Space"),
]
# 已打开的旧手机页仍可用原有按键，当前界面不再展示 Esc、退格。
ALLOWED_KEYS = frozenset(key for key, _ in PRIMARY_KEYS + SPECIAL_KEYS) | {"esc", "backspace"}

AUTO_ENTER_OPTIONS = [
    ("", "auto_enter_none"),
    ("enter", "auto_enter_enter"),
    ("ctrl+enter", "auto_enter_ctrl_enter"),
    ("shift+enter", "auto_enter_shift_enter"),
    ("alt+enter", "auto_enter_alt_enter"),
]

