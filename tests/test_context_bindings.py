import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QFileDialog, QFrame, QLabel, QMessageBox, QToolButton

from rebind_core import models as legacy_models
from rebind_core.engine import generate_rebind_outputs
from rebind_core.rule_catalog import (
    BINDINGS, BINDING_RULE_SPECS, DEFAULTS, UI_SECTION_HOUSING,
)
from rebind_core.types import (
    BindingSpec, InputTarget, RebindConfig, SourceFile, TagSelector, ValidationType,
)
from rebind_core.parser import get_customizable_keys
from rebind_core.patterns import INPUT_BLOCK_RE, NAME_ATTR_RE
from rebind_core.transformer import TAG_RE, _attr_value, process_text
from rebind_core.validation import validate_values
from rebind_ui.app import RebindWindow
from rebind_ui.service import UI_MINIGAME_SECTIONS, UI_SECTION_CLAW_PINBALL, RebindService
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
    def test_models_compatibility_exports(self) -> None:
        self.assertIs(legacy_models.DEFAULTS, DEFAULTS)
        self.assertIs(BINDING_RULE_SPECS, BINDINGS)
        self.assertIs(legacy_models.KEY_RULE_SPECS, BINDINGS)
        self.assertEqual(legacy_models.SECTION_HOUSING, UI_SECTION_HOUSING)
        self.assertIs(legacy_models.RuleSpec, BindingSpec)
        self.assertIs(legacy_models.RuleTarget, InputTarget)
        self.assertIs(legacy_models.RuleSelector, TagSelector)
        self.assertTrue(legacy_models.input_map(ignore=True).ignore)
        self.assertIs(legacy_models.RebindConfig, RebindConfig)
        self.assertIs(legacy_models.SourceFile, SourceFile)

    def test_rule_defaults_are_declared_on_each_spec(self) -> None:
        self.assertEqual({spec.field for spec in BINDINGS}, set(DEFAULTS))
        self.assertEqual(len(BINDINGS), len({spec.field for spec in BINDINGS}))
        self.assertEqual(
            DEFAULTS,
            {binding.field: binding.default_value for binding in BINDINGS},
        )
        for spec in BINDINGS:
            with self.subTest(field=spec.field):
                self.assertEqual(spec.default_value, DEFAULTS[spec.field])
                sources = [target.source_file for target in spec.targets]
                self.assertEqual(len(sources), len(set(sources)))
                self.assertFalse(any(target.ignore for target in spec.targets))

    def test_context_rules_match_real_keyboard_bindings(self) -> None:
        source_text = {
            source: (SOURCES / f"{source.value}.xml").read_text(encoding="utf-8")
            for source in SourceFile
        }
        for spec in BINDINGS:
            for target in spec.targets:
                for name in target.exact_input_names:
                    with self.subTest(field=spec.field, source=target.source_file, name=name):
                        body = input_block(source_text[target.source_file], name)
                        self.assertTrue(any(
                            tag.group(1) in (spec.selector.tags or (spec.selector.tag,))
                            and (
                                DEFAULTS[spec.field] == _attr_value(tag.group(0), "Key")
                                if spec.validation == ValidationType.KEY_COMBO
                                else DEFAULTS[spec.field] in (_attr_value(tag.group(0), "Key") or "").split()
                            )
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

    def test_interaction_rt_is_not_remapped(self) -> None:
        self.assertNotIn("interaction_rt", DEFAULTS)
        _, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), DEFAULTS.copy()
        )
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        self.assertEqual(input_block(common, "InteractionRT"), input_block(source, "InteractionRT"))

    def test_shared_pinball_and_bet_amount_bindings_preserve_gamepad(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "pinball_launch": "f2", "pinball_shake": "f3",
            "claw_a": "f4", "claw_x": "f5", "claw_y": "f6",
        })
        _, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        for name, key, methods in (
            ("GimmickInput_PinballLauchDownOnce", "f2", ("downonce",)),
            ("GimmickInput_PinballLauchRelease", "f2", ("release",)),
            ("GimmickInput_PinballShakeDownOnce", "f3", ("downonce",)),
            ("ClawMachineMiniGameButtonA", "f4", ("downonce", "release")),
            ("ClawMachineMiniGameButtonX", "f5", ("downonce", "release")),
            ("ClawMachineMiniGameButtonY", "f6", ("downonce", "release")),
        ):
            with self.subTest(name=name):
                result = input_block(common, name)
                for method in methods:
                    self.assertIn(f'<KeyboardMouse Key="{key}" Method="{method}"/>', result)
                self.assertEqual(
                    [tag.group(0) for tag in TAG_RE.finditer(result) if tag.group(1) == "GamePad"],
                    [tag.group(0) for tag in TAG_RE.finditer(input_block(source, name))
                     if tag.group(1) == "GamePad"],
                )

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

    def test_updated_housing_and_minigame_bindings(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "housing_undo": "alt v",
            "housing_redo": "ctrl b",
            "housing_paint_mode": "f2",
            "housing_register": "v",
            "housing_room_ceiling": "n",
            "housing_up": "f3",
            "housing_down": "f4",
            "minigame_key_x": "v",
            "card_combination_next": "b",
            "arm_wrestling_qte": "n",
        })
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        for text, name, key in (
            (inputmap, "VHousing_EditAction_Undo", "alt v"),
            (inputmap, "VHousing_EditAction_Redo", "ctrl b"),
            (inputmap, "VHousing_PaintFillModeChange", "f2"),
            (inputmap, "Key_Housing_ChangeBrushSize", "f2"),
            (inputmap, "VHousing_UpDownOnce", "f3"),
            (inputmap, "VHousing_DownDownOnce", "f4"),
            (inputmap, "Key_MiniGame_X", "v"),
            (inputmap, "Key_MiniGame_Press_X", "v"),
            (inputmap, "Key_MiniGame_Release_X", "v"),
            (common, "VHousing_PaintFillModeChange_UI", "f2"),
            (common, "HousingRegisterObject", "v"),
            (common, "VHousing_RoomCeiling_UI", "n"),
            (common, "CardCombinationPress3", "b"),
            (common, "ArmWrestling_QTEPadADown", "n"),
        ):
            with self.subTest(name=name):
                self.assertIn(f'Key="{key}"', input_block(text, name))
        self.assertIn('Key="e"', input_block(inputmap, "VHousing_FillPath_DownOnce"))
        self.assertIn('Key="lshift mouseL"', input_block(common, "VHousing_FillPath_UI"))
        self.assertIn('Key="buttonLB buttonA"', input_block(common, "VHousing_FillPath_UI"))
        self.assertIn('Key="ctrl"', input_block(inputmap, "VHousing_CtrlPressed"))
        self.assertIn('Key="x"', input_block(common, "MiniGameOpenLeaderboard"))

    def test_housing_combo_validation(self) -> None:
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        values = DEFAULTS.copy()
        self.assertTrue(validate_values(values, keys)[0])
        for combo in ("ctrl", "ctrl ctrl", "ctrl notakey", "w z"):
            with self.subTest(combo=combo):
                values["housing_undo"] = combo
                self.assertFalse(validate_values(values, keys)[0])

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

    def test_barber_menu_links_and_independent_dye_controls(self) -> None:
        self.window.entries["slot1"].setText("v")
        self.window.entries["slot2"].setText("b")
        check = self.window.link_checks["Barber"]
        self.assertTrue(check.isChecked())
        self.assertEqual(self.window.entries["barber_previous_option"].text(), "v")
        self.assertEqual(self.window.entries["barber_next_option"].text(), "b")
        self.assertEqual(self.window.entries["barber_equipment_condition"].text(), "b")
        self.assertFalse(self.window.entries["barber_previous_option"].isEnabled())
        self.assertTrue(self.window.entries["barber_focus"].isEnabled())
        self.assertTrue(self.window.entries["barber_rollback"].isEnabled())
        linked_result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(linked_result["ok"], linked_result.get("error"))
        linked_common = Path(linked_result["files"][1]).read_text(encoding="utf-8")
        for name, key in (
            ("DyeChangePreOption", "v"),
            ("DyeChangeNextOption", "b"),
            ("DyeViewEquipmentConditionSetRB", "b"),
        ):
            with self.subTest(linked=name):
                self.assertIn(f'Key="{key}"', input_block(linked_common, name))

        check.setChecked(False)
        self.window.entries["barber_previous_option"].setText("f2")
        self.window.entries["barber_action_x"].setText("f3")
        self.window.entries["barber_focus"].setText("f4")
        self.window.entries["barber_rollback"].setText("f5")
        self.window.entries["barber_rotation"].setText("alt")
        for field, key in (
            ("barber_guide_left", "f6"), ("barber_guide_right", "f7"),
            ("barber_confirm", "enter"), ("barber_action_y", "f8"),
            ("barber_equipment_focus", "f9"), ("barber_equipment_condition", "f10"),
            ("barber_next_option", "f11"), ("barber_cancel", "tab"),
        ):
            self.window.entries[field].setText(key)
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result.get("error"))
        common = Path(result["files"][1]).read_text(encoding="utf-8")
        for name, key in (
            ("DyeChangePreOption", "f2"),
            ("DyeViewInteractionX", "f3"),
            ("BarberToggleShowOnlyFocusCustomizing", "f4"),
            ("DyeViewRollBack", "f5"),
            ("DyeEnableCharacterRotation", "alt"),
            ("DyeViewSelectKeyGuideDpadLeft", "f6"),
            ("DyeViewSelectKeyGuideDpadRight", "f7"),
            ("DyeViewConfirm", "enter"),
            ("DyeViewInteractionY", "f8"),
            ("DyeViewEquipmentFocusToggleRS", "f9"),
            ("DyeViewEquipmentConditionSetRB", "f10"),
            ("DyeChangeNextOption", "f11"),
            ("DyeViewCancel", "tab"),
        ):
            with self.subTest(name=name):
                block = input_block(common, name)
                self.assertIn(f'<KeyboardMouse Key="{key}" Method="downonce"/>', block)
                self.assertIn(f'<KeyboardMouse Key="{key}" Method="release"/>', block)
        self.assertIn('Key="buttonLT"', input_block(common, "DyeChangePreOption"))
        self.assertIn('Key="mouseX1"', input_block(common, "DyeViewMouseCancel"))
        self.assertIn('Key="mouseWheel"', input_block(common, "DyeMouseDragCameraDistance"))
        self.assertIn('Key="mouseMove"', input_block(common, "DyeViewRightStick"))
        self.assertIn('Key="a"', input_block(common, "DyeChangePrevCharacter"))

        check.setChecked(True)
        self.assertEqual(self.window.entries["barber_previous_option"].text(), "v")
        self.assertEqual(self.window.entries["barber_focus"].text(), "f4")
        self.assertEqual(self.window.entries["barber_rollback"].text(), "f5")

    def test_context_sections_expand_and_collapse(self) -> None:
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_CLAW_PINBALL
        )
        check = self.window.link_checks["Pinball"]
        self.assertFalse(check.isVisible())
        toggle.click()
        self.assertTrue(check.isVisible())
        toggle.click()
        self.assertFalse(check.isVisible())

    def test_minigame_group_controls_preserve_other_sections_and_bindings(self) -> None:
        self.window.show()
        self.app.processEvents()
        context = {
            button.text(): button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle"
        }
        context[UI_SECTION_HOUSING].setChecked(True)
        context["Fishing"].setChecked(True)
        bindings = self.window._binding_values()
        links = {title: check.isChecked() for title, check in self.window.link_checks.items()}
        for expanded, button in (
            (True, self.window.expand_minigames_button),
            (False, self.window.collapse_minigames_button),
        ):
            button.click()
            self.app.processEvents()
            for title in UI_MINIGAME_SECTIONS:
                self.assertEqual(context[title].isChecked(), expanded)
                self.assertEqual(
                    context[title].arrowType(),
                    Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow,
                )
            self.assertTrue(context[UI_SECTION_HOUSING].isChecked())
            self.assertFalse(context["Trader"].isChecked())
            self.assertEqual(self.window._binding_values(), bindings)
            self.assertEqual(
                {title: check.isChecked() for title, check in self.window.link_checks.items()}, links
            )

    def test_navigation_dots_jump_to_each_section_without_expanding(self) -> None:
        self.window.show()
        for _ in range(5):
            self.app.processEvents()
        expected = [
            "Movement keys", "Menu", "Barber", UI_SECTION_HOUSING, "Trader",
            "General minigames", "Card minigames", UI_SECTION_CLAW_PINBALL,
            "Arm wrestling", "Rock paper scissors", "Fishing", "Milking cow",
        ]
        self.assertEqual([button.toolTip() for button, _target in self.window.navigation_items], expected)
        dividers = self.window.navigation.findChildren(QFrame, "section-navigation-divider")
        self.assertEqual(len(dividers), 2)
        buttons = dict((button.toolTip(), button) for button, _target in self.window.navigation_items)
        for divider, before, after in zip(
            dividers, ("Menu", "Trader"), ("Barber", "General minigames")
        ):
            self.assertGreater(divider.y(), buttons[before].geometry().bottom())
            self.assertLess(divider.geometry().bottom(), buttons[after].y())
        navigation = self.window.navigation
        self.assertGreaterEqual(navigation.x(), self.window.scroll.geometry().right())
        first = self.window.navigation_items[0][0]
        last = self.window.navigation_items[-1][0]
        ladder_center = (
            first.mapTo(navigation.viewport(), QPoint()).y()
            + last.mapTo(navigation.viewport(), QPoint()).y() + last.height()
        ) / 2
        self.assertAlmostEqual(ladder_center, navigation.viewport().height() / 2, delta=1)
        viewport = self.window.scroll.viewport()
        for button, target in self.window.navigation_items:
            with self.subTest(section=button.toolTip()):
                self.assertEqual(button.accessibleName(), button.toolTip())
                button.click()
                self.app.processEvents()
                self.assertTrue(button.isChecked())
                self.assertGreaterEqual(target.mapTo(viewport, QPoint()).y(), 0)
                self.assertLess(target.mapTo(viewport, QPoint()).y(), viewport.height())
                if isinstance(target, QToolButton):
                    self.assertFalse(target.isChecked())

    def test_navigation_follows_main_scroll_and_scrolls_independently(self) -> None:
        self.window.resize(510, 480)
        self.window.show()
        for _ in range(5):
            self.app.processEvents()
        navigation = self.window.navigation
        main_scrollbar = self.window.scroll.verticalScrollBar()
        navigation_scrollbar = navigation.verticalScrollBar()
        main_position = main_scrollbar.value()
        navigation_scrollbar.setValue(navigation_scrollbar.maximum())
        self.assertEqual(main_scrollbar.value(), main_position)

        housing_button, housing = next(
            item for item in self.window.navigation_items if item[0].toolTip() == UI_SECTION_HOUSING
        )
        self.assertIsInstance(housing, QToolButton)
        housing.click()
        self.app.processEvents()
        main_scrollbar.setValue(housing.mapTo(self.window.page, QPoint()).y() + 40)
        self.assertTrue(housing_button.isChecked())
        self.assertGreaterEqual(housing_button.mapTo(navigation.viewport(), QPoint()).y(), 0)
        navigation_position = navigation.mapTo(self.window, QPoint())
        main_scrollbar.setValue(main_scrollbar.maximum())
        self.assertTrue(self.window.navigation_items[-1][0].isChecked())
        last_button = self.window.navigation_items[-1][0]
        self.assertLess(
            last_button.mapTo(navigation.viewport(), QPoint()).y(), navigation.viewport().height()
        )
        self.assertEqual(navigation.mapTo(self.window, QPoint()), navigation_position)
        fishing_button, fishing = next(
            item for item in self.window.navigation_items if item[0].toolTip() == "Fishing"
        )
        self.assertIsInstance(fishing, QToolButton)
        navigation.ensureWidgetVisible(fishing_button)
        QTest.mouseClick(fishing_button, Qt.MouseButton.LeftButton)
        self.assertTrue(fishing_button.isChecked())
        self.assertTrue(housing.isChecked())
        self.assertFalse(fishing.isChecked())
        self.assertGreaterEqual(fishing.mapTo(self.window.scroll.viewport(), QPoint()).y(), 0)
        first_button, _target = self.window.navigation_items[0]
        navigation.ensureWidgetVisible(first_button)
        first_button.setFocus()
        QTest.keyClick(first_button, Qt.Key.Key_Space)
        self.assertTrue(first_button.isChecked())

    def test_navigation_hover_label_is_immediate_and_aligned_with_dot(self) -> None:
        self.window.show()
        self.app.processEvents()
        button = self.window.navigation_items[4][0]
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        QTest.mouseMove(button, button.rect().center())
        label = self.window.navigation_label
        self.assertTrue(label.isVisible())
        self.assertEqual(label.text(), button.toolTip())
        dot_center = button.mapTo(self.window, QPoint(0, button.height() // 2))
        self.assertAlmostEqual(label.y() + label.height() / 2, dot_center.y(), delta=1)
        self.assertLess(label.geometry().right(), dot_center.x())
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.assertFalse(label.isVisible())

    def test_general_minigames_dot_shows_group_controls(self) -> None:
        self.window.show()
        self.app.processEvents()
        self.window.expand_minigames_button.click()
        self.app.processEvents()
        button, target = next(
            item for item in self.window.navigation_items if item[0].toolTip() == "General minigames"
        )
        button.click()
        self.app.processEvents()
        viewport = self.window.scroll.viewport()
        self.assertEqual(self.window.minigames_header.mapTo(viewport, QPoint()).y(), 16)
        for control in (self.window.expand_minigames_button, self.window.collapse_minigames_button):
            self.assertGreaterEqual(control.mapTo(viewport, QPoint()).y(), 0)
            self.assertLess(control.mapTo(viewport, QPoint()).y() + control.height(), viewport.height())
        self.assertTrue(button.isChecked())
        self.assertTrue(target.isChecked())

    def test_toggling_category_keeps_header_stable_during_layout(self) -> None:
        self.window.show()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_HOUSING
        )
        for width, height in ((760, 900), (460, 480)):
            self.window.resize(width, height)
            self.app.processEvents()
            self.window.scroll.ensureWidgetVisible(toggle, 0, 100)
            self.app.processEvents()
            scrollbar = self.window.scroll.verticalScrollBar()
            original_scroll = scrollbar.value()
            original_y = toggle.mapTo(self.window.scroll.viewport(), QPoint()).y()
            for expanded in (True, False):
                with self.subTest(width=width, expanded=expanded):
                    toggle.click()
                    for _ in range(5):
                        self.app.processEvents()
                        self.assertEqual(scrollbar.value(), original_scroll)
                        self.assertEqual(toggle.mapTo(self.window.scroll.viewport(), QPoint()).y(), original_y)

    def test_fishing_toggle_keeps_previous_header_stable_immediately(self) -> None:
        self.window.show()
        buttons = {
            button.text(): button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle"
        }
        fishing = buttons["Fishing"]
        previous = buttons[UI_SECTION_CLAW_PINBALL]
        viewport = self.window.scroll.viewport()
        for width, height in ((760, 900), (460, 480)):
            self.window.resize(width, height)
            for _ in range(5):
                self.app.processEvents()
            self.window.scroll.ensureWidgetVisible(fishing, 0, 100)
            self.app.processEvents()
            original = [
                (button.mapTo(viewport, QPoint()).y(), button.height())
                for button in (previous, fishing)
            ]
            original_scroll = self.window.scroll.verticalScrollBar().value()
            for expanded in (True, False):
                with self.subTest(width=width, expanded=expanded):
                    QTest.mouseClick(fishing, Qt.MouseButton.LeftButton)
                    for _ in range(6):
                        self.assertEqual(self.window.scroll.verticalScrollBar().value(), original_scroll)
                        self.assertEqual(
                            [(button.mapTo(viewport, QPoint()).y(), button.height())
                             for button in (previous, fishing)],
                            original,
                        )
                        self.app.processEvents()

    def test_clickable_bars_signal_interaction(self) -> None:
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_CLAW_PINBALL
        )
        self.window.scroll.ensureWidgetVisible(toggle)
        self.app.processEvents()
        self.assertEqual(toggle.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        background = toggle.grab().toImage().pixelColor(toggle.width() - 5, toggle.height() // 2)
        QTest.mouseMove(toggle, QPoint(toggle.width() - 5, toggle.height() // 2))
        self.app.processEvents()
        hovered = toggle.grab().toImage().pixelColor(toggle.width() - 5, toggle.height() // 2)
        self.assertGreater(hovered.lightness(), background.lightness())
        QTest.mouseClick(toggle, Qt.MouseButton.LeftButton, pos=QPoint(toggle.width() - 5, toggle.height() // 2))
        self.assertTrue(toggle.isChecked())

        entry = self.window.entries["pinball_left"]
        row = entry.parentWidget()
        self.window.scroll.ensureWidgetVisible(row)
        self.app.processEvents()
        self.assertFalse(entry.isEnabled())
        self.assertNotEqual(row.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        disabled_color = row.grab().toImage().pixelColor(5, row.height() // 2)
        QTest.mouseMove(row, QPoint(5, row.height() // 2))
        self.app.processEvents()
        self.assertEqual(row.grab().toImage().pixelColor(5, row.height() // 2), disabled_color)
        self.window.link_checks["Pinball"].setChecked(False)
        self.assertEqual(row.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        background = row.grab().toImage().pixelColor(5, row.height() // 2)
        QTest.mouseMove(row, QPoint(5, row.height() // 2))
        self.app.processEvents()
        hovered = row.grab().toImage().pixelColor(5, row.height() // 2)
        self.assertGreater(hovered.lightness(), background.lightness())
        label = row.findChild(QLabel, "binding-name")
        self.assertEqual(label.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(label)
        self.app.processEvents()
        self.assertGreater(
            row.grab().toImage().pixelColor(5, row.height() // 2).lightness(),
            background.lightness(),
        )
        QTest.mouseClick(label, Qt.MouseButton.LeftButton)
        self.assertIs(self.window._active_entry, entry)
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.IBeamCursor)
        self.window.entries["menu_left2"].setText("v")
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.IBeamCursor)
        self.window._finish_edit()
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        self.window.link_checks["Pinball"].setChecked(True)
        self.assertNotEqual(row.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        self.assertEqual(self.window.keys_toggle.cursor().shape(), Qt.CursorShape.PointingHandCursor)

    def test_context_and_minigame_section_order(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        titles = [section["title"] for section in sections]
        axiom = titles.index("Axiom Force")
        self.assertEqual(titles[axiom - 1], "Enter game")
        self.assertNotIn("Interaction", titles)
        cursor = titles.index("Cursor")
        self.assertEqual(titles[cursor + 1:cursor + 4], ["Barber", "Housing", "Trader"])
        minigames = titles[cursor + 4:]
        self.assertEqual(minigames, [
            "General minigames", "Card minigames", UI_SECTION_CLAW_PINBALL,
            "Arm wrestling", "Rock paper scissors", "Fishing", "Milking cow",
        ])

    def test_combination_actions_are_nested_with_independent_links(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        self.assertNotIn("Minigame combinations", [section["title"] for section in sections])
        general = next(section for section in sections if section["title"] == "General minigames")
        self.assertEqual(
            [field["field"] for field in general["fields"] if field["group"] == "Combination actions"],
            ["minigame_combination1", "minigame_combination2",
             "minigame_combination_a", "minigame_combination_b"],
        )
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == "General minigames"
        )
        toggle.click()
        self.assertTrue(self.window.link_checks["Minigame combinations"].isVisible())
        self.assertTrue(any(
            label.text() == "Combination actions" and label.isVisible()
            for label in self.window.findChildren(QLabel, "binding-subheading")
        ))
        self.window.link_checks["Minigame combinations"].setChecked(False)
        self.window.entries["minigame_combination1"].setText("b")
        self.window.entries["menu_left2"].setText("v")
        self.assertEqual(self.window.entries["minigame_combination1"].text(), "b")
        self.assertTrue(self.window.link_checks["General minigames"].isChecked())
        self.assertFalse(self.window.entries["minigame_a"].isEnabled())
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result.get("error"))
        common = Path(result["files"][1]).read_text(encoding="utf-8")
        self.assertIn('Key="b"', input_block(common, "MiniGameCombinationPress1"))
        self.assertIn('Key="v"', input_block(common, "MiniGameGuidePrevPage"))

    def test_combination_link_setting_survives_layout_round_trip(self) -> None:
        path = str(Path(self.directory.name) / "layout.json")
        self.window.link_checks["Minigame combinations"].setChecked(False)
        self.window.entries["minigame_combination1"].setText("b")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(path, "")):
            self.window._save_layout()
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.assertFalse(data["linked_categories"]["Minigame combinations"])
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(path, "")):
            self.window._load_layout()
        self.assertTrue(self.window.link_checks["General minigames"].isChecked())
        self.assertFalse(self.window.link_checks["Minigame combinations"].isChecked())
        self.assertEqual(self.window.entries["minigame_combination1"].text(), "b")
        self.assertTrue(self.window.entries["minigame_combination1"].isEnabled())
        self.window.link_checks["General minigames"].setChecked(False)
        self.window.link_checks["Minigame combinations"].setChecked(True)
        self.window.entries["minigame_a"].setText("b")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(path, "")):
            self.window._save_layout()
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(path, "")):
            self.window._load_layout()
        self.assertFalse(self.window.link_checks["General minigames"].isChecked())
        self.assertTrue(self.window.link_checks["Minigame combinations"].isChecked())
        self.assertEqual(self.window.entries["minigame_a"].text(), "b")
        self.assertEqual(self.window.entries["minigame_combination_a"].text(), "e")
        self.assertFalse(self.window.entries["minigame_combination_a"].isEnabled())

    def test_minigame_labels_do_not_include_default_keys(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        minigames = [section for section in sections if section["title"] in UI_MINIGAME_SECTIONS]
        fields = {field["field"]: field for section in minigames for field in section["fields"]}
        self.assertEqual(fields["card_a"]["label"], "Card action 1")
        self.assertEqual(fields["card_y2"]["label"], "Card action 3 - alternative")
        self.assertEqual(fields["rock_paper_b"]["label"], "Cancel / close")
        for field in fields.values():
            self.assertNotIn("controller", field["label"].casefold())
            self.assertNotIn("(default ", field["label"].casefold())
        self.assertEqual(fields["claw_x"]["label"], "Bet amount 2")
        self.window.entries["slot2"].setText("v")
        self.assertEqual(self.window.entries["card_a"].text(), "v")
        label = self.window.entries["card_a"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(label.text(), "Card action 1")

    def test_minigame_end_actions_are_last_and_other_actions_renumbered(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        minigames = [section for section in sections if section["title"] in UI_MINIGAME_SECTIONS]
        for section in minigames:
            groups: dict[str, list[dict[str, str]]] = {}
            for field in section["fields"]:
                groups.setdefault(field["group"], []).append(field)
                if field["default"] == "escape" and section["title"] != "General minigames":
                    self.assertEqual(field["label"], "Cancel / close", field["field"])
            for fields in groups.values():
                ends = [index for index, field in enumerate(fields) if field["default"] == "escape"]
                if ends:
                    self.assertEqual(ends, list(range(ends[0], len(fields))))
        general = next(section for section in minigames if section["title"] == "General minigames")
        main_fields = [field for field in general["fields"] if not field["group"]]
        self.assertEqual(
            [field["field"] for field in main_fields[-2:]],
            ["minigame_b", "minigame_guide_close"],
        )
        self.assertEqual(main_fields[-1]["label"], "Close guide or leaderboard")
        self.assertEqual(general["fields"][len(main_fields)]["group"], "Combination actions")
        rock = next(section for section in minigames if section["title"] == "Rock paper scissors")
        self.assertEqual([field["label"] for field in rock["fields"]], [
            "Action 1", "Action 2", "Action 3", "Cancel / close",
        ])
        card = next(section for section in minigames if section["title"] == "Card minigames")
        self.assertEqual([field["label"] for field in card["fields"] if field["field"].startswith("card_")][-6:], [
            "Card action 1", "Card action 2", "Card action 3",
            "Card action 3 - alternative", "Card action 4", "Cancel / close",
        ])
        fishing = next(section for section in minigames if section["title"] == "Fishing")
        self.assertEqual([field["label"] for field in fishing["fields"]], ["Reel", "Cancel / close"])

    def test_claw_and_pinball_controls_are_grouped(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        self.assertNotIn("Gimmicks / interactive mechanics", [section["title"] for section in sections])
        self.assertFalse(any(field.startswith("gimmick_") for field in self.window.entries))
        section = next(section for section in sections if section["title"] == UI_SECTION_CLAW_PINBALL)
        self.assertEqual(
            [(field["field"], field["label"], field["group"]) for field in section["fields"]],
            [
                ("pinball_left", "Left flipper", "Pinball"),
                ("pinball_right", "Right flipper", "Pinball"),
                ("pinball_launch", "Launch", "Common"),
                ("pinball_shake", "Shake", "Common"),
                ("claw_a", "Bet amount 1", "Claw machine"),
                ("claw_x", "Bet amount 2", "Claw machine"),
                ("claw_y", "Bet amount 3", "Claw machine"),
            ],
        )
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_CLAW_PINBALL
        )
        toggle.click()
        headings = [
            label for label in self.window.findChildren(QLabel, "binding-subheading")
            if label.isVisible()
        ]
        self.assertEqual([label.text() for label in headings], ["Pinball", "Common", "Claw machine"])
        check = self.window.link_checks["Pinball"]
        self.assertTrue(check.isVisible())
        self.assertEqual(check.parentWidget().findChildren(QCheckBox), [check])
        layout = check.parentWidget().layout()
        self.assertGreater(layout.indexOf(check), layout.indexOf(headings[0]))
        self.assertLess(layout.indexOf(check), layout.indexOf(self.window.entries["pinball_left"].parentWidget()))
        self.assertTrue(self.window.entries["pinball_launch"].isEnabled())
        self.assertTrue(self.window.entries["pinball_shake"].isEnabled())
        self.assertFalse(self.window.entries["pinball_left"].isEnabled())

    def test_housing_controls_are_grouped_by_task(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        housing = next(section for section in sections if section["title"] == UI_SECTION_HOUSING)
        fields = housing["fields"]
        self.assertEqual(
            {field["field"] for field in fields},
            {spec.field for spec in BINDINGS if spec.ui_section == UI_SECTION_HOUSING},
        )
        self.assertEqual(len(fields), len({field["field"] for field in fields}))
        groups = {field["field"]: field["group"] for field in fields}
        for field in ("housing_place", "housing_cancel", "housing_mouse_close",
                      "housing_undo", "housing_redo", "housing_revert"):
            self.assertEqual(groups[field], "Confirm, cancel and history")
        for field in ("housing_delete", "housing_delete_key", "housing_rotate_left",
                      "housing_rotate_right", "housing_ctrl"):
            self.assertEqual(groups[field], "Objects and placement")
        for field in ("housing_demolition", "housing_group_demolition_modifier",
                      "housing_paint_mode"):
            self.assertEqual(groups[field], "Building and demolition")
        for previous, following in (
            ("housing_cancel", "housing_mouse_close"),
            ("housing_undo", "housing_redo"),
            ("housing_rotate_left", "housing_rotate_right"),
            ("housing_category_previous", "housing_category_next"),
            ("housing_info_previous", "housing_info_next"),
            ("housing_floor_up", "housing_floor_down"),
        ):
            order = [field["field"] for field in fields]
            self.assertEqual(order.index(following), order.index(previous) + 1)

        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_HOUSING
        )
        toggle.click()
        headings = [
            label.text() for label in self.window.findChildren(QLabel)
            if label.objectName() == "binding-subheading" and label.isVisible()
        ]
        self.assertEqual(headings, [
            "Confirm, cancel and history", "Objects and placement", "Building and demolition",
            "Navigation and menus", "Camera, floors and modifiers",
        ])
        self.assertFalse(self.window.entries["housing_delete"].isEnabled())
        self.window.link_checks[UI_SECTION_HOUSING].setChecked(False)
        self.assertTrue(self.window.entries["housing_delete"].isEnabled())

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


if __name__ == "__main__":
    unittest.main()
