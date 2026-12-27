from .types import BindingSpec, InputTarget, SourceFile, TagSelector, ValidationType


ALLOW_CUSTOMIZE_DEFAULTS = ("w", "a", "s", "d")

# Input-name substrings are partial matches; exact-name targets require equality.
def input_map_name_substrings(
    *input_name_substrings: str, ignore: bool = False
) -> InputTarget:
    return InputTarget(
        SourceFile.INPUTMAP,
        input_name_substrings=input_name_substrings,
        ignore=ignore,
    )


def input_map_common_name_substrings(
    *input_name_substrings: str, ignore: bool = False
) -> InputTarget:
    return InputTarget(
        SourceFile.INPUTMAP_COMMON,
        input_name_substrings=input_name_substrings,
        ignore=ignore,
    )


def input_map_exact_names(*names: str) -> InputTarget:
    return InputTarget(SourceFile.INPUTMAP, exact_input_names=names)


def input_map_common_exact_names(*names: str) -> InputTarget:
    return InputTarget(SourceFile.INPUTMAP_COMMON, exact_input_names=names)


ALL_INPUTMAP_ENTRIES = input_map_name_substrings()
ALL_INPUTMAP_COMMON_ENTRIES = input_map_common_name_substrings()

# These groups are used by validation to enforce uniqueness and disjointness.
KEY_UNIQUENESS_GROUP_MOVEMENT = "movement"
KEY_UNIQUENESS_GROUP_MENU_NAVIGATION = "menu_nav"
KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2 = "menu_nav2"
KEY_UNIQUENESS_GROUP_MENU_ACTION = "menu_action"
KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH = "pinball_claw_launch"

# Retained for compatibility; bindings now list conflicting groups explicitly.
ALL_OTHER_KEY_UNIQUENESS_GROUPS = ("*",)

# These are display labels consumed by the UI, not input-map sections.
UI_SECTION_MOVEMENT_KEYS = "Movement keys"
UI_SECTION_MENU_NAVIGATION = "Menu navigation"
UI_SECTION_MENU_NAVIGATION_2 = "Menu navigation 2"
UI_SECTION_MENU_ACTION_KEYS = "Menu action keys"
UI_SECTION_AXIOM_FORCE = "Axiom Force"
UI_SECTION_ENTER_GAME = "Enter game"
UI_SECTION_CURSOR = "Cursor"
UI_SECTION_HOUSING = "Housing"
UI_SECTION_TRADE = "Trader"
UI_SECTION_BARBER = "Barber"
UI_SECTION_PHOTO_MODE = "Photo Mode"
UI_SECTION_REMOTE_CONTROL = "Remote control"
UI_SECTION_GENERAL_MINIGAMES = "General minigames"
UI_SECTION_ROCK_PAPER_SCISSORS = "Rock paper scissors"
UI_SECTION_MILKING_COW = "Milking cow"
UI_SECTION_PINBALL = "Pinball"
UI_SECTION_CARD_MINIGAMES = "Card minigames"
UI_SECTION_MINIGAME_COMBINATIONS = "Minigame combinations"
UI_SECTION_CLAW_MACHINE = "Claw machine"
UI_SECTION_ARM_WRESTLING = "Arm wrestling"
UI_SECTION_FISHING = "Fishing"

# Housing-only layout subgroups within the Housing UI section.
HOUSING_UI_SUBGROUPS = {
    "Confirm, cancel and history": (
        "housing_place", "housing_cancel", "housing_mouse_close",
        "housing_undo", "housing_redo", "housing_revert",
    ),
    "Objects and placement": (
        "housing_placement_type", "housing_rotate_left", "housing_rotate_right",
        "housing_ctrl", "housing_register", "housing_delete", "housing_delete_key",
    ),
    "Building and demolition": (
        "housing_wall", "housing_roof", "housing_room_ceiling",
        "housing_paint_mode",
        "housing_demolition", "housing_group_demolition_modifier",
    ),
    "Navigation and menus": (
        "housing_menu", "housing_mode_change", "housing_change_house",
        "housing_up", "housing_down", "housing_category_previous", "housing_category_next",
        "housing_order", "housing_hide_filtered", "housing_info_previous", "housing_info_next",
    ),
    "Camera, floors and modifiers": (
        "housing_floor_up", "housing_floor_down", "housing_ceiling",
        "housing_camera_modifier", "housing_shift",
    ),
}

