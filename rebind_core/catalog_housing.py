"""Housing interaction bindings."""

from ._catalog_common import (
    BindingSpec,
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    TagSelector,
    UI_SECTION_HOUSING,
    ValidationType,
    _input_action_binding,
    input_map_common_exact_names,
    input_map_common_name_substrings,
    input_map_exact_names,
    input_map_name_substrings,
)


HOUSING_BINDINGS: tuple[BindingSpec, ...] = (
    BindingSpec(
        "housing_demolition",
        targets=(
            input_map_name_substrings("VHousing_DemolishMode", "Key_Housing_DemolishPath"),
            input_map_common_name_substrings("VHousing_Demolish_UI", "HousingDemolishPath"),
        ),
        selector=TagSelector(tag="Keyboard", values=("k",)),
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Demolition / path demolition",
        default_value="k",
    ),
    BindingSpec(
        "housing_ceiling",
        targets=(
            input_map_name_substrings("VHousing_Ceiling_Render_Released"),
            input_map_common_name_substrings("VHousing_CeilingToggle_UI"),
        ),
        selector=TagSelector(tag="Keyboard", values=("insert",)),
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Ceiling visibility",
        default_value="insert",
    ),
    BindingSpec(
        "housing_floor_up",
        targets=(
            input_map_name_substrings("VHousing_ChangeFloor_Up"),
            input_map_common_name_substrings("VHousing_Floor_Up_UI"),
        ),
        selector=TagSelector(tag="Keyboard", values=("pageup",)),
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_MOVEMENT,),
        ui_section=UI_SECTION_HOUSING,
        ui_label="Floor up",
        default_value="pageup",
    ),
    BindingSpec(
        "housing_floor_down",
        targets=(
            input_map_name_substrings("VHousing_ChangeFloor_Down"),
            input_map_common_name_substrings("VHousing_Floor_Down_UI"),
        ),
        selector=TagSelector(tag="Keyboard", values=("pagedown",)),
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
)
