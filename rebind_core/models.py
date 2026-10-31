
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
    "roll_evade_key1": "alt",
    "roll_evade_key2": "mouseX2",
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


@dataclass(frozen=True)
class RuleSelector:

    tag: str = ""
    names: tuple[str, ...] = ()
    attribute: str = "Key"
    values: tuple[str, ...] = ()


def input_map(*markers: str, ignore: bool = False) -> RuleTarget:
    return RuleTarget(SourceFile.INPUTMAP, markers=markers, ignore=ignore)


def input_map_common(*markers: str, ignore: bool = False) -> RuleTarget:
    return RuleTarget(SourceFile.INPUTMAP_COMMON, markers=markers, ignore=ignore)


INPUT_GLOBAL = input_map()
COMMON_GLOBAL = input_map_common()

GROUP_MOVEMENT = "movement"
GROUP_MENU_NAV = "menu_nav"
GROUP_MENU_NAV2 = "menu_nav2"
GROUP_MENU_ACTION = "menu_action"
GROUP_ROLL_EVADE = "roll_evade"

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
SECTION_ROLL_EVADE = "Roll/Evade"
SECTION_ENTER_GAME = "Enter game"
SECTION_CURSOR = "Cursor"
SECTION_HOUSING = "Housing"
SECTION_TRADE = "Trade"
SECTION_BARBER = "Barber"


_MENU_SLOT_MARKERS = ("Key_MiniGame", "Key_Housing")
_ROLL_EVADE_MARKERS = ("Key_Roll", "Key_Evade")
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
_roll_evade = (
    input_map(*_ROLL_EVADE_MARKERS),
    input_map_common(ignore=True),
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

_key_selector = RuleSelector(attribute="Key")
_override_selector_1 = RuleSelector(tag="KeyboardMouse", names=("OverrideKey1",), attribute="Key")
_override_selector_2 = RuleSelector(tag="KeyboardMouse", names=("OverrideKey2",), attribute="Key")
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
        "roll_evade_key1",
        targets=(_roll_evade),
        selector=_override_selector_1,
        unique_group=GROUP_ROLL_EVADE,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_ROLL_EVADE,
        ui_label="Key1",
        ui_width=12),
    RuleSpec(
        "roll_evade_key2",
        targets=(_roll_evade),
        selector=_override_selector_2,
        unique_group=GROUP_ROLL_EVADE,
        isolated_from_groups=ALL_GROUPS,
        ui_section=SECTION_ROLL_EVADE,
        ui_label="Key2",
        ui_width=12),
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

@dataclass(frozen=True)
class RebindConfig:

    key_values: dict[str, str]
