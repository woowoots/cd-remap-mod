import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QLabel, QMessageBox, QToolButton

from rebind_core.engine import generate_rebind_outputs
from rebind_core.models import DEFAULTS, KEY_RULE_SPECS, RebindConfig, SECTION_HOUSING, SourceFile
from rebind_core.parser import get_customizable_keys
from rebind_core.patterns import INPUT_BLOCK_RE, NAME_ATTR_RE
from rebind_core.transformer import TAG_RE, _attr_value, process_text
from rebind_core.validation import validate_values
from rebind_ui.app import RebindWindow
from rebind_ui.service import RebindService
from rebind_ui.widgets import GeneratedDialog


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "vanilla_sources_files"


def input_block(text: str, name: str) -> str:
    for match in INPUT_BLOCK_RE.finditer(text):
        name_match = NAME_ATTR_RE.search(match.group(1))
        if name_match and name_match.group(1) == name:
            return match.group(2)
    raise AssertionError(f"Input {name!r} not found")


class ContextBindingTests(unittest.TestCase):
    def test_context_rules_match_real_keyboard_bindings(self) -> None:
        source_text = {
            source: (SOURCES / f"{source.value}.xml").read_text(encoding="utf-8")
            for source in SourceFile
        }
        for spec in KEY_RULE_SPECS:
            for target in spec.targets:
                for name in target.exact_names:
                    with self.subTest(field=spec.field, source=target.source_file, name=name):
                        body = input_block(source_text[target.source_file], name)
                        self.assertTrue(any(
                            tag.group(1) in spec.selector.tags
                            and DEFAULTS[spec.field] in (_attr_value(tag.group(0), "Key") or "").split()
                            for tag in TAG_RE.finditer(body)
                        ))

    def test_context_overrides_menu_rules_without_changing_movement_or_gamepad(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "up": "i", "menu_left": "b", "menu_right": "n",
            "slot1": "v", "slot2": "x", "menu_left2": "m",
            "housing_rotate_left": "b", "housing_rotate_right": "n",
            "rock_paper_a": "x", "milking_left": "m", "pinball_left": "m",
        })
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        self.assertIn('Key="i"', input_block(inputmap, "MoveUp"))
        self.assertIn('Key="b"', input_block(inputmap, "VHousing_Rotate_Left_Released"))
        self.assertIn('Key="x"', input_block(common, "RockPaperSciAPress"))
        self.assertIn('Key="m"', input_block(common, "MilkingCowLTDownOnce"))
        self.assertIn('Key="m"', input_block(common, "MilkingCowLTRelease"))
        self.assertIn('Key="m"', input_block(common, "GimmickInput_PinballLeftDownOnce"))
        for name in ("VHousing_CameraMove_UI", "FishingRod"):
            keys = [
                _attr_value(tag.group(0), "Key") or ""
                for tag in TAG_RE.finditer(input_block(common, name))
                if tag.group(1) in ("Keyboard", "KeyboardMouse")
            ]
            self.assertTrue(any("i" in key.split() for key in keys), name)
            self.assertFalse(any("w" in key.split() for key in keys), name)

    def test_context_bindings_cannot_use_movement_keys(self) -> None:
        values = DEFAULTS.copy()
        values["pinball_right"] = values["up"]
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(values, keys)
        self.assertFalse(valid)
        self.assertIn("movement", message)

    def test_removed_gimmick_rules_leave_existing_global_remaps_in_place(self) -> None:
        values = DEFAULTS.copy()
        values.update({"slot1": "v", "slot2": "x", "menu_left": "b", "menu_right": "n"})
        text = ('<Input Name="GimmickInput_LTRT">'
                '<KeyboardMouse Key="q e"/><GamePad Key="q"/></>')
        transformed = process_text(text, RebindConfig(values), SourceFile.INPUTMAP_COMMON)
        self.assertIn('<KeyboardMouse Key="v x"/>', transformed)
        self.assertIn('<GamePad Key="q"/>', transformed)

    def test_housing_bindings_cover_both_files_and_keep_modifiers_separate(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "housing_ctrl": "alt",
            "housing_group_demolition_modifier": "rshift",
            "housing_mode_change": "n",
            "housing_delete": "x",
            "housing_menu": "v",
            "housing_revert": "b",
            "housing_change_house": "f2",
            "housing_place": "enter",
            "housing_mouse_close": "mouseX2",
        })
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        self.assertIn('Key="mouseWheel alt"', input_block(inputmap, "VHousing_CursorObject_Rotate"))
        for name, key in (
            ("VHousing_ObjectRotate_UI", "alt mouseWheel"),
            ("VHousing_Demolish_Group_UI", "rshift mouseL"),
            ("HousingModeChange", "n"),
            ("VHousing_Delete_UI", "x"),
            ("InstallOpenMenu_UI", "v"),
            ("HousingConfirmModalRevert", "b"),
            ("InstallChangeHouse_UI", "f2"),
            ("UseItem4", "enter"),
            ("ChangeHouse", "enter"),
            ("MouseCloseHousing", "mouseX2"),
        ):
            with self.subTest(name=name):
                self.assertIn(f'Key="{key}"', input_block(common, name))

    def test_self_closing_input_references_are_not_treated_as_binding_blocks(self) -> None:
        values = DEFAULTS.copy()
        values["minigame_key_a"] = "v"
        text = ('<InputGroup><Input Name="Key_MiniGame_A"/>'
                '<Input Name="Key_MiniGame_B"/></InputGroup>'
                '<Input Name="Key_MiniGame_A"><KeyboardMouse Key="f"/></Input>')
        transformed = process_text(text, RebindConfig(values), SourceFile.INPUTMAP)
        self.assertIn('<Input Name="Key_MiniGame_A"/>', transformed)
        self.assertIn('<Input Name="Key_MiniGame_B"/>', transformed)
        self.assertIn('<KeyboardMouse Key="v"/></Input>', transformed)


class ContextBindingUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.window = RebindWindow(RebindService(self.directory.name))
        self.window.inputmap_path["input"].setText(str(SOURCES / "inputmap.xml"))
        self.window.inputmap_common_path["input"].setText(str(SOURCES / "inputmap_common.xml"))

    def tearDown(self) -> None:
        self.app.removeEventFilter(self.window)
        self.window.close()
        self.directory.cleanup()

    def test_link_toggle_syncs_and_disables_only_linked_fields(self) -> None:
        linked = self.window.entries["pinball_left"]
        independent = self.window.entries["pinball_right"]
        check = self.window.link_checks["Pinball"]
        self.assertTrue(check.isChecked())
        self.assertFalse(linked.isEnabled())
        self.assertTrue(independent.isEnabled())
        self.window._begin_edit(linked)
        self.assertIsNone(self.window._active_entry)
        self.window.entries["menu_left2"].setText("v")
        self.assertEqual(linked.text(), "v")
        check.setChecked(False)
        self.assertTrue(linked.isEnabled())
        linked.setText("b")
        self.window.entries["menu_left2"].setText("n")
        self.assertEqual(linked.text(), "b")
        check.setChecked(True)
        self.assertFalse(linked.isEnabled())
        self.assertEqual(linked.text(), "n")
        self.window._reset_defaults()
        self.assertTrue(check.isChecked())
        self.assertEqual(linked.text(), "z")

    def test_success_popup_preserves_scroll_and_writes_files(self) -> None:
        self.window.show()
        self.app.processEvents()
        scrollbar = self.window.scroll.verticalScrollBar()
        self.assertGreater(scrollbar.maximum(), 0)
        scrollbar.setValue(scrollbar.maximum() // 2)
        original_position = scrollbar.value()
        with patch.object(GeneratedDialog, "exec", return_value=QDialog.DialogCode.Accepted) as popup:
            self.window._generate()
        self.app.processEvents()
        popup.assert_called_once()
        self.assertEqual(scrollbar.value(), original_position)
        output = Path(self.directory.name) / "Movement_keys_rebind/files/0012/ui"
        self.assertTrue((output / "inputmap.xml").is_file())
        self.assertTrue((output / "inputmap_common.xml").is_file())

    def test_unlinked_category_generates_independent_keys(self) -> None:
        self.window.entries["menu_left2"].setText("v")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("b")
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result.get("error"))
        common = Path(result["files"][1]).read_text(encoding="utf-8")
        self.assertIn('Key="b"', input_block(common, "GimmickInput_PinballLeftDownOnce"))
        self.assertIn('Key="b"', input_block(common, "GimmickInput_PinballLeftRelease"))
        self.assertIn('Key="v"', input_block(common, "MilkingCowLTDownOnce"))

    def test_context_sections_expand_and_collapse(self) -> None:
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == "Pinball"
        )
        check = self.window.link_checks["Pinball"]
        self.assertFalse(check.isVisible())
        toggle.click()
        self.assertTrue(check.isVisible())
        toggle.click()
        self.assertFalse(check.isVisible())

    def test_general_minigames_come_first_after_housing(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        titles = [section["title"] for section in sections]
        cursor = titles.index("Cursor")
        self.assertEqual(titles[cursor + 1:cursor + 4], ["Barber", "Trader", "Housing"])
        minigames = titles[cursor + 4:]
        self.assertEqual(minigames[0], "General minigames")
        self.assertEqual(minigames[1:], sorted(minigames[1:], key=str.casefold))

    def test_gimmick_controls_removed_but_pinball_remains(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        self.assertNotIn("Gimmicks / interactive mechanics", [section["title"] for section in sections])
        self.assertFalse(any(field.startswith("gimmick_") for field in self.window.entries))
        pinball = next(section for section in sections if section["title"] == "Pinball")
        self.assertEqual(
            {field["field"] for field in pinball["fields"]},
            {"pinball_left", "pinball_right", "pinball_launch", "pinball_shake"},
        )

    def test_housing_controls_are_grouped_and_alphabetized(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        housing = next(section for section in sections if section["title"] == SECTION_HOUSING)
        fields = housing["fields"]
        self.assertEqual(
            {field["field"] for field in fields},
            {spec.field for spec in KEY_RULE_SPECS if spec.ui_section == SECTION_HOUSING},
        )
        self.assertEqual(
            [(field["group"], field["label"]) for field in fields],
            sorted(
                ((field["group"], field["label"]) for field in fields),
                key=lambda item: (item[0].casefold(), item[1].casefold()),
            ),
        )
        groups = {field["field"]: field["group"] for field in fields}
        self.assertEqual(groups["housing_place"], "Building and objects")
        self.assertEqual(groups["housing_ceiling"], "Camera and modifiers")
        self.assertEqual(groups["housing_floor_up"], "Navigation and menus")

        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == SECTION_HOUSING
        )
        toggle.click()
        headings = [
            label.text() for label in self.window.findChildren(QLabel)
            if label.objectName() == "binding-subheading" and label.isVisible()
        ]
        self.assertEqual(headings, ["Building and objects", "Camera and modifiers", "Navigation and menus"])
        self.assertFalse(self.window.entries["housing_mode_change"].isEnabled())
        self.window.link_checks[SECTION_HOUSING].setChecked(False)
        self.assertTrue(self.window.entries["housing_mode_change"].isEnabled())

    def test_real_confirmation_dialog_preserves_scroll(self) -> None:
        self.window.show()
        self.app.processEvents()
        scrollbar = self.window.scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum() // 2)
        original_position = scrollbar.value()
        seen = []

        def close_dialog() -> None:
            dialog = self.app.activeModalWidget()
            seen.append((dialog, scrollbar.value()))
            if isinstance(dialog, GeneratedDialog):
                filenames = [
                    label.text() for label in dialog.findChildren(QLabel)
                    if label.objectName() == "dialog-filename"
                ]
                folder = dialog.findChild(QLabel, "dialog-folder")
                seen.append((filenames, folder.text() if folder else ""))
                dialog.accept()

        QTimer.singleShot(0, close_dialog)
        self.window._generate()
        self.app.processEvents()
        self.assertEqual(len(seen), 2)
        self.assertIsInstance(seen[0][0], GeneratedDialog)
        self.assertEqual(seen[0][1], original_position)
        self.assertEqual(seen[1][0], ["inputmap.xml", "inputmap_common.xml"])
        self.assertEqual(
            seen[1][1], str(Path(self.directory.name) / "Movement_keys_rebind/files/0012/ui")
        )
        self.assertEqual(scrollbar.value(), original_position)

    def test_generation_failure_does_not_show_success_popup(self) -> None:
        self.window.inputmap_path["input"].setText("missing.xml")
        with patch.object(GeneratedDialog, "exec") as popup:
            self.window._generate()
        popup.assert_not_called()
        self.assertEqual(self.window.status_label.property("kind"), "error")

    def test_categories_without_menu_links_have_no_checkbox(self) -> None:
        self.assertNotIn("Claw machine", self.window.link_checks)
        self.assertNotIn("Fishing", self.window.link_checks)
        self.assertTrue(self.window.entries["claw_x"].isEnabled())
        self.assertTrue(self.window.entries["fishing_reel"].isEnabled())

    def test_layout_round_trip_preserves_bindings_and_links(self) -> None:
        path = str(Path(self.directory.name) / "my-layout.json")
        self.window.entries["menu_left2"].setText("v")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("b")
        self.window.entries["pinball_right"].setText("x")
        self.window.entries["cursor_toggle"].setText("alt")
        self.window.combo_entries["cursor_toggle"].setText("")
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

    def test_older_layout_adds_missing_bindings_with_a_notice(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["bindings"]["fishing_reel"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window.entries["fishing_reel"].setText("b")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertEqual(self.window.entries["fishing_reel"].text(), "space")
        self.assertIn("1 missing settings initialized", self.window.layout_status.text())

    def test_older_layout_ignores_removed_gimmick_settings_and_reports_it(self) -> None:
        path = Path(self.directory.name) / "old-layout.json"
        self.window.link_checks["General minigames"].setChecked(False)
        self.window.entries["minigame_key_a"].setText("b")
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
                self.assertFalse(self.window.link_checks["General minigames"].isChecked())
                self.assertEqual(self.window.entries["minigame_key_a"].text(), "b")
                self.assertIn("Removed gimmick settings were ignored", self.window.layout_status.text())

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


if __name__ == "__main__":
    unittest.main()
