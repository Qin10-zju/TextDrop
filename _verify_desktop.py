"""Windows desktop regression tests. No real input, clipboard, LAN, profiles or QR links."""

import json
import os
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from textdrop import config, gui, network, paste
from textdrop.clipboard import ClipboardRestoreError, ClipboardUnavailable
from textdrop.delivery import DeliveryUncertain, InputBusy, TargetChanged


class DesktopSettings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = gui.QApplication.instance() or gui.QApplication([])

    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, APPDATA=folder, LOCALAPPDATA=folder))

    def test_config_recovers_and_saves_atomically(self):
        path = config.config_path()
        path.parent.mkdir(parents=True)
        path.write_text('{"token":"old","auto_enter":"ctrl+enter","language":"en"}', encoding="utf-8")
        settings = config.load_config()
        self.assertEqual(settings.token, "old")
        self.assertEqual(settings.language, "en")
        self.assertEqual(settings.prompt_mode, "quicker")
        settings.token = "new"
        with patch.object(config.os, "replace", side_effect=OSError), self.assertRaises(OSError):
            config.save_config(settings)
        self.assertEqual(config.load_config().token, "old")
        self.assertEqual(list(path.parent.iterdir()), [path])
        broken = b'{"token":'
        path.write_bytes(broken)
        recovered = Mock()
        settings = config.load_config(recovered)
        recovered.assert_called_once()
        self.assertEqual(settings.prompt_mode, "off")
        self.assertTrue(settings.temporary_session)
        self.assertNotIn("token", json.loads(path.read_bytes()))
        self.assertEqual(next(path.parent.glob("config.damaged-*.json")).read_bytes(), broken)
        self.assertNotEqual(config.load_config().token, settings.token)

    def test_instance_notification(self):
        # Never signal an actual user session.
        name = "Local\\TextDrop.test." + uuid4().hex
        with gui._instance_event(name) as requested:
            self.assertFalse(requested())
            with gui._instance_event(name) as second:
                self.assertIsNone(second)
            self.assertTrue(requested())
            self.assertFalse(requested())
        with gui._instance_event(name) as later:
            self.assertIsNotNone(later)

    def test_window_and_service_state(self):
        class Server:
            def __init__(self, *args, **kwargs):
                self.running = self.ready = False

            def start(self):
                self.running = True

            def stop(self):
                self.running = False

            def is_running(self):
                return self.running

            def is_ready(self):
                return self.ready and self.running

        def replace(name, **kwargs):
            return self.enterContext(patch.object(gui, name, **kwargs))

        replace("LocalServer", new=Server)
        replace("find_available_port", return_value=9876)
        replace("paste_text", side_effect=AssertionError)
        replace("press_key", side_effect=AssertionError)
        replace("ensure_tls_certificate", return_value=(SimpleNamespace(certfile="mock", keyfile="mock"), False))
        addresses = replace("list_address_candidates", return_value=[])
        count = self.enterContext(patch.object(gui.library, "prompt_status", return_value=(5, "")))
        qr = self.enterContext(patch.object(gui, "make_qr_png", side_effect=lambda _: fake_qr))
        fake_qr = self._fixture_qr
        w = gui.MainWindow()
        self.addCleanup(w.close)
        w.show()

        def settle():
            self.assertTrue(gui.QThreadPool.globalInstance().waitForDone(2000))
            self.app.processEvents()

        settle()
        self.assertFalse(hasattr(w, "auto_enter_combo"))
        self.assertIn("5", w.prompt_status.text())
        self.assertFalse(w.copy_button.isEnabled())
        self.assertIn("局域网", w.qr_label.text())
        qr.assert_not_called()
        addresses.return_value = [network.AddressCandidate("192.0.2.2", "Wi-Fi", 1)]
        w._check_network_state()
        self.assertFalse(w.copy_button.isEnabled())
        qr.assert_not_called()
        w.server.ready = True
        w._check_ready()
        self.assertTrue(w.copy_button.isEnabled())
        self.assertTrue(w._access_url().startswith("http://192.0.2.2:9876/"))
        self.assertFalse(w.qr_label.pixmap().isNull())
        initial = w.server_state.get_token()
        w.temporary_checkbox.setChecked(True)
        self.assertNotEqual(w.server_state.get_token(), initial)
        self.assertNotIn("token", json.loads(config.config_path().read_bytes()))
        w.temporary_checkbox.setChecked(False)
        self.assertEqual(config.load_config().token, w.server_state.get_token())
        self.assertNotEqual(w.server_state.get_token(), initial)

        # A service thread cannot mutate widgets while the GUI loop is paused.
        worker = threading.Thread(target=w.server_state.mark_client_connected)
        worker.start()
        worker.join()
        self.assertFalse(w.notice_label.isHidden())
        settle()
        self.assertTrue(w.notice_label.isHidden())
        self.assertIn("已连接", w.status_value.text())
        epoch = w.server_state.get_prompt_epoch()
        count.reset_mock()
        for mode in ("off", "demo"):
            w.prompt_combo.setCurrentIndex(w.prompt_combo.findData(mode))
            self.assertGreater(w.server_state.get_prompt_epoch(), epoch)
            self.assertEqual(w.server_state.get_prompt_mode(), mode)
            self.assertEqual(config.load_config().prompt_mode, mode)
            w._check_network_state()
            settle()
        count.assert_not_called()
        self.assertIn("3", w.prompt_status.text())
        w.language_combo.setCurrentIndex(w.language_combo.findData("en"))
        self.assertIn("Three", w.prompt_status.text())
        w.use_https_checkbox.setChecked(True)
        self.assertIn("self-signed", w.security_tip_label.text())
        self.assertFalse(w.copy_button.isEnabled())
        self.assertTrue(w.qr_label.pixmap().isNull())
        w.server.ready = True
        w._check_ready()
        self.assertTrue(w._access_url().startswith("https://"))
        addresses.return_value = []
        w._check_network_state()
        self.assertFalse(w.copy_button.isEnabled())
        self.assertTrue(w.qr_label.pixmap().isNull())
        self.assertEqual(config.load_config().selected_address, "192.0.2.2")
        w.close()
        self.assertFalse(w.server.running)

    @property
    def _fixture_qr(self):
        from textdrop.qr import make_qr_png

        return make_qr_png("test fixture only")


