"""Remote-control bindings."""

from ._catalog_common import (
    _input_binding,
)
from .types import RebindDefinition, RuleGroup, ValidationType
from .ui_sections import UI_SECTION_REMOTE_CONTROL


REMOTE_CONTROL_BINDINGS: tuple[RebindDefinition, ...] = (
    RebindDefinition(
        setting_id="remote_precision",
        inputmap_names=("RemoteCatch_ControlPosition_Precision",),
        device_types=("KeyboardMouse",),
        device_names=("OverrideKey1",),
        original_value="ctrl",
        default_value="ctrl",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Precision control — Key 1",
        alternative_group="Precision control",
    ),
    RebindDefinition(
        setting_id="remote_precision_key2",
        inputmap_names=("RemoteCatch_ControlPosition_Precision",),
        device_types=("KeyboardMouse",),
        device_names=("OverrideKey2",),
        original_value="mouseX1",
        default_value="mouseX1",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Precision control — Key 2",
        alternative_group="Precision control",
    ),
    _input_binding(
        setting_id="remote_pull",
        inputmap_names=("RemoteCatch_ControlPosition_Pull",),
        original_value="mouseL",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Pull",
        linked_setting_id="",
    ),
    _input_binding(
        setting_id="remote_push",
        inputmap_names=("RemoteCatch_ControlPosition_Push",),
        original_value="mouseR",
        rule_group=RuleGroup.SPECIFIC,
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Push",
        linked_setting_id="",
    ),
    RebindDefinition(
        setting_id="remote_rotation_x",
        inputmap_names=("RemoteCatch_ControlRotation_UI",),
        inputmap_modifier_names=("RemoteCatch_ControlRotation_Mouse_ControlYaw",),
        device_types=("KeyboardMouse",),
        original_value="mouseWheel ctrl",
        default_value="ctrl mouseWheel",
        rule_group=RuleGroup.SPECIFIC,
        validation=ValidationType.KEY_COMBO,
        fixed_key="mouseWheel",
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Rotation X (horizontal)",
    ),
    RebindDefinition(
        setting_id="remote_rotation_y",
        inputmap_names=("RemoteCatch_ControlRotation_UI",),
        device_types=("KeyboardMouse",),
        original_value="mouseWheel",
        default_value="mouseWheel",
        rule_group=RuleGroup.SPECIFIC,
        fixed_key="mouseWheel",
        ui_section=UI_SECTION_REMOTE_CONTROL,
        ui_label="Rotation Y (vertical)",
    ),
)
