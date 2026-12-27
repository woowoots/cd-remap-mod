"""Menu details and guide bindings."""

from ._catalog_common import (
    BindingSpec,
    KEY_UNIQUENESS_GROUP_MENU_ACTION,
    UI_SECTION_MENU_ACTION_KEYS,
    _input_action_binding,
    _keyboard_key_selector,
    _menu_action_slot_targets,
    input_map_common_exact_names,
)


MENU_DETAILS_BINDINGS: tuple[BindingSpec, ...] = (
    BindingSpec(
        "ui_details",
        source_key="u",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 7",
        default_value="u",
    ),
    _input_action_binding(
        field="details_guide", default_value="5",
        ui_section=UI_SECTION_MENU_ACTION_KEYS, ui_label="Details / guide", linked_to="",
        targets=(input_map_common_exact_names(
            "StatusDetailOpen", "SkillDetailOpen3", "ShowShipCrewList", "ManagementGuide",
        ),),
    ),
)