class InputGuard(unittest.TestCase):
    def setUp(self):
        self.key = self.enterContext(patch.object(paste, "pyautogui"))
        self.target = self.enterContext(patch.object(paste, "_target", return_value=(1, 1)))
        self.current = Mock(return_value=True)
        self.restored = False

        @contextmanager
        def temporary(_):
            try:
                yield self.current
            finally:
                self.restored = True

        self.enterContext(patch.object(paste, "temporary_clipboard_text", temporary))

    def sequence(self):
        return [call.args for call in self.key.hotkey.call_args_list]

    def test_action_semantics(self):
        for replace in (False, True):
            for send in (False, True):
                self.key.reset_mock()
                paste.paste_text("word", "enter" if send else "", replace)
                expected = [("ctrl", "v")]
                if replace:
                    expected.insert(0, ("ctrl", "a"))
                if send:
                    expected.append(("enter",))
                self.assertEqual(self.sequence(), expected)
        self.key.reset_mock()
        paste.paste_text("", "enter", True)
        self.assertEqual(self.sequence(), [("ctrl", "v"), ("enter",)])
        paste.press_key("enter")
        self.key.press.assert_called_once_with("enter")

    def test_busy_and_delayed_clipboard(self):
        with paste._input_lock:
            with self.assertRaises(InputBusy):
                paste.paste_text("sample")
            with self.assertRaises(InputBusy):
                paste.press_key("tab")
        with patch.object(paste, "time", monotonic=Mock(side_effect=[0, 2])):
            with self.assertRaises(InputBusy):
                paste.paste_text("sample", "enter")
        self.current.return_value = False
        with self.assertRaises(ClipboardUnavailable):
            paste.paste_text("sample", "enter", True)
        self.assertFalse(self.key.hotkey.called)
        self.assertFalse(self.key.press.called)
        self.assertTrue(self.restored)

    def test_focus_switch_before_and_after_keys(self):
        for targets, expected, error in (
            ([1, 2], [], TargetChanged),
            ([1, 1, 2], [("ctrl", "a")], DeliveryUncertain),
            ([1, 1, 1, 2], [("ctrl", "a"), ("ctrl", "v")], DeliveryUncertain),
        ):
            self.key.reset_mock()
            self.target.side_effect = targets
            with self.assertRaises(error):
                paste.paste_text("sample", "enter", True)
            self.assertEqual(self.sequence(), expected)
            self.assertTrue(self.restored)

    def test_partial_failure(self):
        self.key.hotkey.side_effect = [None, RuntimeError]
        with self.assertRaises(DeliveryUncertain):
            paste.paste_text("sample", "enter")
        self.assertTrue(self.restored)

        @contextmanager
        def restore_failure(_):
            yield self.current
            raise ClipboardRestoreError

        self.key.hotkey.side_effect = None
        with patch.object(paste, "temporary_clipboard_text", restore_failure):
            with self.assertRaises(ClipboardRestoreError):
                paste.paste_text("sample")


if __name__ == "__main__":
    unittest.main(verbosity=2)
