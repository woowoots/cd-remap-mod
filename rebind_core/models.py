
from dataclasses import dataclass, field as dc_field
from enum import Enum

DEFAULTS = {
    "up": "w",
    "down": "s",
    "left": "a",
    "right": "d",
    "menu_left": "q",
    "menu_right": "e",
    "slot1": "q",
    "slot2": "e",
    "slot3": "r",
    "slot4": "f",
    "slot5": "t",
    "slot6": "g",
    "axiom_force_hold_delay": "0.2",
    "enter_game": "a",
    "menu_left2": "z",
    "menu_right2": "c",
    "cursor_toggle": "ctrl shift",
    "cursor_toggle_key2": "rctrl",
    "housing_demolition": "k",
    "housing_ceiling": "insert",
    "housing_floor_up": "pageup",
    "housing_floor_down": "pagedown",
    "housing_undo": "ctrl z",
    "housing_redo": "ctrl y",
    "housing_fill_path": "lshift mouseL",
    "trade_move_item": "space",
    "trade_modifier": "shift",
    "barber_focus": "z",
}

ALLOW_CUSTOMIZE_DEFAULTS = ("w", "a", "s", "d")



class ValidationType(str, Enum):

    ALLOWED_KEY = "allowed_key"
    KEY_COMBO = "key_combo"
    NON_NEGATIVE_FLOAT = "non_negative_float"


class SourceFile(str, Enum):

    INPUTMAP = "inputmap"
    INPUTMAP_COMMON = "inputmap_common"


@dataclass(frozen=True)
class RuleTarget:

    source_file: SourceFile
    markers: tuple[str, ...] = ()
    ignore: bool = False
    exact_names: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuleSelector:

    tag: str = ""
    tags: tuple[str, ...] = ()
    names: tuple[str, ...] = ()
    attribute: str = "Key"
    values: tuple[str, ...] = ()
    token_values: bool = False


def input_map(*markers: str, ignore: bool = False) -> RuleTarget:
    return RuleTarget(SourceFile.INPUTMAP, markers=markers, ignore=ignore)


def input_map_common(*markers: str, ignore: bool = False) -> RuleTarget:
    return RuleTarget(SourceFile.INPUTMAP_COMMON, markers=markers, ignore=ignore)


def input_map_names(*names: str) -> RuleTarget:
    return RuleTarget(SourceFile.INPUTMAP, exact_names=names)


def input_map_common_names(*names: str) -> RuleTarget:
    return RuleTarget(SourceFile.INPUTMAP_COMMON, exact_names=names)


INPUT_GLOBAL = input_map()
COMMON_GLOBAL = input_map_common()

GROUP_MOVEMENT = "movement"
GROUP_MENU_NAV = "menu_nav"
GROUP_MENU_NAV2 = "menu_nav2"
GROUP_MENU_ACTION = "menu_action"

ALL_GROUPS = ("*",)


@dataclass(frozen=True)
class RuleSpec:

    field: str
    source_key: str = ""
    targets: tuple[RuleTarget, ...] = ()
    selector: RuleSelector = dc_field(default_factory=RuleSelector)
    validation: ValidationType = ValidationType.ALLOWED_KEY
    unique_group: str = ""
    primary_customize_marker: bool = False
    ui_section: str = ""
    ui_label: str = ""
    ui_width: int = 8
    ui_entry_sticky: str = ""
    extra_allowed_keys: tuple[str, ...] = ()
    isolated_from_groups: tuple[str, ...] = ()
    linked_to: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.isolated_from_groups, tuple) or any(
            not isinstance(group, str) or not group for group in self.isolated_from_groups
        ):
            raise TypeError(
                f"'{self.field}' isolated_from_groups must be a tuple of group names; "
                "use (GROUP_MOVEMENT,) for one group."
            )

