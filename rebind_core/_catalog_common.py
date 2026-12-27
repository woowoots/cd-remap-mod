from .types import RebindDefinition, ReplacementMode, RuleGroup, ValidationType


CUSTOMIZE_KEYS_TO_ADD = ("w", "a", "s", "d", "shift")

# These groups are used by validation to enforce uniqueness and disjointness.
KEY_UNIQUENESS_GROUP_MOVEMENT = "movement"
KEY_UNIQUENESS_GROUP_MENU_NAVIGATION = "menu_nav"
KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2 = "menu_nav2"
KEY_UNIQUENESS_GROUP_MENU_ACTION = "menu_action"
KEY_UNIQUENESS_GROUP_CARDS = "cards"
KEY_UNIQUENESS_GROUP_ARM_WRESTLING = "arm_wrestling"
KEY_UNIQUENESS_GROUP_MILKING_COW = "milking_cow"
KEY_UNIQUENESS_GROUP_PHOTO_MODE = "photo_mode"
KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH = "pinball_claw_launch"

def _input_binding(
    *,
    setting_id: str,
    original_value: str,
    ui_section: str,
    ui_label: str,
    linked_setting_id: str,
    inputmap_names: tuple[str, ...] = (),
    inputmap_names_containing: tuple[str, ...] = (),
    all_inputmap_names: bool = False,
    inputmap_common_names: tuple[str, ...] = (),
    inputmap_common_names_containing: tuple[str, ...] = (),
    all_inputmap_common_names: bool = False,
    device_types: tuple[str, ...] = ("Keyboard", "KeyboardMouse"),
    device_names: tuple[str, ...] = (),
    key_or_time: str = "Key",
    replacement_mode: ReplacementMode = ReplacementMode.REPLACE_KEY,
    rule_group: RuleGroup = RuleGroup.SPECIFIC,
    validation: ValidationType = ValidationType.SINGLE_KEY,
    fixed_key: str = "",
    allow_movement_keys: bool = False,
    alternative_group: str = "",
    key_uniqueness_group: str = "",
    disjoint_from_key_groups: tuple[str, ...] = (),
) -> RebindDefinition:
    """Define a rebind for selected inputs using their original key as the default."""
    return RebindDefinition(
        setting_id=setting_id,
        inputmap_names=inputmap_names,
        inputmap_names_containing=inputmap_names_containing,
        all_inputmap_names=all_inputmap_names,
        inputmap_common_names=inputmap_common_names,
        inputmap_common_names_containing=inputmap_common_names_containing,
        all_inputmap_common_names=all_inputmap_common_names,
        device_types=device_types,
        device_names=device_names,
        key_or_time=key_or_time,
        original_value=original_value,
        replacement_mode=replacement_mode,
        rule_group=rule_group,
        validation=validation,
        fixed_key=fixed_key,
        key_uniqueness_group=key_uniqueness_group,
        disjoint_from_key_groups=(
            disjoint_from_key_groups
            if allow_movement_keys
            else (KEY_UNIQUENESS_GROUP_MOVEMENT, *disjoint_from_key_groups)
        ),
        ui_section=ui_section,
        ui_label=ui_label,
        linked_setting_id=linked_setting_id,
        alternative_group=alternative_group,
        default_value=original_value,
    )



