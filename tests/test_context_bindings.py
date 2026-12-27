import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from rebind_core import models as legacy_models
from rebind_core.engine import generate_rebind_outputs
from rebind_core.rule_catalog import BINDINGS, BINDING_RULE_SPECS, DEFAULTS, UI_SECTION_HOUSING
from rebind_core.types import BindingSpec, InputTarget, RebindConfig, SourceFile, TagSelector, ValidationType
from rebind_core.parser import get_customizable_keys
from rebind_core.patterns import INPUT_BLOCK_RE, NAME_ATTR_RE
from rebind_core.transformer import TAG_RE, _attr_value, process_text
from rebind_core.validation import validate_values
from rebind_ui.service import UI_SECTION_MINIGAMES, RebindService
from test_support import ROOT, SOURCES, input_block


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