SECTION_MOVEMENT = "Movement keys"
SECTION_MENU_NAV = "Menu navigation"
SECTION_MENU_NAV2 = "Menu navigation 2"
SECTION_MENU_ACTION = "Menu action keys"
SECTION_ENTER_GAME = "Enter game"
SECTION_CURSOR = "Cursor"
SECTION_HOUSING = "Housing"
SECTION_TRADE = "Trader"
SECTION_BARBER = "Barber"
SECTION_MINIGAME = "General minigames"
SECTION_ROCK_PAPER = "Rock paper scissors"
SECTION_MILKING = "Milking cow"
SECTION_PINBALL = "Pinball"
SECTION_CARD = "Card minigames"
SECTION_MINIGAME_COMBINATIONS = "Minigame combinations"
SECTION_CLAW = "Claw machine"
SECTION_ARM_WRESTLING = "Arm wrestling"
SECTION_FISHING = "Fishing"

HOUSING_UI_GROUPS = {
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
        "housing_paint_mode", "housing_fill_path",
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


_MENU_SLOT_MARKERS = ("Key_MiniGame", "Key_Housing")
_ENTER_GAME_TO_MENU_MARKERS = ("ContinueTitleView2", "StartGameOffLineMode2")
_MENU_LEFT_MARKERS= ("CameraMoveQ", "Key_PadLeftRight", "RemoteCatch_Housing_ControlRotation_Left")
_MENU_RIGHT_MARKERS = ("CameraMoveE", "Key_PadLeftRight", "RemoteCatch_Housing_ControlRotation_Right")
_MENU_LEFT2_MARKERS = ("Left", "Prev", "MilkingCowLT")
_MENU_RIGHT2_MARKERS = ("Right", "Next", "MilkingCowRT")

_generic_global = (
    INPUT_GLOBAL, 
    COMMON_GLOBAL,
)
_menu_left = (
    input_map(*_MENU_LEFT_MARKERS), 
    input_map_common("MenuMoveLeft"),
)
_menu_right = (
    input_map(*_MENU_RIGHT_MARKERS), 
    input_map_common("MenuMoveRight"),
)
_menu_left2 = (
    input_map(ignore=True),
    input_map_common(*_MENU_LEFT2_MARKERS),
)
_menu_right2 = (
    input_map(ignore=True),
    input_map_common(*_MENU_RIGHT2_MARKERS),
)
_menu_slots =  (
    input_map(*_MENU_SLOT_MARKERS), 
    COMMON_GLOBAL,
)
_axiom_timer = (
    input_map("Key_Skill_11_Start"),
    input_map_common(ignore=True),
)
_enter_game_to_menu = (
    input_map(ignore=True),
    input_map_common(*_ENTER_GAME_TO_MENU_MARKERS),
)
_cursor_toggle = (input_map_common("MouseCursorToggle"),)
_housing_demolition = (
    input_map("VHousing_DemolishMode", "Key_Housing_DemolishPath"),
    input_map_common("VHousing_Demolish_UI", "HousingDemolishPath"),
)
_housing_ceiling = (
    input_map("VHousing_Ceiling_Render_Released"),
    input_map_common("VHousing_CeilingToggle_UI"),
)
_housing_floor_up = (
    input_map("VHousing_ChangeFloor_Up"),
    input_map_common("VHousing_Floor_Up_UI"),
)
_housing_floor_down = (
    input_map("VHousing_ChangeFloor_Down"),
    input_map_common("VHousing_Floor_Down_UI"),
)
_trade_move_item = (input_map_common("TradeManagementMoveItem1"),)
_trade_modifier = (input_map_common("TradeShiftDownonce", "TradeShiftRelease"),)
_barber_focus = (input_map_common("BarberToggleShowOnlyFocusCustomizing"),)

_key_selector = RuleSelector(tags=("Keyboard", "KeyboardMouse", "Mouse"), attribute="Key")
_time_selector = RuleSelector(tag="KeyboardMouse", attribute="Time")
_keyboard_mouse_global_selector = RuleSelector(tag="KeyboardMouse", attribute="Key")
_cursor_combo_selector = RuleSelector(tag="KeyboardMouse", values=("ctrl shift",))
_cursor_key2_selector = RuleSelector(tag="KeyboardMouse", values=("rctrl",))
_housing_demolition_selector = RuleSelector(tag="Keyboard", values=("k",))
_housing_ceiling_selector = RuleSelector(tag="Keyboard", values=("insert",))
_housing_floor_up_selector = RuleSelector(tag="Keyboard", values=("pageup",))
_housing_floor_down_selector = RuleSelector(tag="Keyboard", values=("pagedown",))
_trade_move_item_selector = RuleSelector(tag="KeyboardMouse", values=("space",))
_trade_modifier_selector = RuleSelector(tag="KeyboardMouse", values=("shift",))
_barber_focus_selector = RuleSelector(tag="KeyboardMouse", values=("z",))

KEY_RULE_SPECS: tuple[RuleSpec, ...] = (
    RuleSpec(
        "up", 
        source_key="w",
        targets=(_generic_global), 
        selector=_key_selector, 
        unique_group=GROUP_MOVEMENT, 
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_MOVEMENT, 
        ui_label="Up"),
    RuleSpec(
        "down",
        source_key="s",
        targets=(_generic_global),
        selector=_key_selector, 
        unique_group=GROUP_MOVEMENT,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_MOVEMENT, 
        ui_label="Down"),
    RuleSpec(
        "left", 
        source_key="a",
        targets=(_generic_global), 
        selector=_key_selector, 
        unique_group=GROUP_MOVEMENT,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_MOVEMENT, 
        ui_label="Left"),
    RuleSpec(
        "right", 
        source_key="d",
        targets=(_generic_global),
        selector=_key_selector,
        unique_group=GROUP_MOVEMENT,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_MOVEMENT,
        ui_label="Right"),
    RuleSpec(
        "menu_left",
        source_key="q",
        targets=(_menu_left), 
        selector=_key_selector,
        unique_group=GROUP_MENU_NAV,
        primary_customize_marker=True, 
        ui_section=SECTION_MENU_NAV,
        ui_label="Left/Prev"),
    RuleSpec(
        "menu_right",
        source_key="e", 
        targets=(_menu_right), 
        selector=_key_selector, 
        unique_group=GROUP_MENU_NAV,
        primary_customize_marker=True,
        ui_section=SECTION_MENU_NAV, 
        ui_label="Right/Next"),
    RuleSpec(
        "menu_left2",
        source_key="z",
        targets=(_menu_left2),
        selector=_key_selector,
        unique_group=GROUP_MENU_NAV2,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_MENU_NAV2,
        ui_label="Left/Prev"),
    RuleSpec(
        "menu_right2",
        source_key="c",
        targets=(_menu_right2),
        selector=_key_selector,
        unique_group=GROUP_MENU_NAV2,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_MENU_NAV2,
        ui_label="Right/Next"),
    RuleSpec(
        "slot1",
        source_key="q",
        targets=(_menu_slots),
        selector=_key_selector,
        unique_group=GROUP_MENU_ACTION,
        ui_section=SECTION_MENU_ACTION,
        ui_label="Menu 1"),
    RuleSpec(
        "slot2",
        source_key="e",
        targets=(_menu_slots),
        selector=_key_selector,
        unique_group=GROUP_MENU_ACTION,
        ui_section=SECTION_MENU_ACTION,
        ui_label="Menu 2"),
    RuleSpec(
        "slot3",
        source_key="r",
        targets=(_menu_slots),
        selector=_key_selector,
        unique_group=GROUP_MENU_ACTION,
        ui_section=SECTION_MENU_ACTION,
        ui_label="Menu 3"),
    RuleSpec(
        "slot4",
        source_key="f",
        targets=(_menu_slots),
        selector=_key_selector,
        unique_group=GROUP_MENU_ACTION,
        ui_section=SECTION_MENU_ACTION,
        ui_label="Menu 4"),
    RuleSpec(
        "slot5",
        source_key="t",
        targets=(_menu_slots),
        selector=_key_selector,
        unique_group=GROUP_MENU_ACTION,
        ui_section=SECTION_MENU_ACTION,
        ui_label="Menu 5"),
    RuleSpec(
        "slot6",
        source_key="g",
        targets=(_menu_slots),
        selector=_key_selector,
        unique_group=GROUP_MENU_ACTION,
        ui_section=SECTION_MENU_ACTION,
        ui_label="Menu 6"),
    RuleSpec(
        "axiom_force_hold_delay",
        targets=(_axiom_timer),
        selector=_time_selector,
        validation=ValidationType.NON_NEGATIVE_FLOAT,
        ui_section="Axiom Force",
        ui_label="Activation Hold Delay (sec, 0 = disable)",
        ui_width=12,
        ui_entry_sticky="w"),
    RuleSpec(
        "enter_game",
        targets=_enter_game_to_menu,
        selector=_keyboard_mouse_global_selector,
        ui_section=SECTION_ENTER_GAME,
        ui_label="Press to continue / enter game",
        ui_width=12,
        ui_entry_sticky="w"),
    RuleSpec(
        "cursor_toggle",
        targets=_cursor_toggle,
        selector=_cursor_combo_selector,
        validation=ValidationType.KEY_COMBO,
        isolated_from_groups=(GROUP_MOVEMENT, GROUP_MENU_ACTION, GROUP_MENU_NAV, GROUP_MENU_NAV2),
        extra_allowed_keys=("shift",),
        ui_section=SECTION_CURSOR,
        ui_label="Cursor visibility — Key 1 (combo)"),
    RuleSpec(
        "cursor_toggle_key2",
        targets=_cursor_toggle,
        selector=_cursor_key2_selector,
        isolated_from_groups=(GROUP_MOVEMENT, GROUP_MENU_ACTION, GROUP_MENU_NAV, GROUP_MENU_NAV2),
        ui_section=SECTION_CURSOR,
        ui_label="Cursor visibility — Key 2"),
    RuleSpec(
        "housing_demolition",
        targets=_housing_demolition,
        selector=_housing_demolition_selector,
        isolated_from_groups=(GROUP_MOVEMENT,),
        ui_section=SECTION_HOUSING,
        ui_label="Demolition / path demolition"),
    RuleSpec(
        "housing_ceiling",
        targets=_housing_ceiling,
        selector=_housing_ceiling_selector,
        isolated_from_groups=(GROUP_MOVEMENT,),
        ui_section=SECTION_HOUSING,
        ui_label="Ceiling visibility"),
    RuleSpec(
        "housing_floor_up",
        targets=_housing_floor_up,
        selector=_housing_floor_up_selector,
        isolated_from_groups=(GROUP_MOVEMENT,),
        ui_section=SECTION_HOUSING,
        ui_label="Floor up"),
    RuleSpec(
        "housing_floor_down",
        targets=_housing_floor_down,
        selector=_housing_floor_down_selector,
        isolated_from_groups=(GROUP_MOVEMENT,),
        ui_section=SECTION_HOUSING,
        ui_label="Floor down"),
    RuleSpec(
        "housing_undo",
        targets=(input_map_names("VHousing_EditAction_Undo"),),
        selector=RuleSelector(tag="Keyboard", values=("ctrl z",)),
        validation=ValidationType.KEY_COMBO,
        isolated_from_groups=(GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=SECTION_HOUSING,
        ui_label="Undo (combo)"),
    RuleSpec(
        "housing_redo",
        targets=(input_map_names("VHousing_EditAction_Redo"),),
        selector=RuleSelector(tag="Keyboard", values=("ctrl y",)),
        validation=ValidationType.KEY_COMBO,
        isolated_from_groups=(GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=SECTION_HOUSING,
        ui_label="Redo (combo)"),
    RuleSpec(
        "housing_fill_path",
        targets=(input_map_names("Key_Housing_FillPath"),),
        selector=RuleSelector(tag="KeyboardMouse", values=("lshift mouseL",)),
        validation=ValidationType.KEY_COMBO,
        isolated_from_groups=(GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=SECTION_HOUSING,
        ui_label="Fill path (combo)"),
    RuleSpec(
        "trade_move_item",
        targets=_trade_move_item,
        selector=_trade_move_item_selector,
        isolated_from_groups=(GROUP_MOVEMENT,),
        ui_section=SECTION_TRADE,
        ui_label="Transfer item"),
    RuleSpec(
        "trade_modifier",
        targets=_trade_modifier,
        selector=_trade_modifier_selector,
        isolated_from_groups=(GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=SECTION_TRADE,
        ui_label="Transfer modifier"),
    RuleSpec(
        "barber_focus",
        targets=_barber_focus,
        selector=_barber_focus_selector,
        isolated_from_groups=(GROUP_MOVEMENT, GROUP_MENU_ACTION, GROUP_MENU_NAV),
        ui_section=SECTION_BARBER,
        ui_label="Focused customization"),
)


# Context-specific rules match original input names and keys so they can override
# the broad menu remaps without affecting another action using the same key.
_CONTEXT_BINDINGS: tuple[tuple[str, str, str, str, str, tuple[RuleTarget, ...]], ...] = (
    ("trade_move_two", "e", SECTION_TRADE, "Transfer multiple items", "slot2",
     (input_map_common_names("TradeManagementMoveItem2"),)),
    ("trade_move_all", "r", SECTION_TRADE, "Transfer all items", "slot3",
     (input_map_common_names("TradeManagementMoveItemAll"),)),
    ("trade_filter", "r", SECTION_TRADE, "World map filter", "slot3",
     (input_map_common_names("TradeManagementSetWorldMapFilter"),)),
    ("trade_previous", "z", SECTION_TRADE, "Previous inventory", "menu_left2",
     (input_map_common_names("TradeManagementMovePrevInventory"),)),
    ("trade_next", "c", SECTION_TRADE, "Next inventory", "menu_right2",
     (input_map_common_names("TradeManagementMoveNextInventory"),)),
    ("trade_close", "mouseX1", SECTION_TRADE, "Close trade", "",
     (input_map_common_names("TradeManagementMouseClose"),)),

    ("housing_wall", "home", SECTION_HOUSING, "Wall mode", "",
     (input_map_names("VHousing_HomePressed", "VHousing_HomeReleased"),
      input_map_common_names("VHousing_WallMode_UI"))),
    ("housing_ctrl", "ctrl", SECTION_HOUSING, "Pick / object rotation modifier", "",
     (input_map_names("VHousing_CtrlPressed", "VHousing_CtrlReleased", "Key_Housing_Pick",
                      "VHousing_CursorObject_Rotate"),
      input_map_common_names("VHousing_ObjectRotate_UI"))),
    ("housing_shift", "shift", SECTION_HOUSING, "Shift modifier", "",
     (input_map_names("VHousing_ShiftPressed", "VHousing_ShiftReleased"),)),
    ("housing_info_previous", "[", SECTION_HOUSING, "Previous object information", "",
     (input_map_names("VHousing_ObjectInfoPrev"),)),
    ("housing_info_next", "]", SECTION_HOUSING, "Next object information", "",
     (input_map_names("VHousing_ObjectInfoNext"),)),
    ("housing_delete_key", "delete", SECTION_HOUSING, "Delete key", "",
     (input_map_names("VHousing_DeleteReleased"),)),
    ("housing_cancel", "escape", SECTION_HOUSING, "Cancel / close", "",
     (input_map_names("VHousing_EscapeReleased", "VHousing_Selected_Cancel_Released",
                      "Key_Housing_Cancel", "Housing_Demolish_Cancel"),
      input_map_common_names("CloseHousing", "VHousing_Cancel_UI", "HousingDemolishCancel",
                             "VHousing_Legacy_Cancel_UI"))),
    ("housing_mouse_close", "mouseX1", SECTION_HOUSING, "Close housing (mouse)", "",
     (input_map_common_names("MouseCloseHousing"),)),
    ("housing_delete", "f", SECTION_HOUSING, "Delete / inventory", "slot4",
     (input_map_names("VHousing_Selected_Delete_Released", "Key_Housing_PushInventory"),
      input_map_common_names("VHousing_Delete_UI", "VHousing_Legacy_Delete_UI"))),
    ("housing_mode_change", "x", SECTION_HOUSING, "Change housing mode", "",
     (input_map_common_names("HousingModeChange"),)),
    ("housing_up", "up", SECTION_HOUSING, "Up arrow action", "",
     (input_map_names("VHousing_UpDownOnce"),)),
    ("housing_down", "down", SECTION_HOUSING, "Down arrow action", "",
     (input_map_names("VHousing_DownDownOnce"),)),
    ("housing_paint_mode", "end", SECTION_HOUSING, "Paint fill mode / brush size", "",
     (input_map_names("VHousing_PaintFillModeChange", "Key_Housing_ChangeBrushSize"),
      input_map_common_names("VHousing_PaintFillModeChange_UI"))),
    ("housing_register", "u", SECTION_HOUSING, "Register object", "",
     (input_map_common_names("HousingRegisterObject"),)),
    ("housing_room_ceiling", "c", SECTION_HOUSING, "Room ceiling", "",
     (input_map_common_names("VHousing_RoomCeiling_UI"),)),
    ("housing_place", "space", SECTION_HOUSING, "Place / confirm", "",
     (input_map_names("VHousing_Selected_Place_Pressed", "VHousing_Selected_Place_Released",
                      "Key_Housing_Confirm", "Key_Housing_PlacePath"),
      input_map_common_names("VHousing_Legacy_Apply_UI", "UseItem4", "ChangeHouse"))),
    ("housing_menu", "r", SECTION_HOUSING, "Open menu", "slot3",
     (input_map_names("Key_Housing_OpenMenu"), input_map_common_names("InstallOpenMenu_UI"))),
    ("housing_revert", "r", SECTION_HOUSING, "Revert housing changes (confirmation)", "slot3",
     (input_map_common_names("HousingConfirmModalRevert"),)),
    ("housing_change_house", "f1", SECTION_HOUSING, "Change house", "",
     (input_map_names("Key_Housing_ChangeHouse"), input_map_common_names("InstallChangeHouse_UI"))),
    ("housing_roof", "tab", SECTION_HOUSING, "Roof mode", "",
     (input_map_names("Key_Housing_OpenRoofMode"), input_map_common_names("HousingOpenRoofMode"))),
    ("housing_rotate_left", "q", SECTION_HOUSING, "Rotate / previous room", "menu_left",
     (input_map_names("VHousing_Rotate_Left_Released", "Key_Housing_SwitchHousingRoom",
                      "RemoteCatch_Housing_ControlRotation_Left", "RemoteCatch_Housing_ControlRotation_UI"),
      input_map_common_names("HousingSwitchRoom", "VHousing_Legacy_ObjectRotate_UI"))),
    ("housing_rotate_right", "e", SECTION_HOUSING, "Rotate / next room", "menu_right",
     (input_map_names("VHousing_Rotate_Right_Released", "Key_Housing_SwitchHousingRoom",
                      "RemoteCatch_Housing_ControlRotation_Right", "RemoteCatch_Housing_ControlRotation_UI"),
      input_map_common_names("HousingSwitchRoom", "VHousing_Legacy_ObjectRotate_UI"))),
    ("housing_category_previous", "z", SECTION_HOUSING, "Previous category", "menu_left2",
     (input_map_common_names("HousingCategoryPrev"),)),
    ("housing_category_next", "c", SECTION_HOUSING, "Next category", "menu_right2",
     (input_map_common_names("HousingCategoryNext"),)),
    ("housing_order", "g", SECTION_HOUSING, "Change order / category", "slot6",
     (input_map_common_names("HousingChangeOrder", "VHousing_CategoryChange_UI"),)),
    ("housing_placement_type", "t", SECTION_HOUSING, "Change placement type", "slot5",
     (input_map_common_names("HousingChangePlacementType"),)),
    ("housing_hide_filtered", "h", SECTION_HOUSING, "Hide filtered objects", "",
     (input_map_common_names("HousingHideFilteredObject"),)),
    ("housing_camera_modifier", "lshift", SECTION_HOUSING, "Camera rotation modifier", "",
     (input_map_names("RemoteCatch_Housing_ControlRotateCamera_UI"),)),
    ("housing_group_demolition_modifier", "lshift", SECTION_HOUSING, "Group demolition modifier", "",
     (input_map_common_names("VHousing_Demolish_Group_UI"),)),

    ("minigame_key_a", "f", SECTION_MINIGAME, "Gameplay action 1", "slot4",
     (input_map_names("Key_MiniGame_A"),)),
    ("minigame_key_b", "t", SECTION_MINIGAME, "Gameplay action 2", "slot5",
     (input_map_names("Key_MiniGame_B", "Key_MiniGame_Press_B"),)),
    ("minigame_key_x", "e", SECTION_MINIGAME, "Gameplay action 3", "slot2",
     (input_map_names("Key_MiniGame_X", "Key_MiniGame_Press_X", "Key_MiniGame_Release_X"),)),
    ("minigame_key_y", "r", SECTION_MINIGAME, "Gameplay action 4", "slot3",
     (input_map_names("Key_MiniGame_Y"),)),
    ("minigame_a", "e", SECTION_MINIGAME, "Menu action 1", "slot2",
     (input_map_common_names("MiniGameInput_APress", "MiniGameInput_ARelease"),)),
    ("minigame_x", "u", SECTION_MINIGAME, "Menu action 2", "",
     (input_map_common_names("MiniGameInput_XRelease", "MiniGameInput_DpadL_Release"),)),
    ("minigame_y", "r", SECTION_MINIGAME, "Menu action 3", "slot3",
     (input_map_common_names("MiniGameInput_YRelease"),)),
    ("minigame_guide_previous", "z", SECTION_MINIGAME, "Previous guide page", "menu_left2",
     (input_map_common_names("MiniGameGuidePrevPage"),)),
    ("minigame_guide_next", "c", SECTION_MINIGAME, "Next guide page", "menu_right2",
     (input_map_common_names("MiniGameGuideNextPage"),)),
    ("minigame_leaderboard_name", "g", SECTION_MINIGAME, "Change leaderboard name", "slot6",
     (input_map_common_names("MiniGameLeaderboardChangeName"),)),
    ("minigame_b", "escape", SECTION_MINIGAME, "End", "",
     (input_map_common_names("MiniGameInput_BRelease"),)),
    ("minigame_guide_close", "escape", SECTION_MINIGAME, "Close guide or leaderboard", "",
     (input_map_common_names("MiniGameGuideClose", "MiniGameLeaderboardClose"),)),

    ("rock_paper_a", "e", SECTION_ROCK_PAPER, "Action 1", "slot2",
     (input_map_common_names("RockPaperSciAPress"),)),
    ("rock_paper_x", "u", SECTION_ROCK_PAPER, "Action 2", "",
     (input_map_common_names("RockPaperSciXPress"),)),
    ("rock_paper_y", "r", SECTION_ROCK_PAPER, "Action 3", "slot3",
     (input_map_common_names("RockPaperSciYPress"),)),
    ("rock_paper_b", "escape", SECTION_ROCK_PAPER, "Cancel / close", "",
     (input_map_common_names("RockPaperSciBPress"),)),
    ("milking_left", "z", SECTION_MILKING, "Left", "menu_left2",
     (input_map_common_names("MilkingCowLTDownOnce", "MilkingCowLTRelease"),)),
    ("milking_right", "c", SECTION_MILKING, "Right", "menu_right2",
     (input_map_common_names("MilkingCowRTDownOnce", "MilkingCowRTRelease"),)),
    ("milking_end", "escape", SECTION_MILKING, "Cancel / close", "",
     (input_map_common_names("MilkingCowEndButton"),)),
    ("pinball_left", "z", SECTION_PINBALL, "Left flipper", "menu_left2",
     (input_map_common_names("GimmickInput_PinballLeftDownOnce", "GimmickInput_PinballLeftRelease"),)),
    ("pinball_right", "/", SECTION_PINBALL, "Right flipper", "",
     (input_map_common_names("GimmickInput_PinballRightDownOnce", "GimmickInput_PinballRightRelease"),)),
    ("pinball_launch", "space", SECTION_PINBALL, "Launch", "",
     (input_map_common_names("GimmickInput_PinballLauchDownOnce", "GimmickInput_PinballLauchRelease"),)),
    ("pinball_shake", "x", SECTION_PINBALL, "Shake", "",
     (input_map_common_names("GimmickInput_PinballShakeDownOnce"),)),

    ("card_combination", "z", SECTION_CARD, "Combination", "menu_left2",
     (input_map_common_names("CardCombinationPress2"),)),
    ("card_combination_next", "x", SECTION_CARD, "Second combination", "",
     (input_map_common_names("CardCombinationPress3"),)),
    ("card_leaderboard", "x", SECTION_CARD, "Leaderboard", "",
     (input_map_common_names("MiniGameOpenLeaderboard"),)),
    ("card_a", "e", SECTION_CARD, "Card action 1", "slot2",
     (input_map_common_names("CardMiniGameButtonA", "CardMiniGameButtonAPress",
                             "CardMiniGameButtonA2"),)),
    ("card_x", "t", SECTION_CARD, "Card action 2", "slot5",
     (input_map_common_names("CardMiniGameButtonX", "CardMiniGamePressLSRS"),)),
    ("card_y", "space", SECTION_CARD, "Card action 3", "",
     (input_map_common_names("CardMiniGameButtonY", "CardMiniGameButtonYPress"),)),
    ("card_y2", "q", SECTION_CARD, "Card action 3 - alternative", "slot1",
     (input_map_common_names("CardMiniGameButtonY2"),)),
    ("card_left", "q", SECTION_CARD, "Card action 4", "menu_left",
     (input_map_common_names("CardMiniGamePressLB"),)),
    ("card_b", "escape", SECTION_CARD, "Cancel / close", "",
     (input_map_common_names("CardMiniGameButtonB", "CardMiniGameButtonB2"),)),
    ("minigame_combination1", "z", SECTION_MINIGAME_COMBINATIONS, "First combination", "menu_left2",
     (input_map_common_names("MiniGameCombinationPress1"),)),
    ("minigame_combination2", "x", SECTION_MINIGAME_COMBINATIONS, "Second combination", "",
     (input_map_common_names("MiniGameCombinationPress2"),)),
    ("minigame_combination_a", "e", SECTION_MINIGAME_COMBINATIONS, "Action 1", "slot2",
     (input_map_common_names("MiniGameWithActionButtonAPress", "MiniGameWithActionButtonA"),)),
    ("minigame_combination_b", "escape", SECTION_MINIGAME_COMBINATIONS, "End", "",
     (input_map_common_names("MiniGameWithActionButtonB"),)),
    ("claw_a", "1", SECTION_CLAW, "Claw action 1", "",
     (input_map_common_names("ClawMachineMiniGameButtonA"),)),
    ("claw_x", "2", SECTION_CLAW, "Drop claw", "",
     (input_map_common_names("ClawMachineMiniGameButtonX"),)),
    ("claw_y", "3", SECTION_CLAW, "Shake machine", "",
     (input_map_common_names("ClawMachineMiniGameButtonY"),)),
    ("arm_wrestling_strength", "e", SECTION_ARM_WRESTLING, "Increase strength", "slot2",
     (input_map_common_names("ArmWrestlingIncreaseStrength"),)),
    ("arm_wrestling_skill", "t", SECTION_ARM_WRESTLING, "Skill", "slot5",
     (input_map_common_names("ArmWrestlingSkill"),)),
    ("arm_wrestling_qte", "r", SECTION_ARM_WRESTLING, "Quick-time action", "slot3",
     (input_map_common_names("ArmWrestling_QTEPadADown"),)),
    ("fishing_reel", "space", SECTION_FISHING, "Reel", "",
     (input_map_common_names("FishingReelPress"),)),
    ("fishing_end", "escape", SECTION_FISHING, "Cancel / close", "",
     (input_map_common_names("FishingEndButton"),)),
)

DEFAULTS.update({field: default for field, default, _, _, _, _ in _CONTEXT_BINDINGS})
KEY_RULE_SPECS += tuple(
    RuleSpec(
        field,
        targets=targets,
        selector=RuleSelector(tags=("Keyboard", "KeyboardMouse"), values=(default,), token_values=True),
        isolated_from_groups=(GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",) if default == "shift" else (),
        ui_section=section,
        ui_label=label,
        linked_to=linked_to,
    )
    for field, default, section, label, linked_to, targets in _CONTEXT_BINDINGS
)


@dataclass(frozen=True)
class RebindConfig:

    key_values: dict[str, str]
