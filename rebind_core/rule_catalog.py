"""Compatibility facade and canonical ordered binding registry."""

from ._catalog_common import (
    ALLOW_CUSTOMIZE_DEFAULTS,
    ALL_INPUTMAP_COMMON_ENTRIES,
    ALL_INPUTMAP_ENTRIES,
    ALL_OTHER_KEY_UNIQUENESS_GROUPS,
    BindingSpec,
    HOUSING_UI_SUBGROUPS,
    InputTarget,
    KEY_UNIQUENESS_GROUP_MENU_ACTION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,
    SourceFile,
    TagSelector,
    UI_SECTION_ARM_WRESTLING,
    UI_SECTION_AXIOM_FORCE,
    UI_SECTION_BARBER,
    UI_SECTION_CARD_MINIGAMES,
    UI_SECTION_CLAW_MACHINE,
    UI_SECTION_CURSOR,
    UI_SECTION_ENTER_GAME,
    UI_SECTION_FISHING,
    UI_SECTION_GENERAL_MINIGAMES,
    UI_SECTION_HOUSING,
    UI_SECTION_MENU_ACTION_KEYS,
    UI_SECTION_MENU_NAVIGATION,
    UI_SECTION_MENU_NAVIGATION_2,
    UI_SECTION_MILKING_COW,
    UI_SECTION_MINIGAME_COMBINATIONS,
    UI_SECTION_MOVEMENT_KEYS,
    UI_SECTION_PHOTO_MODE,
    UI_SECTION_PINBALL,
    UI_SECTION_REMOTE_CONTROL,
    UI_SECTION_ROCK_PAPER_SCISSORS,
    UI_SECTION_TRADE,
    ValidationType,
    input_map_common_exact_names,
    input_map_common_name_substrings,
    input_map_exact_names,
    input_map_name_substrings,
)
from .catalog_base import CORE_BINDINGS
from .catalog_trader import TRADER_BINDINGS, TRADER_PRIMARY_BINDINGS
from .catalog_barber import BARBER_BINDINGS
from .catalog_photo_mode import PHOTO_MODE_BINDINGS
from .catalog_remote_control import REMOTE_CONTROL_BINDINGS
from .catalog_housing import HOUSING_BINDINGS
from .catalog_menu_details import MENU_DETAILS_BINDINGS
from .catalog_minigames import MINIGAME_BINDINGS

# Transformation precedence follows the order of the canonical registry.
BINDINGS: tuple[BindingSpec, ...] = (
    *CORE_BINDINGS,
    *TRADER_PRIMARY_BINDINGS,
    *TRADER_BINDINGS,
    *BARBER_BINDINGS,
    *PHOTO_MODE_BINDINGS,
    *REMOTE_CONTROL_BINDINGS,
    *HOUSING_BINDINGS,
    *MENU_DETAILS_BINDINGS,
    *MINIGAME_BINDINGS,
)

# Preserve the public defaults order; every value still comes from BINDINGS.
_CORE_DEFAULT_FIELD_ORDER = (
    "up", "down", "left", "right",
    "menu_left", "menu_right",
    "slot1", "slot2", "slot3", "slot4", "slot5", "slot6",
    "axiom_force_hold_delay", "enter_game", "menu_left2", "menu_right2",
    "cursor_toggle", "cursor_toggle_key2",
    "housing_demolition", "housing_ceiling", "housing_floor_up", "housing_floor_down",
    "housing_undo", "housing_redo",
    "trade_move_item", "trade_modifier", "barber_focus",
    "photo_precision_move", "photo_hide_ui", "photo_toggle_options", "photo_capture",
    "photo_fov_up", "photo_fov_down", "photo_previous_option", "photo_next_option",
    "remote_precision", "remote_precision_key2", "remote_pull", "remote_push",
    "remote_rotation_x", "remote_rotation_y",
)
_BINDINGS_BY_FIELD = {binding.field: binding for binding in BINDINGS}
DEFAULTS: dict[str, str] = {
    field: _BINDINGS_BY_FIELD[field].default_value
    for field in (
        *_CORE_DEFAULT_FIELD_ORDER,
        *(binding.field for binding in BINDINGS if binding.field not in _CORE_DEFAULT_FIELD_ORDER),
    )
}
BINDING_RULE_SPECS = BINDINGS
KEY_RULE_SPECS = BINDINGS

__all__ = [
    "ALL_OTHER_KEY_UNIQUENESS_GROUPS",
    "ALLOW_CUSTOMIZE_DEFAULTS",
    "ALL_INPUTMAP_COMMON_ENTRIES",
    "BINDINGS",
    "BINDING_RULE_SPECS",
    "DEFAULTS",
    "KEY_UNIQUENESS_GROUP_MENU_ACTION",
    "KEY_UNIQUENESS_GROUP_MENU_NAVIGATION",
    "KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2",
    "KEY_UNIQUENESS_GROUP_MOVEMENT",
    "HOUSING_UI_SUBGROUPS",
    "KEY_RULE_SPECS",
    "ALL_INPUTMAP_ENTRIES",
    "UI_SECTION_ARM_WRESTLING",
    "UI_SECTION_AXIOM_FORCE",
    "UI_SECTION_BARBER",
    "UI_SECTION_CARD_MINIGAMES",
    "UI_SECTION_CLAW_MACHINE",
    "UI_SECTION_CURSOR",
    "UI_SECTION_ENTER_GAME",
    "UI_SECTION_FISHING",
    "UI_SECTION_HOUSING",
    "UI_SECTION_MENU_ACTION_KEYS",
    "UI_SECTION_MENU_NAVIGATION",
    "UI_SECTION_MENU_NAVIGATION_2",
    "UI_SECTION_MILKING_COW",
    "UI_SECTION_GENERAL_MINIGAMES",
    "UI_SECTION_MINIGAME_COMBINATIONS",
    "UI_SECTION_MOVEMENT_KEYS",
    "UI_SECTION_PINBALL",
    "UI_SECTION_PHOTO_MODE",
    "UI_SECTION_REMOTE_CONTROL",
    "UI_SECTION_ROCK_PAPER_SCISSORS",
    "UI_SECTION_TRADE",
    "input_map_name_substrings",
    "input_map_common_name_substrings",
    "input_map_common_exact_names",
    "input_map_exact_names",
]
