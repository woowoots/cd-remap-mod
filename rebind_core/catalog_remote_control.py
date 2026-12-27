"""Remote-control bindings."""

from ._catalog_common import (
    BindingSpec,
    TagSelector,
    UI_SECTION_REMOTE_CONTROL,
    ValidationType,
    _input_action_binding,
    input_map_exact_names,
)


REMOTE_CONTROL_BINDINGS: tuple[BindingSpec, ...] = (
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
)
