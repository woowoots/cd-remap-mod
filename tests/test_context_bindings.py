import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QFileDialog, QFrame, QLabel, QMessageBox, QStyle, QStyleOptionFrame, QToolButton

from rebind_core import models as legacy_models
from rebind_core.engine import generate_rebind_outputs
from rebind_core.rule_catalog import (
    BINDINGS, BINDING_RULE_SPECS, DEFAULTS, UI_SECTION_HOUSING,
    UI_SECTION_PHOTO_MODE, UI_SECTION_REMOTE_CONTROL,
)
from rebind_core.types import (
    BindingSpec, InputTarget, RebindConfig, SourceFile, TagSelector, ValidationType,
)
from rebind_core.parser import get_customizable_keys
from rebind_core.patterns import INPUT_BLOCK_RE, NAME_ATTR_RE
from rebind_core.transformer import TAG_RE, _attr_value, process_text
from rebind_core.validation import validate_values
from rebind_ui.app import RebindWindow
from rebind_ui.service import (
    MINIGAME_UI_SUBGROUPS, UI_CONTEXT_SECTIONS, UI_SECTION_MINIGAMES, RebindService,
)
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
                        tags = [
                            tag for tag in TAG_RE.finditer(body)
                            if tag.group(1) in (spec.selector.tags or (spec.selector.tag,))
                        ]
                        if spec.validation == ValidationType.KEY_COMBO:
                            if spec.selector.token_values:
                                source_tokens = {
                                    token
                                    for tag in tags
                                    for token in (_attr_value(tag.group(0), "Key") or "").split()
                                }
                                self.assertTrue(set(spec.selector.values).issubset(source_tokens))
                            else:
                                self.assertTrue(any(
                                    _attr_value(tag.group(0), "Key") in spec.selector.values
                                    for tag in tags
                                ))
                        else:
                            self.assertTrue(any(
                                DEFAULTS[spec.field] in (_attr_value(tag.group(0), "Key") or "").split()
                                for tag in tags
                            ))

    def test_context_overrides_menu_rules_without_changing_movement_or_gamepad(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "up": "i", "menu_left": "b", "menu_right": "n",
            "slot1": "v", "slot2": "x", "menu_left2": "m",
            "housing_rotate_left": "b", "housing_rotate_right": "n",
            "ui_details": "f2", "milking_left": "m", "pinball_left": "m",
        })
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        self.assertIn('Key="i"', input_block(inputmap, "MoveUp"))
        self.assertIn('Key="b"', input_block(inputmap, "VHousing_Rotate_Left_Released"))
        self.assertIn('Key="f2"', input_block(common, "UiCommonX2"))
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
            "pinball_launch": "f2", "claw_shake": "f3",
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
        values["housing_place"] = values["up"]
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(values, keys)
        self.assertFalse(valid)
        self.assertIn("movement", message)

    def test_shared_launch_must_differ_from_pinball_and_claw_controls(self) -> None:
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        for field in (
            "pinball_left", "pinball_left_key2", "pinball_right", "pinball_right_key2",
            "claw_shake", "claw_a", "claw_x", "claw_y",
        ):
            with self.subTest(field=field):
                values = DEFAULTS.copy()
                values["pinball_launch"] = values[field]
                valid, message = validate_values(values, keys)
                self.assertFalse(valid)
                self.assertIn("Launch", message)
                self.assertIn(values[field], message)
        values = DEFAULTS.copy()
        values.update({
            "pinball_left": "", "pinball_right": "", "pinball_launch": "z",
            "claw_shake": "mouseL",
        })
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)

    def test_alternatives_allow_one_blank_but_require_a_complete_binding(self) -> None:
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        for first, second, group in (
            ("pinball_left", "pinball_left_key2", "Left flipper"),
            ("pinball_right", "pinball_right_key2", "Right flipper"),
            ("cursor_toggle", "cursor_toggle_key2", "Cursor visibility"),
            ("remote_precision", "remote_precision_key2", "Precision control"),
        ):
            for disabled in (first, second):
                with self.subTest(disabled=disabled):
                    values = DEFAULTS.copy()
                    values[disabled] = " "
                    valid, message = validate_values(values, keys)
                    self.assertTrue(valid, message)
            values = DEFAULTS.copy()
            values.update({first: "", second: " "})
            valid, message = validate_values(values, keys)
            self.assertFalse(valid)
            self.assertIn(group, message)
            self.assertIn("at least one", message)

        for field, value in (
            ("cursor_toggle", "ctrl"),
            ("pinball_left_key2", "notakey"),
            ("pinball_launch", ""),
            ("housing_undo", ""),
        ):
            with self.subTest(field=field, value=value):
                values = DEFAULTS.copy()
                values[field] = value
                self.assertFalse(validate_values(values, keys)[0])

    def test_flipper_alternatives_remap_or_remove_existing_inputs(self) -> None:
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        for left, left2, right, right2 in (
            ("z", "mouseL", "/", "mouseR"),
            ("mouseR", "f2", "f3", "mouseL"),
            ("mouseL", "z", "mouseR", "/"),
            ("", "mouseL", "/", ""),
            ("z", "", "", "mouseR"),
        ):
            with self.subTest(left=left, left2=left2, right=right, right2=right2):
                values = DEFAULTS.copy()
                values.update({
                    "pinball_left": left, "pinball_left_key2": left2,
                    "pinball_right": right, "pinball_right_key2": right2,
                })
                common = process_text(source, RebindConfig(values), SourceFile.INPUTMAP_COMMON)
                for side, expected in (("Left", (left2, left)), ("Right", (right2, right))):
                    for suffix, method in (("DownOnce", "downonce"), ("Release", "release")):
                        name = f"GimmickInput_Pinball{side}{suffix}"
                        result = input_block(common, name)
                        keyboard_tags = [
                            tag.group(0) for tag in TAG_RE.finditer(result)
                            if tag.group(1) == "KeyboardMouse"
                        ]
                        self.assertEqual(
                            [(_attr_value(tag, "Key"), _attr_value(tag, "Method"))
                             for tag in keyboard_tags],
                            [(key, method) for key in expected if key],
                        )
                        self.assertEqual(
                            [tag.group(0) for tag in TAG_RE.finditer(result)
                             if tag.group(1) == "GamePad"],
                            [tag.group(0) for tag in TAG_RE.finditer(input_block(source, name))
                             if tag.group(1) == "GamePad"],
                        )
                for name in (
                    "GimmickInput_PinballLauchDownOnce", "GimmickInput_PinballLauchRelease",
                    "GimmickInput_PinballShakeDownOnce", "ClawMachineMiniGameButtonA",
                    "ClawMachineMiniGameButtonX", "ClawMachineMiniGameButtonY",
                ):
                    self.assertEqual(input_block(common, name), input_block(source, name))

    def test_cursor_alternatives_can_be_disabled_individually(self) -> None:
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        original = input_block(source, "MouseCursorToggle")
        for disabled, removed, retained in (
            ("cursor_toggle", "ctrl shift", "rctrl"),
            ("cursor_toggle_key2", "rctrl", "ctrl shift"),
        ):
            with self.subTest(disabled=disabled):
                values = DEFAULTS.copy()
                values[disabled] = ""
                common = process_text(source, RebindConfig(values), SourceFile.INPUTMAP_COMMON)
                self.assertEqual(
                    input_block(common, "MouseCursorToggle"),
                    original.replace(f'<KeyboardMouse Key="{removed}" Method="downonce"/>', ""),
                )
                self.assertIn(f'Key="{retained}"', input_block(common, "MouseCursorToggle"))

    def test_editable_minigame_bindings_can_share_movement_keys(self) -> None:
        sections = RebindService(str(ROOT)).get_initial_state()["sections"]
        minigames = next(section for section in sections if section["title"] == UI_SECTION_MINIGAMES)
        fields = {field["field"] for field in minigames["fields"] if not field["reference_to"]}
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        for field in fields:
            for movement in ("up", "down", "left", "right"):
                with self.subTest(field=field, movement=movement):
                    values = DEFAULTS.copy()
                    values[field] = values[movement]
                    valid, message = validate_values(values, keys)
                    self.assertTrue(valid, message)

        values = DEFAULTS.copy()
        values["up"] = "i"
        values.update({field: "i" for field in fields})
        values["pinball_launch"] = "b"
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        sources = {
            source: (SOURCES / f"{source.value}.xml").read_text(encoding="utf-8")
            for source in SourceFile
        }
        for spec in BINDINGS:
            if spec.field not in fields:
                continue
            for target in spec.targets:
                text = inputmap if target.source_file == SourceFile.INPUTMAP else common
                for name in target.exact_input_names:
                    with self.subTest(field=spec.field, input=name):
                        result = input_block(text, name)
                        self.assertIn(f'Key="{values[spec.field]}"', result)
                        self.assertEqual(
                            [tag.group(0) for tag in TAG_RE.finditer(result)
                             if tag.group(1) == "GamePad"],
                            [tag.group(0) for tag in TAG_RE.finditer(input_block(sources[target.source_file], name))
                             if tag.group(1) == "GamePad"],
                        )
        self.assertIn('Key="i"', input_block(inputmap, "MoveUp"))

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

    def test_photo_mode_controls_and_camera_exclusions(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "up": "i",
            "photo_precision_move": "f2",
            "photo_hide_ui": "f3",
            "slot5": "f3",
            "photo_toggle_options": "f4",
            "slot3": "f5",
            "photo_capture": "f5",
            "photo_fov_up": "f6",
            "photo_fov_down": "f7",
            "photo_previous_option": "f8",
            "photo_next_option": "f9",
        })
        _, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        for name, key in (
            ("PhotoModeCameraPrecisionMove", "f2"),
            ("PhotoModeHideAll", "f3"),
            ("PhotoModeShowHideOption", "f4"),
            ("PhotoModeCapture", "f5"),
            ("PhotoModeCameraFovUp", "f6"),
            ("PhotoModeCameraFovDown", "f7"),
            ("PhotoModeSelectPrev", "f8"),
            ("PhotoModeSelectNext", "f9"),
        ):
            with self.subTest(name=name):
                self.assertIn(f'Key="{key}"', input_block(common, name))
        self.assertIn('Key="i"', input_block(common, "PhotoModeCameraMove"))
        for name in (
            "PhotoModeHide", "PhotoModeSelect", "PhotoModeMouseClose",
            "PhotoModeCameraRotate",
        ):
            with self.subTest(unchanged=name):
                self.assertEqual(
                    input_block(common, name),
                    input_block(
                        (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8"), name
                    ),
                )

    def test_remote_controls_change_target_inputs_and_preserve_mouse_delta(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "remote_precision": "alt",
            "remote_precision_key2": "mouseX2",
            "remote_pull": "f2",
            "remote_push": "f3",
            "remote_rotation_x": "alt mouseM",
            "remote_rotation_y": "f4",
        })
        available = get_customizable_keys(
            (SOURCES / "inputmap.xml").read_text(encoding="utf-8")
        )
        self.assertTrue(validate_values(values, available)[0])
        inputmap, _ = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        precision = input_block(inputmap, "RemoteCatch_ControlPosition_Precision")
        self.assertIn('Name="OverrideKey1" Key="alt"', precision)
        self.assertIn('Name="OverrideKey2" Key="mouseX2"', precision)
        self.assertIn('Key="f2"', input_block(inputmap, "RemoteCatch_ControlPosition_Pull"))
        self.assertIn('Key="f3"', input_block(inputmap, "RemoteCatch_ControlPosition_Push"))
        rotation = input_block(inputmap, "RemoteCatch_ControlRotation_UI")
        self.assertIn('Key="alt mouseM"', rotation)
        self.assertIn('Key="f4"', rotation)
        self.assertIn('Key="mouseDelta"', input_block(inputmap, "RemoteCatch_ControlPosition"))
        aim = input_block(inputmap, "Key_Climb_Aim")
        self.assertIn('Name="OverrideKey1" Key="ctrl"', aim)
        self.assertIn('Name="OverrideKey2" Key="mouseX1"', aim)

    def test_remote_precision_alternatives_can_be_removed_individually(self) -> None:
        source = (SOURCES / "inputmap.xml").read_text(encoding="utf-8")
        for field, removed, retained in (
            ("remote_precision", "OverrideKey1", "OverrideKey2"),
            ("remote_precision_key2", "OverrideKey2", "OverrideKey1"),
        ):
            with self.subTest(field=field):
                values = DEFAULTS.copy()
                values[field] = ""
                result = process_text(source, RebindConfig(values), SourceFile.INPUTMAP)
                block = input_block(result, "RemoteCatch_ControlPosition_Precision")
                self.assertNotIn(f'Name="{removed}"', block)
                self.assertEqual(block.count(f'Name="{retained}"'), 2)
                self.assertIn('<GamePad Key="buttonLB" Method="doubleclick"/>', block)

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
            "arm_wrestling_strength": "v",
            "minigame_instructions": "b",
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
            (common, "ArmWrestlingIncreaseStrength", "v"),
            (common, "CardCombinationPress2", "b"),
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
        values["arm_wrestling_strength"] = "v"
        text = ('<InputGroup><Input Name="Key_MiniGame_X"/>'
                '<Input Name="Key_MiniGame_B"/></InputGroup>'
                '<Input Name="Key_MiniGame_X"><KeyboardMouse Key="e"/></Input>')
        transformed = process_text(text, RebindConfig(values), SourceFile.INPUTMAP)
        self.assertIn('<Input Name="Key_MiniGame_X"/>', transformed)
        self.assertIn('<Input Name="Key_MiniGame_B"/>', transformed)
        self.assertIn('<KeyboardMouse Key="v"/></Input>', transformed)

    def test_verified_minigame_targets_are_independent_and_preserve_other_inputs(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "up": "i", "right": "p",
            "slot2": "j", "slot4": "l", "ui_details": "5",
            "minigame_start": "f9", "arm_wrestling_strength": "f4",
            "minigame_instructions": "f5", "minigame_leaderboard": "f7",
            "card_view_hand": "f11", "card_half_raise": "f12",
            "card_raise": "2", "card_check": "9", "card_all_in": "tab",
            "card_fold": "backspace", "minigame_cancel": "f8",
        })
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        for name, key in (
            ("MiniGameInput_APress", "f9"), ("MiniGameInput_ARelease", "f9"),
            ("CardMiniGameButtonA", "f9"), ("CardMiniGameButtonAPress", "f9"),
            ("CardMiniGameButtonA2", "f9"), ("UiCommonX2", "5"),
            ("CardCombinationPress2", "f5"), ("MiniGameOpenLeaderboard", "f7"),
            ("ArmWrestlingIncreaseStrength", "f4"),
            ("CardMiniGamePressLB", "f11"), ("CardMiniGameButtonX", "f12"),
            ("CardMiniGamePressLSRS", "f12"),
            ("CardMiniGameButtonY", "2"), ("CardMiniGameButtonYPress", "2"),
            ("CardMiniGameButtonRB", "9"), ("CardMiniGameButtonRT", "tab"),
            ("CardMiniGameButtonB", "backspace"), ("CardMiniGameButtonB2", "backspace"),
            ("FishingEndButton", "f8"), ("MilkingCowEndButton", "f8"),
        ):
            with self.subTest(name=name):
                result = input_block(common, name)
                self.assertEqual(
                    {_attr_value(tag.group(0), "Key") for tag in TAG_RE.finditer(result)
                     if tag.group(1) == "KeyboardMouse"},
                    {key},
                )
                self.assertEqual(
                    [tag.group(0) for tag in TAG_RE.finditer(result) if tag.group(1) == "GamePad"],
                    [tag.group(0) for tag in TAG_RE.finditer(input_block(source, name))
                     if tag.group(1) == "GamePad"],
                )
        for name in ("Key_MiniGame_X", "Key_MiniGame_Press_X", "Key_MiniGame_Release_X"):
            self.assertIn('Key="f4"', input_block(inputmap, name))
        self.assertIn('Key="j"', input_block(common, "InteractionX"))
        self.assertEqual(input_block(common, "InteractionAB"), input_block(source, "InteractionAB"))
        self.assertIn('Key="i"', input_block(inputmap, "MoveUp"))
        self.assertIn('Key="p"', input_block(inputmap, "MoveRight"))
        for name in ("UiCommonX", "InteractionDpadLeft"):
            self.assertEqual(
                input_block(common, name),
                input_block(source, name).replace('Key="u"', 'Key="5"'),
            )
        self.assertEqual(input_block(common, "CardCombinationPress3"), input_block(source, "CardCombinationPress3"))
        for name in ("MiniGameInput_BRelease", "MiniGameWithActionButtonB", "RockPaperSciBPress"):
            self.assertEqual(input_block(common, name), input_block(source, name))

    def test_details_guide_scissors_and_instructions_are_independent(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "ui_details": "z", "menu_left2": "n", "barber_focus": "f3",
            "details_guide": "f2", "minigame_instructions": "5",
        })
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)
        inputmap, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        for name, original, replacement in (
            ("UiCommonX2", "u", "z"),
            ("StatusDetailOpen", "5", "f2"),
            ("SkillDetailOpen3", "5", "f2"),
            ("ShowShipCrewList", "5", "f2"),
            ("ManagementGuide", "5", "f2"),
            ("CardCombinationPress2", "z", "5"),
        ):
            with self.subTest(name=name):
                self.assertEqual(
                    input_block(common, name),
                    input_block(source, name).replace(f'Key="{original}"', f'Key="{replacement}"'),
                )
        for name in ("HudSelectDownOnce", "HudFollowLearn", "SkillDetailOpen", "SkillDetailOpen2"):
            self.assertEqual(input_block(common, name), input_block(source, name))
        original_inputmap = (SOURCES / "inputmap.xml").read_text(encoding="utf-8")
        self.assertEqual(input_block(inputmap, "Key_5"), input_block(original_inputmap, "Key_5"))

    def test_menu_7_remaps_original_u_inputs_and_preserves_context_overrides(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "slot1": "u", "ui_details": "f2",
            "housing_register": "f3", "barber_guide_left": "f4",
        })
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)
        _, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        source = (SOURCES / "inputmap_common.xml").read_text(encoding="utf-8")
        overrides = {"HousingRegisterObject": "f3", "DyeViewSelectKeyGuideDpadLeft": "f4"}
        matched_names = set()
        for match in INPUT_BLOCK_RE.finditer(source):
            name_match = NAME_ATTR_RE.search(match.group(1))
            if not name_match or 'Key="u"' not in match.group(2):
                continue
            name = name_match.group(1)
            matched_names.add(name)
            with self.subTest(name=name):
                self.assertEqual(
                    input_block(common, name),
                    input_block(source, name).replace('Key="u"', f'Key="{overrides.get(name, "f2")}"'),
                )
        self.assertTrue({"UiCommonX2", "AutoEquipment", "DiscardItem", *overrides} <= matched_names)
        text = ('<Input Name="Example"><KeyboardMouse Key="q"/>'
                '<KeyboardMouse Key="u"/><GamePad Key="u"/></Input>')
        self.assertEqual(
            process_text(text, RebindConfig(values), SourceFile.INPUTMAP_COMMON),
            '<Input Name="Example"><KeyboardMouse Key="u"/>'
            '<KeyboardMouse Key="f2"/><GamePad Key="u"/></Input>',
        )

        values["slot1"] = "f2"
        valid, message = validate_values(values, keys)
        self.assertFalse(valid)
        self.assertIn("ui_details", message)

    def test_card_check_and_all_in_can_retain_original_movement_keys(self) -> None:
        values = DEFAULTS.copy()
        values.update({"up": "i", "right": "p"})
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)
        _, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        self.assertIn('Key="w"', input_block(common, "CardMiniGameButtonRB"))
        self.assertIn('Key="d"', input_block(common, "CardMiniGameButtonRT"))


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

    def _reopen_window(self) -> None:
        self.app.removeEventFilter(self.window)
        self.window.close()
        self.window.deleteLater()
        self.window = RebindWindow(RebindService(self.directory.name))
        self.window.inputmap_path["input"].setText(str(SOURCES / "inputmap.xml"))
        self.window.inputmap_common_path["input"].setText(str(SOURCES / "inputmap_common.xml"))

    def test_available_key_preview_rebuilds_for_source_changes(self) -> None:
        def shown_keys() -> set[str]:
            layout = self.window.keyboard_layout
            return {
                label.property("key")
                for index in range(layout.count())
                for label in layout.itemAt(index).widget().findChildren(QLabel, "keycap")
            }

        self.window.inputmap_path["input"].setText("")
        self.window._refresh_available_keys()
        self.assertEqual(shown_keys(), {"w", "a", "s", "d"})
        self.assertEqual(self.window.key_count.text(), "4 KEYS")
        self.assertIn("Select inputmap.xml", self.window.keys_notice.text())

        self.window.inputmap_path["input"].setText(str(SOURCES / "inputmap.xml"))
        self.window._refresh_available_keys()
        self.assertTrue({"w", "a", "s", "d", "mouseX1", "pageup"} <= shown_keys())
        self.assertIn("usable keys loaded", self.window.keys_notice.text())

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
        self.window.entries["ui_details"].setText("5")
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

    def test_photo_mode_navigation_links_can_be_disabled(self) -> None:
        check = self.window.link_checks[UI_SECTION_PHOTO_MODE]
        self.assertTrue(check.isChecked())
        self.assertEqual(self.window.entries["photo_fov_up"].text(), "e")
        self.assertEqual(self.window.entries["photo_fov_down"].text(), "q")
        self.assertEqual(self.window.entries["photo_previous_option"].text(), "z")
        self.assertEqual(self.window.entries["photo_next_option"].text(), "c")
        self.assertEqual(self.window.entries["photo_hide_ui"].text(), "t")
        self.assertEqual(self.window.entries["photo_capture"].text(), "r")
        for field in (
            "photo_hide_ui",
            "photo_capture",
            "photo_fov_up", "photo_fov_down",
            "photo_previous_option", "photo_next_option",
        ):
            self.assertFalse(self.window.entries[field].isEnabled())

        self.window.entries["slot5"].setText("f6")
        self.assertEqual(self.window.entries["photo_hide_ui"].text(), "f6")
        self.window.entries["slot3"].setText("f6")
        self.assertEqual(self.window.entries["photo_capture"].text(), "f6")
        self.window.entries["menu_right"].setText("f2")
        self.window.entries["menu_left"].setText("f3")
        self.window.entries["menu_left2"].setText("f4")
        self.window.entries["menu_right2"].setText("f5")
        self.assertEqual(self.window.entries["photo_fov_up"].text(), "f2")
        self.assertEqual(self.window.entries["photo_fov_down"].text(), "f3")
        self.assertEqual(self.window.entries["photo_previous_option"].text(), "f4")
        self.assertEqual(self.window.entries["photo_next_option"].text(), "f5")

        check.setChecked(False)
        self.window.entries["photo_hide_ui"].setText("f10")
        self.window.entries["photo_capture"].setText("f7")
        self.assertTrue(self.window.entries["photo_fov_up"].isEnabled())
        self.window.entries["photo_fov_up"].setText("f6")
        self.window.entries["menu_right"].setText("f7")
        self.window.entries["slot5"].setText("f11")
        self.assertEqual(self.window.entries["photo_hide_ui"].text(), "f10")
        self.window.entries["slot3"].setText("f8")
        self.assertEqual(self.window.entries["photo_capture"].text(), "f7")
        self.assertEqual(self.window.entries["photo_fov_up"].text(), "f6")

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
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_MINIGAMES
        )
        check = self.window.link_checks["Pinball"]
        self.assertFalse(check.isVisible())
        toggle.click()
        self.assertTrue(check.isVisible())
        toggle.click()
        self.assertFalse(check.isVisible())

    def test_category_reset_confirms_and_preserves_links_and_other_categories(self) -> None:
        self.window.show()
        self.window.remember_layout_check.setChecked(True)
        toggle = next(
            toggle for toggle in self.window.context_toggles
            if toggle.text() == UI_SECTION_MINIGAMES
        )
        toggle.setChecked(True)
        self.app.processEvents()
        reset = next(
            button for button in self.window.findChildren(QToolButton, "category-reset")
            if button.accessibleName() == "Reset Minigames to defaults"
        )
        self.assertTrue(reset.isVisible())
        self.window.entries["slot2"].setText("f2")
        self.window.entries["menu_left2"].setText("f3")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("f4")
        self.window.entries["minigame_start"].setText("f5")
        self.window.entries["card_raise"].setText("f6")
        self.window.entries["housing_wall"].setText("f7")
        before = self.window._layout_bindings()
        links = {name: check.isChecked() for name, check in self.window.link_checks.items()}

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            reset.click()
        self.assertEqual(self.window._layout_bindings(), before)

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            reset.click()
        self.assertEqual(self.window.entries["pinball_left"].text(), DEFAULTS["pinball_left"])
        self.assertEqual(self.window.entries["minigame_start"].text(), DEFAULTS["minigame_start"])
        self.assertEqual(self.window.entries["card_raise"].text(), DEFAULTS["card_raise"])
        self.assertEqual(self.window.entries["milking_left"].text(), "f3")
        self.assertEqual(self.window.reference_entries["rock_paper_start_rock"].text(), "f2")
        self.assertEqual(self.window.reference_entries["card_call"].text(), DEFAULTS["minigame_start"])
        self.assertEqual(self.window.entries["housing_wall"].text(), "f7")
        self.assertEqual(
            {name: check.isChecked() for name, check in self.window.link_checks.items()}, links
        )
        self.assertTrue(self.window._save_session_snapshot())
        saved = json.loads(Path(self.window.service.session_path).read_text())
        self.assertEqual(saved["bindings"]["pinball_left"], DEFAULTS["pinball_left"])
        self.assertFalse(saved["linked_categories"]["Pinball"])

    def test_category_reset_restores_both_combo_keys(self) -> None:
        self.window.show()
        toggle = next(
            toggle for toggle in self.window.context_toggles
            if toggle.text() == UI_SECTION_REMOTE_CONTROL
        )
        toggle.setChecked(True)
        self.app.processEvents()
        self.window.entries["remote_precision"].setText("alt")
        self.window.entries["remote_precision_key2"].setText("mouseX2")
        self.window.entries["remote_rotation_x"].setText("alt")
        self.window.combo_entries["remote_rotation_x"].setText("mouseM")
        self.window.entries["remote_pull"].setText("f2")
        reset = next(
            button for button in self.window.findChildren(QToolButton, "category-reset")
            if button.accessibleName() == "Reset Remote control to defaults"
        )
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            reset.click()
        self.assertEqual(
            [self.window.entries["remote_rotation_x"].text(),
             self.window.combo_entries["remote_rotation_x"].text()],
            DEFAULTS["remote_rotation_x"].split(),
        )
        self.assertEqual(self.window.entries["remote_precision"].text(), DEFAULTS["remote_precision"])
        self.assertEqual(self.window.entries["remote_precision_key2"].text(), DEFAULTS["remote_precision_key2"])
        self.assertEqual(self.window.entries["remote_pull"].text(), DEFAULTS["remote_pull"])

    def test_legacy_remote_precision_combo_loads_as_two_alternatives(self) -> None:
        path = Path(self.directory.name) / "legacy.json"
        bindings = self.window._layout_bindings()
        del bindings["remote_precision_key2"]
        bindings["remote_precision"] = ["alt", "mouseX2"]
        links = {name: check.isChecked() for name, check in self.window.link_checks.items()}
        self.window.service.save_layout(str(path), bindings, links)
        loaded, loaded_links, missing, _removed = self.window.service.load_layout(str(path))
        self.assertEqual(missing, 0)
        self.window._apply_layout(loaded, loaded_links)
        self.assertEqual(self.window.entries["remote_precision"].text(), "alt")
        self.assertEqual(self.window.entries["remote_precision_key2"].text(), "mouseX2")

        bindings["remote_precision"] = ["alt"]
        self.window.service.save_layout(str(path), bindings, links)
        with self.assertRaisesRegex(ValueError, "remote precision"):
            self.window.service.load_layout(str(path))

    def test_category_reset_aligns_with_checkbox_or_description(self) -> None:
        self.window.show()
        self.window.expand_categories_button.click()
        for width, height in ((810, 900), (510, 480)):
            self.window.resize(width, height)
            self.app.processEvents()
            right_edges = []
            for title in UI_CONTEXT_SECTIONS:
                with self.subTest(width=width, category=title):
                    button = next(
                        button for button in self.window.findChildren(QToolButton, "category-reset")
                        if button.accessibleName() == f"Reset {title} to defaults"
                    )
                    rows = button.parentWidget()
                    if title == UI_SECTION_REMOTE_CONTROL:
                        notes = [
                            label for label in rows.findChildren(QLabel, "category-description")
                            if label.text().startswith("Key 1 or Key 2")
                        ]
                        self.assertEqual(len(notes), 1)
                    description = rows.findChildren(
                        QLabel, "category-description", Qt.FindChildOption.FindDirectChildrenOnly
                    )[0]
                    check = self.window.link_checks.get(title)
                    left = check if check is not None else description
                    self.assertAlmostEqual(
                        left.geometry().center().y(), button.geometry().center().y(), delta=1
                    )
                    self.assertLess(left.geometry().right(), button.geometry().left())
                    if check is not None:
                        self.assertGreater(description.y(), button.geometry().bottom())
                    right_edges.append(button.geometry().right())
            self.assertEqual(len(set(right_edges)), 1)

    def test_category_header_orders_checkbox_description_and_alternative_note(self) -> None:
        state = self.window.service.get_initial_state()
        for section in state["sections"]:
            if section["title"] == UI_SECTION_PHOTO_MODE:
                section["fields"][0]["alternative_group"] = "Example alternatives"
            elif section["title"] == UI_SECTION_REMOTE_CONTROL:
                section["description"] = "Example description"
        service = RebindService(self.directory.name)
        with patch.object(service, "get_initial_state", return_value=state):
            window = RebindWindow(service)
        try:
            window.show()
            window.expand_categories_button.click()
            self.app.processEvents()
            for title in (UI_SECTION_PHOTO_MODE, UI_SECTION_REMOTE_CONTROL):
                with self.subTest(category=title):
                    button = next(
                        button for button in window.findChildren(QToolButton, "category-reset")
                        if button.accessibleName() == f"Reset {title} to defaults"
                    )
                    rows = button.parentWidget()
                    labels = rows.findChildren(
                        QLabel, "category-description", Qt.FindChildOption.FindDirectChildrenOnly
                    )
                    note = next(label for label in labels if label.text().startswith("Key 1 or Key 2"))
                    description = next(label for label in labels if not label.text().startswith("Key 1 or Key 2"))
                    self.assertGreater(note.y(), description.geometry().bottom())
                    check = window.link_checks.get(title)
                    if check is not None:
                        self.assertAlmostEqual(
                            check.geometry().center().y(), button.geometry().center().y(), delta=1
                        )
                        self.assertGreater(description.y(), check.geometry().bottom())
                    else:
                        self.assertAlmostEqual(
                            description.geometry().center().y(), button.geometry().center().y(), delta=1
                        )
        finally:
            self.app.removeEventFilter(window)
            window.close()
            window.deleteLater()

    def test_combo_fields_fit_mouse_key_names_at_minimum_window_width(self) -> None:
        self.window.resize(510, 480)
        self.window.show()
        toggle = next(
            button for button in self.window.context_toggles
            if button.text() == UI_SECTION_REMOTE_CONTROL
        )
        toggle.setChecked(True)
        self.app.processEvents()
        for field in ("remote_rotation_x",):
            for entry in (self.window.entries[field], self.window.combo_entries[field]):
                for key in ("mouseX1", "mouseWheel"):
                    with self.subTest(field=field, key=key):
                        entry.setText(key)
                        self.assertEqual(entry.width(), self.window.entries["remote_pull"].width())
                        option = QStyleOptionFrame()
                        option.initFrom(entry)
                        content = entry.style().subElementRect(
                            QStyle.SubElement.SE_LineEditContents, option, entry
                        )
                        self.assertGreaterEqual(
                            content.width(), entry.fontMetrics().horizontalAdvance(key)
                        )
                right_edge = entry.mapTo(self.window.scroll.viewport(), QPoint(entry.width(), 0)).x()
                self.assertLessEqual(right_edge, self.window.scroll.viewport().width())

    def test_category_controls_toggle_all_sections_without_changing_bindings(self) -> None:
        self.window.show()
        self.app.processEvents()
        context = {
            button.text(): button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle"
        }
        self.assertEqual(
            {button.accessibleName() for button in self.window.findChildren(QToolButton, "category-reset")},
            {f"Reset {title} to defaults" for title in UI_CONTEXT_SECTIONS},
        )
        context[UI_SECTION_HOUSING].setChecked(True)
        context[UI_SECTION_MINIGAMES].setChecked(True)
        self.assertEqual(list(context), list(UI_CONTEXT_SECTIONS))
        layout = self.window.bindings_layout
        self.assertLess(
            layout.indexOf(self.window.context_header), layout.indexOf(context[UI_SECTION_REMOTE_CONTROL])
        )
        bindings = self.window._binding_values()
        links = {title: check.isChecked() for title, check in self.window.link_checks.items()}
        for expanded, button in (
            (True, self.window.expand_categories_button),
            (False, self.window.collapse_categories_button),
        ):
            button.click()
            self.app.processEvents()
            for title in UI_CONTEXT_SECTIONS:
                self.assertEqual(context[title].isChecked(), expanded)
                self.assertEqual(
                    context[title].arrowType(),
                    Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow,
                )
            self.assertEqual(self.window._binding_values(), bindings)
            self.assertEqual(
                {title: check.isChecked() for title, check in self.window.link_checks.items()}, links
            )

    def test_navigation_dots_jump_to_each_section_without_expanding(self) -> None:
        self.window.show()
        for _ in range(5):
            self.app.processEvents()
        expected = [
            "Movement keys", "Menu", UI_SECTION_REMOTE_CONTROL, UI_SECTION_MINIGAMES,
            "Barber", UI_SECTION_HOUSING, "Trader", UI_SECTION_PHOTO_MODE,
        ]
        self.assertEqual([button.toolTip() for button, _target in self.window.navigation_items], expected)
        dividers = self.window.navigation.findChildren(QFrame, "section-navigation-divider")
        self.assertEqual(len(dividers), 1)
        buttons = dict((button.toolTip(), button) for button, _target in self.window.navigation_items)
        for divider, before, after in zip(
            dividers, ("Menu",), (UI_SECTION_REMOTE_CONTROL,)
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
        minigames_button, minigames = next(
            item for item in self.window.navigation_items if item[0].toolTip() == UI_SECTION_MINIGAMES
        )
        self.assertIsInstance(minigames, QToolButton)
        navigation.ensureWidgetVisible(minigames_button)
        QTest.mouseClick(minigames_button, Qt.MouseButton.LeftButton)
        self.assertTrue(minigames_button.isChecked())
        self.assertTrue(housing.isChecked())
        self.assertFalse(minigames.isChecked())
        self.assertGreaterEqual(minigames.mapTo(self.window.scroll.viewport(), QPoint()).y(), 0)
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

    def test_first_category_dot_shows_category_controls(self) -> None:
        self.window.show()
        self.app.processEvents()
        self.window.expand_categories_button.click()
        self.app.processEvents()
        button, target = next(
            item for item in self.window.navigation_items if item[0].toolTip() == UI_SECTION_REMOTE_CONTROL
        )
        button.click()
        self.app.processEvents()
        viewport = self.window.scroll.viewport()
        self.assertEqual(self.window.context_header.mapTo(viewport, QPoint()).y(), 16)
        for control in (self.window.expand_categories_button, self.window.collapse_categories_button):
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

    def test_minigames_toggle_keeps_previous_header_stable_immediately(self) -> None:
        self.window.show()
        buttons = {
            button.text(): button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle"
        }
        minigames = buttons[UI_SECTION_MINIGAMES]
        previous = buttons[UI_SECTION_REMOTE_CONTROL]
        viewport = self.window.scroll.viewport()
        for width, height in ((760, 900), (460, 480)):
            self.window.resize(width, height)
            for _ in range(5):
                self.app.processEvents()
            self.window.scroll.ensureWidgetVisible(minigames, 0, 100)
            self.app.processEvents()
            original = [
                (button.mapTo(viewport, QPoint()).y(), button.height())
                for button in (previous, minigames)
            ]
            original_scroll = self.window.scroll.verticalScrollBar().value()
            for expanded in (True, False):
                with self.subTest(width=width, expanded=expanded):
                    QTest.mouseClick(minigames, Qt.MouseButton.LeftButton)
                    for _ in range(6):
                        self.assertEqual(self.window.scroll.verticalScrollBar().value(), original_scroll)
                        self.assertEqual(
                            [(button.mapTo(viewport, QPoint()).y(), button.height())
                             for button in (previous, minigames)],
                            original,
                        )
                        self.app.processEvents()

    def test_clickable_bars_signal_interaction(self) -> None:
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_MINIGAMES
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
        self.assertEqual(
            titles[cursor + 1:],
            [
                UI_SECTION_REMOTE_CONTROL, UI_SECTION_MINIGAMES, "Barber",
                "Housing", "Trader", UI_SECTION_PHOTO_MODE,
            ],
        )
        self.assertCountEqual(
            [field["field"] for section in sections for field in section["fields"]
             if not field["reference_to"]],
            [spec.field for spec in BINDINGS],
        )

    def test_shared_references_are_read_only_and_follow_their_source(self) -> None:
        menu_label = self.window.entries["ui_details"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(menu_label.text(), "Menu 7")
        details_label = self.window.entries["details_guide"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(details_label.text(), "Details / guide")
        for field, source, value in (
            ("rock_paper_start_rock", "slot2", "j"),
            ("rock_paper_paper", "slot4", "l"),
            ("rock_paper_scissors", "ui_details", "5"),
            ("card_call", "minigame_start", "f9"),
        ):
            with self.subTest(field=field):
                reference = self.window.reference_entries[field]
                self.assertFalse(reference.isEnabled())
                self.window._begin_edit(reference)
                self.assertIsNone(self.window._active_entry)
                self.window.entries[source].setText(value)
                self.assertEqual(reference.text(), value)
                self.assertNotIn(field, self.window._binding_values())
        self.assertNotIn("Rock paper scissors", self.window.link_checks)
        self.assertNotIn("Card minigames", self.window.link_checks)
        self.window._reset_defaults()
        self.assertEqual(self.window.reference_entries["rock_paper_scissors"].text(), "u")
        self.assertEqual(self.window.reference_entries["card_call"].text(), "e")

    def test_verified_bindings_and_references_survive_layout_round_trip(self) -> None:
        path = Path(self.directory.name) / "layout.json"
        values = {
            "minigame_start": "f9", "ui_details": "5", "details_guide": "f2", "slot2": "j", "slot4": "l",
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
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        for field, value in values.items():
            self.assertEqual(self.window.entries[field].text(), value)
        self.assertEqual(self.window.reference_entries["rock_paper_scissors"].text(), "5")
        self.assertEqual(self.window.reference_entries["card_call"].text(), "f9")

    def test_minigame_labels_do_not_include_default_keys(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        minigames = [section for section in sections if section["title"] == UI_SECTION_MINIGAMES]
        fields = {field["field"]: field for section in minigames for field in section["fields"]}
        self.assertEqual(fields["card_view_hand"]["label"], "View hand")
        self.assertEqual(fields["card_half_raise"]["label"], "Half-raise")
        for field in fields.values():
            self.assertNotIn("controller", field["label"].casefold())
            self.assertNotIn("(default ", field["label"].casefold())
        self.assertEqual(fields["claw_x"]["label"], "Bet amount 2")
        self.window.entries["card_half_raise"].setText("f12")
        self.window.entries["slot5"].setText("b")
        self.assertEqual(self.window.entries["card_half_raise"].text(), "f12")
        label = self.window.entries["card_half_raise"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(label.text(), "Half-raise")

    def test_minigame_sections_expose_only_verified_actions(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        minigames = next(section for section in sections if section["title"] == UI_SECTION_MINIGAMES)
        groups: dict[str, list[dict[str, str]]] = {}
        for field in minigames["fields"]:
            groups.setdefault(field["group"], []).append(field)
        self.assertEqual(list(groups), list(MINIGAME_UI_SUBGROUPS))
        for fields in groups.values():
            ends = [index for index, field in enumerate(fields) if field["default"] == "escape"]
            if ends:
                self.assertEqual(ends, list(range(ends[0], len(fields))))
        self.assertEqual(
            [field["field"] for field in groups["General"]],
            ["minigame_start", "minigame_instructions", "minigame_leaderboard", "minigame_cancel"],
        )
        self.assertEqual([field["label"] for field in groups["Rock paper scissors"]], [
            "Start / Rock (Menu 2)", "Paper (Menu 4)", "Scissors (Menu 7)",
        ])
        self.assertEqual([field["label"] for field in groups["Cards"]], [
            "View hand", "Check", "All-in", "Half-raise", "Raise", "Call (shared Start / Bet)", "Fold",
        ])
        self.assertEqual([field["label"] for field in groups["Arm wrestling"]], [
            "Increase strength", "Quick-time action",
        ])
        self.assertNotIn("Minigame combinations", [section["title"] for section in sections])
        self.assertFalse(any(
            field.startswith(("minigame_key_", "minigame_combination"))
            for field in self.window.entries
        ))
        self.assertEqual([field["label"] for field in groups["Fishing"]], ["Reel"])
        self.assertEqual([field["label"] for field in groups["Milking cow"]], ["Left", "Right"])
        self.assertEqual(groups["General"][-1]["label"], "Cancel / Stop")
        self.assertNotIn("fishing_end", self.window.entries)
        self.assertNotIn("milking_end", self.window.entries)

    def test_minigame_explanations_are_simplified(self) -> None:
        row = self.window.entries["minigame_start"].parentWidget()
        container = row.parentWidget()
        layout = container.layout()
        headings = {
            label.text(): label for label in container.findChildren(QLabel, "binding-subheading")
        }
        after_general = layout.itemAt(layout.indexOf(headings["General"]) + 1).widget()
        self.assertIs(after_general, row)
        after_cards = layout.itemAt(layout.indexOf(headings["Cards"]) + 1).widget()
        self.assertIsInstance(after_cards, QLabel)
        self.assertEqual(after_cards.text(), "Call follows General Start / Bet.")
        after_arm = layout.itemAt(layout.indexOf(headings["Arm wrestling"]) + 1).widget()
        self.assertIs(after_arm, self.window.entries["arm_wrestling_strength"].parentWidget())

    def test_movement_and_optional_alternative_notes_are_visible(self) -> None:
        self.window.show()
        next(
            toggle for toggle in self.window.context_toggles
            if toggle.text() == UI_SECTION_MINIGAMES
        ).setChecked(True)
        self.app.processEvents()
        minigame_rows = self.window.entries["minigame_start"].parentWidget().parentWidget()
        intro = minigame_rows.layout().itemAt(0).layout().itemAt(0).widget()
        self.assertIsInstance(intro, QLabel)
        self.assertTrue(intro.isVisible())
        self.assertIn("Editable minigame controls can use movement keys.", intro.text())
        self.assertIn("Launch must differ", intro.text())
        for field, heading in (("pinball_left", "Pinball"), ("cursor_toggle", "Cursor")):
            with self.subTest(field=field):
                row = self.window.entries[field].parentWidget()
                layout = row.parentWidget().layout()
                notes = [
                    layout.itemAt(index).widget() for index in range(layout.count())
                    if isinstance(layout.itemAt(index).widget(), QLabel)
                    and "Key 1 or Key 2 may be left blank" in layout.itemAt(index).widget().text()
                ]
                self.assertEqual(len(notes), 1)
                note = notes[0]
                preceding = layout.itemAt(layout.indexOf(note) - 1).widget()
                self.assertIsInstance(preceding, QLabel)
                self.assertIn(heading, preceding.text())
                self.assertTrue(note.isVisible())
                self.assertTrue(note.wordWrap())
                self.assertIn("Key 1 or Key 2 may be left blank", note.text())
                self.assertIn("keep at least one set", note.text())
                if field == "cursor_toggle":
                    self.assertIn("clear both combo fields", note.text())

    def test_claw_and_pinball_controls_are_grouped(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        self.assertNotIn("Gimmicks / interactive mechanics", [section["title"] for section in sections])
        self.assertFalse(any(field.startswith("gimmick_") for field in self.window.entries))
        section = next(section for section in sections if section["title"] == UI_SECTION_MINIGAMES)
        self.assertEqual(
            [(field["field"], field["label"], field["group"]) for field in section["fields"]
             if field["group"] in ("Pinball", "Pinball / Claw machine - shared", "Claw machine")],
            [
                 ("pinball_launch", "Launch", "Pinball / Claw machine - shared"),
                 ("pinball_left", "Left flipper — Key 1", "Pinball"),
                 ("pinball_left_key2", "Left flipper — Key 2", "Pinball"),
                 ("pinball_right", "Right flipper — Key 1", "Pinball"),
                 ("pinball_right_key2", "Right flipper — Key 2", "Pinball"),
                ("claw_shake", "Shake", "Claw machine"),
                ("claw_a", "Bet amount 1", "Claw machine"),
                ("claw_x", "Bet amount 2", "Claw machine"),
                ("claw_y", "Bet amount 3", "Claw machine"),
            ],
        )
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_MINIGAMES
        )
        toggle.click()
        headings = [
            label for label in self.window.findChildren(QLabel, "binding-subheading")
            if label.isVisible()
        ]
        self.assertEqual([label.text() for label in headings], list(MINIGAME_UI_SUBGROUPS))
        check = self.window.link_checks["Pinball"]
        self.assertTrue(check.isVisible())
        self.assertEqual(
            check.parentWidget().findChildren(QCheckBox),
            [check, self.window.link_checks["Milking cow"]],
        )
        layout = check.parentWidget().layout()
        pinball_heading = next(label for label in headings if label.text() == "Pinball")
        self.assertGreater(layout.indexOf(check), layout.indexOf(pinball_heading))
        self.assertLess(layout.indexOf(check), layout.indexOf(self.window.entries["pinball_left"].parentWidget()))
        self.assertTrue(self.window.entries["pinball_launch"].isEnabled())
        self.assertTrue(self.window.entries["claw_shake"].isEnabled())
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

    def test_launch_conflict_prevents_mod_generation(self) -> None:
        self.window.entries["pinball_launch"].setText("mouseR")
        with patch.object(GeneratedDialog, "exec") as popup:
            self.window._generate()
        popup.assert_not_called()
        self.assertIn("Launch", self.window.status_label.text())
        self.assertIn("Right flipper", self.window.status_label.text())
        self.assertFalse((Path(self.directory.name) / "Movement_keys_rebind").exists())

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
        self.window.entries["ui_details"].setText("f2")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            self.window._save_layout()
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["bindings"]["details_guide"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.window._reset_defaults()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.window._load_layout()
        self.assertEqual(self.window.entries["ui_details"].text(), "f2")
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
        bindings, _links, missing, removed = self.window.service.load_layout(str(path))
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


if __name__ == "__main__":
    unittest.main()
