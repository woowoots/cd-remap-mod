"""Trader-specific bindings."""

from ._catalog_common import (
    BindingSpec,
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    TagSelector,
    UI_SECTION_TRADE,
    _input_action_binding,
    input_map_common_exact_names,
    input_map_common_name_substrings,
)


TRADER_PRIMARY_BINDINGS: tuple[BindingSpec, ...] = (
    BindingSpec(
        "trade_move_item",
        targets=(input_map_common_name_substrings("TradeManagementMoveItem1"),),
        selector=TagSelector(tag="KeyboardMouse", values=("space",)),
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer item",
        default_value="space",
    ),
    BindingSpec(
        "trade_modifier",
        targets=(input_map_common_name_substrings("TradeShiftDownonce", "TradeShiftRelease"),),
        selector=TagSelector(tag="KeyboardMouse", values=("shift",)),
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        extra_allowed_keys=("shift",),
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer modifier",
        default_value="shift",
    ),
)


TRADER_BINDINGS: tuple[BindingSpec, ...] = (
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
)
