"""Barber and DyeView bindings."""

from ._catalog_common import (
    BindingSpec,
    KEY_UNIQUENESS_GROUP_MENU_ACTION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    TagSelector,
    UI_SECTION_BARBER,
    _input_action_binding,
    input_map_common_exact_names,
    input_map_common_name_substrings,
)


BARBER_BINDINGS: tuple[BindingSpec, ...] = (
    BindingSpec(
        "barber_focus",
        targets=(input_map_common_name_substrings("BarberToggleShowOnlyFocusCustomizing"),),
        selector=TagSelector(tag="KeyboardMouse", values=("z",)),
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT, KEY_UNIQUENESS_GROUP_MENU_ACTION, KEY_UNIQUENESS_GROUP_MENU_NAVIGATION),
        ui_section=UI_SECTION_BARBER,
        ui_label="Focused customization",
        default_value="z",
    ),
    _input_action_binding(
        field="barber_guide_left", default_value="u",
        ui_section=UI_SECTION_BARBER, ui_label="Key guide left", linked_to="",
        targets=(input_map_common_exact_names("DyeViewSelectKeyGuideDpadLeft"),),
    ),
    _input_action_binding(
        field="barber_guide_right", default_value="h",
        ui_section=UI_SECTION_BARBER, ui_label="Key guide right", linked_to="",
        targets=(input_map_common_exact_names("DyeViewSelectKeyGuideDpadRight"),),
    ),
    _input_action_binding(
        field="barber_confirm", default_value="space",
        ui_section=UI_SECTION_BARBER, ui_label="Confirm", linked_to="",
        targets=(input_map_common_exact_names("DyeViewConfirm"),),
    ),
    _input_action_binding(
        field="barber_action_x", default_value="f",
        ui_section=UI_SECTION_BARBER, ui_label="Interaction X", linked_to="slot4",
        targets=(input_map_common_exact_names("DyeViewInteractionX"),),
    ),
    _input_action_binding(
        field="barber_action_y", default_value="r",
        ui_section=UI_SECTION_BARBER, ui_label="Interaction Y", linked_to="slot3",
        targets=(input_map_common_exact_names("DyeViewInteractionY"),),
    ),
    _input_action_binding(
        field="barber_cancel", default_value="escape",
        ui_section=UI_SECTION_BARBER, ui_label="Cancel / close", linked_to="",
        targets=(input_map_common_exact_names("DyeViewCancel"),),
    ),
    _input_action_binding(
        field="barber_rollback", default_value="c",
        ui_section=UI_SECTION_BARBER, ui_label="Roll back", linked_to="",
        targets=(input_map_common_exact_names("DyeViewRollBack"),),
    ),
    _input_action_binding(
        field="barber_equipment_focus", default_value="g",
        ui_section=UI_SECTION_BARBER, ui_label="Equipment focus", linked_to="slot6",
        targets=(input_map_common_exact_names("DyeViewEquipmentFocusToggleRS"),),
    ),
    _input_action_binding(
        field="barber_equipment_condition", default_value="e",
        ui_section=UI_SECTION_BARBER, ui_label="Equipment condition", linked_to="slot2",
        targets=(input_map_common_exact_names("DyeViewEquipmentConditionSetRB"),),
    ),
    _input_action_binding(
        field="barber_previous_option", default_value="q",
        ui_section=UI_SECTION_BARBER, ui_label="Previous option", linked_to="slot1",
        targets=(input_map_common_exact_names("DyeChangePreOption"),),
    ),
    _input_action_binding(
        field="barber_next_option", default_value="e",
        ui_section=UI_SECTION_BARBER, ui_label="Next option", linked_to="slot2",
        targets=(input_map_common_exact_names("DyeChangeNextOption"),),
    ),
    _input_action_binding(
        field="barber_rotation", default_value="shift",
        ui_section=UI_SECTION_BARBER, ui_label="Character rotation modifier", linked_to="",
        targets=(input_map_common_exact_names("DyeEnableCharacterRotation"),),
    ),
)
