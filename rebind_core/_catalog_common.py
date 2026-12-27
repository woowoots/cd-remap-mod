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

_keyboard_key_selector = TagSelector(tags=("Keyboard", "KeyboardMouse", "Mouse"), attribute="Key")
_keyboard_mouse_time_selector = TagSelector(tag="KeyboardMouse", attribute="Time")
_keyboard_mouse_key_selector = TagSelector(tag="KeyboardMouse", attribute="Key")
_cursor_combo_selector = TagSelector(tag="KeyboardMouse", values=("ctrl shift",))
_cursor_key2_selector = TagSelector(tag="KeyboardMouse", values=("rctrl",))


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



