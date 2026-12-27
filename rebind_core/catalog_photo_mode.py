"""Photo mode bindings."""

from ._catalog_common import (
    KEY_UNIQUENESS_GROUP_PHOTO_MODE,
    _input_binding,
)
from .types import RebindDefinition, RuleGroup
from .ui_sections import UI_SECTION_PHOTO_MODE


PHOTO_MODE_BINDINGS: tuple[RebindDefinition, ...] = (
    _input_binding(
        setting_id="photo_precision_move",
        inputmap_common_names=("PhotoModeCameraPrecisionMove",),
        original_value="shift",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="Precision movement",
        linked_setting_id="",
    ),
    _input_binding(
        setting_id="photo_hide_ui",
        inputmap_common_names=("PhotoModeHideAll",),
        original_value="t",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="Hide UI",
        linked_setting_id="slot5",
    ),
    _input_binding(
        setting_id="photo_toggle_options",
        inputmap_common_names=("PhotoModeShowHideOption",),
        original_value="x",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="Show / hide options",
        linked_setting_id="",
    ),
    _input_binding(
        setting_id="photo_capture",
        inputmap_common_names=("PhotoModeCapture",),
        original_value="r",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="Capture",
        linked_setting_id="slot3",
    ),
    _input_binding(
        setting_id="photo_fov_up",
        inputmap_common_names=("PhotoModeCameraFovUp",),
        original_value="e",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="FOV +",
        linked_setting_id="menu_right",
    ),
    _input_binding(
        setting_id="photo_fov_down",
        inputmap_common_names=("PhotoModeCameraFovDown",),
        original_value="q",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="FOV -",
        linked_setting_id="menu_left",
    ),
    _input_binding(
        setting_id="photo_previous_option",
        inputmap_common_names=("PhotoModeSelectPrev",),
        original_value="z",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="Previous option",
        linked_setting_id="menu_left2",
    ),
    _input_binding(
        setting_id="photo_next_option",
        inputmap_common_names=("PhotoModeSelectNext",),
        original_value="c",
        rule_group=RuleGroup.SPECIFIC,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PHOTO_MODE,
        ui_section=UI_SECTION_PHOTO_MODE,
        ui_label="Next option",
        linked_setting_id="menu_right2",
    ),
)
