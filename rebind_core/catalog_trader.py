"""Trader-specific bindings."""

from ._catalog_common import (
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    _input_binding,
)
from .types import RebindDefinition, RuleGroup
from .ui_sections import UI_SECTION_TRADE


TRADER_BINDINGS: tuple[RebindDefinition, ...] = (
    RebindDefinition(
        setting_id="trade_move_item",
        inputmap_common_names_containing=("TradeManagementMoveItem1",),
        device_types=("KeyboardMouse",),
        original_value="space",
        default_value="space",
        rule_group=RuleGroup.SPECIFIC,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer item",
    ),
    RebindDefinition(
        setting_id="trade_modifier",
        inputmap_common_names_containing=("TradeShiftDownonce", "TradeShiftRelease"),
        device_types=("KeyboardMouse",),
        original_value="shift",
        default_value="shift",
        rule_group=RuleGroup.SPECIFIC,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer modifier",
    ),
    _input_binding(
        setting_id="trade_move_two",
        inputmap_common_names=("TradeManagementMoveItem2",),
        original_value="e",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer multiple items",
        linked_setting_id="slot2",
    ),
    _input_binding(
        setting_id="trade_move_all",
        inputmap_common_names=("TradeManagementMoveItemAll",),
        original_value="r",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_TRADE,
        ui_label="Transfer all items",
        linked_setting_id="slot3",
    ),
    _input_binding(
        setting_id="trade_filter",
        inputmap_common_names=("TradeManagementSetWorldMapFilter",),
        original_value="r",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_TRADE,
        ui_label="World map filter",
        linked_setting_id="slot3",
    ),
    _input_binding(
        setting_id="trade_previous",
        inputmap_common_names=("TradeManagementMovePrevInventory",),
        original_value="z",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_TRADE,
        ui_label="Previous inventory",
        linked_setting_id="menu_left2",
    ),
    _input_binding(
        setting_id="trade_next",
        inputmap_common_names=("TradeManagementMoveNextInventory",),
        original_value="c",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_TRADE,
        ui_label="Next inventory",
        linked_setting_id="menu_right2",
    ),
    _input_binding(
        setting_id="trade_close",
        inputmap_common_names=("TradeManagementMouseClose",),
        original_value="mouseX1",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_TRADE,
        ui_label="Close trade",
        linked_setting_id="",
    ),
)
