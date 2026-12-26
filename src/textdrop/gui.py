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

import ctypes
import multiprocessing
import sys
import threading
import time
from contextlib import ExitStack, contextmanager
from ctypes import wintypes
from pathlib import Path
from urllib.parse import quote

from PySide6.QtCore import Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QCloseEvent, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from . import __version__, library
from .config import AppConfig, load_config, save_config
from .constants import DEFAULT_PORT
from .desktop_labels import desktop_text
from .i18n import LANGUAGE_OPTIONS
from .network import choose_address, find_available_port, list_address_candidates
from .paste import paste_text, press_key
from .qr import make_qr_png
from .server import LocalServer, ServerState
from .tls import ensure_tls_certificate
from .tokens import generate_token


APP_USER_MODEL_ID = f"TextDrop.TextDrop.v{__version__}"
NETWORK_CHECK_INTERVAL_MS = 3000
CLIENT_CONNECTED_TTL_SECONDS = 12


def _asset_path(name: str) -> str:
    base_dir = getattr(sys, "_MEIPASS", None)
    if base_dir:
        return str(Path(base_dir) / "assets" / name)
    return str(Path(__file__).resolve().parents[2] / "assets" / name)


def _set_windows_app_id() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except OSError:
        pass


@contextmanager
def _instance_event(name: str = r"Local\TextDrop.Compose.Window"):
    """One receiver per Windows session, even across versions and portable copies."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateEventW
    create.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    signal = kernel.SetEvent
    signal.argtypes = (wintypes.HANDLE,)
    signal.restype = wintypes.BOOL
    wait = kernel.WaitForSingleObject
    wait.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    wait.restype = wintypes.DWORD
    close = kernel.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL

    ctypes.set_last_error(0)
    handle = create(None, False, False, name)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            if not signal(handle):
                raise ctypes.WinError(ctypes.get_last_error())
            yield None
        else:
            yield lambda: wait(handle, 0) == 0
    finally:
        close(handle)


class _Choice(QComboBox):
    """Draw a clear menu affordance over the flat control in both themes."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(self.palette().text().color(), 1.5))
            x, y = self.width() - 14, self.height() // 2
            painter.drawLine(x - 4, y - 2, x, y + 2)
            painter.drawLine(x, y + 2, x + 4, y - 2)


def _card(parent_layout: QHBoxLayout, stretch: int) -> QVBoxLayout:
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(9)
    parent_layout.addWidget(frame, stretch)
    return layout


def _label(name: str, wrap: bool = False) -> QLabel:
    label = QLabel()
    label.setObjectName(name)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(wrap)
    return label