# Substring selectors below match the Name attribute of <Input> blocks.
_INPUTMAP_SLOT_NAME_SUBSTRINGS = ("Key_MiniGame", "Key_Housing")
# These common-map prompts let the player continue from the title or start offline.
_INPUTMAP_COMMON_ENTER_GAME_NAME_SUBSTRINGS = ("ContinueTitleView2", "StartGameOffLineMode2")
_INPUTMAP_MENU_LEFT_NAME_SUBSTRINGS = (
    "CameraMoveQ", "Key_PadLeftRight", "RemoteCatch_Housing_ControlRotation_Left",
)
_INPUTMAP_MENU_RIGHT_NAME_SUBSTRINGS = (
    "CameraMoveE", "Key_PadLeftRight", "RemoteCatch_Housing_ControlRotation_Right",
)
_INPUTMAP_COMMON_MENU_LEFT2_NAME_SUBSTRINGS = ("Left", "Prev", "MilkingCowLT")
_INPUTMAP_COMMON_MENU_RIGHT2_NAME_SUBSTRINGS = ("Right", "Next", "MilkingCowRT")

_all_input_map_targets = (
    ALL_INPUTMAP_ENTRIES,
    ALL_INPUTMAP_COMMON_ENTRIES,
)
_primary_menu_navigation_left_targets = (
    input_map_name_substrings(*_INPUTMAP_MENU_LEFT_NAME_SUBSTRINGS),
    input_map_common_name_substrings("MenuMoveLeft"),
)
_primary_menu_navigation_right_targets = (
    input_map_name_substrings(*_INPUTMAP_MENU_RIGHT_NAME_SUBSTRINGS),
    input_map_common_name_substrings("MenuMoveRight"),
)
_menu_navigation_2_left_targets = (
    input_map_common_name_substrings(*_INPUTMAP_COMMON_MENU_LEFT2_NAME_SUBSTRINGS),
)
_menu_navigation_2_right_targets = (
    input_map_common_name_substrings(*_INPUTMAP_COMMON_MENU_RIGHT2_NAME_SUBSTRINGS),
)
_menu_action_slot_targets = (
    input_map_name_substrings(*_INPUTMAP_SLOT_NAME_SUBSTRINGS),
    ALL_INPUTMAP_COMMON_ENTRIES,
)
_axiom_hold_delay_targets = (
    input_map_name_substrings("Key_Skill_11_Start"),
)
_enter_game_targets = (
    input_map_common_name_substrings(*_INPUTMAP_COMMON_ENTER_GAME_NAME_SUBSTRINGS),
)
_cursor_visibility_targets = (input_map_common_name_substrings("MouseCursorToggle"),)
_housing_demolition_targets = (
    input_map_name_substrings("VHousing_DemolishMode", "Key_Housing_DemolishPath"),
    input_map_common_name_substrings("VHousing_Demolish_UI", "HousingDemolishPath"),
)
_housing_ceiling_targets = (
    input_map_name_substrings("VHousing_Ceiling_Render_Released"),
    input_map_common_name_substrings("VHousing_CeilingToggle_UI"),
)
_housing_floor_up_targets = (
    input_map_name_substrings("VHousing_ChangeFloor_Up"),
    input_map_common_name_substrings("VHousing_Floor_Up_UI"),
)
_housing_floor_down_targets = (
    input_map_name_substrings("VHousing_ChangeFloor_Down"),
    input_map_common_name_substrings("VHousing_Floor_Down_UI"),
)
_trade_move_item_targets = (input_map_common_name_substrings("TradeManagementMoveItem1"),)
_trade_modifier_targets = (input_map_common_name_substrings("TradeShiftDownonce", "TradeShiftRelease"),)
_barber_focus_targets = (input_map_common_name_substrings("BarberToggleShowOnlyFocusCustomizing"),)

_keyboard_key_selector = TagSelector(tags=("Keyboard", "KeyboardMouse", "Mouse"), attribute="Key")
_keyboard_mouse_time_selector = TagSelector(tag="KeyboardMouse", attribute="Time")
_keyboard_mouse_key_selector = TagSelector(tag="KeyboardMouse", attribute="Key")
_cursor_combo_selector = TagSelector(tag="KeyboardMouse", values=("ctrl shift",))
_cursor_key2_selector = TagSelector(tag="KeyboardMouse", values=("rctrl",))
_housing_demolition_selector = TagSelector(tag="Keyboard", values=("k",))
_housing_ceiling_selector = TagSelector(tag="Keyboard", values=("insert",))
_housing_floor_up_selector = TagSelector(tag="Keyboard", values=("pageup",))
_housing_floor_down_selector = TagSelector(tag="Keyboard", values=("pagedown",))
_trade_move_item_selector = TagSelector(tag="KeyboardMouse", values=("space",))
_trade_modifier_selector = TagSelector(tag="KeyboardMouse", values=("shift",))
_barber_focus_selector = TagSelector(tag="KeyboardMouse", values=("z",))


