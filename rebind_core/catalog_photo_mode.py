"""Photo mode bindings."""

from ._catalog_common import (
    BindingSpec,
    UI_SECTION_PHOTO_MODE,
    _input_action_binding,
    input_map_common_exact_names,
)


PHOTO_MODE_BINDINGS: tuple[BindingSpec, ...] = (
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
)
