import os
import json
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox
from rebind_core.rule_catalog import DEFAULTS
from rebind_ui.service import RebindService
from test_support import SOURCES, input_block, UiTestCase


class SessionLayoutTests(UiTestCase):
    def test_remembering_is_off_by_default_and_writes_nothing(self) -> None:
        self.assertFalse(self.window.remember_layout_check.isChecked())
        self.window.entries["card_raise"].setText("f2")
        self._reopen_window()
        self.assertFalse(self.window.remember_layout_check.isChecked())
        self.assertEqual(self.window.entries["card_raise"].text(), DEFAULTS["card_raise"])
        self.assertFalse((Path(self.window.service.settings_dir) / "settings.ini").exists())
        self.assertFalse(Path(self.window.service.session_path).exists())

    def test_frozen_application_stores_session_in_settings_folder(self) -> None:
        executable = str(Path(self.directory.name) / "key-rebind.exe")
        with patch("rebind_ui.service.sys.frozen", True, create=True), \
                patch("rebind_ui.service.sys.executable", executable):
            service = RebindService()
        settings_dir = Path(self.directory.name) / "settings"
        self.assertEqual(service.settings_dir, str(settings_dir))
        self.assertEqual(service.session_path, str(settings_dir / "last-session.json"))
        service.save_session_preferences(True, "")
        service.save_layout(
            service.session_path, self.window._layout_bindings(),
            {section: check.isChecked() for section, check in self.window.link_checks.items()},
        )
        self.assertTrue((settings_dir / "settings.ini").is_file())
        self.assertTrue(Path(service.session_path).is_file())
        self.assertIn(str(settings_dir), self.window.remember_layout_check.toolTip())
        self._reopen_window()
        self.assertTrue(self.window.remember_layout_check.isChecked())
        self.assertIn("Previous session restored", self.window.layout_status.text())

    def test_old_session_files_are_left_in_place(self) -> None:
        old_settings = Path(self.directory.name) / "settings.ini"
        old_snapshot = Path(self.directory.name) / "last-session.json"
        old_settings.write_text("[General]\nremember_layout=true\n", encoding="utf-8")
        old_snapshot.write_text("old snapshot", encoding="utf-8")
        self._reopen_window()
        self.assertFalse(self.window.remember_layout_check.isChecked())
        self.assertFalse(Path(self.window.service.settings_dir).exists())
        self.assertEqual(old_settings.read_text(encoding="utf-8"), "[General]\nremember_layout=true\n")
        self.assertEqual(old_snapshot.read_text(encoding="utf-8"), "old snapshot")

    def test_layout_dialogs_start_in_application_directory_and_remember_selection(self) -> None:
        with patch.object(QFileDialog, "getSaveFileName", return_value=("", "")) as dialog:
            self.window._save_layout()
        self.assertEqual(dialog.call_args.args[2], str(Path(self.directory.name) / "key-layout.json"))
        with patch.object(QFileDialog, "getOpenFileName", return_value=("", "")) as dialog:
            self.window._load_layout()
        self.assertEqual(dialog.call_args.args[2], self.directory.name)

        preset = str(Path(self.directory.name) / "custom.json")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(preset, "")):
            self.window._save_layout()
        with patch.object(QFileDialog, "getOpenFileName", return_value=("", "")) as dialog:
            self.window._load_layout()
        self.assertEqual(dialog.call_args.args[2], preset)

    def test_remember_checkbox_is_right_aligned_and_scrollbar_is_thin(self) -> None:
        self.window.show()
        for width, height in ((810, 900), (510, 480)):
            with self.subTest(width=width):
                self.window.resize(width, height)
                self.app.processEvents()
                checkbox = self.window.remember_layout_check
                save = self.window.save_layout_button
                self.assertEqual(
                    checkbox.mapTo(self.window.page, QPoint(checkbox.width(), 0)).x(),
                    save.mapTo(self.window.page, QPoint(save.width(), 0)).x(),
                )
                self.assertGreaterEqual(
                    checkbox.mapTo(self.window.page, QPoint()).y(),
                    save.mapTo(self.window.page, QPoint(0, save.height())).y(),
                )
                self.assertLessEqual(self.window.scroll.verticalScrollBar().width(), 4)

    def test_session_restores_drafts_blanks_links_and_keeps_named_presets(self) -> None:
        preset = Path(self.directory.name) / "preset.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(preset), "")):
            self.window._save_layout()
        original_preset = preset.read_bytes()
        self.window.remember_layout_check.setChecked(True)
        self.window.entries["minigame_start"].clear()
        self.window.entries["slot7"].setText("5")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].clear()
        self.window.entries["cursor_toggle"].clear()
        self.window.combo_entries["cursor_toggle"].clear()
        expected = self.window._layout_bindings()
        with patch.object(RebindService, "generate") as generate:
            self._reopen_window()
        generate.assert_not_called()
        self.assertTrue(self.window.remember_layout_check.isChecked())
        self.assertEqual(self.window._layout_bindings(), expected)
        self.assertFalse(self.window.link_checks["Pinball"].isChecked())
        self.assertEqual(self.window.reference_entries["rock_paper_scissors"].text(), "5")
        self.assertEqual(self.window._layout_path, str(preset))
        self.assertEqual(preset.read_bytes(), original_preset)
        self.assertIn("Previous session restored", self.window.layout_status.text())

    def test_session_autosave_waits_for_committed_edits_and_saves_link_changes(self) -> None:
        self.window._session_timer.setInterval(5)
        self.window.remember_layout_check.setChecked(True)
        entry = self.window.entries["card_raise"]
        self.window._begin_edit(entry)
        entry.setText("f2")
        QTest.qWait(50)
        snapshot = Path(self.window.service.session_path)
        self.assertFalse(snapshot.exists())
        self.window._finish_edit()
        QTest.qWait(50)
        self.assertEqual(json.loads(snapshot.read_text())["bindings"]["card_raise"], "f2")
        self.window.link_checks["Pinball"].setChecked(False)
        QTest.qWait(50)
        self.assertFalse(json.loads(snapshot.read_text())["linked_categories"]["Pinball"])

    def test_disabling_remembering_keeps_snapshot_and_starts_with_defaults(self) -> None:
        self.window.remember_layout_check.setChecked(True)
        self.window.entries["card_raise"].setText("f2")
        self.assertTrue(self.window._save_session_snapshot())
        snapshot = Path(self.window.service.session_path)
        previous = snapshot.read_bytes()
        self.window.remember_layout_check.setChecked(False)
        self.window.entries["card_raise"].setText("f3")
        self._reopen_window()
        self.assertFalse(self.window.remember_layout_check.isChecked())
        self.assertEqual(self.window.entries["card_raise"].text(), DEFAULTS["card_raise"])
        self.assertEqual(snapshot.read_bytes(), previous)

    def test_loading_and_resetting_update_snapshot_without_overwriting_preset(self) -> None:
        preset = Path(self.directory.name) / "preset.json"
        self.window.entries["card_raise"].setText("f2")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(preset), "")):
            self.window._save_layout()
        original = preset.read_bytes()
        self.window.remember_layout_check.setChecked(True)
        self.window.entries["card_raise"].setText("f3")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(preset), "")):
            self.window._load_layout()
        self.assertTrue(self.window._save_session_snapshot())
        snapshot = Path(self.window.service.session_path)
        self.assertEqual(json.loads(snapshot.read_text())["bindings"]["card_raise"], "f2")
        self.window._reset_defaults()
        self.assertTrue(self.window._save_session_snapshot())
        self.assertEqual(json.loads(snapshot.read_text())["bindings"]["card_raise"], DEFAULTS["card_raise"])
        self.assertEqual(preset.read_bytes(), original)

    def test_invalid_snapshot_is_preserved_until_loading_or_resetting(self) -> None:
        for invalid, recovery in (
            ("broken JSON", "load"),
            ('{"version": 999, "bindings": {}, "linked_categories": {}}', "reset"),
        ):
            with self.subTest(recovery=recovery):
                self.window.remember_layout_check.setChecked(False)
                self.window.service.save_session_preferences(True, "")
                snapshot = Path(self.window.service.session_path)
                snapshot.write_text(invalid, encoding="utf-8")
                self._reopen_window()
                self.assertTrue(self.window._session_suspended)
                self.assertIn("Automatic saving is paused", self.window.layout_status.text())
                self.window.entries["card_raise"].setText("f2")
                self.window._save_session_snapshot()
                self.window.remember_layout_check.setChecked(False)
                self.window.remember_layout_check.setChecked(True)
                self.window._save_session_snapshot()
                self.assertEqual(snapshot.read_text(encoding="utf-8"), invalid)
                if recovery == "load":
                    preset = Path(self.directory.name) / "recovery.json"
                    self.window.service.save_layout(
                        str(preset), self.window._layout_bindings(),
                        {section: check.isChecked() for section, check in self.window.link_checks.items()},
                    )
                    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(preset), "")):
                        self.window._load_layout()
                else:
                    self.window._reset_defaults()
                self.assertFalse(self.window._session_suspended)
                self.assertTrue(self.window._save_session_snapshot())
                self.assertEqual(json.loads(snapshot.read_text())["bindings"], self.window._layout_bindings())

    def test_missing_snapshot_is_normal_but_invalid_preferences_are_reported(self) -> None:
        self.window.service.save_session_preferences(True, "")
        self._reopen_window()
        self.assertTrue(self.window.remember_layout_check.isChecked())
        self.assertFalse(self.window._session_suspended)
        self.assertFalse(Path(self.window.service.session_path).exists())
        self.window.remember_layout_check.setChecked(False)
        settings = Path(self.window.service.settings_dir) / "settings.ini"
        contents = "[General]\nremember_layout=not-a-boolean\n"
        settings.write_text(contents, encoding="utf-8")
        self._reopen_window()
        self.assertFalse(self.window.remember_layout_check.isEnabled())
        self.assertIn("Could not read session settings", self.window.layout_status.text())
        self.window._reset_defaults()
        self.window.close()
        self.assertEqual(settings.read_text(encoding="utf-8"), contents)

    def test_preferences_write_error_reverts_the_checkbox(self) -> None:
        with patch.object(self.window.service, "save_session_preferences", side_effect=OSError("read only")):
            self.window.remember_layout_check.setChecked(True)
        self.assertFalse(self.window.remember_layout_check.isChecked())
        self.assertIn("read only", self.window.layout_status.text())
        self.assertEqual(self.window.layout_status.property("kind"), "error")
        self.assertFalse(Path(self.window.service.session_path).exists())

    def test_failed_autosave_preserves_snapshot_and_close_can_cancel_or_discard(self) -> None:
        self.window.remember_layout_check.setChecked(True)
        self.assertTrue(self.window._save_session_snapshot())
        snapshot = Path(self.window.service.session_path)
        original = snapshot.read_bytes()
        self.window.entries["card_raise"].setText("f2")
        with patch.object(self.window.service, "save_layout", side_effect=OSError("disk full")):
            self.assertFalse(self.window._save_session_snapshot())
            self.assertIn("disk full", self.window.layout_status.text())
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel):
                self.assertFalse(self.window.close())
            self.assertEqual(snapshot.read_bytes(), original)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard):
                self.assertTrue(self.window.close())
            self.assertEqual(snapshot.read_bytes(), original)

    def test_legacy_remote_precision_combo_loads_as_two_alternatives(self) -> None:
        path = Path(self.directory.name) / "legacy.json"
        bindings = self.window._layout_bindings()
        del bindings["remote_precision_key2"]
        bindings["remote_precision"] = ["alt", "mouseX2"]
        links = {name: check.isChecked() for name, check in self.window.link_checks.items()}
        self.window.service.save_layout(str(path), bindings, links)
        loaded, loaded_links, missing, _removed, _reset = self.window.service.load_layout(str(path))
        self.assertEqual(missing, 0)
        self.window._apply_layout(loaded, loaded_links)
        self.assertEqual(self.window.entries["remote_precision"].text(), "alt")
        self.assertEqual(self.window.entries["remote_precision_key2"].text(), "mouseX2")

        bindings["remote_precision"] = ["alt"]
        self.window.service.save_layout(str(path), bindings, links)
        with self.assertRaisesRegex(ValueError, "remote precision"):
            self.window.service.load_layout(str(path))

    def test_incompatible_remote_rotation_keys_reset_when_layout_is_loaded(self) -> None:
        path = Path(self.directory.name) / "old-rotation.json"
        bindings = self.window._layout_bindings()
        bindings["remote_rotation_x"] = ["alt", "mouseM"]
        bindings["remote_rotation_y"] = "f4"
        bindings["remote_pull"] = "f3"
        links = {name: check.isChecked() for name, check in self.window.link_checks.items()}
        self.window.service.save_layout(str(path), bindings, links)
        original = path.read_bytes()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertEqual(self.window.entries["remote_rotation_x"].text(), "ctrl")
        self.assertEqual(self.window.combo_entries["remote_rotation_x"].text(), "mouseWheel")
        self.assertEqual(self.window.entries["remote_rotation_y"].text(), "mouseWheel")
        self.assertEqual(self.window.entries["remote_pull"].text(), "f3")
        self.assertIn("2 fixed-key settings were reset", self.window.layout_status.text())
        self.assertEqual(path.read_bytes(), original)
        bindings["remote_rotation_x"] = ["f4", "mouseWheel"]
        bindings["remote_rotation_y"] = "mouseWheel"
        self.window.service.save_layout(str(path), bindings, links)
        loaded, _links, _missing, _removed, reset = self.window.service.load_layout(str(path))
        self.assertEqual(reset, 0)
        self.assertEqual(loaded["remote_rotation_x"], ["f4", "mouseWheel"])

    def test_old_photo_bindings_are_migrated(self) -> None:
        path = Path(self.directory.name) / "old-photo.json"
        bindings = self.window._layout_bindings()
        bindings.update({
            "photo_precision_move": "z",
            "photo_fov_up": "f2",
            "photo_fov_down": "f3",
            "photo_previous_option": "f4",
            "photo_next_option": "f5",
        })
        links = {name: check.isChecked() for name, check in self.window.link_checks.items()}
        self.window.service.save_layout(str(path), bindings, links)
        original = path.read_bytes()
        loaded, _links, missing, removed, reset = self.window.service.load_layout(str(path))
        self.assertEqual(loaded["photo_precision_move"], "shift")
        self.assertTrue(removed)
        self.assertEqual(reset, 1)
        self.assertEqual(missing, 0)
        for field in ("photo_fov_up", "photo_fov_down", "photo_previous_option", "photo_next_option"):
            self.assertNotIn(field, loaded)
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertEqual(self.window.entries["photo_precision_move"].text(), "shift")
        self.assertFalse(self.window.entries["photo_precision_move"].isEnabled())
        self.assertIn("Removed settings were ignored", self.window.layout_status.text())
        self.assertIn("1 fixed-key settings were reset", self.window.layout_status.text())
        self.assertEqual(path.read_bytes(), original)

    def test_verified_bindings_and_references_survive_layout_round_trip(self) -> None:
        path = Path(self.directory.name) / "layout.json"
        values = {
            "minigame_start": "f9", "slot7": "5", "details_guide": "f2", "slot2": "j", "slot4": "l",
            "arm_wrestling_strength": "f4", "card_view_hand": "f11",
            "card_check": "9", "card_all_in": "tab", "card_half_raise": "f12",
            "card_raise": "2", "minigame_cancel": "f8",
        }
        for field, value in values.items():
            self.window.entries[field].setText(value)
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertFalse(set(self.window.reference_entries) & set(data["bindings"]))
        self.assertEqual(data["bindings"]["slot7"], "5")
        self.assertNotIn("ui_details", data["bindings"])
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        for field, value in values.items():
            self.assertEqual(self.window.entries[field].text(), value)
        self.assertEqual(self.window.reference_entries["rock_paper_scissors"].text(), "5")
        self.assertEqual(self.window.reference_entries["card_call"].text(), "f9")

    def test_pre_slot7_layout_is_rejected_without_changing_bindings(self) -> None:
        path = Path(self.directory.name) / "pre-slot7-layout.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["bindings"]["ui_details"] = data["bindings"].pop("slot7")
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window.entries["slot7"].setText("f2")
        before = self.window._binding_values()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            with patch.object(QMessageBox, "warning") as warning:
                self.window._load_layout()
        warning.assert_called_once()
        self.assertIn("Unrecognized layout entries: ui_details", self.window.layout_status.text())
        self.assertEqual(self.window._binding_values(), before)

    def test_layout_round_trip_preserves_bindings_and_links(self) -> None:
        path = str(Path(self.directory.name) / "my-layout.json")
        self.window.entries["menu_left2"].setText("v")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("b")
        self.window.entries["pinball_right"].setText("x")
        self.window.entries["cursor_toggle"].setText("alt")
        self.window.combo_entries["cursor_toggle"].setText("")
        self.window.entries["housing_undo"].setText("alt")
        self.window.combo_entries["housing_undo"].setText("v")
        expected = self.window._binding_values()
        with patch.object(QFileDialog, "getSaveFileName", return_value=(path, "")):
            self.window._save_layout()
        self.assertTrue(Path(path).is_file())
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(path, "")):
            self.window._load_layout()
        self.assertEqual(self.window._binding_values(), expected)
        self.assertFalse(self.window.link_checks["Pinball"].isChecked())
        self.assertTrue(self.window.entries["pinball_left"].isEnabled())
        self.assertTrue(self.window.link_checks["Milking cow"].isChecked())
        self.assertFalse(self.window.entries["milking_left"].isEnabled())
        self.window.entries["menu_left2"].setText("n")
        self.assertEqual(self.window.entries["milking_left"].text(), "n")
        self.assertEqual(self.window.entries["pinball_left"].text(), "b")

    def test_blank_alternatives_survive_layout_round_trip_and_generation(self) -> None:
        path = str(Path(self.directory.name) / "single-alternatives.json")
        self.window.link_checks["Pinball"].setChecked(False)
        self.assertTrue(self.window.entries["pinball_left_key2"].isEnabled())
        self.window.entries["pinball_left"].clear()
        self.window.entries["pinball_left_key2"].setText("mouseX1")
        self.window.entries["pinball_right_key2"].clear()
        self.window.entries["cursor_toggle"].clear()
        self.window.combo_entries["cursor_toggle"].clear()
        expected = self.window._binding_values()
        with patch.object(QFileDialog, "getSaveFileName", return_value=(path, "")):
            self.window._save_layout()
        self.window._reset_defaults()
        self.assertEqual(self.window.entries["pinball_left_key2"].text(), "mouseL")
        self.assertEqual(self.window.entries["pinball_right_key2"].text(), "mouseR")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(path, "")):
            self.window._load_layout()
        self.assertEqual(self.window._binding_values(), expected)
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result)
        common_path = Path(self.directory.name) / "Movement_keys_rebind/files/0012/ui/inputmap_common.xml"
        common = common_path.read_text(encoding="utf-8")
        self.assertIn('Key="mouseX1"', input_block(common, "GimmickInput_PinballLeftDownOnce"))
        self.assertNotIn('Key=""', input_block(common, "GimmickInput_PinballLeftDownOnce"))
        self.assertNotIn('Key="mouseR"', input_block(common, "GimmickInput_PinballRightDownOnce"))
        self.assertNotIn('Key="ctrl shift"', input_block(common, "MouseCursorToggle"))

    def test_invalid_layout_does_not_change_current_bindings(self) -> None:
        path = Path(self.directory.name) / "invalid.json"
        path.write_text('{"version": 1, "bindings": []}', encoding="utf-8")
        self.window.entries["menu_left2"].setText("v")
        before = self.window._binding_values()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            with patch.object(QMessageBox, "warning") as warning:
                self.window._load_layout()
        warning.assert_called_once()
        self.assertEqual(self.window._binding_values(), before)
        self.assertEqual(self.window.layout_status.property("kind"), "error")

    def test_previous_menu_layout_version_is_rejected_without_changing_ui(self) -> None:
        path = Path(self.directory.name) / "previous-menu.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["version"] = 1
        path.write_text(json.dumps(data), encoding="utf-8")
        before = self.window._binding_values()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            with patch.object(QMessageBox, "warning") as warning:
                self.window._load_layout()
        warning.assert_called_once()
        self.assertIn("Unsupported layout version", self.window.layout_status.text())
        self.assertEqual(self.window._binding_values(), before)

    def test_older_layout_adds_missing_bindings_with_a_notice(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["bindings"]["fishing_reel"]
        del data["bindings"]["pinball_left_key2"]
        del data["bindings"]["pinball_right_key2"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window.entries["fishing_reel"].setText("b")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertEqual(self.window.entries["fishing_reel"].text(), "space")
        self.assertEqual(self.window.entries["pinball_left_key2"].text(), "mouseL")
        self.assertEqual(self.window.entries["pinball_right_key2"].text(), "mouseR")
        self.assertIn("3 missing settings initialized", self.window.layout_status.text())

    def test_older_layout_preserves_menu_7_and_initializes_details_guide(self) -> None:
        path = Path(self.directory.name) / "old-details-layout.json"
        self.window.entries["slot7"].setText("f2")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["bindings"]["details_guide"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertEqual(self.window.entries["slot7"].text(), "f2")
        self.assertEqual(self.window.reference_entries["rock_paper_scissors"].text(), "f2")
        self.assertEqual(self.window.entries["details_guide"].text(), "5")
        self.assertIn("1 missing settings initialized", self.window.layout_status.text())

    def test_layout_with_separate_cancel_controls_reports_replaced_settings(self) -> None:
        path = Path(self.directory.name) / "separate-cancel-layout.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["bindings"]["minigame_cancel"]
        data["bindings"].update({"fishing_end": "f1", "milking_end": "f2"})
        path.write_text(json.dumps(data), encoding="utf-8")
        bindings, _links, missing, removed, _reset = self.window.service.load_layout(str(path))
        self.assertEqual(bindings["minigame_cancel"], "escape")
        self.assertEqual(missing, 1)
        self.assertTrue(removed)
        self.assertNotIn("fishing_end", bindings)
        self.assertNotIn("milking_end", bindings)

    def test_older_layout_initializes_barber_links_without_changing_focus(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        self.window.entries["slot1"].setText("v")
        self.window.entries["barber_focus"].setText("f2")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        for field in list(data["bindings"]):
            if field.startswith("barber_") and field != "barber_focus":
                del data["bindings"][field]
        del data["linked_categories"]["Barber"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertTrue(self.window.link_checks["Barber"].isChecked())
        self.assertEqual(self.window.entries["barber_previous_option"].text(), "v")
        self.assertEqual(self.window.entries["barber_focus"].text(), "f2")
        self.assertIn("missing settings initialized", self.window.layout_status.text())

    def test_older_layout_ignores_removed_interaction_binding(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("b")
        self.window.entries["pinball_launch"].setText("f2")
        self.window.entries["claw_x"].setText("f3")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["bindings"]["interaction_rt"] = "v"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertNotIn("interaction_rt", self.window.entries)
        self.assertFalse(self.window.link_checks["Pinball"].isChecked())
        self.assertEqual(self.window.entries["pinball_left"].text(), "b")
        self.assertEqual(self.window.entries["pinball_launch"].text(), "f2")
        self.assertEqual(self.window.entries["claw_x"].text(), "f3")
        self.assertIn("Removed settings were ignored", self.window.layout_status.text())

    def test_older_layout_initializes_missing_housing_combos(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        for field in ("housing_undo", "housing_redo"):
            del data["bindings"][field]
        path.write_text(json.dumps(data), encoding="utf-8")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        for field in ("housing_undo", "housing_redo"):
            self.assertEqual(
                [self.window.entries[field].text(), self.window.combo_entries[field].text()],
                DEFAULTS[field].split(),
            )
        self.assertIn("2 missing settings initialized", self.window.layout_status.text())

    def test_older_layout_ignores_removed_gimmick_settings_and_reports_it(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        self.window.entries["minigame_start"].setText("b")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["bindings"].update({
            "gimmick_a": "t", "gimmick_b": "escape", "gimmick_x": "r", "gimmick_y": "t",
            "gimmick_left": "b", "gimmick_right": "e", "gimmick_aim": "ctrl", "gimmick_camera": "v",
        })
        for separate_category in (False, True):
            with self.subTest(separate_category=separate_category):
                if separate_category:
                    data["linked_categories"]["Gimmicks / interactive mechanics"] = False
                path.write_text(json.dumps(data), encoding="utf-8")
                self.window._reset_defaults()
                with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
                    self.window._load_layout()
                self.assertEqual(self.window.entries["minigame_start"].text(), "b")
                self.assertIn("Removed settings were ignored", self.window.layout_status.text())

    def test_older_layout_ignores_removed_fill_path_combo(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        self.window.entries["pinball_right"].setText("b")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["bindings"]["housing_fill_path"] = ["lshift", "mouseL"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertNotIn("housing_fill_path", self.window.entries)
        self.assertEqual(self.window.entries["pinball_right"].text(), "b")
        self.assertIn("Removed settings were ignored", self.window.layout_status.text())

    def test_save_failure_is_reported(self) -> None:
        path = str(Path(self.directory.name) / "missing" / "layout.json")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(path, "")):
            with patch.object(QMessageBox, "warning") as warning:
                self.window._save_layout()
        warning.assert_called_once()
        self.assertIn("Could not save layout", self.window.layout_status.text())
        self.assertFalse(Path(path).exists())

    def test_linked_key_mismatch_is_rejected_without_changing_ui(self) -> None:
        path = Path(self.directory.name) / "bad-link.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["bindings"]["milking_left"] = "b"
        path.write_text(json.dumps(data), encoding="utf-8")
        before = self.window._binding_values()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            with patch.object(QMessageBox, "warning") as warning:
                self.window._load_layout()
        warning.assert_called_once()
        self.assertIn("linked menu key", self.window.layout_status.text())
        self.assertEqual(self.window._binding_values(), before)