def _input_action_binding(
    *,
    field: str,
    default_value: str,
    ui_section: str,
    ui_label: str,
    linked_to: str,
    targets: tuple[InputTarget, ...],
    allow_movement_keys: bool = False,
    alternative_group: str = "",
    key_uniqueness_group: str = "",
    disjoint_from_key_groups: tuple[str, ...] = (),
) -> BindingSpec:
    """Declare a targeted action whose default is also its original XML key."""
    return BindingSpec(
        field=field,
        targets=targets,
        selector=TagSelector(
            tags=("Keyboard", "KeyboardMouse"),
            values=(default_value,),
            token_values=True,
        ),
        key_uniqueness_group=key_uniqueness_group,
        disjoint_from_key_groups=(
            disjoint_from_key_groups
            if allow_movement_keys
            else (KEY_UNIQUENESS_GROUP_MOVEMENT, *disjoint_from_key_groups)
        ),
        extra_allowed_keys=("shift",) if default_value == "shift" else (),
        ui_section=ui_section,
        ui_label=ui_label,
        linked_to=linked_to,
        alternative_group=alternative_group,
        default_value=default_value,
    )


# Every configurable binding lives here; source scope, UI, and validation are
# properties of each entry, not separate "base" and "context" registries.
BINDINGS: tuple[BindingSpec, ...] = (
    # Movement keys
    BindingSpec(
        "up",
        source_key="w",
        targets=_all_input_map_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MOVEMENT,
        disjoint_from_key_groups=(
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
            KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ),
        ui_section=UI_SECTION_MOVEMENT_KEYS,
        ui_label="Up",
        default_value="w",
    ),
    BindingSpec(
        "down",
        source_key="s",
        targets=_all_input_map_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MOVEMENT,
        disjoint_from_key_groups=(
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
            KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ),
        ui_section=UI_SECTION_MOVEMENT_KEYS,
        ui_label="Down",
        default_value="s",
    ),
    BindingSpec(
        "left",
        source_key="a",
        targets=_all_input_map_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MOVEMENT,
        disjoint_from_key_groups=(
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
            KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ),
        ui_section=UI_SECTION_MOVEMENT_KEYS,
        ui_label="Left",
        default_value="a",
    ),
    BindingSpec(
        "right",
        source_key="d",
        targets=_all_input_map_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MOVEMENT,
        disjoint_from_key_groups=(
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
            KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ),
        ui_section=UI_SECTION_MOVEMENT_KEYS,
        ui_label="Right",
        default_value="d",
    ),
    # Primary menu navigation
    BindingSpec(
        "menu_left",
        source_key="q",
        targets=_primary_menu_navigation_left_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
        is_primary_customize_key_source=True,
        ui_section=UI_SECTION_MENU_NAVIGATION,
        ui_label="Left/Prev",
        default_value="q",
    ),
    BindingSpec(
        "menu_right",
        source_key="e",
        targets=_primary_menu_navigation_right_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
        is_primary_customize_key_source=True,
        ui_section=UI_SECTION_MENU_NAVIGATION,
        ui_label="Right/Next",
        default_value="e",
    ),
    # Secondary menu navigation
    BindingSpec(
        "menu_left2",
        source_key="z",
        targets=_menu_navigation_2_left_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
        disjoint_from_key_groups=(
            KEY_UNIQUENESS_GROUP_MOVEMENT,
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
            KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ),
        ui_section=UI_SECTION_MENU_NAVIGATION_2,
        ui_label="Left/Prev",
        default_value="z",
    ),
    BindingSpec(
        "menu_right2",
        source_key="c",
        targets=_menu_navigation_2_right_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
        disjoint_from_key_groups=(
            KEY_UNIQUENESS_GROUP_MOVEMENT,
            KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
            KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ),
        ui_section=UI_SECTION_MENU_NAVIGATION_2,
        ui_label="Right/Next",
        default_value="c",
    ),
    # Menu action slots
    BindingSpec(
        "slot1",
        source_key="q",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 1",
        default_value="q",
    ),
    BindingSpec(
        "slot2",
        source_key="e",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 2",
        default_value="e",
    ),
    BindingSpec(
        "slot3",
        source_key="r",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 3",
        default_value="r",
    ),
    BindingSpec(
        "slot4",
        source_key="f",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 4",
        default_value="f",
    ),
    BindingSpec(
        "slot5",
        source_key="t",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 5",
        default_value="t",
    ),
    BindingSpec(
        "slot6",
        source_key="g",
        targets=_menu_action_slot_targets,
        selector=_keyboard_key_selector,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_MENU_ACTION,
        ui_section=UI_SECTION_MENU_ACTION_KEYS,
        ui_label="Menu 6",
        default_value="g",
    ),
    # Standalone controls
    BindingSpec(
        "axiom_force_hold_delay",
        targets=_axiom_hold_delay_targets,
        selector=_keyboard_mouse_time_selector,
        validation=ValidationType.NON_NEGATIVE_FLOAT,
        ui_section=UI_SECTION_AXIOM_FORCE,
        ui_label="Activation Hold Delay (sec, 0 = disable)",
        ui_width=12,
        ui_entry_sticky="w",
        default_value="0.2",
    ),
    BindingSpec(
        "enter_game",
        targets=_enter_game_targets,
        selector=_keyboard_mouse_key_selector,
        ui_section=UI_SECTION_ENTER_GAME,
        ui_label="Press to continue / enter game",
        ui_width=12,
        ui_entry_sticky="w",
        default_value="a",
    ),
    BindingSpec(
        "cursor_toggle",
        targets=_cursor_visibility_targets,
        selector=_cursor_combo_selector,
        validation=ValidationType.KEY_COMBO,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT, KEY_UNIQUENESS_GROUP_MENU_ACTION, KEY_UNIQUENESS_GROUP_MENU_NAVIGATION, KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2),
        extra_allowed_keys=("shift",),
        ui_section=UI_SECTION_CURSOR,
        ui_label="Cursor visibility — Key 1 (combo)",
        alternative_group="Cursor visibility",
        default_value="ctrl shift",
    ),
    BindingSpec(
        "cursor_toggle_key2",
        targets=_cursor_visibility_targets,
        selector=_cursor_key2_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT, KEY_UNIQUENESS_GROUP_MENU_ACTION, KEY_UNIQUENESS_GROUP_MENU_NAVIGATION, KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2),
        ui_section=UI_SECTION_CURSOR,
        ui_label="Cursor visibility — Key 2",
        alternative_group="Cursor visibility",
        default_value="rctrl",
    ),
    # Housing controls
    BindingSpec(
        "housing_demolition",
        targets=_housing_demolition_targets,
        selector=_housing_demolition_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Demolition / path demolition",
        default_value="k",
    ),
    BindingSpec(
        "housing_ceiling",
        targets=_housing_ceiling_targets,
        selector=_housing_ceiling_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Ceiling visibility",
        default_value="insert",
    ),
    BindingSpec(
        "housing_floor_up",
        targets=_housing_floor_up_targets,
        selector=_housing_floor_up_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Floor up",
        default_value="pageup",
    ),
    BindingSpec(
        "housing_floor_down",
        targets=_housing_floor_down_targets,
        selector=_housing_floor_down_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Floor down",
        default_value="pagedown",
    ),
    BindingSpec(
        "housing_undo",
        targets=(input_map_exact_names("VHousing_EditAction_Undo"),),
        selector=TagSelector(tag="Keyboard", values=("ctrl z",)),
        validation=ValidationType.KEY_COMBO,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Undo (combo)",
        default_value="ctrl z",
    ),
    BindingSpec(
        "housing_redo",
        targets=(input_map_exact_names("VHousing_EditAction_Redo"),),
        selector=TagSelector(tag="Keyboard", values=("ctrl y",)),
        validation=ValidationType.KEY_COMBO,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Redo (combo)",
        default_value="ctrl y",
    ),
    # Primary trader and barber controls
    BindingSpec(
        "trade_move_item",
        targets=_trade_move_item_targets,
        selector=_trade_move_item_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer item",
        default_value="space",
    ),
    BindingSpec(
        "trade_modifier",
        targets=_trade_modifier_targets,
        selector=_trade_modifier_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer modifier",
        default_value="shift",
    ),
    BindingSpec(
        "barber_focus",
        targets=_barber_focus_targets,
        selector=_barber_focus_selector,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT, KEY_UNIQUENESS_GROUP_MENU_ACTION, KEY_UNIQUENESS_GROUP_MENU_NAVIGATION),
        ui_section=UI_SECTION_BARBER,
        ui_label="Focused customization",
        default_value="z",
    ),

    # Named input actions use the same binding type, with narrower XML targets.
    # Trader
    _input_action_binding(
        field="trade_move_two", default_value="e",
        ui_section=UI_SECTION_TRADE, ui_label="Transfer multiple items", linked_to="slot2",
        targets=(input_map_common_exact_names("TradeManagementMoveItem2"),),
    ),
    _input_action_binding(
        field="trade_move_all", default_value="r",
        ui_section=UI_SECTION_TRADE, ui_label="Transfer all items", linked_to="slot3",
        targets=(input_map_common_exact_names("TradeManagementMoveItemAll"),),
    ),
    _input_action_binding(
        field="trade_filter", default_value="r",
        ui_section=UI_SECTION_TRADE, ui_label="World map filter", linked_to="slot3",
        targets=(input_map_common_exact_names("TradeManagementSetWorldMapFilter"),),
    ),
    _input_action_binding(
        field="trade_previous", default_value="z",
        ui_section=UI_SECTION_TRADE, ui_label="Previous inventory", linked_to="menu_left2",
        targets=(input_map_common_exact_names("TradeManagementMovePrevInventory"),),
    ),
    _input_action_binding(
        field="trade_next", default_value="c",
        ui_section=UI_SECTION_TRADE, ui_label="Next inventory", linked_to="menu_right2",
        targets=(input_map_common_exact_names("TradeManagementMoveNextInventory"),),
    ),
    _input_action_binding(
        field="trade_close", default_value="mouseX1",
        ui_section=UI_SECTION_TRADE, ui_label="Close trade", linked_to="",
        targets=(input_map_common_exact_names("TradeManagementMouseClose"),),
    ),

    # Barber and DyeView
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

    # Photo Mode
    _input_action_binding(
        field="photo_precision_move", default_value="shift",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="Precision movement", linked_to="",
        targets=(input_map_common_exact_names("PhotoModeCameraPrecisionMove"),),
    ),
    _input_action_binding(
        field="photo_hide_ui", default_value="t",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="Hide UI", linked_to="slot5",
        targets=(input_map_common_exact_names("PhotoModeHideAll"),),
    ),
    _input_action_binding(
        field="photo_toggle_options", default_value="x",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="Show / hide options", linked_to="",
        targets=(input_map_common_exact_names("PhotoModeShowHideOption"),),
    ),
    _input_action_binding(
        field="photo_capture", default_value="r",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="Capture", linked_to="slot3",
        targets=(input_map_common_exact_names("PhotoModeCapture"),),
    ),
    _input_action_binding(
        field="photo_fov_up", default_value="e",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="FOV +", linked_to="menu_right",
        targets=(input_map_common_exact_names("PhotoModeCameraFovUp"),),
    ),
    _input_action_binding(
        field="photo_fov_down", default_value="q",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="FOV -", linked_to="menu_left",
        targets=(input_map_common_exact_names("PhotoModeCameraFovDown"),),
    ),
    _input_action_binding(
        field="photo_previous_option", default_value="z",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="Previous option", linked_to="menu_left2",
        targets=(input_map_common_exact_names("PhotoModeSelectPrev"),),
    ),
    _input_action_binding(
        field="photo_next_option", default_value="c",
        ui_section=UI_SECTION_PHOTO_MODE, ui_label="Next option", linked_to="menu_right2",
        targets=(input_map_common_exact_names("PhotoModeSelectNext"),),
    ),

    # Remote control
    BindingSpec(
        "remote_precision",
        targets=(input_map_exact_names("RemoteCatch_ControlPosition_Precision"),),
        selector=TagSelector(tag="KeyboardMouse", names=("OverrideKey1",), values=("ctrl",)),
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Precision control — Key 1",
        alternative_group="Precision control",
        default_value="ctrl",
    ),
    BindingSpec(
        "remote_precision_key2",
        targets=(input_map_exact_names("RemoteCatch_ControlPosition_Precision"),),
        selector=TagSelector(tag="KeyboardMouse", names=("OverrideKey2",), values=("mouseX1",)),
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Precision control — Key 2",
        alternative_group="Precision control",
        default_value="mouseX1",
    ),
    _input_action_binding(
        field="remote_pull", default_value="mouseL",
        ui_section=UI_SECTION_REMOTE_CONTROL, ui_label="Pull", linked_to="",
        targets=(input_map_exact_names("RemoteCatch_ControlPosition_Pull"),),
    ),
    _input_action_binding(
        field="remote_push", default_value="mouseR",
        ui_section=UI_SECTION_REMOTE_CONTROL, ui_label="Push", linked_to="",
        targets=(input_map_exact_names("RemoteCatch_ControlPosition_Push"),),
    ),
    BindingSpec(
        "remote_rotation_x",
        targets=(input_map_exact_names("RemoteCatch_ControlRotation_UI"),),
        selector=TagSelector(
            tag="KeyboardMouse",
            values=("mouseWheel ctrl",),
        ),
        validation=ValidationType.KEY_COMBO,
        extra_allowed_keys=("mouseWheel",),
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Rotation X (horizontal)",
        default_value="ctrl mouseWheel",
    ),
    BindingSpec(
        "remote_rotation_y",
        targets=(input_map_exact_names("RemoteCatch_ControlRotation_UI"),),
        selector=TagSelector(
            tag="KeyboardMouse",
            values=("mouseWheel",),
        ),
        extra_allowed_keys=("mouseWheel",),
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Rotation Y (vertical)",
        default_value="mouseWheel",
    ),

    # Housing
    _input_action_binding(
        field="housing_wall", default_value="home",
        ui_section=UI_SECTION_HOUSING, ui_label="Wall mode", linked_to="",
        targets=(
            input_map_exact_names("VHousing_HomePressed", "VHousing_HomeReleased"),
            input_map_common_exact_names("VHousing_WallMode_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_ctrl", default_value="ctrl",
        ui_section=UI_SECTION_HOUSING, ui_label="Pick / object rotation modifier", linked_to="",
        targets=(
            input_map_exact_names("VHousing_CtrlPressed", "VHousing_CtrlReleased", "Key_Housing_Pick",
                                              "VHousing_CursorObject_Rotate"),
            input_map_common_exact_names("VHousing_ObjectRotate_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_shift", default_value="shift",
        ui_section=UI_SECTION_HOUSING, ui_label="Shift modifier", linked_to="",
        targets=(input_map_exact_names("VHousing_ShiftPressed", "VHousing_ShiftReleased"),),
    ),
    _input_action_binding(
        field="housing_info_previous", default_value="[",
        ui_section=UI_SECTION_HOUSING, ui_label="Previous object information", linked_to="",
        targets=(input_map_exact_names("VHousing_ObjectInfoPrev"),),
    ),
    _input_action_binding(
        field="housing_info_next", default_value="]",
        ui_section=UI_SECTION_HOUSING, ui_label="Next object information", linked_to="",
        targets=(input_map_exact_names("VHousing_ObjectInfoNext"),),
    ),
    _input_action_binding(
        field="housing_delete_key", default_value="delete",
        ui_section=UI_SECTION_HOUSING, ui_label="Delete key", linked_to="",
        targets=(input_map_exact_names("VHousing_DeleteReleased"),),
    ),
    _input_action_binding(
        field="housing_cancel", default_value="escape",
        ui_section=UI_SECTION_HOUSING, ui_label="Cancel / close", linked_to="",
        targets=(
            input_map_exact_names("VHousing_EscapeReleased", "VHousing_Selected_Cancel_Released",
                                              "Key_Housing_Cancel", "Housing_Demolish_Cancel"),
            input_map_common_exact_names("CloseHousing", "VHousing_Cancel_UI", "HousingDemolishCancel",
                                                     "VHousing_Legacy_Cancel_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_mouse_close", default_value="mouseX1",
        ui_section=UI_SECTION_HOUSING, ui_label="Close housing (mouse)", linked_to="",
        targets=(input_map_common_exact_names("MouseCloseHousing"),),
    ),
    _input_action_binding(
        field="housing_delete", default_value="f",
        ui_section=UI_SECTION_HOUSING, ui_label="Delete / inventory", linked_to="slot4",
        targets=(
            input_map_exact_names("VHousing_Selected_Delete_Released", "Key_Housing_PushInventory"),
            input_map_common_exact_names("VHousing_Delete_UI", "VHousing_Legacy_Delete_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_mode_change", default_value="x",
        ui_section=UI_SECTION_HOUSING, ui_label="Change housing mode", linked_to="",
        targets=(input_map_common_exact_names("HousingModeChange"),),
    ),
    _input_action_binding(
        field="housing_up", default_value="up",
        ui_section=UI_SECTION_HOUSING, ui_label="Up arrow action", linked_to="",
        targets=(input_map_exact_names("VHousing_UpDownOnce"),),
    ),
    _input_action_binding(
        field="housing_down", default_value="down",
        ui_section=UI_SECTION_HOUSING, ui_label="Down arrow action", linked_to="",
        targets=(input_map_exact_names("VHousing_DownDownOnce"),),
    ),
    _input_action_binding(
        field="housing_paint_mode", default_value="end",
        ui_section=UI_SECTION_HOUSING, ui_label="Paint fill mode / brush size", linked_to="",
        targets=(
            input_map_exact_names("VHousing_PaintFillModeChange", "Key_Housing_ChangeBrushSize"),
            input_map_common_exact_names("VHousing_PaintFillModeChange_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_register", default_value="u",
        ui_section=UI_SECTION_HOUSING, ui_label="Register object", linked_to="",
        targets=(input_map_common_exact_names("HousingRegisterObject"),),
    ),
    _input_action_binding(
        field="housing_room_ceiling", default_value="c",
        ui_section=UI_SECTION_HOUSING, ui_label="Room ceiling", linked_to="",
        targets=(input_map_common_exact_names("VHousing_RoomCeiling_UI"),),
    ),
    _input_action_binding(
        field="housing_place", default_value="space",
        ui_section=UI_SECTION_HOUSING, ui_label="Place / confirm", linked_to="",
        targets=(
            input_map_exact_names("VHousing_Selected_Place_Pressed", "VHousing_Selected_Place_Released",
                                              "Key_Housing_Confirm", "Key_Housing_PlacePath"),
            input_map_common_exact_names("VHousing_Legacy_Apply_UI", "UseItem4", "ChangeHouse"),
        ),
    ),
    _input_action_binding(
        field="housing_menu", default_value="r",
        ui_section=UI_SECTION_HOUSING, ui_label="Open menu", linked_to="slot3",
        targets=(
            input_map_exact_names("Key_Housing_OpenMenu"),
            input_map_common_exact_names("InstallOpenMenu_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_revert", default_value="r",
        ui_section=UI_SECTION_HOUSING,
        ui_label="Revert housing changes (confirmation)",
        linked_to="slot3",
        targets=(input_map_common_exact_names("HousingConfirmModalRevert"),),
    ),
    _input_action_binding(
        field="housing_change_house", default_value="f1",
        ui_section=UI_SECTION_HOUSING, ui_label="Change house", linked_to="",
        targets=(
            input_map_exact_names("Key_Housing_ChangeHouse"),
            input_map_common_exact_names("InstallChangeHouse_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_roof", default_value="tab",
        ui_section=UI_SECTION_HOUSING, ui_label="Roof mode", linked_to="",
        targets=(
            input_map_exact_names("Key_Housing_OpenRoofMode"),
            input_map_common_exact_names("HousingOpenRoofMode"),
        ),
    ),
    _input_action_binding(
        field="housing_rotate_left", default_value="q",
        ui_section=UI_SECTION_HOUSING, ui_label="Rotate / previous room", linked_to="menu_left",
        targets=(
            input_map_exact_names("VHousing_Rotate_Left_Released", "Key_Housing_SwitchHousingRoom",
                                              "RemoteCatch_Housing_ControlRotation_Left", "RemoteCatch_Housing_ControlRotation_UI"),
            input_map_common_exact_names("HousingSwitchRoom", "VHousing_Legacy_ObjectRotate_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_rotate_right", default_value="e",
        ui_section=UI_SECTION_HOUSING, ui_label="Rotate / next room", linked_to="menu_right",
        targets=(
            input_map_exact_names("VHousing_Rotate_Right_Released", "Key_Housing_SwitchHousingRoom",
                                              "RemoteCatch_Housing_ControlRotation_Right", "RemoteCatch_Housing_ControlRotation_UI"),
            input_map_common_exact_names("HousingSwitchRoom", "VHousing_Legacy_ObjectRotate_UI"),
        ),
    ),
    _input_action_binding(
        field="housing_category_previous", default_value="z",
        ui_section=UI_SECTION_HOUSING, ui_label="Previous category", linked_to="menu_left2",
        targets=(input_map_common_exact_names("HousingCategoryPrev"),),
    ),
    _input_action_binding(
        field="housing_category_next", default_value="c",
        ui_section=UI_SECTION_HOUSING, ui_label="Next category", linked_to="menu_right2",
        targets=(input_map_common_exact_names("HousingCategoryNext"),),
    ),
    _input_action_binding(
        field="housing_order", default_value="g",
        ui_section=UI_SECTION_HOUSING, ui_label="Change order / category", linked_to="slot6",
        targets=(input_map_common_exact_names("HousingChangeOrder", "VHousing_CategoryChange_UI"),),
    ),
    _input_action_binding(
        field="housing_placement_type", default_value="t",
        ui_section=UI_SECTION_HOUSING, ui_label="Change placement type", linked_to="slot5",
        targets=(input_map_common_exact_names("HousingChangePlacementType"),),
    ),
    _input_action_binding(
        field="housing_hide_filtered", default_value="h",
        ui_section=UI_SECTION_HOUSING, ui_label="Hide filtered objects", linked_to="",
        targets=(input_map_common_exact_names("HousingHideFilteredObject"),),
    ),
    _input_action_binding(
        field="housing_camera_modifier", default_value="lshift",
        ui_section=UI_SECTION_HOUSING, ui_label="Camera rotation modifier", linked_to="",
        targets=(input_map_exact_names("RemoteCatch_Housing_ControlRotateCamera_UI"),),
    ),
    _input_action_binding(
        field="housing_group_demolition_modifier", default_value="lshift",
        ui_section=UI_SECTION_HOUSING, ui_label="Group demolition modifier", linked_to="",
        targets=(input_map_common_exact_names("VHousing_Demolish_Group_UI"),),
    ),

    # Keep the existing field name for saved layouts.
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

    # General minigames
    _input_action_binding(
        field="minigame_start", default_value="e",
        ui_section=UI_SECTION_GENERAL_MINIGAMES, ui_label="Start / Bet", linked_to="",
        targets=(input_map_common_exact_names(
            "MiniGameInput_APress", "MiniGameInput_ARelease",
            "CardMiniGameButtonA", "CardMiniGameButtonAPress", "CardMiniGameButtonA2",
        ),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="minigame_instructions", default_value="z",
        ui_section=UI_SECTION_GENERAL_MINIGAMES,
        ui_label="Instructions / card combinations", linked_to="",
        targets=(input_map_common_exact_names("CardCombinationPress2"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="minigame_leaderboard", default_value="x",
        ui_section=UI_SECTION_GENERAL_MINIGAMES, ui_label="Leaderboard / scores", linked_to="",
        targets=(input_map_common_exact_names("MiniGameOpenLeaderboard"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="minigame_cancel", default_value="escape",
        ui_section=UI_SECTION_GENERAL_MINIGAMES, ui_label="Cancel / Stop", linked_to="",
        targets=(input_map_common_exact_names("FishingEndButton", "MilkingCowEndButton"),),
        allow_movement_keys=True,
    ),

    # Milking cow
    _input_action_binding(
        field="milking_left", default_value="z",
        ui_section=UI_SECTION_MILKING_COW, ui_label="Left", linked_to="menu_left2",
        targets=(input_map_common_exact_names("MilkingCowLTDownOnce", "MilkingCowLTRelease"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="milking_right", default_value="c",
        ui_section=UI_SECTION_MILKING_COW, ui_label="Right", linked_to="menu_right2",
        targets=(input_map_common_exact_names("MilkingCowRTDownOnce", "MilkingCowRTRelease"),),
        allow_movement_keys=True,
    ),

    # Pinball
    _input_action_binding(
        field="pinball_left", default_value="z",
        ui_section=UI_SECTION_PINBALL, ui_label="Left flipper — Key 1", linked_to="menu_left2",
        targets=(
            input_map_common_exact_names("GimmickInput_PinballLeftDownOnce", "GimmickInput_PinballLeftRelease"),
        ),
        allow_movement_keys=True,
        alternative_group="Left flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_left_key2", default_value="mouseL",
        ui_section=UI_SECTION_PINBALL, ui_label="Left flipper — Key 2", linked_to="",
        targets=(input_map_common_exact_names(
            "GimmickInput_PinballLeftDownOnce", "GimmickInput_PinballLeftRelease",
        ),),
        allow_movement_keys=True,
        alternative_group="Left flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_right", default_value="/",
        ui_section=UI_SECTION_PINBALL, ui_label="Right flipper — Key 1", linked_to="",
        targets=(
            input_map_common_exact_names("GimmickInput_PinballRightDownOnce", "GimmickInput_PinballRightRelease"),
        ),
        allow_movement_keys=True,
        alternative_group="Right flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_right_key2", default_value="mouseR",
        ui_section=UI_SECTION_PINBALL, ui_label="Right flipper — Key 2", linked_to="",
        targets=(input_map_common_exact_names(
            "GimmickInput_PinballRightDownOnce", "GimmickInput_PinballRightRelease",
        ),),
        allow_movement_keys=True,
        alternative_group="Right flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_launch", default_value="space",
        ui_section=UI_SECTION_PINBALL, ui_label="Launch", linked_to="",
        targets=(
            input_map_common_exact_names("GimmickInput_PinballLauchDownOnce", "GimmickInput_PinballLauchRelease"),
        ),
        allow_movement_keys=True,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,
    ),
    _input_action_binding(
        field="claw_shake", default_value="x",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Shake", linked_to="",
        targets=(input_map_common_exact_names("GimmickInput_PinballShakeDownOnce"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),

    # Card minigames
    _input_action_binding(
        field="card_view_hand", default_value="q",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="View hand", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGamePressLB"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_check", default_value="w",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Check", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonRB"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_all_in", default_value="d",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="All-in", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonRT"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_half_raise", default_value="t",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Half-raise", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonX", "CardMiniGamePressLSRS"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_raise", default_value="space",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Raise", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonY", "CardMiniGameButtonYPress"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_fold", default_value="escape",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Fold", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonB", "CardMiniGameButtonB2"),),
        allow_movement_keys=True,
    ),

    # Claw machine
    _input_action_binding(
        field="claw_a", default_value="1",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Bet amount 1", linked_to="",
        targets=(input_map_common_exact_names("ClawMachineMiniGameButtonA"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="claw_x", default_value="2",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Bet amount 2", linked_to="",
        targets=(input_map_common_exact_names("ClawMachineMiniGameButtonX"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="claw_y", default_value="3",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Bet amount 3", linked_to="",
        targets=(input_map_common_exact_names("ClawMachineMiniGameButtonY"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),

    # Arm wrestling
    _input_action_binding(
        field="arm_wrestling_strength", default_value="e",
        ui_section=UI_SECTION_ARM_WRESTLING, ui_label="Increase strength", linked_to="",
        targets=(
            input_map_exact_names("Key_MiniGame_X", "Key_MiniGame_Press_X", "Key_MiniGame_Release_X"),
            input_map_common_exact_names("ArmWrestlingIncreaseStrength"),
        ),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="arm_wrestling_qte", default_value="r",
        ui_section=UI_SECTION_ARM_WRESTLING, ui_label="Quick-time action", linked_to="",
        targets=(input_map_common_exact_names("ArmWrestling_QTEPadADown"),),
        allow_movement_keys=True,
    ),

    # Fishing
    _input_action_binding(
        field="fishing_reel", default_value="space",
        ui_section=UI_SECTION_FISHING, ui_label="Reel", linked_to="",
        targets=(input_map_common_exact_names("FishingReelPress"),),
        allow_movement_keys=True,
    ),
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
