import os
import re
import unittest
from itertools import combinations
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from rebind_core._catalog_common import _input_binding
from rebind_core.engine import generate_rebind_outputs
from rebind_core.rule_catalog import BINDINGS, DEFAULTS
from rebind_core.types import RebindConfig, ReplacementMode, RuleGroup, SourceFile, ValidationType
from rebind_core.ui_sections import UI_SECTION_HOUSING
from rebind_core.parser import MissingCustomizeSectionError, get_customizable_keys, patch_allow_customize
from rebind_core.patterns import INPUT_BLOCK_RE, NAME_ATTR_RE
from rebind_core.transformer import TAG_RE, _attr_value, process_text
from rebind_core.validation import validate_values
from rebind_ui.service import UI_SECTION_MINIGAMES, RebindService
from test_support import ROOT, SOURCES, input_block


class ContextBindingTests(unittest.TestCase):
    def test_menu_navigation_takes_precedence_on_overlapping_targets(self) -> None:
        text = '<Input Name="Key_HousingCameraMoveQ"><Keyboard Key="q"/></>'
        values = RebindConfig(DEFAULTS | {"menu_left": "b", "slot1": "v"})
        self.assertIn('Key="b"', process_text(text, values, SourceFile.INPUTMAP))

    def test_axiom_delay_changes_any_original_time_only_for_keyboard(self) -> None:
        text = (
            '<Input Name="Key_Skill_11_Start">'
            '<KeyboardMouse Key="tab" Time="3.5"/>'
            '<GamePad Key="buttonLS" Time="3.5"/>'
            '</>'
        )
        values = RebindConfig(DEFAULTS | {"axiom_force_hold_delay": "0.7"})
        output = process_text(text, values, SourceFile.INPUTMAP)
        self.assertIn('<KeyboardMouse Key="tab" Time="0.7"/>', output)
        self.assertIn('<GamePad Key="buttonLS" Time="3.5"/>', output)

    def test_enter_game_handles_inputs_with_different_original_keys(self) -> None:
        text = (
            '<Input Name="ContinueTitleView2"><KeyboardMouse Key="a"/></>'
            '<Input Name="StartGameOffLineMode2"><KeyboardMouse Key="e"/></>'
        )
        values = RebindConfig(DEFAULTS | {"enter_game": "f2"})
        output = process_text(text, values, SourceFile.INPUTMAP_COMMON)
        self.assertEqual(output.count('<KeyboardMouse Key="f2"/>'), 2)

    def test_exact_input_names_do_not_match_substrings_or_other_files(self) -> None:
        values = RebindConfig(DEFAULTS | {"photo_capture": "f2"})
        exact = '<Input Name="PhotoModeCapture"><KeyboardMouse Key="r"/></>'
        longer = '<Input Name="PhotoModeCaptureExtra"><KeyboardMouse Key="r"/></>'
        self.assertIn('Key="f2"', process_text(exact, values, SourceFile.INPUTMAP_COMMON))
        self.assertIn('Key="r"', process_text(longer, values, SourceFile.INPUTMAP_COMMON))
        self.assertIn('Key="r"', process_text(exact, values, SourceFile.INPUTMAP))

    def test_input_helper_preserves_explicit_matching_and_combo_validation(self) -> None:
        spec = _input_binding(
            setting_id="example", original_value="ctrl z",
            ui_section=UI_SECTION_HOUSING, ui_label="Example", linked_setting_id="",
            inputmap_names=("ExampleAction",),
            device_types=("Keyboard",), replacement_mode=ReplacementMode.REPLACE_EXACT_VALUE,
            validation=ValidationType.KEY_COMBO,
        )
        text = (
            '<Input Name="ExampleAction">'
            '<Keyboard Key="ctrl z"/>'
            '<Keyboard Key="ctrl  z"/>'
            '<KeyboardMouse Key="ctrl z"/>'
            '<GamePad Key="ctrl z"/>'
            '</>'
        )
        with patch("rebind_core.transformer._BINDINGS_BY_SOURCE", {
            SourceFile.INPUTMAP: (spec,),
        }):
            output = process_text(text, RebindConfig({"example": "shift j"}), SourceFile.INPUTMAP)
        self.assertIn('<Keyboard Key="shift j"/>', output)
        self.assertIn('<Keyboard Key="ctrl  z"/>', output)
        self.assertIn('<KeyboardMouse Key="ctrl z"/>', output)
        self.assertIn('<GamePad Key="ctrl z"/>', output)

        with patch("rebind_core.validation.BINDINGS", (spec,)):
            self.assertTrue(validate_values({"example": "shift j"}, ["j", "shift"])[0])
            self.assertFalse(validate_values({"example": "shift"}, ["j", "shift"])[0])

    def test_replacement_modes_select_and_replace_values(self) -> None:
        text = (
            '<Input Name="ExampleAction">'
            '<Keyboard Key="r"/><Keyboard Key="ctrl r"/><Keyboard Key="x"/>'
            '</>'
        )
        expected = {
            (RuleGroup.GENERAL, ReplacementMode.REPLACE_KEY): ('f', 'ctrl f', 'x'),
            (RuleGroup.SPECIFIC, ReplacementMode.REPLACE_KEY): ('f', 'ctrl f', 'x'),
            (RuleGroup.SPECIFIC, ReplacementMode.REPLACE_EXACT_VALUE): ('f', 'ctrl r', 'x'),
            (RuleGroup.SPECIFIC, ReplacementMode.REPLACE_WITHOUT_MATCHING_ORIGINAL): ('f', 'f', 'f'),
        }
        for (group, mode), keys in expected.items():
            with self.subTest(group=group, mode=mode):
                spec = _input_binding(
                    setting_id="example", original_value="r",
                    inputmap_names=("ExampleAction",), device_types=("Keyboard",),
                    replacement_mode=mode, rule_group=group, ui_section=UI_SECTION_HOUSING,
                    ui_label="Example", linked_setting_id="",
                )
                with patch("rebind_core.transformer._BINDINGS_BY_SOURCE", {
                    SourceFile.INPUTMAP: (spec,),
                }):
                    output = process_text(text, RebindConfig({"example": "f"}), SourceFile.INPUTMAP)
                self.assertEqual(
                    output,
                    '<Input Name="ExampleAction">'
                    + ''.join(f'<Keyboard Key="{key}"/>' for key in keys)
                    + '</>',
                )

    def test_general_swaps_are_simultaneous_and_specific_rules_override(self) -> None:
        def binding(setting_id: str, original: str, group: RuleGroup):
            return _input_binding(
                setting_id=setting_id, original_value=original,
                inputmap_names=("ExampleAction",), device_types=("Keyboard",),
                rule_group=group, ui_section=UI_SECTION_HOUSING,
                ui_label=setting_id, linked_setting_id="",
            )

        rules = (
            binding("specific", "w", RuleGroup.SPECIFIC),
            binding("up", "w", RuleGroup.GENERAL),
            binding("down", "s", RuleGroup.GENERAL),
        )
        text = '<Input Name="ExampleAction"><Keyboard Key="w s"/><Keyboard Key="s"/></>'
        with patch("rebind_core.transformer._BINDINGS_BY_SOURCE", {SourceFile.INPUTMAP: rules}):
            output = process_text(
                text, RebindConfig({"specific": "f2", "up": "s", "down": "w"}), SourceFile.INPUTMAP,
            )
        self.assertEqual(output, '<Input Name="ExampleAction"><Keyboard Key="f2 w"/><Keyboard Key="w"/></>')

    def test_general_rules_reject_whole_value_replacement(self) -> None:
        with self.assertRaisesRegex(ValueError, "general rules must use REPLACE_KEY"):
            _input_binding(
                setting_id="example", original_value="r", ui_section=UI_SECTION_HOUSING,
                ui_label="Example", linked_setting_id="", rule_group=RuleGroup.GENERAL,
                replacement_mode=ReplacementMode.REPLACE_WITHOUT_MATCHING_ORIGINAL,
            )

    def test_rule_defaults_are_declared_on_each_spec(self) -> None:
        self.assertEqual({spec.setting_id for spec in BINDINGS}, set(DEFAULTS))
        self.assertEqual(len(BINDINGS), len({spec.setting_id for spec in BINDINGS}))
        self.assertEqual(
            DEFAULTS,
            {binding.setting_id: binding.default_value for binding in BINDINGS},
        )
        for spec in BINDINGS:
            with self.subTest(field=spec.setting_id):
                self.assertEqual(spec.default_value, DEFAULTS[spec.setting_id])
                self.assertTrue(
                    spec.all_inputmap_names or spec.inputmap_names or spec.inputmap_names_containing
                    or spec.all_inputmap_common_names or spec.inputmap_common_names
                    or spec.inputmap_common_names_containing
                )

    def test_context_rules_match_real_keyboard_bindings(self) -> None:
        source_text = {
            source: (SOURCES / f"{source.value}.xml").read_text(encoding="utf-8")
            for source in SourceFile
        }
        for spec in BINDINGS:
            for source, names in (
                (SourceFile.INPUTMAP, spec.inputmap_names),
                (SourceFile.INPUTMAP_COMMON, spec.inputmap_common_names),
            ):
                for name in names or ():
                    with self.subTest(field=spec.setting_id, source=source, name=name):
                        body = input_block(source_text[source], name)
                        tags = [
                            tag for tag in TAG_RE.finditer(body)
                            if tag.group(1) in spec.device_types
                        ]
                        if spec.validation == ValidationType.KEY_COMBO:
                            if spec.replacement_mode == ReplacementMode.REPLACE_KEY:
                                source_tokens = {
                                    token
                                    for tag in tags
                                    for token in (_attr_value(tag.group(0), "Key") or "").split()
                                }
                                self.assertIn(spec.original_value, source_tokens)
                            else:
                                self.assertTrue(any(
                                    _attr_value(tag.group(0), "Key") == spec.original_value
                                    for tag in tags
                                ))
                        else:
                            self.assertTrue(any(
                                DEFAULTS[spec.setting_id] in (_attr_value(tag.group(0), "Key") or "").split()
                                for tag in tags
                            ))

    def test_context_overrides_menu_rules_without_changing_movement_or_gamepad(self) -> None:
        values = DEFAULTS.copy()
        values.update({
            "up": "i", "menu_left": "b", "menu_right": "n",
            "slot1": "v", "slot2": "x", "menu_left2": "m",
            "housing_rotate_left": "b", "housing_rotate_right": "n",
            "slot7": "f2", "milking_left": "m", "pinball_left": "m",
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

    def test_requested_categories_require_unique_keys(self) -> None:
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        groups = (
            ("Card", (
                "minigame_start", "card_view_hand", "card_check", "card_all_in",
                "card_half_raise", "card_raise", "card_fold",
            )),
            ("Arm wrestling", ("arm_wrestling_strength", "arm_wrestling_qte")),
            ("Milking cow", ("milking_left", "milking_right")),
            ("Photo Mode", (
                "photo_hide_ui", "photo_toggle_options", "photo_capture",
            )),
        )
        self.assertTrue(validate_values(DEFAULTS.copy(), keys)[0])
        for label, fields in groups:
            for first, second in combinations(fields, 2):
                with self.subTest(group=label, first=first, second=second):
                    values = DEFAULTS.copy()
                    values[first] = values[second]
                    valid, message = validate_values(values, keys)
                    self.assertFalse(valid)
                    self.assertIn(label, message)
                    self.assertIn(first, message)
                    self.assertIn(second, message)

    def test_photo_keys_cannot_overlap_movement_and_other_categories_remain_independent(self) -> None:
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        values = DEFAULTS.copy()
        values["photo_capture"] = values["up"]
        valid, message = validate_values(values, keys)
        self.assertFalse(valid)
        self.assertIn("movement", message)

        values = DEFAULTS.copy()
        values.update({
            "card_view_hand": "f2", "arm_wrestling_strength": "f2",
            "milking_left": "f2", "photo_capture": "f2",
            "housing_wall": "f3", "housing_roof": "f3",
            "barber_guide_left": "f4", "barber_guide_right": "f4",
            "trade_move_all": "f5", "trade_filter": "f5",
        })
        valid, message = validate_values(values, keys)
        self.assertTrue(valid, message)

    def test_photo_precision_rejects_non_shift_binding(self) -> None:
        keys = get_customizable_keys((SOURCES / "inputmap.xml").read_text(encoding="utf-8"))
        valid, message = validate_values(DEFAULTS | {"photo_precision_move": "z"}, keys)
        self.assertFalse(valid)
        self.assertIn("must keep 'shift'", message)

    def test_removed_photo_controls_no_longer_apply_specific_remaps(self) -> None:
        text = (
            '<Input Name="PhotoModeCameraFovUp"><KeyboardMouse Key="e"/></>'
            '<Input Name="PhotoModeCameraFovDown"><KeyboardMouse Key="q"/></>'
            '<Input Name="PhotoModeSelectPrev"><KeyboardMouse Key="z"/></>'
            '<Input Name="PhotoModeSelectNext"><KeyboardMouse Key="c"/></>'
        )
        values = RebindConfig(DEFAULTS | {
            "photo_fov_up": "f2", "photo_fov_down": "f3",
            "photo_previous_option": "f4", "photo_next_option": "f5",
        })
        self.assertEqual(process_text(text, values, SourceFile.INPUTMAP_COMMON), text)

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
                    group = next(spec.key_uniqueness_group for spec in BINDINGS if spec.setting_id == field)
                    if group:
                        for spec in BINDINGS:
                            if (spec.key_uniqueness_group == group and spec.setting_id != field
                                    and values[spec.setting_id] == values[field]):
                                values[spec.setting_id] = "f12"
                    valid, message = validate_values(values, keys)
                    self.assertTrue(valid, message)

        values = DEFAULTS.copy()
        values["up"] = "i"
        values.update({field: "i" for field in fields})
        used_groups: dict[str, int] = {}
        for spec in BINDINGS:
            if spec.setting_id in fields and spec.key_uniqueness_group:
                count = used_groups.get(spec.key_uniqueness_group, 0)
                if count:
                    values[spec.setting_id] = f"f{count}"
                used_groups[spec.key_uniqueness_group] = count + 1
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
            if spec.setting_id not in fields:
                continue
            for source, names in (
                (SourceFile.INPUTMAP, spec.inputmap_names),
                (SourceFile.INPUTMAP_COMMON, spec.inputmap_common_names),
            ):
                text = inputmap if source == SourceFile.INPUTMAP else common
                for name in names or ():
                    with self.subTest(field=spec.setting_id, input=name):
                        result = input_block(text, name)
                        self.assertIn(f'Key="{values[spec.setting_id]}"', result)
                        self.assertEqual(
                            [tag.group(0) for tag in TAG_RE.finditer(result)
                             if tag.group(1) == "GamePad"],
                            [tag.group(0) for tag in TAG_RE.finditer(input_block(sources[source], name))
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
            "photo_hide_ui": "f3",
            "slot5": "f3",
            "photo_toggle_options": "f4",
            "slot3": "f5",
            "photo_capture": "f5",
        })
        _, common = generate_rebind_outputs(
            str(SOURCES / "inputmap.xml"), str(SOURCES / "inputmap_common.xml"), values
        )
        for name, key in (
            ("PhotoModeCameraPrecisionMove", "shift"),
            ("PhotoModeHideAll", "f3"),
            ("PhotoModeShowHideOption", "f4"),
            ("PhotoModeCapture", "f5"),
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
            "remote_rotation_x": "alt mouseWheel",
            "remote_rotation_y": "mouseWheel",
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
        self.assertIn('Key="alt mouseWheel"', rotation)
        self.assertIn('Key="mouseWheel"', rotation)
        yaw = input_block(inputmap, "RemoteCatch_ControlRotation_Mouse_ControlYaw")
        self.assertIn('<KeyboardMouse Key="alt" Method="press"/>', yaw)
        self.assertIn('<KeyboardMouse Key="alt" Method="downonce"/>', yaw)
        self.assertNotIn('Key="ctrl"', yaw)
        self.assertIn('Key="mouseDelta"', input_block(inputmap, "RemoteCatch_ControlPosition"))
        aim = input_block(inputmap, "Key_Climb_Aim")
        self.assertIn('Name="OverrideKey1" Key="ctrl"', aim)
        self.assertIn('Name="OverrideKey2" Key="mouseX1"', aim)

    def test_remote_yaw_modifier_only_changes_matching_keyboard_input(self) -> None:
        text = (
            '<Input Name="RemoteCatch_ControlRotation_Mouse_ControlYaw">'
            '<KeyboardMouse Key="ctrl" Method="press"/>'
            '<KeyboardMouse Key="alt" Method="press"/>'
            '<GamePad Key="ctrl" Method="press"/>'
            '</>'
        )
        values = RebindConfig(DEFAULTS | {"remote_rotation_x": "mouseX2 mouseWheel"})
        output = process_text(text, values, SourceFile.INPUTMAP)
        self.assertIn('<KeyboardMouse Key="mouseX2" Method="press"/>', output)
        self.assertIn('<KeyboardMouse Key="alt" Method="press"/>', output)
        self.assertIn('<GamePad Key="ctrl" Method="press"/>', output)
        self.assertEqual(process_text(text, values, SourceFile.INPUTMAP_COMMON), text)

    def test_remote_rotation_requires_fixed_wheel_and_valid_modifier(self) -> None:
        source = (SOURCES / "inputmap.xml").read_text(encoding="utf-8")
        allowed = get_customizable_keys(source)
        self.assertIn("shift", allowed)
        self.assertNotIn("mouseWheel", allowed)
        self.assertTrue(validate_values(DEFAULTS | {"remote_rotation_x": "f4 mouseWheel"}, allowed)[0])
        for field, value in (
            ("remote_rotation_x", "ctrl mouseM"),
            ("remote_rotation_x", "not_a_key mouseWheel"),
            ("remote_rotation_y", "f4"),
        ):
            with self.subTest(field=field, value=value):
                self.assertFalse(validate_values(DEFAULTS | {field: value}, allowed)[0])

    def test_shift_remains_selectable_without_adding_it_to_the_map(self) -> None:
        source = (SOURCES / "inputmap.xml").read_text(encoding="utf-8")
        self.assertNotIn("shift", re.findall(r'\bshift\b', source.split("<AllowCustomizeInputKey>", 1)[1]
                                            .split("</AllowCustomizeInputKey>", 1)[0]))
        patched = patch_allow_customize(source)
        self.assertIn("shift", get_customizable_keys(patched))
        section = patched.split("<AllowCustomizeInputKey>", 1)[1].split("</AllowCustomizeInputKey>", 1)[0]
        self.assertEqual(sum(row.split().count("shift") for row in re.findall(r'Key="([^"]*)"', section)), 0)
        self.assertEqual(patch_allow_customize(patched), patched)
        already_present = source.replace('Key="escape tab caps lshift', 'Key="shift escape tab caps lshift')
        section = patch_allow_customize(already_present).split("<AllowCustomizeInputKey>", 1)[1]
        section = section.split("</AllowCustomizeInputKey>", 1)[0]
        self.assertEqual(sum(row.split().count("shift") for row in re.findall(r'Key="([^"]*)"', section)), 1)
        with self.assertRaises(MissingCustomizeSectionError):
            patch_allow_customize("<Option/>")

    def test_customizable_keys_added_when_primary_row_is_missing(self) -> None:
        source = '<AllowCustomizeInputKey><KeyboardMouse Key="ctrl alt"/></AllowCustomizeInputKey>'
        patched = patch_allow_customize(source)
        self.assertIn('Key="w a s d ctrl alt"', patched)
        self.assertEqual(patch_allow_customize(patched), patched)
        source = (
            '<AllowCustomizeInputKey><KeyboardMouse Key="ctrl alt"/>'
            '<KeyboardMouse Key="shift"/></AllowCustomizeInputKey>'
        )
        patched = patch_allow_customize(source)
        self.assertIn('Key="w a s d ctrl alt"', patched)
        self.assertEqual(sum(row.split().count("shift") for row in re.findall(r'Key="([^"]*)"', patched)), 1)
        source = '<AllowCustomizeInputKey></AllowCustomizeInputKey>'
        self.assertIn('<KeyboardMouse Key="w a s d"/>', patch_allow_customize(source))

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
            "slot2": "j", "slot4": "l", "slot7": "5",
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
            "slot7": "z", "menu_left2": "n", "barber_focus": "f3",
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
            "slot1": "u", "slot7": "f2",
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
        self.assertIn("slot7", message)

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