class MainWindow(QMainWindow):
    client_connected = Signal()
    prompt_counted = Signal(int, int, str)

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._last_client_seen: float | None = None
        self._prompt_epoch = 0
        self._prompt_result: tuple[int, str] | None = None
        self._count_pending = False
        self._config_notice = ""
        self._notice = ""
        self._displayed_url = ""
        self._closed = False
        self._can_save = True
        try:
            self.config = load_config(self._on_config_recovered)
        except OSError:
            # Never overwrite an unreadable settings file.
            self._can_save = False
            self._config_notice = "save_failed"
            self.config = AppConfig(token=generate_token(), temporary_session=True, prompt_mode="off")
        self.candidates = list_address_candidates()
        self.selected_address = choose_address(self.candidates, self.config.selected_address)
        self.port = DEFAULT_PORT
        self.server: LocalServer | None = None
        self.server_state = ServerState(
            get_token=self._get_token,
            get_language=self._get_language,
            get_auto_enter=lambda: "",
            paste_text=paste_text,
            press_key=press_key,
            mark_client_connected=self._mark_client_connected,
            get_prompt_mode=self._get_prompt_mode,
            get_prompt_epoch=self._get_prompt_epoch,
        )
        self._build_ui()
        self._apply_language()
        self._connect_events()
        self.ready_timer = QTimer(self)
        self.ready_timer.setInterval(120)
        self.ready_timer.timeout.connect(self._check_ready)
        self.network_timer = QTimer(self)
        self.network_timer.setInterval(NETWORK_CHECK_INTERVAL_MS)
        self.network_timer.timeout.connect(self._check_network_state)
        self.network_timer.start()
        self._restart_server()
        self._save_selected_address()
        self._check_prompt_count()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._closed = True
        self.network_timer.stop()
        self.ready_timer.stop()
        if self.server:
            self.server.stop()
        event.accept()

    @Slot()
    def bring_to_front(self) -> None:
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def _build_ui(self) -> None:
        # Keep the controls reachable even at high Windows display scaling.
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        central = QWidget()
        central.setObjectName("page")
        scroll.setWidget(central)
        self.setCentralWidget(scroll)
        self.setMinimumSize(510, 380)
        self.resize(706, 536)
        self.setWindowIcon(QIcon(_asset_path("app_icon.ico")))
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(36, 36))
        self.title = _label("title")
        self.status_value = _label("status")
        self.language_combo = _Choice()
        for code, label in LANGUAGE_OPTIONS:
            self.language_combo.addItem(label, code)
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.config.language))
        header.addWidget(logo)
        header.addSpacing(4)
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.status_value)
        header.addSpacing(4)
        header.addWidget(self.language_combo)
        root.addLayout(header)

        self.setup_label = _label("hint", True)
        root.addWidget(self.setup_label)
        cards = QHBoxLayout()
        cards.setSpacing(14)
        root.addLayout(cards, 1)
        scan = _card(cards, 0)
        self.scan_label = _label("heading")
        self.scan_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scan.addWidget(self.scan_label)
        self.qr_label = _label("qr", True)
        self.qr_label.setFixedSize(222, 222)
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scan.addWidget(self.qr_label, 1, Qt.AlignmentFlag.AlignCenter)
        self.copy_button = QPushButton()
        self.copy_button.setObjectName("primary")
        self.refresh_token_button = QPushButton()
        actions = QHBoxLayout()
        actions.addWidget(self.copy_button)
        actions.addWidget(self.refresh_token_button)
        scan.addLayout(actions)

        settings = _card(cards, 1)
        self.connection_label = _label("heading")
        self.address_combo = _Choice()
        self.address_combo.setMinimumWidth(268)
        self.address_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.use_https_checkbox = QCheckBox()
        self.use_https_checkbox.setChecked(self.config.use_https)
        self.temporary_checkbox = QCheckBox()
        self.temporary_checkbox.setChecked(self.config.temporary_session)
        self.share_label = _label("heading")
        self.prompt_combo = _Choice()
        self.prompt_status = _label("hint", True)
        self.send_label = _label("subtle", True)
        settings.addWidget(self.connection_label)
        settings.addWidget(self.address_combo)
        settings.addWidget(self.use_https_checkbox)
        settings.addWidget(self.temporary_checkbox)
        settings.addSpacing(4)
        settings.addWidget(self.share_label)
        settings.addWidget(self.prompt_combo)
        settings.addWidget(self.prompt_status)
        settings.addStretch()
        settings.addWidget(self.send_label)

        self.notice_label = _label("notice", True)
        self.notice_label.hide()
        root.addWidget(self.notice_label)
        footer = QHBoxLayout()
        footer.setSpacing(12)
        self.security_tip_label = _label("hint", True)
        self.exit_button = QPushButton()
        footer.addWidget(self.security_tip_label, 1)
        footer.addWidget(self.exit_button)
        root.addLayout(footer)
        self._apply_theme()
        if hasattr(QApplication.styleHints(), "colorSchemeChanged"):
            QApplication.styleHints().colorSchemeChanged.connect(self._schedule_theme_update)

    def _schedule_theme_update(self) -> None:
        QTimer.singleShot(0, self._apply_theme)

    def _apply_theme(self) -> None:
        dark = self.palette().window().color().lightness() < 128
        bg, paper, edge, ink, dim, accent = (
            ("#191d2a", "#22283a", "#414a62", "#f0f3ff", "#c0c9e1", "#b7c6ff")
            if dark else ("#f3f5fb", "#ffffff", "#d8dfee", "#1c2844", "#505f7a", "#2a48bc")
        )
        self.setStyleSheet(f"""
            QWidget#page {{ background: {bg}; }}
            QFrame#card {{ background: {paper}; border: 1px solid {edge}; border-radius: 16px; }}
            QLabel, QCheckBox, QComboBox, QPushButton {{ color: {ink}; font-size: 14px; }}
            QLabel#title {{ font-size: 23px; font-weight: 700; }}
            QLabel#heading {{ font-size: 16px; font-weight: 630; }}
            QLabel#hint, QLabel#status {{ color: {dim}; font-size: 13px; }}
            QLabel#notice {{ color: {accent}; font-weight: 600; }}
            QLabel#subtle {{ color: {accent}; font-size: 13px; background: {bg};
                padding: 9px 11px; border-radius: 9px; }}
            QLabel#qr {{ color: #536380; background: #ffffff; border-radius: 10px; }}
            QPushButton, QComboBox {{ min-height: 31px; background: {paper}; padding: 0 10px;
                border: 1px solid {edge}; border-radius: 8px; }}
            QComboBox {{ padding-right: 24px; }}
            QComboBox::drop-down {{ width: 26px; border: none; }}
            QCheckBox {{ spacing: 7px; min-height: 22px; }}
            QPushButton:hover, QComboBox:hover, QPushButton:focus, QComboBox:focus {{ border-color: {accent}; }}
            QPushButton#primary {{ color: white; background: #344bc8; border-color: #344bc8; }}
            QPushButton#primary:hover {{ background: #263da8; }}
            QPushButton:disabled, QPushButton#primary:disabled, QComboBox:disabled {{
                color: {dim}; background: {bg}; border-color: {edge}; }}
        """)

    def _connect_events(self) -> None:
        self.language_combo.currentIndexChanged.connect(self._on_language_changed)
        self.address_combo.currentIndexChanged.connect(self._on_address_changed)
        self.prompt_combo.currentIndexChanged.connect(self._on_prompt_mode_changed)
        self.use_https_checkbox.toggled.connect(self._on_use_https_changed)
        self.temporary_checkbox.toggled.connect(self._on_session_changed)
        self.copy_button.clicked.connect(self._copy_address)
        self.refresh_token_button.clicked.connect(self._confirm_refresh_token)
        self.exit_button.clicked.connect(self.close)
        self.client_connected.connect(self._on_client_connected, Qt.ConnectionType.QueuedConnection)
        self.prompt_counted.connect(self._display_prompt_count, Qt.ConnectionType.QueuedConnection)

    def _text(self, key: str) -> str:
        return desktop_text(self.config.language, key)

    def _apply_language(self) -> None:
        self.setWindowTitle(self._text("window_title"))
        self.title.setText(self.windowTitle())
        self.language_combo.setAccessibleName(self._text("language_label"))
        self.address_combo.setAccessibleName(self._text("address_choice_label"))
        self.prompt_combo.setAccessibleName(self._text("share"))
        self.temporary_checkbox.setToolTip(self._text("temporary_hint"))
        self.prompt_combo.blockSignals(True)
        self.prompt_combo.clear()
        for mode in ("quicker", "demo", "off"):
            self.prompt_combo.addItem(self._text(mode), mode)
        self.prompt_combo.setCurrentIndex(self.prompt_combo.findData(self.config.prompt_mode))
        self.prompt_combo.blockSignals(False)
        for widget, key in (
            (self.scan_label, "scan"), (self.setup_label, "setup"),
            (self.connection_label, "connection"), (self.send_label, "send_hint"),
            (self.temporary_checkbox, "temporary"), (self.use_https_checkbox, "https"),
            (self.share_label, "share"), (self.copy_button, "copy_address"),
            (self.refresh_token_button, "refresh_link"), (self.exit_button, "exit"),
        ):
            widget.setText(self._text(key))
        self._fill_address_combo()
        self._refresh_prompt_status()
        self._refresh_notice()
        self._refresh_address_view()

    def _fill_address_combo(self) -> None:
        self.address_combo.blockSignals(True)
        self.address_combo.clear()
        for candidate in self.candidates:
            self.address_combo.addItem(f"{candidate.address}:{self.port}  ·  {candidate.interface}", candidate.address)
        if not self.candidates:
            self.address_combo.addItem(self._text("no_network"), None)
        self.address_combo.setEnabled(bool(self.candidates))
        self.address_combo.setCurrentIndex(max(self.address_combo.findData(self.selected_address), 0))
        self.address_combo.blockSignals(False)

    def _is_ready(self) -> bool:
        return bool(self.candidates and self.server and self.server.is_ready())

    def _access_url(self) -> str:
        protocol = "https" if self.config.use_https else "http"
        return f"{protocol}://{self.selected_address}:{self.port}/?token={quote(self._get_token(), safe='')}"

    def _refresh_address_view(self) -> None:
        ready = self._is_ready()
        self.copy_button.setEnabled(ready)
        self.security_tip_label.setText(self._text("privacy_https" if self.config.use_https else "privacy"))
        self._refresh_connection_status()
        if not ready:
            self._displayed_url = ""
            key = "starting" if self.server and self.server.is_running() else "start_failed"
            self.qr_label.setText(self._text(key if self.candidates else "no_network"))
            return
        url = self._access_url()
        if self._displayed_url != url:
            pixmap = QPixmap()
            pixmap.loadFromData(make_qr_png(url), "PNG")
            self.qr_label.setPixmap(pixmap.scaled(222, 222, Qt.AspectRatioMode.KeepAspectRatio,
                                                  Qt.TransformationMode.FastTransformation))
            self._displayed_url = url

    def _check_ready(self) -> None:
        self._refresh_address_view()
        if not self.server or not self.server.is_running() or self.server.is_ready():
            self.ready_timer.stop()

    def _restart_server(self) -> None:
        self.ready_timer.stop()
        if self.server:
            self.server.stop()
        self.server = None
        self._clear_client_connection()
        self._refresh_address_view()
        try:
            self.port = find_available_port(DEFAULT_PORT)
            self._fill_address_combo()
            tls = None
            if self.config.use_https:
                tls, _ = ensure_tls_certificate([candidate.address for candidate in self.candidates])
            self.server = LocalServer(
                self.port, self.server_state, ssl_certfile=tls.certfile if tls else None,
                ssl_keyfile=tls.keyfile if tls else None,
            )
            self.server.start()
        except (OSError, ValueError, RuntimeError):
            # Never fall back to serving unencrypted traffic after an HTTPS failure.
            self._refresh_address_view()
            return
        self.ready_timer.start()
        self._check_ready()

    def _check_network_state(self) -> None:
        candidates = list_address_candidates()
        previous = self.selected_address
        previous_ips = {c.address for c in self.candidates}
        if candidates != self.candidates:
            self.candidates = candidates
            preferred = previous if previous_ips else self.config.selected_address
            self.selected_address = choose_address(candidates, preferred)
            self._fill_address_combo()
            if self.selected_address != previous:
                self._clear_client_connection()
                self._save_selected_address()
                self._show_notice("address_refreshed" if candidates else "")
        changed = previous_ips != {c.address for c in self.candidates}
        if not self.server or not self.server.is_running():
            self._restart_server()
            if self.server:
                self._show_notice("restarted")
        elif changed and self.config.use_https:
            self._restart_server()
        self._refresh_address_view()
        self._check_prompt_count()

    def _check_prompt_count(self) -> None:
        if (self.config.prompt_mode != "quicker" or self._count_pending
                or self.isMinimized() or self._closed):
            return
        self._count_pending = True
        epoch = self._get_prompt_epoch()

        def inspect() -> None:
            count, error = 0, ""
            if self._get_prompt_epoch() == epoch and self._get_prompt_mode() == "quicker":
                try:
                    count, error = library.prompt_status()
                except library.READ_ERRORS:
                    error = "prompts_unavailable"
            if not self._closed:
                self.prompt_counted.emit(epoch, count, error)

        QThreadPool.globalInstance().start(inspect)

    @Slot(int, int, str)
    def _display_prompt_count(self, epoch: int, count: int, error: str) -> None:
        self._count_pending = False
        if self._closed:
            return
        if epoch != self._prompt_epoch:
            self._check_prompt_count()
            return
        self._prompt_result = count, error
        self._refresh_prompt_status()

    def _refresh_prompt_status(self) -> None:
        if self.config.prompt_mode != "quicker":
            key = f"{self.config.prompt_mode}_hint"
        elif self._prompt_result is None:
            key = "checking"
        else:
            count, error = self._prompt_result
            if error == "profile_invalid":
                key = "profile_invalid"
            elif error and error != "missing":
                key = "unavailable"
            elif not count:
                key = "empty"
            else:
                self.prompt_status.setText(self._text("count").format(n=count))
                return
        self.prompt_status.setText(self._text(key))

    def _on_prompt_mode_changed(self) -> None:
        mode = self.prompt_combo.currentData()
        if mode == self.config.prompt_mode or mode not in ("quicker", "demo", "off"):
            return
        with self._lock:
            self.config.prompt_mode = mode
            self._prompt_epoch += 1
        self._save()
        self._prompt_result = None
        self._refresh_prompt_status()
        self._check_prompt_count()

    def _show_notice(self, key: str) -> None:
        self._notice = key
        self._refresh_notice()

    def _refresh_notice(self) -> None:
        key = self._config_notice or self._notice
        self.notice_label.setText(self._text(key) if key else "")
        self.notice_label.setVisible(bool(key))

    def _mark_client_connected(self) -> None:
        # FastAPI thread. Touch widgets only in the queued GUI slot below.
        with self._lock:
            self._last_client_seen = time.monotonic()
        self.client_connected.emit()

    @Slot()
    def _on_client_connected(self) -> None:
        if self._closed or not self._is_client_connected():
            return
        self._show_notice("")
        self._refresh_connection_status()

    def _clear_client_connection(self) -> None:
        with self._lock:
            self._last_client_seen = None

    def _is_client_connected(self) -> bool:
        with self._lock:
            last_seen = self._last_client_seen
        return last_seen is not None and time.monotonic() - last_seen <= CLIENT_CONNECTED_TTL_SECONDS

    def _refresh_connection_status(self) -> None:
        connected = self._is_ready() and self._is_client_connected()
        self.status_value.setText("●  " + self._text("status_connected" if connected else "status_disconnected"))
        dark = self.palette().window().color().lightness() < 128
        green = "#66d7b7" if dark else "#117352"
        style = f"color: {green}; font-weight: 600;" if connected else ""
        if self.status_value.styleSheet() != style:
            self.status_value.setStyleSheet(style)

    def _on_language_changed(self) -> None:
        language = self.language_combo.currentData()
        if language and self.config.language != language:
            with self._lock:
                self.config.language = language
                if self.config.prompt_mode == "demo":
                    self._prompt_epoch += 1
            self._save()
            self._apply_language()

    def _on_address_changed(self) -> None:
        address = self.address_combo.currentData()
        if address and address != self.selected_address:
            self.selected_address = address
            self._clear_client_connection()
            self._save_selected_address()
            self._refresh_address_view()
            self._show_notice("address_refreshed")

    def _on_use_https_changed(self, enabled: bool) -> None:
        self.config.use_https = enabled
        self._save()
        self._restart_server()
        self._show_notice("address_refreshed")

    def _copy_address(self) -> None:
        if self._is_ready():
            QApplication.clipboard().setText(self._access_url())
            self._show_notice("copy_done")

    def _confirm_refresh_token(self) -> None:
        answer = QMessageBox.question(
            self,
            self._text("reset_title"),
            self._text("confirm_refresh_message"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._rotate_token()

    def _on_session_changed(self, temporary: bool) -> None:
        self.config.temporary_session = temporary
        self._rotate_token()

    def _rotate_token(self) -> None:
        with self._lock:
            self.config.token = generate_token()
            self._last_client_seen = None
            self._prompt_epoch += 1
        self._save()
        self._refresh_address_view()
        self._show_notice("session_changed")

    def _on_config_recovered(self) -> None:
        self._config_notice = "recovered"

    def _save_selected_address(self) -> None:
        # Don't lose the last preferred LAN interface during an offline startup.
        if self.candidates and self.config.selected_address != self.selected_address:
            self.config.selected_address = self.selected_address
            self._save()

    def _save(self) -> None:
        if not self._can_save:
            return
        try:
            save_config(self.config)
            if self._config_notice == "save_failed":
                self._config_notice = ""
        except OSError:
            self._config_notice = "save_failed"
        self._refresh_notice()

    def _get_token(self) -> str:
        with self._lock:
            return self.config.token

    def _get_language(self) -> str:
        with self._lock:
            return self.config.language

    def _get_prompt_mode(self) -> str:
        with self._lock:
            return self.config.prompt_mode

    def _get_prompt_epoch(self) -> int:
        with self._lock:
            return self._prompt_epoch


def run_gui() -> int:
    multiprocessing.freeze_support()
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(_asset_path("app_icon.ico")))
    with ExitStack() as lifetime:
        try:
            requested = lifetime.enter_context(_instance_event())
        except OSError:
            QMessageBox.warning(None, "TextDrop Compose",
                                "\n".join(desktop_text(lang, "instance_failed") for lang in ("zh", "en")))
            return 1
        if requested is None:
            return 0
        window = MainWindow()
        # Polling is nonblocking. Some PySide6 builds reject native HANDLEs
        # passed to QWinEventNotifier even when created on the Qt thread.
        activation = QTimer(window)
        activation.timeout.connect(lambda: window.bring_to_front() if requested() else None)
        activation.start(350)
        window.show()
        return app.exec()

